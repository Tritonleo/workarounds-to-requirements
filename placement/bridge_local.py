from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
PRE = HERE.parent / "triggers"
sys.path.insert(0, str(PRE))
from link import PREV as RULES  # noqa: E402,F401
