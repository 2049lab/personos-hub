"""Entry point for the flattened, hash-verified worker package."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cnwork import main
import session_scope


if __name__ == "__main__":
    main(session_scope)
