import os
import subprocess
import sys
from pathlib import Path

def main():
    root_dir = Path(__file__).parent.resolve()
    frontend_dir = root_dir / "frontend"
    dist_dir = root_dir / "dist"

    print("=== Starting OmniMind Unified Server ===")

    if not dist_dir.exists() or not list(dist_dir.glob("*")):
        print("[1/3] Frontend 'dist' directory not found. Building Vite app...")
        try:
            if not (frontend_dir / "node_modules").exists():
                print("      Running npm install (with legacy-peer-deps)...")
                subprocess.run(
                    ["npm", "install", "--legacy-peer-deps"], 
                    cwd=str(frontend_dir), 
                    shell=sys.platform.startswith("win"), 
                    check=True
                )
            
            print("      Running npm run build...")
            subprocess.run(
                ["npm", "run", "build"], 
                cwd=str(frontend_dir), 
                shell=sys.platform.startswith("win"), 
                check=True
            )
            print("[1/3] Frontend build complete!")
        except subprocess.CalledProcessError as e:
            print(f"\nError building frontend. Exit code: {e.returncode}")
            sys.exit(1)
    else:
        print("[1/3] Frontend is already built. (To rebuild, delete the 'dist' folder)")

    print("[2/3] Verifying backend dependencies...")
    try:
        import fastapi
        import uvicorn
        import litellm
    except ImportError:
        print("      Missing Python dependencies. Installing from requirements.txt...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "fastapi", "uvicorn", "litellm", "pydantic"], 
            cwd=str(root_dir), 
            check=True
        )

    print("[3/3] Launching FastAPI Server on http://localhost:8000")
    print("      (Press Ctrl+C to stop)")
    
    src_dir = root_dir / "src"
    try:
        subprocess.run(
            [sys.executable, "-m", "uvicorn", "server:app", "--host", "127.0.0.1", "--port", "8000"], 
            cwd=str(src_dir), 
            check=True
        )
    except KeyboardInterrupt:
        print("\nOmniMind stopped.")

if __name__ == "__main__":
    main()
