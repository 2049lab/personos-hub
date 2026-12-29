"""Collect visible TRAE IDE turns in the selected directory."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from directory_scope import run
from queue_reader import turns

if __name__ == "__main__":
    run("trae", "TRAE IDE", turns)
