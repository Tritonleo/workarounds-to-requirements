"""Protocol and lineage invariants, independent of which policy wins."""

import csv
from collections import Counter
import unittest
from unittest.mock import patch

from link import OUT
from admit import allowed, source
from core import normal, read
from predicates import inspect, model
from pairs import candidates, ordered, select, trim, MAX_EDITS, MAX_QUERIES
from sweep import blocked


class Conditions(unittest.TestCase):
    before = "def block(n):\n    return n > 0\n"
    record = dict(name="block", level=3, path="st.py", lines=[[2, 1]])

    def test_changed_numeric(self):
        after = "def block(n):\n    return n % 3 == 0\n"
        rows = inspect("st.py", self.before, after, [self.record])
        self.assertIn(3, model(rows)["mod3"][1])
        self.assertFalse(
            inspect("st.py", self.before, after, [dict(self.record, level=0, lines=[])])
        )

    def test_unmodified(self):
        self.assertFalse(inspect("st.py", self.before, self.before, [self.record]))

    def test_new_helper(self):
        after = "def block(n):\n    return helper(n)\ndef helper(n):\n    return n % 3 == 0\ndef unrelated(n):\n    return n % 3 == 1\n"
        rows = inspect("st.py", self.before, after, [self.record])
        self.assertTrue(rows)
        self.assertTrue(
            all(r["support"] == ["block", "helper"] and r["side"] == "B" for r in rows)
        )

    def test_lexical(self):
        rows = inspect("a.js", "", "if (indent >= 4) return false;", [self.record])
        self.assertIn(4, model(rows)["indent"][1])
        self.assertTrue(all(r["kind"] == "lexical" for r in rows))

    def test_single_slot(self):
        for x, y, axis in [
            ("foo***bar***baz\n", "foo****bar***baz\n", "mod3"),
            (
                "- Foo\n\n      bar\n\n      baz\n",
                "- Foo\n\n      bar\n\n\n      baz\n",
                "blank",
            ),
        ]:
            pool = {
                x[:i] + v + x[j:]
                for _, _, i, j, v in candidates(x, {axis: (100, (3,))})
            }
            self.assertIn(y, pool)
            self.assertNotIn(x, pool)

    def test_missing_partner(self):
        t = dict(
            anchor="target",
            targets=["target", "other"],
            pairs={("a", "b"): ((12,), "blank"), ("a", "c"): ((10,), "run")},
        )
        self.assertFalse(ordered(t, ["b", "c"], 0))
        self.assertEqual(
            select(t, None, ["a", "c"], 1, 0), ["target", "a", "other", "c"]
        )
        with patch("pairs.base.select", return_value=["fallback"]):
            self.assertEqual(select(t, None, ["a"], 1, 0), ["fallback"])

    def test_capacity(self):
        t = dict(pairs={(str(i), str(i + 1)): ((i,), "blank") for i in range(0, 40, 2)})
        pool = list(map(str, range(40)))
        with (
            patch("pairs.old.protected", return_value=["0", "1"]),
            patch("pairs.base.trim", return_value=pool[:24]),
            patch("pairs.last.ctx", return_value="k"),
        ):
            keep = trim(t, None, pool, 1, 0)
        self.assertEqual(len(set(keep)), 24)
        self.assertEqual(len(ordered(t, keep, 0)), 12)
        self.assertTrue({"0", "1", "38", "39"} <= set(keep))


def table(name):
    with (OUT / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.samples = list(source(OUT))

    def test_distinct(self):
        counts = Counter(part for _, part, *_ in self.samples)
        self.assertEqual(counts, {"dev": 6, "test": 3, "extra": 2})
        prior = blocked()
        used = set()
        for key, part, e, t, w, p in self.samples:
            self.assertNotEqual(t["text"], w["text"])
            if part == "dev":
                continue
            for name in ("b", "f"):
                self.assertNotIn(e[name][:8], prior)
                self.assertNotIn(e[name], used)
                used.add(e[name])

    def test_time_and_coverage(self):
        for key, part, e, t, w, p in self.samples:
            tr = allowed(OUT, key, part, e, p)
            self.assertLess(tr["end"], e["cutoff"])
            if part != "dev":
                self.assertTrue(any(z["level"] > 0 for z in tr["graph"]))
                self.assertNotIn(w["text"], {x for x, y, i in tr["entries"]})
            if tr["label"] == "relative":
                self.assertEqual(len(tr["entries"]), 1)
                self.assertGreater(len(tr["entries"][0][0]), 2500)

    def test_dual(self):
        panel = read(OUT / "panel.json")
        self.assertEqual(len(set(x["text"] for x in panel)), 18280)
        self.assertTrue(all(normal(x["alt"]) == normal(x["want"]) for x in panel))

    def test_budgets(self):
        for r in table("stages"):
            self.assertLessEqual(int(r["hit"]), int(r["kept"]))
            self.assertLessEqual(int(r["kept"]), int(r["generated"]))
            if r["method"] != "prior":
                self.assertLessEqual(int(r["queries"]), MAX_QUERIES)
                self.assertLessEqual(int(r["edits"]), MAX_EDITS)
        for r in table("primary") + table("seeds"):
            self.assertEqual(len(set(r["ids"].split())), 4)
            self.assertEqual(len(r["ids"].split()), 4)

    def test_parent_provenance(self):
        docs = {(r["chain"], r["id"]): r for r in table("inputs")}
        for r in table("pairs"):
            self.assertNotEqual(r["parent"], r["child"])
            self.assertEqual(docs[r["chain"], r["parent"]]["logged"], "1")
            if int(r["valid"]):
                self.assertEqual(r["pm"], "1111")
                self.assertEqual(r["cm"], "1001")


if __name__ == "__main__":
    unittest.main()
