"""Full finite reference, independent of probe selection and the log comparison function."""
import argparse
import csv
import io
import json
from pathlib import Path
import time
import zipfile
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import isolate_current_process

from generate import TOPICS, DOMAINS
from play import exercise
from variants import check_archive, session, PATHS


def load(source, domain):
    check_archive(source)
    with zipfile.ZipFile(source) as z:
        rows = [r for name in sorted(z.namelist()) if name.startswith('data/'+domain+'/') and name.endswith('.csv')
                for r in csv.DictReader(io.StringIO(z.read(name).decode('utf-8-sig')))]
    if len(rows) != 390:
        raise ValueError('unexpected sample count')
    if domain == 'REG':
        return [tuple(TOPICS.index(x) for x in r['Topic of interest'].split(' | ')) for r in rows]
    values = []
    for r in rows:
        row = tuple(int(r[k]) if r[k] else '' for k in ('Q1', 'Q2', 'Q3', 'Total Grade'))
        if row[0] == '':
            assert row == ('',)*4 and r['Bonus'] == ''
        else:
            assert sum(row[:3]) + int(r['Bonus']) == row[-1]
        values.append(row)
    return values


def operations(domain, value):
    return ('flag',) if domain == 'TA' and value[0] == '' else ('flag', 'edit')


def category(domain, value):
    if domain == 'REG':
        return 'single' if len(value) == 1 else 'triple'
    if value[0] == '':
        return 'absent'
    return 'negative' if value[3] < 0 else 'over100' if value[3] > 100 else 'ordinary'


def mismatch(domain, path, case, stage, fields):
    # Independent predicate on raw CSV cells / raw visible controls; no projected log strings.
    if fields is None:
        return 'select_error'
    if len(fields) != 8:
        return 'schema'
    value, op = case
    flag = 'Yes' if stage == 1 and op == 'flag' else 'No'
    edit = stage == 1 and op == 'edit'
    if domain == 'REG':
        if fields[:4] != ('fixture', 'fixture@example.org', 'Fish', flag) or fields[5:] != ('4', '2025-05-06', '2'):
            return 'metadata'
        topics = list(value)
        if edit:
            topics[0 if len(topics) == 1 else 1] = min(set(range(5)).difference(value))
        sep = ', ' if path in ('comma', 'quoted') else ' | '
        wanted = sep.join(TOPICS[k] for k in topics)
        return 'topics' if fields[4] != wanted else ''
    if fields[0] != 'fixture' or fields[5:] != ('', flag, ''):
        return 'metadata'
    expected = list(value)
    if edit:
        extra = expected[3] - sum(expected[:3])
        expected[1] += 1 if expected[1] < 26 and expected[3] < 105 else -1
        expected[3] = sum(expected[:3]) + extra
    for label, got, want in zip(('q1','q2','q3','total'), fields[1:5], expected, strict=True):
        if got != str(want):
            return label
    return ''


def judge(domain, path, case, events):
    failures = []
    for i, pair in enumerate(events):
        for side, fields in zip(('disk','view'), pair, strict=True):
            problem = mismatch(domain, path, case, i, fields)
            if problem:
                failures.append(f'{i+1}.{side}.{problem}')
    if len(events) != 2 and not failures:
        raise RuntimeError('unexplained missing edit')
    return failures


def evaluate(source, domain):
    start = time.monotonic()
    values = load(source, domain)
    keys = list(dict.fromkeys(values))
    cases = [(v, op) for v in keys for op in operations(domain, v)]
    groups = [category(domain, v) for v in values]
    result = dict(groups=groups, unique=len(keys), executions_per_path=len(cases), paths={})
    for p in PATHS[domain]:
        with session(source, domain, p) as app:
            cached = {c: judge(domain, p, c, exercise(app, domain, p, c)) for c in cases}
        errors = {}
        for index, value in enumerate(values, 1):
            for op in operations(domain, value):
                if cached[value, op]:
                    errors[f'{index}.{op}'] = cached[value, op]
        result['paths'][p] = errors
        print(domain, p, len(cases), 'failed operations', len(errors),
              'failed rows', len({k.split('.')[0] for k in errors}), round(time.monotonic()-start, 1), flush=True)
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('zip', type=Path)
    cli.add_argument('dest', type=Path)
    cli.add_argument('domain', choices=DOMAINS)
    args = cli.parse_args()
    source, dest = args.zip.resolve(), args.dest.resolve()
    isolate_current_process(
        readable=[source], writable_files=[dest / (args.domain + '.json')], xvfb=True,
        argv=[source, dest, args.domain]
    )
    report = evaluate(source, args.domain)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / (args.domain+'.json')).write_text(json.dumps(report, separators=(',', ':'))+'\n')
