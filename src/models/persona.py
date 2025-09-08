"""Persona and PersonaConfig models for voice characteristics."""

from enum import Enum
from typing import List, Optional, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class Speaker(str, Enum):
    """Available speakers."""
    HOST = "host"
    CLARA = "clara"
    ANALYST = "analyst"
    SKEPTIC = "skeptic"


class VoiceStyle(str, Enum):
    """Available voice styles."""
    ENERGETIC = "energetic"
    PLAYFUL = "playful"
    CALM = "calm"
    PROBING = "probing"
    NEUTRAL = "neutral"


class PersonaConfig(BaseModel):
    """Configuration for a specific persona's voice and behavior."""
    
    voice_model: str = Field(..., description="TTS voice model identifier")
    speaking_rate: Optional[float] = Field(
        None,
        ge=0.5,
        le=2.0,
        description="Speaking rate multiplier (0.5-2.0)"
    )
    pitch_adjustment: Optional[float] = Field(
        None,
        ge=-50.0,
        le=50.0,
        description="Pitch adjustment in semitones"
    )
    volume_adjustment: Optional[float] = Field(
        None,
        ge=-20.0,
        le=20.0,
        description="Volume adjustment in dB"
    )
    pause_duration_ms: Optional[int] = Field(
        None,
        ge=100,
        le=2000,
        description="Default pause duration between utterances"
    )
    style_preferences: Optional[List[VoiceStyle]] = Field(
        None,
        description="Preferred voice styles for this persona"
    )

    @field_validator('voice_model')
    @classmethod
    def validate_voice_model(cls, v: str) -> str:
        """Validate voice model identifier."""
        if not v.strip():
            raise ValueError("Voice model cannot be empty")
        return v.strip()

    @field_validator('style_preferences')
    @classmethod
    def validate_style_preferences(cls, v: Optional[List[VoiceStyle]]) -> Optional[List[VoiceStyle]]:
        """Validate style preferences are valid."""
        if v is None:
            return v
        
        # Remove duplicates while preserving order
        seen = set()
        unique_styles = []
        for style in v:
            if isinstance(style, str):
                try:
                    style_enum = VoiceStyle(style)
                    if style_enum not in seen:
                        unique_styles.append(style_enum)
                        seen.add(style_enum)
                except ValueError:
                    raise ValueError(f"Invalid voice style: {style}")
            else:
                if style not in seen:
                    unique_styles.append(style)
                    seen.add(style)
        
        return unique_styles if unique_styles else None


class Persona(BaseModel):
    """Complete persona definition with voice configuration and behavioral traits."""
    
    speaker: Speaker = Field(..., description="Speaker identifier")
    name: str = Field(
        ...,
        max_length=50,
        description="Human-readable persona name"
    )
    description: str = Field(
        ...,
        max_length=200,
        description="Persona description"
    )
    config: PersonaConfig = Field(..., description="Voice configuration")
    personality_traits: Optional[List[str]] = Field(
        None,
        description="Key personality characteristics"
    )
    speech_patterns: Optional[List[str]] = Field(
        None,
        description="Typical speech patterns or phrases"
    )
    expertise_areas: Optional[List[str]] = Field(
        None,
        description="Areas of expertise or knowledge"
    )
    interaction_style: Optional[str] = Field(
        None,
        max_length=150,
        description="How this persona interacts with others"
    )

    @field_validator('name', 'description', 'interaction_style')
    @classmethod
    def validate_text_fields(cls, v: Optional[str]) -> Optional[str]:
        """Validate text fields are not empty if provided."""
        if v is not None and not v.strip():
            raise ValueError("Text field cannot be empty")
        return v.strip() if v else v

    @field_validator('personality_traits', 'speech_patterns', 'expertise_areas')
    @classmethod
    def validate_list_fields(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        """Validate list fields contain non-empty strings."""
        if v is None:
            return v
        
        validated = []
        for item in v:
            if not item.strip():
                raise ValueError("List items cannot be empty")
            validated.append(item.strip())
        
        return validated if validated else None

    def get_default_style(self) -> VoiceStyle:
        """Get the default voice style for this persona."""
        if self.config.style_preferences:
            return self.config.style_preferences[0]
        
        # Fallback defaults based on speaker type
        defaults = {
            Speaker.HOST: VoiceStyle.ENERGETIC,
            Speaker.CLARA: VoiceStyle.PLAYFUL,
            Speaker.ANALYST: VoiceStyle.CALM,
            Speaker.SKEPTIC: VoiceStyle.PROBING
        }
        
        return defaults.get(self.speaker, VoiceStyle.NEUTRAL)

    def supports_style(self, style: VoiceStyle) -> bool:
        """Check if this persona supports a given voice style."""
        if not self.config.style_preferences:
            return True  # If no preferences specified, support all styles
        
        return style in self.config.style_preferences

    class Config:
        """Pydantic configuration."""
        use_enum_values = True