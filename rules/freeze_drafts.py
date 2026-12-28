"""Reapply the draft eligibility filter to local, public GitHub pull request refs."""

from pathlib import Path
import re
import sys
from core import APPS, DATA, git, seq, read, save
from scan_rules import EXCLUDE
from records import eligible


def screen(w, dest, a):
    repo = w / a
    bank = read(DATA / (a + "-bank.json"))
    his = seq(w, a)
    main = {s: i for i, s in enumerate(his)}
    hi = his[-1]
    z = int(git(repo, "log", "-1", "--format=%ct", hi))
    labels = (
        git(
            repo,
            "log",
            "--all",
            "--no-decorate",
            "--format=%H%x09%P%x09%at%x09%ct%x09%s",
            "--since=2022-07-15",
        )
        .decode()
        .splitlines()
    )
    d = {r.split("\t")[0]: r.split("\t", 4)[1:] for r in labels if "\t" in r}
    locs = (
        git(
            repo,
            "log",
            "--all",
            "--format=%H",
            "--since=2022-07-15",
            "--",
            *[
                p + "/*." + ("java" if a == "commonmark-java" else "py")
                for p in APPS[a][3]
            ],
            ":!*/plugins/*",
            ":!*/ext/*",
            ":!*/extensions/*",
            ":!*/directives/*",
            ":!*/cli/*",
            ":!*/renderers/markdown.py",
            ":!*/renderers/rst.py",
        )
        .decode()
        .splitlines()
    )
    hits = set(locs)
    out = []
    for line in (
        git(
            repo,
            "for-each-ref",
            "--format=%(refname:short) %(objectname)",
            "refs/screen/pr/",
        )
        .decode()
        .splitlines()
    ):
        pr, s = line.split()
        head = s
        seq0 = []
        if s in main or s not in d or int(d[s][2]) > z:
            continue
        while s in d and s not in main and len(seq0) < 45 and len(d[s][0].split()) == 1:
            seq0.append(s)
            s = d[s][0]
        if s not in main or len(seq0) >= 45:
            continue
        title = " ".join(d[x][-1] for x in seq0)
        if EXCLUDE.search(title) or re.search(
            r"backtrack|\bperf\b|performance|consumption|linear time|slowdown|exhaustion",
            title,
            re.I,
        ):
            continue
        changes = [x for x in seq0[::-1] if x in hits]
        if len(changes) < 2:
            continue
        cut = min(int(t) for x in seq0 for t in d[x][1:3])
        mode = a
        if a == "mistune" and b"self.markdown(text)" in git(
            repo, "show", s + ":tests/test_commonmark.py"
        ):
            mode = "mistune-core"
        e = dict(index=main[s] + 1, cutoff=cut, runtime=mode)
        if not any(eligible(r, e) for r in bank):
            continue
        out.append(
            dict(
                pr=int(pr.split("/")[-1]),
                base=s,
                head=head,
                **e,
                h=[dict(o=d[x][0], b=x, runtime=mode, omit=False) for x in changes],
            )
        )
    save(dest / (a + "-drafts.json"), out)
    print(a, len(out), sum(len(x["h"]) for x in out))


if __name__ == "__main__":
    work, folder = map(Path, sys.argv[1:3])
    folder.mkdir(exist_ok=True)
    for project in sys.argv[3:]:
        screen(work, folder, project)
