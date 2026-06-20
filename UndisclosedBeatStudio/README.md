# Undisclosed Beat Studio

A professional desktop application for music producers to convert beats (WAV) and cover art (PNG/JPG) into YouTube/BeatStars-ready MP4 videos with visualizers, effects, and metadata.

## Features

### Core
- WAV + PNG/JPG → MP4 video generation (1080p)
- Drag-and-drop file import
- Multiple aspect ratios (16:9, 9:16, 1:1, 4:3)
- Progress bar with real-time status

### Audio Analysis
- Auto-BPM detection
- Musical key detection
- LUFS loudness measurement
- Beat structure detection

### Audio Processing
- Loudness normalisation (-14 LUFS YouTube / -11 LUFS BeatStars)
- Fade in/out (configurable)
- Loop mode (extend short beats)
- 30-second preview clip export

### Visual Effects
- Multiple visualizer styles (spectrum bars, waveform, circular, particles)
- Spectrum analyser mode
- Stereo width visualizer
- Reactive colour grading (synced to beat energy)
- Cover art animation (Ken Burns zoom/pan/pulse)
- Parallax layering
- Animated intro/outro (fade from/to black)
- End screen placeholder (20 seconds)

### Branding & Overlays
- Text overlay (beat title, producer name)
- Social media handles overlay
- Watermark/logo overlay (configurable position & opacity)
- Custom font selection
- Colour accent picker

### Platform Integration
- YouTube direct upload (OAuth2)
- Auto-generated YouTube descriptions
- YouTube chapter markers
- "Type Beat" title generator (SEO-optimised)
- BeatStars metadata export (CSV)
- Auto-thumbnail export (1280x720)
- Waveform thumbnail generator

### Workflow
- Batch processing (multiple beats)
- Drag-and-drop folder support
- Preset profiles (YouTube Standard, BeatStars Preview, Shorts, Reels)
- Output naming templates
- Recent projects (last 10)
- Bulk rename on export
- Consistent branding package

### Quality of Life
- Dark/Light theme toggle
- Export notification (Windows toast + sound)
- Settings persistence
- Video preview

## Installation

1. Double-click `install.bat` (installs Python, FFmpeg, and dependencies)
2. Double-click `run.bat` to launch the application

## Requirements
- Windows 10/11
- Python 3.10+ (auto-installed)
- FFmpeg (auto-installed)

## YouTube Upload Setup
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a project and enable YouTube Data API v3
3. Create OAuth 2.0 credentials (Desktop App type)
4. Download `client_secrets.json`
5. Place it in: `%APPDATA%\UndisclosedBeatStudio\`
