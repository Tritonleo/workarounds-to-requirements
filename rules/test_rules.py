"""Boundary and temporal tests independent of the running software."""

from unittest import TestCase, main
from core import DATA, APPS, read
from dependence import extract, weights
from records import eligible
from sample import bank, classify, evidence, sample
from route import risk, crosses, traits
from evaluate_rules import paths


class Tests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = list(sample(DATA, APPS))
        cls.key, cls.change, cls.r = next(
            x for x in cls.cases if x[1]["project"] == "mistune"
        )
        cls.tr = read(paths(DATA, cls.key)[0])

    def test_upload_gate(self):
        self.assertTrue(eligible(self.r, self.change))
        for override in (
            dict(ci_passed=False),
            dict(uploads=[]),
            dict(sessions=self.r["sessions"] + 1),
            dict(passed={}),
            dict(mode="other"),
            dict(index=self.change["index"]),
        ):
            self.assertFalse(eligible(self.r | override, self.change))
        self.assertFalse(eligible(self.r, self.change | dict(cutoff=self.r["end"])))

    def test_missing_or_late_upload(self):
        for v in [
            dict(state="pending"),
            dict(updated=None),
            dict(updated="2030-01-01T00:00:00+00:00"),
        ]:
            u = [self.r["uploads"][0] | v, *self.r["uploads"][1:]]
            self.assertFalse(eligible(dict(self.r, uploads=u), self.change))

    def test_coverage_summary_is_not_an_executed_line(self):
        k, c, r = next(t for t in self.cases if t[1]["project"] == "markdown-it")
        self.assertTrue(eligible(r, c))
        self.assertFalse(eligible(r, dict(c, cutoff=r["end"])))
        tr = read(paths(DATA, k)[0])
        self.assertEqual(classify(tr, r)[0], "suite")
        self.assertFalse(weights(tr["graph"]))
        self.assertEqual(classify({}, None), ("missing", {}))

    def test_claimed_executions(self):
        for key, e, past in self.cases:
            if not past:
                continue
            self.assertTrue(eligible(past, e))
            tr = read(paths(DATA, key)[0])
            self.assertTrue(tr["files"])
            for f in tr["files"]:
                self.assertTrue(
                    f.startswith(tuple(x + "/" for x in APPS[e["project"]][3]))
                )
                self.assertNotIn("/tests/", f)
            for g in tr["graph"]:
                hit = {i for i, c in tr["lines"].get(g["path"], []) if c in (0, 2)}
                self.assertTrue(all(n in hit for _, n in g["lines"]))
                self.assertEqual(bool(g["level"]), bool(g["lines"]))

    def test_old_lines_shift_only_by_exact_match(self):
        x = "def parse_link():\n    return 1\n"
        a = "# header\n" + x
        b = a.replace("1", "2")
        scope = extract("a.py", x, a, b, [[2, 0]])[0]
        self.assertEqual((scope["lines"], scope["level"]), ([[3, 2]], 3))
        self.assertEqual(weights(extract("a.py", x, a, b, [[2, 1]])), {})
        self.assertEqual(
            weights(extract("a.py", x.replace("1", "4"), a, b, [[2, 0]])), {}
        )

    def test_inserted_code_does_not_inherit_line(self):
        a = "def parse_link():\n    return 1\n"
        b = a.replace("    return", "    v = 1\n    return")
        record = extract("a.py", a, a, b, [[2, 2]])[0]
        self.assertEqual(record["level"], 2)
        self.assertEqual(record["changed"], [])

    def test_neighbors(self):
        a = "def parse_quote():\n    return parse_link()\ndef parse_link():\n    return 1\n"
        scopes = extract("a.py", a, a, a.replace("1", "2"), [[2, 0], [4, 0]])
        self.assertEqual(
            {(g["relation"], g["level"]) for g in scopes}, {("caller", 1), ("edit", 3)}
        )

    def test_domain(self):
        self.assertGreater(risk("-  a\n", {"list": 1}), risk("a\n", {"list": 1}))
        self.assertTrue({"list", "quote", "em"} <= traits("> b\n- *a*\n"))
        x = "*a*\n"
        self.assertIn(("list", "- *a*\n"), set(crosses(x, {"list": 1})))
        self.assertNotIn("- *a*\n", {t for t, _, _ in evidence(self.r)})

    def test_ledger_consistency(self):
        for a in APPS:
            rows = bank(DATA, a)
            ix = [r["index"] for r in rows]
            self.assertEqual(ix, sorted(set(ix)))
            source = {x["sha"]: x for x in read(DATA / (a + "-uploads.json"))}
            for row in rows:
                self.assertTrue(source[row["sha"]].items() <= row.items())
                if row.get("passed"):
                    self.assertTrue(row["blobs"])
                    self.assertEqual(len(evidence(row)), len(row["passed"]))

    def test_both_renderers(self):
        from core import normal
        from sample import fixtures

        self.assertEqual(len(read(DATA / "panel.json")), 13508)
        for x in fixtures(DATA):
            self.assertEqual(normal(x["want"]), normal(x["independent"]))

    def test_extra_checks(self):
        for key, c, p in self.cases:
            if not p:
                continue
            raw = read(paths(DATA, key)[1])
            self.assertTrue(
                set(raw["selected"]["logged"][1::2]) <= {x for x, _, _ in evidence(p)}
            )
            self.assertTrue(all(len(set(xs)) == 4 for xs in raw["selected"].values()))


if __name__ == "__main__":
    main()
