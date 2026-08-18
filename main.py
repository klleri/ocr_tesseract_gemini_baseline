"""Compatibility entrypoint for the original baseline command."""

import sys
from pathlib import Path

# Keep `python main.py ...` working from a source checkout before installation.
sys.path.insert(0, str(Path(__file__).parent / "src"))

from document_intelligence.cli import main

if __name__ == "__main__":
    main()
