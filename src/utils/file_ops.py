"""File operations and utilities for ClaraVoice."""

import json
import yaml
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from datetime import datetime

import blake3
from pydantic import BaseModel

from ..models.cache import CacheEntry, CacheEntryType
from ..models.manifest import Manifest, ContentEntry, ContentType


class FileOperations:
    """File operations with caching and validation support."""
    
    def __init__(self, project_root: Path):
        """Initialize file operations with project root."""
        self.project_root = Path(project_root)
        self.cache_dir = self.project_root / ".claravoice" / "cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def compute_content_hash(self, content: Union[str, bytes]) -> str:
        """Compute blake3 hash of content."""
        if isinstance(content, str):
            content = content.encode('utf-8')
        
        hasher = blake3.blake3()
        hasher.update(content)
        return hasher.hexdigest()
    
    def compute_file_hash(self, file_path: Path) -> str:
        """Compute blake3 hash of file content."""
        hasher = blake3.blake3()
        with open(file_path, 'rb') as f:
            while chunk := f.read(8192):
                hasher.update(chunk)
        return hasher.hexdigest()
    
    def read_text_file(self, file_path: Path) -> str:
        """Read text file content."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            raise IOError(f"Failed to read file {file_path}: {e}")
    
    def write_text_file(self, file_path: Path, content: str) -> None:
        """Write text content to file."""
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
        except Exception as e:
            raise IOError(f"Failed to write file {file_path}: {e}")
    
    def read_json_file(self, file_path: Path) -> Dict[str, Any]:
        """Read and parse JSON file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in file {file_path}: {e}")
        except Exception as e:
            raise IOError(f"Failed to read JSON file {file_path}: {e}")
    
    def write_json_file(self, file_path: Path, data: Dict[str, Any], pretty: bool = True) -> None:
        """Write data to JSON file."""
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, 'w', encoding='utf-8') as f:
                if pretty:
                    json.dump(data, f, indent=2, ensure_ascii=False, default=str)
                else:
                    json.dump(data, f, ensure_ascii=False, default=str)
        except Exception as e:
            raise IOError(f"Failed to write JSON file {file_path}: {e}")
    
    def read_yaml_file(self, file_path: Path) -> Dict[str, Any]:
        """Read and parse YAML file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in file {file_path}: {e}")
        except Exception as e:
            raise IOError(f"Failed to read YAML file {file_path}: {e}")
    
    def write_yaml_file(self, file_path: Path, data: Dict[str, Any]) -> None:
        """Write data to YAML file."""
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, 'w', encoding='utf-8') as f:
                yaml.safe_dump(data, f, indent=2, default_flow_style=False)
        except Exception as e:
            raise IOError(f"Failed to write YAML file {file_path}: {e}")
    
    def load_pydantic_model(self, file_path: Path, model_class: type[BaseModel]) -> BaseModel:
        """Load and validate Pydantic model from JSON file."""
        data = self.read_json_file(file_path)
        try:
            return model_class(**data)
        except Exception as e:
            raise ValueError(f"Failed to validate {model_class.__name__} from {file_path}: {e}")
    
    def save_pydantic_model(self, model: BaseModel, file_path: Path, pretty: bool = True) -> None:
        """Save Pydantic model to JSON file."""
        data = model.model_dump(mode='json')
        self.write_json_file(file_path, data, pretty=pretty)
    
    def get_content_type(self, file_path: Path) -> ContentType:
        """Determine content type from file extension."""
        suffix = file_path.suffix.lower()
        
        mapping = {
            '.md': ContentType.MARKDOWN,
            '.markdown': ContentType.MARKDOWN,
            '.wav': ContentType.AUDIO,
            '.mp3': ContentType.AUDIO,
            '.flac': ContentType.AUDIO,
            '.json': ContentType.JSON,
            '.yaml': ContentType.CONFIG,
            '.yml': ContentType.CONFIG,
            '.toml': ContentType.CONFIG,
        }
        
        return mapping.get(suffix, ContentType.CONFIG)
    
    def create_content_entry(self, file_path: Path) -> ContentEntry:
        """Create ContentEntry from file."""
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Make path relative to project root
        relative_path = file_path.relative_to(self.project_root)
        
        stat = file_path.stat()
        content_hash = self.compute_file_hash(file_path)
        content_type = self.get_content_type(file_path)
        
        return ContentEntry(
            path=str(relative_path),
            content_type=content_type,
            content_hash=content_hash,
            size_bytes=stat.st_size,
            created_at=datetime.fromtimestamp(stat.st_ctime),
            modified_at=datetime.fromtimestamp(stat.st_mtime)
        )
    
    def create_cache_entry(
        self,
        content: Union[str, bytes, Path],
        entry_type: CacheEntryType,
        cache_filename: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        expires_at: Optional[datetime] = None
    ) -> CacheEntry:
        """Create cache entry from content."""
        
        # Handle different content types
        if isinstance(content, Path):
            # Content is a file to cache
            source_file = content
            content_hash = self.compute_file_hash(source_file)
            file_content = source_file.read_bytes()
        else:
            # Content is data to cache
            if isinstance(content, str):
                file_content = content.encode('utf-8')
            else:
                file_content = content
            content_hash = self.compute_content_hash(file_content)
        
        # Determine cache filename
        if cache_filename is None:
            extension = self._get_cache_extension(entry_type)
            cache_filename = f"{content_hash}.{extension}"
        
        cache_path = self.cache_dir / cache_filename
        
        # Write content to cache
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_bytes(file_content)
        
        # Create cache entry
        now = datetime.now()
        return CacheEntry(
            content_hash=content_hash,
            entry_type=entry_type,
            file_path=str(cache_path),
            size_bytes=len(file_content),
            created_at=now,
            accessed_at=now,
            access_count=0,
            metadata=metadata,
            expires_at=expires_at
        )
    
    def _get_cache_extension(self, entry_type: CacheEntryType) -> str:
        """Get file extension for cache entry type."""
        mapping = {
            CacheEntryType.FACT_EXTRACTION: "json",
            CacheEntryType.OUTLINE_GENERATION: "json",
            CacheEntryType.SCRIPT_GENERATION: "json",
            CacheEntryType.TTS_AUDIO: "wav",
            CacheEntryType.AUDIO_PROCESSING: "wav",
            CacheEntryType.MANIFEST: "json"
        }
        return mapping.get(entry_type, "dat")
    
    def find_files(self, pattern: str, recursive: bool = True) -> List[Path]:
        """Find files matching pattern."""
        if recursive:
            return list(self.project_root.rglob(pattern))
        else:
            return list(self.project_root.glob(pattern))
    
    def clean_cache(self, max_age_days: int = 30) -> int:
        """Remove old cache files and return count of removed files."""
        if not self.cache_dir.exists():
            return 0
        
        cutoff_time = datetime.now().timestamp() - (max_age_days * 24 * 3600)
        removed_count = 0
        
        for cache_file in self.cache_dir.rglob("*"):
            if cache_file.is_file() and cache_file.stat().st_mtime < cutoff_time:
                try:
                    cache_file.unlink()
                    removed_count += 1
                except OSError:
                    pass  # Ignore files we can't remove
        
        return removed_count
    
    def ensure_directory(self, dir_path: Path) -> None:
        """Ensure directory exists."""
        dir_path.mkdir(parents=True, exist_ok=True)
    
    def safe_filename(self, name: str) -> str:
        """Convert string to safe filename."""
        # Remove/replace unsafe characters
        unsafe_chars = '<>:"/\\|?*'
        safe_name = name
        
        for char in unsafe_chars:
            safe_name = safe_name.replace(char, '_')
        
        # Remove leading/trailing dots and spaces
        safe_name = safe_name.strip('. ')
        
        # Limit length
        if len(safe_name) > 255:
            safe_name = safe_name[:252] + "..."
        
        return safe_name or "unnamed"