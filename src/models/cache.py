"""CacheEntry model for content-addressable caching with blake3."""

import blake3
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional, Any, Dict

from pydantic import BaseModel, Field, field_validator


class CacheEntryType(str, Enum):
    """Cache entry type classification."""
    FACT_EXTRACTION = "fact_extraction"
    OUTLINE_GENERATION = "outline_generation"  
    SCRIPT_GENERATION = "script_generation"
    TTS_AUDIO = "tts_audio"
    AUDIO_PROCESSING = "audio_processing"
    MANIFEST = "manifest"


class CacheEntry(BaseModel):
    """Content-addressable cache entry with blake3 hashing."""
    
    content_hash: str = Field(
        ...,
        pattern=r"^[0-9a-f]{64}$",
        description="blake3 hash of cached content"
    )
    entry_type: CacheEntryType = Field(..., description="Type of cached entry")
    file_path: str = Field(..., description="Path to cached file")
    size_bytes: int = Field(
        ...,
        ge=0,
        description="Size of cached content in bytes"
    )
    created_at: datetime = Field(..., description="Cache entry creation time")
    accessed_at: datetime = Field(..., description="Last access time")
    access_count: int = Field(
        0,
        ge=0,
        description="Number of times this entry has been accessed"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional cache-specific metadata"
    )
    expires_at: Optional[datetime] = Field(
        None,
        description="Optional expiration time"
    )

    @field_validator('file_path')
    @classmethod
    def validate_file_path(cls, v: str) -> str:
        """Validate file path format."""
        if not v.strip():
            raise ValueError("File path cannot be empty")
        
        # Ensure path doesn't contain dangerous elements
        clean_path = v.strip()
        if '..' in clean_path:
            raise ValueError("File path cannot contain '..'")
        
        return clean_path

    @field_validator('created_at', 'accessed_at')
    @classmethod
    def validate_timestamps(cls, v: datetime) -> datetime:
        """Validate timestamps are reasonable."""
        if v.year > 2100:
            raise ValueError("Timestamp cannot be more than 75 years in the future")
        if v.year < 2000:
            raise ValueError("Timestamp cannot be before year 2000")
        return v

    @staticmethod
    def compute_content_hash(content: bytes) -> str:
        """Compute blake3 hash of content."""
        hasher = blake3.blake3()
        hasher.update(content)
        return hasher.hexdigest()

    @staticmethod
    def compute_file_hash(file_path: Path) -> str:
        """Compute blake3 hash of file content."""
        hasher = blake3.blake3()
        with open(file_path, 'rb') as f:
            while chunk := f.read(8192):
                hasher.update(chunk)
        return hasher.hexdigest()

    @classmethod
    def from_file(
        cls,
        file_path: Path,
        entry_type: CacheEntryType,
        metadata: Optional[Dict[str, Any]] = None,
        expires_at: Optional[datetime] = None
    ) -> 'CacheEntry':
        """Create cache entry from existing file."""
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        content_hash = cls.compute_file_hash(file_path)
        size_bytes = file_path.stat().st_size
        now = datetime.now()
        
        return cls(
            content_hash=content_hash,
            entry_type=entry_type,
            file_path=str(file_path),
            size_bytes=size_bytes,
            created_at=now,
            accessed_at=now,
            access_count=0,
            metadata=metadata,
            expires_at=expires_at
        )

    def is_expired(self) -> bool:
        """Check if cache entry is expired."""
        if self.expires_at is None:
            return False
        return datetime.now() > self.expires_at

    def is_valid(self) -> bool:
        """Check if cached file exists and hash matches."""
        file_path = Path(self.file_path)
        if not file_path.exists():
            return False
        
        try:
            current_hash = self.compute_file_hash(file_path)
            return current_hash == self.content_hash
        except (IOError, OSError):
            return False

    def touch_access(self) -> 'CacheEntry':
        """Update access time and increment access count."""
        updated_data = self.model_dump()
        updated_data['accessed_at'] = datetime.now()
        updated_data['access_count'] = self.access_count + 1
        
        return CacheEntry(**updated_data)

    def get_age_seconds(self) -> float:
        """Get age of cache entry in seconds."""
        return (datetime.now() - self.created_at).total_seconds()

    def get_time_since_access_seconds(self) -> float:
        """Get time since last access in seconds."""
        return (datetime.now() - self.accessed_at).total_seconds()

    class Config:
        """Pydantic configuration."""
        use_enum_values = True