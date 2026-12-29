"""Structural and leakage checks, including known-positive support controls."""

import csv
import unittest
from pathlib import Path
from paths_scope import OUT, PREV
from core import read, normal
from evidence_scope import cases, allowed
from execute import data
from discovery import used, documents
from policy_scope import contract, METHODS
from structure import diagnose, chapters, generate, retrieve, joints


def table(f):
    with (OUT / (f + ".csv")).open() as src:
        return list(csv.DictReader(src))


def profile():
    return dict(weights={"list": 5}, implicit=[], conditions=[], edits=[])


class Scope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = list(cases(OUT))

    def test_positive_support(self):
        # Top two interactions are list+indent and list+empty.
        d = diagnose("1. x", profile(), ["1. x\n-\n    y\n", "1. b\n>\n\n    c\n"])
        self.assertTrue(d["sufficient"])

    def test_insufficient(self):
        self.assertFalse(
            diagnose("1. x", profile(), ["1. x\n-\n    y\n"])["sufficient"]
        )

    def test_distance(self):
        self.assertNotIn(("list", "indent"), joints("- x\nx\nx\nx\n    z"))

    def test_chapter(self):
        d = diagnose("1. x", profile(), [])
        xs = retrieve(set(), 301, d, 1)
        self.assertTrue(
            len(xs) == len(set(xs)) == 24 and all(chapters()[x] != 301 for x in xs)
        )

    def test_composition_provenance(self):
        d = diagnose("1. x", profile(), [])
        xs = generate(["A\n"], [], set(), d, 1)
        self.assertEqual(len(xs), 128)
        self.assertTrue(all("+" in op and x == "A\n" for x, op in xs.values()))

    def test_no_overlap(self):
        blocked = used()
        for k, part, e, *_ in self.items:
            if part == "dev":
                continue
            pair = {e[q][:8] for q in ("b", "f")}
            self.assertFalse(blocked & pair)
            blocked.update(pair)

    def test_time(self):
        for k, part, e, t, w, p in self.items:
            tr = allowed(OUT, k, part, e, p)
            self.assertLess(tr["end"], e["cutoff"])
            if tr["label"] != "missing":
                self.assertTrue(
                    tr["entries"] and any(r["level"] > 0 for r in tr["graph"])
                )

    def test_contract(self):
        for k, part, e, t, w, p in self.items:
            tr = allowed(OUT, k, part, e, p)
            a = contract(t, tr)
            self.assertEqual(
                set(a["tr"]), {"weights", "conditions", "implicit", "entries", "edits"}
            )
            self.assertEqual(set(a["t"]), {"section", "text"})
            self.assertEqual(
                a, contract(dict(t, id="removed", want="changed"), dict(tr, witness=w))
            )

    def test_dual(self):
        original = dict((x, i) for i, x in documents())
        for r in read(OUT / "panel.json"):
            self.assertIn(r["text"], original)
            self.assertEqual(normal(r["want"]), normal(r["alt"]))

    def test_dev(self):
        for k, part, e, t, w, p in self.items:
            if part == "dev":
                self.assertEqual(
                    data(OUT, k)["selected"]["prior"],
                    data(PREV / "results", k)["selected"]["1111"],
                )

    def test_crossed(self):
        for k, part, e, t, w, p in self.items:
            path = Path(OUT / "observations" / (k + ".json.gz"))
            if allowed(OUT, k, part, e, p)["label"] == "missing":
                self.assertFalse(path.exists())
                continue
            rows = [r for r in table("stages") if r["chain"] == k]
            self.assertEqual(sorted(r["method"] for r in rows), METHODS)
            self.assertTrue(
                all(
                    int(r["edited"]) <= 128 and int(r["extra_queries"]) <= 1024
                    for r in rows
                )
            )

    def test_budget(self):
        for r in table("primary") + table("trials"):
            self.assertEqual(len(set(r["ids"].split())), 4)
            self.assertTrue(r["match"].startswith("0111 "))


if __name__ == "__main__":
    unittest.main()
