"""Boundary contracts, historical admissibility and equal-budget checks."""

import unittest
from shared import DATA, read, authors
from boundary import slots, cost, signature, probe, pools, truncate, select, old
from screening import changes, summarize
from capture import build, heldout, development
from measure import grade, subset, equal


class SemanticTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = list(heldout(DATA))
        key, e, t, w, _ = cls.items[0]
        raw = read(DATA / "test" / (key + ".json"))
        cls.task, cls.ref, cls.chosen = build(t, raw["ref"].__getitem__)

    def test_cost(self):
        for a, b, d in [
            ("", "abc", 3),
            ("ab", "bc", 2),
            ("\t", " ", 1),
            ("()", "()", 0),
            ("→", "", 1),
        ]:
            self.assertEqual(cost(a, b), d)
            self.assertEqual(cost(b, a), d)

    def test_signature_empty_and_literal(self):
        self.assertNotEqual(
            signature('<a href="">x</a>'), signature('<a href="/p">x</a>')
        )
        self.assertEqual(
            signature('<a href="/a">x</a>'), signature('<a href="/p">y</a>')
        )
        self.assertNotEqual(signature("<code> </code>"), signature("<code>x</code>"))

    def test_constant_oracle(self):
        self.assertFalse(list(probe(0, "[link]()\n", lambda x: "<p>z</p>", "a")))

    def test_slot_minima(self):
        for q in self.task["edges"]:
            s = self.task["roots"][q["seed"]]
            match = []
            for axis, i, j, values in slots(s):
                if (axis, i, j) != (q["axis"], q["start"], q["end"]):
                    continue
                for v in values:
                    x = s[:i] + v + s[j:]
                    if (
                        x != s
                        and x.strip()
                        and signature(self.ref[x]) == signature(self.ref[q["text"]])
                    ):
                        match.append(cost(s[i:j], v))
            self.assertEqual(q["cost"], min(match))

    def test_empty_address_in_development(self):
        k, e, t, w, p = next(x for x in development() if x[0] == "dev-30aa18c00")
        raw = read(DATA / "dev" / (k + ".json"))
        task, _, chosen = build(t, {**p["ref"], **raw["ref"]}.__getitem__)
        self.assertEqual(task["evidence"][w["text"]]["axis"], "address")
        self.assertIn(w["text"], chosen)
        self.assertNotIn(w["text"], p["selected"])

    def test_missing_is_not_a_failure(self):
        h = [dict(o="a", b="b", runtime="py38", omit=False)]
        vals = {
            "py38/a": dict(valid="3", passed="2"),
            "py38/b": dict(valid="1", passed="1"),
        }
        row = changes(h, vals, 2)[0]
        self.assertEqual((row["up"], row["down"]), ([0], []))

    def test_same_symptom_and_recovery_required(self):
        w = dict(text="w", want="<em>x</em>")
        raw = dict(
            data={
                "w": ["<em>x</em>", "x", "x", "<em>x</em>"],
                "p": ["<b>x</b>", "x", "x", "<b>x</b>"],
            },
            ref={"p": "<b>x</b>"},
        )
        self.assertEqual(grade(raw, w, "p", True)["same"], 0)
        raw["ref"]["p"] = w["want"]
        raw["data"]["p"] = raw["data"]["w"].copy()
        self.assertEqual(grade(raw, w, "p", True)["same"], 1)
        for v in ["x", None]:
            raw["data"]["p"][-1] = v
            self.assertEqual(grade(raw, w, "p", True)["same"], 0)

    def test_no_identical_development_chain(self):
        dev = list(development())
        revisions = {e[k] for _, e, *_ in dev for k in ("o", "b", "f0", "f")}
        seen = {x["text"] for _, _, t, w, _ in dev for x in (t, w)}
        used = set()
        for k, e, t, w, _ in self.items:
            self.assertFalse(revisions & {e[r] for r in ("o", "b", "f0", "f")})
            self.assertFalse({t["text"], w["text"]} & seen)
            self.assertFalse({e["b"], e["f"]} & used)
            used.update([e["b"], e["f"]])
            self.assertLess(e["i"], e["j"])
            self.assertNotEqual(t["text"], w["text"])
            log = read(DATA / (e["project"] + ".json"))
            for key in ("i", "j"):
                self.assertEqual(log["history"][e[key]]["runtime"], e["runtime"])
            self.assertIn(e, summarize(e["project"], log, authors())[0])

    def test_controlled_pools(self):
        t = self.task
        ps = pools(t)
        reserved = set(old.protected(t))
        for seed in range(4):
            m = equal(t, ps, seed)
            self.assertEqual(len(m), len(ps[0]))
            self.assertTrue(reserved | set(t["evidence"]) <= set(m))
            for pool in subset(t, ps, seed):
                self.assertTrue(reserved <= set(pool))
                self.assertEqual(len(set(pool)), len(pool))

    def test_budget(self):
        t = self.task
        cov = old.Coverage(t)
        for p in pools(t):
            for k in [0, 1]:
                keep = truncate(t, cov, p, k, 0)
                self.assertEqual(len(set(keep)), 24)
                for s in [0, 1]:
                    xs = select(t, cov, keep, s, 0)
                    self.assertEqual(xs[::2], t["targets"][:2])
                    self.assertEqual(len(set(xs)), 4)
                    self.assertLessEqual(set(xs[1::2]), set(keep))


if __name__ == "__main__":
    unittest.main()
