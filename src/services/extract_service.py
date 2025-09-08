"""Extract service for ClaraForge content fact extraction."""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
from uuid import UUID, uuid4

from ..models.episode import Episode
from ..models.fact_pack import FactPack, CoreClaim, KeyTerm, ConcreteExample, ClaimPriority, ClaimCategory, ExampleType
from ..utils import FileOperations, MarkdownProcessor, OpenAIClient, PromptTemplate, OpenAIResponse


class ExtractService:
    """Service for extracting facts from ClaraForge markdown content."""
    
    def __init__(self, project_root: Path, openai_api_key: Optional[str] = None):
        """Initialize extract service.
        
        Args:
            project_root: Project root directory
            openai_api_key: OpenAI API key (uses env var if not provided)
        """
        self.project_root = project_root
        self.file_ops = FileOperations(project_root)
        self.markdown_processor = MarkdownProcessor()
        self.openai_client = OpenAIClient(openai_api_key, project_root)
        
    def extract_facts_from_file(
        self,
        source_path: Path,
        episode_id: Optional[UUID] = None,
        use_cache: bool = True
    ) -> FactPack:
        """Extract facts from a ClaraForge markdown file.
        
        Args:
            source_path: Path to the markdown file
            episode_id: Associated episode ID (generates new one if not provided)
            use_cache: Whether to use OpenAI response caching
            
        Returns:
            FactPack with extracted facts
        """
        # Validate input file
        if not source_path.exists():
            raise FileNotFoundError(f"Source file not found: {source_path}")
        
        if episode_id is None:
            episode_id = uuid4()
        
        # Read and parse markdown content
        try:
            content = self.file_ops.read_text_file(source_path)
            html, metadata, sections = self.markdown_processor.parse_content(content)
        except Exception as e:
            raise ValueError(f"Failed to parse markdown file {source_path}: {e}")
        
        # Extract plain text for AI processing
        plain_text = self.markdown_processor.extract_text_content(content)
        
        if len(plain_text.strip()) < 100:
            raise ValueError("Content too short for fact extraction (minimum 100 characters)")
        
        # Generate source summary
        source_summary = self._generate_source_summary(plain_text, metadata)
        
        # Use OpenAI to extract structured facts
        try:
            ai_response = self.openai_client.extract_facts(
                content=plain_text,
                content_type="markdown",
                use_cache=use_cache
            )
            
            # Parse AI response
            facts_data = self._parse_ai_response(ai_response)
            
        except Exception as e:
            raise RuntimeError(f"AI fact extraction failed: {e}")
        
        # Create FactPack
        fact_pack = FactPack(
            episode_id=episode_id,
            source_summary=source_summary,
            claims=facts_data['claims'],
            terms=facts_data['terms'], 
            examples=facts_data['examples'],
            must_not_change=facts_data['must_not_change'],
            extracted_at=datetime.now(),
            extraction_confidence=facts_data.get('confidence', 0.8),
            model_version=ai_response.model
        )
        
        return fact_pack
    
    def extract_and_save(
        self,
        source_path: Path,
        output_path: Optional[Path] = None,
        episode_id: Optional[UUID] = None,
        use_cache: bool = True
    ) -> Path:
        """Extract facts and save to JSON file.
        
        Args:
            source_path: Path to the markdown file
            output_path: Output path for fact pack JSON (auto-generated if not provided)
            episode_id: Associated episode ID
            use_cache: Whether to use OpenAI response caching
            
        Returns:
            Path to the saved fact pack file
        """
        # Extract facts
        fact_pack = self.extract_facts_from_file(source_path, episode_id, use_cache)
        
        # Generate output path if not provided
        if output_path is None:
            source_name = source_path.stem
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"{source_name}_facts_{timestamp}.json"
            output_path = self.project_root / "output" / "facts" / output_filename
        
        # Save fact pack
        try:
            self.file_ops.save_pydantic_model(fact_pack, output_path, pretty=True)
            return output_path
        except Exception as e:
            raise IOError(f"Failed to save fact pack to {output_path}: {e}")
    
    def _generate_source_summary(
        self, 
        content: str, 
        metadata: Any
    ) -> str:
        """Generate a brief summary of the source content."""
        # Use metadata if available
        if hasattr(metadata, 'description') and metadata.description:
            return metadata.description
        
        # Generate summary from content
        sentences = content.replace('\n', ' ').split('.')
        sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
        
        if sentences:
            # Take first meaningful sentence as summary
            summary = sentences[0]
            if len(summary) > 200:
                summary = summary[:197] + "..."
            return summary
        
        return "Content extracted from ClaraForge markdown document."
    
    def _parse_ai_response(self, ai_response: OpenAIResponse) -> Dict[str, Any]:
        """Parse AI response into structured fact data."""
        try:
            # Try to parse as JSON
            response_data = json.loads(ai_response.content)
            
            # Validate and convert to our models
            claims = self._parse_claims(response_data.get('claims', []))
            terms = self._parse_terms(response_data.get('terms', []))
            examples = self._parse_examples(response_data.get('examples', []))
            must_not_change = response_data.get('must_not_change', [])
            
            return {
                'claims': claims,
                'terms': terms,
                'examples': examples,
                'must_not_change': must_not_change,
                'confidence': response_data.get('confidence', 0.8)
            }
            
        except json.JSONDecodeError as e:
            raise ValueError(f"AI response is not valid JSON: {e}")
        except Exception as e:
            raise ValueError(f"Failed to parse AI response: {e}")
    
    def _parse_claims(self, claims_data: List[Dict[str, Any]]) -> List[CoreClaim]:
        """Parse claims from AI response."""
        claims = []
        
        for i, claim_data in enumerate(claims_data):
            try:
                # Generate ID if not provided
                claim_id = claim_data.get('id', f'claim_{i+1}')
                
                # Validate priority
                priority_str = claim_data.get('priority', 'supporting').lower()
                try:
                    priority = ClaimPriority(priority_str)
                except ValueError:
                    priority = ClaimPriority.SUPPORTING
                
                # Validate category  
                category_str = claim_data.get('category', 'principle').lower()
                try:
                    category = ClaimCategory(category_str)
                except ValueError:
                    category = ClaimCategory.PRINCIPLE
                
                claim = CoreClaim(
                    id=claim_id,
                    text=claim_data.get('text', ''),
                    priority=priority,
                    category=category,
                    source_line=claim_data.get('source_line'),
                    context=claim_data.get('context')
                )
                
                claims.append(claim)
                
            except Exception as e:
                # Skip invalid claims but continue processing
                continue
        
        return claims
    
    def _parse_terms(self, terms_data: List[Dict[str, Any]]) -> List[KeyTerm]:
        """Parse key terms from AI response."""
        terms = []
        
        for term_data in terms_data:
            try:
                term = KeyTerm(
                    term=term_data.get('term', ''),
                    definition=term_data.get('definition', ''),
                    aliases=term_data.get('aliases')
                )
                
                terms.append(term)
                
            except Exception as e:
                # Skip invalid terms but continue processing
                continue
        
        return terms
    
    def _parse_examples(self, examples_data: List[Dict[str, Any]]) -> List[ConcreteExample]:
        """Parse examples from AI response."""
        examples = []
        
        for example_data in examples_data:
            try:
                # Validate example type
                type_str = example_data.get('type', 'neutral').lower()
                try:
                    example_type = ExampleType(type_str)
                except ValueError:
                    example_type = ExampleType.NEUTRAL
                
                example = ConcreteExample(
                    type=example_type,
                    description=example_data.get('description', ''),
                    context=example_data.get('context'),
                    source_line=example_data.get('source_line')
                )
                
                examples.append(example)
                
            except Exception as e:
                # Skip invalid examples but continue processing
                continue
        
        return examples
    
    def validate_extraction(self, fact_pack: FactPack) -> List[str]:
        """Validate extracted fact pack and return warnings."""
        warnings = []
        
        # Check minimum content requirements
        if len(fact_pack.claims) < 3:
            warnings.append("Very few claims extracted (< 3). Content may be too short or unclear.")
        
        if len(fact_pack.terms) < 2:
            warnings.append("Very few key terms extracted (< 2). Consider if technical content is present.")
        
        if not fact_pack.examples:
            warnings.append("No concrete examples extracted. Consider adding examples to source content.")
        
        # Check claim distribution
        critical_claims = fact_pack.get_claims_by_priority(ClaimPriority.CRITICAL)
        if len(critical_claims) > len(fact_pack.claims) * 0.5:
            warnings.append("Too many critical claims (>50%). Consider adjusting priority levels.")
        
        # Check text length issues
        for claim in fact_pack.claims:
            if len(claim.text) < 20:
                warnings.append(f"Very short claim: '{claim.text[:30]}...'")
        
        for term in fact_pack.terms:
            if len(term.definition) < 10:
                warnings.append(f"Very short definition for '{term.term}'")
        
        # Check confidence
        if fact_pack.extraction_confidence and fact_pack.extraction_confidence < 0.6:
            warnings.append("Low extraction confidence (<60%). Manual review recommended.")
        
        return warnings
    
    def get_extraction_stats(self, fact_pack: FactPack) -> Dict[str, Any]:
        """Get statistics about extracted facts."""
        priority_counts = {}
        for priority in ClaimPriority:
            priority_counts[priority.value] = len(fact_pack.get_claims_by_priority(priority))
        
        category_counts = {}
        for category in ClaimCategory:
            category_counts[category.value] = len(fact_pack.get_claims_by_category(category))
        
        example_counts = {}
        for example_type in ExampleType:
            example_counts[example_type.value] = len(fact_pack.get_examples_by_type(example_type))
        
        return {
            'total_claims': len(fact_pack.claims),
            'total_terms': len(fact_pack.terms),
            'total_examples': len(fact_pack.examples),
            'must_not_change_items': len(fact_pack.must_not_change),
            'priority_distribution': priority_counts,
            'category_distribution': category_counts,
            'example_type_distribution': example_counts,
            'extraction_confidence': fact_pack.extraction_confidence,
            'extracted_at': fact_pack.extracted_at.isoformat() if fact_pack.extracted_at else None
        }