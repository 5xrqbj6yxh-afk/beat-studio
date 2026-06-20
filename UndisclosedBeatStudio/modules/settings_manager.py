"""
Settings Manager - Handles persistent application settings.
"""

import json
import os
from pathlib import Path


DEFAULT_SETTINGS = {
    # Appearance
    "appearance_mode": "dark",
    "accent_color": "#8B5CF6",  # Purple accent
    
    # Output settings
    "output_resolution": "1080p",
    "output_fps": 30,
    "output_format": "mp4",
    "default_aspect_ratio": "16:9",
    "output_directory": "",
    
    # Audio settings
    "fade_in_duration": 0.0,
    "fade_out_duration": 2.0,
    "target_lufs": -14.0,
    "normalize_audio": True,
    "loop_target_duration": 180,  # 3 minutes in seconds
    
    # Branding
    "producer_name": "Undisclosed",
    "social_handles": {
        "instagram": "",
        "twitter": "",
        "youtube": "",
        "beatstars": ""
    },
    "watermark_path": "",
    "watermark_opacity": 0.7,
    "watermark_position": "bottom_right",
    "default_font": "Arial",
    "font_size": 24,
    
    # Visualizer
    "visualizer_style": "spectrum_bars",
    "visualizer_color_mode": "accent",
    "reactive_color_grading": True,
    "cover_art_animation": "slow_zoom",
    "parallax_enabled": False,
    
    # Intro/Outro
    "intro_duration": 1.5,
    "outro_duration": 2.0,
    "end_screen_duration": 20.0,
    
    # Naming
    "naming_template": "{BeatTitle} [Type Beat]",
    "default_tags": "type beat, trap, 2026",
    
    # YouTube
    "youtube_authenticated": False,
    "youtube_description_template": "",
    "auto_chapters": True,
    
    # Notifications
    "export_notification": True,
    "notification_sound": True,
}


class SettingsManager:
    """Manages application settings with persistence."""
    
    def __init__(self, app_data_dir: str):
        self.app_data_dir = app_data_dir
        self.settings_file = os.path.join(app_data_dir, "settings.json")
        self.settings = dict(DEFAULT_SETTINGS)
        self.load()
    
    def load(self):
        """Load settings from disk."""
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, 'r') as f:
                    saved = json.load(f)
                # Merge with defaults (preserves new settings added in updates)
                self.settings.update(saved)
            except (json.JSONDecodeError, IOError):
                pass
    
    def save(self):
        """Save settings to disk."""
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(self.settings, f, indent=2)
        except IOError as e:
            print(f"Error saving settings: {e}")
    
    def get(self, key: str, default=None):
        """Get a setting value."""
        return self.settings.get(key, default)
    
    def set(self, key: str, value):
        """Set a setting value and save."""
        self.settings[key] = value
        self.save()
    
    def get_nested(self, *keys, default=None):
        """Get a nested setting value."""
        current = self.settings
        for key in keys:
            if isinstance(current, dict):
                current = current.get(key)
                if current is None:
                    return default
            else:
                return default
        return current
    
    def set_nested(self, *keys, value):
        """Set a nested setting value."""
        current = self.settings
        for key in keys[:-1]:
            if key not in current or not isinstance(current[key], dict):
                current[key] = {}
            current = current[key]
        current[keys[-1]] = value
        self.save()
    
    def reset_to_defaults(self):
        """Reset all settings to defaults."""
        self.settings = dict(DEFAULT_SETTINGS)
        self.save()
