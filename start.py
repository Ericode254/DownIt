#!/usr/bin/env python3
"""
DownIt - Terminal Video Downloader Startup Script
This script starts both the backend Flask server and frontend HTTP server.
"""

import os
import sys
import subprocess
import threading
import time
import webbrowser
import signal
import platform
from pathlib import Path

def main():
    print("🚀 DownIt - Terminal Video Downloader")
    print("=" * 50)
    print()

    # Get directory paths
    script_dir = Path(__file__).parent.absolute()
    venv_dir = script_dir / "venv"
    backend_dir = script_dir / "backend"
    frontend_dir = script_dir / "frontend"
    downloads_dir = script_dir / "downloads"

    # Determine Python executable in virtual environment
    if platform.system() == "Windows":
        python_exe = venv_dir / "Scripts" / "python.exe"
        pip_exe = venv_dir / "Scripts" / "pip.exe"
    else:
        python_exe = venv_dir / "bin" / "python"
        pip_exe = venv_dir / "bin" / "pip"

    # Check virtual environment
    if not venv_dir.exists():
        print("❌ Virtual environment not found!")
        print()
        print("📝 Please run these commands first:")
        print("   python3 -m venv venv")
        if platform.system() == "Windows":
            print("   venv\\Scripts\\activate")
        else:
            print("   source venv/bin/activate")
        print("   pip install -r requirements.txt")
        return 1

    if not python_exe.exists():
        print(f"❌ Python executable not found: {python_exe}")
        return 1

    # Create downloads directory
    downloads_dir.mkdir(exist_ok=True)

    # Check dependencies
    print("🔍 Checking dependencies...")
    try:
        result = subprocess.run(
            [str(python_exe), "-c", "import flask, yt_dlp, flask_cors"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            print("✅ Dependencies are ready!")
        else:
            print("📦 Installing dependencies...")
            subprocess.run([str(pip_exe), "install", "-r", "requirements.txt"],
                         cwd=script_dir, check=True)
            print("✅ Dependencies installed!")
    except Exception as e:
        print(f"⚠️  Dependency check failed: {e}")
        print("Continuing anyway...")

    print()
    print("🌐 Server Configuration:")
    print("   Backend:  http://localhost:5000")
    print("   Frontend: http://localhost:8000")
    print("   Health:   http://localhost:5000/api/health")
    print()

    # Global process variables
    backend_process = None
    frontend_process = None

    def cleanup():
        """Clean up processes on exit"""
        print("\n🛑 Shutting down servers...")
        if backend_process:
            backend_process.terminate()
            try:
                backend_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                backend_process.kill()
        if frontend_process:
            frontend_process.terminate()
            try:
                frontend_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                frontend_process.kill()
        print("✅ Servers stopped")

    def signal_handler(sig, frame):
        cleanup()
        sys.exit(0)

    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    try:
        # Start backend server
        print("🔧 Starting backend server...")
        backend_process = subprocess.Popen(
            [str(python_exe), "app.py"],
            cwd=backend_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        # Wait for backend to start
        time.sleep(3)
        if backend_process.poll() is not None:
            stdout, stderr = backend_process.communicate()
            print(f"❌ Backend failed to start:")
            if stderr:
                print(f"   Error: {stderr}")
            return 1

        print("✅ Backend server started on port 5000")

        # Start frontend server
        print("🎨 Starting frontend server...")
        frontend_process = subprocess.Popen(
            [str(python_exe), "-m", "http.server", "8000"],
            cwd=frontend_dir,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True
        )

        # Wait for frontend to start
        time.sleep(2)
        if frontend_process.poll() is not None:
            stderr = frontend_process.stderr.read() if frontend_process.stderr else ""
            print(f"❌ Frontend failed to start: {stderr}")
            cleanup()
            return 1

        print("✅ Frontend server started on port 8000")
        print()

        # Test backend connectivity
        print("🔍 Testing backend connectivity...")
        max_retries = 10
        for i in range(max_retries):
            try:
                import urllib.request
                import json
                req = urllib.request.Request("http://localhost:5000/api/health")
                with urllib.request.urlopen(req, timeout=5) as response:
                    data = json.loads(response.read().decode())
                    if data.get("status") == "ok":
                        print("✅ Backend health check passed")
                        break
            except Exception:
                if i < max_retries - 1:
                    print(f"⏳ Waiting for backend... ({i+1}/{max_retries})")
                    time.sleep(1)
                else:
                    print("⚠️  Backend health check failed, but continuing...")

        # Open browser
        def open_browser():
            time.sleep(1)
            try:
                webbrowser.open("http://localhost:8000")
                print("🌐 Browser opened automatically!")
            except Exception:
                print("🌐 Please open: http://localhost:8000")

        browser_thread = threading.Thread(target=open_browser, daemon=True)
        browser_thread.start()

        print()
        print("🎉 DownIt is now running!")
        print()
        print("📖 How to use:")
        print("   1. Open http://localhost:8000 in your browser")
        print("   2. Enter a search query and click Search")
        print("   3. Click download buttons on videos you want")
        print("   4. Watch the progress bars for download status")
        print("   5. Downloaded files appear in the Downloaded Files section")
        print()
        print("🔧 Features:")
        print("   • Real-time download progress bars")
        print("   • Video and audio download options")
        print("   • Terminal-style interface")
        print("   • Automatic file management")
        print()
        print("🛑 Press Ctrl+C to stop all servers")
        print("=" * 50)

        # Keep running and monitor processes
        while True:
            time.sleep(5)

            # Check if processes are still running
            if backend_process.poll() is not None:
                print("❌ Backend server stopped unexpectedly")
                stdout, stderr = backend_process.communicate()
                if stderr:
                    print(f"   Backend error: {stderr}")
                break

            if frontend_process.poll() is not None:
                print("❌ Frontend server stopped unexpectedly")
                break

    except KeyboardInterrupt:
        print("\n🛑 Received shutdown signal")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        return 1
    finally:
        cleanup()

    return 0

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
