"""Recompute path-level and trace-level results from saved observations. Standard library only."""
from hashlib import sha256
import argparse
import csv
import io
from itertools import combinations
import json
import re
from pathlib import Path

from generate import DOMAINS, BUDGET, suites
from messages import ARMS, MODELS, make_prompt, requests, violates
from reference import load, category, operations
from sensitivity import ties
from variants import PATHS

BASE = Path(__file__).resolve().parent


def require(test, message):
    if not test:
        raise ValueError(message)


def hydrate(path):
    return json.loads(path.read_text(encoding='utf8'))


def fetch_tests(group):
    return [(tuple(values), op) for values, op in group['tests']]


def check_suites(domain, group, tie_group):
    tests = fetch_tests(group)
    require({a: [tests[i] for i in ids] for a, ids in group['suites'].items()} == suites(domain),
            'generator has changed')
    more = fetch_tests(tie_group)
    require([[more[i] for i in ids] for ids in tie_group['indices']] == ties(domain), 'tie ordering')
    for source, cases in [(group, tests), (tie_group, more)]:
        require(len(cases) == len(set(cases)) and tuple(source['paths']) == PATHS[domain], 'bad test set')
        for p, traces in source['paths'].items():
            require(len(traces) == len(cases), 'missing observations')
            for trace in traces:
                require(len(trace) == 2 or (len(trace) == 1 and 'ERR:select' in trace[0]['observed']),
                        'missing stage')
    for p in PATHS[domain]:
        baseline = dict(zip(tests, group['paths'][p], strict=True))
        for test, trace in zip(more, tie_group['paths'][p], strict=True):
            require(test not in baseline or trace == baseline[test], 'inconsistent repeated observation')


def failed_rows(errors):
    return {int(key.split('.')[0]) for key in errors}


def reference_tables(d, ref, group, archive=None):
    rows, overlap = [], []
    require(len(ref['groups']) == 390 and tuple(ref['paths']) == PATHS[d], 'reference size')
    if archive:
        values = load(archive, d)
        require(ref['groups'] == [category(d, v) for v in values], 'reference groups')
        require(len(set(values)) == ref['unique'] and
                sum(len(operations(d, v)) for v in set(values)) == ref['executions_per_path'], 'unique count')
        cases = fetch_tests(group)
        excluded = {cases[i][0] for arm in ARMS for i in group['suites'][arm]}
        keep = {i for i, v in enumerate(values, 1) if v not in excluded}
    for index, (p, errors) in enumerate(ref['paths'].items()):
        kind = 'original' if index < 3 else 'patch' if index == 3 else 'injected'
        bad = failed_rows(errors)
        require(bad <= set(range(1, 391)), 'row out of range')
        if archive:
            overlap.append(dict(domain=d, path=p, retained_rows=len(keep), failed=len(keep & bad),
                                path_label_changes=int(bool(bad) != bool(keep & bad))))
        for name in ['all', *sorted(set(ref['groups']))]:
            subset = {i for i, group_name in enumerate(ref['groups'], 1) if name in ('all', group_name)}
            faults = [v for key, v in errors.items() if int(key.split('.')[0]) in subset]
            rows.append(dict(domain=d, path=p, kind=kind, subset=name, rows=len(subset),
                             failed_rows=len(bad & subset), failed_traces=len(faults),
                             only_after_update=sum(all(e.startswith('2.') for e in f) for f in faults),
                             select_errors=sum(any(e.endswith('select_error') for e in f) for f in faults)))
    return rows, overlap


def curve(d, group, tie_group, truth):
    all_suites = [(arm, group, ids) for arm, ids in group['suites'].items()]
    all_suites += [(f'H{i}', tie_group, ids) for i, ids in enumerate(tie_group['indices'])]
    for arm, suite, ids in all_suites:
        for budget in range(1, BUDGET+1):
            blocked = {p for p, tests in suite['paths'].items() if violates([tests[i] for i in ids[:budget]])}
            yield dict(domain=d, arm=arm, budget=budget, detected=len(blocked & truth),
                       false_reject=len(blocked - truth),
                       missed=' '.join(sorted(truth - blocked)))


def reorder(d, group, truth):
    """Post-hoc ordering sensitivity. Each possible prefix set is equally likely."""
    for arm in ('F', 'G'):
        for size in range(1, BUDGET+1):
            counts = []
            for subset in combinations(group['suites'][arm], size):
                counts.append(sum(violates([group['paths'][p][k] for k in subset]) for p in truth))
            yield dict(domain=d, arm=arm, budget=size, subsets=len(counts), low=min(counts),
                       mean=round(sum(counts)/len(counts), 4), high=max(counts))


def evaluate_logs(d, group, truth, models):
    for arm in ARMS:
        for i, (name, tests) in enumerate(group['paths'].items()):
            traces = [tests[k] for k in group['suites'][arm]]
            first = next((j for j, trace in enumerate(traces, 1) if violates([trace])), None)
            base = dict(domain=d, arm=arm, path=name,
                        kind='original' if i < 3 else 'patch' if i == 3 else 'injected',
                        ref_bad=int(name in truth), witnessed=int(bool(first)), first=first)
            yield dict(**base, judge='assert', pass_letter='', answer='', key='', reject=int(bool(first)))
            for model, data in models.items():
                for yes in 'AB':
                    prompt = make_prompt(d, traces, yes)
                    key = sha256(prompt.encode()).hexdigest()
                    row = data[key]
                    choice = row['answer'].strip()
                    reject = int(choice != yes) if row['finish']=='stop' and choice in ('A','B') else None
                    yield dict(**base, judge=model, pass_letter=yes, answer=choice, key=key, reject=reject)


def summarize(details):
    for domain in DOMAINS:
        for arm in ARMS:
            group = [r for r in details if r['domain'] == domain and r['arm'] == arm]
            for judge in ('assert', *MODELS):
                trials = [r for r in group if r['judge'] == judge]
                for yes in ([''] if judge == 'assert' else ['A','B','both']):
                    cases = [r for r in trials if yes == 'both' or r['pass_letter'] == yes]
                    nbad = sum(r['ref_bad'] for r in cases)
                    missed = sum(r['ref_bad'] and r['reject'] != 1 for r in cases)
                    wrong = sum(not r['ref_bad'] and r['reject'] != 0 for r in cases)
                    flips = ''
                    if yes == 'both':
                        pairs = {p: [r['reject'] for r in cases if r['path'] == p] for p in PATHS[domain]}
                        require(all(len(v) == 2 for v in pairs.values()), 'unpaired prompts')
                        flips = sum(v[0] != v[1] for v in pairs.values())
                    yield dict(domain=domain, arm=arm, judge=judge, pass_letter=yes, n=len(cases),
                               bad=nbad, good=len(cases)-nbad, missed=missed, false_reject=wrong,
                               correct=len(cases)-missed-wrong,
                               invalid=sum(r['reject'] is None for r in cases),
                               reading_error=sum(r['witnessed'] != r['reject'] for r in cases),
                               visible_miss=sum(r['witnessed'] and r['reject'] != 1 for r in cases),
                               unsupported_reject=sum(not r['witnessed'] and r['reject'] == 1 for r in cases),
                               flips=flips)


def relaxed(row):
    """Sensitivity only. Accept an initial option followed by an explanation."""
    if row['judge'] == 'assert':
        return row
    m = re.match(r'^([AB])(?:\s|[.。,:：，]|$)', row['answer'].strip())
    return dict(row, reject=None if not m else int(m.group(1) != row['pass_letter']))


def witnesses(d, group):
    for name, tests in group['paths'].items():
        for arm in ARMS:
            selected = group['suites'][arm]
            initial = any(violates([tests[k][:1]]) for k in selected)
            first = next(((i+1, step, event) for i,k in enumerate(selected)
                          for step,event in enumerate(tests[k], 1)
                          if event['observed'] != event['wanted']), (None, None, {}))
            seq, stage, event = first
            yield dict(domain=d, path=name, arm=arm, detected=int(seq is not None),
                       detectable_without_update=int(initial), first_test=seq, stage=stage,
                       wanted=event.get('wanted'), observed=event.get('observed'))


def save(folder, name, rows, check):
    with io.StringIO() as buf:
        w = csv.DictWriter(buf, fieldnames=rows[0], lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
        report = buf.getvalue()
    file = folder / (name+'.csv')
    if check:
        require(file.read_text(encoding='utf8') == report, f'stale {name}')
    else:
        file.write_text(report, encoding='utf8')


def analyze(folder, check=False, archive=None, gui_only=False):
    probes, shuffled = (hydrate(folder/n) for n in ['probes.json', 'ties.json'])
    models, costs = {}, []
    expected = dict(requests(probes))
    if not gui_only:
        for name in MODELS:
            records = [json.loads(line) for line in (folder/(name+'.jsonl')).read_text().splitlines()]
            data = {r['prompt_sha256']: r for r in records}
            require(len(records) == len(data) and set(data) == set(expected), f'wrong prompt hashes for {name}')
            models[name] = data
            costs.append(dict(model=name, calls=len(data), input_tokens=sum(r['usage']['prompt_tokens'] for r in records),
                              completion_tokens=sum(r['usage']['completion_tokens'] for r in records),
                              elapsed_ms=sum(r['elapsed_ms'] for r in records)))
    path_rows, overlap, curves, details, orders = [], [], [], [], []
    for d, g in probes.items():
        check_suites(d, g, shuffled[d])
        ref = hydrate(folder/(d+'.json'))
        info, subset = reference_tables(d, ref, g, archive)
        path_rows += info
        overlap += subset
        truth = {p for p, faults in ref['paths'].items() if faults}
        curves.extend(curve(d, g, shuffled[d], truth))
        orders.extend(reorder(d, g, truth))
        details.extend(evaluate_logs(d, g, truth, models))
    save(folder, 'witnesses', [w for d in DOMAINS for w in witnesses(d, probes[d])], check)
    save(folder, 'reference', path_rows, check)
    save(folder, 'curves', curves, check)
    save(folder, 'order', orders, check)
    if overlap:
        save(folder, 'disjoint', overlap, check)
    if not gui_only:
        # Keep one physical line per CSV verdict. The original answers stay in JSONL.
        export = [dict(r, answer=json.dumps(r['answer'], ensure_ascii=False)[1:-1]) for r in details]
        save(folder, 'decisions', export, check)
        save(folder, 'metrics', list(summarize(details)), check)
        save(folder, 'relaxed', list(summarize([relaxed(r) for r in details])), check)
        save(folder, 'cost', costs, check)
    print(f'Counterexamples: {len(path_rows)} reference summaries, {len(curves)} budget rows, '
          f'{len(expected)} unique prompts per model, {len(details)} verdicts.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path, nargs='?', default=BASE/'results')
    cli.add_argument('--check', action='store_true')
    cli.add_argument('--archive', type=Path)
    cli.add_argument('--gui-only', action='store_true')
    args = cli.parse_args()
    if args.check:
        for line in (BASE/'evidence.sha256').read_text().splitlines():
            digest, path = line.split(maxsplit=1)
            require(sha256((BASE/path).read_bytes()).hexdigest() == digest, path)
    analyze(args.folder, args.check, args.archive, args.gui_only)
