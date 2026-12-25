"""Replay eight synthetic changes. Only the unchanged bulletin cards have a retrieval receipt."""

import argparse
from pathlib import Path
import sys

from archive import provenance, read_archive, review_archive, strict_equal
from benchmark import fixed_requests
from guard import Anchors, digest
from policy import (DOMAIN, KEY, _term_decision, catalog, decide, family, groups,
                    load, render, requests, require, version)
from review import write_new

WORK = DOMAIN / "work"
LOCAL_SHA = "6754d900272297bfc863827e9e7c3ee46f1b7b15ed82b2a610a8e8121cbff3b1"
REVIEW_SHA = "0e45ba6b7a44eaaa0a0187198ad269414e655ba75618890f6a3d3d73d3bb954c"


def local_anchors(register=None):
    require(register in (None, "confirmed.json"), "Unknown example review register.")
    return Anchors(WORK / "history.json", LOCAL_SHA,
                   WORK / register if register else None, REVIEW_SHA if register else None)


def scenario(spec, archive, cards, items):
    evidence = pin = confirmation = None
    draft = spec.get("draft")
    if draft is not None:
        req, = [r for r in fixed_requests() if r["id"] == spec["request"]]
        original, query = review_archive(req, archive)
        rows = [h["record"] for h in query["hits"]]
        evidence, pin = provenance(query), archive["pin"]
        result = decide(req, rows, draft=draft)
        require(original["guard"]["after"] == dict(result["guard"]["after"],
                note=original["guard"]["after"]["note"]), "A draft can change only the description.")
    else:
        req, = [r for r in items if r["id"] == spec["request"]]
        rows = [r for r in cards if family(r) == family(req)]
        if "update" in spec:
            change = spec["update"]
            require(sum(r["id"] == change["id"] for r in rows) == 1, "Missing action to update.")
            rows = [change if r["id"] == change["id"] else r for r in rows]
        if "term" in spec:
            rows.append(spec["term"])
        groups(rows)
        anchors = local_anchors(spec.get("register"))
        result = decide(req, rows, anchors)
        entry = anchors.reviews.get(req["id"])
        if entry:
            confirmation = {"status": entry["state"], "reason": entry["reason"]}
    legacy = _term_decision(req, rows)
    guard = result["guard"]
    name = f"change-{spec['id']}-v{req['version']}.json"
    view = {**{k: spec[k] for k in ("id", "title", "explanation", "question")},
            **{k: req[k] for k in ("source", "surface", "locale", "old", "from", "version")},
            "mode": "archive+draft" if evidence else "local",
            "before": guard["before"], "after": guard["after"], "confirmation": confirmation,
            "legacy": {k: legacy[k] for k in ("outcome", "target", "reason")},
            "decision": result, "records": sorted(rows, key=lambda r: r["id"]), "evidence": evidence,
            "handoffFile": name, "handoffCommand": f"python -B domain/changes.py verify-handoff {name} "
            f"--case {spec['id']} --version {req['version']}"}
    view["handoff"] = {"schema": 1, "kind": "change-review", "case": spec["id"], "request": req,
                       **{k: result[k] for k in ("outcome", "target", "code", "support", "guard")},
                       "pin": pin, "evidence": evidence, "comparisonDigest": digest(view)}
    return view


def build(archive):
    cards = catalog(WORK / "cards", WORK / "inventory.json")
    items = requests(load(WORK / "requests.json"))
    specs = load(WORK / "variants.json")
    require(specs and all(KEY.fullmatch(s["id"]) for s in specs) and
            len({s["id"] for s in specs}) == len(specs), "Invalid change IDs.")
    return {"schema": 1, "notice": "Fictional release notes and reviews. Only the original bulletin "
            "records come from a saved query. Drafts and decisions are local.",
            "scenarios": [scenario(s, archive, cards, items) for s in specs]}


def select(report, case, at):
    version(at, "version")
    rows = [s for s in report["scenarios"] if s["id"] == case and s["version"] == at]
    require(len(rows) == 1, "Select the expected change ID and target version.")
    return rows[0]


def verify(supplied, expected):
    require(strict_equal(supplied, expected["handoff"]),
            "Change mismatch. Check the case, source cards, history, review, result and receipt.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("build", "check", "show", "handoff", "verify-handoff"):
        p = sub.add_parser(name, allow_abbrev=False)
        if name in ("handoff", "verify-handoff"):
            p.add_argument("--case", required=True)
            p.add_argument("--version", type=int, required=True)
            if name == "handoff":
                p.add_argument("--save", type=Path)
            else:
                p.add_argument("input", type=Path)
    args = parser.parse_args()
    report = build(read_archive(catalog()))
    if args.command in ("build", "check"):
        raw = render(report).encode("utf-8")
        path = DOMAIN / "changes.json"
        require(not path.is_symlink(), "Refusing a linked comparison file.")
        if args.command == "build":
            path.write_bytes(raw)
        else:
            require(path.read_bytes() == raw, "Saved changes differ from the offline rebuild.")
        print(f"Change comparisons · {args.command} · {len(report['scenarios'])} cases")
    elif args.command == "show":
        for row in report["scenarios"]:
            d = row["decision"]
            print(f"{row['id']} · {row['legacy']['outcome']} → {d['outcome']} · "
                  f"{d['target'] or 'No target'} · {d['guard']['status']}")
    else:
        row = select(report, args.case, args.version)
        if args.command == "handoff":
            write_new(row["handoff"], args.save)
        else:
            verify(load(args.input), row)
            print(f"Consistent with the saved inputs · {args.case} · v{args.version} · {row['decision']['outcome']}")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Comparison stopped. {error}", file=sys.stderr)
        sys.exit(2)
