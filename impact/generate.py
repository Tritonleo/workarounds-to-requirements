"""Generate from a single user requirement, small contracts and pre-period fixtures."""

import ast
from difflib import SequenceMatcher
from pathlib import Path
import re
import sys

from domain import rules, generate, caret, contract
from goals import P, M, S, HISTORY, TASKS, PICO, MINI, SEM, OPTIONS
from versions import ROOT, save, git
from policy import CAP

sys.path.insert(0, str(ROOT.parent / "preserve"))
from strategy import rank, relation


def authored(work, app):
    def lines(path):
        return git(
            work / app, "show", HISTORY[app] + ":test/" + path + ".js"
        ).splitlines()

    if app == P:
        for name, nos in PICO.items():
            src = lines(name)
            for n in nos:
                neg, x, q = re.fullmatch(
                    r"assert\((!?)(?:pm\.)?isMatch\('([^']*)', '([^']*)'\)\);",
                    src[n - 1].strip(),
                ).groups()
                yield n, q, x, not neg, name, n
    if app == M:
        src = lines("patterns")
        text = "\n".join(src)
        for i, (n, q, x, y) in enumerate(MINI, 1):
            line = src[n - 1]
            assert (
                repr(q) in line
                and repr(x) in text
                and (repr(x) in line.split("]")[0]) == y
            )
            yield i, q, x, y, "patterns", n
    if app == S:
        for name, n in SEM:
            path = "fixtures/range-" + name
            line = lines(path)[n - 1].strip()
            assert "includePrerelease: true" in line
            q, x = ast.literal_eval(line.split("{")[0] + "]")
            yield n, q, x, name == "include", path, n


def key(q, x):
    assert " :: " not in q + x
    return q + " :: " + x


def make(work):
    tasks = {}
    for c, (app, s, inputs, want, goal, picks) in TASKS.items():
        anchor = key(s, inputs[0])
        rows = {}
        targets = []

        def add(q, x, y, fail, kind, origin):
            k = key(q, x)
            if k in rows:
                assert rows[k]["want"] == y, (c, k)
                rows[k]["source"].append(origin)
                return k
            near = SequenceMatcher(None, anchor, k, autojunk=False).ratio()
            rule, score = relation(anchor, want, k, y)
            rows[k] = dict(
                spec=q,
                x=x,
                want=y,
                role="P",
                failed=fail,
                rules=rules(q),
                op=kind,
                score=score,
                near=near,
                rule=rule,
                family=q,
                source=[origin],
            )
            return k

        for i, x in enumerate(inputs):
            y, failed = (caret if app == S else contract)(s, x)
            assert y == want, (s, x)
            k = add(s, x, y, failed, "target", "target")
            rows[k].update(
                role="T",
                score=2 if i == 1 else 1,
                family="anchor" if not i else "other",
            )
            targets.append(k)
        for q, x, y, failed, kind in generate(s, inputs[0]):
            if key(q, x) not in targets:
                add(q, x, y, failed, kind, "synthetic")
        fixtures = {}
        for i, q, x, y, path, n in authored(work, app):
            if key(q, x) in targets:
                continue
            fixtures[i] = add(
                q, x, y, [] if y else ["fixture"], "example", f"{path}.js#L{n}"
            )
        hand = [anchor, *list(fixtures.values())[:3]]
        fixed = targets[:2] + [fixtures[i] for i in picks]
        background = list(dict.fromkeys(hand[1:] + fixed[2:]))
        order = rank({i: r for i, r in rows.items() if r["role"] == "P"})
        reps = {}
        for k in order:
            reps.setdefault(rows[k]["op"], k)
        # The old diversity-first cap after reserving the hand baselines.
        guards = list(dict.fromkeys(background + list(reps.values()) + order))[:CAP]
        assert len(guards) == CAP and set(background) <= set(guards)
        tasks[c] = dict(
            project=app,
            goal=goal,
            options=OPTIONS[app],
            rows=rows,
            anchor=anchor,
            targets=targets,
            guards=guards,
            hand=hand,
            fixed=fixed,
            ranked=order,
        )
    return tasks


if __name__ == "__main__":
    tasks = make(Path(sys.argv[1]))
    print(len(tasks), sum(len(t["rows"]) for t in tasks.values()))
    save(Path(sys.argv[2]) / "tasks.json", tasks)
