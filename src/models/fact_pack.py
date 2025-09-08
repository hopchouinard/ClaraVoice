"""FactPack and related models for content extraction and validation."""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ClaimPriority(str, Enum):
    """Claim priority levels."""
    CRITICAL = "critical"
    IMPORTANT = "important"
    SUPPORTING = "supporting"


class ClaimCategory(str, Enum):
    """Claim categories."""
    PRINCIPLE = "principle"
    EXAMPLE = "example"
    PROCESS = "process"
    OUTCOME = "outcome"


class ExampleType(str, Enum):
    """Example types."""
    GOOD = "good"
    BAD = "bad"
    NEUTRAL = "neutral"


class CoreClaim(BaseModel):
    """Individual claim extracted from content."""
    
    id: str = Field(..., description="Unique claim identifier")
    text: str = Field(
        ..., 
        max_length=200,
        description="Claim text content"
    )
    priority: ClaimPriority = Field(..., description="Priority level")
    category: ClaimCategory = Field(..., description="Claim category")
    source_line: Optional[int] = Field(
        None,
        ge=1,
        description="Source line number"
    )
    context: Optional[str] = Field(
        None,
        max_length=300,
        description="Additional context"
    )

    @field_validator('text')
    @classmethod
    def validate_text_content(cls, v: str) -> str:
        """Validate text content meets requirements."""
        if not v.strip():
            raise ValueError("Text cannot be empty")
        return v.strip()


class KeyTerm(BaseModel):
    """Key term definition."""
    
    term: str = Field(
        ...,
        max_length=100,
        description="Term name"
    )
    definition: str = Field(
        ...,
        max_length=300,
        description="Term definition"
    )
    aliases: Optional[List[str]] = Field(
        None,
        description="Alternative names"
    )

    @field_validator('term', 'definition')
    @classmethod
    def validate_non_empty(cls, v: str) -> str:
        """Validate content is not empty."""
        if not v.strip():
            raise ValueError("Field cannot be empty")
        return v.strip()


class ConcreteExample(BaseModel):
    """Concrete example from content."""
    
    type: ExampleType = Field(..., description="Example type")
    description: str = Field(
        ...,
        max_length=400,
        description="Example description"
    )
    context: Optional[str] = Field(
        None,
        max_length=200,
        description="Additional context"
    )
    source_line: Optional[int] = Field(
        None,
        ge=1,
        description="Source line number"
    )

    @field_validator('description')
    @classmethod
    def validate_description(cls, v: str) -> str:
        """Validate description content."""
        if not v.strip():
            raise ValueError("Description cannot be empty")
        return v.strip()


class FactPack(BaseModel):
    """Extracted facts and content structure from source material."""
    
    episode_id: UUID = Field(..., description="Reference to parent Episode")
    source_summary: Optional[str] = Field(
        None,
        max_length=500,
        description="Brief summary of source content"
    )
    claims: List[CoreClaim] = Field(
        ...,
        min_length=1,
        description="Extracted core claims"
    )
    terms: List[KeyTerm] = Field(
        ...,
        description="Key terms and definitions"
    )
    examples: List[ConcreteExample] = Field(
        ...,
        description="Concrete examples"
    )
    must_not_change: List[str] = Field(
        ...,
        description="Exact quotes that must be preserved"
    )
    extracted_at: Optional[datetime] = Field(
        None,
        description="Extraction timestamp"
    )
    extraction_confidence: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="AI confidence in extraction quality"
    )
    model_version: Optional[str] = Field(
        None,
        description="Model used for extraction"
    )

    def get_claims_by_priority(self, priority: ClaimPriority) -> List[CoreClaim]:
        """Get claims filtered by priority level."""
        return [claim for claim in self.claims if claim.priority == priority]

    def get_claims_by_category(self, category: ClaimCategory) -> List[CoreClaim]:
        """Get claims filtered by category."""
        return [claim for claim in self.claims if claim.category == category]

    def get_examples_by_type(self, example_type: ExampleType) -> List[ConcreteExample]:
        """Get examples filtered by type."""
        return [example for example in self.examples if example.type == example_type]

    def get_term_by_name(self, term_name: str) -> Optional[KeyTerm]:
        """Find term by name or alias."""
        for term in self.terms:
            if term.term.lower() == term_name.lower():
                return term
            if term.aliases:
                for alias in term.aliases:
                    if alias.lower() == term_name.lower():
                        return term
        return None

    class Config:
        """Pydantic configuration."""
        use_enum_values = True