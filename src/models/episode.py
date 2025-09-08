"""Episode model for podcast production tracking."""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class EpisodeStatus(str, Enum):
    """Episode production status."""
    DRAFT = "draft"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class PresetId(str, Enum):
    """Available episode presets."""
    DEFAULT = "default"
    BEGINNER_FRIENDLY = "beginner-friendly"
    EXPERT_PACED = "expert-paced"


class Speaker(str, Enum):
    """Available speakers."""
    HOST = "host"
    CLARA = "clara"
    ANALYST = "analyst"
    SKEPTIC = "skeptic"


class QualityMetrics(BaseModel):
    """Audio quality measurements."""
    lufs: Optional[float] = Field(None, description="Loudness Units relative to Full Scale")
    peak_db: Optional[float] = Field(None, description="Peak level in dB")
    duration_actual_seconds: Optional[int] = Field(None, description="Actual episode duration")


class Episode(BaseModel):
    """Complete podcast production unit containing all metadata and production artifacts."""
    
    id: UUID = Field(..., description="Unique identifier")
    title: str = Field(..., max_length=200, description="Episode title")
    content_hash: str = Field(
        ..., 
        pattern=r"^[0-9a-f]{64}$",
        description="blake3 hash of source markdown + preset + versions"
    )
    source_path: str = Field(..., description="Path to source markdown file")
    preset_id: PresetId = Field(..., description="Episode preset identifier")
    duration_target_seconds: Optional[int] = Field(
        None, 
        ge=600, 
        le=1200, 
        description="Target episode duration (10-20 minutes)"
    )
    created_at: Optional[datetime] = Field(None, description="ISO timestamp of creation")
    updated_at: Optional[datetime] = Field(None, description="ISO timestamp of last modification")
    status: EpisodeStatus = Field(..., description="Production status")
    speakers_used: Optional[List[Speaker]] = Field(
        None, 
        description="List of speaker identifiers used in this episode"
    )
    quality_metrics: Optional[QualityMetrics] = Field(
        None, 
        description="Audio quality measurements"
    )

    @field_validator('speakers_used')
    @classmethod
    def validate_speakers(cls, v: Optional[List[Speaker]]) -> Optional[List[Speaker]]:
        """Validate speakers are valid values."""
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

    def can_transition_to(self, new_status: EpisodeStatus) -> bool:
        """Check if episode can transition to new status."""
        valid_transitions = {
            EpisodeStatus.DRAFT: [EpisodeStatus.PROCESSING],
            EpisodeStatus.PROCESSING: [EpisodeStatus.COMPLETED, EpisodeStatus.FAILED],
            EpisodeStatus.COMPLETED: [],  # Final state
            EpisodeStatus.FAILED: [EpisodeStatus.PROCESSING]  # Can retry
        }
        
        return new_status in valid_transitions.get(self.status, [])

    def transition_to(self, new_status: EpisodeStatus) -> 'Episode':
        """Transition episode to new status."""
        if not self.can_transition_to(new_status):
            raise ValueError(
                f"Cannot transition from {self.status} to {new_status}"
            )
        
        # Create updated copy
        updated_data = self.model_dump()
        updated_data['status'] = new_status
        updated_data['updated_at'] = datetime.now()
        
        return Episode(**updated_data)

    class Config:
        """Pydantic configuration."""
        use_enum_values = True