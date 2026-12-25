# Check what a button does before reusing its translation

Start in the pack root with Python 3.10 or later. Everything here is synthetic. Run `python -B domain/changes.py show` for eight comparisons. The old column evaluates terms alone. The protected column also compares observations of the control at each release. A blank target means that a reviewer must resolve the evidence.

## Try a copy edit in a fresh folder

These commands work offline. Use fresh names for all outputs. The only edits below are to a **copy** of the current action. The release owner keeps [the earlier descriptions](work/history.json) separately. The example pins below belong only to this fictional exercise.

1. Copy the working cards and set the new Save description back to the earlier sentence. The final period is part of the note.

```sh
python -I -B -S -c "import shutil; shutil.copytree('domain/work/cards', 'trial')"
python -I -B -S -c "from pathlib import Path; p=Path('trial/draft-new.md'); p.write_bytes(p.read_bytes().replace(b'on this device.', b'on the device.'))"
python -B domain/review.py inventory trial --save start.json
python -B domain/review.py local domain/work/requests.json --case save-check --records trial --inventory start.json --history domain/work/history.json --history-sha256 6754d900272297bfc863827e9e7c3ee46f1b7b15ed82b2a610a8e8121cbff3b1
```

Expect **keep** and **保存**. A distinct action card describes each release. The old note matches the historical capture.

2. Change only “the device” to “this device”. Check the inventory again after each intentional edit. An old inventory stops the command with exit 2.

```sh
python -I -B -S -c "from pathlib import Path; p=Path('trial/draft-new.md'); p.write_bytes(p.read_bytes().replace(b'on the device.', b'on this device.'))"
python -B domain/review.py inventory trial --save edited.json
python -B domain/review.py local domain/work/requests.json --case save-check --records trial --inventory edited.json --history domain/work/history.json --history-sha256 6754d900272297bfc863827e9e7c3ee46f1b7b15ed82b2a610a8e8121cbff3b1 --json
```

Expect **review**, `description-changed` and a null target. Read `decision.guard.before`, `after` and `pair`. Ask the interface owner whether the destination, audience, permissions, object or unit changed. If anything material changed, assign the correct new action keys and obtain a matching term approval. A copy-edit review is inappropriate in that case.

3. Supply [the fictional language owner's register](work/confirmed.json) for this exact edit. It records unchanged behavior. Verify a saved decision using the same independent inputs.

```sh
python -B domain/review.py local domain/work/requests.json --case save-check --records trial --inventory edited.json --history domain/work/history.json --history-sha256 6754d900272297bfc863827e9e7c3ee46f1b7b15ed82b2a610a8e8121cbff3b1 --confirmations domain/work/confirmed.json --confirmations-sha256 0e45ba6b7a44eaaa0a0187198ad269414e655ba75618890f6a3d3d73d3bb954c --save-report checked.json
python -B domain/review.py local domain/work/requests.json --case save-check --records trial --inventory edited.json --history domain/work/history.json --history-sha256 6754d900272297bfc863827e9e7c3ee46f1b7b15ed82b2a610a8e8121cbff3b1 --confirmations domain/work/confirmed.json --confirmations-sha256 0e45ba6b7a44eaaa0a0187198ad269414e655ba75618890f6a3d3d73d3bb954c --verify-report checked.json
```

Expect **keep**, **保存** and exit 0 on both commands. A separate approved term still covers the action. An exact edit review cannot provide that approval.

4. Change just the final punctuation. Reuse the same register.

```sh
python -I -B -S -c "from pathlib import Path; p=Path('trial/draft-new.md'); p.write_bytes(p.read_bytes().replace(b'device.', b'device!'))"
python -B domain/review.py inventory trial --save later.json
python -B domain/review.py local domain/work/requests.json --case save-check --records trial --inventory later.json --history domain/work/history.json --history-sha256 6754d900272297bfc863827e9e7c3ee46f1b7b15ed82b2a610a8e8121cbff3b1 --confirmations domain/work/confirmed.json --confirmations-sha256 0e45ba6b7a44eaaa0a0187198ad269414e655ba75618890f6a3d3d73d3bb954c --json
```

Expect **review**, `confirmation-stale` and a null target. Add `--verify-report checked.json` to the last command. Expect **exit 2** without a partial decision. Internal spaces, capitalization and punctuation count. The parser rejects decomposed Unicode that is outside NFC, outer spaces, and files with a byte order mark. Use UTF-8 without BOM for every file. Keep one compact JSON line ending in LF for each card.

## Bring a different control or a batch

Use [the request and source formats](README.md#bring-a-local-source-list). Replace the example paths and pins with the ones for your release. A single request can be a new object or an array. A batch is an array with one extra field, `proposed`, per row. A proposal never counts as a term approval.

```sh
python -B domain/batch.py local domain/work/batch.json --records domain/work/cards --inventory domain/work/inventory.json --history domain/work/history.json --history-sha256 6754d900272297bfc863827e9e7c3ee46f1b7b15ed82b2a610a8e8121cbff3b1 --save-report batch-check.json
python -B domain/batch.py local domain/work/batch.json --records domain/work/cards --inventory domain/work/inventory.json --history domain/work/history.json --history-sha256 6754d900272297bfc863827e9e7c3ee46f1b7b15ed82b2a610a8e8121cbff3b1 --verify-report batch-check.json
```

Both commands exit **1** because three rows require review. Supplying the matching register and its pin on a **new** check clears only Save. Load and Remove still require review. Single-request review exits 0 for a completed analysis, including a hold. Batch exits 0 only when all proposals match. Either command exits 2 for malformed inputs, broken evidence or an inconsistent report. Verification always recomputes against the explicitly selected sources. Use a fresh path with `--save-report`. Keep the inputs, inventories, reports and pins separately. Local comparisons have no retrieval receipt.

### What the two owners supply

**Check both the control and the action ID.** At each endpoint the release owner records one observation per control location and one per action ID. Both keys include the release number. An ID already assigned to another control at that release cannot be moved by changing the component, surface or inventory. The location may have no observation while the ID is already taken. Inspect `guard.identityConflicts` for the conflicting version, frozen record and working record. A copy-edit confirmation cannot clear this conflict.

The ID check covers every active card in the requested family, including other surfaces and term cards, against all observed action IDs at that release. A collision inside that input family puts the decision on hold. Other input families are evaluated separately. Inactive cards and observations at unrelated versions do not reserve an ID for every release. A new target ID remains eligible when only the earlier observation exists and no target observation contradicts it. A single card spanning both endpoints still needs a separate observation at each endpoint.

If a target release already has a frozen observation, the working target card must match that observation in full, including the ID, interval, action keys and note. This applies even to a different action ID from the earlier release. A mismatch returns no target. A copy-edit review cannot resolve a disagreement about the underlying records. Compare `guard.expectedAfter` with `guard.after`. In the bulletin example the recorded card is checked first, then the separate local `guard.draft` is compared with the earlier description.

- **Release owner.** Preserve an earlier release under its own change control. Make a history object with `schema` equal to 1 and an array `captures`. Each entry contains the integer `version` and the exact earlier action `card`. See [the small history file](work/history.json). Identify each observation by product, source label, locale, component, control type, surface and version. Retain the original ID, bucket, scope, effect and complete note. An interval may be shortened or extended if the old release is still covered. One card spanning both endpoints requires a separately frozen matching observation at **each** version. Prefer one action per release. Never create the previous description by copying the new one.
- **Language owner.** Check the before and after notes, structured action and term evidence independently. For a genuine copy edit, record the exact request ID, `from`, `version`, `pair`, `validThrough` and a concrete reason in a separately maintained [register](work/confirmed.json). Use `kind` equal to `copy-edit`, `role` equal to `language-owner`, and state `confirmed`, `pending` or `withdrawn`. Use one current entry per request, a positive integer revision and your latest register pin. Replace the pin after a revision or withdrawal. Only an active confirmed entry for this exact pair can clear the description hold. AI may suggest questions in a read-only review. It never approves an edit. No model is called.
- **Reviewer.** Obtain both expected SHA-256 digests from the appropriate owners through an independent channel. The flags `--history` and `--history-sha256` go together, as do `--confirmations` and `--confirmations-sha256`. Each digest covers exact file bytes. The pair digest covers the full request, historical pin, all cards in the family sorted by ID and any separate local draft. A different record, note, version or component needs a new comparison. A positive result is advice for a draft. It gives no authority to publish.

Without a custom history the tool uses the separately pinned [pack history](history.json). A new control without a matching capture stays on hold. This history freezes the earlier packaged data by version. Shared intervals are recorded explicitly at each unambiguous release. They do not independently demonstrate what the real interface did. The examples have no real owners or signatures. A hash detects substitution relative to a trusted value. It cannot establish identity, tell which pin is latest, detect a coordinated rollback of files and trusted pins, or catch an unreported change in behavior. If the inputs and both expected digests come from the same uncontrolled draft, the trust check is lost.

The main reason can name one blocker. Read `guard.status`, `guard.termFacts` when present, `support` and `rejected` together. An ended approval, a pending renewal and a withdrawal can coexist. A pending proposal may also coexist with a different valid approval. Only the term policy selects wording.

## Recheck a comparison

```sh
python -B domain/changes.py check
python -B domain/changes.py handoff --case polish-cleared --version 2 --save edit.json
python -B domain/changes.py verify-handoff edit.json --case polish-cleared --version 2
```

Use the independently expected case ID and version. A downloaded comparison binds both descriptions, every family card, the decision, supporting IDs and any applicable review or query. The bulletin example runs the same original query records through the policy with a separate local note. Its receipt covers only the archived cards. No query was made for the edit, and none of the seven local comparisons has a receipt. Rebuilding this panel checks the saved archive because the eighth comparison requires it. The local request and batch commands work without that archive.
