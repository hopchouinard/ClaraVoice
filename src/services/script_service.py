"""Script service for generating multi-voice dialogue from outlines."""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
from uuid import UUID

from ..models.episode import Episode
from ..models.fact_pack import FactPack
from ..models.outline import Outline
from ..models.script import Script, DialogueBlock, ScriptMeta, Speaker, Style, Act
from ..utils import FileOperations, OpenAIClient, OpenAIResponse


class ScriptService:
    """Service for generating podcast scripts from outlines and facts."""
    
    def __init__(self, project_root: Path, openai_api_key: Optional[str] = None):
        """Initialize script service.
        
        Args:
            project_root: Project root directory
            openai_api_key: OpenAI API key (uses env var if not provided)
        """
        self.project_root = project_root
        self.file_ops = FileOperations(project_root)
        self.openai_client = OpenAIClient(openai_api_key, project_root)
    
    def generate_script_from_outline(
        self,
        outline: Outline,
        fact_pack: FactPack,
        script_title: str,
        target_duration_minutes: int = 15,
        use_cache: bool = True
    ) -> Script:
        """Generate dialogue script from outline and fact pack.
        
        Args:
            outline: Podcast outline structure
            fact_pack: Source facts and content
            script_title: Title for the script
            target_duration_minutes: Target episode duration in minutes
            use_cache: Whether to use OpenAI response caching
            
        Returns:
            Generated Script with dialogue blocks
        """
        # Convert inputs to JSON for AI processing
        outline_json = json.dumps(outline.model_dump(mode='json'), indent=2)
        facts_json = json.dumps(fact_pack.model_dump(mode='json'), indent=2)
        
        # Use OpenAI to generate structured script
        try:
            ai_response = self.openai_client.generate_script(
                outline_json=outline_json,
                facts_json=facts_json,
                target_duration_minutes=target_duration_minutes,
                use_cache=use_cache
            )
            
            # Parse AI response into script
            script_data = self._parse_ai_response(ai_response)
            
        except Exception as e:
            raise RuntimeError(f"AI script generation failed: {e}")
        
        # Create script metadata
        meta = ScriptMeta(
            title=script_title,
            duration_target=target_duration_minutes * 60,  # Convert to seconds
            act_count=3
        )
        
        # Create Script model
        script = Script(
            episode_id=outline.episode_id,
            meta=meta,
            blocks=script_data['blocks'],
            word_count=script_data.get('word_count'),
            generated_at=datetime.now(),
            model_version=ai_response.model,
            prompt_version="v1.0"
        )
        
        return script
    
    def generate_script_from_files(
        self,
        outline_path: Path,
        fact_pack_path: Path,
        script_title: str,
        target_duration_minutes: int = 15,
        use_cache: bool = True
    ) -> Script:
        """Generate script from outline and fact pack files.
        
        Args:
            outline_path: Path to outline JSON file
            fact_pack_path: Path to fact pack JSON file
            script_title: Title for the script
            target_duration_minutes: Target episode duration in minutes
            use_cache: Whether to use OpenAI response caching
            
        Returns:
            Generated Script
        """
        # Load outline and fact pack
        try:
            outline = self.file_ops.load_pydantic_model(outline_path, Outline)
            fact_pack = self.file_ops.load_pydantic_model(fact_pack_path, FactPack)
        except Exception as e:
            raise ValueError(f"Failed to load input files: {e}")
        
        return self.generate_script_from_outline(
            outline, fact_pack, script_title, target_duration_minutes, use_cache
        )
    
    def generate_and_save(
        self,
        outline: Outline,
        fact_pack: FactPack,
        script_title: str,
        output_path: Optional[Path] = None,
        target_duration_minutes: int = 15,
        use_cache: bool = True
    ) -> Path:
        """Generate script and save to JSON file.
        
        Args:
            outline: Podcast outline structure
            fact_pack: Source facts and content
            script_title: Title for the script
            output_path: Output path for script JSON (auto-generated if not provided)
            target_duration_minutes: Target episode duration in minutes
            use_cache: Whether to use OpenAI response caching
            
        Returns:
            Path to the saved script file
        """
        # Generate script
        script = self.generate_script_from_outline(
            outline, fact_pack, script_title, target_duration_minutes, use_cache
        )
        
        # Generate output path if not provided
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_title = self.file_ops.safe_filename(script_title)
            output_filename = f"script_{safe_title}_{timestamp}.json"
            output_path = self.project_root / "output" / "scripts" / output_filename
        
        # Save script
        try:
            self.file_ops.save_pydantic_model(script, output_path, pretty=True)
            return output_path
        except Exception as e:
            raise IOError(f"Failed to save script to {output_path}: {e}")
    
    def _parse_ai_response(self, ai_response: OpenAIResponse) -> Dict[str, Any]:
        """Parse AI response into structured script data."""
        try:
            # Try to parse as JSON
            response_data = json.loads(ai_response.content)
            
            # Parse dialogue blocks
            blocks = self._parse_dialogue_blocks(response_data.get('blocks', []))
            
            # Calculate word count if not provided
            word_count = response_data.get('word_count')
            if word_count is None:
                word_count = sum(len(block.text.split()) for block in blocks)
            
            return {
                'blocks': blocks,
                'word_count': word_count
            }
            
        except json.JSONDecodeError as e:
            raise ValueError(f"AI response is not valid JSON: {e}")
        except Exception as e:
            raise ValueError(f"Failed to parse AI response: {e}")
    
    def _parse_dialogue_blocks(self, blocks_data: List[Dict[str, Any]]) -> List[DialogueBlock]:
        """Parse dialogue blocks from AI response."""
        blocks = []
        
        for i, block_data in enumerate(blocks_data):
            try:
                # Validate speaker
                speaker_str = block_data.get('speaker', 'host').lower()
                try:
                    speaker = Speaker(speaker_str)
                except ValueError:
                    speaker = Speaker.HOST
                
                # Validate style
                style_str = block_data.get('style', 'neutral').lower()
                try:
                    style = Style(style_str)
                except ValueError:
                    style = Style.NEUTRAL
                
                # Validate act number
                act_num = block_data.get('act', 1)
                try:
                    act = Act(act_num)
                except ValueError:
                    act = Act.CORE  # Default to core act
                
                # Get text content
                text = block_data.get('text', '').strip()
                if not text:
                    continue  # Skip empty blocks
                
                # Calculate word count
                word_count = len(text.split())
                
                # Estimate duration (rough: 2.5 words per second for average speaking)
                duration_estimate = max(2.0, min(30.0, word_count / 2.5))
                
                block = DialogueBlock(
                    speaker=speaker,
                    style=style,
                    text=text,
                    act=act,
                    beat_id=block_data.get('beat_id'),
                    word_count=word_count,
                    duration_estimate_seconds=duration_estimate
                )
                
                blocks.append(block)
                
            except Exception as e:
                # Skip invalid blocks but continue processing
                continue
        
        return blocks
    
    def validate_script(self, script: Script) -> List[str]:
        """Validate generated script and return warnings."""
        warnings = []
        
        # Check minimum requirements
        if not script.blocks:
            warnings.append("Script has no dialogue blocks")
            return warnings
        
        if len(script.blocks) < 5:
            warnings.append(f"Very few dialogue blocks ({len(script.blocks)}). Script may be too short.")
        
        # Check word count
        if script.word_count and script.word_count < 1000:
            warnings.append(f"Word count very low ({script.word_count}). Target is 1000-2500 words.")
        elif script.word_count and script.word_count > 2500:
            warnings.append(f"Word count high ({script.word_count}). May exceed target duration.")
        
        # Check act distribution
        act_counts = {}
        for block in script.blocks:
            act_counts[block.act] = act_counts.get(block.act, 0) + 1
        
        if len(act_counts) < 2:
            warnings.append("Script doesn't span multiple acts")
        
        # Check speaker distribution
        speaker_counts = {}
        clara_blocks = []
        
        for block in script.blocks:
            speaker_counts[block.speaker] = speaker_counts.get(block.speaker, 0) + 1
            if block.speaker == Speaker.CLARA:
                clara_blocks.append(block)
        
        # Ensure key speakers are present
        if Speaker.HOST not in speaker_counts:
            warnings.append("Host speaker not present in script")
        
        if Speaker.CLARA not in speaker_counts:
            warnings.append("Clara (AI co-host) not present in script")
        
        # Check Clara's sass quota (minimum 15% playful blocks)
        if clara_blocks:
            playful_clara = [b for b in clara_blocks if b.style == Style.PLAYFUL]
            sass_ratio = len(playful_clara) / len(clara_blocks)
            
            if sass_ratio < 0.15:
                warnings.append(f"Clara sass quota not met: {sass_ratio:.1%} < 15% playful blocks")
        
        # Check dialogue block lengths
        for i, block in enumerate(script.blocks):
            word_count = len(block.text.split())
            
            if word_count < 5:
                warnings.append(f"Block {i+1} very short ({word_count} words)")
            elif word_count > 60:
                warnings.append(f"Block {i+1} very long ({word_count} words)")
            
            # Check for overly long sentences
            sentences = block.text.split('.')
            for sentence in sentences:
                if len(sentence.split()) > 25:
                    warnings.append(f"Very long sentence in block {i+1}: '{sentence[:50]}...'")
        
        # Check total estimated duration
        total_duration = script.estimate_total_duration()
        target_duration = script.meta.duration_target
        
        if total_duration < target_duration * 0.8:
            warnings.append(f"Estimated duration too short: {total_duration:.0f}s < {target_duration * 0.8:.0f}s")
        elif total_duration > target_duration * 1.2:
            warnings.append(f"Estimated duration too long: {total_duration:.0f}s > {target_duration * 1.2:.0f}s")
        
        return warnings
    
    def get_script_stats(self, script: Script) -> Dict[str, Any]:
        """Get statistics about generated script."""
        # Count by speaker
        speaker_counts = {}
        speaker_word_counts = {}
        for block in script.blocks:
            speaker = block.speaker.value
            speaker_counts[speaker] = speaker_counts.get(speaker, 0) + 1
            
            words = len(block.text.split())
            speaker_word_counts[speaker] = speaker_word_counts.get(speaker, 0) + words
        
        # Count by style
        style_counts = {}
        for block in script.blocks:
            style = block.style.value
            style_counts[style] = style_counts.get(style, 0) + 1
        
        # Count by act
        act_counts = {}
        for block in script.blocks:
            act = block.act.value
            act_counts[act] = act_counts.get(act, 0) + 1
        
        # Calculate Clara sass ratio
        clara_blocks = [b for b in script.blocks if b.speaker == Speaker.CLARA]
        sass_ratio = 0.0
        if clara_blocks:
            playful_blocks = [b for b in clara_blocks if b.style == Style.PLAYFUL]
            sass_ratio = len(playful_blocks) / len(clara_blocks)
        
        # Calculate duration estimates
        total_duration = script.estimate_total_duration()
        target_duration = script.meta.duration_target
        
        return {
            'total_blocks': len(script.blocks),
            'total_words': script.word_count or sum(len(b.text.split()) for b in script.blocks),
            'blocks_by_speaker': speaker_counts,
            'words_by_speaker': speaker_word_counts,
            'blocks_by_style': style_counts,
            'blocks_by_act': act_counts,
            'clara_sass_ratio': round(sass_ratio, 3),
            'clara_sass_quota_met': sass_ratio >= 0.15,
            'estimated_duration_seconds': round(total_duration, 1),
            'estimated_duration_minutes': round(total_duration / 60, 1),
            'target_duration_seconds': target_duration,
            'duration_variance': round((total_duration / target_duration - 1) * 100, 1),  # % difference
            'generated_at': script.generated_at.isoformat() if script.generated_at else None,
            'model_version': script.model_version
        }
    
    def optimize_script_timing(self, script: Script, target_duration_seconds: int) -> Script:
        """Optimize script to better match target duration.
        
        This is a simple implementation that adjusts speaking rates.
        More sophisticated implementations could add/remove content.
        """
        current_duration = script.estimate_total_duration()
        
        if abs(current_duration - target_duration_seconds) < 30:
            return script  # Close enough
        
        # Calculate adjustment factor
        adjustment_factor = target_duration_seconds / current_duration
        
        # Create adjusted blocks
        adjusted_blocks = []
        for block in script.blocks:
            adjusted_block_data = block.model_dump()
            
            if block.duration_estimate_seconds:
                new_duration = block.duration_estimate_seconds * adjustment_factor
                # Keep within reasonable bounds
                adjusted_block_data['duration_estimate_seconds'] = max(2.0, min(30.0, new_duration))
            
            adjusted_blocks.append(DialogueBlock(**adjusted_block_data))
        
        # Create new script with adjusted blocks
        script_data = script.model_dump()
        script_data['blocks'] = adjusted_blocks
        
        return Script(**script_data)
    
    def add_stage_directions(self, script: Script, include_pauses: bool = True) -> Script:
        """Add stage directions and timing cues to script blocks.
        
        This adds metadata that can be used during TTS and audio production.
        """
        enhanced_blocks = []
        
        for i, block in enumerate(script.blocks):
            block_data = block.model_dump()
            
            # Add pause before block if speaker changes
            if i > 0 and script.blocks[i-1].speaker != block.speaker:
                if include_pauses:
                    # Add short pause for speaker transitions
                    block_data['duration_estimate_seconds'] = (
                        block.duration_estimate_seconds or block.estimate_duration()
                    ) + 0.5
            
            # Add style-specific adjustments
            style_adjustments = {
                Style.ENERGETIC: {"rate_multiplier": 1.1, "emphasis": "high"},
                Style.PLAYFUL: {"rate_multiplier": 1.05, "emphasis": "varied"},
                Style.CALM: {"rate_multiplier": 0.9, "emphasis": "low"},
                Style.PROBING: {"rate_multiplier": 0.95, "emphasis": "questioning"},
                Style.NEUTRAL: {"rate_multiplier": 1.0, "emphasis": "normal"}
            }
            
            # This would be used by TTS system
            # For now, just preserve the structure
            enhanced_blocks.append(DialogueBlock(**block_data))
        
        # Create enhanced script
        script_data = script.model_dump()
        script_data['blocks'] = enhanced_blocks
        
        return Script(**script_data)