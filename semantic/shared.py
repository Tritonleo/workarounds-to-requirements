"""Share the previous representation, normalization and evidence rules unchanged."""

from pathlib import Path
import sys
import json

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "combinations"
DATA = HERE / "results"
sys.path.insert(0, str(PREV))
from common import normal as normal, symptoms as symptoms, cmark as cmark
from builds import save as save, git as git
from screen import identify as identify, chains as chains


def read(path):
    return json.loads(path.read_bytes())


def authors():
    return [
        x
        for x in read(PREV / "results/fixtures.json")
        if x["source"] in ("spec", "archive-spec")
    ]
