"""Outline, Act, and Beat models for podcast structure."""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator


class Speaker(str, Enum):
    """Available speakers."""
    HOST = "host"
    CLARA = "clara"
    ANALYST = "analyst"
    SKEPTIC = "skeptic"


class ActName(str, Enum):
    """Act names."""
    HOOK = "hook"
    CORE = "core"
    TAKEAWAYS = "takeaways"


class Beat(BaseModel):
    """Individual story beat within an act."""
    
    id: str = Field(..., description="Unique beat identifier")
    act_number: int = Field(
        ...,
        ge=1,
        le=3,
        description="Act number (1, 2, or 3)"
    )
    goal: str = Field(
        ...,
        max_length=150,
        description="Beat objective"
    )
    primary_speaker: Speaker = Field(
        ...,
        description="Primary speaker for this beat"
    )
    supporting_speakers: Optional[List[Speaker]] = Field(
        None,
        description="Additional speakers"
    )
    facts: List[str] = Field(
        ...,
        min_length=1,
        description="Fact IDs referenced in this beat"
    )
    notes: Optional[str] = Field(
        None,
        max_length=300,
        description="Additional production notes"
    )
    duration_target_seconds: Optional[int] = Field(
        None,
        ge=30,
        le=180,
        description="Target duration for this beat"
    )

    @field_validator('goal', 'notes')
    @classmethod
    def validate_text_fields(cls, v: Optional[str]) -> Optional[str]:
        """Validate text fields are not empty if provided."""
        if v is not None and not v.strip():
            raise ValueError("Text field cannot be empty")
        return v.strip() if v else v

    @field_validator('supporting_speakers')
    @classmethod
    def validate_supporting_speakers(cls, v: Optional[List[Speaker]]) -> Optional[List[Speaker]]:
        """Validate supporting speakers are valid."""
        if v is None:
            return v
        
        # Convert string values to Speaker enum if needed
        validated_speakers = []
        for speaker in v:
            if isinstance(speaker, str):
                try:
                    validated_speakers.append(Speaker(speaker))
                except ValueError:
                    raise ValueError(f"Invalid speaker: {speaker}")
            else:
                validated_speakers.append(speaker)
        
        return validated_speakers

    @model_validator(mode='after')
    def validate_speaker_relationships(self) -> 'Beat':
        """Validate speaker relationships are logical."""
        if self.supporting_speakers:
            # Primary speaker shouldn't be in supporting speakers
            if self.primary_speaker in self.supporting_speakers:
                raise ValueError("Primary speaker cannot also be a supporting speaker")
        
        return self


class Act(BaseModel):
    """Structural act within the podcast outline."""
    
    number: int = Field(
        ...,
        ge=1,
        le=3,
        description="Act number (1, 2, or 3)"
    )
    name: ActName = Field(..., description="Act name")
    goal: str = Field(
        ...,
        max_length=200,
        description="Act objective"
    )
    beats: List[Beat] = Field(
        ...,
        description="Beats within this act"
    )
    duration_target_seconds: Optional[int] = Field(
        None,
        ge=180,
        le=600,
        description="Target duration for this act"
    )

    @field_validator('goal')
    @classmethod
    def validate_goal(cls, v: str) -> str:
        """Validate goal is not empty."""
        if not v.strip():
            raise ValueError("Goal cannot be empty")
        return v.strip()

    @model_validator(mode='after')
    def validate_act_consistency(self) -> 'Act':
        """Validate act internal consistency."""
        # All beats should belong to this act
        for beat in self.beats:
            if beat.act_number != self.number:
                raise ValueError(
                    f"Beat {beat.id} has act_number {beat.act_number} "
                    f"but belongs to act {self.number}"
                )
        
        return self


class Outline(BaseModel):
    """Complete podcast episode outline structure."""
    
    episode_id: UUID = Field(..., description="Reference to parent Episode")
    acts: List[Act] = Field(
        ...,
        min_length=3,
        max_length=3,
        description="Exactly 3 acts"
    )
    total_beats: Optional[int] = Field(
        None,
        ge=1,
        description="Total number of beats across all acts"
    )
    speaker_distribution: Optional[Dict[Speaker, float]] = Field(
        None,
        description="Expected speaking time distribution"
    )
    fact_coverage: Optional[Dict[str, List[str]]] = Field(
        None,
        description="Mapping of fact IDs to beat IDs that reference them"
    )
    created_at: Optional[datetime] = Field(
        None,
        description="Outline creation timestamp"
    )
    model_version: Optional[str] = Field(
        None,
        description="Model used for outline generation"
    )

    @model_validator(mode='after')
    def validate_outline_structure(self) -> 'Outline':
        """Validate outline meets structural requirements."""
        if len(self.acts) != 3:
            raise ValueError("Outline must contain exactly 3 acts")
        
        # Validate act numbers are 1, 2, 3
        act_numbers = [act.number for act in self.acts]
        if sorted(act_numbers) != [1, 2, 3]:
            raise ValueError("Acts must be numbered 1, 2, 3")
        
        # Calculate total beats if not provided
        if self.total_beats is None:
            total = sum(len(act.beats) for act in self.acts)
            self.total_beats = total
        
        # Validate speaker distribution percentages sum to ~1.0
        if self.speaker_distribution:
            total_percentage = sum(self.speaker_distribution.values())
            if not (0.95 <= total_percentage <= 1.05):  # Allow 5% tolerance
                raise ValueError(
                    f"Speaker distribution should sum to 1.0, got {total_percentage}"
                )
        
        return self

    def get_beats_by_speaker(self, speaker: Speaker) -> List[Beat]:
        """Get all beats where speaker is primary."""
        beats = []
        for act in self.acts:
            for beat in act.beats:
                if beat.primary_speaker == speaker:
                    beats.append(beat)
        return beats

    def get_act_by_number(self, number: int) -> Optional[Act]:
        """Get act by number."""
        for act in self.acts:
            if act.number == number:
                return act
        return None

    def estimate_total_duration(self) -> int:
        """Estimate total outline duration in seconds."""
        total = 0
        for act in self.acts:
            if act.duration_target_seconds:
                total += act.duration_target_seconds
            else:
                # Fallback: sum beat durations or estimate
                act_total = 0
                for beat in act.beats:
                    if beat.duration_target_seconds:
                        act_total += beat.duration_target_seconds
                    else:
                        act_total += 90  # Default 90 seconds per beat
                total += act_total
        
        return total

    class Config:
        """Pydantic configuration."""
        use_enum_values = True