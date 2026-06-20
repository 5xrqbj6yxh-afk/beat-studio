"""
Project Manager - Handles recent projects and preset profiles.
"""

import json
import os
import time
from pathlib import Path


class ProjectManager:
    """Manages recent projects and preset profiles."""
    
    def __init__(self, app_data_dir: str):
        self.app_data_dir = app_data_dir
        self.projects_file = os.path.join(app_data_dir, "recent_projects.json")
        self.presets_dir = os.path.join(app_data_dir, "presets")
        os.makedirs(self.presets_dir, exist_ok=True)
        self.recent_projects = []
        self.load_projects()
        self._ensure_default_presets()
    
    def load_projects(self):
        """Load recent projects from disk."""
        if os.path.exists(self.projects_file):
            try:
                with open(self.projects_file, 'r') as f:
                    self.recent_projects = json.load(f)
            except (json.JSONDecodeError, IOError):
                self.recent_projects = []
    
    def save_projects(self):
        """Save recent projects to disk."""
        try:
            with open(self.projects_file, 'w') as f:
                json.dump(self.recent_projects, f, indent=2)
        except IOError:
            pass
    
    def add_project(self, project_data: dict):
        """Add a project to recent projects (max 10)."""
        project_data["timestamp"] = time.time()
        # Remove duplicate if exists
        self.recent_projects = [
            p for p in self.recent_projects 
            if p.get("audio_path") != project_data.get("audio_path")
        ]
        self.recent_projects.insert(0, project_data)
        self.recent_projects = self.recent_projects[:10]
        self.save_projects()
    
    def get_recent_projects(self):
        """Get list of recent projects."""
        return self.recent_projects
    
    def clear_recent(self):
        """Clear recent projects."""
        self.recent_projects = []
        self.save_projects()
    
    # --- Preset Profiles ---
    
    def _ensure_default_presets(self):
        """Create default presets if none exist."""
        defaults = {
            "YouTube Standard": {
                "resolution": "1080p",
                "aspect_ratio": "16:9",
                "fps": 30,
                "target_lufs": -14.0,
                "visualizer_style": "spectrum_bars",
                "intro_duration": 1.5,
                "outro_duration": 2.0,
                "end_screen_duration": 20.0,
                "fade_in": 0.0,
                "fade_out": 2.0,
                "normalize": True,
                "export_thumbnail": True,
                "export_chapters": True,
            },
            "BeatStars Preview": {
                "resolution": "1080p",
                "aspect_ratio": "16:9",
                "fps": 30,
                "target_lufs": -11.0,
                "visualizer_style": "waveform",
                "intro_duration": 0.0,
                "outro_duration": 0.0,
                "end_screen_duration": 0.0,
                "fade_in": 0.5,
                "fade_out": 1.0,
                "normalize": True,
                "export_thumbnail": False,
                "export_chapters": False,
            },
            "YouTube Shorts": {
                "resolution": "1080p",
                "aspect_ratio": "9:16",
                "fps": 30,
                "target_lufs": -14.0,
                "visualizer_style": "circular",
                "intro_duration": 0.0,
                "outro_duration": 0.0,
                "end_screen_duration": 0.0,
                "fade_in": 0.5,
                "fade_out": 1.0,
                "normalize": True,
                "export_thumbnail": False,
                "export_chapters": False,
            },
            "Instagram Reels": {
                "resolution": "1080p",
                "aspect_ratio": "9:16",
                "fps": 30,
                "target_lufs": -14.0,
                "visualizer_style": "particles",
                "intro_duration": 0.0,
                "outro_duration": 0.0,
                "end_screen_duration": 0.0,
                "fade_in": 0.0,
                "fade_out": 1.0,
                "normalize": True,
                "export_thumbnail": False,
                "export_chapters": False,
            },
        }
        
        for name, preset in defaults.items():
            preset_file = os.path.join(self.presets_dir, f"{name}.json")
            if not os.path.exists(preset_file):
                try:
                    with open(preset_file, 'w') as f:
                        json.dump(preset, f, indent=2)
                except IOError:
                    pass
    
    def get_presets(self):
        """Get all available presets."""
        presets = {}
        for file in os.listdir(self.presets_dir):
            if file.endswith('.json'):
                name = file[:-5]
                try:
                    with open(os.path.join(self.presets_dir, file), 'r') as f:
                        presets[name] = json.load(f)
                except (json.JSONDecodeError, IOError):
                    pass
        return presets
    
    def save_preset(self, name: str, preset_data: dict):
        """Save a preset profile."""
        preset_file = os.path.join(self.presets_dir, f"{name}.json")
        try:
            with open(preset_file, 'w') as f:
                json.dump(preset_data, f, indent=2)
        except IOError:
            pass
    
    def delete_preset(self, name: str):
        """Delete a preset profile."""
        preset_file = os.path.join(self.presets_dir, f"{name}.json")
        if os.path.exists(preset_file):
            os.remove(preset_file)
