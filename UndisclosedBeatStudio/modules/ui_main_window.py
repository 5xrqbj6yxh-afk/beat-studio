"""
Main Window UI - The primary application interface.
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import os
import threading
from pathlib import Path

from modules.settings_manager import SettingsManager
from modules.project_manager import ProjectManager


class MainWindow(ctk.CTk):
    """Main application window."""
    
    def __init__(self, settings: SettingsManager, project_manager: ProjectManager):
        super().__init__()
        
        self.settings = settings
        self.project_manager = project_manager
        
        # Window configuration
        self.title("Undisclosed Beat Studio")
        self.geometry("1200x800")
        self.minsize(1000, 700)
        
        # State variables
        self.audio_path = tk.StringVar(value="")
        self.image_path = tk.StringVar(value="")
        self.output_path = tk.StringVar(value="")
        self.watermark_path = tk.StringVar(value=self.settings.get("watermark_path", ""))
        self.voice_tag_path = tk.StringVar(value="")
        self.is_rendering = False
        self.batch_files = []
        
        # Configure grid
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Build UI
        self._build_sidebar()
        self._build_main_content()
        
        # Enable drag and drop via protocol
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        
        # Apply accent color
        self._apply_accent_color()
    
    def _apply_accent_color(self):
        """Apply the user's accent color to UI elements."""
        accent = self.settings.get("accent_color", "#8B5CF6")
        # CustomTkinter doesn't support full theme override easily,
        # but we store it for use in custom widgets
        self.accent_color = accent
    
    def _build_sidebar(self):
        """Build the left sidebar navigation."""
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(10, weight=1)
        
        # App title
        title_label = ctk.CTkLabel(
            self.sidebar, text="Undisclosed\nBeat Studio",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        title_label.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        # Navigation buttons
        nav_items = [
            ("🎵 Import", self._show_import_tab),
            ("⚙️ Settings", self._show_settings_tab),
            ("🎨 Visuals", self._show_visuals_tab),
            ("📝 Metadata", self._show_metadata_tab),
            ("📦 Batch", self._show_batch_tab),
            ("📂 Presets", self._show_presets_tab),
            ("🕐 Recent", self._show_recent_tab),
        ]
        
        self.nav_buttons = []
        for i, (text, command) in enumerate(nav_items):
            btn = ctk.CTkButton(
                self.sidebar, text=text, command=command,
                height=40, anchor="w", fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray70", "gray30"),
                font=ctk.CTkFont(size=14)
            )
            btn.grid(row=i+1, column=0, padx=10, pady=2, sticky="ew")
            self.nav_buttons.append(btn)
        
        # Theme toggle at bottom
        self.theme_switch = ctk.CTkSwitch(
            self.sidebar, text="Dark Mode",
            command=self._toggle_theme,
            onvalue="dark", offvalue="light"
        )
        self.theme_switch.grid(row=11, column=0, padx=20, pady=(10, 10))
        if self.settings.get("appearance_mode", "dark") == "dark":
            self.theme_switch.select()
        
        # Export button at very bottom
        self.export_btn = ctk.CTkButton(
            self.sidebar, text="🚀 GENERATE MP4",
            command=self._start_export,
            height=50, font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#8B5CF6", hover_color="#7C3AED"
        )
        self.export_btn.grid(row=12, column=0, padx=10, pady=(5, 20), sticky="ew")
    
    def _build_main_content(self):
        """Build the main content area."""
        self.main_frame = ctk.CTkFrame(self, corner_radius=0)
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(0, weight=1)
        
        # Create all tab frames
        self._create_import_tab()
        self._create_settings_tab()
        self._create_visuals_tab()
        self._create_metadata_tab()
        self._create_batch_tab()
        self._create_presets_tab()
        self._create_recent_tab()
        
        # Show import tab by default
        self._show_import_tab()
    
    def _hide_all_tabs(self):
        """Hide all tab frames."""
        for widget in self.main_frame.winfo_children():
            widget.grid_forget()
    
    # ===== IMPORT TAB =====
    def _create_import_tab(self):
        """Create the import/main workspace tab."""
        self.import_frame = ctk.CTkFrame(self.main_frame)
        self.import_frame.grid_columnconfigure((0, 1), weight=1)
        self.import_frame.grid_rowconfigure(2, weight=1)
        
        # Header
        header = ctk.CTkLabel(
            self.import_frame, text="Import Media",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        header.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10), sticky="w")
        
        # Audio drop zone
        self.audio_zone = ctk.CTkFrame(self.import_frame, height=200, border_width=2, border_color="gray50")
        self.audio_zone.grid(row=1, column=0, padx=(20, 10), pady=10, sticky="nsew")
        self.audio_zone.grid_columnconfigure(0, weight=1)
        self.audio_zone.grid_rowconfigure(0, weight=1)
        
        audio_inner = ctk.CTkFrame(self.audio_zone, fg_color="transparent")
        audio_inner.place(relx=0.5, rely=0.5, anchor="center")
        
        ctk.CTkLabel(audio_inner, text="🎵", font=ctk.CTkFont(size=40)).pack()
        ctk.CTkLabel(audio_inner, text="Drop WAV File Here", font=ctk.CTkFont(size=16)).pack(pady=5)
        self.audio_label = ctk.CTkLabel(audio_inner, text="No file selected", text_color="gray50")
        self.audio_label.pack()
        ctk.CTkButton(audio_inner, text="Browse Audio", command=self._browse_audio, width=140).pack(pady=10)
        
        # Image drop zone
        self.image_zone = ctk.CTkFrame(self.import_frame, height=200, border_width=2, border_color="gray50")
        self.image_zone.grid(row=1, column=1, padx=(10, 20), pady=10, sticky="nsew")
        self.image_zone.grid_columnconfigure(0, weight=1)
        self.image_zone.grid_rowconfigure(0, weight=1)
        
        image_inner = ctk.CTkFrame(self.image_zone, fg_color="transparent")
        image_inner.place(relx=0.5, rely=0.5, anchor="center")
        
        ctk.CTkLabel(image_inner, text="🖼️", font=ctk.CTkFont(size=40)).pack()
        ctk.CTkLabel(image_inner, text="Drop PNG/JPG Here", font=ctk.CTkFont(size=16)).pack(pady=5)
        self.image_label = ctk.CTkLabel(image_inner, text="No file selected", text_color="gray50")
        self.image_label.pack()
        ctk.CTkButton(image_inner, text="Browse Image", command=self._browse_image, width=140).pack(pady=10)
        
        # Info panel
        self.info_frame = ctk.CTkFrame(self.import_frame)
        self.info_frame.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky="nsew")
        self.info_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        
        # Audio info labels
        self.bpm_label = ctk.CTkLabel(self.info_frame, text="BPM: --", font=ctk.CTkFont(size=14))
        self.bpm_label.grid(row=0, column=0, padx=10, pady=10)
        
        self.key_label = ctk.CTkLabel(self.info_frame, text="Key: --", font=ctk.CTkFont(size=14))
        self.key_label.grid(row=0, column=1, padx=10, pady=10)
        
        self.duration_label = ctk.CTkLabel(self.info_frame, text="Duration: --", font=ctk.CTkFont(size=14))
        self.duration_label.grid(row=0, column=2, padx=10, pady=10)
        
        self.lufs_label = ctk.CTkLabel(self.info_frame, text="LUFS: --", font=ctk.CTkFont(size=14))
        self.lufs_label.grid(row=0, column=3, padx=10, pady=10)
        
        # Progress bar
        self.progress_frame = ctk.CTkFrame(self.import_frame)
        self.progress_frame.grid(row=3, column=0, columnspan=2, padx=20, pady=(5, 20), sticky="ew")
        self.progress_frame.grid_columnconfigure(0, weight=1)
        
        self.progress_bar = ctk.CTkProgressBar(self.progress_frame)
        self.progress_bar.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        self.progress_bar.set(0)
        
        self.status_label = ctk.CTkLabel(self.progress_frame, text="Ready", text_color="gray50")
        self.status_label.grid(row=1, column=0, padx=10, pady=(0, 10))
    
    def _show_import_tab(self):
        self._hide_all_tabs()
        self.import_frame.grid(row=0, column=0, sticky="nsew")
        self._highlight_nav(0)
    
    # ===== SETTINGS TAB =====
    def _create_settings_tab(self):
        """Create the settings tab."""
        self.settings_frame = ctk.CTkScrollableFrame(self.main_frame)
        self.settings_frame.grid_columnconfigure(1, weight=1)
        
        # Header
        ctk.CTkLabel(
            self.settings_frame, text="Export Settings",
            font=ctk.CTkFont(size=24, weight="bold")
        ).grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10), sticky="w")
        
        # --- Output Section ---
        ctk.CTkLabel(self.settings_frame, text="Output", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=1, column=0, columnspan=2, padx=20, pady=(15, 5), sticky="w")
        
        # Resolution
        ctk.CTkLabel(self.settings_frame, text="Resolution:").grid(row=2, column=0, padx=20, pady=5, sticky="w")
        self.resolution_var = ctk.StringVar(value=self.settings.get("output_resolution", "1080p"))
        ctk.CTkOptionMenu(self.settings_frame, variable=self.resolution_var,
                         values=["720p", "1080p", "1440p", "4K"]).grid(row=2, column=1, padx=20, pady=5, sticky="w")
        
        # Aspect Ratio
        ctk.CTkLabel(self.settings_frame, text="Aspect Ratio:").grid(row=3, column=0, padx=20, pady=5, sticky="w")
        self.aspect_var = ctk.StringVar(value=self.settings.get("default_aspect_ratio", "16:9"))
        ctk.CTkOptionMenu(self.settings_frame, variable=self.aspect_var,
                         values=["16:9", "9:16", "1:1", "4:3"]).grid(row=3, column=1, padx=20, pady=5, sticky="w")
        
        # FPS
        ctk.CTkLabel(self.settings_frame, text="FPS:").grid(row=4, column=0, padx=20, pady=5, sticky="w")
        self.fps_var = ctk.StringVar(value=str(self.settings.get("output_fps", 30)))
        ctk.CTkOptionMenu(self.settings_frame, variable=self.fps_var,
                         values=["24", "30", "60"]).grid(row=4, column=1, padx=20, pady=5, sticky="w")
        
        # --- Audio Section ---
        ctk.CTkLabel(self.settings_frame, text="Audio", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=5, column=0, columnspan=2, padx=20, pady=(15, 5), sticky="w")
        
        # Fade In
        ctk.CTkLabel(self.settings_frame, text="Fade In (sec):").grid(row=6, column=0, padx=20, pady=5, sticky="w")
        self.fade_in_slider = ctk.CTkSlider(self.settings_frame, from_=0, to=5, number_of_steps=50)
        self.fade_in_slider.set(self.settings.get("fade_in_duration", 0.0))
        self.fade_in_slider.grid(row=6, column=1, padx=20, pady=5, sticky="ew")
        
        # Fade Out
        ctk.CTkLabel(self.settings_frame, text="Fade Out (sec):").grid(row=7, column=0, padx=20, pady=5, sticky="w")
        self.fade_out_slider = ctk.CTkSlider(self.settings_frame, from_=0, to=5, number_of_steps=50)
        self.fade_out_slider.set(self.settings.get("fade_out_duration", 2.0))
        self.fade_out_slider.grid(row=7, column=1, padx=20, pady=5, sticky="ew")
        
        # Normalize
        ctk.CTkLabel(self.settings_frame, text="Loudness Normalize:").grid(row=8, column=0, padx=20, pady=5, sticky="w")
        self.normalize_var = ctk.BooleanVar(value=self.settings.get("normalize_audio", True))
        ctk.CTkSwitch(self.settings_frame, text="", variable=self.normalize_var).grid(row=8, column=1, padx=20, pady=5, sticky="w")
        
        # Target LUFS
        ctk.CTkLabel(self.settings_frame, text="Target LUFS:").grid(row=9, column=0, padx=20, pady=5, sticky="w")
        self.lufs_var = ctk.StringVar(value=str(self.settings.get("target_lufs", -14.0)))
        ctk.CTkOptionMenu(self.settings_frame, variable=self.lufs_var,
                         values=["-14.0 (YouTube)", "-11.0 (BeatStars)", "-16.0 (Spotify)"]).grid(
            row=9, column=1, padx=20, pady=5, sticky="w")
        
        # Loop Mode
        ctk.CTkLabel(self.settings_frame, text="Loop to Duration (sec):").grid(row=10, column=0, padx=20, pady=5, sticky="w")
        self.loop_var = ctk.StringVar(value=str(self.settings.get("loop_target_duration", 180)))
        ctk.CTkEntry(self.settings_frame, textvariable=self.loop_var, width=100).grid(row=10, column=1, padx=20, pady=5, sticky="w")
        
        # --- Branding Section ---
        ctk.CTkLabel(self.settings_frame, text="Branding", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=11, column=0, columnspan=2, padx=20, pady=(15, 5), sticky="w")
        
        # Producer Name
        ctk.CTkLabel(self.settings_frame, text="Producer Name:").grid(row=12, column=0, padx=20, pady=5, sticky="w")
        self.producer_name_var = ctk.StringVar(value=self.settings.get("producer_name", "Undisclosed"))
        ctk.CTkEntry(self.settings_frame, textvariable=self.producer_name_var, width=200).grid(row=12, column=1, padx=20, pady=5, sticky="w")
        
        # Social Handles
        socials = self.settings.get("social_handles", {})
        ctk.CTkLabel(self.settings_frame, text="Instagram:").grid(row=13, column=0, padx=20, pady=5, sticky="w")
        self.ig_var = ctk.StringVar(value=socials.get("instagram", ""))
        ctk.CTkEntry(self.settings_frame, textvariable=self.ig_var, width=200, placeholder_text="@handle").grid(row=13, column=1, padx=20, pady=5, sticky="w")
        
        ctk.CTkLabel(self.settings_frame, text="Twitter/X:").grid(row=14, column=0, padx=20, pady=5, sticky="w")
        self.tw_var = ctk.StringVar(value=socials.get("twitter", ""))
        ctk.CTkEntry(self.settings_frame, textvariable=self.tw_var, width=200, placeholder_text="@handle").grid(row=14, column=1, padx=20, pady=5, sticky="w")
        
        # Watermark
        ctk.CTkLabel(self.settings_frame, text="Watermark Logo:").grid(row=15, column=0, padx=20, pady=5, sticky="w")
        wm_frame = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        wm_frame.grid(row=15, column=1, padx=20, pady=5, sticky="w")
        self.wm_label = ctk.CTkLabel(wm_frame, text=os.path.basename(self.watermark_path.get()) or "None", width=150)
        self.wm_label.pack(side="left")
        ctk.CTkButton(wm_frame, text="Browse", command=self._browse_watermark, width=80).pack(side="left", padx=5)
        
        # Naming Template
        ctk.CTkLabel(self.settings_frame, text="Naming Template:").grid(row=16, column=0, padx=20, pady=5, sticky="w")
        self.naming_var = ctk.StringVar(value=self.settings.get("naming_template", "{BeatTitle} [Type Beat]"))
        ctk.CTkEntry(self.settings_frame, textvariable=self.naming_var, width=300).grid(row=16, column=1, padx=20, pady=5, sticky="w")
        
        # Accent Color
        ctk.CTkLabel(self.settings_frame, text="Accent Color:").grid(row=17, column=0, padx=20, pady=5, sticky="w")
        color_frame = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        color_frame.grid(row=17, column=1, padx=20, pady=5, sticky="w")
        self.accent_entry = ctk.CTkEntry(color_frame, width=100, placeholder_text="#8B5CF6")
        self.accent_entry.insert(0, self.settings.get("accent_color", "#8B5CF6"))
        self.accent_entry.pack(side="left")
        self.color_preview = ctk.CTkFrame(color_frame, width=30, height=30, 
                                          fg_color=self.settings.get("accent_color", "#8B5CF6"))
        self.color_preview.pack(side="left", padx=10)
        
        # Save button
        ctk.CTkButton(self.settings_frame, text="Save Settings", command=self._save_settings,
                     fg_color="#8B5CF6", hover_color="#7C3AED").grid(
            row=18, column=0, columnspan=2, padx=20, pady=20, sticky="w")
    
    def _show_settings_tab(self):
        self._hide_all_tabs()
        self.settings_frame.grid(row=0, column=0, sticky="nsew")
        self._highlight_nav(1)
    
    # ===== VISUALS TAB =====
    def _create_visuals_tab(self):
        """Create the visuals/effects tab."""
        self.visuals_frame = ctk.CTkScrollableFrame(self.main_frame)
        self.visuals_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(
            self.visuals_frame, text="Visual Effects",
            font=ctk.CTkFont(size=24, weight="bold")
        ).grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10), sticky="w")
        
        # Visualizer Style
        ctk.CTkLabel(self.visuals_frame, text="Visualizer Style:", font=ctk.CTkFont(size=14)).grid(
            row=1, column=0, padx=20, pady=10, sticky="w")
        self.viz_style_var = ctk.StringVar(value=self.settings.get("visualizer_style", "spectrum_bars"))
        ctk.CTkOptionMenu(self.visuals_frame, variable=self.viz_style_var,
                         values=["spectrum_bars", "waveform", "circular", "particles", "spectrum_analyzer", "stereo_width"]).grid(
            row=1, column=1, padx=20, pady=10, sticky="w")
        
        # Cover Art Animation
        ctk.CTkLabel(self.visuals_frame, text="Cover Art Animation:", font=ctk.CTkFont(size=14)).grid(
            row=2, column=0, padx=20, pady=10, sticky="w")
        self.art_anim_var = ctk.StringVar(value=self.settings.get("cover_art_animation", "slow_zoom"))
        ctk.CTkOptionMenu(self.visuals_frame, variable=self.art_anim_var,
                         values=["none", "slow_zoom", "slow_pan", "zoom_and_pan", "pulse"]).grid(
            row=2, column=1, padx=20, pady=10, sticky="w")
        
        # Reactive Color Grading
        ctk.CTkLabel(self.visuals_frame, text="Reactive Color Grading:", font=ctk.CTkFont(size=14)).grid(
            row=3, column=0, padx=20, pady=10, sticky="w")
        self.reactive_var = ctk.BooleanVar(value=self.settings.get("reactive_color_grading", True))
        ctk.CTkSwitch(self.visuals_frame, text="Colour shifts sync to beat energy", variable=self.reactive_var).grid(
            row=3, column=1, padx=20, pady=10, sticky="w")
        
        # Parallax
        ctk.CTkLabel(self.visuals_frame, text="Parallax Layering:", font=ctk.CTkFont(size=14)).grid(
            row=4, column=0, padx=20, pady=10, sticky="w")
        self.parallax_var = ctk.BooleanVar(value=self.settings.get("parallax_enabled", False))
        ctk.CTkSwitch(self.visuals_frame, text="3D depth effect on cover art", variable=self.parallax_var).grid(
            row=4, column=1, padx=20, pady=10, sticky="w")
        
        # Intro/Outro
        ctk.CTkLabel(self.visuals_frame, text="Intro/Outro", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=5, column=0, columnspan=2, padx=20, pady=(20, 5), sticky="w")
        
        ctk.CTkLabel(self.visuals_frame, text="Intro Duration (sec):").grid(row=6, column=0, padx=20, pady=5, sticky="w")
        self.intro_slider = ctk.CTkSlider(self.visuals_frame, from_=0, to=5, number_of_steps=50)
        self.intro_slider.set(self.settings.get("intro_duration", 1.5))
        self.intro_slider.grid(row=6, column=1, padx=20, pady=5, sticky="ew")
        
        ctk.CTkLabel(self.visuals_frame, text="Outro Duration (sec):").grid(row=7, column=0, padx=20, pady=5, sticky="w")
        self.outro_slider = ctk.CTkSlider(self.visuals_frame, from_=0, to=5, number_of_steps=50)
        self.outro_slider.set(self.settings.get("outro_duration", 2.0))
        self.outro_slider.grid(row=7, column=1, padx=20, pady=5, sticky="ew")
        
        ctk.CTkLabel(self.visuals_frame, text="End Screen (sec):").grid(row=8, column=0, padx=20, pady=5, sticky="w")
        self.endscreen_slider = ctk.CTkSlider(self.visuals_frame, from_=0, to=30, number_of_steps=30)
        self.endscreen_slider.set(self.settings.get("end_screen_duration", 20.0))
        self.endscreen_slider.grid(row=8, column=1, padx=20, pady=5, sticky="ew")
        
        # Text Overlay
        ctk.CTkLabel(self.visuals_frame, text="Text Overlay", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=9, column=0, columnspan=2, padx=20, pady=(20, 5), sticky="w")
        
        ctk.CTkLabel(self.visuals_frame, text="Show Beat Title:").grid(row=10, column=0, padx=20, pady=5, sticky="w")
        self.show_title_var = ctk.BooleanVar(value=True)
        ctk.CTkSwitch(self.visuals_frame, text="", variable=self.show_title_var).grid(row=10, column=1, padx=20, pady=5, sticky="w")
        
        ctk.CTkLabel(self.visuals_frame, text="Show Social Handles:").grid(row=11, column=0, padx=20, pady=5, sticky="w")
        self.show_socials_var = ctk.BooleanVar(value=True)
        ctk.CTkSwitch(self.visuals_frame, text="", variable=self.show_socials_var).grid(row=11, column=1, padx=20, pady=5, sticky="w")
        
        ctk.CTkLabel(self.visuals_frame, text="Font:").grid(row=12, column=0, padx=20, pady=5, sticky="w")
        self.font_var = ctk.StringVar(value=self.settings.get("default_font", "Arial"))
        ctk.CTkOptionMenu(self.visuals_frame, variable=self.font_var,
                         values=["Arial", "Helvetica", "Montserrat", "Roboto", "Impact", "Futura"]).grid(
            row=12, column=1, padx=20, pady=5, sticky="w")
    
    def _show_visuals_tab(self):
        self._hide_all_tabs()
        self.visuals_frame.grid(row=0, column=0, sticky="nsew")
        self._highlight_nav(2)
    
    # ===== METADATA TAB =====
    def _create_metadata_tab(self):
        """Create the metadata/YouTube tab."""
        self.metadata_frame = ctk.CTkScrollableFrame(self.main_frame)
        self.metadata_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(
            self.metadata_frame, text="Metadata & Platform",
            font=ctk.CTkFont(size=24, weight="bold")
        ).grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10), sticky="w")
        
        # Beat Title
        ctk.CTkLabel(self.metadata_frame, text="Beat Title:").grid(row=1, column=0, padx=20, pady=5, sticky="w")
        self.beat_title_var = ctk.StringVar(value="")
        ctk.CTkEntry(self.metadata_frame, textvariable=self.beat_title_var, width=300,
                    placeholder_text="Enter beat title...").grid(row=1, column=1, padx=20, pady=5, sticky="ew")
        
        # Type Beat Title Generator
        ctk.CTkLabel(self.metadata_frame, text="Title Generator", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=2, column=0, columnspan=2, padx=20, pady=(15, 5), sticky="w")
        
        ctk.CTkLabel(self.metadata_frame, text="Genre:").grid(row=3, column=0, padx=20, pady=5, sticky="w")
        self.genre_var = ctk.StringVar(value="Trap")
        ctk.CTkOptionMenu(self.metadata_frame, variable=self.genre_var,
                         values=["Trap", "Dark Trap", "Melodic Trap", "Drill", "Rage", "Pluggnb", 
                                "Hyperpop", "R&B", "Boom Bap", "Lo-fi"]).grid(
            row=3, column=1, padx=20, pady=5, sticky="w")
        
        ctk.CTkLabel(self.metadata_frame, text="Mood:").grid(row=4, column=0, padx=20, pady=5, sticky="w")
        self.mood_var = ctk.StringVar(value="Dark")
        ctk.CTkOptionMenu(self.metadata_frame, variable=self.mood_var,
                         values=["Dark", "Aggressive", "Melodic", "Chill", "Emotional", "Hard",
                                "Bouncy", "Ethereal", "Ambient"]).grid(
            row=4, column=1, padx=20, pady=5, sticky="w")
        
        ctk.CTkLabel(self.metadata_frame, text="Artist Reference:").grid(row=5, column=0, padx=20, pady=5, sticky="w")
        self.artist_ref_var = ctk.StringVar(value="")
        ctk.CTkEntry(self.metadata_frame, textvariable=self.artist_ref_var, width=200,
                    placeholder_text="e.g. Drake, Travis Scott").grid(row=5, column=1, padx=20, pady=5, sticky="w")
        
        self.generate_title_btn = ctk.CTkButton(self.metadata_frame, text="Generate Title",
                                                command=self._generate_title, fg_color="#8B5CF6")
        self.generate_title_btn.grid(row=6, column=0, columnspan=2, padx=20, pady=10, sticky="w")
        
        self.generated_title_label = ctk.CTkLabel(self.metadata_frame, text="", font=ctk.CTkFont(size=14))
        self.generated_title_label.grid(row=7, column=0, columnspan=2, padx=20, pady=5, sticky="w")
        
        # YouTube Description Template
        ctk.CTkLabel(self.metadata_frame, text="YouTube Description", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=8, column=0, columnspan=2, padx=20, pady=(15, 5), sticky="w")
        
        self.desc_textbox = ctk.CTkTextbox(self.metadata_frame, height=200)
        self.desc_textbox.grid(row=9, column=0, columnspan=2, padx=20, pady=5, sticky="ew")
        
        default_desc = self._get_default_description()
        self.desc_textbox.insert("1.0", default_desc)
        
        ctk.CTkButton(self.metadata_frame, text="Reset to Template", command=self._reset_description).grid(
            row=10, column=0, padx=20, pady=5, sticky="w")
        
        # Tags
        ctk.CTkLabel(self.metadata_frame, text="Tags:").grid(row=11, column=0, padx=20, pady=5, sticky="w")
        self.tags_var = ctk.StringVar(value=self.settings.get("default_tags", "type beat, trap, 2026"))
        ctk.CTkEntry(self.metadata_frame, textvariable=self.tags_var, width=400).grid(
            row=11, column=1, padx=20, pady=5, sticky="ew")
        
        # BeatStars Export
        ctk.CTkLabel(self.metadata_frame, text="BeatStars", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=12, column=0, columnspan=2, padx=20, pady=(15, 5), sticky="w")
        
        ctk.CTkButton(self.metadata_frame, text="Export BeatStars Metadata (.csv)",
                     command=self._export_beatstars_metadata).grid(
            row=13, column=0, columnspan=2, padx=20, pady=10, sticky="w")
        
        # YouTube Upload
        ctk.CTkLabel(self.metadata_frame, text="YouTube Upload", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=14, column=0, columnspan=2, padx=20, pady=(15, 5), sticky="w")
        
        self.yt_auth_btn = ctk.CTkButton(self.metadata_frame, text="Connect YouTube Account",
                                         command=self._youtube_auth)
        self.yt_auth_btn.grid(row=15, column=0, columnspan=2, padx=20, pady=10, sticky="w")
        
        self.yt_upload_btn = ctk.CTkButton(self.metadata_frame, text="Upload to YouTube",
                                           command=self._youtube_upload, state="disabled")
        self.yt_upload_btn.grid(row=16, column=0, columnspan=2, padx=20, pady=5, sticky="w")
    
    def _show_metadata_tab(self):
        self._hide_all_tabs()
        self.metadata_frame.grid(row=0, column=0, sticky="nsew")
        self._highlight_nav(3)
    
    # ===== BATCH TAB =====
    def _create_batch_tab(self):
        """Create the batch processing tab."""
        self.batch_frame = ctk.CTkFrame(self.main_frame)
        self.batch_frame.grid_columnconfigure(0, weight=1)
        self.batch_frame.grid_rowconfigure(2, weight=1)
        
        ctk.CTkLabel(
            self.batch_frame, text="Batch Processing",
            font=ctk.CTkFont(size=24, weight="bold")
        ).grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
        
        # Controls
        btn_frame = ctk.CTkFrame(self.batch_frame, fg_color="transparent")
        btn_frame.grid(row=1, column=0, padx=20, pady=5, sticky="ew")
        
        ctk.CTkButton(btn_frame, text="Add Files", command=self._batch_add_files, width=120).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Add Folder", command=self._batch_add_folder, width=120).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Clear All", command=self._batch_clear, width=100).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🚀 Batch Export All", command=self._batch_export,
                     fg_color="#8B5CF6", hover_color="#7C3AED", width=160).pack(side="right", padx=5)
        
        # File list
        self.batch_listbox = ctk.CTkTextbox(self.batch_frame, height=400)
        self.batch_listbox.grid(row=2, column=0, padx=20, pady=10, sticky="nsew")
        self.batch_listbox.insert("1.0", "No files added. Drag a folder or use 'Add Files' to begin batch processing.")
        
        # Batch progress
        self.batch_progress = ctk.CTkProgressBar(self.batch_frame)
        self.batch_progress.grid(row=3, column=0, padx=20, pady=(5, 10), sticky="ew")
        self.batch_progress.set(0)
        
        self.batch_status = ctk.CTkLabel(self.batch_frame, text="", text_color="gray50")
        self.batch_status.grid(row=4, column=0, padx=20, pady=(0, 20))
    
    def _show_batch_tab(self):
        self._hide_all_tabs()
        self.batch_frame.grid(row=0, column=0, sticky="nsew")
        self._highlight_nav(4)
    
    # ===== PRESETS TAB =====
    def _create_presets_tab(self):
        """Create the presets tab."""
        self.presets_frame = ctk.CTkFrame(self.main_frame)
        self.presets_frame.grid_columnconfigure(0, weight=1)
        self.presets_frame.grid_rowconfigure(2, weight=1)
        
        ctk.CTkLabel(
            self.presets_frame, text="Preset Profiles",
            font=ctk.CTkFont(size=24, weight="bold")
        ).grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
        
        # Preset buttons
        btn_frame = ctk.CTkFrame(self.presets_frame, fg_color="transparent")
        btn_frame.grid(row=1, column=0, padx=20, pady=5, sticky="ew")
        
        ctk.CTkButton(btn_frame, text="Save Current as Preset", command=self._save_as_preset, width=180).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Delete Selected", command=self._delete_preset, width=140).pack(side="left", padx=5)
        
        # Preset list
        self.preset_list_frame = ctk.CTkScrollableFrame(self.presets_frame)
        self.preset_list_frame.grid(row=2, column=0, padx=20, pady=10, sticky="nsew")
        self._refresh_presets()
    
    def _show_presets_tab(self):
        self._hide_all_tabs()
        self.presets_frame.grid(row=0, column=0, sticky="nsew")
        self._highlight_nav(5)
        self._refresh_presets()
    
    # ===== RECENT TAB =====
    def _create_recent_tab(self):
        """Create the recent projects tab."""
        self.recent_frame = ctk.CTkFrame(self.main_frame)
        self.recent_frame.grid_columnconfigure(0, weight=1)
        self.recent_frame.grid_rowconfigure(1, weight=1)
        
        ctk.CTkLabel(
            self.recent_frame, text="Recent Projects",
            font=ctk.CTkFont(size=24, weight="bold")
        ).grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
        
        self.recent_list_frame = ctk.CTkScrollableFrame(self.recent_frame)
        self.recent_list_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
    
    def _show_recent_tab(self):
        self._hide_all_tabs()
        self.recent_frame.grid(row=0, column=0, sticky="nsew")
        self._highlight_nav(6)
        self._refresh_recent()
    
    # ===== HELPER METHODS =====
    
    def _highlight_nav(self, index):
        """Highlight the active navigation button."""
        for i, btn in enumerate(self.nav_buttons):
            if i == index:
                btn.configure(fg_color=("gray75", "gray25"))
            else:
                btn.configure(fg_color="transparent")
    
    def _toggle_theme(self):
        """Toggle between dark and light theme."""
        mode = self.theme_switch.get()
        ctk.set_appearance_mode(mode)
        self.settings.set("appearance_mode", mode)
    
    def _browse_audio(self):
        """Open file browser for audio."""
        path = filedialog.askopenfilename(
            title="Select Audio File",
            filetypes=[("WAV Files", "*.wav"), ("All Files", "*.*")]
        )
        if path:
            self.audio_path.set(path)
            self.audio_label.configure(text=os.path.basename(path))
            # Auto-fill beat title from filename
            title = Path(path).stem
            self.beat_title_var.set(title)
            # Analyze audio in background
            threading.Thread(target=self._analyze_audio, args=(path,), daemon=True).start()
    
    def _browse_image(self):
        """Open file browser for image."""
        path = filedialog.askopenfilename(
            title="Select Cover Art",
            filetypes=[("Image Files", "*.png *.jpg *.jpeg"), ("All Files", "*.*")]
        )
        if path:
            self.image_path.set(path)
            self.image_label.configure(text=os.path.basename(path))
    
    def _browse_watermark(self):
        """Open file browser for watermark."""
        path = filedialog.askopenfilename(
            title="Select Watermark Logo",
            filetypes=[("Image Files", "*.png"), ("All Files", "*.*")]
        )
        if path:
            self.watermark_path.set(path)
            self.wm_label.configure(text=os.path.basename(path))
            self.settings.set("watermark_path", path)
    
    def _analyze_audio(self, path):
        """Analyze audio file for BPM, key, duration, LUFS."""
        try:
            self.status_label.configure(text="Analyzing audio...")
            
            import librosa
            import numpy as np
            
            y, sr = librosa.load(path, sr=None)
            duration = librosa.get_duration(y=y, sr=sr)
            
            # BPM detection
            tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
            if hasattr(tempo, '__len__'):
                tempo = tempo[0]
            bpm = round(float(tempo))
            
            # Key detection
            chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
            key_names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
            key_index = int(np.argmax(np.mean(chroma, axis=1)))
            key = key_names[key_index]
            
            # Simple LUFS approximation (RMS-based)
            rms = np.sqrt(np.mean(y**2))
            lufs_approx = 20 * np.log10(rms + 1e-10) - 0.691
            
            # Update UI (thread-safe)
            self.after(0, lambda: self.bpm_label.configure(text=f"BPM: {bpm}"))
            self.after(0, lambda: self.key_label.configure(text=f"Key: {key}"))
            self.after(0, lambda: self.duration_label.configure(text=f"Duration: {duration:.1f}s"))
            self.after(0, lambda: self.lufs_label.configure(text=f"LUFS: {lufs_approx:.1f}"))
            self.after(0, lambda: self.status_label.configure(text="Analysis complete"))
            
            # Store for later use
            self._audio_info = {
                "bpm": bpm, "key": key, "duration": duration, "lufs": lufs_approx
            }
            
        except Exception as e:
            self.after(0, lambda: self.status_label.configure(text=f"Analysis error: {str(e)[:50]}"))
    
    def _generate_title(self):
        """Generate a Type Beat title."""
        artist = self.artist_ref_var.get().strip()
        genre = self.genre_var.get()
        mood = self.mood_var.get()
        title = self.beat_title_var.get().strip() or "Untitled"
        
        if artist:
            generated = f'{artist} Type Beat 2026 - "{title}" | {mood} {genre} Instrumental'
        else:
            generated = f'{mood} {genre} Type Beat 2026 - "{title}" | Free Instrumental'
        
        self.generated_title_label.configure(text=generated)
        return generated
    
    def _get_default_description(self):
        """Get the default YouTube description template."""
        producer = self.settings.get("producer_name", "Undisclosed")
        socials = self.settings.get("social_handles", {})
        
        template = f"""🎵 {{title}}

Produced by {producer}

🔥 Purchase this beat:
▸ BeatStars: [Your BeatStars Link]

📊 Beat Info:
▸ BPM: {{bpm}}
▸ Key: {{key}}
▸ Genre: {{genre}}

📱 Follow {producer}:
▸ Instagram: {socials.get('instagram', '@')}
▸ Twitter: {socials.get('twitter', '@')}

🏷️ Tags:
{{tags}}

#TypeBeat #2026 #Trap #Instrumental #FreeBeat"""
        return template
    
    def _reset_description(self):
        """Reset description to template."""
        self.desc_textbox.delete("1.0", "end")
        self.desc_textbox.insert("1.0", self._get_default_description())
    
    def _export_beatstars_metadata(self):
        """Export metadata for BeatStars."""
        path = filedialog.asksaveasfilename(
            title="Save BeatStars Metadata",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")]
        )
        if path:
            info = getattr(self, '_audio_info', {})
            import csv
            with open(path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Title", "BPM", "Key", "Genre", "Mood", "Tags"])
                writer.writerow([
                    self.beat_title_var.get(),
                    info.get("bpm", ""),
                    info.get("key", ""),
                    self.genre_var.get(),
                    self.mood_var.get(),
                    self.tags_var.get()
                ])
            messagebox.showinfo("Export Complete", f"Metadata saved to:\n{path}")
    
    def _youtube_auth(self):
        """Authenticate with YouTube (placeholder)."""
        messagebox.showinfo("YouTube Auth", 
            "YouTube OAuth integration requires a Google Cloud project with YouTube Data API v3 enabled.\n\n"
            "To set up:\n1. Go to console.cloud.google.com\n2. Create OAuth 2.0 credentials\n"
            "3. Place client_secrets.json in the app data folder\n\n"
            "This feature will be functional once credentials are configured.")
    
    def _youtube_upload(self):
        """Upload to YouTube (placeholder)."""
        messagebox.showinfo("Upload", "Please authenticate first.")
    
    def _save_settings(self):
        """Save all settings from the UI."""
        self.settings.set("output_resolution", self.resolution_var.get())
        self.settings.set("default_aspect_ratio", self.aspect_var.get())
        self.settings.set("output_fps", int(self.fps_var.get()))
        self.settings.set("fade_in_duration", self.fade_in_slider.get())
        self.settings.set("fade_out_duration", self.fade_out_slider.get())
        self.settings.set("normalize_audio", self.normalize_var.get())
        self.settings.set("producer_name", self.producer_name_var.get())
        self.settings.set("naming_template", self.naming_var.get())
        self.settings.set("accent_color", self.accent_entry.get())
        self.settings.set_nested("social_handles", "instagram", value=self.ig_var.get())
        self.settings.set_nested("social_handles", "twitter", value=self.tw_var.get())
        
        lufs_str = self.lufs_var.get()
        try:
            lufs_val = float(lufs_str.split(" ")[0])
            self.settings.set("target_lufs", lufs_val)
        except ValueError:
            pass
        
        messagebox.showinfo("Settings", "Settings saved successfully!")
    
    def _batch_add_files(self):
        """Add files to batch queue."""
        paths = filedialog.askopenfilenames(
            title="Select WAV Files",
            filetypes=[("WAV Files", "*.wav")]
        )
        if paths:
            self.batch_files.extend(paths)
            self._refresh_batch_list()
    
    def _batch_add_folder(self):
        """Add all WAV files from a folder."""
        folder = filedialog.askdirectory(title="Select Folder with WAV Files")
        if folder:
            wav_files = list(Path(folder).glob("*.wav"))
            self.batch_files.extend([str(f) for f in wav_files])
            self._refresh_batch_list()
    
    def _batch_clear(self):
        """Clear batch queue."""
        self.batch_files = []
        self._refresh_batch_list()
    
    def _refresh_batch_list(self):
        """Refresh the batch file list display."""
        self.batch_listbox.delete("1.0", "end")
        if self.batch_files:
            for i, f in enumerate(self.batch_files, 1):
                self.batch_listbox.insert("end", f"{i}. {os.path.basename(f)}\n")
        else:
            self.batch_listbox.insert("1.0", "No files added.")
    
    def _batch_export(self):
        """Start batch export."""
        if not self.batch_files:
            messagebox.showwarning("Batch Export", "No files in the batch queue.")
            return
        if not self.image_path.get():
            messagebox.showwarning("Batch Export", "Please select a cover image first (Import tab).")
            return
        
        output_dir = filedialog.askdirectory(title="Select Output Folder")
        if output_dir:
            threading.Thread(
                target=self._run_batch_export, 
                args=(output_dir,), 
                daemon=True
            ).start()
    
    def _run_batch_export(self, output_dir):
        """Run batch export in background thread."""
        from modules.video_engine import VideoEngine
        engine = VideoEngine(self.settings)
        
        total = len(self.batch_files)
        for i, audio_file in enumerate(self.batch_files):
            self.after(0, lambda i=i, t=total: self.batch_status.configure(
                text=f"Rendering {i+1}/{t}: {os.path.basename(audio_file)}"))
            self.after(0, lambda i=i, t=total: self.batch_progress.set(i/t))
            
            title = Path(audio_file).stem
            template = self.settings.get("naming_template", "{BeatTitle} [Type Beat]")
            output_name = template.replace("{BeatTitle}", title) + ".mp4"
            output_path = os.path.join(output_dir, output_name)
            
            try:
                engine.render_video(
                    audio_path=audio_file,
                    image_path=self.image_path.get(),
                    output_path=output_path,
                    progress_callback=None
                )
            except Exception as e:
                print(f"Error rendering {audio_file}: {e}")
        
        self.after(0, lambda: self.batch_progress.set(1.0))
        self.after(0, lambda: self.batch_status.configure(text=f"Batch complete! {total} videos rendered."))
        self.after(0, lambda: self._notify_complete(f"Batch export complete: {total} videos"))
    
    def _refresh_presets(self):
        """Refresh the presets list."""
        for widget in self.preset_list_frame.winfo_children():
            widget.destroy()
        
        presets = self.project_manager.get_presets()
        for name, data in presets.items():
            frame = ctk.CTkFrame(self.preset_list_frame)
            frame.pack(fill="x", padx=5, pady=3)
            
            ctk.CTkLabel(frame, text=name, font=ctk.CTkFont(size=14, weight="bold")).pack(
                side="left", padx=10, pady=8)
            
            info = f"{data.get('resolution', '1080p')} | {data.get('aspect_ratio', '16:9')} | {data.get('visualizer_style', 'spectrum_bars')}"
            ctk.CTkLabel(frame, text=info, text_color="gray50").pack(side="left", padx=10)
            
            ctk.CTkButton(frame, text="Load", width=60,
                         command=lambda n=name: self._load_preset(n)).pack(side="right", padx=5, pady=5)
    
    def _load_preset(self, name):
        """Load a preset profile."""
        presets = self.project_manager.get_presets()
        if name in presets:
            data = presets[name]
            self.resolution_var.set(data.get("resolution", "1080p"))
            self.aspect_var.set(data.get("aspect_ratio", "16:9"))
            self.viz_style_var.set(data.get("visualizer_style", "spectrum_bars"))
            messagebox.showinfo("Preset Loaded", f"Preset '{name}' loaded successfully!")
    
    def _save_as_preset(self):
        """Save current settings as a preset."""
        dialog = ctk.CTkInputDialog(text="Enter preset name:", title="Save Preset")
        name = dialog.get_input()
        if name:
            preset_data = {
                "resolution": self.resolution_var.get(),
                "aspect_ratio": self.aspect_var.get(),
                "fps": int(self.fps_var.get()),
                "visualizer_style": self.viz_style_var.get(),
                "cover_art_animation": self.art_anim_var.get(),
                "reactive_color_grading": self.reactive_var.get(),
                "parallax_enabled": self.parallax_var.get(),
                "intro_duration": self.intro_slider.get(),
                "outro_duration": self.outro_slider.get(),
                "end_screen_duration": self.endscreen_slider.get(),
                "fade_in": self.fade_in_slider.get(),
                "fade_out": self.fade_out_slider.get(),
                "normalize": self.normalize_var.get(),
            }
            self.project_manager.save_preset(name, preset_data)
            self._refresh_presets()
            messagebox.showinfo("Preset Saved", f"Preset '{name}' saved!")
    
    def _delete_preset(self):
        """Delete selected preset."""
        messagebox.showinfo("Delete", "Select a preset to delete from the list.")
    
    def _refresh_recent(self):
        """Refresh recent projects list."""
        for widget in self.recent_list_frame.winfo_children():
            widget.destroy()
        
        projects = self.project_manager.get_recent_projects()
        if not projects:
            ctk.CTkLabel(self.recent_list_frame, text="No recent projects.", text_color="gray50").pack(pady=20)
            return
        
        for proj in projects:
            frame = ctk.CTkFrame(self.recent_list_frame)
            frame.pack(fill="x", padx=5, pady=3)
            
            title = os.path.basename(proj.get("audio_path", "Unknown"))
            ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(size=13)).pack(side="left", padx=10, pady=8)
    
    def _start_export(self):
        """Start the video export process."""
        if not self.audio_path.get():
            messagebox.showwarning("Export", "Please select an audio file first.")
            return
        if not self.image_path.get():
            messagebox.showwarning("Export", "Please select a cover image first.")
            return
        
        # Generate output filename
        title = self.beat_title_var.get().strip() or Path(self.audio_path.get()).stem
        template = self.settings.get("naming_template", "{BeatTitle} [Type Beat]")
        default_name = template.replace("{BeatTitle}", title) + ".mp4"
        
        output = filedialog.asksaveasfilename(
            title="Save Video As",
            defaultextension=".mp4",
            initialfile=default_name,
            filetypes=[("MP4 Video", "*.mp4")]
        )
        
        if output:
            self.output_path.set(output)
            self.is_rendering = True
            self.export_btn.configure(state="disabled", text="Rendering...")
            threading.Thread(target=self._run_export, args=(output,), daemon=True).start()
    
    def _run_export(self, output_path):
        """Run the export in a background thread."""
        from modules.video_engine import VideoEngine
        engine = VideoEngine(self.settings)
        
        def progress_callback(progress, status):
            self.after(0, lambda: self.progress_bar.set(progress))
            self.after(0, lambda: self.status_label.configure(text=status))
        
        try:
            engine.render_video(
                audio_path=self.audio_path.get(),
                image_path=self.image_path.get(),
                output_path=output_path,
                progress_callback=progress_callback,
                beat_title=self.beat_title_var.get(),
                visualizer_style=self.viz_style_var.get(),
                cover_animation=self.art_anim_var.get(),
                reactive_grading=self.reactive_var.get(),
                parallax=self.parallax_var.get(),
                show_title=self.show_title_var.get(),
                show_socials=self.show_socials_var.get(),
                watermark_path=self.watermark_path.get(),
                font_name=self.font_var.get(),
            )
            
            # Save to recent projects
            self.project_manager.add_project({
                "audio_path": self.audio_path.get(),
                "image_path": self.image_path.get(),
                "output_path": output_path,
                "title": self.beat_title_var.get(),
            })
            
            self.after(0, lambda: self.progress_bar.set(1.0))
            self.after(0, lambda: self.status_label.configure(text="Export complete!"))
            self.after(0, lambda: self._notify_complete(f"Video exported: {os.path.basename(output_path)}"))
            
            # Export thumbnail if enabled
            self._export_thumbnail(output_path)
            
        except Exception as e:
            self.after(0, lambda: self.status_label.configure(text=f"Error: {str(e)[:80]}"))
        finally:
            self.after(0, lambda: self.export_btn.configure(state="normal", text="🚀 GENERATE MP4"))
            self.is_rendering = False
    
    def _export_thumbnail(self, video_path):
        """Export thumbnail alongside the video."""
        try:
            from PIL import Image
            img = Image.open(self.image_path.get())
            # Resize to YouTube thumbnail size
            img_resized = img.resize((1280, 720), Image.LANCZOS)
            thumb_path = video_path.replace(".mp4", "_thumbnail.jpg")
            img_resized.save(thumb_path, "JPEG", quality=95)
        except Exception:
            pass
    
    def _notify_complete(self, message):
        """Show export completion notification."""
        if self.settings.get("export_notification", True):
            try:
                # Windows notification
                import subprocess
                subprocess.run([
                    "powershell", "-Command",
                    f'[System.Reflection.Assembly]::LoadWithPartialName("System.Windows.Forms"); '
                    f'[System.Windows.Forms.MessageBox]::Show("{message}", "Undisclosed Beat Studio")'
                ], capture_output=True, timeout=5)
            except Exception:
                pass
            messagebox.showinfo("Export Complete", message)
    
    def _on_close(self):
        """Handle window close."""
        self.destroy()
