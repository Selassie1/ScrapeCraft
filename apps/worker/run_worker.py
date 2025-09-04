#!/usr/bin/env python3
"""
ScrapeCraft Worker - Fixed version that works properly
This runs the real crawler from the API directory to avoid import conflicts
"""

import subprocess
import sys
from pathlib import Path

def main():
    """Run the real worker from the API directory"""
    # Get path to the API directory
    api_dir = Path(__file__).parent.parent / "api"
    
    if not api_dir.exists():
        print(f"ERROR: API directory not found at {api_dir}")
        sys.exit(1)
    
    # Run the real worker from the API directory
    worker_script = api_dir / "run_real_worker.py"
    
    if not worker_script.exists():
        print(f"ERROR: Real worker script not found at {worker_script}")
        sys.exit(1)
    
    print(f"Starting ScrapeCraft worker from {worker_script}")
    
    try:
        # Run the real worker script from the API directory
        subprocess.run([
            sys.executable, 
            str(worker_script)
        ], cwd=str(api_dir), check=True)
    except KeyboardInterrupt:
        print("\nWorker interrupted by user")
    except subprocess.CalledProcessError as e:
        print(f"Worker failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
