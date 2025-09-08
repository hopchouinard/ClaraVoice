"""TTS integration with OpenVoice V2 and fallback support."""

import os
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
import tempfile

import torch
import soundfile as sf
import numpy as np
from pydantic import BaseModel

from .file_ops import FileOperations
from .audio_processing import AudioProcessor
from ..models.cache import CacheEntry, CacheEntryType
from ..models.persona import Persona, VoiceStyle
from ..models.script import DialogueBlock


class TTSConfig(BaseModel):
    """TTS engine configuration."""
    
    engine: str = "openvoice_v2"  # openvoice_v2, edge_tts, system
    model_path: Optional[str] = None
    device: str = "auto"  # auto, cpu, cuda
    sample_rate: int = 44100
    speed_factor: float = 1.0
    enable_caching: bool = True


class TTSResult(BaseModel):
    """TTS generation result."""
    
    audio_path: Path
    duration_seconds: float
    sample_rate: int
    speaker: str
    text: str
    engine_used: str
    generation_time_seconds: float
    cached: bool = False


class TTSEngine:
    """Base TTS engine interface."""
    
    def synthesize(
        self,
        text: str,
        voice_config: Dict[str, Any],
        output_path: Path
    ) -> TTSResult:
        """Synthesize text to audio file."""
        raise NotImplementedError


class OpenVoiceV2Engine(TTSEngine):
    """OpenVoice V2 TTS engine integration."""
    
    def __init__(self, model_path: Optional[str] = None, device: str = "auto"):
        """Initialize OpenVoice V2 engine."""
        self.model_path = model_path
        
        # Auto-detect device
        if device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
        
        # Initialize model (placeholder - actual implementation would load OpenVoice V2)
        self._model = None
        self._initialized = False
    
    def _initialize_model(self):
        """Lazy initialization of OpenVoice V2 model."""
        if self._initialized:
            return
        
        try:
            # Placeholder for actual OpenVoice V2 initialization
            # In real implementation:
            # from openvoice import se_extractor, OpenVoiceBaseClass
            # self._model = OpenVoiceBaseClass(model_path, device=self.device)
            
            self._initialized = True
        except Exception as e:
            raise RuntimeError(f"Failed to initialize OpenVoice V2: {e}")
    
    def synthesize(
        self,
        text: str,
        voice_config: Dict[str, Any],
        output_path: Path
    ) -> TTSResult:
        """Synthesize text using OpenVoice V2."""
        start_time = datetime.now()
        
        # Initialize model if needed
        self._initialize_model()
        
        try:
            # Placeholder implementation
            # Real implementation would:
            # 1. Process voice_config to get reference speaker embedding
            # 2. Generate audio using OpenVoice V2
            # 3. Save to output_path
            
            # For now, generate silence as placeholder
            duration = len(text.split()) * 0.5  # Rough estimate: 0.5s per word
            sample_rate = voice_config.get('sample_rate', 44100)
            
            # Generate placeholder audio (silence)
            audio_samples = np.zeros(int(duration * sample_rate))
            
            # Apply voice modifications from config
            speaking_rate = voice_config.get('speaking_rate', 1.0)
            if speaking_rate != 1.0:
                # Adjust duration based on speaking rate
                new_length = int(len(audio_samples) / speaking_rate)
                audio_samples = np.resize(audio_samples, new_length)
            
            # Save audio
            output_path.parent.mkdir(parents=True, exist_ok=True)
            sf.write(output_path, audio_samples, sample_rate)
            
            generation_time = (datetime.now() - start_time).total_seconds()
            
            return TTSResult(
                audio_path=output_path,
                duration_seconds=duration,
                sample_rate=sample_rate,
                speaker=voice_config.get('speaker', 'unknown'),
                text=text,
                engine_used="openvoice_v2",
                generation_time_seconds=generation_time,
                cached=False
            )
            
        except Exception as e:
            raise RuntimeError(f"OpenVoice V2 synthesis failed: {e}")


class EdgeTTSEngine(TTSEngine):
    """Microsoft Edge TTS engine (fallback)."""
    
    def __init__(self):
        """Initialize Edge TTS engine."""
        # Check if edge-tts is available
        try:
            subprocess.run(['edge-tts', '--version'], 
                         capture_output=True, check=True)
            self.available = True
        except (subprocess.CalledProcessError, FileNotFoundError):
            self.available = False
    
    def synthesize(
        self,
        text: str,
        voice_config: Dict[str, Any],
        output_path: Path
    ) -> TTSResult:
        """Synthesize text using Edge TTS."""
        if not self.available:
            raise RuntimeError("Edge TTS not available")
        
        start_time = datetime.now()
        
        try:
            # Map speaker to Edge TTS voice
            voice_mapping = {
                'host': 'en-US-AriaNeural',
                'clara': 'en-US-JennyNeural', 
                'analyst': 'en-US-GuyNeural',
                'skeptic': 'en-US-DavisNeural'
            }
            
            voice_name = voice_mapping.get(
                voice_config.get('speaker', 'host'),
                'en-US-AriaNeural'
            )
            
            # Build edge-tts command
            cmd = [
                'edge-tts',
                '--voice', voice_name,
                '--text', text,
                '--write-media', str(output_path)
            ]
            
            # Add rate if specified
            speaking_rate = voice_config.get('speaking_rate', 1.0)
            if speaking_rate != 1.0:
                rate_percent = int((speaking_rate - 1.0) * 100)
                cmd.extend(['--rate', f'{rate_percent:+d}%'])
            
            # Run edge-tts
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise RuntimeError(f"Edge TTS failed: {result.stderr}")
            
            # Get audio info
            audio_info = sf.info(output_path)
            
            generation_time = (datetime.now() - start_time).total_seconds()
            
            return TTSResult(
                audio_path=output_path,
                duration_seconds=audio_info.duration,
                sample_rate=audio_info.samplerate,
                speaker=voice_config.get('speaker', 'unknown'),
                text=text,
                engine_used="edge_tts",
                generation_time_seconds=generation_time,
                cached=False
            )
            
        except Exception as e:
            raise RuntimeError(f"Edge TTS synthesis failed: {e}")


class SystemTTSEngine(TTSEngine):
    """System TTS engine (macOS say command, etc.)."""
    
    def __init__(self):
        """Initialize system TTS engine."""
        # Check if system TTS is available
        if os.name == 'posix':
            try:
                subprocess.run(['say', '--version'], 
                             capture_output=True, check=True)
                self.available = True
                self.command = 'say'
            except (subprocess.CalledProcessError, FileNotFoundError):
                self.available = False
        else:
            # Windows or other systems
            self.available = False
    
    def synthesize(
        self,
        text: str,
        voice_config: Dict[str, Any],
        output_path: Path
    ) -> TTSResult:
        """Synthesize text using system TTS."""
        if not self.available:
            raise RuntimeError("System TTS not available")
        
        start_time = datetime.now()
        
        try:
            # Use macOS say command
            cmd = [
                'say',
                '-o', str(output_path),
                '--data-format=LEF32@44100',  # 32-bit float, 44.1kHz
                text
            ]
            
            # Add voice if specified
            voice_mapping = {
                'host': 'Alex',
                'clara': 'Samantha',
                'analyst': 'Tom', 
                'skeptic': 'Fred'
            }
            
            voice_name = voice_mapping.get(voice_config.get('speaker', 'host'), 'Alex')
            cmd.extend(['-v', voice_name])
            
            # Add rate if specified
            speaking_rate = voice_config.get('speaking_rate', 1.0)
            if speaking_rate != 1.0:
                # macOS say uses words per minute, default ~200
                rate_wpm = int(200 * speaking_rate)
                cmd.extend(['-r', str(rate_wpm)])
            
            # Run say command
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise RuntimeError(f"System TTS failed: {result.stderr}")
            
            # Get audio info
            audio_info = sf.info(output_path)
            
            generation_time = (datetime.now() - start_time).total_seconds()
            
            return TTSResult(
                audio_path=output_path,
                duration_seconds=audio_info.duration,
                sample_rate=audio_info.samplerate,
                speaker=voice_config.get('speaker', 'unknown'),
                text=text,
                engine_used="system_tts",
                generation_time_seconds=generation_time,
                cached=False
            )
            
        except Exception as e:
            raise RuntimeError(f"System TTS synthesis failed: {e}")


class TTSIntegration:
    """Main TTS integration with multiple engine support and caching."""
    
    def __init__(self, config: TTSConfig, project_root: Optional[Path] = None):
        """Initialize TTS integration."""
        self.config = config
        
        if project_root is None:
            project_root = Path.cwd()
        
        self.file_ops = FileOperations(project_root)
        self.audio_processor = AudioProcessor(config.sample_rate)
        
        # Initialize engines
        self.engines: Dict[str, TTSEngine] = {}
        self._init_engines()
        
        # Current engine
        self.current_engine = config.engine
    
    def _init_engines(self):
        """Initialize available TTS engines."""
        # OpenVoice V2
        try:
            self.engines['openvoice_v2'] = OpenVoiceV2Engine(
                self.config.model_path,
                self.config.device
            )
        except Exception:
            pass  # Engine not available
        
        # Edge TTS
        try:
            edge_engine = EdgeTTSEngine()
            if edge_engine.available:
                self.engines['edge_tts'] = edge_engine
        except Exception:
            pass
        
        # System TTS
        try:
            system_engine = SystemTTSEngine()
            if system_engine.available:
                self.engines['system_tts'] = system_engine
        except Exception:
            pass
        
        if not self.engines:
            raise RuntimeError("No TTS engines available")
    
    def get_available_engines(self) -> List[str]:
        """Get list of available TTS engines."""
        return list(self.engines.keys())
    
    def set_engine(self, engine_name: str):
        """Set the current TTS engine."""
        if engine_name not in self.engines:
            raise ValueError(f"Engine '{engine_name}' not available")
        self.current_engine = engine_name
    
    def _generate_cache_key(self, text: str, voice_config: Dict[str, Any]) -> str:
        """Generate cache key for TTS request."""
        import json
        cache_data = {
            'engine': self.current_engine,
            'text': text,
            'voice_config': voice_config,
            'sample_rate': self.config.sample_rate
        }
        
        cache_json = json.dumps(cache_data, sort_keys=True)
        return self.file_ops.compute_content_hash(cache_json)
    
    def _load_cached_audio(self, cache_key: str) -> Optional[TTSResult]:
        """Load cached TTS audio if available."""
        if not self.config.enable_caching:
            return None
        
        cache_path = self.file_ops.cache_dir / f"tts_{cache_key}.wav"
        
        if not cache_path.exists():
            return None
        
        try:
            audio_info = sf.info(cache_path)
            
            # Load cached metadata
            meta_path = self.file_ops.cache_dir / f"tts_{cache_key}.json"
            if meta_path.exists():
                metadata = self.file_ops.read_json_file(meta_path)
            else:
                metadata = {}
            
            return TTSResult(
                audio_path=cache_path,
                duration_seconds=audio_info.duration,
                sample_rate=audio_info.samplerate,
                speaker=metadata.get('speaker', 'unknown'),
                text=metadata.get('text', ''),
                engine_used=metadata.get('engine_used', 'unknown'),
                generation_time_seconds=0.0,
                cached=True
            )
            
        except Exception:
            return None
    
    def _save_to_cache(self, cache_key: str, result: TTSResult):
        """Save TTS result to cache."""
        if not self.config.enable_caching:
            return
        
        try:
            cache_audio_path = self.file_ops.cache_dir / f"tts_{cache_key}.wav"
            cache_meta_path = self.file_ops.cache_dir / f"tts_{cache_key}.json"
            
            # Copy audio file to cache
            if result.audio_path != cache_audio_path:
                import shutil
                shutil.copy2(result.audio_path, cache_audio_path)
            
            # Save metadata
            metadata = {
                'speaker': result.speaker,
                'text': result.text,
                'engine_used': result.engine_used,
                'duration_seconds': result.duration_seconds,
                'sample_rate': result.sample_rate,
                'generation_time_seconds': result.generation_time_seconds,
                'cached_at': datetime.now().isoformat()
            }
            
            self.file_ops.write_json_file(cache_meta_path, metadata)
            
        except Exception:
            # Cache save failed, continue without caching
            pass
    
    def synthesize_text(
        self,
        text: str,
        persona: Persona,
        style: VoiceStyle = VoiceStyle.NEUTRAL,
        output_dir: Optional[Path] = None,
        use_cache: bool = True
    ) -> TTSResult:
        """Synthesize text with specified persona and style."""
        
        if output_dir is None:
            output_dir = self.file_ops.cache_dir / "tts_output"
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Build voice configuration
        voice_config = {
            'speaker': persona.speaker,
            'voice_model': persona.config.voice_model,
            'sample_rate': self.config.sample_rate,
            'style': style
        }
        
        # Apply persona-specific configurations
        if persona.config.speaking_rate:
            voice_config['speaking_rate'] = persona.config.speaking_rate
        if persona.config.pitch_adjustment:
            voice_config['pitch_adjustment'] = persona.config.pitch_adjustment
        if persona.config.volume_adjustment:
            voice_config['volume_adjustment'] = persona.config.volume_adjustment
        
        # Generate cache key
        cache_key = self._generate_cache_key(text, voice_config)
        
        # Try to load from cache
        if use_cache:
            cached_result = self._load_cached_audio(cache_key)
            if cached_result:
                return cached_result
        
        # Generate output filename
        safe_text = self.file_ops.safe_filename(text[:50])
        output_filename = f"{persona.speaker}_{style}_{cache_key[:8]}_{safe_text}.wav"
        output_path = output_dir / output_filename
        
        # Get engine
        engine_name = self.current_engine
        if engine_name not in self.engines:
            # Fall back to first available engine
            engine_name = next(iter(self.engines.keys()))
        
        engine = self.engines[engine_name]
        
        # Synthesize audio
        result = engine.synthesize(text, voice_config, output_path)
        
        # Post-process audio if needed
        if result.sample_rate != self.config.sample_rate:
            # Resample audio
            audio, _ = self.audio_processor.load_audio(result.audio_path)
            resampled = self.audio_processor.resample_audio(
                audio, result.sample_rate, self.config.sample_rate
            )
            self.audio_processor.save_audio(resampled, result.audio_path)
            result.sample_rate = self.config.sample_rate
        
        # Save to cache
        if use_cache:
            self._save_to_cache(cache_key, result)
        
        return result
    
    def synthesize_dialogue_block(
        self,
        block: DialogueBlock,
        persona: Persona,
        output_dir: Optional[Path] = None,
        use_cache: bool = True
    ) -> TTSResult:
        """Synthesize a dialogue block."""
        return self.synthesize_text(
            text=block.text,
            persona=persona,
            style=block.style,
            output_dir=output_dir,
            use_cache=use_cache
        )
    
    def synthesize_script_blocks(
        self,
        blocks: List[DialogueBlock],
        personas: Dict[str, Persona],
        output_dir: Optional[Path] = None,
        use_cache: bool = True
    ) -> List[TTSResult]:
        """Synthesize all blocks in a script."""
        
        if output_dir is None:
            output_dir = self.file_ops.cache_dir / "script_audio"
        
        results = []
        
        for i, block in enumerate(blocks):
            persona = personas.get(block.speaker)
            if not persona:
                raise ValueError(f"No persona configured for speaker: {block.speaker}")
            
            # Create block-specific output directory
            block_output_dir = output_dir / f"block_{i:03d}_{block.speaker}"
            
            try:
                result = self.synthesize_dialogue_block(
                    block, persona, block_output_dir, use_cache
                )
                results.append(result)
            except Exception as e:
                raise RuntimeError(f"Failed to synthesize block {i} ({block.speaker}): {e}")
        
        return results
    
    def clear_cache(self, older_than_days: int = 30) -> int:
        """Clear TTS cache files older than specified days."""
        return self.file_ops.clean_cache(older_than_days)
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get TTS cache statistics."""
        tts_cache_files = list(self.file_ops.cache_dir.glob("tts_*.wav"))
        
        total_size = sum(f.stat().st_size for f in tts_cache_files if f.is_file())
        
        return {
            "cache_enabled": self.config.enable_caching,
            "cache_directory": str(self.file_ops.cache_dir),
            "cached_audio_files": len(tts_cache_files),
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "available_engines": self.get_available_engines(),
            "current_engine": self.current_engine
        }