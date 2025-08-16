#!/usr/bin/env python3
"""
Simple backend runner for DownIt debugging
Run this script to start only the backend server for testing
"""
import os
import sys
import subprocess
import platform

def main():
    print("🔧 DownIt Backend Runner (Debug Mode)")
    print("====================================")
    print()

    # Get the directory paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    venv_dir = os.path.join(script_dir, 'venv')
    backend_dir = os.path.join(script_dir, 'backend')

    # Determine the correct Python executable in venv
    if platform.system() == "Windows":
        python_exe = os.path.join(venv_dir, 'Scripts', 'python.exe')
        pip_exe = os.path.join(venv_dir, 'Scripts', 'pip.exe')
    else:
        python_exe = os.path.join(venv_dir, 'bin', 'python')
        pip_exe = os.path.join(venv_dir, 'bin', 'pip')

    # Check if virtual environment exists
    if not os.path.exists(venv_dir):
        print("❌ Virtual environment not found!")
        print("📝 Please run these commands first:")
        print("   python3 -m venv venv")
        if platform.system() == "Windows":
            print("   venv\\Scripts\\activate")
        else:
            print("   source venv/bin/activate")
        print("   pip install -r requirements.txt")
        return 1

    if not os.path.exists(python_exe):
        print(f"❌ Python executable not found: {python_exe}")
        return 1

    # Check dependencies
    print("🔍 Checking dependencies...")
    try:
        result = subprocess.run(
            [python_exe, '-c', 'import flask, yt_dlp, flask_cors; print("All dependencies OK")'],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0:
            print("✅ All dependencies are installed")
        else:
            print("❌ Missing dependencies!")
            print("Installing dependencies...")
            install_result = subprocess.run(
                [pip_exe, 'install', '-r', 'requirements.txt'],
                cwd=script_dir
            )
            if install_result.returncode != 0:
                print("❌ Failed to install dependencies")
                return 1
            print("✅ Dependencies installed successfully")
    except subprocess.TimeoutExpired:
        print("⚠️  Dependency check timed out, continuing anyway...")
    except Exception as e:
        print(f"⚠️  Could not check dependencies: {e}")
        print("Continuing anyway...")

    # Check backend files
    app_file = os.path.join(backend_dir, 'app.py')
    if not os.path.exists(app_file):
        print(f"❌ Backend app file not found: {app_file}")
        return 1

    print("✅ Backend files found")
    print()
    print("🚀 Starting backend server...")
    print("   URL: http://localhost:5000")
    print("   Health: http://localhost:5000/api/health")
    print("   CORS: Enabled for all origins")
    print()
    print("🔧 Debug mode: ON")
    print("📝 Logs will appear below")
    print("🛑 Press Ctrl+C to stop")
    print()
    print("=" * 50)

    try:
        # Set up environment variables
        env = os.environ.copy()
        env['FLASK_ENV'] = 'development'
        env['FLASK_DEBUG'] = '1'
        env['PYTHONPATH'] = backend_dir

        # Run the backend server
        result = subprocess.run(
            [python_exe, app_file],
            cwd=backend_dir,
            env=env
        )

        return result.returncode

    except KeyboardInterrupt:
        print("\n🛑 Received shutdown signal")
        print("✅ Backend server stopped")
        return 0
    except Exception as e:
        print(f"\n❌ Error running backend: {e}")
        return 1

if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
