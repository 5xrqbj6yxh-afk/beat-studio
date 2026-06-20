"""
Undisclosed Beat Studio - Main Application Entry Point
A professional beat-to-MP4 exporter for music producers.
"""

import sys
import os
import json
import threading
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import customtkinter as ctk
from modules.settings_manager import SettingsManager
from modules.project_manager import ProjectManager
from modules.ui_main_window import MainWindow


def get_app_data_dir():
    """Get the application data directory for persistent storage."""
    if sys.platform == "win32":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base = os.path.expanduser("~")
    app_dir = os.path.join(base, "UndisclosedBeatStudio")
    os.makedirs(app_dir, exist_ok=True)
    return app_dir


def main():
    """Main application entry point."""
    # Initialize app data directory
    app_data_dir = get_app_data_dir()
    
    # Initialize settings manager (handles persistence)
    settings = SettingsManager(app_data_dir)
    
    # Initialize project manager (handles recent projects)
    project_manager = ProjectManager(app_data_dir)
    
    # Set appearance mode from settings
    appearance = settings.get("appearance_mode", "dark")
    ctk.set_appearance_mode(appearance)
    ctk.set_default_color_theme("blue")
    
    # Create and run the main window
    app = MainWindow(settings, project_manager)
    app.mainloop()


if __name__ == "__main__":
    main()
