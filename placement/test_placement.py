"""Temporal, source and policy contracts."""

import unittest
from bridge_local import OUT
from core import normal, read, authors
from mapping import implicit, positions
from cohort import allowed, cases
from challenge import skip, windows, GROUPS
from execute import data
from allocate import decision, cut
import csv
from unittest.mock import patch


def table(name):
    with (OUT / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


class Local(unittest.TestCase):
    before = "def quote(s):\n    return s\n"
    after = "def quote(s):\n    return s.rstrip('> ')\n"
    rec = dict(name="quote", path="doc.py", level=2)

    def test_implicit_boundaries(self):
        o = implicit("doc.py", self.before, self.after, [self.rec])
        self.assertEqual([(z["op"], z["arg"]) for z in o], [("rstrip", "> ")])
        self.assertFalse(implicit("doc.py", self.after, self.after, [self.rec]))

    def test_must_have_support(self):
        self.assertFalse(
            implicit("doc.py", self.before, self.after, [dict(self.rec, level=0)])
        )
        self.assertFalse(implicit("other.py", self.before, self.after, [self.rec]))

    def test_position_is_not_edit(self):
        x = "hello\nabc>\n"
        o = implicit("doc.py", self.before, self.after, [self.rec])
        z = next(q for q in positions(x, o, {}) if q[1] == "edge")
        _, _, a, b, i, j, v, _ = z
        self.assertEqual(x[a:b], ">")
        self.assertEqual(x[:i] + v + x[j:], "hello\n> abc>\n")
        self.assertNotEqual(i, a)

    def test_new_helper(self):
        y = "def quote(s):\n    return trim(s)\ndef trim(s):\n    return s.lstrip('*')\ndef other(t):\n    return t.strip()\n"
        ops = implicit("doc.py", self.before, y, [self.rec])
        self.assertEqual([o["via"] for o in ops], [["quote", "trim"]])

    def test_gate_and_abstain(self):
        t = dict(
            anchor="a",
            targets=["a", "b"],
            pairs={("x", "y"): ((99,), "edge")},
            probes={"y": dict(loc=[1, 2], strength=75, alternatives=2, mode="flip")},
            single=dict(x=3, y=2, z=1),
        )
        with patch("allocate.last.ctx", return_value="same"):

            def choose():
                return decision(t, None, ["x", "y", "z"], "auto", 0)

            self.assertEqual(choose(), (["a", "x", "b", "y"], "pair"))
            for k, v in [("strength", 74), ("alternatives", 3), ("mode", "same")]:
                with patch.dict(t["probes"]["y"], {k: v}):
                    self.assertEqual(choose(), (["a", "x", "b", "z"], "separate"))
            self.assertEqual(decision(t, None, ["x", "z"], "auto", 0)[1], "separate")

    def test_reserved(self):
        xs = list(map(str, range(30)))
        t = dict(pairs={}, probes={}, single={x: int(x) for x in xs})
        with (
            patch("allocate.old.protected", return_value=["0", "1"]),
            patch("allocate.pairs.trim", return_value=xs[:24]),
            patch("allocate.last.ctx", return_value="same"),
        ):
            cap = cut(t, None, xs, 1, 0)
            self.assertTrue({"0", "1", "29"} <= set(cap))
            self.assertEqual(len(set(cap)), 24)


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.samples = list(cases(OUT))

    def test_disjoint(self):
        prohibited = skip()
        seen = set()
        self.assertEqual(sum(r[1] == "dev" for r in self.samples), 5)
        for k, part, e, t, w, p in self.samples:
            self.assertNotEqual(t["text"], w["text"])
            if part == "dev":
                continue
            for j in ["b", "f"]:
                self.assertNotIn(e[j][:8], prohibited)
                self.assertNotIn(e[j], seen)
                seen.add(e[j])

    def test_cutoff(self):
        for k, part, e, t, w, p in self.samples:
            tr = allowed(OUT, k, part, e, p)
            self.assertLess(tr["end"], e["cutoff"])
            self.assertTrue(any(x["level"] > 0 for x in tr["graph"]))
            if tr["label"] == "relative":
                self.assertEqual(len(tr["entries"]), 1)
            with self.assertRaises(AssertionError):
                allowed(OUT, k, part, dict(e, cutoff=p["end"]), p)

    def test_panel(self):
        f = read(OUT / "panel.json")
        self.assertEqual(len(f), 12452)
        self.assertEqual(
            len({v["text"] for v in f} & {v["text"] for v in authors()}), 569
        )
        f += read(OUT / "supplement.json")
        self.assertEqual(len({v["text"] for v in f}), 22585)
        self.assertTrue(all(normal(x["want"]) == normal(x["alt"]) for x in f))
        self.assertTrue(
            all(x["b"][:8] not in skip() for g in GROUPS for x in windows(g))
        )

    def test_decisions(self):
        for r in table("primary") + table("trials"):
            self.assertEqual(len(r["ids"].split()), 4)
            self.assertEqual(len(set(r["ids"].split())), 4)
            self.assertTrue(r["match"].startswith("01"))
        for r in table("stages"):
            self.assertLessEqual(int(r["queries"]), 1024)
            self.assertLessEqual(int(r["edits"]), 128)
            self.assertLessEqual(int(r["hit"]), int(r["kept"]))
            self.assertLessEqual(int(r["kept"]), int(r["generated"]))

    def test_position_source(self):
        records = {(r["chain"], r["id"]): r for r in table("inputs")}
        for r in table("positions"):
            self.assertEqual(records[r["chain"], r["parent"]]["history"], "1")
            self.assertNotEqual(r["parent"], r["child"])
            if r["operation"]:
                self.assertTrue(r["source_line"] and r["span_start"])

    def test_choices(self):
        for k, part, e, t, w, p in self.samples:
            v = data(OUT, k)
            self.assertEqual(v["selected"]["prior"], v["selected"]["0000"])
            self.assertEqual(v["selected"]["paired"], v["selected"]["1110"])
            which = "paired" if v["modes"]["1111"] == "pair" else "separate"
            self.assertEqual(v["selected"][which], v["selected"]["1111"])


if __name__ == "__main__":
    unittest.main()
