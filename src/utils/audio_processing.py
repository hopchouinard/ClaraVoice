"""Audio processing utilities with -16 LUFS normalization."""

import subprocess
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any
from datetime import datetime, timedelta

import librosa
import soundfile as sf
import numpy as np
from pydantic import BaseModel, Field

from ..models.episode import QualityMetrics


class AudioSegment(BaseModel):
    """Audio segment metadata."""
    
    start_seconds: float = Field(..., ge=0.0, description="Start time in seconds")
    duration_seconds: float = Field(..., gt=0.0, description="Duration in seconds")
    speaker: Optional[str] = Field(None, description="Speaker identifier")
    text: Optional[str] = Field(None, description="Associated text")
    file_path: Optional[str] = Field(None, description="Path to audio file")


class AudioProcessor:
    """Audio processing with podcast-quality normalization."""
    
    def __init__(self, sample_rate: int = 44100):
        """Initialize audio processor.
        
        Args:
            sample_rate: Target sample rate for audio processing
        """
        self.sample_rate = sample_rate
        self.target_lufs = -16.0  # Podcast standard
        self.true_peak_limit = -1.0  # dBTP
    
    def load_audio(self, file_path: Path) -> Tuple[np.ndarray, int]:
        """Load audio file and return audio data and sample rate.
        
        Returns:
            Tuple of (audio_data, original_sample_rate)
        """
        try:
            audio, sr = librosa.load(file_path, sr=None, mono=False)
            return audio, sr
        except Exception as e:
            raise IOError(f"Failed to load audio file {file_path}: {e}")
    
    def save_audio(
        self, 
        audio: np.ndarray, 
        file_path: Path, 
        sample_rate: Optional[int] = None
    ) -> None:
        """Save audio data to file."""
        if sample_rate is None:
            sample_rate = self.sample_rate
        
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            sf.write(file_path, audio, sample_rate)
        except Exception as e:
            raise IOError(f"Failed to save audio file {file_path}: {e}")
    
    def resample_audio(self, audio: np.ndarray, original_sr: int, target_sr: Optional[int] = None) -> np.ndarray:
        """Resample audio to target sample rate."""
        if target_sr is None:
            target_sr = self.sample_rate
        
        if original_sr == target_sr:
            return audio
        
        return librosa.resample(audio, orig_sr=original_sr, target_sr=target_sr)
    
    def normalize_lufs(self, audio: np.ndarray, target_lufs: Optional[float] = None) -> np.ndarray:
        """Normalize audio to target LUFS using ffmpeg-normalize approach.
        
        This is a simplified implementation. For production use, consider using
        pyloudnorm or ffmpeg-normalize for proper broadcast-standard measurement.
        """
        if target_lufs is None:
            target_lufs = self.target_lufs
        
        # Simple RMS-based normalization as approximation
        # In production, use pyloudnorm for proper ITU-R BS.1770-4 measurement
        rms = np.sqrt(np.mean(audio ** 2))
        
        if rms == 0:
            return audio
        
        # Convert target LUFS to linear scale (approximation)
        # LUFS ≈ 20 * log10(RMS) for full-scale sine wave
        target_rms = 10 ** (target_lufs / 20.0)
        gain = target_rms / rms
        
        # Apply gain with limiting
        normalized = audio * gain
        
        # Simple peak limiting
        peak = np.max(np.abs(normalized))
        if peak > 0.95:  # Leave some headroom
            normalized = normalized * (0.95 / peak)
        
        return normalized
    
    def measure_lufs(self, audio: np.ndarray) -> float:
        """Measure LUFS of audio (simplified implementation).
        
        For accurate measurement, use pyloudnorm or ffmpeg-normalize.
        This is a basic RMS-based approximation.
        """
        rms = np.sqrt(np.mean(audio ** 2))
        
        if rms == 0:
            return -float('inf')
        
        # Convert RMS to approximate LUFS
        lufs = 20 * np.log10(rms)
        return lufs
    
    def measure_peak(self, audio: np.ndarray) -> float:
        """Measure peak level in dB."""
        peak = np.max(np.abs(audio))
        
        if peak == 0:
            return -float('inf')
        
        return 20 * np.log10(peak)
    
    def get_quality_metrics(self, audio: np.ndarray, duration_seconds: float) -> QualityMetrics:
        """Generate quality metrics for audio."""
        lufs = self.measure_lufs(audio)
        peak_db = self.measure_peak(audio)
        
        return QualityMetrics(
            lufs=lufs,
            peak_db=peak_db,
            duration_actual_seconds=int(duration_seconds)
        )
    
    def concatenate_audio(self, audio_segments: List[np.ndarray]) -> np.ndarray:
        """Concatenate multiple audio segments."""
        if not audio_segments:
            return np.array([])
        
        # Ensure all segments have same number of channels
        max_channels = max(seg.ndim for seg in audio_segments)
        
        normalized_segments = []
        for segment in audio_segments:
            if segment.ndim < max_channels:
                # Convert mono to stereo if needed
                if max_channels == 2:
                    segment = np.column_stack([segment, segment])
            normalized_segments.append(segment)
        
        return np.concatenate(normalized_segments, axis=0)
    
    def add_silence(self, duration_seconds: float) -> np.ndarray:
        """Generate silence of specified duration."""
        num_samples = int(duration_seconds * self.sample_rate)
        return np.zeros(num_samples)
    
    def fade_in(self, audio: np.ndarray, duration_seconds: float = 0.1) -> np.ndarray:
        """Apply fade-in to audio."""
        fade_samples = int(duration_seconds * self.sample_rate)
        fade_samples = min(fade_samples, len(audio))
        
        fade_curve = np.linspace(0, 1, fade_samples)
        
        faded = audio.copy()
        faded[:fade_samples] *= fade_curve
        
        return faded
    
    def fade_out(self, audio: np.ndarray, duration_seconds: float = 0.1) -> np.ndarray:
        """Apply fade-out to audio."""
        fade_samples = int(duration_seconds * self.sample_rate)
        fade_samples = min(fade_samples, len(audio))
        
        fade_curve = np.linspace(1, 0, fade_samples)
        
        faded = audio.copy()
        faded[-fade_samples:] *= fade_curve
        
        return faded
    
    def crossfade(
        self, 
        audio1: np.ndarray, 
        audio2: np.ndarray, 
        duration_seconds: float = 0.1
    ) -> np.ndarray:
        """Crossfade between two audio segments."""
        fade_samples = int(duration_seconds * self.sample_rate)
        
        # Ensure we don't exceed audio lengths
        fade_samples = min(fade_samples, len(audio1), len(audio2))
        
        if fade_samples <= 0:
            return np.concatenate([audio1, audio2])
        
        # Create fade curves
        fade_out_curve = np.linspace(1, 0, fade_samples)
        fade_in_curve = np.linspace(0, 1, fade_samples)
        
        # Apply fades
        audio1_faded = audio1.copy()
        audio1_faded[-fade_samples:] *= fade_out_curve
        
        audio2_faded = audio2.copy()
        audio2_faded[:fade_samples] *= fade_in_curve
        
        # Mix crossfade region
        crossfade_region = (
            audio1_faded[-fade_samples:] + 
            audio2_faded[:fade_samples]
        )
        
        # Concatenate
        result = np.concatenate([
            audio1_faded[:-fade_samples],
            crossfade_region,
            audio2_faded[fade_samples:]
        ])
        
        return result
    
    def trim_silence(
        self, 
        audio: np.ndarray, 
        threshold_db: float = -40.0,
        frame_length: int = 2048,
        hop_length: int = 512
    ) -> np.ndarray:
        """Trim leading and trailing silence."""
        # Use librosa's trim function
        trimmed, _ = librosa.effects.trim(
            audio,
            top_db=-threshold_db,
            frame_length=frame_length,
            hop_length=hop_length
        )
        
        return trimmed
    
    def apply_eq(
        self, 
        audio: np.ndarray, 
        eq_settings: Optional[Dict[str, float]] = None
    ) -> np.ndarray:
        """Apply basic EQ settings.
        
        This is a simplified implementation. For production use,
        consider using more sophisticated filtering libraries.
        """
        if eq_settings is None:
            # Default podcast EQ: slight high-pass and presence boost
            eq_settings = {
                'high_pass_hz': 80.0,
                'presence_boost_hz': 3000.0,
                'presence_boost_db': 2.0
            }
        
        processed = audio.copy()
        
        # Simple high-pass filter using librosa
        if 'high_pass_hz' in eq_settings:
            hp_freq = eq_settings['high_pass_hz']
            # This is a very basic implementation
            # Use scipy.signal for proper filter design
            processed = librosa.effects.preemphasis(processed, coef=0.97)
        
        return processed
    
    def process_for_podcast(
        self, 
        audio: np.ndarray, 
        original_sr: int,
        target_lufs: Optional[float] = None,
        apply_eq: bool = True,
        trim_silence: bool = True
    ) -> Tuple[np.ndarray, QualityMetrics]:
        """Complete podcast processing pipeline."""
        
        # Resample if needed
        if original_sr != self.sample_rate:
            audio = self.resample_audio(audio, original_sr, self.sample_rate)
        
        # Trim silence
        if trim_silence:
            audio = self.trim_silence(audio)
        
        # Apply EQ
        if apply_eq:
            audio = self.apply_eq(audio)
        
        # Normalize LUFS
        audio = self.normalize_lufs(audio, target_lufs)
        
        # Add subtle fades
        audio = self.fade_in(audio, 0.01)
        audio = self.fade_out(audio, 0.01)
        
        # Calculate duration
        duration = len(audio) / self.sample_rate
        
        # Generate quality metrics
        metrics = self.get_quality_metrics(audio, duration)
        
        return audio, metrics
    
    def create_audio_segments(
        self,
        segment_configs: List[AudioSegment],
        output_dir: Path,
        base_filename: str = "segment"
    ) -> List[Path]:
        """Create individual audio segment files."""
        output_files = []
        
        for i, segment in enumerate(segment_configs):
            # Generate silence for this segment duration
            audio = self.add_silence(segment.duration_seconds)
            
            # Apply fade in/out for natural sound
            audio = self.fade_in(audio, 0.05)
            audio = self.fade_out(audio, 0.05)
            
            # Save segment
            filename = f"{base_filename}_{i:03d}_{segment.speaker or 'unknown'}.wav"
            output_path = output_dir / filename
            
            self.save_audio(audio, output_path)
            output_files.append(output_path)
        
        return output_files