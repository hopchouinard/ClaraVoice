"""Contract tests for Episode model schema validation."""

import pytest
from datetime import datetime
from pydantic import ValidationError
from src.models.episode import Episode


class TestEpisodeContract:
    """Test Episode model contract against JSON schema requirements."""

    def test_episode_required_fields(self):
        """Test that Episode requires all mandatory fields."""
        # This test MUST fail until Episode model is implemented
        with pytest.raises(ValidationError) as exc_info:
            Episode()
        
        errors = exc_info.value.errors()
        required_fields = {error['loc'][0] for error in errors if error['type'] == 'missing'}
        
        expected_required = {'id', 'title', 'content_hash', 'source_path', 'preset_id', 'status'}
        assert expected_required.issubset(required_fields)

    def test_episode_valid_creation(self):
        """Test Episode creation with valid data."""
        valid_data = {
            'id': '123e4567-e89b-12d3-a456-426614174000',
            'title': 'Test Episode',
            'content_hash': 'a' * 64,  # blake3 hash is 64 chars hex
            'source_path': '/path/to/source.md',
            'preset_id': 'default',
            'duration_target_seconds': 900,  # 15 minutes
            'status': 'draft',
            'speakers_used': ['host', 'clara'],
            'created_at': datetime(2025, 9, 7, 12, 0, 0),
            'updated_at': datetime(2025, 9, 7, 12, 0, 0)
        }
        
        # This should work once Episode model is implemented
        episode = Episode(**valid_data)
        assert str(episode.id) == valid_data['id']
        assert episode.title == valid_data['title']
        assert episode.preset_id == valid_data['preset_id']

    def test_episode_invalid_status(self):
        """Test Episode rejects invalid status values."""
        invalid_data = {
            'id': '123e4567-e89b-12d3-a456-426614174000',
            'title': 'Test Episode',
            'content_hash': 'a' * 64,
            'source_path': '/path/to/source.md',
            'preset_id': 'default',
            'status': 'invalid_status',  # Should be draft/processing/completed/failed
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Episode(**invalid_data)
        
        assert any('status' in str(error) for error in exc_info.value.errors())

    def test_episode_invalid_preset(self):
        """Test Episode rejects invalid preset values."""
        invalid_data = {
            'id': '123e4567-e89b-12d3-a456-426614174000',
            'title': 'Test Episode', 
            'content_hash': 'a' * 64,
            'source_path': '/path/to/source.md',
            'preset_id': 'invalid_preset',  # Should be default/beginner-friendly/expert-paced
            'status': 'draft',
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Episode(**invalid_data)
        
        assert any('preset_id' in str(error) for error in exc_info.value.errors())

    def test_episode_invalid_speakers(self):
        """Test Episode rejects invalid speaker values."""
        invalid_data = {
            'id': '123e4567-e89b-12d3-a456-426614174000',
            'title': 'Test Episode',
            'content_hash': 'a' * 64,
            'source_path': '/path/to/source.md', 
            'preset_id': 'default',
            'status': 'draft',
            'speakers_used': ['invalid_speaker'],  # Should be host/clara/analyst/skeptic
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Episode(**invalid_data)
        
        assert any('speakers_used' in str(error) for error in exc_info.value.errors())

    def test_episode_content_hash_format(self):
        """Test Episode validates content_hash format (64-char hex)."""
        invalid_data = {
            'id': '123e4567-e89b-12d3-a456-426614174000',
            'title': 'Test Episode',
            'content_hash': 'invalid_hash',  # Should be 64-char hex
            'source_path': '/path/to/source.md',
            'preset_id': 'default', 
            'status': 'draft',
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Episode(**invalid_data)
        
        assert any('content_hash' in str(error) for error in exc_info.value.errors())