"""Compare exact release observations before returning a terminology decision.

A trusted reviewer supplies the history and, when present, review-register
digests separately. Hashes detect substitution against those anchors. They
cannot authenticate a reviewer or detect replacement of all trust anchors.
"""

from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
from types import MappingProxyType

from policy import (DOMAIN, KEY, current, exact, family, ids, load, meaning, parse,
                    render, require, snapshot, text, validate_record, version)

HISTORY_SHA = "3a34044a3598bd9a2799141573fb25ef81e521c012f8e9c5cab0589be1fd4f13"
PROBE_SHA = "9e4a4b32c32dc6935321ef148dc1682adf8fd81217822fce75a017ba7025170c"
HEX = re.compile("[a-f0-9]{64}")


def digest(obj):
    data = json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return sha256(data.encode("utf-8")).hexdigest()


def pinned(path, expected):
    require(isinstance(path, Path) and not path.is_symlink(), "Use a regular file as the review source.")
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, f"{path.name} differs from its independent SHA-256 pin.")
    return raw


def location(row, at):
    return (*family(row), row["surface"], at)


def capture(item):
    exact(item, ("version", "card"), "Release capture")
    card, at = item["card"], item["version"]
    validate_record(card)
    version(at, "capture version")
    require(card["kind"] == "action" and current(card, at), "A release capture needs an in-range action.")
    return location(card, at), card


@lru_cache(maxsize=4)
def history_index(raw):
    data = parse(raw, "Release history")
    exact(data, ("schema", "captures"), "Release history")
    require(type(data["schema"]) is int and data["schema"] == 1
            and type(data["captures"]) is list and data["captures"], "Invalid release history.")
    result, observed = {}, set()
    for item in data["captures"]:
        key, card = capture(item)
        require(key not in result, "Two historical observations claim the same control and version.")
        identity = (item["version"], card["id"])
        require(identity not in observed, "One action ID is repeated within a release.")
        observed.add(identity)
        result[key] = MappingProxyType(card)
    return MappingProxyType(result)


def register(raw):
    data = parse(raw, "Review register")
    exact(data, ("schema", "revision", "reviews"), "Review register")
    require(type(data["schema"]) is int and data["schema"] == 1 and type(data["reviews"]) is list,
            "Invalid review register.")
    version(data["revision"], "register revision")
    entries = {}
    for item in data["reviews"]:
        exact(item, ("request", "from", "version", "pair", "state", "validThrough",
                     "kind", "role", "reason"), "Review entry")
        for field in ("from", "version", "validThrough"):
            version(item[field], field)
        for field in ("request", "pair", "reason"):
            text(item[field], field)
        require(item["kind"] == "copy-edit" and item["role"] == "language-owner"
                and item["state"] in ("confirmed", "pending", "withdrawn")
                and KEY.fullmatch(item["request"]) and HEX.fullmatch(item["pair"])
                and item["from"] < item["version"], "Invalid copy-edit review.")
        key = item["request"]
        require(key not in entries, "Multiple current reviews for one request. Reconcile them first.")
        entries[key] = MappingProxyType(item)
    return MappingProxyType(entries)


class Anchors:
    """A version-specific snapshot and the current independently pinned register."""

    def __init__(self, history=DOMAIN / "history.json", history_sha=HISTORY_SHA,
                 confirmations=None, confirmations_sha=None):
        self.history = history_sha
        self.captures = history_index(pinned(history, history_sha))
        require((confirmations is None) == (confirmations_sha is None),
                "Supply the review register and its current independent SHA-256 together.")
        self.reviews = register(pinned(confirmations, confirmations_sha)) if confirmations else {}
        self.register = confirmations_sha

    @property
    def captures(self):
        return self._captures

    @captures.setter
    def captures(self, observations):
        # The hypothetical and renamed experiments also install complete observation sets.
        by_id = {(key[-1], card["id"]): card for key, card in observations.items()}
        require(len(by_id) == len(observations), "One action ID is repeated within a release.")
        self._captures = observations
        self.by_id = MappingProxyType(by_id)

    def observation(self, req, at):
        card = self.captures.get(location(req, at))
        return dict(card) if card else None


class ProbeAnchors(Anchors):
    """One independently specified, hypothetical observation for the local probe table only."""

    def __init__(self):
        super().__init__()
        observation = parse(pinned(DOMAIN / "probe-observation.json", PROBE_SHA), "Probe observation")
        key, card = capture(observation)
        require(key not in self.captures, "A probe cannot overwrite a historical observation.")
        self.captures = {**self.captures, key: card}
        self.history = digest([self.history, PROBE_SHA])


def active(rows, req, at):
    return [r for r in rows if r["kind"] == "action" and r["surface"] == req["surface"] and current(r, at)]


def agrees(row, frozen, earlier):
    # Both releases are already checked for inclusion. Only the earlier
    # record may have had its interval revised while retaining that release.
    if earlier:
        return all(row.get(k) == v for k, v in frozen.items() if k not in ("first", "last"))
    return row == frozen


def id_conflicts(rows, anchors, start, end):
    """Look up every active ID in this family against the entire pinned release."""
    conflicts = []
    for at in dict.fromkeys((start, end)):
        for row in rows:
            if not current(row, at):
                continue
            frozen = anchors.by_id.get((at, row["id"]))
            if frozen is not None and not agrees(row, frozen, at != end):
                conflicts.append({"version": at, "id": row["id"], "frozen": dict(frozen), "working": dict(row)})
    return conflicts


def term_facts(req, rows):
    """Keep simultaneous facts visible even when one finding takes precedence."""
    now = snapshot(req, rows, req["version"])
    related = {"pending": ids(t for t in now["live"] if t["status"] == "pending"),
               "withdrawn": ids(t for t in now["live"] if t["status"] == "revoked"),
               "ended": ids(t for t in now["terms"] if t["status"] == "approved"
                            and t["target"] == req["old"] and t["last"] < req["version"]),
               "competing": ids(now["usable"]) if len(now["targets"]) > 1 else []}
    return {name: values for name, values in related.items() if values}


def apply(req, records, decision, anchors=None, draft=None):
    """A change check can withhold a proposed target. It can never supply one."""
    if anchors is None:
        anchors = Anchors()
    rows = sorted((r for r in records if family(r) == family(req)), key=lambda r: r["id"])
    start, end = req["from"], req["version"]
    past, present = active(rows, req, start), active(rows, req, end)
    baseline = anchors.observation(req, start)
    witness = anchors.observation(req, end)
    # Compare the actual input record to the target snapshot. A proposed note
    # is a separate local overlay, never the frozen observation or its substitute.
    recorded = present[0] if len(present) == 1 else None
    entry = anchors.reviews.get(req["id"])
    if draft is not None:
        text(draft, "Current working description")
        require(start < end and len(present) == 1, "A draft needs a unique new action.")
        present = [dict(present[0], note=draft)]
    state = {"history": anchors.history, "register": anchors.register, "confirmation": None,
             "termPolicy": {k: decision[k] for k in ("outcome", "code")},
             "pair": digest({"request": req, "history": anchors.history, "cards": rows, "draft": draft}),
             "before": baseline, "expectedAfter": witness,
             "after": dict(present[0]) if len(present) == 1 else None}
    if draft is not None:
        state["draft"] = draft
    if entry:
        state["submittedReview"] = dict(entry)
    conflicts = id_conflicts(rows, anchors, start, end)
    if conflicts:
        state["identityConflicts"] = conflicts
    # Policy returns fresh dictionaries. Never mutate a card, request or frozen capture.
    result = dict(decision, guard=state)
    if decision["human"]:
        facts = state["termFacts"] = term_facts(req, rows)
        if len(facts) > 1:
            result["reason"] += " Term records · " + " · ".join(
                f"{key} {', '.join(keys)}" for key, keys in facts.items()) + "."
        if len(past) != 1 or len(present) != 1 or past[0]["note"] != present[0]["note"]:
            result["reason"] = result["reason"].replace("The action is unchanged.",
                                                       "The recorded action keys are unchanged.")

    def hold(status, reason):
        state.update(status=status, reason=reason)
        if not decision["human"]:
            result.update(outcome="review", code=status, label="Send to review", target=None, reuse="held",
                          human=True, reason=reason, next="Check the release descriptions with the interface owner. "
                          "Record a copy edit only for unchanged behavior. Otherwise update the action and term.")
        else:
            # Preserve an existing withdrawal, expiry, conflict or gap and its reason.
            result["reason"] += " " + reason
        return result

    if len(past) != 1 or len(present) != 1:
        return hold("action-unresolved", "Each release needs exactly one action at this location.")
    before, after = past[0], present[0]
    if baseline is not None and not agrees(before, baseline, start != end):
        return hold("history-replaced", "The old action in the working list differs from the frozen release.")
    if witness is not None and witness != recorded:
        return hold("target-replaced", "The working target action differs from its frozen observation. "
                    "Reconcile the release records before reviewing any wording.")
    if conflicts:
        names = ", ".join(f"{c['id']} at v{c['version']}" for c in conflicts)
        hold("action-id-conflict", f"The working inventory conflicts with frozen action records for {names}.")
        if not decision["human"]:
            result["next"] = "Reconcile the action IDs and control locations with the release owner before reviewing wording."
        return result
    if baseline is None:
        return hold("history-missing", "No independent historical observation covers this control and version.")
    if start != end and before["id"] == after["id"] and witness is None:
        return hold("shared-action", "One card spans the releases without a separate matching observation at the target.")
    if draft is not None:
        result["action"] = f"{after['scope']} / {after['effect']}. {draft}"
    if start == end:
        state["status"] = "baseline"
    elif meaning(before) != meaning(after):
        state["status"] = "new-meaning"
    elif before["note"] == after["note"]:
        state["status"] = "unchanged"
    else:
        if entry is None:
            return hold("description-changed", "The description changed under the same action keys. "
                        "The old wording needs a meaning check.")
        if (entry["from"], entry["version"], entry["pair"]) != (start, end, state["pair"]):
            return hold("confirmation-stale", "The copy-edit review belongs to a different version or input.")
        if entry["validThrough"] < end or entry["state"] != "confirmed":
            return hold("confirmation-inactive", f"The review is {entry['state']} with a limit of "
                        f"v{entry['validThrough']}. It is inactive for this release.")
        if decision["human"]:
            return hold("term-unresolved", "A copy-edit review cannot supply a missing term approval.")
        state.update(status="confirmed", confirmation=digest(dict(entry)))
        result["reason"] = "The language owner confirmed a copy edit for this exact pair. " + result["reason"]
    return result


def add_options(parser, local):
    if local:
        parser.add_argument("--history", type=Path, help="Independent earlier release captures, kept by the release owner.")
        parser.add_argument("--history-sha256", help="Expected digest obtained separately from that owner.")
        parser.add_argument("--confirmations", type=Path, help="Explicit copy-edit reviews from the language owner.")
        parser.add_argument("--confirmations-sha256", help="Current register digest from that owner, never from the draft.")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--save-report", type=Path, help="Write the full reviewed JSON to a new file.")
    output.add_argument("--verify-report", type=Path, help="Compare with a fresh review of these independent inputs.")


def options(args):
    if getattr(args, "history", None) is None:
        require(getattr(args, "history_sha256", None) is None, "A history pin needs a file.")
        return Anchors(confirmations=getattr(args, "confirmations", None),
                       confirmations_sha=getattr(args, "confirmations_sha256", None))
    require(args.history_sha256, "Supply a separate trusted --history-sha256 for custom history.")
    return Anchors(args.history, args.history_sha256, args.confirmations, args.confirmations_sha256)


def report_io(args, report):
    if args.verify_report:
        require(digest(load(args.verify_report)) == digest(report),
                "Report mismatch. Check the requests, cards, releases, reviews and evidence.")
    if args.save_report:
        with args.save_report.open("xb") as output:
            output.write(render(report).encode("utf-8"))
