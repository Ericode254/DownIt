#!/usr/bin/env python3
"""
Standalone yt-dlp download test script
This script tests the download functionality outside of Flask to debug issues
"""

import os
import sys
import yt_dlp
import traceback
from pathlib import Path

def main():
    print("🔧 DownIt - Standalone Download Test")
    print("=" * 40)

    # Setup paths
    script_dir = Path(__file__).parent
    download_dir = script_dir / "downloads"
    download_dir.mkdir(exist_ok=True)

    print(f"📁 Download directory: {download_dir}")
    print(f"📁 Directory exists: {download_dir.exists()}")
    print(f"📁 Directory is writable: {os.access(download_dir, os.W_OK)}")
    print()

    # Test URL
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    print(f"🎥 Test URL: {test_url}")
    print()

    # List files before download
    files_before = list(download_dir.iterdir()) if download_dir.exists() else []
    print(f"📂 Files before download: {len(files_before)}")
    for f in files_before:
        print(f"   - {f.name}")
    print()

    # Test 1: Video download
    print("🔄 TEST 1: Video Download")
    print("-" * 30)

    video_opts = {
        "format": "bestvideo[height<=720]+bestaudio/best",
        "outtmpl": str(download_dir / "%(title)s.%(ext)s"),
        "progress_hooks": []
    }

    def progress_hook(d):
        if d['status'] == 'downloading':
            percent = d.get('_percent_str', '0%').strip()
            filename = d.get('filename', 'Unknown')
            print(f"   📊 Progress: {percent} - {os.path.basename(filename)}")
        elif d['status'] == 'finished':
            filename = d.get('filename', 'Unknown')
            print(f"   ✅ Finished: {os.path.basename(filename)}")
        elif d['status'] == 'error':
            print(f"   ❌ Error: {d.get('error', 'Unknown error')}")

    video_opts['progress_hooks'] = [progress_hook]

    try:
        print("🚀 Starting video download...")
        with yt_dlp.YoutubeDL(video_opts) as ydl:
            # First get info to see what we're downloading
            print("📄 Getting video info...")
            info = ydl.extract_info(test_url, download=False)
            print(f"   Title: {info.get('title', 'Unknown')}")
            print(f"   Duration: {info.get('duration_string', 'Unknown')}")
            print(f"   Uploader: {info.get('uploader', 'Unknown')}")

            # Check available formats
            if 'formats' in info:
                video_formats = [f for f in info['formats'] if f.get('vcodec') != 'none']
                print(f"   Available video formats: {len(video_formats)}")
                if video_formats:
                    best_format = video_formats[0]
                    print(f"   Best format: {best_format.get('format_id')} - {best_format.get('ext')} - {best_format.get('format_note', '')}")

            print()
            print("🔽 Starting actual download...")
            result = ydl.download([test_url])
            print(f"📤 Download result: {result}")

    except Exception as e:
        print(f"❌ Video download failed: {e}")
        print(f"🔍 Exception type: {type(e).__name__}")
        print(f"📋 Full traceback:")
        print(traceback.format_exc())

    print()

    # List files after download
    files_after = list(download_dir.iterdir()) if download_dir.exists() else []
    print(f"📂 Files after download: {len(files_after)}")
    for f in files_after:
        stat = f.stat()
        print(f"   - {f.name} ({stat.st_size} bytes)")
    print()

    # Test 2: Audio download
    print("🔄 TEST 2: Audio Download")
    print("-" * 30)

    audio_opts = {
        "format": "bestaudio/best",
        "outtmpl": str(download_dir / "%(title)s_audio.%(ext)s"),
        "progress_hooks": [progress_hook]
    }

    try:
        print("🚀 Starting audio download...")
        with yt_dlp.YoutubeDL(audio_opts) as ydl:
            result = ydl.download([test_url])
            print(f"📤 Audio download result: {result}")

    except Exception as e:
        print(f"❌ Audio download failed: {e}")
        print(f"🔍 Exception type: {type(e).__name__}")
        print(f"📋 Full traceback:")
        print(traceback.format_exc())

    print()

    # Final file list
    files_final = list(download_dir.iterdir()) if download_dir.exists() else []
    print(f"📂 Final file count: {len(files_final)}")
    for f in files_final:
        stat = f.stat()
        print(f"   - {f.name} ({stat.st_size} bytes, {f.suffix})")

    print()
    print("🔍 Test Summary:")
    print(f"   Files before: {len(files_before)}")
    print(f"   Files after: {len(files_final)}")
    print(f"   New files: {len(files_final) - len(files_before)}")

    if len(files_final) > len(files_before):
        print("✅ Download test successful!")
    else:
        print("❌ Download test failed - no new files created")
        print()
        print("🔧 Debugging suggestions:")
        print("   1. Check internet connection")
        print("   2. Try a different video URL")
        print("   3. Check if yt-dlp needs updating")
        print("   4. Verify write permissions in downloads directory")
        print("   5. Check available disk space")

        # Additional system checks
        print()
        print("📊 System Info:")
        print(f"   Python version: {sys.version}")
        print(f"   Working directory: {os.getcwd()}")
        print(f"   Download dir writable: {os.access(download_dir, os.W_OK)}")

        import shutil
        disk_usage = shutil.disk_usage(download_dir)
        print(f"   Free disk space: {disk_usage.free // (1024**3)} GB")

if __name__ == "__main__":
    main()
