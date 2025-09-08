"""Script and DialogueBlock models for multi-voice podcast dialogue."""

from datetime import datetime
from enum import Enum
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator


class Speaker(str, Enum):
    """Available speakers."""
    HOST = "host"
    CLARA = "clara" 
    ANALYST = "analyst"
    SKEPTIC = "skeptic"


class Style(str, Enum):
    """Available speaking styles."""
    ENERGETIC = "energetic"
    PLAYFUL = "playful"
    CALM = "calm"
    PROBING = "probing"
    NEUTRAL = "neutral"


class Act(int, Enum):
    """Script act numbers."""
    HOOK = 1
    CORE = 2
    TAKEAWAYS = 3


class ScriptMeta(BaseModel):
    """Metadata for the script."""
    title: str = Field(..., max_length=200, description="Script title")
    duration_target: int = Field(
        ..., 
        ge=600, 
        le=1200, 
        description="Target duration in seconds"
    )
    act_count: int = Field(3, description="Number of acts (always 3)")


class DialogueBlock(BaseModel):
    """Individual speaking turn within a script."""
    
    speaker: Speaker = Field(..., description="Speaker identifier")
    style: Style = Field(..., description="Style annotation")
    text: str = Field(
        ..., 
        max_length=300, 
        description="Spoken text content"
    )
    act: Act = Field(..., description="Act number (1=hook, 2=core, 3=takeaways)")
    beat_id: Optional[str] = Field(None, description="Reference to outline beat")
    word_count: Optional[int] = Field(
        None, 
        ge=5, 
        le=60, 
        description="Word count (5-60 words)"
    )
    duration_estimate_seconds: Optional[float] = Field(
        None, 
        ge=2.0, 
        le=30.0, 
        description="Estimated speaking duration"
    )

    @field_validator('text')
    @classmethod
    def validate_text_content(cls, v: str) -> str:
        """Validate text content meets requirements."""
        if not v.strip():
            raise ValueError("Text cannot be empty")
        
        # Basic word count validation (rough estimate)
        word_count = len(v.split())
        if word_count < 2:
            raise ValueError("Text must contain at least 2 words")
        if word_count > 80:  # Allow some buffer over 60 for edge cases
            raise ValueError("Text cannot exceed 80 words")
        
        return v.strip()

    @model_validator(mode='after')
    def validate_speaker_style_combination(self) -> 'DialogueBlock':
        """Validate speaker-style combinations are appropriate."""
        # Define preferred styles for each speaker
        speaker_preferred_styles = {
            Speaker.HOST: [Style.ENERGETIC, Style.NEUTRAL],
            Speaker.CLARA: [Style.PLAYFUL, Style.ENERGETIC], 
            Speaker.ANALYST: [Style.CALM, Style.NEUTRAL],
            Speaker.SKEPTIC: [Style.PROBING, Style.CALM]
        }
        
        preferred = speaker_preferred_styles.get(self.speaker, [])
        if preferred and self.style not in preferred:
            # Allow but warn - not a hard validation error
            pass
        
        return self

    def estimate_duration(self) -> float:
        """Estimate speaking duration based on text length."""
        if self.duration_estimate_seconds:
            return self.duration_estimate_seconds
        
        # Rough estimate: 150 words per minute = 2.5 words per second
        word_count = len(self.text.split())
        estimated_seconds = word_count / 2.5
        
        # Add style-based adjustments
        style_multipliers = {
            Style.ENERGETIC: 0.9,  # Faster
            Style.PLAYFUL: 1.0,    # Normal
            Style.CALM: 1.2,       # Slower
            Style.PROBING: 1.1,    # Slightly slower
            Style.NEUTRAL: 1.0     # Normal
        }
        
        multiplier = style_multipliers.get(self.style, 1.0)
        return max(2.0, min(30.0, estimated_seconds * multiplier))


class Script(BaseModel):
    """Multi-voice dialogue structure representing the complete podcast episode."""
    
    episode_id: UUID = Field(..., description="Reference to parent Episode")
    meta: ScriptMeta = Field(..., description="Script metadata")
    blocks: List[DialogueBlock] = Field(
        ..., 
        min_length=1, 
        description="List of dialogue blocks"
    )
    word_count: Optional[int] = Field(
        None, 
        ge=1000, 
        le=2500, 
        description="Total word count across all blocks"
    )
    generated_at: Optional[datetime] = Field(
        None, 
        description="Timestamp of script generation"
    )
    model_version: Optional[str] = Field(
        None, 
        description="OpenAI model used for generation"
    )
    prompt_version: Optional[str] = Field(
        None, 
        description="POML template version identifier"
    )

    @model_validator(mode='after')
    def validate_script_constraints(self) -> 'Script':
        """Validate script meets all content requirements."""
        if not self.blocks:
            raise ValueError("Script must contain at least one dialogue block")
        
        # Calculate actual word count if not provided
        if self.word_count is None:
            total_words = sum(len(block.text.split()) for block in self.blocks)
            self.word_count = total_words
        
        # Validate Clara sass quota (minimum playful blocks)
        clara_blocks = [b for b in self.blocks if b.speaker == Speaker.CLARA]
        if clara_blocks:
            playful_clara_blocks = [
                b for b in clara_blocks if b.style == Style.PLAYFUL
            ]
            sass_ratio = len(playful_clara_blocks) / len(clara_blocks)
            
            # Minimum 15% of Clara blocks should be playful (sass quota)
            if sass_ratio < 0.15:
                raise ValueError(
                    f"Clara sass quota not met: {sass_ratio:.2%} < 15% playful blocks"
                )
        
        # Validate act distribution
        acts_present = set(block.act for block in self.blocks)
        if len(acts_present) < 2:
            raise ValueError("Script must span at least 2 acts")
        
        return self

    def get_speaker_distribution(self) -> dict[Speaker, float]:
        """Calculate speaking time distribution across speakers."""
        speaker_word_counts = {}
        total_words = 0
        
        for block in self.blocks:
            words = len(block.text.split())
            speaker_word_counts[block.speaker] = (
                speaker_word_counts.get(block.speaker, 0) + words
            )
            total_words += words
        
        return {
            speaker: count / total_words 
            for speaker, count in speaker_word_counts.items()
        }

    def get_sass_ratio(self) -> float:
        """Calculate Clara's sass ratio (proportion of playful blocks)."""
        clara_blocks = [b for b in self.blocks if b.speaker == Speaker.CLARA]
        if not clara_blocks:
            return 0.0
        
        playful_blocks = [
            b for b in clara_blocks if b.style == Style.PLAYFUL
        ]
        return len(playful_blocks) / len(clara_blocks)

    def estimate_total_duration(self) -> float:
        """Estimate total script duration in seconds."""
        return sum(block.estimate_duration() for block in self.blocks)

    class Config:
        """Pydantic configuration."""
        use_enum_values = True