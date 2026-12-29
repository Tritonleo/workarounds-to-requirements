"""Integrity, information boundaries, requirement labels and attribution checks."""

from collections import Counter
from pathlib import Path
import unittest
from unittest.mock import patch
from domain import contract, caret
from evaluate import eligible, stage, sample, classify
from policy import priorities, CAP
from screen import EXECUTABLE_FIXTURE_COMMITS, M, S, git, verified_fixture_commit
from selectors_four import METHODS, Trial, visible
from versions import load


class Impact(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = load("tasks")
        cls.obs = load("observations")
        cls.hist = load("external")

    def test_independent_units(self):
        self.assertEqual(len({h["shas"][1] for h in self.hist.values()}), 9)
        self.assertEqual(sum(h["group"] == "same" for h in self.hist.values()), 5)
        for c, h in self.hist.items():
            t = self.tasks[c]
            self.assertTrue(h["shas"][1].startswith(c))
            self.assertGreater(h["steps"], 0)
            self.assertEqual(
                h["w"],
                [
                    h["witness"][2],
                    not h["witness"][2],
                    not h["witness"][2],
                    h["witness"][2],
                ],
            )
            self.assertEqual(self.obs[c][t["anchor"]], h["t"])
            self.assertNotEqual(h["target"][:2], h["witness"][:2])

    def test_executable_fixture_pins(self):
        for app in (M, S):
            expected = EXECUTABLE_FIXTURE_COMMITS[app]
            self.assertRegex(expected, r"^[0-9a-f]{40}$")
            with patch("screen.git", return_value=expected) as read:
                self.assertEqual(verified_fixture_commit(app), expected)
                read.assert_called_once_with(
                    app, "rev-parse", "--verify", expected + "^{commit}"
                )

    def test_git_ignores_replacement_objects(self):
        with patch("screen.work", Path("/work"), create=True):
            with patch("screen.read_git") as read:
                git(M, "show", "fixture:test/patterns.js")
                read.assert_called_once_with(
                    Path("/work/minimatch"),
                    "--no-replace-objects",
                    "show",
                    "fixture:test/patterns.js",
                )

    def test_executable_fixture_pin_rejection(self):
        with patch.dict(EXECUTABLE_FIXTURE_COMMITS, {M: "7ed71cd"}):
            with patch("screen.git") as read:
                with self.assertRaises(ValueError):
                    verified_fixture_commit(M)
                read.assert_not_called()
        with patch("screen.git", return_value="0" * 40):
            with self.assertRaises(RuntimeError):
                verified_fixture_commit(S)

    def test_direction_and_recovery(self):
        h = self.hist["044c54c"]
        p = dict(want=False, role="P")
        self.assertTrue(eligible(p, [False, True, True, False], h))
        for obs in [
            [True, False, False, True],
            [False, True, True, True],
            [False, True, False, False],
        ]:
            self.assertFalse(eligible(p, obs, h))
        self.assertFalse(eligible(dict(p, role="T"), h["w"], h))
        self.assertFalse(eligible(dict(p, want=True), h["w"], h))

    def test_contracts(self):
        self.assertEqual(caret("^0.3.5", "0.3.5-rc1"), (False, ["floor"]))
        self.assertEqual(caret("^0.3.5", "0.4.0-beta"), (False, ["ceiling"]))
        self.assertTrue(caret("^1.0.1", "1.1.0-alpha")[0])
        self.assertFalse(contract("/!(*.cc).tex", "/a.cc.tex")[0])
        self.assertTrue(contract("/!(*.cc).tex", "/a.ccx.tex")[0])
        self.assertFalse(contract("/!(*.cc).@(tex|other)", "/a.cc.tex")[0])

    def test_resampling_and_author_controls(self):
        for t in self.tasks.values():
            required = set(t["hand"][1:] + t["fixed"][2:])
            self.assertTrue(required <= set(t["guards"]))
            self.assertTrue(
                all(any("#L" in s for s in t["rows"][k]["source"]) for k in required)
            )
            for seed in range(5):
                kept = sample(t, seed)["guards"]
                self.assertEqual(len(set(kept)), CAP)
                self.assertTrue(required <= set(kept) <= set(t["ranked"]))

    def test_callbacks_and_budget(self):
        for t in self.tasks.values():
            inputs = visible(t)
            self.assertEqual(len(inputs["rows"]), CAP + 3)
            self.assertFalse(
                set(inputs) & {"shas", "witness", "project", "ranked", "group"}
            )
            plan = Trial(inputs)
            for a in METHODS:
                prev = []
                for b in range(1, 5):
                    seen = []

                    def read(k):
                        self.assertIn(k, inputs["rows"])
                        self.assertNotIn(k, seen)
                        seen.append(k)
                        return "+x=-"[len(seen) - 1]

                    trace = plan.run(a, read, budget=b)
                    self.assertEqual(seen, list(trace))
                    self.assertEqual(seen[:-1], prev)
                    self.assertEqual(b, len(seen))
                    self.assertEqual(seen[0], t["anchor"])
                    prev = seen

    def test_local_then_global(self):
        for t in self.tasks.values():
            tr = Trial(visible(t))
            local, broad = priorities(tr.rows, tr.anchor)
            a, l, b, g = tr.run("LG", lambda k: "=")
            self.assertEqual([a, b], t["targets"][:2])
            self.assertEqual(local[l], max(local.values()))
            self.assertEqual(broad[g], max(v for i, v in broad.items() if i != l))
            self.assertEqual([a, l, b, g], list(tr.run("LG", lambda k: "-")))

    def test_stage_accounting(self):
        self.assertEqual(stage([], [], 0), "generation")
        self.assertEqual(stage([1], [], 0), "truncation")
        self.assertEqual(stage([1], [1], 0), "selection")
        self.assertEqual(stage([1], [1], 2), "hit")
        reasons = Counter()
        for c, t in self.tasks.items():
            signs, hits, _, _ = classify(t, self.hist[c], self.obs[c])
            selected = Trial(visible(t)).run("LG", signs.__getitem__)
            reasons[
                stage(hits, hits.intersection(t["guards"]), hits.intersection(selected))
            ] += 1
        self.assertEqual(reasons, dict(generation=2, truncation=5, hit=2))


if __name__ == "__main__":
    unittest.main()
