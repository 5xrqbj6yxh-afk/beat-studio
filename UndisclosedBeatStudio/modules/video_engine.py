"""
Video Engine - Handles FFmpeg-based video generation with visualizers and effects.
"""

import os
import sys
import subprocess
import tempfile
import json
import shutil
import struct
import wave
import math
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from modules.settings_manager import SettingsManager


def get_ffmpeg_path():
    """Get the path to the bundled FFmpeg executable."""
    if getattr(sys, 'frozen', False):
        # Running as compiled exe
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    ffmpeg = os.path.join(base_dir, "ffmpeg", "ffmpeg.exe")
    if os.path.exists(ffmpeg):
        return ffmpeg
    
    # Try system PATH
    ffmpeg_system = shutil.which("ffmpeg")
    if ffmpeg_system:
        return ffmpeg_system
    
    # Fallback
    return "ffmpeg"


def get_ffprobe_path():
    """Get the path to ffprobe."""
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    ffprobe = os.path.join(base_dir, "ffmpeg", "ffprobe.exe")
    if os.path.exists(ffprobe):
        return ffprobe
    
    ffprobe_system = shutil.which("ffprobe")
    if ffprobe_system:
        return ffprobe_system
    
    return "ffprobe"


class VideoEngine:
    """Core video rendering engine using FFmpeg."""
    
    def __init__(self, settings: SettingsManager):
        self.settings = settings
        self.ffmpeg = get_ffmpeg_path()
        self.ffprobe = get_ffprobe_path()
        self.temp_dir = tempfile.mkdtemp(prefix="beat_studio_")
    
    def get_resolution(self):
        """Get output resolution as (width, height)."""
        res = self.settings.get("output_resolution", "1080p")
        aspect = self.settings.get("default_aspect_ratio", "16:9")
        
        resolutions = {
            "720p": (1280, 720),
            "1080p": (1920, 1080),
            "1440p": (2560, 1440),
            "4K": (3840, 2160),
        }
        
        w, h = resolutions.get(res, (1920, 1080))
        
        if aspect == "9:16":
            w, h = h, w
        elif aspect == "1:1":
            w = h = min(w, h)
        elif aspect == "4:3":
            w = int(h * 4 / 3)
        
        return w, h
    
    def get_audio_duration(self, audio_path):
        """Get audio duration in seconds."""
        try:
            cmd = [self.ffprobe, "-v", "quiet", "-print_format", "json",
                   "-show_format", audio_path]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            info = json.loads(result.stdout)
            return float(info["format"]["duration"])
        except Exception:
            # Fallback: use wave module
            try:
                with wave.open(audio_path, 'r') as wf:
                    frames = wf.getnframes()
                    rate = wf.getframerate()
                    return frames / float(rate)
            except Exception:
                return 180.0  # Default 3 minutes
    
    def get_audio_samples(self, audio_path, num_samples=1000):
        """Get audio amplitude samples for visualization."""
        try:
            with wave.open(audio_path, 'r') as wf:
                n_frames = wf.getnframes()
                n_channels = wf.getnchannels()
                sample_width = wf.getsampwidth()
                
                raw_data = wf.readframes(n_frames)
                
                if sample_width == 2:
                    fmt = f"<{n_frames * n_channels}h"
                    samples = struct.unpack(fmt, raw_data)
                elif sample_width == 3:
                    # 24-bit audio
                    samples = []
                    for i in range(0, len(raw_data), 3):
                        val = int.from_bytes(raw_data[i:i+3], byteorder='little', signed=True)
                        samples.append(val)
                else:
                    fmt = f"<{n_frames * n_channels}i"
                    samples = struct.unpack(fmt, raw_data)
                
                # Convert to mono if stereo
                if n_channels == 2:
                    samples = [(samples[i] + samples[i+1]) / 2 for i in range(0, len(samples), 2)]
                
                # Downsample to num_samples
                step = max(1, len(samples) // num_samples)
                downsampled = [samples[i] for i in range(0, len(samples), step)][:num_samples]
                
                # Normalize to 0-1
                max_val = max(abs(s) for s in downsampled) if downsampled else 1
                normalized = [abs(s) / max_val for s in downsampled]
                
                return normalized
        except Exception:
            return [0.5] * num_samples
    
    def get_audio_spectrum_frames(self, audio_path, fps, duration, n_bars=64):
        """Generate spectrum data for each frame of the video."""
        try:
            import librosa
            y, sr = librosa.load(audio_path, sr=22050, mono=True)
            
            hop_length = int(sr / fps)
            n_frames = int(duration * fps)
            
            # Compute STFT
            stft = librosa.stft(y, n_fft=2048, hop_length=hop_length)
            magnitude = np.abs(stft)
            
            # Reduce to n_bars frequency bins
            frames_data = []
            freq_bins = magnitude.shape[0]
            bin_size = max(1, freq_bins // n_bars)
            
            for frame_idx in range(min(n_frames, magnitude.shape[1])):
                frame_spectrum = []
                for bar in range(n_bars):
                    start = bar * bin_size
                    end = min(start + bin_size, freq_bins)
                    val = float(np.mean(magnitude[start:end, frame_idx]))
                    frame_spectrum.append(val)
                
                # Normalize
                max_val = max(frame_spectrum) if frame_spectrum else 1.0
                if max_val > 0:
                    frame_spectrum = [v / max_val for v in frame_spectrum]
                frames_data.append(frame_spectrum)
            
            # Pad if needed
            while len(frames_data) < n_frames:
                frames_data.append([0.0] * n_bars)
            
            return frames_data
        except Exception:
            n_frames = int(duration * fps)
            return [[0.3] * n_bars for _ in range(n_frames)]
    
    def prepare_cover_image(self, image_path, width, height):
        """Prepare cover image: scale/pad to target resolution."""
        img = Image.open(image_path).convert("RGB")
        
        # Calculate scaling
        img_ratio = img.width / img.height
        target_ratio = width / height
        
        if img_ratio > target_ratio:
            # Image is wider - fit to width, pad top/bottom
            new_width = width
            new_height = int(width / img_ratio)
        else:
            # Image is taller - fit to height, pad left/right
            new_height = height
            new_width = int(height * img_ratio)
        
        img_resized = img.resize((new_width, new_height), Image.LANCZOS)
        
        # Create black background and paste centered
        canvas = Image.new("RGB", (width, height), (0, 0, 0))
        x_offset = (width - new_width) // 2
        y_offset = (height - new_height) // 2
        canvas.paste(img_resized, (x_offset, y_offset))
        
        return canvas
    
    def apply_ken_burns(self, base_image, frame_idx, total_frames, style="slow_zoom"):
        """Apply Ken Burns effect (slow zoom/pan) to image."""
        w, h = base_image.size
        
        if style == "none":
            return base_image
        
        progress = frame_idx / max(total_frames - 1, 1)
        
        if style == "slow_zoom":
            # Zoom from 100% to 110%
            scale = 1.0 + 0.1 * progress
            new_w = int(w * scale)
            new_h = int(h * scale)
            img = base_image.resize((new_w, new_h), Image.LANCZOS)
            # Crop center
            left = (new_w - w) // 2
            top = (new_h - h) // 2
            return img.crop((left, top, left + w, top + h))
        
        elif style == "slow_pan":
            # Pan from left to right
            scale = 1.1
            new_w = int(w * scale)
            new_h = int(h * scale)
            img = base_image.resize((new_w, new_h), Image.LANCZOS)
            max_offset = new_w - w
            left = int(max_offset * progress)
            top = (new_h - h) // 2
            return img.crop((left, top, left + w, top + h))
        
        elif style == "zoom_and_pan":
            scale = 1.0 + 0.08 * progress
            new_w = int(w * scale)
            new_h = int(h * scale)
            img = base_image.resize((new_w, new_h), Image.LANCZOS)
            max_x = new_w - w
            max_y = new_h - h
            left = int(max_x * progress * 0.5)
            top = int(max_y * (1 - progress) * 0.5)
            return img.crop((left, top, left + w, top + h))
        
        elif style == "pulse":
            # Subtle pulse effect
            scale = 1.0 + 0.03 * math.sin(progress * math.pi * 4)
            new_w = int(w * scale)
            new_h = int(h * scale)
            img = base_image.resize((new_w, new_h), Image.LANCZOS)
            left = (new_w - w) // 2
            top = (new_h - h) // 2
            return img.crop((left, top, left + w, top + h))
        
        return base_image
    
    def apply_reactive_color_grading(self, image, energy_level):
        """Apply reactive color grading based on audio energy."""
        import numpy as np
        
        img_array = np.array(image, dtype=np.float32)
        
        # Shift warm during high energy, cool during low
        if energy_level > 0.6:
            # Warm shift (increase red, decrease blue)
            warmth = (energy_level - 0.6) * 2.5  # 0 to 1
            img_array[:, :, 0] = np.clip(img_array[:, :, 0] + warmth * 20, 0, 255)
            img_array[:, :, 2] = np.clip(img_array[:, :, 2] - warmth * 15, 0, 255)
        elif energy_level < 0.3:
            # Cool shift (increase blue, decrease red)
            coolness = (0.3 - energy_level) * 3.3  # 0 to 1
            img_array[:, :, 2] = np.clip(img_array[:, :, 2] + coolness * 20, 0, 255)
            img_array[:, :, 0] = np.clip(img_array[:, :, 0] - coolness * 10, 0, 255)
        
        # Brightness boost on energy
        brightness = 1.0 + (energy_level - 0.5) * 0.15
        img_array = np.clip(img_array * brightness, 0, 255)
        
        return Image.fromarray(img_array.astype(np.uint8))
    
    def draw_spectrum_bars(self, image, spectrum_data, accent_color="#8B5CF6"):
        """Draw spectrum bar visualizer on image."""
        draw = ImageDraw.Draw(image)
        w, h = image.size
        
        n_bars = len(spectrum_data)
        bar_width = max(2, (w - 100) // n_bars)
        gap = max(1, bar_width // 4)
        actual_bar_width = bar_width - gap
        max_bar_height = int(h * 0.25)
        
        start_x = (w - n_bars * bar_width) // 2
        base_y = int(h * 0.85)
        
        # Parse accent color
        r, g, b = self._hex_to_rgb(accent_color)
        
        for i, val in enumerate(spectrum_data):
            bar_height = int(val * max_bar_height)
            x = start_x + i * bar_width
            
            # Gradient color based on height
            intensity = min(1.0, val * 1.5)
            cr = int(r * intensity)
            cg = int(g * intensity)
            cb = int(b * intensity)
            
            if bar_height > 0:
                draw.rectangle(
                    [x, base_y - bar_height, x + actual_bar_width, base_y],
                    fill=(cr, cg, cb, 200)
                )
        
        return image
    
    def draw_waveform(self, image, samples, position, total_positions, accent_color="#8B5CF6"):
        """Draw waveform visualizer."""
        draw = ImageDraw.Draw(image)
        w, h = image.size
        
        center_y = int(h * 0.8)
        max_amplitude = int(h * 0.12)
        
        # Get a window of samples around current position
        window_size = 200
        start = int((position / total_positions) * (len(samples) - window_size))
        start = max(0, start)
        window = samples[start:start + window_size]
        
        r, g, b = self._hex_to_rgb(accent_color)
        
        step = max(1, w // len(window)) if window else 1
        points = []
        for i, val in enumerate(window):
            x = int(i * (w / len(window)))
            y = center_y - int(val * max_amplitude)
            points.append((x, y))
        
        # Draw waveform line
        if len(points) > 1:
            for i in range(len(points) - 1):
                draw.line([points[i], points[i+1]], fill=(r, g, b), width=2)
            # Mirror below
            for i in range(len(points) - 1):
                p1 = (points[i][0], 2 * center_y - points[i][1])
                p2 = (points[i+1][0], 2 * center_y - points[i+1][1])
                draw.line([p1, p2], fill=(r, g, b, 128), width=2)
        
        return image
    
    def draw_circular_visualizer(self, image, spectrum_data, accent_color="#8B5CF6"):
        """Draw circular visualizer."""
        draw = ImageDraw.Draw(image)
        w, h = image.size
        
        center_x, center_y = w // 2, int(h * 0.5)
        base_radius = min(w, h) // 6
        max_bar_length = min(w, h) // 8
        
        r, g, b = self._hex_to_rgb(accent_color)
        n_bars = len(spectrum_data)
        
        for i, val in enumerate(spectrum_data):
            angle = (2 * math.pi * i) / n_bars - math.pi / 2
            bar_length = int(val * max_bar_length)
            
            x1 = center_x + int(base_radius * math.cos(angle))
            y1 = center_y + int(base_radius * math.sin(angle))
            x2 = center_x + int((base_radius + bar_length) * math.cos(angle))
            y2 = center_y + int((base_radius + bar_length) * math.sin(angle))
            
            intensity = min(1.0, val * 1.5)
            cr = int(r * intensity)
            cg = int(g * intensity)
            cb = int(b * intensity)
            
            draw.line([(x1, y1), (x2, y2)], fill=(cr, cg, cb), width=3)
        
        return image
    
    def draw_text_overlay(self, image, beat_title="", producer_name="", socials="", font_name="Arial", font_size=24):
        """Draw text overlays on the image."""
        draw = ImageDraw.Draw(image)
        w, h = image.size
        
        # Try to load font
        try:
            font_large = ImageFont.truetype(font_name, font_size + 8)
            font_small = ImageFont.truetype(font_name, font_size - 4)
        except Exception:
            try:
                font_large = ImageFont.truetype("arial.ttf", font_size + 8)
                font_small = ImageFont.truetype("arial.ttf", font_size - 4)
            except Exception:
                font_large = ImageFont.load_default()
                font_small = ImageFont.load_default()
        
        # Beat title at top
        if beat_title:
            bbox = draw.textbbox((0, 0), beat_title, font=font_large)
            text_w = bbox[2] - bbox[0]
            x = (w - text_w) // 2
            y = int(h * 0.05)
            # Shadow
            draw.text((x + 2, y + 2), beat_title, fill=(0, 0, 0), font=font_large)
            draw.text((x, y), beat_title, fill=(255, 255, 255), font=font_large)
        
        # Social handles at bottom
        if socials:
            bbox = draw.textbbox((0, 0), socials, font=font_small)
            text_w = bbox[2] - bbox[0]
            x = (w - text_w) // 2
            y = int(h * 0.93)
            draw.text((x + 1, y + 1), socials, fill=(0, 0, 0), font=font_small)
            draw.text((x, y), socials, fill=(200, 200, 200), font=font_small)
        
        return image
    
    def draw_watermark(self, image, watermark_path, opacity=0.7, position="bottom_right"):
        """Overlay watermark on image."""
        if not watermark_path or not os.path.exists(watermark_path):
            return image
        
        try:
            wm = Image.open(watermark_path).convert("RGBA")
            w, h = image.size
            
            # Scale watermark to 15% of image width
            wm_width = int(w * 0.15)
            wm_ratio = wm.height / wm.width
            wm_height = int(wm_width * wm_ratio)
            wm = wm.resize((wm_width, wm_height), Image.LANCZOS)
            
            # Apply opacity
            alpha = wm.split()[3]
            alpha = alpha.point(lambda p: int(p * opacity))
            wm.putalpha(alpha)
            
            # Position
            margin = 20
            if position == "bottom_right":
                pos = (w - wm_width - margin, h - wm_height - margin)
            elif position == "bottom_left":
                pos = (margin, h - wm_height - margin)
            elif position == "top_right":
                pos = (w - wm_width - margin, margin)
            elif position == "top_left":
                pos = (margin, margin)
            else:
                pos = (w - wm_width - margin, h - wm_height - margin)
            
            # Composite
            image = image.convert("RGBA")
            image.paste(wm, pos, wm)
            image = image.convert("RGB")
        except Exception:
            pass
        
        return image
    
    def apply_intro_fade(self, image, frame_idx, intro_frames):
        """Apply fade-from-black intro effect."""
        if frame_idx >= intro_frames or intro_frames == 0:
            return image
        
        opacity = frame_idx / intro_frames
        img_array = np.array(image, dtype=np.float32)
        img_array = img_array * opacity
        return Image.fromarray(img_array.astype(np.uint8))
    
    def apply_outro_fade(self, image, frame_idx, total_frames, outro_frames):
        """Apply fade-to-black outro effect."""
        frames_from_end = total_frames - frame_idx
        if frames_from_end >= outro_frames or outro_frames == 0:
            return image
        
        opacity = frames_from_end / outro_frames
        img_array = np.array(image, dtype=np.float32)
        img_array = img_array * opacity
        return Image.fromarray(img_array.astype(np.uint8))
    
    def render_video(self, audio_path, image_path, output_path, 
                     progress_callback=None, beat_title="", 
                     visualizer_style="spectrum_bars", cover_animation="slow_zoom",
                     reactive_grading=True, parallax=False,
                     show_title=True, show_socials=True,
                     watermark_path="", font_name="Arial"):
        """Render the final video with all effects."""
        
        width, height = self.get_resolution()
        fps = self.settings.get("output_fps", 30)
        duration = self.get_audio_duration(audio_path)
        
        # Handle loop mode
        loop_target = self.settings.get("loop_target_duration", 0)
        loop_audio = False
        if loop_target and duration < loop_target:
            loop_audio = True
            target_duration = loop_target
        else:
            target_duration = duration
        
        # Add intro/outro/end screen time
        intro_dur = self.settings.get("intro_duration", 1.5)
        outro_dur = self.settings.get("outro_duration", 2.0)
        end_screen_dur = self.settings.get("end_screen_duration", 0)
        
        total_duration = target_duration + end_screen_dur
        total_frames = int(total_duration * fps)
        intro_frames = int(intro_dur * fps)
        outro_frames = int(outro_dur * fps)
        
        if progress_callback:
            progress_callback(0.05, "Preparing cover image...")
        
        # Prepare base image
        base_image = self.prepare_cover_image(image_path, width, height)
        
        if progress_callback:
            progress_callback(0.1, "Analyzing audio...")
        
        # Get audio data for visualizer
        audio_samples = self.get_audio_samples(audio_path, num_samples=total_frames)
        
        spectrum_frames = None
        if visualizer_style in ["spectrum_bars", "circular", "spectrum_analyzer", "particles"]:
            spectrum_frames = self.get_audio_spectrum_frames(audio_path, fps, total_duration)
        
        # Get settings
        accent_color = self.settings.get("accent_color", "#8B5CF6")
        producer_name = self.settings.get("producer_name", "")
        socials = self.settings.get("social_handles", {})
        social_text = ""
        if show_socials:
            parts = []
            if socials.get("instagram"):
                parts.append(f"IG: {socials['instagram']}")
            if socials.get("twitter"):
                parts.append(f"X: {socials['twitter']}")
            social_text = "  |  ".join(parts)
        
        if progress_callback:
            progress_callback(0.15, "Generating video frames...")
        
        # Generate frames and pipe to FFmpeg
        frames_dir = os.path.join(self.temp_dir, "frames")
        os.makedirs(frames_dir, exist_ok=True)
        
        # Start FFmpeg process for piping frames
        audio_input_args = []
        if loop_audio:
            audio_input_args = ["-stream_loop", "-1"]
        
        # We'll write frames as images and then combine with FFmpeg
        # For efficiency, pipe raw frames to FFmpeg stdin
        ffmpeg_cmd = [
            self.ffmpeg, "-y",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-s", f"{width}x{height}",
            "-pix_fmt", "rgb24",
            "-r", str(fps),
            "-i", "-",  # stdin for video
        ] + audio_input_args + [
            "-i", audio_path,
            "-t", str(total_duration),
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "320k",
            "-shortest",
            output_path
        ]
        
        # Handle audio normalization
        if self.settings.get("normalize_audio", False):
            target_lufs = self.settings.get("target_lufs", -14.0)
            # Add loudnorm filter
            ffmpeg_cmd = [
                self.ffmpeg, "-y",
                "-f", "rawvideo",
                "-vcodec", "rawvideo",
                "-s", f"{width}x{height}",
                "-pix_fmt", "rgb24",
                "-r", str(fps),
                "-i", "-",
            ] + audio_input_args + [
                "-i", audio_path,
                "-t", str(total_duration),
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", "18",
                "-pix_fmt", "yuv420p",
                "-af", f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11",
                "-c:a", "aac",
                "-b:a", "320k",
                "-shortest",
                output_path
            ]
        
        # Add fade in/out audio filters
        fade_in = self.settings.get("fade_in_duration", 0)
        fade_out = self.settings.get("fade_out_duration", 0)
        audio_filters = []
        
        if self.settings.get("normalize_audio", False):
            target_lufs = self.settings.get("target_lufs", -14.0)
            audio_filters.append(f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11")
        
        if fade_in > 0:
            audio_filters.append(f"afade=t=in:st=0:d={fade_in}")
        if fade_out > 0:
            fade_start = max(0, target_duration - fade_out)
            audio_filters.append(f"afade=t=out:st={fade_start}:d={fade_out}")
        
        af_str = ",".join(audio_filters) if audio_filters else None
        
        # Rebuild command with proper audio filter
        ffmpeg_cmd = [
            self.ffmpeg, "-y",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-s", f"{width}x{height}",
            "-pix_fmt", "rgb24",
            "-r", str(fps),
            "-i", "-",
        ] + audio_input_args + [
            "-i", audio_path,
            "-t", str(total_duration),
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-pix_fmt", "yuv420p",
        ]
        
        if af_str:
            ffmpeg_cmd.extend(["-af", af_str])
        
        ffmpeg_cmd.extend([
            "-c:a", "aac",
            "-b:a", "320k",
            "-shortest",
            output_path
        ])
        
        # Start FFmpeg
        process = subprocess.Popen(
            ffmpeg_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        # Generate and pipe frames
        try:
            for frame_idx in range(total_frames):
                # Start with base image (apply Ken Burns)
                frame = self.apply_ken_burns(base_image.copy(), frame_idx, total_frames, cover_animation)
                
                # Reactive color grading
                if reactive_grading and frame_idx < len(audio_samples):
                    energy = audio_samples[frame_idx]
                    frame = self.apply_reactive_color_grading(frame, energy)
                
                # Draw visualizer
                if spectrum_frames and frame_idx < len(spectrum_frames):
                    spectrum = spectrum_frames[frame_idx]
                    
                    if visualizer_style == "spectrum_bars":
                        frame = self.draw_spectrum_bars(frame, spectrum, accent_color)
                    elif visualizer_style == "circular":
                        frame = self.draw_circular_visualizer(frame, spectrum, accent_color)
                    elif visualizer_style == "spectrum_analyzer":
                        frame = self.draw_spectrum_bars(frame, spectrum, accent_color)
                    elif visualizer_style == "particles":
                        frame = self.draw_circular_visualizer(frame, spectrum, accent_color)
                elif visualizer_style == "waveform":
                    frame = self.draw_waveform(frame, audio_samples, frame_idx, total_frames, accent_color)
                elif visualizer_style == "stereo_width":
                    # Simple stereo width indicator (use spectrum bars as fallback)
                    if spectrum_frames and frame_idx < len(spectrum_frames):
                        frame = self.draw_spectrum_bars(frame, spectrum_frames[frame_idx], accent_color)
                
                # Text overlays
                title_text = beat_title if show_title else ""
                frame = self.draw_text_overlay(frame, title_text, producer_name, social_text, font_name)
                
                # Watermark
                if watermark_path:
                    frame = self.draw_watermark(frame, watermark_path,
                                              self.settings.get("watermark_opacity", 0.7),
                                              self.settings.get("watermark_position", "bottom_right"))
                
                # Intro fade
                frame = self.apply_intro_fade(frame, frame_idx, intro_frames)
                
                # Outro fade
                frame = self.apply_outro_fade(frame, frame_idx, total_frames, outro_frames)
                
                # Write frame to FFmpeg
                frame_bytes = np.array(frame).tobytes()
                process.stdin.write(frame_bytes)
                
                # Progress update
                if progress_callback and frame_idx % (fps * 2) == 0:
                    progress = 0.15 + 0.8 * (frame_idx / total_frames)
                    elapsed_sec = frame_idx / fps
                    progress_callback(progress, f"Rendering: {elapsed_sec:.0f}s / {total_duration:.0f}s")
            
            process.stdin.close()
            process.wait(timeout=120)
            
        except Exception as e:
            process.kill()
            raise RuntimeError(f"Video rendering failed: {e}")
        
        if process.returncode != 0:
            stderr = process.stderr.read().decode() if process.stderr else ""
            raise RuntimeError(f"FFmpeg error: {stderr[:500]}")
        
        if progress_callback:
            progress_callback(0.95, "Finalizing...")
        
        # Export thumbnail
        self._export_thumbnail(image_path, output_path, width, height)
        
        # Export audio preview clip (30 seconds)
        self._export_preview_clip(audio_path, output_path)
        
        # Generate waveform thumbnail
        self._export_waveform_thumbnail(audio_path, image_path, output_path, accent_color)
        
        if progress_callback:
            progress_callback(1.0, "Complete!")
        
        # Cleanup temp
        try:
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        except Exception:
            pass
    
    def _export_thumbnail(self, image_path, video_path, width, height):
        """Export YouTube thumbnail."""
        try:
            img = Image.open(image_path).convert("RGB")
            img = img.resize((1280, 720), Image.LANCZOS)
            thumb_path = video_path.replace(".mp4", "_thumbnail.jpg")
            img.save(thumb_path, "JPEG", quality=95)
        except Exception:
            pass
    
    def _export_preview_clip(self, audio_path, video_path):
        """Export 30-second audio preview clip."""
        try:
            preview_path = video_path.replace(".mp4", "_preview.mp3")
            cmd = [
                self.ffmpeg, "-y",
                "-i", audio_path,
                "-t", "30",
                "-af", "afade=t=in:st=0:d=1,afade=t=out:st=28:d=2",
                "-b:a", "192k",
                preview_path
            ]
            subprocess.run(cmd, capture_output=True, timeout=30)
        except Exception:
            pass
    
    def _export_waveform_thumbnail(self, audio_path, image_path, video_path, accent_color):
        """Generate a waveform-style thumbnail."""
        try:
            # Create thumbnail with waveform overlay
            img = Image.open(image_path).convert("RGB")
            img = img.resize((1280, 720), Image.LANCZOS)
            
            # Darken slightly
            img_array = np.array(img, dtype=np.float32) * 0.7
            img = Image.fromarray(img_array.astype(np.uint8))
            
            # Draw waveform
            samples = self.get_audio_samples(audio_path, num_samples=200)
            draw = ImageDraw.Draw(img)
            r, g, b = self._hex_to_rgb(accent_color)
            
            center_y = 360
            max_amp = 150
            
            for i in range(len(samples) - 1):
                x1 = int(i * (1280 / len(samples)))
                x2 = int((i + 1) * (1280 / len(samples)))
                y1 = center_y - int(samples[i] * max_amp)
                y2 = center_y - int(samples[i + 1] * max_amp)
                draw.line([(x1, y1), (x2, y2)], fill=(r, g, b), width=3)
                # Mirror
                y1m = center_y + int(samples[i] * max_amp)
                y2m = center_y + int(samples[i + 1] * max_amp)
                draw.line([(x1, y1m), (x2, y2m)], fill=(r, g, b, 180), width=2)
            
            wf_thumb_path = video_path.replace(".mp4", "_waveform_thumb.jpg")
            img.save(wf_thumb_path, "JPEG", quality=95)
        except Exception:
            pass
    
    def _hex_to_rgb(self, hex_color):
        """Convert hex color to RGB tuple."""
        hex_color = hex_color.lstrip('#')
        try:
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        except (ValueError, IndexError):
            return (139, 92, 246)  # Default purple
