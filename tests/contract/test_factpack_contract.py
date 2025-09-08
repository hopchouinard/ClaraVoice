"""Contract tests for FactPack and CoreClaim model schema validation."""

import pytest
from datetime import datetime
from pydantic import ValidationError
from src.models.fact_pack import FactPack, CoreClaim, KeyTerm, ConcreteExample


class TestFactPackContract:
    """Test FactPack model contract against JSON schema requirements."""

    def test_factpack_required_fields(self):
        """Test that FactPack requires all mandatory fields."""
        with pytest.raises(ValidationError) as exc_info:
            FactPack()
        
        errors = exc_info.value.errors()
        required_fields = {error['loc'][0] for error in errors if error['type'] == 'missing'}
        
        expected_required = {'episode_id', 'claims', 'terms', 'examples', 'must_not_change'}
        assert expected_required.issubset(required_fields)

    def test_factpack_valid_creation(self):
        """Test FactPack creation with valid data."""
        valid_data = {
            'episode_id': '123e4567-e89b-12d3-a456-426614174000',
            'source_summary': 'A training document about context in AI systems.',
            'claims': [
                {
                    'id': 'claim_1',
                    'text': 'Context is crucial for AI system performance.',
                    'priority': 'critical',
                    'category': 'principle',
                    'source_line': 15
                }
            ],
            'terms': [
                {
                    'term': 'Context Window',
                    'definition': 'The amount of text an AI model can process at once.'
                }
            ],
            'examples': [
                {
                    'type': 'good',
                    'description': 'Providing relevant background information before asking questions.'
                }
            ],
            'must_not_change': [
                'Context is king in AI interactions.'
            ],
            'extracted_at': datetime(2025, 9, 7, 12, 0, 0),
            'extraction_confidence': 0.95
        }
        
        factpack = FactPack(**valid_data)
        assert str(factpack.episode_id) == valid_data['episode_id']
        assert len(factpack.claims) == 1
        assert len(factpack.terms) == 1


class TestCoreClaimContract:
    """Test CoreClaim model contract against JSON schema requirements."""

    def test_coreclaim_required_fields(self):
        """Test that CoreClaim requires all mandatory fields."""
        with pytest.raises(ValidationError) as exc_info:
            CoreClaim()
        
        errors = exc_info.value.errors()
        required_fields = {error['loc'][0] for error in errors if error['type'] == 'missing'}
        
        expected_required = {'id', 'text', 'priority', 'category'}
        assert expected_required.issubset(required_fields)

    def test_coreclaim_valid_priorities(self):
        """Test CoreClaim accepts valid priority values."""
        valid_priorities = ['critical', 'important', 'supporting']
        
        for priority in valid_priorities:
            claim_data = {
                'id': 'test_claim',
                'text': 'This is a test claim.',
                'priority': priority,
                'category': 'principle'
            }
            
            claim = CoreClaim(**claim_data)
            assert claim.priority == priority

    def test_coreclaim_invalid_priority(self):
        """Test CoreClaim rejects invalid priority values."""
        invalid_data = {
            'id': 'test_claim',
            'text': 'This is a test claim.',
            'priority': 'invalid_priority',
            'category': 'principle'
        }
        
        with pytest.raises(ValidationError) as exc_info:
            CoreClaim(**invalid_data)
        
        assert any('priority' in str(error) for error in exc_info.value.errors())

    def test_coreclaim_valid_categories(self):
        """Test CoreClaim accepts valid category values."""
        valid_categories = ['principle', 'example', 'process', 'outcome']
        
        for category in valid_categories:
            claim_data = {
                'id': 'test_claim',
                'text': 'This is a test claim.',
                'priority': 'critical',
                'category': category
            }
            
            claim = CoreClaim(**claim_data)
            assert claim.category == category

    def test_coreclaim_invalid_category(self):
        """Test CoreClaim rejects invalid category values."""
        invalid_data = {
            'id': 'test_claim',
            'text': 'This is a test claim.',
            'priority': 'critical',
            'category': 'invalid_category'
        }
        
        with pytest.raises(ValidationError) as exc_info:
            CoreClaim(**invalid_data)
        
        assert any('category' in str(error) for error in exc_info.value.errors())

    def test_coreclaim_text_length(self):
        """Test CoreClaim enforces text length limits (max 200 chars)."""
        long_text = 'This is a very long claim text that exceeds the maximum allowed length of 200 characters for a core claim and should cause a validation error when creating the CoreClaim instance. This text is now definitely over 200 characters long.'
        
        invalid_data = {
            'id': 'test_claim',
            'text': long_text,  # Over 200 characters
            'priority': 'critical',
            'category': 'principle'
        }
        
        with pytest.raises(ValidationError) as exc_info:
            CoreClaim(**invalid_data)


class TestKeyTermContract:
    """Test KeyTerm model contract against JSON schema requirements."""

    def test_keyterm_required_fields(self):
        """Test that KeyTerm requires all mandatory fields."""
        with pytest.raises(ValidationError) as exc_info:
            KeyTerm()
        
        errors = exc_info.value.errors()
        required_fields = {error['loc'][0] for error in errors if error['type'] == 'missing'}
        
        expected_required = {'term', 'definition'}
        assert expected_required.issubset(required_fields)

    def test_keyterm_valid_creation(self):
        """Test KeyTerm creation with valid data."""
        valid_data = {
            'term': 'Machine Learning',
            'definition': 'A method of data analysis that automates analytical model building.'
        }
        
        term = KeyTerm(**valid_data)
        assert term.term == valid_data['term']
        assert term.definition == valid_data['definition']

    def test_keyterm_length_limits(self):
        """Test KeyTerm enforces length limits (term: 100 chars, definition: 300 chars)."""
        # Test term length limit
        long_term = 'A' * 101  # Over 100 characters
        
        with pytest.raises(ValidationError) as exc_info:
            KeyTerm(term=long_term, definition='Valid definition')
        
        # Test definition length limit  
        long_definition = 'A' * 301  # Over 300 characters
        
        with pytest.raises(ValidationError) as exc_info:
            KeyTerm(term='Valid Term', definition=long_definition)


class TestConcreteExampleContract:
    """Test ConcreteExample model contract against JSON schema requirements."""

    def test_example_required_fields(self):
        """Test that ConcreteExample requires all mandatory fields."""
        with pytest.raises(ValidationError) as exc_info:
            ConcreteExample()
        
        errors = exc_info.value.errors()
        required_fields = {error['loc'][0] for error in errors if error['type'] == 'missing'}
        
        expected_required = {'type', 'description'}
        assert expected_required.issubset(required_fields)

    def test_example_valid_types(self):
        """Test ConcreteExample accepts valid type values."""
        valid_types = ['good', 'bad', 'neutral']
        
        for example_type in valid_types:
            example_data = {
                'type': example_type,
                'description': 'This is an example description.'
            }
            
            example = ConcreteExample(**example_data)
            assert example.type == example_type

    def test_example_invalid_type(self):
        """Test ConcreteExample rejects invalid type values."""
        invalid_data = {
            'type': 'invalid_type',
            'description': 'This is an example description.'
        }
        
        with pytest.raises(ValidationError) as exc_info:
            ConcreteExample(**invalid_data)
        
        assert any('type' in str(error) for error in exc_info.value.errors())

    def test_example_description_length(self):
        """Test ConcreteExample enforces description length limit (max 400 chars)."""
        long_description = 'A' * 401  # Over 400 characters
        
        invalid_data = {
            'type': 'good',
            'description': long_description
        }
        
        with pytest.raises(ValidationError) as exc_info:
            ConcreteExample(**invalid_data)
        
        assert any('description' in str(error) for error in exc_info.value.errors())