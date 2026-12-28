"""Offline development matrix. Replay exactly the original forms and edit generator."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'counterexamples'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import isolate_current_process

from generate import DOMAINS, space
from variants import PATHS, session
from messages import violates
from play import exercise, project
from reference import judge


def collect(source):
    result = {}
    for d in DOMAINS:
        rows = result[d] = {}
        for p in PATHS[d]:
            bits = []
            with session(source, d, p) as app:
                for case in space(d):
                    raw = exercise(app, d, p, case)
                    log = project(d, case, raw)
                    if violates([log]) != bool(judge(d, p, case, raw)):
                        raise ValueError((d, p, case))
                    bits.append('1' if violates([log]) else '0')
            rows[p] = ''.join(bits)
            print(d, p, len(bits), flush=True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    archive, output = args.archive.resolve(), args.output.resolve()
    isolate_current_process(
        readable=[archive], writable_files=[output], xvfb=True, argv=[archive, output]
    )
    output.write_text(json.dumps(collect(archive), indent=2) + '\n')
