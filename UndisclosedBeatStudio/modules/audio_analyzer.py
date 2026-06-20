"""
Audio Analyzer - BPM detection, key detection, LUFS measurement, and beat structure analysis.
"""

import numpy as np
import wave
import struct
import os


class AudioAnalyzer:
    """Analyzes audio files for BPM, key, loudness, and structure."""
    
    # Musical key names
    KEY_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    MINOR_KEYS = ['Am', 'A#m', 'Bm', 'Cm', 'C#m', 'Dm', 'D#m', 'Em', 'Fm', 'F#m', 'Gm', 'G#m']
    
    def __init__(self):
        self._librosa = None
    
    def _get_librosa(self):
        """Lazy import librosa."""
        if self._librosa is None:
            import librosa
            self._librosa = librosa
        return self._librosa
    
    def analyze_full(self, audio_path):
        """Perform full analysis of an audio file."""
        results = {
            "bpm": 0,
            "key": "Unknown",
            "duration": 0.0,
            "lufs": 0.0,
            "sample_rate": 0,
            "channels": 0,
            "bit_depth": 0,
            "structure": [],
        }
        
        try:
            librosa = self._get_librosa()
            y, sr = librosa.load(audio_path, sr=None, mono=True)
            
            results["sample_rate"] = sr
            results["duration"] = librosa.get_duration(y=y, sr=sr)
            
            # BPM Detection
            results["bpm"] = self._detect_bpm(y, sr)
            
            # Key Detection
            results["key"] = self._detect_key(y, sr)
            
            # LUFS Measurement
            results["lufs"] = self._measure_lufs(y, sr)
            
            # Beat Structure Detection
            results["structure"] = self._detect_structure(y, sr, results["bpm"])
            
            # WAV info
            try:
                with wave.open(audio_path, 'r') as wf:
                    results["channels"] = wf.getnchannels()
                    results["bit_depth"] = wf.getsampwidth() * 8
            except Exception:
                pass
            
        except Exception as e:
            results["error"] = str(e)
        
        return results
    
    def _detect_bpm(self, y, sr):
        """Detect BPM using librosa."""
        librosa = self._get_librosa()
        tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
        if hasattr(tempo, '__len__'):
            tempo = tempo[0]
        return round(float(tempo))
    
    def _detect_key(self, y, sr):
        """Detect musical key using chroma features."""
        librosa = self._get_librosa()
        
        # Compute chroma
        chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
        chroma_mean = np.mean(chroma, axis=1)
        
        # Krumhansl-Schmuckler key profiles
        major_profile = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
        minor_profile = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
        
        best_corr = -1
        best_key = "C"
        
        for i in range(12):
            # Rotate chroma to test each key
            rotated = np.roll(chroma_mean, -i)
            
            # Test major
            corr_major = np.corrcoef(rotated, major_profile)[0, 1]
            if corr_major > best_corr:
                best_corr = corr_major
                best_key = f"{self.KEY_NAMES[i]} Major"
            
            # Test minor
            corr_minor = np.corrcoef(rotated, minor_profile)[0, 1]
            if corr_minor > best_corr:
                best_corr = corr_minor
                best_key = f"{self.KEY_NAMES[i]} Minor"
        
        return best_key
    
    def _measure_lufs(self, y, sr):
        """Measure integrated LUFS (simplified)."""
        # K-weighting approximation
        # For accurate LUFS, we'd need proper K-weighting filters
        # This is a reasonable approximation for beat production
        
        # RMS-based LUFS approximation
        # True LUFS requires ITU-R BS.1770 gating
        block_size = int(0.4 * sr)  # 400ms blocks
        n_blocks = len(y) // block_size
        
        if n_blocks == 0:
            rms = np.sqrt(np.mean(y**2))
            return 20 * np.log10(rms + 1e-10) - 0.691
        
        block_powers = []
        for i in range(n_blocks):
            block = y[i * block_size:(i + 1) * block_size]
            power = np.mean(block**2)
            block_powers.append(power)
        
        # Absolute gate at -70 LUFS
        abs_gate = 10**((-70 + 0.691) / 10)
        gated_powers = [p for p in block_powers if p > abs_gate]
        
        if not gated_powers:
            return -70.0
        
        # Relative gate
        avg_power = np.mean(gated_powers)
        rel_gate = avg_power * 10**(-10/10)
        final_powers = [p for p in gated_powers if p > rel_gate]
        
        if not final_powers:
            return -70.0
        
        integrated_power = np.mean(final_powers)
        lufs = 10 * np.log10(integrated_power + 1e-10) - 0.691
        
        return round(lufs, 1)
    
    def _detect_structure(self, y, sr, bpm):
        """Detect beat structure (intro, verse, chorus, outro)."""
        librosa = self._get_librosa()
        
        structure = []
        duration = librosa.get_duration(y=y, sr=sr)
        
        # Use onset strength and spectral features to segment
        try:
            # Compute onset envelope
            onset_env = librosa.onset.onset_strength(y=y, sr=sr)
            
            # Segment using structural features
            # Simple approach: divide into sections based on energy changes
            hop_length = 512
            n_frames = len(onset_env)
            
            # Compute energy in windows
            window_size = int(4 * sr / hop_length)  # 4-second windows
            n_windows = max(1, n_frames // window_size)
            
            energies = []
            for i in range(n_windows):
                start = i * window_size
                end = min(start + window_size, n_frames)
                energies.append(np.mean(onset_env[start:end]))
            
            if not energies:
                return [{"label": "Full Track", "start": 0.0, "end": duration}]
            
            # Normalize energies
            max_energy = max(energies) if energies else 1
            energies = [e / max_energy for e in energies]
            
            # Simple structure detection
            avg_energy = np.mean(energies)
            
            current_time = 0.0
            section_duration = duration / n_windows
            
            for i, energy in enumerate(energies):
                start_time = i * section_duration
                end_time = (i + 1) * section_duration
                
                if i == 0 and energy < avg_energy * 0.7:
                    label = "Intro"
                elif i == n_windows - 1 and energy < avg_energy * 0.7:
                    label = "Outro"
                elif energy > avg_energy * 1.2:
                    label = "Chorus"
                elif energy < avg_energy * 0.6:
                    label = "Bridge"
                else:
                    label = "Verse"
                
                structure.append({
                    "label": label,
                    "start": round(start_time, 1),
                    "end": round(end_time, 1)
                })
            
            # Merge consecutive same-label sections
            merged = []
            for section in structure:
                if merged and merged[-1]["label"] == section["label"]:
                    merged[-1]["end"] = section["end"]
                else:
                    merged.append(section)
            
            return merged
            
        except Exception:
            return [{"label": "Full Track", "start": 0.0, "end": duration}]
    
    def generate_chapter_markers(self, structure):
        """Generate YouTube chapter markers from structure."""
        chapters = []
        for section in structure:
            minutes = int(section["start"] // 60)
            seconds = int(section["start"] % 60)
            timestamp = f"{minutes}:{seconds:02d}"
            chapters.append(f"{timestamp} {section['label']}")
        return "\n".join(chapters)
    
    def get_energy_envelope(self, audio_path, fps, duration):
        """Get per-frame energy envelope for reactive effects."""
        try:
            librosa = self._get_librosa()
            y, sr = librosa.load(audio_path, sr=22050, mono=True)
            
            hop_length = int(sr / fps)
            n_frames = int(duration * fps)
            
            # RMS energy per frame
            rms = librosa.feature.rms(y=y, frame_length=hop_length*2, hop_length=hop_length)[0]
            
            # Normalize
            if len(rms) > 0:
                max_rms = np.max(rms)
                if max_rms > 0:
                    rms = rms / max_rms
            
            # Pad or trim to match frame count
            if len(rms) < n_frames:
                rms = np.pad(rms, (0, n_frames - len(rms)))
            else:
                rms = rms[:n_frames]
            
            return rms.tolist()
        except Exception:
            return [0.5] * int(duration * fps)
