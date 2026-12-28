"""Run core Python formatting only, no extensions, no project installer or plug-ins."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).parent))
import markdown2

for x in sys.stdin.buffer.read().decode().split("\0")[:-1]:
    sys.stdout.buffer.write(markdown2.markdown(x).encode() + b"\0")
