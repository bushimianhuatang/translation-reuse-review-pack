"""Cross-check saved outputs. This module never launches the search tool or issues receipts."""

from hashlib import sha256
import json
import re

from policy import (ROOT, ReviewError, decide, family, groups, load, parse, require,
                    validate_record)

HEX = re.compile("[0-9a-f]{64}")
OBJECT = re.compile("sha256-[0-9a-f]{64}")
RECEIPT = re.compile("qr_[0-9a-f]{24}")


def strict_equal(a, b):
    """JSON equality that distinguishes true from 1 and ignores object key order."""
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def child(root, name):
    """Open only ordinary files below the supplied evidence directory."""
    require(type(name) is str and name.startswith("evidence/"),
            "Evidence links must start with evidence/.")
    parts = name.split("/")
    require(all(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9._-]*", s) and not s.endswith(".")
                for s in parts), "Unsafe evidence path.")
    path = root
    for segment in parts:
        path = path / segment
        require(not path.is_symlink(), f"Unexpected linked evidence file {name}.")
    require(path.is_file() and path.resolve().is_relative_to((root / "evidence").resolve()),
            f"Missing evidence file {name}.")
    return path


def trace(root, pin, queries):
    """Join saved raw requests and responses by ID, then searches and reads by object ID."""
    def calls(name):
        data = child(root, f"evidence/mcp/{name}.jsonl").read_bytes()
        by_id = {}
        for line in data.splitlines():
            row = parse(line, name)
            if name == "requests" and row.get("method") == "notifications/initialized":
                continue
            key = row["id"]
            require(type(key) is int and key not in by_id and row["jsonrpc"] == "2.0",
                    f"Invalid or repeated message in {name}.")
            by_id[key] = row
        return by_id

    inputs, outputs = calls("requests"), calls("responses")
    require(inputs.keys() == outputs.keys(), "Incomplete saved tool transcript.")
    searches, reads = {}, {}
    for key, request in inputs.items():
        if request["method"] != "tools/call":
            continue
        name = request["params"]["name"]
        if name not in ("knolo_search", "knolo_get"):
            continue
        args = request["params"]["arguments"]
        response = outputs[key]
        result = response["result"]
        data = result["structuredContent"]
        require("error" not in response and not result.get("isError")
                and len(result["content"]) == 1 and result["content"][0]["type"] == "text"
                and strict_equal(parse(result["content"][0]["text"].encode(), name), data),
                f"Conflicting or failed tool response for message {key}.")
        if name == "knolo_search":
            word = args["query"]
            require(word not in searches and args["imageIds"] == ["files"] and type(args["limit"]) is int,
                    "Repeated or misplaced search.")
            searches[word] = (data, args["limit"])
        else:
            oid = args["objectId"]
            require(oid not in reads and data["objectId"] == oid and data["kind"] == "chunk"
                    and args["imageId"] == data["imageId"] == "files"
                    and args["stateRoot"] == data["stateRoot"] == pin["stateRoot"],
                    "Wrong image or object in a saved read.")
            reads[oid] = data
    require(searches.keys() == queries.keys(), "Searches differ from the indexed families.")
    require(reads.keys() == {h["objectId"] for q in queries.values() for h in q["hits"]},
            "Saved reads differ from the indexed object set.")
    return searches, reads


def unique_map(items, field, label):
    require(type(items) is list and items, f"{label} is missing or empty. No decision is available.")
    result = {}
    for row in items:
        require(type(row) is dict and type(row.get(field)) is str, f"{label} has an invalid {field}.")
        key = row[field]
        require(key not in result, f"Duplicate {field} in {label}.")
        result[key] = row
    return result


def check_coverage(expected, received, bucket):
    """The entire frozen bucket is mandatory, including negative and distracting cards."""
    wanted = unique_map(expected, "id", f"Source inventory for {bucket}")
    found = unique_map(received, "id", f"Retrieval for {bucket}")
    diff = sorted(wanted.keys() ^ found.keys())
    require(not diff, f"Incomplete or misplaced retrieval for {bucket}. Check {diff}.")
    for key, row in found.items():
        validate_record(row)
        require(row["bucket"] == bucket and strict_equal(row, wanted[key]),
                f"Retrieved record {key} differs from its frozen source.")


def bind_content(hits, intervals, materialized, expected):
    """Use actual read bytes, since two records can have the same length."""
    recovered = unique_map(materialized, "objectId", "Recovered contents")
    returned = unique_map(intervals, "objectId", "Returned ranges")
    by_id = {row["id"]: row for row in expected}
    require(hits.keys() == returned.keys() == recovered.keys(),
            "Hit objects, returned ranges and recovered objects differ.")
    for oid, hit in hits.items():
        material = recovered[oid]
        content = material.get("content")
        require(type(content) is str, f"Missing text for {oid}.")
        raw = content.encode("utf-8")
        for source in (returned[oid], material):
            require(type(source["start"]) is int and source["start"] == 0
                    and type(source["end"]) is int and source["end"] == len(raw),
                    f"Incomplete recorded range for {oid}.")
        source = by_id[hit["id"]]
        require(strict_equal(parse(raw, hit["id"]), hit["record"])
                and raw == (json.dumps(source, ensure_ascii=False, separators=(",", ":")) + "\n").encode(),
                f"Object {oid} does not hold the indexed content for {hit['id']}.")


def verify_query(root, q, pin, expected, transcript, policy, policy_root):
    """Bind one archived query to one complete family, its verify result and its citation."""
    word, receipt = q["bucket"], q["receipt"]
    require(q["query"] == word and RECEIPT.fullmatch(receipt),
            f"Wrong search word or receipt ID for {word}.")
    hits = unique_map(q["hits"], "objectId", f"Hits for {word}")
    for oid, hit in hits.items():
        require(OBJECT.fullmatch(oid) and hit["id"] == hit["record"]["id"],
                f"Invalid indexed object for {word}.")
    check_coverage(expected, [h["record"] for h in hits.values()], word)

    bundle_bytes = child(root, q["bundle"]).read_bytes()
    bundle = parse(bundle_bytes, q["bundle"])
    verify = load(child(root, q["verify"]))
    cite = load(child(root, q["cite"]))
    pack = {"byteSha256": pin["sha256"], "stateRoot": pin["stateRoot"]}
    raw = bundle["receipt"]
    result, auth = raw["queryResult"], raw["authorization"]
    require(bundle["version"] == "knolo-receipt-bundle-v1"
            and bundle["type"] == raw["version"] == "openclaw-knolo-query-v1"
            and all(v[k] == value for v in (bundle["pack"], raw, verify, cite["pack"])
                    for k, value in pack.items())
            and result["stateRoot"] == auth["stateRoot"] == pin["stateRoot"],
            f"Archive version or image mismatch for {word}.")
    require(raw["receiptId"] == verify["receiptId"] == receipt
            and verify["version"] == bundle["version"] and verify["type"] == bundle["type"]
            and verify["ok"] is True and verify["decision"] == auth["decision"] == "allow"
            and verify["integrity"] == "record-and-replay"
            and auth["principal"] == verify["principal"] == bundle["principal"]
            and auth["policyRoot"] == policy_root and strict_equal(bundle["policy"], policy)
            and auth["action"] == "query" and auth["deniedHits"] == []
            and result["planRoot"] == auth["planRoot"],
            f"Receipt, authorization or saved verification mismatch for {word}.")
    require(cite["version"] == "knolo-verified-answer-v1"
            and cite["bundleSha256"] == "sha256-" + sha256(bundle_bytes).hexdigest(),
            f"The citation belongs to a different bundle for {word}.")
    plan = result["plan"]
    require(raw["query"] == word and raw["match"] == "all"
            and plan["source"] == "knowledge-image-v5" and plan["kind"] == "chunk"
            and plan["textQuery"]["mode"] == "all"
            and [t["text"] for t in plan["textQuery"]["terms"]] == [word]
            and type(raw["hitCount"]) is int and raw["hitCount"] == len(hits),
            f"Archived query or count mismatch for {word}.")
    for entries in (result["hits"], auth["allowedHits"]):
        present = unique_map(entries, "objectId", f"Recorded hits for {word}")
        require(hits.keys() == present.keys() and all(h["kind"] == "chunk" for h in entries),
                f"Authorization or result objects differ from the index for {word}.")
    searches, reads = transcript
    search, limit = searches[word]
    require(type(plan["limit"]) is int and plan["limit"] == limit >= len(hits),
            f"Recorded search limit differs from the plan or result count for {word}.")
    details = {"receiptId": receipt, "stateRoot": pin["stateRoot"], "imageId": raw["imageId"],
               "planRoot": result["planRoot"], "resultRoot": result["resultRoot"], "match": "all"}
    found = unique_map(search["hits"], "objectId", f"Search results for {word}")
    require(raw["imageId"] == "files" and search["receipts"] == [details] and found.keys() == hits.keys(),
            f"Saved search receipt or hits differ for {word}.")
    for oid, match in found.items():
        require(all(match[k] == v for k, v in details.items()) and match["kind"] == "chunk"
                and match["excerpt"] == reads[oid]["content"]
                and all(strict_equal(match[k], reads[oid][k]) for k in ("start", "end")),
                f"Search excerpt and saved read disagree for {oid}.")
    bind_content(hits, raw["returned"], [reads[oid] for oid in hits], expected)


def read_archive(records, root=ROOT):
    """Load a full inspected snapshot or reject it. There is no source-only fallback."""
    try:
        index = load(child(root, "evidence/index.json"))
        require(type(index["schema"]) is int and index["schema"] == 1, "Unsupported archive schema.")
        pin = {k: index["pin"][k] for k in ("sha256", "stateRoot")}
        require(HEX.fullmatch(pin["sha256"]) and OBJECT.fullmatch(pin["stateRoot"]),
                "Invalid archive pin.")
        frozen = groups(records)
        queries = unique_map(index["queries"], "bucket", "Archived queries")
        require(queries.keys() == frozen.keys(), "Archived query buckets differ from the source inventory.")
        unique_map(index["queries"], "receipt", "Archived queries")
        image = child(root, "evidence/files.v5")
        require(sha256(image.read_bytes()).hexdigest() == pin["sha256"], "V5 byte digest mismatch.")
        pins = load(child(root, "evidence/pin.json"))
        policy = load(child(root, "evidence/policy.json"))
        checked = load(child(root, "evidence/verify-v5.json"))
        require(all(pins[k] == v for k, v in pin.items()) and checked["verified"] is True
                and checked["version"] == 5 and checked["format"] == "v5-knowledge-image"
                and checked["stateRoot"] == pin["stateRoot"] and checked["commitDigest"] == pins["commitDigest"],
                "Saved image verification differs from the index.")
        expected = {"records/" + rec["id"] + ".md": sha256((json.dumps(
            rec, ensure_ascii=False, separators=(",", ":")) + "\n").encode()).hexdigest() for rec in records}
        require(pins["inputs"] == expected, "Image input hashes differ from the catalog.")
        transcript = trace(root, pin, queries)
        for word, q in queries.items():
            verify_query(root, q, pin, frozen[word], transcript, policy, pins["policyRoot"])
        objects = [h for q in queries.values() for h in q["hits"]]
        unique_map(objects, "objectId", "Combined retrieved objects")
        return {"pin": pin, "queries": queries}
    except (TypeError, KeyError, AttributeError, IndexError) as error:
        raise ReviewError(f"Invalid or incomplete evidence structure ({error}). No decision issued.") from error


def review_archive(req, archive, receipt=None):
    queries = archive["queries"].values()
    matches = [q for q in queries if family(q["hits"][0]["record"]) == family(req)]
    require(len(matches) == 1,
            "No unique archived query covers this control family. This cannot establish a lack of approval.")
    query, = matches
    require(receipt is None or receipt == query["receipt"], "The receipt belongs to a different request family.")
    # Source files establish completeness. Only the retrieved payload enters the business rule.
    return decide(req, [h["record"] for h in query["hits"]]), query


def provenance(query):
    from guard import digest
    return {**{k: query[k] for k in ("bucket", "query", "receipt", "bundle", "verify", "cite")},
            "evidenceDigest": digest(dict(query, hits=sorted(query["hits"], key=lambda h: h["id"])))}


def handoff(req, decision, query, pin):
    from guard import digest
    objects = {hit["id"]: hit["objectId"] for hit in query["hits"]}
    return {"schema": 1, "kind": "translation-reuse-handoff", "request": req,
            "bucket": query["bucket"], "receipt": query["receipt"], "pin": pin,
            **{k: decision[k] for k in ("outcome", "target", "reuse", "human", "code", "support")},
            "objects": {key: objects[key] for key in decision["support"]},
            "guard": decision["guard"], "decisionDigest": digest(decision),
            "evidenceDigest": provenance(query)["evidenceDigest"]}


def check_handoff(supplied, req, archive):
    """The caller selects the expected request independently of the document."""
    decision, query = review_archive(req, archive)
    authentic = handoff(req, decision, query, archive["pin"])
    require(type(supplied) is dict and supplied.keys() == authentic.keys(), "Handoff fields differ.")
    for key in authentic:
        require(strict_equal(supplied[key], authentic[key]),
                f"Handoff mismatch in {key}. Check the requested case, version and archive.")
    return decision
