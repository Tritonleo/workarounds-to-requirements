"""Offline checks for the decision boundary and counterfactual comparisons."""

import unittest
from builds import DATA, REPOS
from common import normal, symptoms
from evaluate import score
from replay import read, tasks, key, primary
from screen import chains, identify
from strategy_combo import Coverage, make, pool, baseline, protected
from strategy import rank


class CounterfactualTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture, cls.events, cls.reps = tasks(DATA)
        cls.event = next(e for e in cls.reps if e["project"] == "showdown")
        cls.raw = read(DATA, "runs-showdown")[key(cls.event)]
        t = cls.fixture[cls.event["t"]]
        cls.task = make(t["text"], t["section"], cls.raw["ref"].__getitem__)

    def test_independent_chain(self):
        used = set()
        for e in self.reps:
            self.assertNotEqual(e["t"], e["w"])
            self.assertFalse(used & {e["b"], e["f"]})
            used.update([e["b"], e["f"]])
            self.assertLess(e["i"], e["j"])
        self.assertLessEqual(len(chains(self.events, True)), len(self.reps))
        self.assertEqual(len({x["text"] for x in self.fixture}), len(self.fixture))

    def test_independent_denominator(self):
        log = {
            "history": [
                dict(o="x", b="y", up=[0], down=[1]),
                dict(o="y", b="z", up=[2], down=[]),
            ]
        }
        self.assertEqual([], identify("new", log, self.fixture))
        log["history"][1]["up"].append(1)
        self.assertEqual(identify("new", log, self.fixture)[0]["w"], 1)

    def test_more_edits(self):
        t = self.task
        self.assertLess(set(pool(t, 0)), set(pool(t, 1)))
        self.assertTrue(
            all("+" in t["rows"][x]["op"] for x in set(pool(t, 1)) - set(pool(t, 0)))
        )
        for a in t["sensitive"]:
            self.assertTrue(
                any(
                    r["stage"] <= 1
                    and r["failed"] == [a]
                    and r["want"] != t["rows"][t["anchor"]]["want"]
                    for r in t["rows"].values()
                )
            )

    def test_old_cap(self):
        t = self.task
        ps = pool(t, 0)
        order = rank({x: t["rows"][x] for x in ps})
        reps = {}
        for x in order:
            reps.setdefault(t["rows"][x]["op"], x)
        old = list(dict.fromkeys(protected(t) + list(reps.values()) + order))[:24]
        self.assertEqual(old, Coverage(t).truncate(t, ps, 0, 0))

    def test_cap_and_budget(self):
        t = self.task
        cov = Coverage(t)
        for g in [0, 1]:
            for k in [0, 1]:
                guards = cov.truncate(t, pool(t, g), k, 0)
                self.assertEqual(24, len(set(guards)))
                self.assertTrue(set(protected(t)) <= set(guards))
                paths = [
                    baseline(t, guards, m, 0) for m in ("H", "I", "C", "C+", "LG")
                ] + [cov.select(t, guards, 0)]
                for path in paths:
                    self.assertEqual(4, len(set(path)))
                    self.assertEqual(t["anchor"], path[0])
                    self.assertTrue(set(path) <= set(guards + t["targets"]))
                self.assertEqual(paths[-2][2], paths[-1][2])

    def test_recovery_is_required(self):
        raw = self.raw
        t = self.task
        w = self.fixture[self.event["w"]]
        flags = score(t, raw, w)
        self.assertTrue(flags[w["text"]]["exact"])
        altered = dict(raw, data=dict(raw["data"]))
        x = next(x for x, f in flags.items() if f["same"] and not f["exact"])
        a, b, c, d = raw["data"][x]
        altered["data"][x] = [a, b, c, b]
        self.assertFalse(score(t, altered, w)[x]["same"])
        self.assertEqual(raw["selected"], primary(t))

    def test_signs(self):
        self.assertEqual(normal("<p>x</p>"), normal("<p> x </p>"))
        self.assertEqual(["+em"], symptoms("<p>foo</p>", "<p><em>foo</em></p>"))
        self.assertEqual(["-em"], symptoms("<p><em>foo</em></p>", "<p>foo</p>"))
        self.assertNotEqual(normal("<code>x </code>"), normal("<code>x</code>"))

    def test_tag_sources(self):
        root = DATA / "releases"
        for a in REPOS:
            if a == "gomarkdown":
                continue
            logs = read(root, a)
            self.assertEqual(set(logs["labels"]), set(logs["passed"]))
            raw = read(root, "runs-" + a)
            links = read(root, "links-" + a)
            self.assertEqual(set(raw), set(links))
            src = {e["b"]: e for e in read(DATA, a)["history"]}
            for code, d in raw.items():
                e = d["event"]
                for side, sign, which in [
                    ("loss", "down", "w"),
                    ("restored", "up", "w"),
                    ("target", "up", "t"),
                ]:
                    for sha in links[code][side]:
                        self.assertIn(e[which], src[sha][sign])


if __name__ == "__main__":
    unittest.main()
