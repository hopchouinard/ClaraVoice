"""Contract tests for Script and DialogueBlock model schema validation."""

import pytest
from datetime import datetime
from pydantic import ValidationError
from src.models.script import Script, DialogueBlock, ScriptMeta


class TestScriptContract:
    """Test Script model contract against JSON schema requirements."""

    def test_script_required_fields(self):
        """Test that Script requires all mandatory fields."""
        with pytest.raises(ValidationError) as exc_info:
            Script()
        
        errors = exc_info.value.errors()
        required_fields = {error['loc'][0] for error in errors if error['type'] == 'missing'}
        
        expected_required = {'episode_id', 'meta', 'blocks'}
        assert expected_required.issubset(required_fields)

    def test_script_valid_creation(self):
        """Test Script creation with valid data."""
        valid_data = {
            'episode_id': '123e4567-e89b-12d3-a456-426614174000',
            'meta': {
                'title': 'Test Episode Script',
                'duration_target': 900,
                'act_count': 3
            },
            'blocks': [
                {
                    'speaker': 'host',
                    'style': 'energetic', 
                    'text': 'Welcome to today\'s episode!',
                    'act': 1,
                    'word_count': 5,
                    'duration_estimate_seconds': 3.0
                },
                {
                    'speaker': 'clara',
                    'style': 'playful',
                    'text': 'Let\'s dive into the main content now',
                    'act': 2,
                    'word_count': 8,
                    'duration_estimate_seconds': 4.0
                }
            ],
            'word_count': 1500,
            'generated_at': datetime(2025, 9, 7, 12, 0, 0),
            'model_version': 'gpt-4o',
            'prompt_version': 'v2.1'
        }
        
        script = Script(**valid_data)
        assert str(script.episode_id) == valid_data['episode_id']
        assert len(script.blocks) == 2
        assert script.word_count == 1500


class TestDialogueBlockContract:
    """Test DialogueBlock model contract against JSON schema requirements."""

    def test_dialogue_block_required_fields(self):
        """Test that DialogueBlock requires all mandatory fields."""
        with pytest.raises(ValidationError) as exc_info:
            DialogueBlock()
        
        errors = exc_info.value.errors()
        required_fields = {error['loc'][0] for error in errors if error['type'] == 'missing'}
        
        expected_required = {'speaker', 'style', 'text', 'act'}
        assert expected_required.issubset(required_fields)

    def test_dialogue_block_valid_speakers(self):
        """Test DialogueBlock accepts valid speaker values."""
        valid_speakers = ['host', 'clara', 'analyst', 'skeptic']
        
        for speaker in valid_speakers:
            block_data = {
                'speaker': speaker,
                'style': 'energetic',
                'text': 'Test dialogue text here',
                'act': 1,
                'word_count': 5,
                'duration_estimate_seconds': 2.5
            }
            
            block = DialogueBlock(**block_data)
            assert block.speaker == speaker

    def test_dialogue_block_invalid_speaker(self):
        """Test DialogueBlock rejects invalid speaker values."""
        invalid_data = {
            'speaker': 'invalid_speaker',
            'style': 'energetic', 
            'text': 'Test dialogue text',
            'act': 1
        }
        
        with pytest.raises(ValidationError) as exc_info:
            DialogueBlock(**invalid_data)
        
        assert any('speaker' in str(error) for error in exc_info.value.errors())

    def test_dialogue_block_valid_styles(self):
        """Test DialogueBlock accepts valid style values."""
        valid_styles = ['energetic', 'playful', 'calm', 'probing', 'neutral']
        
        for style in valid_styles:
            block_data = {
                'speaker': 'host',
                'style': style,
                'text': 'Test dialogue text here',
                'act': 1,
                'word_count': 5,
                'duration_estimate_seconds': 2.5
            }
            
            block = DialogueBlock(**block_data)
            assert block.style == style

    def test_dialogue_block_invalid_style(self):
        """Test DialogueBlock rejects invalid style values."""
        invalid_data = {
            'speaker': 'host',
            'style': 'invalid_style',
            'text': 'Test dialogue text', 
            'act': 1
        }
        
        with pytest.raises(ValidationError) as exc_info:
            DialogueBlock(**invalid_data)
        
        assert any('style' in str(error) for error in exc_info.value.errors())

    def test_dialogue_block_word_count_limits(self):
        """Test DialogueBlock enforces word count limits (5-60 words)."""
        # Test minimum word count
        invalid_min_data = {
            'speaker': 'host',
            'style': 'energetic',
            'text': 'Hi',  # Too short
            'act': 1,
            'word_count': 1  # Below minimum of 5
        }
        
        with pytest.raises(ValidationError) as exc_info:
            DialogueBlock(**invalid_min_data)
        
        # Test maximum word count
        invalid_max_data = {
            'speaker': 'host', 
            'style': 'energetic',
            'text': 'This is a very long dialogue block with way too many words that exceeds the sixty word limit',
            'act': 1,
            'word_count': 70  # Above maximum of 60
        }
        
        with pytest.raises(ValidationError) as exc_info:
            DialogueBlock(**invalid_max_data)

    def test_dialogue_block_valid_acts(self):
        """Test DialogueBlock accepts valid act values (1, 2, 3)."""
        valid_acts = [1, 2, 3]
        
        for act in valid_acts:
            block_data = {
                'speaker': 'host',
                'style': 'energetic',
                'text': 'Test dialogue text here',
                'act': act,
                'word_count': 5,
                'duration_estimate_seconds': 2.5
            }
            
            block = DialogueBlock(**block_data)
            assert block.act == act

    def test_dialogue_block_invalid_act(self):
        """Test DialogueBlock rejects invalid act values."""
        invalid_data = {
            'speaker': 'host',
            'style': 'energetic',
            'text': 'Test dialogue text',
            'act': 4  # Should be 1, 2, or 3
        }
        
        with pytest.raises(ValidationError) as exc_info:
            DialogueBlock(**invalid_data)
        
        assert any('act' in str(error) for error in exc_info.value.errors())