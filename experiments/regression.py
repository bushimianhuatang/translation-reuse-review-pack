"""Run from the pack root with Python 3.10+ and the standard library.

    python -I -B -S experiments/regression.py

The first check derives expected behavior from a small truth table. It uses a
new control and no saved answers. The second checks invariance under renaming
and reordering. That relation alone cannot prove the original answer correct.
Both checks run locally in memory. Neither tests retrieval or language quality.
"""
from itertools import product
import json
from pathlib import Path
from random import Random
import sys

DOMAIN = Path(__file__).resolve().parents[1] / "domain"
sys.dont_write_bytecode = True
sys.path.insert(0, str(DOMAIN))
from guard import Anchors, digest, location
from policy import _term_decision, decide, groups

HISTORY_SHA = "a75e6ac7e7b04ea9e575e4a9cec920d473995ad4d6f5e71ef06a55474051d075"

WORDS = ("移除 {n} 个文件", "移出 {n} 个文件", "取消关联 {n} 个文件")
FLAGS = {"A": "approved", "P": "pending", "R": "revoked"}


def expected(mode, flags):
    # One expired v1 approval is always present. At v2, only A and AP survive.
    if mode in ("gap", "conflict"):
        return "review", None
    winners = [i for i, state in enumerate(flags) if state in ("A", "AP")]
    if len(winners) > 1:
        return "review", None
    if winners:
        i, = winners
        return ("keep" if i == 0 else "replace"), WORDS[i]
    if "R" in flags[0] or mode == "same":
        return "block", None
    return "review", None


def truth_table():
    history = Anchors(DOMAIN.parent / "experiments/history.json", HISTORY_SHA)
    family = dict(product="Parcel", source="Remove {n}", locale="zh-CN",
                  component="selection.edit", control="menu-item")
    req = dict(family, id="writer", old=WORDS[0], surface="Work area", version=2, **{"from": 1})
    base = dict(family, bucket="parcelremove", scope="project", effect="detach", first=1, last=1)
    old = dict(base, id="old", kind="term", status="approved", target=WORDS[0], note="File count.")
    action = dict(base, id="initial", kind="action", surface=req["surface"], note="Detach files.")
    states = ("", "A", "P", "R", "AP", "AR", "PR", "APR")
    total = 0
    for mode in ("same", "changed", "gap", "conflict"):
        effect = "detach" if mode == "same" else "move"
        at = dict(first=2, last=2, effect=effect)
        now = dict(action, **at, id="now", note="Detach files." if mode == "same" else "Move files.")
        cards = [action, old]
        if mode != "gap":
            cards.append(now)
        if mode == "conflict":
            cards.append(dict(now, id="other", effect="detach", note="Detach files."))

        # Each of three phrases independently has any subset of the three statuses.
        for flags in product(states, repeat=len(WORDS)):
            terms = [dict(old, **at, id=f"t-{i}-{f.lower()}", target=WORDS[i], status=FLAGS[f])
                     for i, state in enumerate(flags) for f in state]
            trial = cards + terms
            groups(trial)  # Validate the generated input before scoring it.
            want = expected(mode, flags)
            for evaluate in (_term_decision, lambda q, rows: decide(q, rows, history)):
                got = evaluate(req, trial)
                if (got["outcome"], got["target"]) != want or got != evaluate(req, trial[::-1]):
                    raise AssertionError((mode, flags, want, got))
            total += 1
    print(f"{total} synthetic status and action combinations passed in both orders.")


def rename_and_shuffle():
    cards = [json.loads(p.read_bytes()) for p in sorted((DOMAIN / "records").glob("*.md"))]
    requests = json.loads((DOMAIN / "requests.json").read_bytes())
    ids = {r["id"]: f"item-{i}" for i, r in enumerate(reversed(cards))}
    buckets = {name: "grouping" + chr(97+i) for i, name in enumerate(sorted(groups(cards)))}

    def rename(row):
        r = dict(row, id=ids.get(row["id"], "fresh-request"), locale="zh-Hans")
        if "bucket" in row:
            r["bucket"] = buckets[row["bucket"]]
        for key in ("source", "product", "control", "component", "surface", "scope", "effect", "target", "old"):
            if key in r:
                r[key] = "Trial " + r[key]
        for key in ("from", "version", "first", "last"):
            if key in r:
                r[key] += 100
        return r

    renamed = [rename(r) for r in cards]
    Random(294).shuffle(renamed)
    groups(renamed)
    # Transform the independently pinned past observations with the same map,
    # without rebuilding any observations from the working records.
    shifted = Anchors()
    shifted.captures = {location(rename(card), key[-1]+100): rename(card)
                        for key, card in shifted.captures.items()}
    shifted.history = digest([shifted.history, "rename", ids, buckets, 100])
    total = 0
    for row in requests:
        for version in (row["from"], row["version"]):
            req = dict(row, version=version)
            for before, after in ((_term_decision(req, cards), _term_decision(rename(req), renamed)),
                                  (decide(req, cards), decide(rename(req), renamed, shifted))):
                target = "Trial " + before["target"] if before["target"] else None
                fields = ("outcome", "code", "reuse", "human")
                if (any(before[k] != after[k] for k in fields) or after["target"] != target or
                        sorted(ids[i] for i in before["support"]) != after["support"]):
                    raise AssertionError((row["id"], version, before, after))
            total += 1
    print(f"{total} decisions retained their meaning and evidence links after renaming and shuffling.")


if __name__ == "__main__":
    truth_table()
    rename_and_shuffle()
