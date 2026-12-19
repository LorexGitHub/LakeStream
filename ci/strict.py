"""Strict-rule ratchet: stricter ruff and sqlfluff rules, held to a baseline that only shrinks.

Run:  python ci/strict.py                    # check against ci/strict-baseline.json
      python ci/strict.py --update           # rewrite the baseline after you fix violations
      python ci/strict.py --base-ref origin/main  # also fail if the baseline grew against that ref
"""

import argparse
import collections
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).parent.parent
BASELINE = ROOT / "ci" / "strict-baseline.json"
RUFF_STRICT = "C90,PL,SIM,S,PTH,RUF,N,PERF,RET"
# The scripts shell out to fixed tools (databricks, git, python -m ruff); that is the point of them.
RUFF_IGNORED = "S603,S607"


def tool(*args):
    return subprocess.run([sys.executable, "-m", *args], cwd=ROOT, capture_output=True, text=True, check=False).stdout


def ruff_violations():
    out = tool(
        "ruff",
        "check",
        "--extend-select",
        RUFF_STRICT,
        "--ignore",
        RUFF_IGNORED,
        "--output-format",
        "json",
        "--exit-zero",
        ".",
    )
    root = str(ROOT.resolve())
    return [(pathlib.Path(v["filename"]).resolve().relative_to(root).as_posix(), v["code"]) for v in json.loads(out)]


def sql_violations():
    out = tool("sqlfluff", "lint", "--format", "json", "--nofail", "pipelines")
    return [(pathlib.Path(f["filepath"]).as_posix(), v["code"]) for f in json.loads(out) for v in f["violations"]]


def counts(violations):
    return {f"{path}|{code}": n for (path, code), n in sorted(collections.Counter(violations).items())}


def compare(baseline, current):
    """Return (grown, shrunk): keys whose count rose above, or fell below, the baseline."""
    grown = {k: (baseline.get(k, 0), n) for k, n in current.items() if n > baseline.get(k, 0)}
    shrunk = {k: (n, current.get(k, 0)) for k, n in baseline.items() if current.get(k, 0) < n}
    return grown, shrunk


def base_baseline(ref):
    shown = subprocess.run(
        ["git", "show", f"{ref}:ci/strict-baseline.json"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    return json.loads(shown.stdout) if shown.returncode == 0 else None


def report(title, changes):
    print(f"{title}: {len(changes)}")
    for key, (before, after) in changes.items():
        print(f"  {key}  {before} -> {after}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--base-ref")
    args = ap.parse_args()
    current = counts(ruff_violations() + sql_violations())

    if args.update:
        BASELINE.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")
        print(f"baseline: {sum(current.values())} violations in {len(current)} file/rule pairs")
        return 0

    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    grown, shrunk = compare(baseline, current)
    report("New strict violations (fix them)", grown)
    report("Fixed violations still in the baseline (run python ci/strict.py --update)", shrunk)
    base = base_baseline(args.base_ref) if args.base_ref else None
    raised = compare(base, baseline)[0] if base is not None else {}
    if base is not None:
        report(f"Baseline entries raised against {args.base_ref}", raised)
    return 1 if grown or shrunk or raised else 0


if __name__ == "__main__":
    sys.exit(main())
