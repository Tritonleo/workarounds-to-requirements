#!/usr/bin/env bash
# Run from the source tree or the extracted replication bundle.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
python3 --version
(
  cd ../replay-lab
  python3 verify.py
)
(
  cd ../slack
  python3 enumerate_slack.py
  python3 gate.py
  python3 threshold.py
  python3 audit.py
  python3 sensitivity.py
  bash proof/check.sh | diff -u proof/checked.txt -
  echo "Checked slack proofs"
)
(
  cd ../shared-cost
  python3 small.py
  python3 cases.py
  python3 online.py
  python3 robust.py
  bash proof/check.sh | diff -u proof/checked.txt -
  echo "Checked shared-work proofs"
)
python3 review_checks.py
python3 validate.py
echo "All checks passed"
