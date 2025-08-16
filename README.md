# DownIt - Terminal Video Downloader

A clean, terminal-styled web application for downloading videos and audio from YouTube and other platforms using yt-dlp.

## Features

- Real-time Video Search: Search YouTube directly from the web interface
- Direct URL Support: Paste any video URL for instant analysis  
- Multiple Video Qualities: Choose from available resolutions (720p, 1080p, 4K, etc.)
- Audio Extraction: Download audio-only files in MP3 format
- File Management: Browse and download your saved files
- Terminal UI: Retro green-on-black terminal aesthetic
- Simple & Fast: No complex dependencies, just works

## Quick Start

1. Setup the environment:
   ```
   cd DownIt
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. Run DownIt:
   ```
   python start.py
   ```

3. Open your browser:
   The app will automatically open at http://localhost:8000

## Usage

### Search Videos
1. Enter a search query like "neovim", "python tutorial", "music"
2. Press Enter or click Search
3. Choose from the results and click download buttons

### Direct URL Download  
1. Paste any YouTube URL (or other supported platform)
2. Click "Analyze" to see all available formats
3. Choose your preferred quality and download

### File Management
1. Click "Refresh List" to see downloaded files
2. Click "Download" next to any file to save it to your computer

## Project Structure

```
DownIt/
├── backend/
│   └── app.py              # Flask API server
├── frontend/ 
│   └── index.html          # Terminal-style web interface
├── downloads/              # Downloaded files (auto-created)
├── venv/                   # Python virtual environment
├── requirements.txt        # Python dependencies
├── start.py               # Main launcher
└── README.md              # This file
```

## Troubleshooting

**Search returns no results:**
- Check internet connection
- Try different search terms
- Ensure backend server is running

**Download fails:**
- Some videos may be region-restricted
- Check if the URL is accessible in your browser
- Try different quality options

## Supported Platforms

DownIt works with any platform supported by yt-dlp:
YouTube, Vimeo, Twitter/X, TikTok, Instagram, and 1000+ other sites.

## Legal Notice

This tool is for personal use only. Always respect platform terms of service and copyright laws.
