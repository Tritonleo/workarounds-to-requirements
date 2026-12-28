"""Guardrails for the temporal split, inherited policies and evaluation."""

import csv
import unittest
from bridge import DATA, read
from ledger import latest
from runstudy import panels, plan, primary
from history_policy import old, pools, prev, ctx
from measure import grade


class PassTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = next(panels(DATA))[1]
        key, _, _, target, _, p = cls.items[0]
        cls.raw = read(DATA / "runs" / (key + ".json"))
        cls.t, _ = plan(target, p, cls.raw["ref"].__getitem__)
        cls.cap, cls.choices = primary(cls.t)

    def test_time_boundary(self):
        event = dict(index=4, cutoff=11, runtime="x")
        ok = dict(index=2, published=10, mode="x", hits={"2": 1})
        for change in [
            dict(index=4),
            dict(index=7),
            dict(published=11),
            dict(published=12),
            dict(mode="y"),
            dict(hits={}),
        ]:
            self.assertIsNone(latest([dict(ok, **change)], event))
            self.assertEqual(latest([ok, dict(ok, **change)], event), ok)

    def test_latest_snapshot(self):
        e = dict(index=10, cutoff=11, runtime="x")
        a = dict(index=1, published=3, mode="x", hits={"1": 1})
        b = dict(a, index=6, published=7, hits={"2": 2})
        self.assertEqual(latest([a, b], e), b)

    def test_mainline_and_branch(self):
        with (DATA / "upstream.csv").open() as f:
            records = list(csv.DictReader(f))
        for key, _, e, target, w, p in self.items:
            rows = [v for v in records if v["chain"] == key and v["role"] == "witness"]
            self.assertEqual([r["point"] for r in rows], ["prior", "f0", "f"])
            self.assertLess(p["published"], int(rows[0]["first_authored_or_committed"]))
            self.assertEqual([r["commit"] for r in rows], [p["sha"], e["f0"], e["f"]])
            self.assertEqual(rows[0]["status"] == "True", str(e["w"]) in p["hits"])
            self.assertEqual(rows[1]["status"], "fail")
            self.assertIn(rows[2]["status"], ["strict", "loose"])
            self.assertEqual(rows[2]["stats_last_update"], e["f"])

    def test_guards(self):
        for k, vals in self.cap.items():
            self.assertEqual(len(set(vals)), 24)
            self.assertLessEqual(set(vals), set(pools(self.t)[k[0]]))
            self.assertLessEqual(set(old.protected(self.t)), set(vals))
        for xs in self.choices.values():
            self.assertEqual(len(xs), 4)
            self.assertEqual(len(set(xs)), 4)
            self.assertEqual(xs[0], self.t["anchor"])

    def test_no_inherited_pass(self):
        novel = self.t["probes"].keys() - self.t["history"].keys()
        self.assertTrue(novel)
        self.assertFalse(set(self.t["targets"]) & self.t["history"].keys())
        self.assertFalse(set(self.choices["111"]) & novel)

    def test_cross(self):
        g = self.choices["111"][1::2]
        self.assertTrue(set(g) <= self.t["history"].keys())
        self.assertNotEqual(ctx(self.t, g[0]), ctx(self.t, g[1]))

    def test_unchanged_legacy(self):
        _, _, _, target, _, _ = self.items[0]
        t = prev.construct(
            target["text"], target["section"], self.raw["ref"].__getitem__
        )
        cov = old.Coverage(t)
        keep = prev.truncate(t, cov, prev.pools(t)[1], 1, 0)
        self.assertEqual(self.cap[0, 0], keep)
        self.assertEqual(prev.select(t, cov, keep, 1, 0), self.choices["000"])

    def test_cold_start(self):
        t, _ = plan(self.items[0][3], None, self.raw["ref"].__getitem__)
        self.assertEqual(*pools(t))
        _, xs = primary(t)
        self.assertEqual(xs["111"], xs["000"])

    def test_missing_does_not_score(self):
        w = self.items[0][4]
        x = w["text"]
        sample = {"data": {x: self.raw["data"][x][:]}, "ref": {x: w["want"]}}
        self.assertEqual(grade(sample, w, x, True)["same"], 1)
        self.assertEqual(grade(sample, w, x, False)["same"], 0)
        sample["data"][x][2] = None
        self.assertEqual(grade(sample, w, x, True)["same"], 0)

    def test_raw_unavailable(self):
        _, _, _, target, _, p = self.items[0]
        allowed = {"ref": self.raw["ref"]}
        t, _ = plan(target, p, allowed["ref"].__getitem__)
        self.assertEqual(primary(t)[1], self.raw["selected"])


if __name__ == "__main__":
    unittest.main()
