"""Check a JSON array of proposed UI translations. Matches do not authorize publication.

An optional formatWarning flags placeholder differences independently of the decision.
"""

import argparse
from pathlib import Path
import sys
import guard

from archive import provenance, read_archive, review_archive
from policy import ReviewError, catalog, decide, load, parse, render, requests, require, tokens


def split_batch(data):
    require(type(data) is list and data, "Supply a nonempty JSON array.")
    inputs, proposals = [], []
    for number, row in enumerate(data, 1):
        require(type(row) is dict and "proposed" in row, f"Row {number} needs a proposed field.")
        req = row.copy()
        value = req.pop("proposed")
        require(value is None or (type(value) is str and value.isprintable()),
                f"Row {number} needs printable proposed text, an empty string or null.")
        proposals.append(value)
        inputs.append(req)
    return zip(requests(inputs), proposals)


def compare(decision, proposed):
    if decision["outcome"] not in ("keep", "replace") or decision["target"] is None:
        return "needs_review", decision["next"]
    target = decision["target"]
    if proposed == target:
        return "match", "No wording change needed."
    issue = "missing" if proposed in ("", None) else "mismatch"
    return issue, f"Use “{target}” in the draft."


def placeholder_warning(source, proposed):
    """Inspect a filled draft even when the policy has no approved target."""
    if not proposed:
        return ""
    expected = tokens(source)
    try:
        found = tokens(proposed)
    except ReviewError:
        return "Malformed placeholder syntax."
    differences = (("Missing", expected - found), ("Extra or repeated", found - expected))
    return " ".join(f"{label} {', '.join(sorted(diff))}." for label, diff in differences if diff)


def check(data, mode, records=None, inventory=None, anchors=None):
    pairs = split_batch(data)
    require(mode in ("archive", "local"), "Choose archive or local.")
    require((records is None) == (inventory is None), "Supply --records and --inventory together.")
    require(mode == "local" or records is None, "Use local mode for custom cards.")
    cards = catalog(records, inventory) if records is not None else catalog()
    saved = read_archive(cards) if mode == "archive" else None
    counts = dict.fromkeys(("match", "mismatch", "missing", "needs_review"), 0)
    results = []
    for req, proposed in pairs:
        row = {"request": req, "proposed": proposed}
        if mode == "local":
            decision = decide(req, cards, anchors)
        else:
            decision, query = review_archive(req, saved)
            row["evidence"] = provenance(query)
        status, advice = compare(decision, proposed)
        if warning := placeholder_warning(req["source"], proposed):
            row["formatWarning"] = warning
        counts[status] += 1
        results.append(dict(row, status=status, advice=advice, decision=decision))
    report = {"schema": 1, "mode": mode, "counts": counts, "rows": results}
    if saved is not None:
        report["pin"] = saved["pin"]
    return report


def summary(report):
    mode = "Saved archive" if report["mode"] == "archive" else "Local cards only"
    lines = [f"{mode} · {report['counts']['match']}/{len(report['rows'])} match · Advisory only"]
    for row in report["rows"]:
        req, d = row["request"], row["decision"]
        proposed = f"“{row['proposed']}”" if row["proposed"] else "(unfilled)"
        sources = ", ".join(d["support"]) or "No supporting cards"
        if "evidence" in row:
            sources += " · " + row["evidence"]["receipt"]
        lines.extend([f"{req['id']} · {req['surface']} · {proposed} · {row['status']} ({d['outcome']})",
                      f"  {d['reason']} {row['advice']}"])
        if "formatWarning" in row:
            lines.append(f"  Placeholder warning · {row['formatWarning']}")
        lines.append(f"  {sources}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("mode", choices=["archive", "local"])
    parser.add_argument("input", type=Path, help="JSON array in UTF-8 without BOM, or - for standard input.")
    parser.add_argument("--json", action="store_true", help="Return the report with complete decisions.")
    parser.add_argument("--records", type=Path, help="Custom source folder for local mode.")
    parser.add_argument("--inventory", type=Path, help="Reviewed inventory of the custom sources.")
    guard.add_options(parser, True)
    args = parser.parse_args(argv)
    try:
        data = parse(sys.stdin.buffer.read(), "Standard input") if args.input == Path("-") else load(args.input)
        require(args.mode == "local" or all(x is None for x in (
            args.history, args.history_sha256, args.confirmations, args.confirmations_sha256)),
            "Only local reviews can use custom release records.")
        report = check(data, args.mode, args.records, args.inventory, guard.options(args))
        guard.report_io(args, report)
        sys.stdout.write(render(report) if args.json else summary(report))
        return 0 if report["counts"]["match"] == len(report["rows"]) else 1
    except (OSError, ValueError) as error:
        print(f"Batch stopped. {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace", newline="\n")
    sys.exit(main())
