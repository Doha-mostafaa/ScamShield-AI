"""Lets the scripts import `scamshield` when run as `python scripts/name.py`."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
