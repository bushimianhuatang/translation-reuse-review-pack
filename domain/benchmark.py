"""Reference judgments and presentation. The policy and handoff verifier do not use labels."""

import csv

from archive import handoff, review_archive, strict_equal
from policy import DOMAIN, decide, effect_name, family, groups, load, require, requests


def fixed_requests():
    return requests(load(DOMAIN / "requests.json"))


def pair(request):
    return dict(request, version=request["from"]), request


def anchor(items, case, at):
    selected = [req for row in items for req in pair(row) if req["id"] == case and req["version"] == at]
    require(len(selected) == 1, "Select a fixed case ID and one of its two displayed versions.")
    return selected[0]


def table(name, columns):
    with (DOMAIN / name).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == columns.split(), f"Unexpected columns in {name}.")
        rows = list(reader)
    require(rows and all(None not in r and None not in r.values() and r["rationale"] for r in rows),
            f"Incomplete reference row in {name}.")
    return rows


def reference(items, records):
    cases = {(req["id"], req["version"]): req for row in items for req in pair(row)}
    require(len(cases) == 2 * len(items), "A comparison needs two distinct target versions per case.")
    by_id = {row["id"]: row for row in records}
    refs = {}
    for entry in table("reference.csv", "id version outcome target required rationale"):
        key = (entry["id"], int(entry["version"]))
        require(key in cases and key not in refs, f"Unexpected or duplicate reference row {key}.")
        need = entry["required"].split()
        require(need and len(set(need)) == len(need)
                and all(r in by_id and family(by_id[r]) == family(cases[key]) for r in need),
                f"Missing, repeated or unrelated source IDs in reference row {key}.")
        require(entry["outcome"] in ("keep", "replace", "block", "review")
                and bool(entry["target"]) == (entry["outcome"] in ("keep", "replace")),
                f"Inconsistent reference outcome for {key}.")
        refs[key] = {**entry, "required": sorted(need), "target": entry["target"] or None}
    require(refs.keys() == cases.keys(), "Missing reference judgments.")
    return refs


def matches(decision, ref):
    return decision["outcome"] == ref["outcome"] and decision["target"] == (ref["target"] or None)


def probe_decision(req, records):
    from guard import ProbeAnchors
    return decide(req, records, ProbeAnchors())


def run_probes(items, records):
    """Change a single field in a private in-memory copy, never inside the archive."""
    by_id = {item["id"]: item for item in items}
    results = []
    for probe in table("probes.csv", "id record field value outcome target rationale"):
        req = by_id[probe["id"]]
        key, field, value = probe["record"], probe["field"], probe["value"]
        require(field in ("first", "last", "status"), f"Unexpected probe field {field}.")
        value = int(value) if field in ("first", "last") else value
        original = [r for r in records if r["id"] == key]
        require(len(original) == 1 and field in original[0] and original[0][field] != value
                and family(original[0]) == family(req), f"Invalid probe for {key}.")
        changed = [dict(r, **{field: value}) if r["id"] == key else r for r in records]
        groups(changed)
        # Hold the hypothetical release observation fixed on both sides.
        before, after = probe_decision(req, records), probe_decision(req, changed)
        results.append({"case": req["id"], "record": key, "field": field,
                        "from": original[0][field], "to": value,
                        "before": before["outcome"], "after": after["outcome"],
                        "target": after["target"], "expected": probe["outcome"],
                        "expectedTarget": probe["target"] or None, "rationale": probe["rationale"],
                        "match": matches(after, probe) and before["outcome"] != after["outcome"]})
    return results


METHODS = {
    "lexical": ("Carry over by text", "Copies the supplied translation for the unchanged label. "
                "Each request supplies one old pair. No action or term records are read."),
    "full": ("Rules on all records", "The same policy scans the full source catalog per decision. "
             "It can cite local record IDs without query receipts."),
    "grouped": ("Plain Python bucket index", "A local dictionary groups the same cards by bucket. "
                "It can narrow the review just as far without producing a query receipt."),
    "archive": ("Rules on retrieved records", "The same policy sees only the archived hits for this family. "
                "The full inventory is checked separately before scoring.")
}


def score(method, trials):
    label, note = METHODS[method]
    totals = {"id": method, "label": label, "note": note, "decisions": len(trials), "correct": 0,
              "reused": 0, "wrongReuse": 0, "unsafe": 0, "human": 0, "inspected": 0, "traced": 0,
              "required": 0, "available": 0, "supported": 0, "complete": 0, "replaced": 0, "blocked": 0}
    for row in trials:
        result, ref = row[method], row["ref"]
        kept = result["outcome"] == "keep"
        required = set(ref["required"])
        supported = required.intersection(result["support"])
        totals["correct"] += matches(result, ref)
        totals["reused"] += kept
        totals["unsafe"] += ref["outcome"] != "keep"
        totals["wrongReuse"] += kept and ref["outcome"] != "keep"
        totals["human"] += result["human"]
        totals["replaced"] += result["outcome"] == "replace"
        totals["blocked"] += result["outcome"] == "block"
        totals["inspected"] += row["counts"][method]
        totals["required"] += len(required)
        totals["available"] += len(required.intersection(row["available"][method]))
        totals["supported"] += len(supported)
        totals["complete"] += required == supported
        totals["traced"] += method == "archive" and required == supported
    return totals


def plain_index(records):
    """Independent local control. No transcript, index file or retrieval output enters this run."""
    family_to_bucket, buckets = {}, {}
    for rec in records:
        bucket = rec["bucket"]
        family_to_bucket[family(rec)] = bucket
        buckets.setdefault(bucket, []).append(rec)
    items = fixed_requests()
    refs = reference(items, records)
    trials, decisions = [], []
    for item in items:
        for req in pair(item):
            key = family_to_bucket[family(req)]
            selected = buckets[key]
            decision = decide(req, selected)
            ref = refs[req["id"], req["version"]]
            available = {r["id"] for r in selected}
            trials.append({"grouped": decision, "ref": ref, "counts": {"grouped": len(selected)},
                           "available": {"grouped": available}})
            decisions.append({"case": req["id"], "version": req["version"], "bucket": key,
                              "inspected": len(selected), "required": ref["required"],
                              "available": sorted(available), "decision": decision,
                              "match": matches(decision, ref)})
    return {"both": score("grouped", trials), "afterOnly": score("grouped", trials[1::2]),
            "queries": 0, "decisions": decisions}


def trial(req, ref, records, archive):
    all_ids = {r["id"] for r in records}
    row = {"req": req, "ref": ref,
           "lexical": {"outcome": "keep", "target": req["old"], "human": False, "support": []},
           "full": decide(req, records), "counts": {"lexical": 0, "full": len(records)},
           "available": {"lexical": set(), "full": all_ids}}
    if archive is not None:
        result, query = review_archive(req, archive)
        retrieved = {h["id"] for h in query["hits"]}
        require(set(ref["required"]) <= retrieved, "A required source is absent from the retrieved records.")
        require(strict_equal(row["full"], result), "Full and retrieved evaluations differ. Inspect the archive.")
        row["archive"], row["query"] = result, query
        row["counts"]["archive"] = len(retrieved)
        row["available"]["archive"] = retrieved
    return row


def evaluate(records, archive=None):
    items = fixed_requests()
    refs = reference(items, records)
    trials = [trial(req, refs[req["id"], req["version"]], records, archive)
              for item in items for req in pair(item)]
    methods = ["lexical", "full"] + (["archive"] if archive is not None else [])
    scores = [score(method, trials) for method in methods]
    fields = ("outcome", "target", "support")
    rows = [{"case": row["req"]["id"], "version": row["req"]["version"],
             "reference": row["ref"]["outcome"], "expectedTarget": row["ref"]["target"],
             "required": row["ref"]["required"],
             **{method: {**{k: row[method][k] for k in fields},
                         "match": matches(row[method], row["ref"])} for method in methods}} for row in trials]
    metrics = {"scenarios": len(items), "decisions": len(trials), "records": len(records),
               "buckets": len(groups(records)), "queries": len(archive["queries"]) if archive else 0,
               "required": scores[-1]["required"], "recovered": scores[-1]["available"] if archive else None,
               "methods": scores, "afterOnly": [score(m, trials[1::2]) for m in methods],
               "note": "Both versions count. Errors among reuses divide wrong carries by all carries. "
                       "A missed stop divides them by cases that should not carry over. "
                       "Inspection counts add records per decision before caching. "
                       "Only the archive supplies query receipts.",
               "replay": ("One saved query per family. Offline checks read the full source inventory, "
                          "image, recorded returns, bundles, verification results and citations. "
                          "The rule checks retrieved cards against separate release observations. No live queries."
                          if archive else "Local evaluation only. No retrieved results or receipts were scored.")}
    report = {"mode": "archive" if archive else "local", "metrics": metrics, "decisions": rows,
              "localProbes": run_probes(items, records)}
    return report, trials


def quality(report):
    return all(m["correct"] == m["complete"] == m["decisions"]
               for m in report["metrics"]["methods"] if m["id"] != "lexical") and all(
                   p["match"] for p in report["localProbes"])


def summarize(hit):
    rec = hit["record"]
    if rec["kind"] == "action":
        lead = rec["surface"]
    else:
        lead = f"“{rec['target']}” · {rec['status']}"
    span = f"v{rec['first']}" if rec["first"] == rec["last"] else f"v{rec['first']}–{rec['last']}"
    return {"id": hit["id"], "objectId": hit["objectId"], "kind": rec["kind"],
            "summary": f"{lead} · {span} · {effect_name(rec)}. {rec['note']}",
            "path": f"domain/records/{hit['id']}.md", "record": rec}


def presentation(row, pin):
    req, decision, ref = row["req"], row["archive"], row["ref"]
    case, at = req["id"], req["version"]
    filename = f"handoff-{case}-v{at}.json"
    return {**decision, "required": ref["required"], "expected": ref["outcome"],
            "match": matches(decision, ref), "handoff": handoff(req, decision, row["query"], pin),
            "handoffFile": filename,
            "handoffCommand": f"python -B domain/review.py verify-handoff {filename} --case {case} --version {at}"}


def showcase(records, archive):
    require(archive is not None, "The presentation requires an actual archive.")
    report, rows = evaluate(records, archive)
    require(quality(report), "Reference check failed. Inspect the benchmark before publishing.")
    stories = load(DOMAIN / "stories.json")
    scenarios = []
    for before, after in zip(rows[::2], rows[1::2]):
        req, q = after["req"], after["query"]
        story = stories[req["id"]]
        require(before["query"]["receipt"] == q["receipt"], "A version pair changed retrieval scope.")
        scenarios.append({**{k: req[k] for k in ("id", "source", "locale", "old", "surface",
                                                 "component", "control", "product")},
                          "title": req["surface"], "bucket": q["bucket"],
                          **{k: story[k] for k in ("topic", "change", "question")},
                          "before": presentation(before, archive["pin"]),
                          "after": presentation(after, archive["pin"]),
                          "evidence": {**{k: q[k] for k in ("bucket", "query", "receipt", "bundle",
                                                             "verify", "cite")}, "count": len(q["hits"]),
                                       "hits": [summarize(h) for h in sorted(q["hits"], key=lambda h: h["id"])]}})
    return {"schema": 1, "mode": "archive", "pin": archive["pin"], "scenarios": scenarios,
            "metrics": report["metrics"],
            "notice": "Saved query results from a synthetic UI catalog. These checks reproduce a review "
                      "decision. They do not establish translation quality or grant permission to publish."}
