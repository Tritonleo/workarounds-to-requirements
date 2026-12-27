"""Independent pairing and task assignment. No search policies imported here."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
from corpus import SUITES
from markup import normal
from replay import dump

DATA = Path(__file__).resolve().parent/'results'
SECTIONS = {i: start for start,(stop,_) in SUITES.items() for i in range(start, stop+1)}


def load(filename):
    return json.loads((DATA/filename).read_text(encoding='utf8'))


def examples_by_id():
    return {x['example']: x for x in load('examples.json')}


def failures(changes, examples):
    diffs = {int(i): out for i,out in changes.items()}
    if any(normal(v) == normal(examples[i]['html']) for i,v in diffs.items()):
        raise ValueError('residual contains a passing row')
    return diffs


def tasks():
    examples = examples_by_id()
    assert list(examples) == list(SECTIONS)
    residual = {}
    for key, delta in load('deltas.json').items():
        raw = failures(delta, examples)
        assert key == hashlib.sha256(dump(raw).encode()).hexdigest()
        residual[key] = raw
    with (DATA/'screen.csv').open(encoding='utf8', newline='') as f:
        for r in csv.DictReader(f):
            if r['status'] != 'review':
                continue
            old = residual[r['old']]
            new = residual[r['new']]
            fixed = sorted(old.keys()-new.keys())
            assert fixed == list(map(int, r['transitions'].split()))
            assert sorted(new.keys()-old.keys()) == list(map(int, r['regressions'].split()))
            counts = Counter(SECTIONS[i] for i in fixed)
            start = min(counts, key=lambda k: (-counts[k], k))
            yield dict(r, case=r['sha'][:8], start=start, section=examples[start]['section'],
                       before=old, after=new, targets=[i for i in fixed if SECTIONS[i]==start])
