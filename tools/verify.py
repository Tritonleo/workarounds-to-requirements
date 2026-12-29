"""Check this research snapshot offline. Recompute all pilot outputs in a temporary copy."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "pilot"
LIT = ROOT / "literature"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def load_table(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def verify_pilot():
    for name in ("design.sha256", "evidence.sha256"):
        for line in (PILOT / name).read_text(encoding="utf-8").splitlines():
            digest, filename = line.split(maxsplit=1)
            actual = hashlib.sha256((PILOT / filename).read_bytes()).hexdigest()
            require(actual == digest, f"Snapshot changed: {filename}")

    derived = ("counts.json", "scored.csv", "review_form.csv", "cases.md")
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for name in ("review.py", "readout.py", "run_local.py", "prompt.txt", "design.sha256"):
            shutil.copyfile(PILOT / name, work / name)
        for name in ("input", "evaluation", "run"):
            shutil.copytree(PILOT / name, work / name,
                            ignore=shutil.ignore_patterns(*derived, "*.log", "*.running"))
        for args in (["review.py"], ["review.py", "--form"], ["readout.py"]):
            subprocess.run([sys.executable, "-E", "-B", *args], cwd=work, check=True,
                           stdout=subprocess.DEVNULL)
        for name in derived:
            path = Path("evaluation") / name
            if path.suffix == ".csv":
                equal = load_table(PILOT / path) == load_table(work / path)
            else:
                equal = (PILOT / path).read_text(encoding="utf-8") == (work / path).read_text(encoding="utf-8")
            require(equal, f"Recomputed output differs: {path}")

    results = json.loads((PILOT / "evaluation/counts.json").read_text(encoding="utf-8"))
    rows = load_table(PILOT / "evaluation/scored.csv")
    keys = {(row["模型"], row["条件"], row["题号"]) for row in rows}
    require(len(keys) == len(rows) == 72, "Expected 72 unique case/model/condition triples")
    for model, expected, group_hits in (("qwen", 5, 1), ("ministral", 7, 2)):
        group = results[model]["A"]
        require(group["hit"] == expected, f"Unexpected A-group score for {model}")
        require(group["by_group"]["增强候选"]["hit"] == group_hits, "Enhancement total changed")
    print("Pilot: 72 responses, four derived outputs reproduced, input checksums match.")


def verify_sources():
    sources = load_table(LIT / "evidence.csv")
    keys = {s["BibTeX 键"] for s in sources}
    bib = (LIT / "Paper2B.bib").read_text(encoding="utf-8")
    notes = (LIT / "reading-notes.md").read_text(encoding="utf-8")
    bibkeys = re.findall(r"^@\w+\{([^,]+),", bib, re.MULTILINE)
    require(len(sources) == len(bibkeys) == len(keys) == 33 and keys == set(bibkeys),
            "Evidence table and bibliography disagree")
    require(Counter(r["证据"] for r in sources) == {"全文选读": 18, "摘要": 15},
            "Evidence-level counts disagree")
    for s in sources:
        require(s["原文入口"] in bib and s["原文入口"] in notes, f"Source missing: {s['编号']}")
    queries = load_table(LIT / "queries.csv")
    require(len(queries) == 121 and [r["批次编号"] for r in queries if not r["实际返回"]] == ["OP3"],
            "Search record changed")
    for page in [ROOT / "README.md", *[f for d in ("docs", "literature", "pilot", "forms", "counterexamples", "adaptive", "paired-search", "acceptance", "preserve", "impact", "combinations", "semantic", "history", "rules", "triggers", "placement", "scope")
                                      for f in (ROOT / d).rglob("*.md")]]:
        prose = re.sub(r"(?m)^ {0,3}(```+)[^\n]*\n.*?^ {0,3}\1`*[ \t]*$", "", page.read_text(encoding="utf-8"), flags=re.DOTALL)
        # Literal Markdown samples in inline code are data, not repository links.
        prose = re.sub(r"(?<!`)(`+)(?!`)[^\n]*?(?<!`)\1(?!`)", "CODE", prose)
        for link in re.findall(r"\]\(([^)]+)\)", prose):
            if link.startswith(("http:", "https:", "#")):
                continue
            target = (page.parent / link.split("#")[0]).resolve()
            require(target.is_relative_to(ROOT) and target.exists(), f"Bad link in {page}: {link}")
    print("Literature: 33 references, 121 query records and local Markdown links checked.")


def verify_forms(archive):
    archive = archive.resolve()
    expected = json.loads((LIT / "forms_check.json").read_text(encoding="utf-8"))
    require(hashlib.sha256(archive.read_bytes()).hexdigest() == expected["archive_sha256"],
            "Unexpected Zenodo archive version")
    output = subprocess.check_output([sys.executable, "-E", "-B", LIT / "check_forms.py", archive])
    require(json.loads(output) == expected, "Form summary differs from the saved results")
    print("Forms: archive hash and all aggregate checks reproduced.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forms", type=Path, help="Local copy of Zenodo record 14292103 ZIP")
    args = parser.parse_args()
    verify_pilot()
    verify_sources()
    for script in ("score.py", "audit.py", "figure.py", "test_score.py"):
        flags = [] if script == "test_score.py" else ["--check"]
        subprocess.run([sys.executable, "-E", "-B", ROOT / "forms" / script, *flags], check=True)
    for script in ("analyze.py", "hindsight.py", "figure.py", "test_checks.py"):
        flags = [] if script == "test_checks.py" else ["--check"]
        if script == "analyze.py" and args.forms:
            flags.extend(["--archive", str(args.forms.resolve())])
        subprocess.run([sys.executable, "-E", "-B", ROOT / "counterexamples" / script, *flags], check=True)
    for script in ("analyze.py", "diagnostics.py", "figure.py", "test_study.py"):
        flags = [] if script == "test_study.py" else ["--check"]
        subprocess.run([sys.executable, "-E", "-B", ROOT / "adaptive" / script, *flags], check=True)
    for script in ("evaluate.py", "audit.py", "tags.py", "stable.py", "test_pairs.py"):
        flags = [] if script == "test_pairs.py" else ["--check"]
        subprocess.run([sys.executable, "-E", "-B", ROOT / "paired-search" / script, *flags], check=True)
    for script in ("evaluate.py", "diagnostics.py", "test_adoption.py"):
        flags = [] if script == "test_adoption.py" else ["--check"]
        subprocess.run([sys.executable, "-E", "-B", ROOT / "acceptance" / script, *flags], check=True)
    for script in ("evaluate.py", "test_preserve.py"):
        flags = [] if script == "test_preserve.py" else ["--check"]
        subprocess.run([sys.executable, "-E", "-B", ROOT / "preserve" / script, *flags], check=True)
    for script in ("evaluate.py", "test_impact.py"):
        flags = [] if script == "test_impact.py" else ["--check"]
        subprocess.run([sys.executable, "-E", "-B", ROOT / "impact" / script, *flags], check=True)
    subprocess.run([sys.executable, "-E", "-B", ROOT / "combinations" / "check.py"], check=True)
    subprocess.run([sys.executable, "-E", "-B", ROOT / "semantic" / "check.py"], check=True)
    subprocess.run([sys.executable, "-E", "-B", ROOT / "history" / "check.py"], check=True)
    subprocess.run([sys.executable, "-E", "-B", ROOT / "rules" / "check.py"], check=True)
    subprocess.run([sys.executable, "-E", "-B", ROOT / "triggers" / "check.py"], check=True)
    subprocess.run([sys.executable, "-E", "-B", ROOT / "placement" / "check.py"], check=True)
    subprocess.run([sys.executable, "-E", "-B", ROOT / "scope" / "check.py"], check=True)
    subprocess.run([sys.executable, "-E", "-B", ROOT / "tools" / "paper_inventory.py", "--check"], check=True)
    subprocess.run([sys.executable, "-E", "-B", ROOT / "tools" / "test_subject_sandbox.py"], check=True)
    if args.forms:
        verify_forms(args.forms)
    else:
        print("Forms: optional check skipped. Use --forms PATH to verify the external archive.")
