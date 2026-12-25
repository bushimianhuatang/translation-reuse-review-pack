# Can this translation ship again?

Three buttons say **Release**. The bulletin board still publishes a story. The editing desk now gives up a lock. The handoff panel sends work to a review queue. All three used to say **发布**. For a localization reviewer, the useful question is what a click will do in the version being shipped.

The archived comparison contains a fictional product, 48 cards and ten requests. [Follow a changed description](CHANGES.md) to try eight further comparisons or bring your own release history, batch and copy-edit reviews. The working examples use separate fictional materials. Python 3.10 or later is enough for this directory. Start in the folder containing `index.html`. The commands below make no network calls.

**File encoding.** Use **UTF-8 without BOM** for every request, batch, source card, inventory, handoff and standard input stream. A byte order mark or invalid UTF-8 causes exit 2. If you see `Unexpected UTF-8 BOM` or a decoding error, reopen your own input in its original encoding, verify that the characters look right, then choose **Save with Encoding** and select **UTF-8 without BOM**. For a pipe that changes the encoding, pass a saved file instead. Use the CLI's `--save` for new inventories and handoffs. Keep packaged evidence byte for byte intact.

## Check proposed translations before a release

Run the [three-row list](examples/needs-review.json) first. The first two rows differ only in ID and surface. Both propose **应用** for Apply. The third proposes **送审** for a queue entry.

```sh
python -B domain/batch.py archive domain/examples/needs-review.json
python -B domain/batch.py archive domain/examples/matched.json --json
python -B domain/batch.py local domain/examples/matched.json --records domain/records --inventory domain/inventory.json
python -B domain/test_batch.py
```

The first run exits **1**. These are its row headings. Each is followed by a reason, an action, source IDs and a saved receipt ID.

```text
settings-row · Display settings · “应用” · match (keep)
filters-row · Search filters · “应用” · mismatch (replace)
queue-row · Handoff panel · “送审” · needs_review (review)
```

Search filters requires **应用筛选**. The queue wording still needs approval even though it matches the proposal on [term-54](records/term-54.md). The [second list](examples/matched.json) checks two exact replacements, **应用筛选** and **解除锁定**. Both match in archive and local mode, giving exit **0**. That list leaves the queue unresolved.

For your own list save a nonempty JSON array of [requests](#review-your-own-request) with unique IDs in UTF-8 without BOM. Add a required `proposed` field to each object. Use printable text, `""` or `null`. The last two mean unfilled. Comparison is exact, including spaces and placeholders. Supply `-` to read standard input. The checker only writes a report if you explicitly request `--save-report`. Use [`--verify-report`](CHANGES.md) to recompute it.

- **0** means every proposal matches the unique approved target under `keep` or `replace`. This is a wording check. It grants no permission to publish.
- **1** means at least one row needs an edit or a reviewer. With an approved target, an unfilled row is `missing` and a different string is `mismatch`. A `block` or `review` takes priority and returns `needs_review` regardless of the proposal. It makes no claim about translation quality.
- **2** means the input or required evidence failed validation. No partial report is printed. For example, using `archive` in the third command above fails with `Batch stopped. Use local mode for custom cards.`

With `--json`, read `mode`, `counts` and `rows` in input order. Each row has `request.id`, `proposed`, `status`, `advice` and the original `decision`, including `target` and `support`. Archive mode adds the image `pin` and each row's `evidence` links to stored receipts. Local mode uses the bundled cards or [your own reviewed inventory](#bring-a-local-source-list) without receipts. The checker never queries a live service.

## Try one decision

```sh
python -B domain/review.py archive --case editor
python -B domain/review.py archive --case editor --version 11
python -B domain/review.py archive --case editor --json
```

The first command recommends **解除锁定** at v12. The second keeps **发布** at v11. The third shows the request, rejected cards, archived receipt and evidence links. In the same query, [term-14](records/term-14.md) still authorizes publication. [change-57](records/change-57.md) describes unlocking and [term-37](records/term-37.md) covers that effect. The publication card is valid evidence for the earlier wording and a poor reason to keep it now.

| Result | Old text | Suggested target | Next step |
| --- | --- | --- | --- |
| `keep` | Allowed | The same wording | Retain it in the draft |
| `replace` | Blocked | The unique approved alternative | Make the proposed edit |
| `block` | Blocked | None | Obtain new authority for an expired or withdrawn label |
| `review` | On hold | None | Resolve a gap, pending term or contradiction |

Both `block` and `review` require a human decision. Every result is advice for a draft. The tool never edits a shipping catalog.

## Check a handoff

Download one decision from the page. Place it beside `index.html` or give the command its actual path. Pick the case ID and version you meant to review independently of the file. For the editing desk at v12, run

```sh
python -B domain/review.py verify-handoff handoff-editor-v12.json --case editor --version 12
```

To make the same handoff without a browser, use a new filename.

```sh
python -B domain/review.py handoff --case editor --version 12 --save desk.json
python -B domain/review.py verify-handoff desk.json --case editor --version 12
```

Try checking that file with `--case bulletin`. Both controls say Release and share a receipt. The independent case selection catches a transplant. Changing the conclusion, dropping a supporting ID or substituting another receipt also fails.

The verifier reads [fixed requests](requests.json), source files, their [inventory](inventory.json) and the [archived evidence](../evidence/index.json). It recomputes the decision without the page, showcase, reference table or probe results. The handoff includes the exact request, decision fields, image pin, receipt, supporting card IDs and their object IDs. JSON object key order is immaterial. Extra fields, duplicate keys and altered values fail. This checks consistency within the supplied package. It gives no signature, proof of authorship or protection against replacing all inputs and the checking code together.

## Review your own request

Save one JSON object or an array of objects as `my-request.json` using UTF-8 without BOM. This additional surface occurs in the source cards and has no showcase case.

```json
{
  "id": "settings-check",
  "product": "Skiffolio",
  "source": "Apply",
  "locale": "zh-CN",
  "old": "应用",
  "surface": "Display settings",
  "component": "dialog.confirm",
  "control": "button",
  "from": 11,
  "version": 12
}
```

```sh
python -B domain/review.py local my-request.json
python -B domain/review.py archive my-request.json --json
```

Here the preferences dialog keeps its short verb. Change just `surface` to `Search filters` and repeat. The filter drawer needs **应用筛选**. Both runs use the same family of cards. An optional `--receipt` on `archive` requires that specific saved receipt for every selected row. Use `-` in place of a filename to read UTF-8 JSON from standard input.

| Required field | Meaning |
| --- | --- |
| `id` | Your unique row ID. Start with a lowercase ASCII letter, then use letters of the same case, digits, hyphens or underscores. Maximum length is 64. The ID does not determine the action. |
| `product`, `source`, `locale`, `component`, `control` | Exact control family. Supply the unchanged source label, target locale, stable component key and control type. |
| `surface` | Where the control is used. The same component and label can do different things in different locations. |
| `old` | Actual previous translation, including named placeholders such as `{count}`. |
| `from`, `version` | Old and target releases. Integers from 1 through 2147483647, with target at or after old. |

Text is case sensitive, printable NFC Unicode with no outer spaces. Use simple ASCII placeholder names in braces. Names and multiplicities must agree across source, old text and candidate terms. Nested formatting, literal braces and ICU plurals are outside this format. Unknown fields, missing fields and invalid requests stop the batch before results are printed. The `--version` flag overrides the target only. The two verified handoff versions are the pair defined in the supplied requests.

## Bring a local source list

Use a separate working folder. Prepare a dedicated `cards` directory of source documents. Each file contains **one compact JSON object followed by LF**, encoded in UTF-8 without a BOM. Use `<id>.md` as its filename. The [action](records/change-201.md) and [term](records/term-202.md) for search filters illustrate the two shapes. The format assumes a reviewer has mapped the product specification and the terminology owner's decisions into structured fields.

| Fields on the cards | Contract |
| --- | --- |
| `id`, `product`, `source`, `locale`, `component`, `control` | Same field rules as requests. Card IDs are unique across the catalog. |
| `bucket` | One word of 8 to 24 lowercase ASCII letters per family. Put every location, historical version, applicable term, competing entry and withdrawal for the family under this word. A family cannot span words. |
| `first`, `last` | Inclusive release interval with the same integer bounds as requests. |
| `scope`, `effect` | Exact business keys, such as `checkout` and `unlocked`. Only a matching pair can license the current action. |
| `note` | Short human description or basis. The engine does not infer meaning from prose. |
| `kind` equal to `action` | Add `surface`. Describe what the control does at this location. |
| `kind` equal to `term` | Add `target` and `status`. Use `approved`, `pending` or `revoked`. Terms apply to the specified meaning throughout this family. |

For a first trial, copy the five files with IDs `change-201`, `change-202`, `term-201`, `term-202` and `term-203` from [records](records/) to `cards`. Keep the inventory outside that folder.

```sh
python -B domain/review.py inventory cards --save my-inventory.json
python -B domain/review.py local my-request.json --records cards --inventory my-inventory.json --json
```

Review the inventory against the release specification and term register before relying on it. Freezing an incomplete folder preserves its gaps. Inventory creation refuses to overwrite a file. After review, use a new inventory name for an intentional revision. Custom sources run locally only. The supplied query archive remains tied to the packaged synthetic catalog.

### When the placeholder stays the same but the unit changes

Consider **Remove {n}**. A v1–2 approval covers **删除 {n} 个文件** for `storage / files-removed`. The v2 control now counts folders. A reviewer enters the new behavior in `note` and proposes the old translation.

| v2 action keys | Observed result | Why |
| --- | --- | --- |
| `storage / files-removed` | `review` and `needs_review` | The new description differs from the frozen one. The earlier term-only rule returned a false match. |
| `storage / folders-removed` | `review` and `needs_review` | Changing only `effect` stops automatic reuse. There is no folder approval in the supplied cards. |

Assign a distinct `scope` or `effect` whenever the counted object, unit, audience or visibility changes. Keep historical keys intact and obtain a term for the new meaning. Before freezing the inventory, compare these keys with the actual design. A matching placeholder and a complete receipt cannot correct a mislabeled action.

Run `python -B domain/test_batch.py CountingUnitTests` to reproduce the earlier failure in isolation and a second case where **删除 {n} 个文件夹** is both pending and withdrawn. The withdrawal bars the wording and the reviewer receives both reasons. Run `python -B domain/test_guard.py` to check the protected paths.

## How the rule works

1. Match the family and surface at the old version. Require exactly one documented meaning and one surviving approved phrase equal to the supplied old text. A missing or ambiguous history goes to review.
2. Repeat at the target version. An action gap or incompatible active meanings go to review. A newer record never wins by position or by ID.
3. For the unique meaning, use in-range term cards. Pending entries cannot authorize wording. A live withdrawal vetoes the exact target in that scope and effect, including a simultaneous approval. Equal approved phrases count as one choice. Distinct surviving approvals require review.
4. A single approved phrase is eligible for `keep` or `replace`. A different meaning needs its own approval. With no surviving phrase, an explicit withdrawal of the old label or its expired approval for an unchanged action gives `block`. Other unresolved situations give `review`.
5. Before returning any phrase, require [independent release observations](CHANGES.md#what-the-two-owners-supply) and exactly one action per endpoint. A missing or overwritten baseline, duplicate action or unverified shared record holds the target. If the keys are unchanged and the description differs, require an exact, current copy-edit review. A review cannot override an unresolved term decision.
6. Read `support` as the historical and current basis, including decisive negative evidence. Read `rejected` as cards that cannot license today's wording. A historical card can occur in both lists.

A **missing file** relative to the inventory stops evaluation. A **missing fact** inside the supplied catalog can send a case to review, as in [the review sheet gap](records/change-601.md). An **incomplete retrieval** stops the archived run, even if the omitted card appears irrelevant. The archive never falls back to the full list to fill a gap. No empty result establishes that approval is absent elsewhere.

## Reproduce the comparison

```sh
python -B domain/review.py benchmark --archive
python -B domain/review.py check
python -B domain/changes.py check
python -B domain/test_review.py
python -B domain/test_batch.py
python -B domain/test_guard.py
```

Use `benchmark --archive --json` for every decision, the plain Python index control and the single-field probes. Omit `--archive` for a local comparison. Run `python -B domain/review.py build` for [showcase.json](showcase.json) and `python -B domain/changes.py build` for [changes.json](changes.json). Each `check` rebuilds the corresponding data in memory and compares bytes. The static page has its own packaging step. See [the extra work and limitations](../experiments/README.md#what-the-new-description-check-costs) for the measured comparison.

For `review.py`, exit 0 means the command completed, including a legitimate hold or block. Exit 1 on the benchmark indicates disagreement with the declared checks. Invalid data, mismatched handoffs and incomplete evidence exit 2. The [batch checker](#check-proposed-translations-before-a-release) returns 1 for rows requiring attention. See [the comparison and its limits](BENCHMARK.md) for the exact denominators, evidence checks and manual audit path.
