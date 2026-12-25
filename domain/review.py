"""Offline translation reuse review. Run with Python 3.10+ and the standard library."""

import argparse
from pathlib import Path
import sys
import guard

from archive import check_handoff, handoff, provenance, read_archive, review_archive
from benchmark import anchor, evaluate, fixed_requests, plain_index, quality, showcase
from policy import (DOMAIN, catalog, decide, load, parse, read_records,
                    render, requests, require, version)


def options():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="cmd", required=True)
    for name, help_text in (("local", "Check requests against local sources."),
                            ("archive", "Check requests against saved evidence.")):
        p = commands.add_parser(name, help=help_text, allow_abbrev=False)
        guard.add_options(p, name == "local")
        p.add_argument("input", type=Path, nargs="?", default=DOMAIN / "requests.json",
                       help="One JSON request or an array. Use - for UTF-8 standard input.")
        p.add_argument("--case", help="Select a request by ID.")
        p.add_argument("--version", type=int, help="Override the target version for the selected requests.")
        p.add_argument("--json", action="store_true", help="Include all rejected cards and reasons.")
        if name == "local":
            p.add_argument("--records", type=Path, help="Your folder of source cards.")
            p.add_argument("--inventory", type=Path, help="Your independently reviewed file inventory.")
        else:
            p.add_argument("--receipt", help="Require this archived query ID for all selected requests.")
    p = commands.add_parser("inventory", help="List a local source folder for independent review.")
    p.add_argument("folder", type=Path)
    p.add_argument("--save", type=Path, help="Create a new UTF-8 inventory file outside the folder.")
    p = commands.add_parser("benchmark", help="Compare both versions and run local single-field probes.")
    p.add_argument("--archive", action="store_true", help="Include the archived retrieval method.")
    p.add_argument("--json", action="store_true", help="Include all cases and probe outcomes.")
    commands.add_parser("build", help="Rebuild domain/showcase.json after all archive checks.")
    commands.add_parser("check", help="Compare the saved showcase with an independent rebuild in memory.")
    for name, help_text in (("handoff", "Export one decision from fixed requests and archived records."),
                            ("verify-handoff", "Recompute one decision for an independently specified case.")):
        p = commands.add_parser(name, help=help_text, allow_abbrev=False)
        if name == "handoff":
            p.add_argument("--save", type=Path, help="Create a new UTF-8 JSON file.")
        else:
            p.add_argument("input", type=Path)
        p.add_argument("--case", required=True, help="Expected case ID in the fixed request list.")
        p.add_argument("--version", required=True, type=int, help="Expected displayed version.")
    return parser


def write_new(obj, path):
    raw = render(obj)
    if path is None:
        sys.stdout.write(raw)
        return
    with path.open("xb") as handle:
        handle.write(raw.encode("utf-8"))
    print(f"Created {path.name}.")


def select(args):
    data = parse(sys.stdin.buffer.read(), "Standard input") if args.input == Path("-") else load(args.input)
    selected = [r for r in requests(data) if args.case is None or r["id"] == args.case]
    require(selected, "This request list has no matching case ID.")
    if args.version is not None:
        selected = requests([dict(r, version=args.version) for r in selected])
    return selected


def review(args):
    selected = select(args)
    if args.cmd == "local":
        require((args.records is None) == (args.inventory is None),
                "For your own source catalog, supply both --records and --inventory.")
        records = catalog(args.records, args.inventory) if args.records else catalog()
        anchors = guard.options(args)
        archive = None
    else:
        archive = read_archive(catalog())
    rows = []
    for req in selected:
        if archive is None:
            decision = decide(req, records, anchors)
            entry = {"mode": "local", "request": req, "decision": decision}
        else:
            decision, q = review_archive(req, archive, args.receipt)
            entry = {"mode": "archive", "request": req, "decision": decision, "pin": archive["pin"],
                     "evidence": provenance(q)}
        rows.append(entry)
    # Never print a partial batch if any input or evidence check failed.
    guard.report_io(args, rows)
    if args.json:
        sys.stdout.write(render(rows))
    else:
        print("Local sources only." if archive is None else "Saved evidence only. No live queries.")
        for row in rows:
            r, d = row["request"], row["decision"]
            print(f"\n{r['id']} · {r['surface']} · {r['source']} · v{r['from']} → v{d['version']}")
            print(f"{d['label']} · {d['target'] or 'No target'} · reuse {d['reuse']}")
            print(d["action"], d["reason"], d["next"], sep="\n")
            print("Evidence · " + (", ".join(d["support"]) or "No supporting cards"))
            if "evidence" in row:
                print("Archived receipt · " + row["evidence"]["receipt"])


def benchmark(args):
    records = catalog()
    grouped = plain_index(records)
    report, _ = evaluate(records, read_archive(records) if args.archive else None)
    report["plainIndex"] = grouped
    if args.json:
        sys.stdout.write(render(report))
    else:
        m = report["metrics"]
        print(f"{m['records']} source cards · {m['buckets']} families · {m['queries']} archived queries used")
        for name, key in (("Both versions", "methods"), ("Target version only", "afterOnly")):
            print(f"\n{name}")
            for row in m[key] + [grouped["both" if key == "methods" else "afterOnly"]]:
                print(f"{row['label']} · exact {row['correct']}/{row['decisions']} · "
                      f"wrong / reused {row['wrongReuse']}/{row['reused']} · "
                      f"missed stops {row['wrongReuse']}/{row['unsafe']} · human {row['human']} · "
                      f"support {row['supported']}/{row['required']} · inspected {row['inspected']} · "
                      f"receipt traces {row['traced']}")
        probes = report["localProbes"]
        print(f"\nSingle-field probes on local copies · {sum(p['match'] for p in probes)}/{len(probes)}")
        print(m["note"], m["replay"], sep="\n")
        print(grouped["both"]["note"])
    passed = grouped["both"]["decisions"] == grouped["both"]["correct"] == grouped["both"]["complete"]
    return 0 if quality(report) and passed else 1


def main(argv=None):
    args = options().parse_args(argv)
    if args.cmd == "inventory":
        if args.save:
            require(not args.save.resolve().is_relative_to(args.folder.resolve()),
                    "Keep your inventory outside the source card folder.")
        write_new(read_records(args.folder)[1], args.save)
    elif args.cmd in ("local", "archive"):
        review(args)
    elif args.cmd == "benchmark":
        return benchmark(args)
    elif args.cmd in ("build", "check"):
        records = catalog()
        evidence = read_archive(records)
        raw = render(showcase(records, evidence)).encode("utf-8")
        path = DOMAIN / "showcase.json"
        require(not path.is_symlink(), "Refusing a linked presentation file.")
        if args.cmd == "build":
            path.write_bytes(raw)
            print("Rebuilt domain/showcase.json from the archived queries.")
        else:
            require(path.read_bytes() == raw, "The saved showcase differs from the current inputs and archive.")
            print("The saved showcase matches the independent offline rebuild.")
    else:
        version(args.version, "version")
        req = anchor(fixed_requests(), args.case, args.version)
        evidence = read_archive(catalog())
        if args.cmd == "handoff":
            decision, query = review_archive(req, evidence)
            write_new(handoff(req, decision, query, evidence["pin"]), args.save)
        else:
            decision = check_handoff(load(args.input), req, evidence)
            print(f"Consistent with the saved evidence · {args.case} · v{args.version} · {decision['outcome']}")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Review stopped. {error}", file=sys.stderr)
        sys.exit(2)
