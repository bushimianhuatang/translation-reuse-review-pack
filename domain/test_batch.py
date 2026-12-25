"""Check proposal handling against the same offline sources as review.py."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
import unittest
from unittest.mock import patch

import archive
import batch
import review
from policy import DOMAIN, ROOT, decide, groups, load, render


EXAMPLES = DOMAIN / "examples"


def invoke(data, mode="archive", *options, command=batch.main):
    raw = data if isinstance(data, bytes) else render(data).encode()
    out, err = io.StringIO(), io.StringIO()
    with patch("sys.stdin", io.TextIOWrapper(io.BytesIO(raw))), redirect_stdout(out), redirect_stderr(err):
        code = command([mode, "-", "--json", *options])
    return code, out.getvalue(), err.getvalue()


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.mixed = load(EXAMPLES / "needs-review.json")
        self.corrected = load(EXAMPLES / "matched.json")

    def test_same_source_different_surface_and_pending_translation(self):
        a, b, _ = self.mixed
        self.assertEqual({k for k in a if a[k] != b[k]}, {"id", "surface"})
        code, output, _ = invoke(self.mixed)
        self.assertEqual(code, 1)
        report = json.loads(output)
        rows = report["rows"]
        self.assertEqual([r["status"] for r in rows], ["match", "mismatch", "needs_review"])
        self.assertEqual([r["decision"]["target"] for r in rows], ["应用", "应用筛选", None])
        self.assertEqual(rows[2]["decision"]["code"], "pending")
        self.assertEqual(rows[0]["evidence"]["receipt"], rows[1]["evidence"]["receipt"])
        self.assertEqual(report["counts"], {"match": 1, "missing": 0, "mismatch": 1, "needs_review": 1})

    def test_parity_with_custom_archive_requests(self):
        for data in (self.mixed, self.corrected):
            bare = [{k: v for k, v in row.items() if k != "proposed"} for row in data]
            code, original, _ = invoke(bare, command=review.main)
            self.assertEqual(code, 0)
            report = json.loads(invoke(data)[1])
            expected = json.loads(original)
            self.assertEqual(len(report["rows"]), len(expected))
            for row, baseline in zip(report["rows"], expected):
                for field in ("decision", "request", "evidence"):
                    self.assertEqual(row[field], baseline[field])
                self.assertEqual(report["pin"], baseline["pin"])

    def test_exact_replacements_and_local_without_receipts(self):
        code, output, _ = invoke(self.corrected)
        self.assertEqual(code, 0)
        rows = json.loads(output)["rows"]
        self.assertEqual([r["decision"]["outcome"] for r in rows], ["replace", "replace"])
        code, local, _ = invoke(self.corrected, "local", "--records", str(DOMAIN / "records"),
                                "--inventory", str(DOMAIN / "inventory.json"))
        self.assertEqual(code, 0)
        self.assertNotIn("pin", json.loads(local))
        self.assertNotIn("receipt", local)
        self.assertEqual(json.loads(local)["rows"], [{k: v for k, v in r.items() if k != "evidence"} for r in rows])

    def test_unfilled_extra_space_and_blocked_wording(self):
        base = self.corrected[0]
        data = [dict(base, id=f"row-{i}", proposed=p) for i, p in enumerate(("", None, base["proposed"]+" "))]
        data.append(dict(base, id="banner", source="Dismiss", old="忽略", proposed="忽略",
                         surface="Reminder banner", component="notice.close"))
        code, result, _ = invoke(data)
        self.assertEqual(code, 1)
        rows = json.loads(result)["rows"]
        self.assertEqual([r["status"] for r in rows], ["missing", "missing", "mismatch", "needs_review"])
        self.assertEqual(rows[-1]["decision"]["outcome"], "block")

    def test_placeholder_warnings_are_independent_of_the_decision(self):
        base = dict(self.mixed[0], source="Restore {count}", old="还原 {count} 项",
                    surface="Trash selection", component="selection.restore")
        rows = [dict(base, id="gap", version=15, proposed="还原项"),
                dict(base, id="twice", proposed="还原 {count} {count} 项"),
                dict(base, id="bad", proposed="还原 {count 项"),
                dict(base, id="ok", proposed=base["old"]),
                dict(self.mixed[2], proposed="送审 {extra}"),
                dict(base, id="withdrawn", source="Dismiss", surface="Reminder banner",
                     component="notice.close", old="忽略", proposed="忽略 {n}")]
        code, output, _ = invoke(rows)
        report = json.loads(output)
        self.assertEqual(code, 1)
        self.assertEqual([r["decision"]["code"] for r in report["rows"]],
                         ["action-gap", "covered", "covered", "covered", "pending", "withdrawn"])
        self.assertEqual([r["status"] for r in report["rows"]],
                         ["needs_review", "mismatch", "mismatch", "match", "needs_review", "needs_review"])
        self.assertEqual([r.get("formatWarning") for r in report["rows"]],
                         ["Missing {count}.", "Extra or repeated {count}.", "Malformed placeholder syntax.",
                          None, "Extra or repeated {extra}.", "Extra or repeated {n}."])
        self.assertIn("Placeholder warning · Missing {count}.", batch.summary(report))

    def test_bad_or_uncovered_last_row_never_prints_partial_success(self):
        a, b = self.corrected
        for bad in ([], a, [a, a], [a, {}], render([a]).encode("utf-8-sig"),
                    [a, dict(b, proposed=1)], [a, dict(b, proposed="\n")],
                    [a, dict(b, version=True)], [a, dict(b, product="Uncovered")], b"\xff", b'[{"id":1,"id":2}]'):
            code, result, error = invoke(bad)
            self.assertEqual((code, result), (2, ""))
            self.assertTrue(error)
        self.assertEqual(invoke(self.corrected, "archive", "--records", "cards", "--inventory", "list")[:2],
                         (2, ""))

    def test_incomplete_index_stops_the_batch(self):
        path = ROOT / "evidence" / "index.json"
        index = load(path)
        index["queries"][0]["hits"].pop()
        with patch.object(archive, "load", side_effect=lambda p: index if p == path else load(p)):
            self.assertEqual(invoke(self.corrected)[:2], (2, ""))


class CountingUnitTests(unittest.TestCase):
    def setUp(self):
        family = dict(product="File desk", source="Remove {n}", locale="zh-CN",
                      component="selection.remove", control="button")
        self.req = dict(family, id="remove-row", surface="Selection", old="删除 {n} 个文件",
                        version=2, **{"from": 1})
        keys = dict(family, bucket="selectionremove", scope="storage", effect="files-removed")
        self.v1 = dict(keys, id="files", kind="action", surface="Selection", first=1, last=1,
                       note="Remove the selected files. The count measures files.")
        self.v2 = dict(self.v1, id="folders", first=2, last=2,
                       note="Remove the selected folders. The count measures folders.")
        self.term = dict(keys, id="file-term", kind="term", status="approved", first=1, last=2,
                         target=self.req["old"], note="The unit is a file.")

    def test_note_cannot_redefine_the_counting_unit(self):
        # Deliberate negative control at the original term-only layer.
        from policy import _term_decision as decide
        cards = [self.v1, self.v2, self.term]
        groups(cards)
        unsafe = decide(self.req, cards)
        self.assertEqual((unsafe["outcome"], batch.compare(unsafe, self.req["old"])[0]), ("keep", "match"))
        self.v2["effect"] = "folders-removed"
        held = decide(self.req, cards)
        self.assertEqual((held["outcome"], held["code"], held["target"]), ("review", "term-gap", None))
        self.assertEqual(batch.compare(held, self.req["old"])[0], "needs_review")

    def test_pending_wording_with_an_active_withdrawal(self):
        self.v2["effect"] = "folders-removed"
        pending = dict(self.term, id="proposal", status="pending", target="删除 {n} 个文件夹", first=2,
                       effect=self.v2["effect"], note="The new unit is a folder.")
        withdrawn = dict(pending, id="withdrawal", status="revoked", note="The proposal was withdrawn.")
        cards = [self.v1, self.v2, self.term, pending, withdrawn]
        groups(cards)
        d = decide(self.req, cards)
        self.assertEqual((d["outcome"], d["target"], batch.compare(d, pending["target"])[0]),
                         ("review", None, "needs_review"))
        self.assertIn("pending", d["reason"].lower())
        self.assertIn("withdrawal", d["reason"].lower())
        self.assertIn("withdrawal", {r["id"]: r["reason"] for r in d["rejected"]}["proposal"])


if __name__ == "__main__":
    unittest.main()
