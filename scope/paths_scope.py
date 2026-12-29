from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "placement"
sys.path.insert(0, str(PREV))
from bridge_local import RULES as RULES  # noqa: E402

OUT = HERE / "results"
