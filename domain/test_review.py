"""Offline regression checks on the packaged synthetic data and real saved query outputs."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import random
import unittest
from unittest.mock import patch

import archive
import benchmark
import policy
import review
from policy import DOMAIN, ROOT, ReviewError, catalog, decide, groups, load, parse, render, requests


class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = catalog()
        cls.items = benchmark.fixed_requests()
        cls.by_id = {row["id"]: row for row in cls.items}
        cls.sources = {row["id"]: row for row in cls.records}

    def evaluate(self, case, at=12, **changes):
        return decide({**self.by_id[case], "version": at, **changes}, self.records)


class PolicyTests(Cases):
    def test_predeclared_labels_and_minimum_sources(self):
        table = benchmark.reference(self.items, self.records)
        self.assertEqual(len(table), 20)
        self.assertEqual(sum(len(r["required"]) for r in table.values()), 55)
        for (case, at), ref in table.items():
            with self.subTest(case=case, version=at):
                d = self.evaluate(case, at)
                self.assertTrue(benchmark.matches(d, ref))
                self.assertLessEqual(set(ref["required"]), set(d["support"]))
                self.assertEqual(d["human"], d["outcome"] in ("block", "review"))
                self.assertEqual(d["target"] is None, d["human"])
                self.assertEqual(d["reuse"] == "allowed", d["outcome"] == "keep")

    def test_query_version_is_the_only_changed_request_field(self):
        for req in self.items:
            before, after = benchmark.pair(req)
            self.assertEqual([k for k in req if before[k] != after[k]], ["version"])

    def test_single_field_probes_do_not_mutate_inputs(self):
        original = deepcopy(self.records)
        probes = benchmark.run_probes(self.items, self.records)
        self.assertEqual(len(probes), 8)
        self.assertTrue(all(p["match"] for p in probes))
        self.assertEqual(original, self.records)

    def test_expiry_renewal_and_first_last_inclusive(self):
        for at, code in [(11, "covered"), (12, "expired"), (13, "covered"),
                         (14, "covered"), (15, "action-gap")]:
            self.assertEqual(self.evaluate("inbox", at)["code"], code)
        self.assertEqual(self.evaluate("editor", 13)["outcome"], "replace")
        self.assertEqual(self.evaluate("editor", 14)["code"], "term-gap")
        self.assertEqual(self.evaluate("editor", 15)["code"], "action-gap")

    def test_expired_approval_and_revocation_are_distinct(self):
        self.assertEqual(self.evaluate("inbox")["code"], "expired")
        d = self.evaluate("reminder")
        self.assertEqual(d["code"], "withdrawn")
        self.assertIsNone(d["target"])
        self.assertEqual(self.evaluate("handoff")["code"], "pending")
        self.assertEqual(self.evaluate("discussion")["code"], "term-conflict")
        self.assertEqual(self.evaluate("call")["code"], "action-conflict")
        self.assertEqual(self.evaluate("sharing")["code"], "action-gap")

    def test_historical_card_can_be_valid_then_inapplicable(self):
        d = self.evaluate("editor")
        rejected = {i["id"]: i["reason"] for i in d["rejected"]}
        self.assertIn("term-14", d["support"])
        self.assertIn("different action", rejected["term-14"])
        self.assertIn("Ended", rejected["term-36"])
        self.assertIn("withdrawal", rejected["term-41"])
        self.assertNotIn("term-37", rejected)
        self.assertEqual(self.evaluate("bulletin")["target"], self.by_id["editor"]["old"])

    def test_old_text_and_old_behavior_must_be_proven(self):
        self.assertEqual(self.evaluate("editor", old="A different old phrase")["code"], "history-unproven")
        self.assertEqual(self.evaluate("editor", **{"from": 9})["code"], "history-unproven")
        self.assertEqual(self.evaluate("editor", surface="Different surface")["code"], "history-unproven")
        for key in policy.FAMILY:
            self.assertEqual(self.evaluate("editor", **{key: "different"})["code"], "unknown-family")

    def test_missing_source_facts_are_not_a_global_negative(self):
        # For this test only, imagine a complete local source list without an unlock term family.
        local = [r for r in self.records if r["kind"] != "term" or r["scope"] != "checkout"]
        d = decide(self.by_id["editor"], local)
        self.assertEqual((d["outcome"], d["code"], d["target"]), ("review", "term-gap", None))
        self.assertIn("supplied", d["reason"])

    def test_ambiguous_history_and_duplicate_wording(self):
        approval = self.sources["term-14"]
        another = dict(approval, id="independent")
        req = self.by_id["bulletin"]
        self.assertEqual(decide(req, self.records + [another])["outcome"], "keep")
        other = dict(another, target="Start")
        self.assertEqual(decide(req, self.records + [other])["code"], "history-unproven")
        self.assertEqual(decide(req, self.records + [dict(other, first=12)])["code"], "term-conflict")

    def test_fresh_ids_label_placeholders_surface_and_scope(self):
        # Preserve the original isolated matching test. Operational history is tested separately.
        from policy import _term_decision as decide
        common = dict(product="Demo", component="task.owner", source="Assign {name}",
                      locale="zh-CN", control="menu-item")
        common_card = dict(common, bucket="personnel", first=1, last=5, scope="task",
                           effect="assigned", note="The selected person takes ownership.")
        action = dict(common_card, kind="action", id="blue", surface="Board")
        old = dict(common_card, kind="term", id="red", status="approved", last=3, target="分配给 {name}")
        new = dict(old, id="green", first=4, last=5, target="指派给 {name}")
        local = [new, action, old]
        req = dict(common, id="fresh", surface="Board", old=old["target"], version=4, **{"from": 2})
        groups(local)
        self.assertEqual(decide(req, local)["target"], new["target"])
        self.assertEqual(decide(dict(req, version=3), local)["outcome"], "keep")
        self.assertEqual(decide(dict(req, id="anything"), local), decide(req, local))

    def test_permutation_invariance(self):
        rng = random.Random(6)
        shuffled = self.records[:]
        for item in self.items:
            for req in benchmark.pair(item):
                expected = decide(req, self.records)
                for _ in range(4):
                    rng.shuffle(shuffled)
                    self.assertEqual(decide(req, shuffled), expected)


class InputTests(Cases):
    def test_invalid_json_utf8_duplicate_keys_and_nonfinite_numbers(self):
        for invalid in (b"\xff", b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":Infinity}', b"{"):
            with self.assertRaises(ReviewError):
                parse(invalid, "Input")

    def test_request_shape_validation(self):
        base = self.by_id["editor"]
        for invalid in ([], None, [base, base], dict(base, hint="x"), dict(base, id="NO"),
                        dict(base, source=""), dict(base, source=" Release"), dict(base, old="\u202e"),
                        dict(base, version=True), dict(base, version=10), dict(base, version=11.0),
                        dict(base, version="12"), dict(base, version=2147483648),
                        dict(base, **{"from": 0}), {k: v for k, v in base.items() if k != "locale"}):
            with self.assertRaises(ReviewError):
                requests(invalid)

    def test_placeholder_name_count_and_format(self):
        r = self.by_id["trash"]
        for value in ("Restore", "Restore {n}", "Restore {count} {count}", "Restore {{count}}"):
            with self.assertRaises(ReviewError):
                requests(dict(r, old=value))
        with self.assertRaises(ReviewError):
            groups([dict(self.sources["term-501"], target="No counter")])
        self.assertEqual(policy.tokens("{x} {y}"), policy.tokens("{y} {x}"))

    def test_bad_card_names_status_ranges_and_family_routing(self):
        t = self.sources["term-14"]
        for invalid in (dict(t, status="draft"), dict(t, status="Approved"), dict(t, first=14),
                        dict(t, first=True), dict(t, last="13"), dict(t, kind="translation"),
                        dict(t, bucket="short"), dict(t, id="../escape"), dict(t, hint="answer")):
            with self.assertRaises(ReviewError):
                groups([invalid])
        for other in (t, dict(t, id="second", bucket="differentword"),
                      dict(t, id="second", component="other")):
            with self.assertRaises(ReviewError):
                groups([t, other])

    def test_local_file_loss_is_an_inventory_error(self):
        rows, inventory = policy.read_records(DOMAIN / "records")
        inventory["files"].pop(rows[-1]["id"])
        with patch.object(policy, "read_records", return_value=(rows[:-1], inventory)):
            with self.assertRaisesRegex(ReviewError, "Source inventory mismatch"):
                catalog()

    def test_no_partial_json_batch(self):
        stdout = StringIO()
        broken = self.items + [dict(self.items[-1], id="bad", version=False)]
        with patch.object(review, "load", return_value=broken), redirect_stdout(stdout), self.assertRaises(ReviewError):
            review.main(["local", "--json"])
        self.assertEqual(stdout.getvalue(), "")


class ArchiveTests(Cases):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.saved = archive.read_archive(cls.records)
        cls.index_path = ROOT / "evidence" / "index.json"
        cls.index = load(cls.index_path)
        cls.display = load(DOMAIN / "showcase.json")

    def load_with_index(self, index):
        # Only replace our derived index in memory. Never write or emulate tool artifacts.
        with patch.object(archive, "load", side_effect=lambda p: index if p == self.index_path else load(p)):
            return archive.read_archive(self.records)

    def test_all_three_methods_and_plain_index(self):
        report, trials = benchmark.evaluate(self.records, self.saved)
        self.assertTrue(benchmark.quality(report))
        self.assertEqual([m["id"] for m in report["metrics"]["methods"]], ["lexical", "full", "archive"])
        lexical, full, retrieved = report["metrics"]["methods"]
        self.assertEqual((lexical["wrongReuse"], lexical["reused"], lexical["unsafe"]), (8, 20, 8))
        self.assertEqual((full["inspected"], full["traced"]), (960, 0))
        self.assertEqual((retrieved["inspected"], retrieved["traced"]), (136, 20))
        control = benchmark.plain_index(self.records)
        self.assertEqual(control["queries"], 0)
        self.assertEqual(control["both"]["traced"], 0)
        for key in ("correct", "human", "wrongReuse", "inspected", "required", "available", "supported"):
            self.assertEqual(control["both"][key], retrieved[key])
            self.assertEqual(control["afterOnly"][key], report["metrics"]["afterOnly"][2][key])
        self.assertEqual(len(control["decisions"]), len(trials))
        for plain, row in zip(control["decisions"], trials):
            self.assertEqual(plain["decision"], row["archive"])
            self.assertEqual(plain["available"], sorted(row["available"]["archive"]))

    def test_full_showcase_rebuild_and_version_commands(self):
        rebuilt = benchmark.showcase(self.records, self.saved)
        self.assertEqual(render(rebuilt).encode(), (DOMAIN / "showcase.json").read_bytes())
        self.assertEqual([s["id"] for s in rebuilt["scenarios"][:3]], ["bulletin", "editor", "handoff"])
        for scenario in rebuilt["scenarios"]:
            for side in ("before", "after"):
                d = scenario[side]
                req = benchmark.anchor(self.items, scenario["id"], d["version"])
                self.assertEqual(archive.check_handoff(d["handoff"], req, self.saved)["outcome"], d["outcome"])
                self.assertIn(d["handoffFile"], d["handoffCommand"])
                self.assertIn(f"--case {req['id']} --version {d['version']}", d["handoffCommand"])

    def test_order_independent_archive(self):
        altered = deepcopy(self.index)
        altered["queries"].reverse()
        for q in altered["queries"]:
            q["hits"].reverse()
        shuffled = self.load_with_index(altered)
        self.assertEqual(self.display, benchmark.showcase(self.records[::-1], shuffled))

    def test_every_single_record_omission_stops_retrieval(self):
        count = 0
        for i, q in enumerate(self.index["queries"]):
            expected = groups(self.records)[q["bucket"]]
            for j, hit in enumerate(q["hits"]):
                altered = deepcopy(self.index)
                partial = altered["queries"][i]["hits"]
                partial.pop(j)
                with self.subTest(card=hit["id"]):
                    with self.assertRaises(ReviewError):
                        archive.check_coverage(expected, [h["record"] for h in partial], q["bucket"])
                    with self.assertRaises(ReviewError):
                        self.load_with_index(altered)
                count += 1
        self.assertEqual(count, 48)

    def test_empty_query_missing_bucket_and_duplicate_hit(self):
        for defect in ("empty", "missing", "duplicate", "repeated-query", "wrong-word"):
            altered = deepcopy(self.index)
            q = altered["queries"][0]
            if defect == "empty":
                q["hits"].clear()
            elif defect == "missing":
                altered["queries"].pop()
            elif defect == "duplicate":
                q["hits"].append(q["hits"][0])
            elif defect == "repeated-query":
                altered["queries"].append(q)
            else:
                q["query"] = altered["queries"][1]["query"]
            with self.subTest(defect=defect), self.assertRaises(ReviewError):
                self.load_with_index(altered)

    def test_wrong_archived_receipt_bundle_citation_or_verification(self):
        for field in ("receipt", "bundle", "verify", "cite"):
            altered = deepcopy(self.index)
            left, right = altered["queries"][:2]
            left[field], right[field] = right[field], left[field]
            with self.subTest(field=field), self.assertRaises(ReviewError):
                self.load_with_index(altered)
        wrong = self.saved["queries"]["skiffapply"]["receipt"]
        with self.assertRaisesRegex(ReviewError, "different request family"):
            archive.review_archive(self.by_id["editor"], self.saved, wrong)

    def test_equal_length_object_swap_is_caught_by_read_content(self):
        altered = deepcopy(self.index)
        release = next(q for q in altered["queries"] if q["bucket"] == "skiffrelease")
        hits = {h["id"]: h for h in release["hits"]}
        a, b = hits["change-31"], hits["change-57"]
        folder = DOMAIN / "records"
        self.assertEqual((folder / "change-31.md").stat().st_size, (folder / "change-57.md").stat().st_size)
        a["objectId"], b["objectId"] = b["objectId"], a["objectId"]
        with self.assertRaisesRegex(ReviewError, "does not hold the indexed content"):
            self.load_with_index(altered)

    def test_search_limit_and_policy_linkage(self):
        trace = archive.trace(ROOT, self.saved["pin"], self.saved["queries"])
        word = self.index["queries"][0]["bucket"]
        data, limit = trace[0][word]
        trace[0][word] = data, limit - 1
        with patch.object(archive, "trace", return_value=trace), self.assertRaisesRegex(ReviewError, "limit"):
            archive.read_archive(self.records)
        with patch.object(archive, "load", side_effect=lambda p: {} if p.name == "policy.json" else load(p)):
            with self.assertRaisesRegex(ReviewError, "authorization"):
                archive.read_archive(self.records)

    def test_custom_surface_uses_same_evidence_without_case_lookup(self):
        req = dict(self.by_id["filters"], id="settings-check", surface="Display settings")
        current, query = archive.review_archive(req, self.saved)
        filters, other = archive.review_archive(self.by_id["filters"], self.saved)
        self.assertEqual(current, decide(req, self.records))
        self.assertEqual(query["receipt"], other["receipt"])
        self.assertEqual((current["outcome"], filters["outcome"]), ("keep", "replace"))

    def test_inconsistent_record_and_pin_fail(self):
        altered = deepcopy(self.index)
        altered["queries"][0]["hits"][0]["record"]["last"] += 1
        with self.assertRaisesRegex(ReviewError, "frozen source"):
            self.load_with_index(altered)
        altered = deepcopy(self.index)
        altered["pin"]["sha256"] = self.sources["term-14"]["id"]
        with self.assertRaises(ReviewError):
            self.load_with_index(altered)

    def test_no_fallback_no_unrelated_paths(self):
        with self.assertRaises(ReviewError):
            archive.read_archive(self.records, DOMAIN)
        with self.assertRaises(ReviewError):
            archive.review_archive(dict(self.by_id["editor"], product="Unlisted"), self.saved)
        with self.assertRaises(ReviewError):
            benchmark.showcase(self.records, None)
        for name in ("../domain/requests.json", "evidence/../domain/requests.json",
                     "evidence//index.json", "evidence/%2e%2e/file", "evidence/index.json:other"):
            with self.assertRaises(ReviewError):
                archive.child(ROOT, name)

    def test_changed_verdict_target_or_extra_fields(self):
        doc = self.display["scenarios"][1]["after"]["handoff"]
        req = self.by_id["editor"]
        for alteration in ({"outcome": "keep"}, {"target": req["old"]}, {"human": 0},
                           {"schema": True}, {"signature": "unknown"}, {"reuse": "allowed"}):
            with self.subTest(alteration=alteration), self.assertRaises(ReviewError):
                archive.check_handoff({**doc, **alteration}, req, self.saved)

    def test_same_word_transplant_and_wrong_version(self):
        bulletin, editor = self.display["scenarios"][:2]
        doc = editor["before"]["handoff"]
        same_word = bulletin["before"]["handoff"]
        self.assertEqual(doc["outcome"], same_word["outcome"])
        self.assertEqual(doc["receipt"], same_word["receipt"])
        req = benchmark.anchor(self.items, editor["id"], 11)
        for swapped in (same_word, dict(doc, request=same_word["request"]),
                        dict(doc, request=dict(req, surface=bulletin["surface"])),
                        editor["after"]["handoff"]):
            with self.assertRaises(ReviewError):
                archive.check_handoff(swapped, req, self.saved)
        with self.assertRaises(ReviewError):
            benchmark.anchor(self.items, editor["id"], 13)

    def test_each_required_handoff_link_is_checked(self):
        omitted = 0
        for scene in self.display["scenarios"]:
            for side in ("before", "after"):
                decision = scene[side]
                req = benchmark.anchor(self.items, scene["id"], decision["version"])
                for required in decision["required"]:
                    changed = deepcopy(decision["handoff"])
                    changed["support"].remove(required)
                    changed["objects"].pop(required)
                    with self.subTest(removed=required), self.assertRaises(ReviewError):
                        archive.check_handoff(changed, req, self.saved)
                    omitted += 1
        self.assertEqual(omitted, 55)

    def test_handoff_wrong_receipt_or_support_object(self):
        doc = self.display["scenarios"][1]["after"]["handoff"]
        other = self.saved["queries"]["skiffapply"]["receipt"]
        changed = deepcopy(doc)
        changed["objects"]["term-37"] = changed["objects"]["term-14"]
        for wrong in (changed, dict(doc, receipt=other), dict(doc, bucket="skiffapply"),
                      dict(doc, pin={}), dict(doc, support=[])):
            with self.assertRaises(ReviewError):
                archive.check_handoff(wrong, self.by_id["editor"], self.saved)

    def test_handoff_recomputation_does_not_read_the_page_or_labels(self):
        doc = self.display["scenarios"][1]["after"]["handoff"]
        with patch.object(benchmark, "reference", side_effect=AssertionError), \
                patch.object(benchmark, "showcase", side_effect=AssertionError):
            req = benchmark.anchor(benchmark.fixed_requests(), "editor", 12)
            result = archive.check_handoff(doc, req, self.saved)
            self.assertEqual(result["outcome"], "replace")


if __name__ == "__main__":
    unittest.main(verbosity=2)
