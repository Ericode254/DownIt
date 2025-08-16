from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import yt_dlp
import os
import threading
import time
import socket
import urllib.request
import ssl
from threading import Lock

app = Flask(__name__)
app.config["SECRET_KEY"] = "your-secret-key"
CORS(app, origins="*")

# Download directory
DOWNLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# Download status tracking with thread safety
download_status = {"status": "idle", "progress": "0%", "filename": None, "error": None}
download_status_lock = Lock()

@app.route("/api/search", methods=["POST"])
def search_videos():
    try:
        data = request.get_json()
        query = data.get("query", "")

        if not query:
            return jsonify({"error": "Query is required"}), 400

        print(f"[SEARCH] Searching for: {query}")

        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            search_url = f"ytsearch10:{query}"
            search_results = ydl.extract_info(search_url, download=False)

            videos = []
            if search_results and "entries" in search_results:
                for entry in search_results["entries"]:
                    if entry:
                        video = {
                            "id": entry.get("id", ""),
                            "title": entry.get("title", "Unknown"),
                            "uploader": entry.get("uploader", "Unknown"),
                            "duration": entry.get("duration_string", "Unknown"),
                            "url": entry.get("url", ""),
                            "thumbnail": entry.get("thumbnail", ""),
                            "view_count": entry.get("view_count", 0)
                        }
                        videos.append(video)

            print(f"[SEARCH] Found {len(videos)} videos")
            return jsonify({"videos": videos})

    except Exception as e:
        print(f"[SEARCH] Error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/video-info", methods=["POST"])
def get_video_info():
    try:
        data = request.get_json()
        url = data.get("url", "")

        if not url:
            return jsonify({"error": "URL is required"}), 400

        print(f"[INFO] Getting info for: {url}")

        ydl_opts = {"quiet": True, "no_warnings": True}

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

            formats = []
            audio_formats = []

            if "formats" in info:
                for fmt in info["formats"]:
                    if fmt.get("vcodec") != "none" and fmt.get("acodec") != "none":
                        formats.append({
                            "format_id": fmt["format_id"],
                            "ext": fmt["ext"],
                            "resolution": f"{fmt.get('width', 0)}x{fmt.get('height', 0)}",
                            "quality": fmt.get("format_note", ""),
                            "type": "video+audio"
                        })
                    elif fmt.get("acodec") != "none" and fmt.get("vcodec") == "none":
                        audio_formats.append({
                            "format_id": fmt["format_id"],
                            "ext": fmt["ext"],
                            "abr": fmt.get("abr", 0),
                            "quality": fmt.get("format_note", ""),
                            "type": "audio-only"
                        })

            return jsonify({
                "id": info.get("id", ""),
                "title": info.get("title", "Unknown"),
                "uploader": info.get("uploader", "Unknown"),
                "duration": info.get("duration_string", "Unknown"),
                "view_count": info.get("view_count", 0),
                "formats": formats,
                "audio_formats": audio_formats
            })

    except Exception as e:
        print(f"[INFO] Error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/download", methods=["POST"])
def download_video():
    try:
        data = request.get_json()
        url = data.get("url", "")
        format_id = data.get("format_id", "best")
        download_type = data.get("type", "video")

        print(f"[DOWNLOAD] Starting download - URL: {url}")
        print(f"[DOWNLOAD] Format: {format_id}, Type: {download_type}")
        print(f"[DOWNLOAD] Download directory: {DOWNLOAD_DIR}")

        if not url:
            return jsonify({"error": "URL is required"}), 400

        # Progress tracking function
        def progress_hook(d):
            try:
                print(f"[DOWNLOAD] Progress hook called with data: {d}")

                with download_status_lock:
                    if d['status'] == 'downloading':
                        # Try multiple ways to get progress percentage
                        percent_str = d.get('_percent_str', '0%').strip()
                        percent_float = d.get('downloaded_bytes', 0) / max(d.get('total_bytes', 1), 1) * 100 if d.get('total_bytes') else 0

                        filename = d.get('filename', 'Unknown')

                        # Use the string percentage if available, otherwise calculate it
                        if percent_str and percent_str != 'N/A':
                            progress_value = percent_str
                        else:
                            progress_value = f"{percent_float:.1f}%"

                        download_status.update({
                            "status": "downloading",
                            "progress": progress_value,
                            "filename": os.path.basename(filename) if filename else None,
                            "downloaded_bytes": d.get('downloaded_bytes', 0),
                            "total_bytes": d.get('total_bytes', 0),
                            "speed": d.get('speed', 0),
                            "eta": d.get('eta', 0)
                        })
                        print(f"[DOWNLOAD] Progress updated: {progress_value} - Downloaded: {d.get('downloaded_bytes', 0)} / {d.get('total_bytes', 0)}")

                    elif d['status'] == 'finished':
                        filename = d.get('filename', 'Unknown')
                        download_status.update({
                            "status": "completed",
                            "filename": os.path.basename(filename) if filename else None,
                            "progress": "100%"
                        })
                        print(f"[DOWNLOAD] Finished: {os.path.basename(filename) if filename else 'Unknown'}")

                    elif d['status'] == 'error':
                        print(f"[DOWNLOAD] Error in download: {d}")
                        download_status.update({
                            "status": "error",
                            "error": str(d.get('error', 'Unknown error'))
                        })

            except Exception as e:
                print(f"[DOWNLOAD] Progress hook error: {e}")
                import traceback
                print(f"[DOWNLOAD] Progress hook traceback: {traceback.format_exc()}")

        # Common options for network reliability
        common_opts = {
            'outtmpl': os.path.join(DOWNLOAD_DIR, '%(title)s.%(ext)s'),
            'progress_hooks': [progress_hook],
            'retries': 5,
            'fragment_retries': 5,
            'socket_timeout': 30,
            'extractor_retries': 3,
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            },
            'prefer_insecure': False,
            'no_check_certificate': False,
            'ignoreerrors': False,
            'extract_flat': False,
            'quiet': False,
            'no_warnings': False,
        }

        if download_type == "audio":
            ydl_opts = {
                **common_opts,
                'format': 'bestaudio[ext=m4a]/bestaudio/best',
                'writeinfojson': False,
                'writethumbnail': False,
            }
        else:
            resolution = "720"  # Default to 720p for reliability
            ydl_opts = {
                **common_opts,
                'format': f'bestvideo[height<={resolution}]+bestaudio/best[height<={resolution}]/best[height<={resolution}]',
                'writeinfojson': False,
                'writethumbnail': False,
            }

        print(f"[DOWNLOAD] yt-dlp options: {ydl_opts}")

        def download_task():
            try:
                print(f"[DOWNLOAD] Starting download task...")
                download_status.update({
                    "status": "downloading",
                    "url": url,
                    "type": download_type,
                    "format": format_id,
                    "progress": "0%",
                    "filename": None,
                    "error": None
                })

                files_before = os.listdir(DOWNLOAD_DIR) if os.path.exists(DOWNLOAD_DIR) else []
                print(f"[DOWNLOAD] Files before: {len(files_before)}")

                # Test network connectivity before attempting download
                print(f"[DOWNLOAD] Testing network connectivity...")
                network_results = test_network_connectivity()
                print(f"[DOWNLOAD] Network test results: {network_results}")

                # Check if any critical network tests failed
                if "FAILED" in str(network_results.get("dns", "")):
                    raise Exception("DNS resolution failed. Check your internet connection.")
                if "FAILED" in str(network_results.get("youtube", "")):
                    raise Exception("Cannot reach YouTube. Check your internet connection and firewall settings.")

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    print(f"[DOWNLOAD] Starting yt-dlp download...")
                    print(f"[DOWNLOAD] yt-dlp options being used: {ydl_opts}")

                    # First, try to extract info to verify URL is accessible
                    print(f"[DOWNLOAD] Extracting video info...")
                    info = ydl.extract_info(url, download=False)
                    print(f"[DOWNLOAD] Video title: {info.get('title', 'Unknown')}")
                    print(f"[DOWNLOAD] Video duration: {info.get('duration', 'Unknown')}")

                    # Reset download status before starting
                    with download_status_lock:
                        download_status.update({
                            "status": "downloading",
                            "progress": "0%",
                            "filename": None,
                            "error": None
                        })
                    print(f"[DOWNLOAD] Reset download status to: {download_status}")

                    # Now proceed with download
                    print(f"[DOWNLOAD] Starting actual download...")
                    ydl.download([url])
                    print(f"[DOWNLOAD] yt-dlp download completed")

                files_after = os.listdir(DOWNLOAD_DIR) if os.path.exists(DOWNLOAD_DIR) else []
                print(f"[DOWNLOAD] Files after: {len(files_after)}")

                new_files = set(files_after) - set(files_before)
                if new_files:
                    print(f"[DOWNLOAD] New files created: {list(new_files)}")
                else:
                    print(f"[DOWNLOAD] Warning: No new files detected")

                if download_status["status"] != "completed":
                    download_status["status"] = "completed"
                print(f"[DOWNLOAD] Download task completed successfully")

            except Exception as e:
                error_msg = str(e)
                print(f"[DOWNLOAD] Download task failed: {error_msg}")
                import traceback
                print(f"[DOWNLOAD] Full traceback: {traceback.format_exc()}")

                # Provide more specific error messages
                if "Network is unreachable" in error_msg:
                    error_msg = "Network connectivity issue. Please check your internet connection and try again."
                elif "HTTP Error 429" in error_msg:
                    error_msg = "Rate limited by the server. Please wait and try again later."
                elif "HTTP Error 403" in error_msg:
                    error_msg = "Access forbidden. The video might be private or region-restricted."
                elif "Video unavailable" in error_msg:
                    error_msg = "Video is unavailable or has been removed."
                elif "sign in to confirm your age" in error_msg.lower():
                    error_msg = "Age-restricted video. Cannot download without authentication."

                with download_status_lock:
                    download_status.update({
                        "status": "error",
                        "error": error_msg
                    })

        thread = threading.Thread(target=download_task)
        thread.daemon = True
        thread.start()

        print(f"[DOWNLOAD] Download thread started, returning success response")
        return jsonify({"message": "Download started", "status": "success"})

    except Exception as e:
        print(f"[DOWNLOAD] Request error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/downloads", methods=["GET"])
def list_downloads():
    try:
        print(f"[FILES] Listing downloads from: {DOWNLOAD_DIR}")
        print(f"[FILES] Directory exists: {os.path.exists(DOWNLOAD_DIR)}")

        files = []
        if os.path.exists(DOWNLOAD_DIR):
            dir_contents = os.listdir(DOWNLOAD_DIR)
            print(f"[FILES] Directory contents: {dir_contents}")

            for filename in dir_contents:
                filepath = os.path.join(DOWNLOAD_DIR, filename)
                if os.path.isfile(filepath):
                    stat = os.stat(filepath)
                    file_info = {
                        "name": filename,
                        "size": stat.st_size,
                        "modified": stat.st_mtime
                    }
                    files.append(file_info)
                    print(f"[FILES] Added file: {filename} ({stat.st_size} bytes)")

        files.sort(key=lambda x: x["modified"], reverse=True)
        print(f"[FILES] Returning {len(files)} files")
        return jsonify({"files": files})

    except Exception as e:
        print(f"[FILES] Error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/download-status", methods=["GET"])
def get_download_status():
    try:
        with download_status_lock:
            current_status = download_status.copy()

        print(f"[STATUS] Frontend requesting download status: {current_status}")

        # Ensure we always return a valid status
        if not current_status or not current_status.get('status'):
            default_status = {
                "status": "idle",
                "progress": "0%",
                "filename": None,
                "error": None
            }
            print(f"[STATUS] Returning default status: {default_status}")
            return jsonify(default_status)

        print(f"[STATUS] Returning current status: {current_status}")
        return jsonify(current_status)
    except Exception as e:
        print(f"[STATUS] Error: {str(e)}")
        import traceback
        print(f"[STATUS] Status error traceback: {traceback.format_exc()}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/download-file/<filename>")
def download_file(filename):
    try:
        print(f"[FILE-DOWNLOAD] Request to download: {filename}")
        filepath = os.path.join(DOWNLOAD_DIR, filename)

        if os.path.exists(filepath):
            print(f"[FILE-DOWNLOAD] Serving file: {filepath}")
            return send_file(filepath, as_attachment=True)
        else:
            print(f"[FILE-DOWNLOAD] File not found: {filepath}")
            return jsonify({"error": "File not found"}), 404
    except Exception as e:
        print(f"[FILE-DOWNLOAD] Error: {str(e)}")
        return jsonify({"error": str(e)}), 500

def test_network_connectivity():
    """Test network connectivity to various services"""
    results = {}

    # Test basic internet connectivity
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=5)
        results["dns"] = "OK"
    except Exception as e:
        results["dns"] = f"FAILED: {str(e)}"

    # Test HTTPS connectivity
    try:
        urllib.request.urlopen("https://www.google.com", timeout=10)
        results["https"] = "OK"
    except Exception as e:
        results["https"] = f"FAILED: {str(e)}"

    # Test YouTube connectivity
    try:
        urllib.request.urlopen("https://www.youtube.com", timeout=10)
        results["youtube"] = "OK"
    except Exception as e:
        results["youtube"] = f"FAILED: {str(e)}"

    # Test yt-dlp basic functionality
    try:
        with yt_dlp.YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
            info = ydl.extract_info('https://www.youtube.com/watch?v=dQw4w9WgXcQ', download=False)
            if info and info.get('title'):
                results["yt_dlp"] = "OK"
            else:
                results["yt_dlp"] = "FAILED: No video info returned"
    except Exception as e:
        results["yt_dlp"] = f"FAILED: {str(e)}"

    return results

@app.route("/api/network-test")
def network_test():
    """Endpoint to test network connectivity"""
    try:
        print("[NETWORK-TEST] Running network diagnostics...")
        results = test_network_connectivity()
        print(f"[NETWORK-TEST] Results: {results}")
        return jsonify({
            "status": "completed",
            "results": results,
            "all_ok": all("OK" in str(v) for v in results.values())
        })
    except Exception as e:
        print(f"[NETWORK-TEST] Error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/health")
def health_check():
    return jsonify({
        "status": "ok",
        "message": "DownIt backend is running",
        "download_dir": DOWNLOAD_DIR,
        "yt_dlp_version": yt_dlp.version.__version__
    })

if __name__ == "__main__":
    print(f"🚀 Starting DownIt Backend")
    print(f"📁 Download directory: {DOWNLOAD_DIR}")
    print(f"🔧 yt-dlp version: {yt_dlp.version.__version__}")
    print(f"🌐 Server will run on: http://localhost:5000")
    print()

    # Run network diagnostics on startup
    # print("🔍 Running network diagnostics...")
    # network_results = test_network_connectivity()
    # for service, status in network_results.items():
    #     status_icon = "✅" if "OK" in str(status) else "❌"
    #     print(f"   {status_icon} {service}: {status}")
    # print()

    app.run(debug=True, host="0.0.0.0", port=5000)
