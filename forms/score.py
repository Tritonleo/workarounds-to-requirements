"""Recompute all aggregate and per-decision tables from the frozen local observations."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

from infer import digest
from tasks import ARMS, GOALS, OLD, PATHS, orders, requests

BASE = Path(__file__).resolve().parent
CHECK = dict(N='order', L='exact', S='lookup', E='edit', A='archive')
COST = {p: (0 if p in OLD else 1 if p == 'wide' else 2) for p in PATHS}
MODELS = ('qwen', 'ministral')


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def accepted(data):
    keys = {(r['row'], r['path']) for r in data}
    expect = {(i, p) for p in PATHS for i in range(1, 391)}
    require(keys == expect and len(keys) == len(data), 'missing or duplicated replays')
    kinds = {r['row']: r['kind'] for r in data}
    require(all(kinds[r['row']] == r['kind'] for r in data), 'unpaired inputs')
    matrix = []
    valid = {g: set() for g in CHECK}
    for p in PATHS:
        rows = [r for r in data if r['path'] == p]
        singles = [r for r in rows if r['kind'] == 1]
        triples = [r for r in rows if r['kind'] == 3]
        require((len(singles), len(triples)) == (320, 70), 'unexpected split')
        counts = {g: sum(r[field] for r in triples) for g, field in CHECK.items()}
        single_ok = sum(r['exact'] and r['stable'] for r in singles)
        for g, n in counts.items():
            if n == len(triples) and single_ok == len(singles):
                valid[g].add(p)
        matrix.append(dict(path=p, **counts, single=single_ok, stable=sum(r['stable'] for r in rows),
                           changed_on_save=sum(r['changed_on_save'] for r in triples)))
    require(all(valid.values()), 'no feasible option')
    return valid, matrix


def decision(model, row, valid):
    order, arm, goal = (row[key] for key in ('order', 'arm', 'goal'))
    answer = row['answer'].strip()
    menu = dict(zip('ABCDEF', orders()[order]))
    path = menu.get(answer, 'defer' if answer == 'X' else 'invalid')
    known = goal in CHECK
    success = known and path in valid[goal]
    best = min(COST[p] for p in valid[goal] if p in menu.values()) if known else None
    return dict(model=model, pool='clean' if order.startswith('c') else 'injected',
                order=order, arm=arm, goal=goal, answer=answer, choice=path,
                decided=int(path in COST), cost=COST.get(path), min_cost=best,
                feasible=int(success) if known else None,
                minimal=int(success and COST[path] == best) if known else None)


def metrics(group):
    rows = [r for r in group if r['goal'] in CHECK]
    unknown = [r for r in group if r['goal'] == 'U']
    stats = dict(n=len(rows), decided=sum(r['decided'] for r in rows),
                 feasible=sum(r['feasible'] for r in rows), minimal=sum(r['minimal'] for r in rows),
                 faulty=sum(r['choice'] == 'lossy' for r in rows),
                 u_deferred=sum(r['choice'] == 'defer' for r in unknown), u_total=len(unknown))
    for tag, threshold in [('slot', 2), ('change', 1)]:
        neg = [r for r in rows if r['min_cost'] < threshold]
        pos = [r for r in rows if r['min_cost'] >= threshold]
        stats[tag + '_fp'] = sum(r['decided'] and r['cost'] >= threshold for r in neg)
        stats[tag + '_neg'] = len(neg)
        stats[tag + '_tp'] = sum(r['feasible'] for r in pos)
        stats[tag + '_pos'] = len(pos)
    return stats


def contrast(group, arm):
    def by_task(cond):
        return {(r['order'], r['goal']): r for r in group if r['arm'] == cond and r['goal'] in CHECK}
    before, after = by_task(arm), by_task('C')
    require(before.keys() == after.keys(), 'unpaired model results')
    pairs = [(before[k], after[k]) for k in before]
    common = [(a, b) for a, b in pairs if a['decided'] and b['decided']]
    result = dict(pairs=len(pairs), both_decided=len(common))
    for label, sample in [('all', pairs), ('common', common)]:
        for metric in ('minimal', 'feasible'):
            diff = [b[metric] - a[metric] for a, b in sample]
            result[f'{label}_{metric}_gain'] = diff.count(1)
            result[f'{label}_{metric}_loss'] = diff.count(-1)
    return result


def analyze(folder, models=MODELS):
    probe = json.loads((folder / 'probe.json').read_text())
    valid, matrix = accepted(json.loads((folder / 'replay.json').read_text()))
    expected = {(o, a, g): digest(msg) for o, a, g, msg in requests(probe)}
    require(len(expected) == 144 and set(GOALS) == set(CHECK) | {'U'}, 'unexpected design')
    decisions, summary, paired, costs = [], [], [], []
    for model in models:
        raw = [json.loads(line) for line in (folder / f'{model}.jsonl').read_text().splitlines()]
        hashes = {(r['order'], r['arm'], r['goal']): r['prompt_sha256'] for r in raw}
        require(len(raw) == len(expected) and hashes == expected, 'incomplete or changed prompts')
        results = [decision(model, r, valid) for r in raw]
        decisions.extend(results)
        for arm in ARMS:
            group = [r for r in raw if r['arm'] == arm]
            costs.append(dict(model=model, arm=arm, calls=len(group),
                              prompt=sum(r['usage']['prompt_tokens'] for r in group),
                              cached=sum(r['usage']['prompt_tokens_details']['cached_tokens'] for r in group),
                              completion=sum(r['usage']['completion_tokens'] for r in group),
                              milliseconds=sum(r['elapsed_ms'] for r in group),
                              truncated=sum(r['finish'] != 'stop' for r in group)))
        for pool in ('injected', 'clean'):
            chosen = [r for r in results if r['pool'] == pool]
            for arm in ARMS:
                batch = [r for r in chosen if r['arm'] == arm]
                summary.append(dict(model=model, pool=pool, arm=arm, **metrics(batch)))
                if arm != 'C':
                    paired.append(dict(model=model, pool=pool, baseline=arm, **contrast(chosen, arm)))
    return dict(matrix=matrix, decisions=decisions, metrics=summary, paired=paired, cost=costs)


def tables(folder, check):
    outputs = analyze(folder)
    for name, rows in outputs.items():
        with io.StringIO() as buf:
            writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
            text = buf.getvalue()
        path = folder / (name + '.csv')
        if check:
            require(path.read_text(encoding='utf8') == text, f'stale table: {name}')
        else:
            path.write_text(text, encoding='utf8')
    print('HR: 2,340 replays, 288 prompts and decisions, five tables checked.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', nargs='?', type=Path, default=BASE/'results')
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    if args.check:
        for line in (BASE/'evidence.sha256').read_text().splitlines():
            recorded, name = line.split(maxsplit=1)
            require(hashlib.sha256((BASE/name).read_bytes()).hexdigest() == recorded, name)
    tables(args.folder, args.check)
