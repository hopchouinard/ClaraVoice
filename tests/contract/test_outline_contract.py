"""Contract tests for Outline, Act, and Beat model schema validation."""

import pytest
from datetime import datetime
from pydantic import ValidationError
from src.models.outline import Outline, Act, Beat


class TestOutlineContract:
    """Test Outline model contract against JSON schema requirements."""

    def test_outline_required_fields(self):
        """Test that Outline requires all mandatory fields."""
        with pytest.raises(ValidationError) as exc_info:
            Outline()
        
        errors = exc_info.value.errors()
        required_fields = {error['loc'][0] for error in errors if error['type'] == 'missing'}
        
        expected_required = {'episode_id', 'acts'}
        assert expected_required.issubset(required_fields)

    def test_outline_valid_creation(self):
        """Test Outline creation with valid data."""
        valid_data = {
            'episode_id': '123e4567-e89b-12d3-a456-426614174000',
            'acts': [
                {
                    'number': 1,
                    'name': 'hook',
                    'goal': 'Capture audience attention and introduce topic',
                    'beats': [
                        {
                            'id': 'beat_1',
                            'act_number': 1,
                            'goal': 'Opening hook',
                            'primary_speaker': 'host',
                            'facts': ['fact_1', 'fact_2']
                        }
                    ]
                },
                {
                    'number': 2,
                    'name': 'core',
                    'goal': 'Present main content and examples',
                    'beats': []
                },
                {
                    'number': 3,
                    'name': 'takeaways', 
                    'goal': 'Summarize key points and call to action',
                    'beats': []
                }
            ],
            'total_beats': 1,
            'speaker_distribution': {'host': 0.4, 'clara': 0.3, 'analyst': 0.3},
            'fact_coverage': {'fact_1': ['beat_1'], 'fact_2': ['beat_1']}
        }
        
        outline = Outline(**valid_data)
        assert str(outline.episode_id) == valid_data['episode_id']
        assert len(outline.acts) == 3
        assert outline.total_beats == 1

    def test_outline_acts_count(self):
        """Test Outline requires exactly 3 acts."""
        # Test too few acts
        invalid_data = {
            'episode_id': '123e4567-e89b-12d3-a456-426614174000',
            'acts': [
                {
                    'number': 1,
                    'name': 'hook',
                    'goal': 'Test goal',
                    'beats': []
                }
            ]  # Only 1 act, should have 3
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Outline(**invalid_data)
        
        # Test too many acts
        invalid_data_many = {
            'episode_id': '123e4567-e89b-12d3-a456-426614174000',
            'acts': [
                {'number': 1, 'name': 'hook', 'goal': 'Goal 1', 'beats': []},
                {'number': 2, 'name': 'core', 'goal': 'Goal 2', 'beats': []}, 
                {'number': 3, 'name': 'takeaways', 'goal': 'Goal 3', 'beats': []},
                {'number': 4, 'name': 'extra', 'goal': 'Goal 4', 'beats': []}
            ]  # 4 acts, should have exactly 3
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Outline(**invalid_data_many)


class TestActContract:
    """Test Act model contract against JSON schema requirements."""

    def test_act_required_fields(self):
        """Test that Act requires all mandatory fields."""
        with pytest.raises(ValidationError) as exc_info:
            Act()
        
        errors = exc_info.value.errors()
        required_fields = {error['loc'][0] for error in errors if error['type'] == 'missing'}
        
        expected_required = {'number', 'name', 'goal', 'beats'}
        assert expected_required.issubset(required_fields)

    def test_act_valid_numbers(self):
        """Test Act accepts valid number values (1, 2, 3)."""
        valid_numbers = [1, 2, 3]
        
        for number in valid_numbers:
            act_data = {
                'number': number,
                'name': 'hook',
                'goal': 'Test goal',
                'beats': []
            }
            
            act = Act(**act_data)
            assert act.number == number

    def test_act_invalid_number(self):
        """Test Act rejects invalid number values."""
        invalid_data = {
            'number': 4,  # Should be 1, 2, or 3
            'name': 'hook',
            'goal': 'Test goal',
            'beats': []
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Act(**invalid_data)
        
        assert any('number' in str(error) for error in exc_info.value.errors())

    def test_act_valid_names(self):
        """Test Act accepts valid name values."""
        valid_names = ['hook', 'core', 'takeaways']
        
        for name in valid_names:
            act_data = {
                'number': 1,
                'name': name,
                'goal': 'Test goal',
                'beats': []
            }
            
            act = Act(**act_data)
            assert act.name == name

    def test_act_invalid_name(self):
        """Test Act rejects invalid name values."""
        invalid_data = {
            'number': 1,
            'name': 'invalid_name',  # Should be hook/core/takeaways
            'goal': 'Test goal',
            'beats': []
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Act(**invalid_data)
        
        assert any('name' in str(error) for error in exc_info.value.errors())

    def test_act_goal_length(self):
        """Test Act enforces goal length limit (max 200 chars)."""
        long_goal = 'A' * 201  # Over 200 characters
        
        invalid_data = {
            'number': 1,
            'name': 'hook',
            'goal': long_goal,
            'beats': []
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Act(**invalid_data)


class TestBeatContract:
    """Test Beat model contract against JSON schema requirements."""

    def test_beat_required_fields(self):
        """Test that Beat requires all mandatory fields."""
        with pytest.raises(ValidationError) as exc_info:
            Beat()
        
        errors = exc_info.value.errors()
        required_fields = {error['loc'][0] for error in errors if error['type'] == 'missing'}
        
        expected_required = {'id', 'act_number', 'goal', 'primary_speaker', 'facts'}
        assert expected_required.issubset(required_fields)

    def test_beat_valid_act_numbers(self):
        """Test Beat accepts valid act_number values (1, 2, 3)."""
        valid_act_numbers = [1, 2, 3]
        
        for act_number in valid_act_numbers:
            beat_data = {
                'id': 'test_beat',
                'act_number': act_number,
                'goal': 'Test beat goal',
                'primary_speaker': 'host',
                'facts': ['fact_1']
            }
            
            beat = Beat(**beat_data)
            assert beat.act_number == act_number

    def test_beat_invalid_act_number(self):
        """Test Beat rejects invalid act_number values."""
        invalid_data = {
            'id': 'test_beat',
            'act_number': 4,  # Should be 1, 2, or 3
            'goal': 'Test beat goal',
            'primary_speaker': 'host',
            'facts': ['fact_1']
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Beat(**invalid_data)
        
        assert any('act_number' in str(error) for error in exc_info.value.errors())

    def test_beat_valid_speakers(self):
        """Test Beat accepts valid primary_speaker values."""
        valid_speakers = ['host', 'clara', 'analyst', 'skeptic']
        
        for speaker in valid_speakers:
            beat_data = {
                'id': 'test_beat',
                'act_number': 1,
                'goal': 'Test beat goal',
                'primary_speaker': speaker,
                'facts': ['fact_1']
            }
            
            beat = Beat(**beat_data)
            assert beat.primary_speaker == speaker

    def test_beat_invalid_speaker(self):
        """Test Beat rejects invalid primary_speaker values."""
        invalid_data = {
            'id': 'test_beat',
            'act_number': 1,
            'goal': 'Test beat goal',
            'primary_speaker': 'invalid_speaker',
            'facts': ['fact_1']
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Beat(**invalid_data)
        
        assert any('primary_speaker' in str(error) for error in exc_info.value.errors())

    def test_beat_supporting_speakers_validation(self):
        """Test Beat validates supporting_speakers contain only valid speakers."""
        invalid_data = {
            'id': 'test_beat',
            'act_number': 1,
            'goal': 'Test beat goal',
            'primary_speaker': 'host',
            'supporting_speakers': ['invalid_speaker'],  # Should be host/clara/analyst/skeptic
            'facts': ['fact_1']
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Beat(**invalid_data)
        
        assert any('supporting_speakers' in str(error) for error in exc_info.value.errors())

    def test_beat_goal_length(self):
        """Test Beat enforces goal length limit (max 150 chars)."""
        long_goal = 'A' * 151  # Over 150 characters
        
        invalid_data = {
            'id': 'test_beat',
            'act_number': 1,
            'goal': long_goal,
            'primary_speaker': 'host',
            'facts': ['fact_1']
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Beat(**invalid_data)

    def test_beat_notes_length(self):
        """Test Beat enforces notes length limit (max 300 chars)."""
        long_notes = 'A' * 301  # Over 300 characters
        
        invalid_data = {
            'id': 'test_beat',
            'act_number': 1,
            'goal': 'Test goal',
            'primary_speaker': 'host',
            'facts': ['fact_1'],
            'notes': long_notes
        }
        
        with pytest.raises(ValidationError) as exc_info:
            Beat(**invalid_data)