"""Adversarial examples for release history and copy-edit decisions. All data is fictional."""

import copy
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

import archive
import batch
import benchmark
import changes
import guard
from policy import (DOMAIN, ReviewError, _term_decision, catalog, decide, family,
                    groups, load, render, requests, snapshot)

EXPERIMENT = DOMAIN.parent / "experiments/history.json"
EXPERIMENT_SHA = "a75e6ac7e7b04ea9e575e4a9cec920d473995ad4d6f5e71ef06a55474051d075"


def keyed(cards):
    return {c["id"]: c for c in cards}


def fixture(request_id):
    req = keyed(requests(load(changes.WORK / "requests.json")))[request_id]
    cards = catalog(changes.WORK / "cards", changes.WORK / "inventory.json")
    return req, [r for r in cards if family(r) == family(req)]


def synthetic_review(entry):
    """An in-memory negative fixture with a separately specified register and pin."""
    page = DOMAIN / "synthetic-register.json"
    raw = render(dict(schema=1, revision=2, reviews=[entry])).encode()
    original = Path.read_bytes
    with patch.object(Path, "read_bytes", lambda path: raw if path == page else original(path)):
        return guard.Anchors(changes.WORK / "history.json", changes.LOCAL_SHA, page, sha256(raw).hexdigest())


def with_target(card, edit=False):
    """Exercise an additional, independently specified target observation in memory."""
    raw_history = load(changes.WORK / "history.json")
    raw_history["captures"].append(dict(version=2, card=card))
    raw = render(raw_history).encode()
    page, original = DOMAIN / "two-releases.json", Path.read_bytes
    with patch.object(Path, "read_bytes", lambda path: raw if path == page else original(path)):
        return guard.Anchors(page, sha256(raw).hexdigest(), changes.WORK / "confirmed.json" if edit else None,
                             changes.REVIEW_SHA if edit else None)


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.req, self.rows = fixture("save-check")
        self.cards = keyed(self.rows)
        self.history = changes.local_anchors()
        self.review = changes.local_anchors("confirmed.json")

    def held(self, req, rows, source, status):
        d = decide(req, rows, source)
        self.assertIsNone(d["target"])
        self.assertTrue(d["human"])
        self.assertEqual(d["guard"]["status"], status)
        self.assertIsNone(d["guard"]["confirmation"])
        self.assertEqual(batch.compare(d, req["old"])[0], "needs_review")
        return d

    def test_terms_alone_still_reproduce_the_failure(self):
        for name in ("load-check", "remove-check", "save-check"):
            req, cards = fixture(name)
            self.assertEqual(_term_decision(req, cards)["target"], req["old"])
            self.held(req, cards, self.history, "description-changed")
            self.held(req, cards, None, "history-missing")

    def test_new_control_and_mortar_specimen(self):
        family_keys = dict(product="Example UI", source="Load", locale="zh-CN",
                           component="toolbar.run", control="button")
        req = dict(family_keys, id="practice", surface="Practice panel", old="载入试验方案",
                   version=2, **{"from": 1})
        base = dict(family_keys, bucket="exampleload", scope="exercise", effect="plan-opened")
        prev = dict(base, kind="action", surface=req["surface"], id="plan-entry",
                    first=1, last=1, note="Open the test plan.")
        now = dict(prev, id="sample-action", first=2, last=2, note="Apply a load to the mortar specimen.")
        old = dict(base, id="plan-label", first=1, last=2, kind="term",
                   note="Name the plan.", target=req["old"], status="approved")
        source = guard.Anchors(EXPERIMENT, EXPERIMENT_SHA)
        rows = [prev, old, now]
        groups(rows)
        self.assertEqual(_term_decision(req, rows)["target"], "载入试验方案")
        self.held(req, rows, source, "description-changed")
        now["effect"] = "load-applied"
        missing = self.held(req, rows, source, "new-meaning")
        self.assertEqual(missing["code"], "term-gap")
        self.assertEqual(batch.compare(missing, "对砂浆试件施加荷载")[0], "needs_review")
        new = dict(old, id="sample-label", effect=now["effect"], first=2, target="施加荷载",
                   note="Name the physical action.", status="pending")
        rows.append(new)
        self.assertEqual(self.held(req, rows, source, "new-meaning")["code"], "pending")
        new["status"] = "approved"
        groups(rows)
        d = decide(req, rows, source)
        self.assertEqual((d["outcome"], d["target"]), ("replace", "施加荷载"))
        self.assertIn("sample-label", d["support"])
        self.assertEqual(batch.compare(d, d["target"])[0], "match")

    def test_exact_review_only(self):
        d = decide(self.req, self.rows, self.review)
        self.assertEqual((d["outcome"], d["target"], d["guard"]["status"]), ("keep", "保存", "confirmed"))
        self.assertTrue(d["guard"]["confirmation"])
        self.assertEqual(d, decide(self.req, self.rows[::-1], self.review))
        note = self.cards["draft-new"]["note"]
        for edit in (note.replace("this", " this"), note[:-1] + "!", "保存当前草稿。", "Café"):
            self.cards["draft-new"]["note"] = edit
            groups(self.rows)
            self.held(self.req, self.rows, self.review, "confirmation-stale")
        for edit in ("Café", " " + note, note + " ", note + "\n"):
            self.cards["draft-new"]["note"] = edit
            with self.assertRaises(ReviewError):
                groups(self.rows)

    def test_confirmation_cannot_follow_another_request_term_or_version(self):
        self.held(dict(self.req, id="different"), self.rows, self.review, "description-changed")
        self.cards["save-word"]["note"] += "."
        self.held(self.req, self.rows, self.review, "confirmation-stale")
        self.cards["save-word"]["last"] = self.cards["draft-new"]["last"] = 3
        self.held(dict(self.req, version=3), self.rows, self.review, "confirmation-stale")
        self.held(dict(self.req, surface="Other"), self.rows, self.review, "action-unresolved")

    def test_overwritten_or_missing_past(self):
        self.cards["draft-old"]["note"] = self.cards["draft-new"]["note"]
        self.held(self.req, self.rows, self.review, "history-replaced")
        self.held(self.req, [r for r in self.rows if r["id"] != "draft-old"], self.review, "action-unresolved")
        self.held(self.req, self.rows, None, "history-missing")
        with self.assertRaises(ReviewError):
            guard.Anchors(changes.WORK / "history.json", "0"*64)

    def test_different_ids_cannot_hide_a_rewritten_target(self):
        frozen = dict(product="Relay Studio", source="Save", component="draft.save", control="button",
                      locale="zh-CN", surface="Draft editor", id="draft-new", bucket="relayeditor",
                      kind="action", first=2, last=2, scope="draft", effect="saved",
                      note="Send this draft to everyone.")
        history = with_target(frozen, edit=True)
        after = self.cards["draft-new"]
        # The current note even has a review in a different register context.
        self.held(self.req, self.rows, history, "target-replaced")
        after["note"] = self.cards["draft-old"]["note"]
        self.assertEqual(_term_decision(self.req, self.rows)["outcome"], "keep")
        result = self.held(self.req, self.rows, history, "target-replaced")
        self.assertEqual(result["guard"]["expectedAfter"], frozen)
        self.held(dict(self.req, **{"from":2}), self.rows, history, "history-replaced")
        self.assertEqual(decide(self.req, self.rows, history, draft=frozen["note"])["code"], "target-replaced")
        for edit in (dict(id="another"), dict(last=3), dict(scope="other"), dict(effect="sent")):
            after.update(frozen)
            after.update(edit)
            self.held(self.req, self.rows, history, "target-replaced")
        after.update(frozen)
        self.held(self.req, self.rows, with_target(frozen), "description-changed")
        after.update(first=3, last=4)
        self.held(self.req, self.rows, history, "action-unresolved")

    def test_repeated_or_conflicting_action_and_history(self):
        extra = dict(self.cards["draft-new"], id="second")
        for effect in ("saved", "deleted"):
            extra["effect"] = effect
            self.held(self.req, self.rows + [extra], self.review, "action-unresolved")
        with self.assertRaises(ReviewError):
            groups(self.rows + [self.cards["draft-old"]])
        data = load(changes.WORK / "history.json")
        data["captures"].append(data["captures"][0])
        with self.assertRaises(ReviewError):
            guard.history_index(render(data).encode())
        for edit in (dict(note="Contradiction."), dict(surface="Another control"), dict(id="alternate")):
            data["captures"][-1] = dict(version=1, card=dict(data["captures"][0]["card"], **edit))
            with self.assertRaises(ReviewError):
                guard.history_index(render(data).encode())

    def test_one_action_needs_separate_version_observations(self):
        shared = dict(self.cards["draft-old"], last=2)
        self.held(self.req, [shared, self.cards["save-word"]], self.review, "shared-action")
        req = dict(product="Demo", component="task.owner", source="Assign {name}", locale="zh-CN",
                   control="menu-item", id="fresh", surface="Board", old="分配给 {name}", version=4, **{"from": 2})
        history = guard.Anchors(EXPERIMENT, EXPERIMENT_SHA)
        action = history.observation(req, 2)
        terms = {k:v for k,v in action.items() if k != "surface"}
        old = dict(terms, kind="term", id="red", status="approved", last=3, target=req["old"])
        new = dict(old, id="green", first=4, last=5, target="指派给 {name}")
        rows = [new, action, old]
        groups(rows)
        self.assertEqual(decide(req, rows, history)["target"], new["target"])
        self.assertEqual(decide(dict(req, version=3), rows, history)["outcome"], "keep")
        self.held(dict(req, version=5), rows, history, "shared-action")
        action["note"] = "Rewrite both dates."
        self.held(req, rows, history, "history-replaced")

    def test_register_replay_and_duplicate_entries(self):
        entry = dict(self.review.reviews[self.req["id"]])
        for edit in (dict(state="withdrawn"), dict(state="pending"), dict(validThrough=1)):
            updated = synthetic_review(dict(entry, **edit))
            self.held(self.req, self.rows, updated, "confirmation-inactive")
        for reviews in ([entry, entry], [True], [dict(entry, role="assistant")], [dict(entry, version=True)]):
            with self.assertRaises(ReviewError):
                guard.register(render(dict(schema=1, revision=2, reviews=reviews)).encode())
        with self.assertRaises(ReviewError):
            guard.Anchors(changes.WORK / "history.json", changes.LOCAL_SHA, changes.WORK / "confirmed.json")
        later = dict(schema=1, revision=2, reviews=[dict(entry, state="withdrawn")])
        with self.assertRaises(ReviewError):
            guard.Anchors(changes.WORK / "history.json", changes.LOCAL_SHA, changes.WORK / "confirmed.json",
                          sha256(render(later).encode()).hexdigest())

    def test_confirmed_copy_edit_cannot_override_a_term_veto(self):
        term = self.cards["save-word"]
        for code, extra in (("withdrawn", dict(status="revoked")), ("expired", None),
                            ("pending", dict(status="pending", target="存稿")),
                            ("term-conflict", dict(status="approved", target="存稿"))):
            term["last"] = 1 if code == "expired" else 2
            rows = self.rows[:]
            if code == "pending":
                term["status"] = "pending"
                rows.append(dict(term, id="prior", status="approved", last=1))
            else:
                term["status"] = "approved"
            if extra:
                rows.append(dict(term, id="extra", first=2, **extra))
            groups(rows)
            # Give the negative control even a matching hypothetical edit review.
            anchors = synthetic_review(dict(self.review.reviews[self.req["id"]],
                                            pair=decide(self.req, rows, self.history)["guard"]["pair"]))
            d = self.held(self.req, rows, anchors, "term-unresolved")
            # The v1 approval also expires in the pending-renewal case. Expiry takes priority.
            self.assertEqual(d["code"], "expired" if code == "pending" else code)
            if code == "pending":
                self.assertIn("extra", d["support"])
                self.assertEqual(d["guard"]["termFacts"], {"pending": ["extra", "save-word"], "ended": ["prior"]})
                self.assertIn("pending extra", d["reason"])

    def test_batch_and_direct_requests_share_results(self):
        payload = load(changes.WORK / "batch.json")
        for anchors, count in ((None, 0), (self.history, 0), (self.review, 1)):
            result = batch.check(payload, "local", changes.WORK / "cards", changes.WORK / "inventory.json", anchors)
            self.assertEqual(result["counts"]["match"], count)
            for row in result["rows"]:
                req, cards = fixture(row["request"]["id"])
                self.assertEqual(row["decision"], decide(req, cards, anchors))
                self.assertNotIn("evidence", row)


class ActionIdentityTests(unittest.TestCase):
    """Synthetic snapshots are separate from the working list and its inventory."""

    def setUp(self):
        common = dict(product="Pocket Bloom", source="Pin", locale="zh-CN", component="shelf.pin",
                      control="button")
        self.req = dict(common, id="personal", surface="My shelf", old="固定到个人区", version=7, **{"from":4})
        rule = dict(common, bucket="bloompin", scope="personal", effect="private-pin")
        self.start = dict(rule, id="pin-origin", kind="action", surface="My shelf", first=2, last=5,
                          note="Pin the card in your private area.")
        self.end = dict(self.start, id="pin-next", first=6, last=9)
        self.term = dict(rule, id="pin-term", kind="term", first=2, last=9, status="approved",
                         target=self.req["old"], note="Members only.")
        self.rows = [dict(self.start), dict(self.end), dict(self.term)]

    def evaluate(self, captures, entry=None):
        history = DOMAIN / "pinned-observations.json"
        register = DOMAIN / "pinned-copy-edit.json"
        data = render(dict(schema=1, captures=[dict(version=v, card=c) for v, c in captures])).encode()
        files = {history:data}
        if entry:
            files[register] = render(dict(schema=1, revision=1, reviews=[entry])).encode()
        groups(self.rows)
        with patch.object(Path, "read_bytes", lambda path: files[path]):
            source = guard.Anchors(history, sha256(data).hexdigest(), register if entry else None,
                                   sha256(files[register]).hexdigest() if entry else None)
        result = decide(self.req, self.rows, source)
        self.assertEqual(result, decide(self.req, self.rows[::-1], source))
        return result

    def conflict(self, captures, version=7, entry=None):
        d = self.evaluate(captures, entry)
        self.assertEqual((d["outcome"], d["target"], d["human"]), ("review", None, True))
        self.assertEqual(batch.compare(d, self.req["old"])[0], "needs_review")
        self.assertIsNone(d["guard"]["confirmation"])
        self.assertEqual(d["guard"]["identityConflicts"][0]["version"], version)
        return d

    def test_frozen_id_owns_its_location_and_component(self):
        for move in (dict(surface="Team wall"), dict(component="public.pin"),
                     dict(surface="Team wall", effect="published", note="Pin for all visitors.")):
            moved = dict(self.end, **move)
            d = self.conflict([(4, self.start), (7, moved)])
            self.assertEqual(d["code"], "action-id-conflict")
            self.assertEqual(d["guard"]["identityConflicts"][0]["frozen"], moved)
        other = self.evaluate([(4, self.start), (7, dict(self.end, id="replacement"))])
        self.assertEqual((other["code"], other["target"]), ("target-replaced", None))

    def test_source_and_two_way_swaps(self):
        other = dict(self.start, surface="Team wall")
        self.conflict([(4, other), (7, self.end)], version=4)
        captures = [(4, self.start), (7, self.end), (7, dict(self.end, id="wall", surface="Team wall"))]
        self.rows[1]["id"] = "wall"
        self.rows.append(dict(self.end, surface="Team wall"))
        d = self.conflict(captures)
        self.assertEqual(d["guard"]["status"], "target-replaced")
        self.assertEqual({c["id"] for c in d["guard"]["identityConflicts"]}, {"wall", "pin-next"})

    def test_same_family_collision_and_unrelated_groups(self):
        peer = dict(self.end, id="peer", surface="Other shelf")
        captures = [(4, self.start), (7, peer)]
        self.rows.append(dict(peer, surface="Moved shelf"))
        self.conflict(captures)
        self.rows[-1] = dict(peer, component="card.pin", bucket="detached", surface="Other panel")
        external = dict(peer, component="card.pin", bucket="detached")
        self.assertEqual(self.evaluate([(4, self.start), (7, external)])["outcome"], "keep")
        self.rows.pop()
        self.rows[2]["id"] = "peer"
        self.conflict(captures)

    def test_versions_and_both_inclusive_bounds(self):
        self.assertEqual(self.evaluate([(4, self.start)])["outcome"], "keep")
        self.assertEqual(self.evaluate([(4, self.start), (7, self.end)])["outcome"], "keep")
        different = dict(self.end, first=2, last=5, surface="Earlier wall")
        self.assertEqual(self.evaluate([(4, self.start), (4, different)])["outcome"], "keep")
        for first, last in ((7,9), (6,7), (7,7)):
            self.conflict([(4, self.start), (7, dict(self.end, first=first, last=last))])
        with self.assertRaises(ReviewError):
            self.evaluate([(4, self.start), (7, dict(self.end, last=6))])

    def test_matching_copy_edit_cannot_move_an_id(self):
        self.rows[1]["note"] = "Pin this card in your private area."
        observations = [(4, self.start), (7, dict(self.end, surface="Team wall"))]
        pair = self.evaluate(observations)["guard"]["pair"]
        entry = dict(request="personal", version=7, validThrough=7, pair=pair, state="confirmed",
                     role="language-owner", kind="copy-edit", reason="Synthetic edit fixture.", **{"from":4})
        self.conflict(observations, entry=entry)
        entry["pair"] = self.evaluate(observations[:1])["guard"]["pair"]
        self.assertEqual(self.evaluate(observations[:1], entry)["guard"]["status"], "confirmed")


class DeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = archive.read_archive(catalog())
        cls.report = changes.build(cls.source)

    def test_independent_expected_outcomes(self):
        wanted = [("load-stale", "review", None), ("load-rescoped", "replace", "施加荷载"),
                  ("remove-stale", "review", None), ("remove-rescoped", "review", None),
                  ("polish-held", "review", None), ("polish-cleared", "keep", "保存"),
                  ("polish-stale", "review", None), ("bulletin-draft", "review", None)]
        actual = [(s["id"], s["decision"]["outcome"], s["decision"]["target"])
                  for s in self.report["scenarios"]]
        self.assertEqual(actual, wanted)
        self.assertEqual(self.report, load(DOMAIN / "changes.json"))

    def test_draft_is_separate_from_the_query(self):
        case = changes.select(self.report, "bulletin-draft", 12)
        original, query = archive.review_archive(case["handoff"]["request"], self.source)
        self.assertEqual(original["outcome"], "keep")
        self.assertEqual(original["guard"]["before"], case["before"])
        self.assertEqual(original["guard"]["after"], case["decision"]["guard"]["expectedAfter"])
        self.assertEqual(case["after"]["note"], case["decision"]["guard"]["draft"])
        self.assertEqual(case["evidence"], archive.provenance(query))
        self.assertEqual(case["records"], sorted([h["record"] for h in query["hits"]], key=lambda r:r["id"]))
        self.assertEqual(original["support"], case["decision"]["support"])
        self.assertEqual(case["decision"]["guard"]["status"], "description-changed")
        self.assertEqual(original["guard"]["after"], dict(case["after"], note=original["guard"]["after"]["note"]))
        self.assertNotEqual(original["guard"]["after"]["note"], case["after"]["note"])

    def test_seven_additional_surfaces_across_three_paths(self):
        cards, items = catalog(), benchmark.fixed_requests()
        shown = {(family(r), r["surface"]) for r in items}
        extra = set()
        for subset in groups(cards).values():
            template = next(r for r in items if family(r) == family(subset[0]))
            for place in {r["surface"] for r in subset if r["kind"] == "action"}:
                key = (family(template), place)
                if key in shown:
                    continue
                req = dict(template, surface=place, id="off-page")
                req["old"], = snapshot(req, subset, req["from"])["targets"]
                saved, query = archive.review_archive(req, self.source)
                self.assertEqual(saved, decide(req, subset))
                self.assertEqual(saved, decide(req, cards))
                self.assertEqual(saved["outcome"], "keep")
                self.assertTrue(query["receipt"])
                extra.add(key)
        self.assertEqual(len(extra), 7)

    def test_shared_counterfactual_requires_a_separate_observation(self):
        req = keyed(benchmark.fixed_requests())["sharing"]
        records = catalog()
        changed = [dict(r, last=12) if r["id"] == "change-601" else r for r in records]
        self.assertEqual(decide(req, changed)["guard"]["status"], "shared-action")
        self.assertEqual(benchmark.probe_decision(req, records)["code"], "action-gap")
        self.assertEqual(benchmark.probe_decision(req, changed)["outcome"], "keep")

    def test_plain_and_archive_handoffs_reject_substitution(self):
        for case in self.report["scenarios"]:
            expected = changes.select(self.report, case["id"], case["version"])
            changes.verify(case["handoff"], expected)
            for k, value in (("case", "elsewhere"), ("support", []), ("target", "其他"),
                             ("pin", {}), ("comparisonDigest", "0"*64)):
                with self.assertRaises(ReviewError):
                    changes.verify(dict(case["handoff"], **{k:value}), expected)
            swapped = copy.deepcopy(case["handoff"])
            swapped["guard"]["confirmation"] = True
            with self.assertRaises(ReviewError):
                changes.verify(swapped, expected)
        a = changes.select(self.report, "polish-held", 2)
        b = changes.select(self.report, "polish-cleared", 2)
        with self.assertRaises(ReviewError):
            changes.verify(a["handoff"], b)
        bulletin = changes.select(self.report, "bulletin-draft", 12)
        swapped = copy.deepcopy(bulletin["handoff"])
        swapped["evidence"]["receipt"] = "another"
        with self.assertRaises(ReviewError):
            changes.verify(swapped, bulletin)
        with self.assertRaises(ReviewError):
            changes.select(self.report, "polish-cleared", 3)


if __name__ == "__main__":
    unittest.main()
