"""Manifest and ContentEntry models for project content tracking."""

from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator


class ContentType(str, Enum):
    """Content type classification."""
    MARKDOWN = "markdown"
    AUDIO = "audio"
    JSON = "json"
    CONFIG = "config"
    CACHE = "cache"


class ContentEntry(BaseModel):
    """Individual content item in the manifest."""
    
    path: str = Field(..., description="Relative path to content file")
    content_type: ContentType = Field(..., description="Type of content")
    content_hash: str = Field(
        ...,
        pattern=r"^[0-9a-f]{64}$",
        description="blake3 hash of file content"
    )
    size_bytes: int = Field(
        ...,
        ge=0,
        description="File size in bytes"
    )
    created_at: datetime = Field(..., description="File creation timestamp")
    modified_at: datetime = Field(..., description="File modification timestamp")
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional content-specific metadata"
    )

    @field_validator('path')
    @classmethod
    def validate_path(cls, v: str) -> str:
        """Validate path format."""
        if not v.strip():
            raise ValueError("Path cannot be empty")
        
        # Ensure relative path (no leading slash)
        clean_path = v.strip().lstrip('/')
        if not clean_path:
            raise ValueError("Path cannot be just slashes")
        
        # Validate path doesn't contain dangerous elements
        if '..' in clean_path or '~' in clean_path:
            raise ValueError("Path cannot contain '..' or '~'")
        
        return clean_path

    @field_validator('created_at', 'modified_at')
    @classmethod
    def validate_timestamps(cls, v: datetime) -> datetime:
        """Validate timestamps are reasonable."""
        # Don't allow timestamps too far in the future
        if v.year > 2100:
            raise ValueError("Timestamp cannot be more than 75 years in the future")
        
        # Don't allow timestamps too far in the past
        if v.year < 2000:
            raise ValueError("Timestamp cannot be before year 2000")
        
        return v

    def is_outdated(self, file_path: Path) -> bool:
        """Check if manifest entry is outdated compared to actual file."""
        if not file_path.exists():
            return True
        
        file_stat = file_path.stat()
        file_modified = datetime.fromtimestamp(file_stat.st_mtime)
        
        # Allow small differences due to filesystem precision
        time_diff = abs((file_modified - self.modified_at).total_seconds())
        return time_diff > 1.0  # More than 1 second difference

    def get_file_extension(self) -> Optional[str]:
        """Get file extension from path."""
        try:
            return Path(self.path).suffix.lower()
        except:
            return None


class Manifest(BaseModel):
    """Project content manifest for tracking and validation."""
    
    project_root: str = Field(..., description="Project root directory path")
    created_at: datetime = Field(..., description="Manifest creation timestamp")
    updated_at: datetime = Field(..., description="Last manifest update")
    version: str = Field(
        "1.0.0",
        pattern=r"^\d+\.\d+\.\d+$",
        description="Manifest format version"
    )
    entries: List[ContentEntry] = Field(
        ...,
        description="List of tracked content entries"
    )
    total_size_bytes: Optional[int] = Field(
        None,
        ge=0,
        description="Total size of all tracked content"
    )
    entry_count: Optional[int] = Field(
        None,
        ge=0,
        description="Number of entries in manifest"
    )

    @field_validator('project_root')
    @classmethod
    def validate_project_root(cls, v: str) -> str:
        """Validate project root path."""
        if not v.strip():
            raise ValueError("Project root cannot be empty")
        return v.strip()

    @field_validator('entries')
    @classmethod
    def validate_unique_paths(cls, v: List[ContentEntry]) -> List[ContentEntry]:
        """Validate all entry paths are unique."""
        paths = [entry.path for entry in v]
        if len(paths) != len(set(paths)):
            raise ValueError("Content entry paths must be unique")
        return v

    def add_entry(self, entry: ContentEntry) -> 'Manifest':
        """Add a new content entry to the manifest."""
        # Check for duplicate paths
        existing_paths = [e.path for e in self.entries]
        if entry.path in existing_paths:
            raise ValueError(f"Entry with path '{entry.path}' already exists")
        
        # Create updated manifest
        updated_entries = self.entries + [entry]
        updated_data = self.model_dump()
        updated_data['entries'] = updated_entries
        updated_data['updated_at'] = datetime.now()
        updated_data['entry_count'] = len(updated_entries)
        updated_data['total_size_bytes'] = sum(e.size_bytes for e in updated_entries)
        
        return Manifest(**updated_data)

    def remove_entry(self, path: str) -> 'Manifest':
        """Remove a content entry from the manifest."""
        updated_entries = [e for e in self.entries if e.path != path]
        
        if len(updated_entries) == len(self.entries):
            raise ValueError(f"Entry with path '{path}' not found")
        
        # Create updated manifest
        updated_data = self.model_dump()
        updated_data['entries'] = updated_entries
        updated_data['updated_at'] = datetime.now()
        updated_data['entry_count'] = len(updated_entries)
        updated_data['total_size_bytes'] = sum(e.size_bytes for e in updated_entries)
        
        return Manifest(**updated_data)

    def get_entry_by_path(self, path: str) -> Optional[ContentEntry]:
        """Find entry by path."""
        for entry in self.entries:
            if entry.path == path:
                return entry
        return None

    def get_entries_by_type(self, content_type: ContentType) -> List[ContentEntry]:
        """Get entries filtered by content type."""
        return [entry for entry in self.entries if entry.content_type == content_type]

    def calculate_totals(self) -> Dict[str, int]:
        """Calculate total size and count statistics."""
        total_size = sum(entry.size_bytes for entry in self.entries)
        total_count = len(self.entries)
        
        type_counts = {}
        for entry in self.entries:
            type_counts[entry.content_type] = type_counts.get(entry.content_type, 0) + 1
        
        return {
            'total_size_bytes': total_size,
            'total_count': total_count,
            'type_counts': type_counts
        }

    class Config:
        """Pydantic configuration."""
        use_enum_values = True