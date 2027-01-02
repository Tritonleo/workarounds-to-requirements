# Replication guide for the clarification budget study

This offline package contains the archived observations, Python analysis, Lean files and the additional checks accompanying the manuscript. It contains no Git history or manuscript source. Run from the unzipped root, preserving the directory layout.

## Checking the tables and proofs

Use Linux, Python 3.12 (standard library) and Lean 4.15.0 on the executable path. The Lean audit compares the complete version line and declarations to the recorded x86_64 Linux transcript. On other platforms inspect the first line of the diff. The scripts use assertions, so do not enable Python optimization.

```bash
bash paper/reproduce.sh
```

This checks the archived inputs, reruns finite searches and compares against the CSV outputs, including the additional controls. It builds Lean modules in temporary directories and checks the axiom audits. Allow several minutes for the exhaustive sweeps. The script never downloads external packages or runs third-party snapshots.

## Finding the evidence

- `replay-lab/data/history.json`, `answers.json`, `raw.json`, `times.json` and `spec.py` contain the seven reviews, coding, measurements and acceptance predicates. The external project identifiers are necessary to locate those changes.
- `info-bound/results/worlds.csv` contains evidence benchmarks used to cross-check the review analysis. `slack/results/frontier.csv` and `sensitivity.csv` give the allowances and repeated prices. `slack/results/paths.csv` records review traces.
- `slack/results/small.csv`, `gate.csv` and `threshold.csv` cover Boolean functions and the independent two-test model. `shared-cost/results/groups.csv` and `small.csv` cover dependency structures. The Lean entry points are `slack/proof/Audit.lean` and `shared-cost/proof/Audit.lean`, with shared definitions under `info-bound/proof`.
- `shared-cost/inputs.json` and `bench.py` specify the release pairs, checks and work items. `shared-cost/results/builds.jsonl` and `online.jsonl` record executions. `cases.py` reconstructs the tables from those records. `robust.py` checks graph examples and price sensitivity. `check.py` implements the separate feasibility procedure.
- Run `python3 paper/review_checks.py` for just the new controls. `paper/evidence/grid.csv` aggregates the fixed-order and trace comparisons for every structural setting. `orders.csv` covers 20 legal orders per feasible build setting. `support.csv` adds one outcome vector at a time. `trace.csv` compares the two lower bounds to the optimum. `gap.csv` checks 64 independent-core prices. The counterexample fields in the grid use scope bit masks, then allowance and costs. The gap field lists the tier floor, trace bound and optimum. The example field lists optimum, ordered and marginal costs. Run `python3 paper/validate.py` for a quick check of the manuscript aggregates.

## Optional fresh measurements

The offline replay establishes consistency with archived observations. A new timing run can change every price. To regenerate observations use a disposable copy of this bundle in an isolated Linux environment with network access. Install `replay-lab/requirements.txt` into a fresh virtual environment, then run `python3 sources.py` from that directory and `python3 ../slack/live.py` to check the 42 policy executions. The separate `collect.py` and `online.py` programs collect new review data. In `shared-cost`, run `python3 bench.py cache new-builds.jsonl` for new price measurements and `python3 online.py --cache cache --out new-online.jsonl` for new paired runs with the archived price model. These are independent measurement workflows. Do not overwrite the archive when checking reproducibility. The policy inputs represent coded answers, with no live participant interactions.
