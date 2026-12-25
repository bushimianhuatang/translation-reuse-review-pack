"""Run python -I -B -S quickcheck.py in a trusted copy of this pack (Python 3.10+).

Read-only consistency and regression checks. Each project script runs in a fresh
interpreter with only the Windows system root if needed. No installations, live
searches, browser sessions or official Knolo CLI verification.
"""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
ENV = {"SystemRoot": os.environ["SystemRoot"]} if os.name == "nt" and "SystemRoot" in os.environ else {}
PROOF = "d48dfd1ff540c6eeda812d779ac35b11bae686a6e5688626a193b13de5fef774"
# Changing a pending proposal can leave its status unchanged. Check the input too.
SAMPLES = {
    "needs-review": "c378b142b22cb4b738a940150c6a6aa7d83c5411e491a452cad791be87f96053",
    "matched": "0fc61d227537b07856e37cbdce51e2931eea45cf377942dc640a9eb9ff98963a",
}


class Mismatch(Exception):
    pass


def need(ok, message):
    if not ok:
        raise Mismatch(message)


def run(script, *args, code=0, tests=False):
    need((ROOT / script).is_file(), f"Missing {script}.")
    cmd = [sys.executable, "-I", "-B", "-S", "-X", "utf8"]
    if script.startswith("domain/"):
        # Isolated Python omits the script folder. Add only the local policy modules.
        cmd += ["-c", "import runpy, sys; sys.path.append('domain'); sys.argv.pop(0); "
                "runpy.run_path(sys.argv[0], run_name='__main__')"]
    p = subprocess.run([*cmd, script, *args], cwd=ROOT, env=ENV, stdin=subprocess.DEVNULL,
                       capture_output=True, encoding="utf-8", timeout=60)
    need(p.returncode == code, f"{script} exited {p.returncode}, expected {code}.")
    output, extra = (p.stderr, p.stdout) if tests else (p.stdout, p.stderr)
    need(output.strip() and not extra.strip(), f"Unexpected output from {script}.")
    return output.strip()


def suite(script, expected):
    result = run(script, tests=True)
    count = re.search(r"\nRan (\d+) tests in [\d.]+s\n\nOK\Z", result)
    need(count and int(count[1]) == expected, f"Incomplete test run in {script}.")
    return int(count[1])


def sample(name, code, expected):
    path = f"domain/examples/{name}.json"
    report = json.loads(run("domain/batch.py", "archive", path, "--json", code=code))
    rows = report["rows"]
    actual = [(r["request"]["id"], r["status"], r["decision"]["outcome"]) for r in rows]
    counts = {s: sum(row["status"] == s for row in rows) for s in ("match", "mismatch", "missing", "needs_review")}
    need(report["mode"] == "archive" and actual == expected and report["counts"] == counts
         and all(r["evidence"]["receipt"] for r in rows), f"Unexpected results for {path}.")
    need(sha256((ROOT / path).read_bytes()).hexdigest() == SAMPLES[name], f"Changed sample input {path}.")
    print(f"{name} (exit {code}) | " + ", ".join(f"{key} {status}" for key, status, _ in actual))


def main():
    print("Offline checks only. No Knolo CLI verification or live queries.")
    stage = "file inventory"
    try:
        for folder in ("domain", "demo", "experiments", "evidence"):
            base = ROOT / folder
            need(base.is_dir() and base.resolve() == base, f"Missing or linked {folder} directory.")
            need(all(p.resolve() == p for p in base.rglob("*")), f"Linked file in {folder}.")
        manifest = ROOT / "knolo/proof.sha256"
        need(manifest.resolve() == manifest and manifest.is_file(), "Missing or linked knolo/proof.sha256.")
        raw = manifest.read_bytes()
        need(sha256(raw).hexdigest() == PROOF, "Unexpected knolo/proof.sha256.")
        for line in raw.decode().splitlines():
            digest, name = line.split("  ")
            path = ROOT / name
            need(path.is_file() and sha256(path.read_bytes()).hexdigest() == digest, f"Missing or changed {name}.")

        stage = "archive and decisions"
        need(run("domain/review.py", "check") == "The saved showcase matches the independent offline rebuild.",
             "Unexpected archive check result.")
        metrics = json.loads(run("domain/review.py", "benchmark", "--archive", "--json"))["metrics"]
        saved, = [m for m in metrics["methods"] if m["id"] == "archive"]
        need(saved["correct"] == metrics["decisions"] == saved["traced"] and
             metrics["recovered"] == metrics["required"] == saved["supported"], "Incomplete archive coverage.")
        print(f"Archive | {metrics['records']} cards, {metrics['queries']} queries, "
              f"{metrics['recovered']}/{metrics['required']} required evidence links")
        print(f"Decisions | {saved['correct']}/{metrics['decisions']} reference matches, {saved['human']} human referrals")

        stage = "release descriptions"
        changes = json.loads((ROOT / "domain/changes.json").read_bytes())["scenarios"]
        need(run("domain/changes.py", "check") == f"Change comparisons · check · {len(changes)} cases",
             "Change comparisons differ from their offline rebuild.")
        referrals = sum(row["decision"]["human"] for row in changes)
        earlier = sum(row["legacy"]["outcome"] in ("review", "block") for row in changes)
        need((len(changes), earlier, referrals) == (8, 1, 6), "Unexpected release comparison results.")
        print(f"Description checks | {len(changes)} challenges, human referrals {earlier} to {referrals}")

        stage = "page"
        check = run("demo/build.py", "--check")
        page = (ROOT / "index.html").read_bytes()
        need(check == f"Checked index.html {len(page)} bytes {sha256(page).hexdigest()}", "Page digest differs.")
        print(f"Page | {len(page):,} bytes match an in-memory rebuild")

        stage = "three-row batch"
        sample("needs-review", 1, [("settings-row", "match", "keep"), ("filters-row", "mismatch", "replace"),
                                   ("queue-row", "needs_review", "review")])
        stage = "corrected batch"
        sample("matched", 0, [("filters-row", "match", "replace"), ("desk-row", "match", "replace")])

        stage = "unit tests"
        policy, batch = suite("domain/test_review.py", 33), suite("domain/test_batch.py", 9)
        history = suite("domain/test_guard.py", 21)
        print(f"Tests | {policy} review, {batch} batch and {history} history tests passed")

        stage = "independent reuse comparison"
        lines = run("experiments/reuse.py").splitlines()
        need(lines[0] == "v12 | 10 requests | 2 eligible | 8 stops" and len(lines) == 12
             and "wrong / kept 3/5" in lines[1] and "wrong / kept 2/4" in lines[2]
             and f"{metrics['decisions']} decisions | {metrics['required']} context links" in lines[3]
             and all(" | keep | " in row for row in lines[5:]), "Unexpected independent reuse counts.")
        print("Independent reuse | " + lines[0])

        stage = "independent regression"
        results = run("experiments/regression.py").splitlines()
        cases, renamed = (int(line.split()[0]) for line in results)
        need(cases == 2048 and renamed == metrics["decisions"], "Incomplete regression checks.")
        print(f"Regression | {cases:,} combinations in both orders, {renamed} renamed decisions")
    except Exception as error:
        # Keep child tracebacks and machine-specific paths out of shared reports.
        detail = str(error) if isinstance(error, Mismatch) else type(error).__name__
        print(f"FAIL [{stage}] {detail}", file=sys.stderr)
        return 1
    print("PASS | The supplied files and synthetic checks agree.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
