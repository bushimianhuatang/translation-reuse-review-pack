"""Measure the extra local rule work on eight deliberate challenges.

Run python -I -B -S experiments/overhead.py. No user input is accepted.
The term-only function is isolated here for comparison. It cannot approve an
edit or produce a handoff. Timings exclude file I/O, indexing and human labor.
"""
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "domain"))
from archive import read_archive
from changes import WORK, build, local_anchors
from guard import Anchors
from policy import _term_decision, catalog, decide, load, require


def run():
    views = build(read_archive(catalog()))["scenarios"]
    specs = {s["id"]: s for s in load(WORK / "variants.json")}
    trials = []
    for v in views:
        spec = specs[v["id"]]
        draft = spec.get("draft")
        source = Anchors() if draft else local_anchors(spec.get("register"))
        trials.append((v["handoff"]["request"], v["records"], source, draft))

    def earlier():
        return [_term_decision(req, cards) for req, cards, _, _ in trials]

    def protected():
        return [decide(req, cards, source, draft=note) for req, cards, source, note in trials]

    before, after = earlier(), protected()
    require(len(views) == 8 and all(a == v["decision"] and all(b[k] == x for k, x in v["legacy"].items())
            for b, a, v in zip(before, after, views)), "The comparison is inconsistent.")
    print("Case | terms alone | with history | reason")
    for view, b, a in zip(views, before, after):
        print(f"{view['id']} | {b['outcome']} | {a['outcome']} | {a['guard']['status']}")
    counts = [sum(r["human"] for r in decisions) for decisions in (before, after)]
    print(f"Human referrals | {counts[0]}/{len(views)} to {counts[1]}/{len(views)}")
    samples = {earlier: [], protected: []}
    for turn in range(101):
        for check in ((earlier, protected) if turn % 2 == 0 else (protected, earlier)):
            start = perf_counter_ns()
            check()
            samples[check].append(perf_counter_ns() - start)
    times = [median(samples[check]) / 1_000_000 for check in (earlier, protected)]
    print(f"Median ms per eight decisions | {times[0]:.3f} to {times[1]:.3f} | 101 paired rounds")
    print("Preloaded inputs. Human review time was not measured.")


if __name__ == "__main__":
    run()
