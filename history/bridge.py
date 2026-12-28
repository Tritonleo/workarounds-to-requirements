"""Reuse the previous round's reference renderer, grading and policies."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
PREV = ROOT.parent / "semantic"
DATA = ROOT / "results"
sys.path.insert(0, str(PREV))
from shared import (  # noqa: E402
    authors as authors,
    normal as normal,
    cmark as cmark,
    read as read,
    save as save,
    chains as chains,
    git as git,
)
