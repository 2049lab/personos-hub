"""Legacy command path for scheduled jobs. The standalone script lives in shared/snapshots."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parents[2] / "shared/snapshots/publish.py"), run_name="__main__")
