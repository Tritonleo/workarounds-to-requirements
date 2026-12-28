"""Isolated PR branches. Do not pair versions across branches or with mainline."""

from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
import sys
from core import read, save, git, normal, seq
import scan_rules as scan


def replay(work, out, apps):
    panel = read(out / "panel.json")
    scan.WORK = work
    scan.DOCS = [r["text"] for r in panel]
    scan.GOLD = [normal(r["want"]) for r in panel]
    for a in apps:
        scan.APP = a
        drafts = read(out / (a + "-drafts.json"))
        if not drafts:
            continue
        anc = seq(work, a)
        keys = []
        for pr in drafts:
            assert anc[pr["index"] - 1] == pr["base"]
            assert (
                min(
                    int(t)
                    for t in git(
                        work / a,
                        "log",
                        "--format=%at %ct",
                        pr["base"] + ".." + pr["head"],
                    ).split()
                )
                == pr["cutoff"]
            )
            for x in pr["h"]:
                assert (
                    git(work / a, "rev-parse", x["b"] + "^1").decode().strip() == x["o"]
                )
            keys.extend(scan.snapshots(pr["h"]))
        cached = read(out / (a + "-log.json"))["values"]
        need = [k for k in dict.fromkeys(keys) if "/".join(k) not in cached]
        print(a, len(drafts), len(need), flush=True)
        with ProcessPoolExecutor(3, mp_context=mp.get_context("fork")) as pool:
            more = {
                "/".join(k): v
                for k, v in zip(need, pool.map(scan.observe, need), strict=True)
            }
        save(out / (a + "-branch.json"), more)


if __name__ == "__main__":
    replay(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3:])
