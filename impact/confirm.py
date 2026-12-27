"""Confirm the externally nominated cases before measuring candidate pools."""

from pathlib import Path
import sys
import tempfile
from goals import HISTORY, OPTIONS, PROJECTS, TASKS
from external import CASES
from versions import build, git, invoke, save


def confirm(work, out):
    out.mkdir(exist_ok=True, parents=True)
    results = {}

    def cite(source, s, x):
        if not source:
            return None
        app, rev, path, line = source
        sha = git(work / app, "rev-parse", rev)
        text = git(work / app, "show", sha + ":" + path).splitlines()[line - 1].strip()
        assert repr(s) in text and repr(x) in text, (sha, text, s, x)
        return dict(project=app, sha=sha, path=path, line=line, text=text)

    with tempfile.TemporaryDirectory(dir=work) as directory:
        for c, (f, w, y, b, ref, goal_ref, group) in CASES.items():
            app, s, inputs, want, title, _ = TASKS[c]
            t = inputs[0]
            repo = work / app
            chain = git(repo, "rev-list", "--first-parent", f).splitlines()
            shas = [git(repo, "rev-parse", k) for k in (c + "^1", c, f + "^1", f)]
            assert chain[:2] == [shas[3], shas[2]] and chain.index(shas[1]) > 0
            assert chain.index(shas[0]) <= chain.index(HISTORY[app])
            queries = [[s, t, OPTIONS[app]], [w, y, OPTIONS[app]]]
            obs = [
                invoke(build(work, Path(directory), app, k), app, queries) for k in shas
            ]
            targets, probes = map(list, zip(*obs))
            print(c, group, targets, probes)
            assert probes == [b, not b, not b, b] and targets[:2] == [not want, want]
            results[c] = dict(
                project=app,
                repo=PROJECTS[app],
                group=group,
                shas=shas,
                dates=[git(repo, "log", "-1", "--format=%cs", k) for k in shas],
                steps=chain.index(shas[1]),
                target=[s, t, want],
                witness=[w, y, b],
                t=targets,
                w=probes,
                source=cite(ref, w, y),
                goal_source=cite(goal_ref, s, t),
            )
    save(out / "external.json", results)


if __name__ == "__main__":
    confirm(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
