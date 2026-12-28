"""Pinned interfaces to the previous experiment. Never read outcomes here."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "rules"
OUT = HERE / "results"
sys.path.insert(0, str(PREV))
