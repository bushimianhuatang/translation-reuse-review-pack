"""Build the single-file review from the checked local archive and presentation."""

import argparse
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile


DEMO = Path(__file__).resolve().parent
ROOT = DEMO.parent
PAGE = ROOT / "index.html"
sys.dont_write_bytecode = True


def need(ok, why):
    if not ok:
        raise ValueError(why)


def plain(p):
    try:
        attributes = getattr(p.lstat(), "st_file_attributes", 0)
    except FileNotFoundError:
        attributes = 0
    need(not p.is_symlink() and not attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
         f"Linked input rejected ({p.name}).")
    return p


def inputs():
    """Stay inside the pack, even if a supplied path was replaced by a link."""
    for directory in ("domain", "evidence", "demo"):
        base = plain(ROOT / directory)
        need(base.is_dir(), f"Missing {directory} directory.")
        for here, dirs, files in os.walk(base, followlinks=False):
            for part in dirs + files:
                plain(Path(here) / part)


def read(path):
    file = ROOT
    need(isinstance(path, str) and re.fullmatch(r"(?:[a-zA-Z0-9][a-zA-Z0-9_.-]*/)*[a-zA-Z0-9][a-zA-Z0-9_.-]*", path),
         "Unexpected relative path.")
    for part in path.split("/"):
        file = plain(file / part)
    need(file.is_file() and file.stat().st_size <= 8 * 1024 * 1024, f"Missing or oversized {path}.")
    return file.read_bytes().decode("utf-8")


def local_tests(records, cases):
    """Rerun each declared intervention on the source catalog in memory.

    Only the measured policy result goes into the hypothetical view.
    The reference fields in the probe table serve as checks, never as UI data.
    """
    from archive import strict_equal
    from benchmark import fixed_requests, probe_decision, run_probes
    from policy import decide, groups, parse

    requests = fixed_requests()
    observation = parse(read("domain/probe-observation.json").encode(), "probe-observation.json")
    by_case = {c["id"]: c for c in cases}
    by_request = {r["id"]: r for r in requests}
    tests = {}
    for probe in run_probes(requests, records):
        key, record_id, field = probe["case"], probe["record"], probe["field"]
        need(key in by_case and key in by_request and key not in tests, "Missing or ambiguous probe case.")
        case, req = by_case[key], by_request[key]
        saved = case["after"]
        need(strict_equal(saved["handoff"]["request"], req), "Probe is for a different request.")
        original = [r for r in records if r["id"] == record_id]
        hit = [h for h in case["evidence"]["hits"] if h["id"] == record_id]
        need(len(original) == len(hit) == 1 and strict_equal(original[0], hit[0]["record"]),
             "Probe record does not match a retrieved source.")
        need(field in ("status", "first", "last") and field in original[0]
             and strict_equal(original[0][field], probe["from"])
             and not strict_equal(probe["from"], probe["to"]), "Invalid probe field or value.")
        changed = [dict(r, **{field: probe["to"]}) if r["id"] == record_id else r for r in records]
        groups(changed)
        recorded = decide(req, records)
        need(strict_equal(recorded, {k: saved[k] for k in recorded}),
             "The local baseline and archived decision disagree.")
        # The separate probe history is held fixed across both runs. Where it
        # includes a hypothetical observation, it must never enter a handoff.
        before, after = probe_decision(req, records), probe_decision(req, changed)
        need(all(strict_equal(before[k], recorded[k]) for k in ("outcome", "target", "label", "reason")),
             "The displayed baseline would differ from the unchanged test input.")
        need(probe["match"] is True and probe["before"] == before["outcome"]
             and before["outcome"] != after["outcome"] == probe["after"] == probe["expected"]
             and strict_equal(after["target"], probe["target"])
             and strict_equal(after["target"], probe["expectedTarget"]),
             "A local test does not reproduce the expected change.")
        tests[key] = {
            "case": key, "version": req["version"], "record": record_id, "field": field,
            "from": original[0][field], "to": probe["to"],
            "result": {k: after[k] for k in ("outcome", "label", "target", "reason")},
        }
        if record_id == observation["card"]["id"]:
            need(req["version"] == observation["version"] and
                 strict_equal(observation["card"], dict(original[0], **{field: probe["to"]})) and
                 strict_equal(observation["card"], after["guard"]["after"]) and
                 all(strict_equal(observation["card"], d["guard"]["expectedAfter"]) for d in (before, after))
                 and recorded["guard"]["expectedAfter"] is None,
                 "The hypothetical observation does not match the proposed action.")
            tests[key]["observation"] = observation
    return tests


def checked_changes(archive):
    """The published changes must exactly reproduce the local decision run."""
    from archive import strict_equal
    from changes import build
    from policy import parse

    printed = parse(read("domain/changes.json").encode(), "changes.json")
    checked = build(archive)
    need(strict_equal(printed, checked), "Stale action changes. Run the changes build and check.")
    required = {"load-stale", "load-rescoped", "remove-stale", "remove-rescoped",
                "polish-held", "polish-cleared", "polish-stale", "bulletin-draft"}
    rows = checked["scenarios"]
    need(checked["schema"] == 1 and len(rows) == len(required)
         and {s["id"] for s in rows} == required, "Missing or ambiguous action changes.")
    for scene in rows:
        key, at = scene["id"], scene["version"]
        name = f"change-{key}-v{at}.json"
        command = f"python -B domain/changes.py verify-handoff {name} --case {key} --version {at}"
        need(type(at) is int and 0 < scene["from"] < at and scene["handoffFile"] == name
             and scene["handoffCommand"] == command, "Invalid action change verifier anchors.")
        records = {r["id"]: r for r in scene["records"]}
        d = scene["decision"]
        handoff = scene["handoff"]
        need(handoff["case"] == key and handoff["request"]["version"] == at == d["version"]
             and all(strict_equal(handoff[k], d[k]) for k in ("outcome", "target", "code", "support", "guard"))
             and strict_equal(handoff["evidence"], scene["evidence"])
             and all(strict_equal(d["guard"][k], scene[k]) for k in ("before", "after")),
             "Changed action, decision and handoff disagree.")
        need(len(records) == len(scene["records"]) and records and d["guard"]["status"]
             and set(d["support"]) <= set(records), "Incomplete change history.")
        if key == "bulletin-draft":
            proof = scene["evidence"]
            q = archive["queries"][proof["bucket"]]
            need(scene["mode"] == "archive+draft" and strict_equal(handoff["pin"], archive["pin"]) and
                 all(proof[field] == q[field] for field in ("query", "receipt", "bundle", "verify", "cite"))
                 and strict_equal(records, {h["id"]: h["record"] for h in q["hits"]}),
                 "The local draft must retain its original family and receipt.")
        else:
            need(scene["mode"] == "local" and scene["evidence"] is None and handoff["pin"] is None,
                 "A standalone local comparison cannot carry query evidence.")
    return checked


def change_sources(scenes):
    """Keep the original observations and approvals separate from the variants."""
    from archive import strict_equal
    from policy import parse

    def document(name):
        return parse(read("domain/work/" + name).encode(), name)

    variants = {row["id"]: row for row in document("variants.json")}
    reviews = {row["request"]: row for row in document("confirmed.json")["reviews"]}
    local = document("history.json")["captures"]
    saved = parse(read("domain/history.json").encode(), "history.json")["captures"]
    observations = {}
    sources = {}
    for s in scenes:
        history = local if s["mode"] == "local" else saved
        matches = [capture for capture in history if capture["version"] == s["from"]
                   and strict_equal(capture["card"], s["before"])]
        need(len(matches) == 1, "The original observation cannot be identified.")
        observations[s["id"]] = matches[0]
        if s["mode"] != "local":
            continue
        spec = variants[s["id"]]
        for r in s["records"]:
            if strict_equal(r, spec.get("term")) or strict_equal(r, spec.get("update")):
                continue
            key = r["id"]
            raw = read(f"domain/work/cards/{key}.md")
            need(strict_equal(json.loads(raw), r), "Source card differs from the saved comparison.")
            sources[key] = raw
        if s["confirmation"]:
            entry = reviews[spec["request"]]
            need(entry["reason"] == s["confirmation"]["reason"] and entry["state"] == s["confirmation"]["status"],
                 "The displayed confirmation differs from the register.")
    return {"cards": sources, "variants": variants, "reviews": reviews, "observations": observations}


def payload():
    inputs()
    # These project modules are pure Python. They read archived files and apply
    # the same policy used by the CLI. They never start the retrieval tools.
    sys.path.insert(0, str(ROOT / "domain"))
    from archive import read_archive, strict_equal
    from benchmark import plain_index, showcase
    from policy import catalog, parse

    supplied = parse(read("domain/showcase.json").encode(), "showcase.json")
    records = catalog()
    # The independent index control sees the local source cards only.
    control = plain_index(records)
    archive = read_archive(records)
    checked = showcase(records, archive)
    need(strict_equal(supplied, checked), "Stale or inconsistent showcase. Run the domain build and check.")
    need(supplied["schema"] == 1 and supplied["mode"] == "archive", "Unsupported display format.")
    need(supplied["pin"] == archive["pin"], "Presentation is for a different archive.")
    cases = supplied["scenarios"]
    need(any(case["id"] == "editor" for case in cases), "The opening case is missing.")
    need({case["bucket"] for case in cases} == set(archive["queries"]), "Unrepresented query.")
    need(len(cases) == supplied["metrics"]["scenarios"], "Scenario count differs.")
    raw = {}
    for bucket, q in archive["queries"].items():
        group = {}
        for part in ("bundle", "verify", "cite"):
            path = q[part]
            need(path == f"evidence/{part}/{q['receipt']}.json", "Misplaced receipt output.")
            group[part] = read(path)
        report = json.loads(group["verify"])
        citation = json.loads(group["cite"])
        need(report["ok"] is True and report["receiptId"] == q["receipt"], "Verification mismatch.")
        need(citation["bundleSha256"] == "sha256-" + sha256(group["bundle"].encode()).hexdigest(),
             "Citation does not cover these exact bytes.")
        group["sources"] = {}
        for hit in q["hits"]:
            text = read(f"domain/records/{hit['id']}.md")
            need(strict_equal(json.loads(text), hit["record"]), "Source and retrieved record differ.")
            group["sources"][hit["id"]] = text
        raw[bucket] = group

    for case in cases:
        key = case["id"]
        need(re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", key), "Invalid case key.")
        need(0 < case["before"]["version"] < case["after"]["version"], "Invalid version pair.")
        for side in ("before", "after"):
            decision = case[side]
            at = decision["version"]
            name = f"handoff-{key}-v{at}.json"
            command = f"python -B domain/review.py verify-handoff {name} --case {key} --version {at}"
            need(name == decision["handoffFile"] and command == decision["handoffCommand"],
                 "Download and independent verifier anchors differ.")
            handoff = decision["handoff"]
            need(handoff["request"]["id"] == key and handoff["request"]["version"] == at
                 and handoff["receipt"] == case["evidence"]["receipt"], "Wrong handoff.")
    need(control["queries"] == 0 and len(control["decisions"]) == supplied["metrics"]["decisions"],
         "The plain index control must cover the same decisions without archived queries.")
    changes = checked_changes(archive)
    return dict(supplied, raw=raw, localTests=local_tests(records, cases), changes=changes,
                changeSources=change_sources(changes["scenarios"]),
                plainIndex={k: control[k] for k in ("both", "afterOnly", "queries")})


def inline_data(data):
    """Serialize JSON as a single JS string. No data is interpreted as markup."""
    text = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    need(not re.search(r"(?i)\b(?:[a-z]|file|https?):[\\/]|[/\\](?:home|users)[/\\]", text),
         "The archive contains machine-specific or external paths.")
    js_string = json.dumps(text, ensure_ascii=False)
    for char in "<>&\u2028\u2029":
        js_string = js_string.replace(char, f"\\u{ord(char):04x}")
    return js_string


def csp_hash(text):
    return "sha256-" + base64.b64encode(sha256(text.encode()).digest()).decode("ascii")


def assemble(data):
    def template(name):
        return read("demo/" + name).replace("\r\n", "\n").replace("\r", "\n")
    shell = template("shell.html.in")
    style = template("layout.css")
    script = template("review.js")
    need(script.count("// @JOURNEY@") == 1, "Expected one action changes slot.")
    script = script.replace("// @JOURNEY@", template("journey.js").rstrip())
    need(script.count('"@DATA@"') == 1, "Expected one data slot.")
    need(script.rstrip().endswith("})();") and script.index("let data, cases") < script.index("try { start();"),
         "Incomplete page script.")
    script = script.replace('"@DATA@"', inline_data(data))
    need("</script" not in script.lower() and "</style" not in style.lower(), "Invalid embedded asset.")
    slots = {"@SCRIPT@": script, "@STYLE@": style,
             "@SCRIPT-HASH@": csp_hash(script), "@STYLE-HASH@": csp_hash(style)}
    need(all(shell.count(k) == 1 for k in slots), "Unexpected template slots.")
    html = re.sub("|".join(map(re.escape, slots)), lambda m: slots[m.group(0)], shell)
    return html.encode("utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="compare the existing page without writing")
    args = cli.parse_args()
    try:
        page = assemble(payload())
        plain(PAGE)
        if args.check:
            need(PAGE.is_file() and PAGE.read_bytes() == page, "Page missing or stale.")
        else:
            with tempfile.NamedTemporaryFile(dir=DEMO, delete=False, suffix=".tmp") as tmp:
                tmp_name = Path(tmp.name)
                try:
                    tmp.write(page)
                except BaseException:
                    tmp.close()
                    tmp_name.unlink(missing_ok=True)
                    raise
            try:
                tmp_name.replace(PAGE)
            finally:
                tmp_name.unlink(missing_ok=True)
        print(("Checked" if args.check else "Built"), "index.html", len(page), "bytes", sha256(page).hexdigest())
        return 0
    except (OSError, ValueError, ImportError, TypeError, AttributeError, RecursionError, KeyError, IndexError) as exc:
        print(f"Review unavailable. {exc}\nNo page issued. Disregard any older index.html.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
