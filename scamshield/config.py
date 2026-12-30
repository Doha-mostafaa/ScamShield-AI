"""Settings, read from environment variables so nothing secret lives in the code."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = ROOT / "data" / "knowledge"
INDEX_DIR = Path(os.getenv("SCAMSHIELD_INDEX_DIR", ROOT / "storage" / "chroma"))
RESULTS_DIR = ROOT / "results"

EMBEDDING_MODEL = os.getenv("SCAMSHIELD_EMBEDDING_MODEL", "intfloat/multilingual-e5-small")
# Empty means "no LLM": reports then use the built-in template explanation.
LLM_MODEL = os.getenv("SCAMSHIELD_LLM_MODEL", "")
DEMO_PASSWORD = os.getenv("SCAMSHIELD_DEMO_PASSWORD", "")

MAX_MESSAGE_CHARS = 2000
