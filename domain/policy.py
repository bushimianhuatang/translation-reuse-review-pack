"""Local, deterministic UI terminology policy. There are no example IDs in the rules."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata

DOMAIN = Path(__file__).resolve().parent
ROOT = DOMAIN.parent
FAMILY = ("product", "source", "locale", "component", "control")
KEY = re.compile(r"[a-z][a-z0-9_-]{0,63}")
TOKEN = re.compile(r"\{[A-Za-z_][A-Za-z0-9_]*\}")
BUCKET = re.compile(r"[a-z]{8,24}")


class ReviewError(ValueError):
    """Invalid input or incomplete evidence. Stop before emitting a decision."""


def require(ok, message):
    if not ok:
        raise ReviewError(message)


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"Duplicate JSON key {key!r}.")
        obj[key] = value
    return obj


def reject_number(value):
    raise ReviewError(f"Invalid JSON number {value}.")


def parse(raw, name):
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys,
                          parse_constant=reject_number)
    except (ValueError, RecursionError) as error:
        raise ReviewError(f"{name} needs valid UTF-8 JSON. {error}") from error


def load(path):
    return parse(path.read_bytes(), path.name)


def render(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def exact(obj, fields, label):
    require(type(obj) is dict, f"{label} must be an object.")
    missing, extra = set(fields) - obj.keys(), obj.keys() - set(fields)
    require(not missing and not extra,
            f"{label} has missing fields {sorted(missing)} and unknown fields {sorted(extra)}.")


def text(value, label):
    require(type(value) is str and value and value == value.strip()
            and value.isprintable() and unicodedata.normalize("NFC", value) == value,
            f"{label} needs nonblank printable NFC text without outer spaces.")


def version(value, label):
    require(type(value) is int and 1 <= value <= 2147483647,
            f"{label} must be a positive integer version up to 2147483647.")


def tokens(value):
    rest = TOKEN.sub("", value)
    require("{" not in rest and "}" not in rest, "Use simple named placeholders like {count}.")
    return Counter(TOKEN.findall(value))


def validate_strings(obj, numbers):
    for name, value in obj.items():
        if name in numbers:
            version(value, name)
        else:
            text(value, name)
    require(KEY.fullmatch(obj["id"]), "Use a lowercase ASCII id with letters, digits, '-' or '_'.")
    tokens(obj["source"])
    for name in ("target", "old"):
        if name in obj:
            require(tokens(obj[name]) == tokens(obj["source"]),
                    f"{obj['id']} has a placeholder mismatch in {name}. Preserve names and counts.")


def validate_request(req):
    exact(req, (*FAMILY, "id", "surface", "from", "version", "old"), "Request")
    validate_strings(req, {"from", "version"})
    require(req["from"] <= req["version"], "Target version cannot precede the old version.")
    return req


def requests(data):
    rows = data if type(data) is list else [data]
    require(rows, "Supply at least one review request.")
    for req in rows:
        validate_request(req)
    require(len({r["id"] for r in rows}) == len(rows), "Request IDs must be unique.")
    return rows


def family(obj):
    return tuple(obj[field] for field in FAMILY)


def validate_record(rec):
    require(type(rec) is dict and rec.get("kind") in ("action", "term"),
            "Record kind must be action or term.")
    extra = ("surface",) if rec["kind"] == "action" else ("status", "target")
    exact(rec, (*FAMILY, "id", "bucket", "kind", "scope", "effect", "first", "last", "note", *extra),
          "Source record")
    validate_strings(rec, {"first", "last"})
    require(BUCKET.fullmatch(rec["bucket"]), "A bucket needs 8 to 24 lowercase ASCII letters.")
    require(rec["first"] <= rec["last"], f"{rec['id']} has a reversed version interval.")
    if rec["kind"] == "term":
        require(rec["status"] in ("approved", "revoked", "pending"),
                f"{rec['id']} has an unknown term status.")


def groups(rows):
    """A family cannot be split between queries, even across surfaces or versions."""
    require(rows, "Source inventory is empty.")
    buckets, families, ids = defaultdict(list), {}, set()
    for row in rows:
        validate_record(row)
        key, word = family(row), row["bucket"]
        require(row["id"] not in ids, f"Duplicate record ID {row['id']}.")
        ids.add(row["id"])
        require(families.setdefault(key, word) == word, "One control family spans multiple buckets.")
        require(not buckets[word] or family(buckets[word][0]) == key,
                f"Bucket {word} mixes different control families.")
        buckets[word].append(row)
    return dict(buckets)


def read_records(folder):
    """Build an independent file inventory. A folder listing cannot prove semantic completeness."""
    rows, files = [], {}
    for path in sorted(folder.iterdir()):
        require(path.is_file() and not path.is_symlink() and path.suffix == ".md",
                f"Unexpected source file or directory {path.name}.")
        raw = path.read_bytes()
        rec = parse(raw, path.name)
        validate_record(rec)
        require(path.name == rec["id"] + ".md", f"{path.name} must match the record ID exactly.")
        canonical = (json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
        require(raw == canonical, f"{path.name} needs one compact JSON line, UTF-8, LF, no BOM.")
        rows.append(rec)
        files[rec["id"]] = {"bucket": rec["bucket"], "sha256": sha256(raw).hexdigest()}
    groups(rows)
    return rows, {"schema": 1, "files": files}


def catalog(folder=DOMAIN / "records", inventory=DOMAIN / "inventory.json"):
    rows, actual = read_records(folder)
    expected = load(inventory)
    exact(expected, ("schema", "files"), "Source inventory")
    require(type(expected["schema"]) is int and expected["schema"] == 1
            and type(expected["files"]) is dict, "Unsupported source inventory.")
    left, right = expected["files"], actual["files"]
    changed = sorted(k for k in left.keys() & right.keys() if left[k] != right[k])
    require(left == right, f"Source inventory mismatch. Missing {sorted(left.keys() - right.keys())}, "
            f"unexpected {sorted(right.keys() - left.keys())}, changed {changed}. Check the source files.")
    return rows


def meaning(card):
    return card["scope"], card["effect"]


def effect_name(card):
    return " / ".join(meaning(card))


def current(card, at):
    return card["first"] <= at <= card["last"]


def ids(cards):
    return sorted(c["id"] for c in cards)


def snapshot(req, rows, at):
    """Find one documented action and the live approvals that survive withdrawals."""
    local = [r for r in rows if r["kind"] == "action" and r["surface"] == req["surface"]]
    actions = [a for a in local if current(a, at)]
    support = set(ids(actions or local))
    definitions = {meaning(a) for a in actions}
    terms = [r for r in rows if r["kind"] == "term" and len(definitions) == 1
             and meaning(r) in definitions]
    live = [t for t in terms if current(t, at)]
    veto = {t["target"] for t in live if t["status"] == "revoked"}
    usable = [t for t in live if t["status"] == "approved" and t["target"] not in veto]
    targets = {t["target"] for t in usable}
    # Historical and negative evidence can matter even when a card cannot authorize use today.
    support.update(t["id"] for t in terms if t["first"] <= at or not usable)
    return {"actions": actions, "definitions": definitions, "terms": terms, "live": live,
            "veto": veto, "usable": usable, "targets": targets, "support": support}


def rejection(row, req, state):
    """Explain exclusion from *current* authority, independently of historical relevance."""
    at = req["version"]
    if row["kind"] == "action" and row["surface"] != req["surface"]:
        return f"Describes {row['surface']}, a different location."
    if row["kind"] == "term":
        if len(state["definitions"]) != 1:
            return "No single action has been established for this location and version."
        if meaning(row) not in state["definitions"]:
            return f"Covers {effect_name(row)}, a different action."
    if row["last"] < at:
        return f"Ended at v{row['last']}, before v{at}."
    if row["first"] > at:
        return f"Starts at v{row['first']}, after v{at}."
    if row["kind"] == "action":
        if len(state["definitions"]) > 1:
            return "A second active description gives this control a different effect."
        return None
    if row["status"] == "revoked":
        return "An active withdrawal bars this wording for this effect."
    if row["status"] == "pending":
        if row["target"] in state["veto"]:
            return "An active withdrawal also bars this pending wording."
        return "This proposal still needs approval."
    if row["target"] in state["veto"]:
        return "An active withdrawal overrides this approval for the same wording."
    if len(state["targets"]) > 1:
        return "Another active approval names a different translation."
    return None


LABELS = {"keep": "Keep the old text", "replace": "Recommend a replacement",
          "block": "Block reuse", "review": "Send to review"}


def decide(req, records, anchors=None, *, draft=None):
    """All operational paths check an independent release observation."""
    from guard import apply
    return apply(req, records, _term_decision(req, records), anchors, draft)


def _term_decision(req, records):
    """Evaluate one validated request using exactly the provided, inventory-checked records."""
    validate_request(req)
    rows = sorted((r for r in records if family(r) == family(req)), key=lambda r: r["id"])
    old, start, at = req["old"], req["from"], req["version"]
    was = snapshot(req, rows, start)
    now = snapshot(req, rows, at)
    rejected = [{"id": r["id"], "reason": reason} for r in rows
                if (reason := rejection(r, req, now))]
    action = " ".join(f"{effect_name(a)}. {a['note']}" for a in now["actions"])
    support = sorted(was["support"] | now["support"])

    def result(outcome, code, reason, step, target=None):
        return {"version": at, "outcome": outcome, "label": LABELS[outcome], "code": code,
                "target": target, "reuse": {"keep": "allowed", "review": "held"}.get(outcome, "blocked"),
                "human": outcome in ("review", "block"), "reason": reason,
                "action": action or f"No documented action at v{at} for this location.",
                "next": step, "support": support, "rejected": rejected}

    if not rows:
        return result("review", "unknown-family", "The supplied sources do not cover this control family.",
                      "Check the product, label, locale, component and control. Obtain the missing records.")
    if was["targets"] != {old}:
        return result("review", "history-unproven",
                      f"The supplied records do not establish “{old}” as the unique approved text at v{start}.",
                      "Confirm the old location, behavior, wording and approval before comparing versions.")

    previous = effect_name(was["actions"][0])
    basis = f"At v{start}, “{old}” covered {previous}. "
    if not now["actions"]:
        return result("review", "action-gap",
                      basis + f"The supplied action cards leave {req['surface']} undocumented at v{at}.",
                      "Ask the interface owner for this version's action. Do not infer it from nearby versions.")
    if len(now["definitions"]) > 1:
        return result("review", "action-conflict", basis + "Current descriptions disagree about the action.",
                      "Ask the interface owner to reconcile the overlapping specifications.")
    this = effect_name(now["actions"][0])
    if start == at:
        basis = ""
    elif was["definitions"] != now["definitions"]:
        basis += f"The action is now {this}. "
    else:
        basis += "The action is unchanged. "
    if len(now["targets"]) > 1:
        choices = " and ".join(f"“{t}”" for t in sorted(now["targets"]))
        return result("review", "term-conflict", basis + f"Active approvals disagree between {choices}.",
                      "Have the terminology owner resolve the conflict before using either phrase.")

    if now["targets"]:
        target, = now["targets"]
        approved = ", ".join(ids(now["usable"]))
        if target == old:
            return result("keep", "covered",
                          basis + f"At v{at}, {approved} authorizes “{old}” for {this}.",
                          "Retain the label and its placeholders in the review draft.", old)
        return result("replace", "alternative",
                      basis + f"Only “{target}” is approved for {this} at v{at} ({approved}).",
                      f"Use “{target}” in the review draft. Do not carry over “{old}”.", target)

    if old in now["veto"]:
        return result("block", "withdrawn",
                      basis + f"An effective withdrawal bars “{old}”. No approved alternative remains here.",
                      "Remove the old label from the release draft and obtain a new approval.")
    expired = [t["last"] for t in now["terms"] if t["status"] == "approved"
               and t["target"] == old and t["last"] < at]
    if expired and was["definitions"] == now["definitions"]:
        return result("block", "expired",
                      basis + f"The last applicable approval ended at v{max(expired)}. No renewal covers v{at} here.",
                      "Withhold the old label and request approval for the uncovered version.")
    pending = sorted({t["target"] for t in now["live"] if t["status"] == "pending"})
    if pending:
        proposals = ", ".join(f"“{p}”" for p in pending)
        barred = ", ".join(f"“{p}”" for p in pending if p in now["veto"])
        if barred:
            return result("review", "pending",
                          basis + f"Pending for {this} at v{at} ({proposals}). An active withdrawal also bars {barred}.",
                          "Ask the terminology owner to reconcile the pending and withdrawn entries. Leave the target unset.")
        return result("review", "pending", basis + f"Still awaiting approval for {this} at v{at} ({proposals}).",
                      "Send the proposals to the terminology owner. Leave the target unset.")
    return result("review", "term-gap", basis + f"No supplied approval covers {this} at v{at}.",
                  "Request the applicable term records. A gap in this catalog says nothing about other sources.")
