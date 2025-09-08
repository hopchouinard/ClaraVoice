"""Outline service for generating podcast structure from facts."""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from uuid import UUID, uuid4

from ..models.episode import Episode
from ..models.fact_pack import FactPack
from ..models.outline import Outline, Act, Beat, Speaker, ActName
from ..utils import FileOperations, OpenAIClient, OpenAIResponse


class OutlineService:
    """Service for generating podcast outlines from fact packs."""
    
    def __init__(self, project_root: Path, openai_api_key: Optional[str] = None):
        """Initialize outline service.
        
        Args:
            project_root: Project root directory
            openai_api_key: OpenAI API key (uses env var if not provided)
        """
        self.project_root = project_root
        self.file_ops = FileOperations(project_root)
        self.openai_client = OpenAIClient(openai_api_key, project_root)
    
    def generate_outline_from_facts(
        self,
        fact_pack: FactPack,
        target_duration_minutes: int = 15,
        episode_id: Optional[UUID] = None,
        use_cache: bool = True
    ) -> Outline:
        """Generate podcast outline from fact pack.
        
        Args:
            fact_pack: FactPack with extracted content
            target_duration_minutes: Target episode duration in minutes
            episode_id: Associated episode ID (uses fact_pack.episode_id if not provided)
            use_cache: Whether to use OpenAI response caching
            
        Returns:
            Generated Outline
        """
        if episode_id is None:
            episode_id = fact_pack.episode_id
        
        # Convert fact pack to JSON for AI processing
        facts_json = json.dumps(fact_pack.model_dump(mode='json'), indent=2)
        
        # Use OpenAI to generate structured outline
        try:
            ai_response = self.openai_client.generate_outline(
                facts_json=facts_json,
                target_duration_minutes=target_duration_minutes,
                use_cache=use_cache
            )
            
            # Parse AI response into outline
            outline_data = self._parse_ai_response(ai_response)
            
        except Exception as e:
            raise RuntimeError(f"AI outline generation failed: {e}")
        
        # Create Outline model
        outline = Outline(
            episode_id=episode_id,
            acts=outline_data['acts'],
            total_beats=outline_data.get('total_beats'),
            speaker_distribution=outline_data.get('speaker_distribution'),
            fact_coverage=outline_data.get('fact_coverage'),
            created_at=datetime.now(),
            model_version=ai_response.model
        )
        
        return outline
    
    def generate_outline_from_file(
        self,
        fact_pack_path: Path,
        target_duration_minutes: int = 15,
        episode_id: Optional[UUID] = None,
        use_cache: bool = True
    ) -> Outline:
        """Generate outline from fact pack file.
        
        Args:
            fact_pack_path: Path to fact pack JSON file
            target_duration_minutes: Target episode duration in minutes
            episode_id: Associated episode ID
            use_cache: Whether to use OpenAI response caching
            
        Returns:
            Generated Outline
        """
        # Load fact pack
        try:
            fact_pack = self.file_ops.load_pydantic_model(fact_pack_path, FactPack)
        except Exception as e:
            raise ValueError(f"Failed to load fact pack from {fact_pack_path}: {e}")
        
        return self.generate_outline_from_facts(
            fact_pack, target_duration_minutes, episode_id, use_cache
        )
    
    def generate_and_save(
        self,
        fact_pack: FactPack,
        output_path: Optional[Path] = None,
        target_duration_minutes: int = 15,
        episode_id: Optional[UUID] = None,
        use_cache: bool = True
    ) -> Path:
        """Generate outline and save to JSON file.
        
        Args:
            fact_pack: FactPack with extracted content
            output_path: Output path for outline JSON (auto-generated if not provided)
            target_duration_minutes: Target episode duration in minutes
            episode_id: Associated episode ID
            use_cache: Whether to use OpenAI response caching
            
        Returns:
            Path to the saved outline file
        """
        # Generate outline
        outline = self.generate_outline_from_facts(
            fact_pack, target_duration_minutes, episode_id, use_cache
        )
        
        # Generate output path if not provided
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"outline_{target_duration_minutes}min_{timestamp}.json"
            output_path = self.project_root / "output" / "outlines" / output_filename
        
        # Save outline
        try:
            self.file_ops.save_pydantic_model(outline, output_path, pretty=True)
            return output_path
        except Exception as e:
            raise IOError(f"Failed to save outline to {output_path}: {e}")
    
    def _parse_ai_response(self, ai_response: OpenAIResponse) -> Dict[str, Any]:
        """Parse AI response into structured outline data."""
        try:
            # Try to parse as JSON
            response_data = json.loads(ai_response.content)
            
            # Parse acts
            acts = self._parse_acts(response_data.get('acts', []))
            
            # Calculate total beats
            total_beats = sum(len(act.beats) for act in acts)
            
            # Parse speaker distribution
            speaker_distribution = self._parse_speaker_distribution(
                response_data.get('speaker_distribution', {})
            )
            
            # Parse fact coverage
            fact_coverage = response_data.get('fact_coverage', {})
            
            return {
                'acts': acts,
                'total_beats': total_beats,
                'speaker_distribution': speaker_distribution,
                'fact_coverage': fact_coverage
            }
            
        except json.JSONDecodeError as e:
            raise ValueError(f"AI response is not valid JSON: {e}")
        except Exception as e:
            raise ValueError(f"Failed to parse AI response: {e}")
    
    def _parse_acts(self, acts_data: List[Dict[str, Any]]) -> List[Act]:
        """Parse acts from AI response."""
        acts = []
        
        expected_acts = [
            (1, ActName.HOOK),
            (2, ActName.CORE), 
            (3, ActName.TAKEAWAYS)
        ]
        
        for i, (expected_num, expected_name) in enumerate(expected_acts):
            try:
                if i < len(acts_data):
                    act_data = acts_data[i]
                else:
                    # Generate fallback act if missing
                    act_data = {
                        'number': expected_num,
                        'name': expected_name.value,
                        'goal': f'Default {expected_name.value} section',
                        'beats': []
                    }
                
                # Parse beats
                beats = self._parse_beats(
                    act_data.get('beats', []), 
                    expected_num
                )
                
                act = Act(
                    number=expected_num,
                    name=expected_name,
                    goal=act_data.get('goal', f'{expected_name.value.title()} section'),
                    beats=beats,
                    duration_target_seconds=act_data.get('duration_target_seconds')
                )
                
                acts.append(act)
                
            except Exception as e:
                # Create fallback act for this number
                act = Act(
                    number=expected_num,
                    name=expected_name,
                    goal=f'Default {expected_name.value} section',
                    beats=[],
                    duration_target_seconds=None
                )
                acts.append(act)
        
        return acts
    
    def _parse_beats(self, beats_data: List[Dict[str, Any]], act_number: int) -> List[Beat]:
        """Parse beats from AI response."""
        beats = []
        
        for i, beat_data in enumerate(beats_data):
            try:
                # Generate ID if not provided
                beat_id = beat_data.get('id', f'beat_act{act_number}_{i+1}')
                
                # Validate speaker
                speaker_str = beat_data.get('primary_speaker', 'host').lower()
                try:
                    primary_speaker = Speaker(speaker_str)
                except ValueError:
                    primary_speaker = Speaker.HOST
                
                # Parse supporting speakers
                supporting_speakers = None
                if 'supporting_speakers' in beat_data:
                    supporting_list = []
                    for speaker_str in beat_data['supporting_speakers']:
                        try:
                            speaker = Speaker(speaker_str.lower())
                            supporting_list.append(speaker)
                        except ValueError:
                            continue
                    if supporting_list:
                        supporting_speakers = supporting_list
                
                # Parse facts (ensure it's a list of strings)
                facts = beat_data.get('facts', [])
                if not isinstance(facts, list):
                    facts = []
                facts = [str(fact) for fact in facts]
                
                beat = Beat(
                    id=beat_id,
                    act_number=act_number,
                    goal=beat_data.get('goal', f'Beat {i+1} in Act {act_number}'),
                    primary_speaker=primary_speaker,
                    supporting_speakers=supporting_speakers,
                    facts=facts,
                    notes=beat_data.get('notes'),
                    duration_target_seconds=beat_data.get('duration_target_seconds')
                )
                
                beats.append(beat)
                
            except Exception as e:
                # Skip invalid beats but continue processing
                continue
        
        return beats
    
    def _parse_speaker_distribution(self, distribution_data: Dict[str, Any]) -> Optional[Dict[Speaker, float]]:
        """Parse speaker distribution from AI response."""
        if not distribution_data:
            return None
        
        try:
            distribution = {}
            
            for speaker_str, percentage in distribution_data.items():
                try:
                    speaker = Speaker(speaker_str.lower())
                    distribution[speaker] = float(percentage)
                except (ValueError, TypeError):
                    continue
            
            # Validate total is approximately 1.0
            total = sum(distribution.values())
            if 0.9 <= total <= 1.1:  # Allow 10% tolerance
                return distribution
            
            # Normalize if needed
            if total > 0:
                normalized = {k: v/total for k, v in distribution.items()}
                return normalized
            
            return None
            
        except Exception:
            return None
    
    def validate_outline(self, outline: Outline) -> List[str]:
        """Validate generated outline and return warnings."""
        warnings = []
        
        # Check act structure
        if len(outline.acts) != 3:
            warnings.append(f"Expected 3 acts, got {len(outline.acts)}")
        
        # Check act numbers and names
        expected_structure = [
            (1, ActName.HOOK),
            (2, ActName.CORE),
            (3, ActName.TAKEAWAYS)
        ]
        
        for i, (expected_num, expected_name) in enumerate(expected_structure):
            if i < len(outline.acts):
                act = outline.acts[i]
                if act.number != expected_num:
                    warnings.append(f"Act {i+1} has number {act.number}, expected {expected_num}")
                if act.name != expected_name:
                    warnings.append(f"Act {i+1} has name {act.name}, expected {expected_name}")
        
        # Check beat distribution
        beat_counts = [len(act.beats) for act in outline.acts]
        total_beats = sum(beat_counts)
        
        if total_beats < 5:
            warnings.append(f"Very few beats ({total_beats}). Consider adding more detail.")
        
        if total_beats > 20:
            warnings.append(f"Many beats ({total_beats}). Consider consolidating content.")
        
        # Check speaker distribution
        if outline.speaker_distribution:
            # Ensure all main speakers are represented
            required_speakers = {Speaker.HOST, Speaker.CLARA}
            present_speakers = set(outline.speaker_distribution.keys())
            
            missing_speakers = required_speakers - present_speakers
            if missing_speakers:
                speaker_names = [s.value for s in missing_speakers]
                warnings.append(f"Missing key speakers in distribution: {', '.join(speaker_names)}")
            
            # Check if Clara has enough presence (she's the AI co-host)
            clara_percentage = outline.speaker_distribution.get(Speaker.CLARA, 0)
            if clara_percentage < 0.15:  # Less than 15%
                warnings.append("Clara has very low speaking time (<15%). She's a key co-host.")
        
        # Check fact coverage
        if outline.fact_coverage:
            covered_facts = set()
            for beat_facts in outline.fact_coverage.values():
                covered_facts.update(beat_facts)
            
            if len(covered_facts) < 5:
                warnings.append("Very few facts referenced in outline (<5).")
        
        # Check individual beats
        for act in outline.acts:
            for beat in act.beats:
                if len(beat.goal) < 10:
                    warnings.append(f"Very short beat goal: '{beat.goal}'")
                
                if not beat.facts:
                    warnings.append(f"Beat '{beat.goal}' has no associated facts")
        
        return warnings
    
    def get_outline_stats(self, outline: Outline) -> Dict[str, Any]:
        """Get statistics about generated outline."""
        # Count beats by act
        act_beat_counts = {}
        for act in outline.acts:
            act_beat_counts[act.name.value] = len(act.beats)
        
        # Count speakers
        speaker_beat_counts = {}
        for act in outline.acts:
            for beat in act.beats:
                speaker = beat.primary_speaker.value
                speaker_beat_counts[speaker] = speaker_beat_counts.get(speaker, 0) + 1
        
        # Calculate estimated duration
        estimated_duration = outline.estimate_total_duration()
        
        # Count fact references
        fact_references = 0
        unique_facts = set()
        if outline.fact_coverage:
            for beat_facts in outline.fact_coverage.values():
                fact_references += len(beat_facts)
                unique_facts.update(beat_facts)
        
        return {
            'total_acts': len(outline.acts),
            'total_beats': outline.total_beats or sum(len(act.beats) for act in outline.acts),
            'beats_by_act': act_beat_counts,
            'beats_by_speaker': speaker_beat_counts,
            'estimated_duration_seconds': estimated_duration,
            'estimated_duration_minutes': round(estimated_duration / 60, 1),
            'speaker_distribution': {
                k.value: v for k, v in outline.speaker_distribution.items()
            } if outline.speaker_distribution else None,
            'fact_references': fact_references,
            'unique_facts_referenced': len(unique_facts),
            'created_at': outline.created_at.isoformat() if outline.created_at else None
        }
    
    def refine_outline(
        self,
        outline: Outline,
        refinement_notes: str,
        use_cache: bool = True
    ) -> Outline:
        """Refine an existing outline based on feedback.
        
        Args:
            outline: Existing outline to refine
            refinement_notes: Notes about what to improve/change
            use_cache: Whether to use OpenAI response caching
            
        Returns:
            Refined Outline
        """
        # Convert outline to JSON for AI processing
        outline_json = json.dumps(outline.model_dump(mode='json'), indent=2)
        
        # Create refinement prompt
        refinement_prompt = f"""Please refine this podcast outline based on the following feedback:

FEEDBACK:
{refinement_notes}

CURRENT OUTLINE:
{outline_json}

Return the improved outline in the same JSON format, addressing the feedback while maintaining the 3-act structure and speaker diversity."""
        
        try:
            # Use chat completion for refinement
            ai_response = self.openai_client.chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": "You are a podcast producer refining episode outlines based on feedback. Maintain the JSON structure and 3-act format."
                    },
                    {
                        "role": "user", 
                        "content": refinement_prompt
                    }
                ],
                temperature=0.5,
                use_cache=use_cache
            )
            
            # Parse refined response
            outline_data = self._parse_ai_response(ai_response)
            
            # Create refined outline
            refined_outline = Outline(
                episode_id=outline.episode_id,
                acts=outline_data['acts'],
                total_beats=outline_data.get('total_beats'),
                speaker_distribution=outline_data.get('speaker_distribution'),
                fact_coverage=outline_data.get('fact_coverage'),
                created_at=datetime.now(),  # Update creation time
                model_version=ai_response.model
            )
            
            return refined_outline
            
        except Exception as e:
            raise RuntimeError(f"Outline refinement failed: {e}")