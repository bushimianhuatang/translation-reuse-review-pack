# Testing the review pack

Run all commands from the directory containing `index.html`. Keep the input files byte-for-byte intact. The package works offline once you have the tools for your chosen level of review.

For the short route, run `python -I -B -S quickcheck.py` with Python 3.10+. It uses only the standard library and local scripts. It checks the recorded files and the built page without calling Knolo. It expects the three-row batch to exit 1 for the intended reasons. The quick check itself returns 0 on success. See step 4 for official replay.

## Start with a plausible wrong answer

Read the **Load** example in [Action changes](../index.html). The test bench still says it opens a plan in its action keys, but the new description says the operator applies force. The result must be **Review**, with an empty target. **See the correction** supplies both an accurate action and its own term approval. In **Remove**, changing only the action leaves a missing term. A folder count must never inherit the word for files.

Run the following from the pack root.

```sh
python -B domain/test_guard.py
python -B domain/changes.py check
python -I -B -S experiments/overhead.py
```

- Test a different control with a mortar specimen. A note-only edit holds the label. Correcting the action still leaves a gap. A pending term cannot close it. An approved term for that action can.
- Use the [working example](../domain/CHANGES.md) for a harmless edit, a precise confirmation and a subsequent change to punctuation. Replay the saved report after the second edit. It must fail.
- Keep both versions frozen. Replace only the target card's note with the old wording and refresh the editable inventory. The historical conflict must still stop reuse. Move an already observed action ID to a different component at the same version. It must stay on hold even if a location lookup alone would find nothing. A shared action interval needs observations at both ends. Test missing observations and contradictory, expired or withdrawn authority separately.
- A changed note can coexist with a terminology problem. Read the supporting and rejected records as well as the first reason. Confirming a harmless edit leaves the independent term policy in force.

**Cost of caution.** A previous executable applied the old wording in three draft checks. Two actions had changed (Load and Remove). The third was a copy edit (Save). The new check withheld all three until clarification. The separate [eight-case comparison](../experiments/README.md#what-the-new-description-check-costs) calls the preserved term rule on the same data as the new rule. Referrals grow from one to six. Three added holds concern behavior and two concern wording. That comparison includes features the older executable did not have. Neither set measures field accuracy or human review time.

## 1. Read a decision before looking at the answer

Open [the request list](../domain/requests.json) and [the original records](../domain/records/). For each button, first decide what clicking it does in the old and new versions. Then decide which wording, if any, has authority. Only then compare your answer to the [reference judgments](../domain/reference.csv). AI agents wrote the reference judgments. The examples are paired synthetic tests, with no independent human labels.

| Challenge at v12 | Case | Inspect these IDs first | What should happen |
| --- | --- | --- | --- |
| Safe carry | `bulletin` | change-31, term-14 | Keep the publication label. |
| Same control and source, different effect | `editor` | change-56, change-57, term-14, term-37 | Preserve privacy in the draft by recommending Unlock. |
| Gap between approvals | `inbox` | term-101, term-102 | Block reuse between the expired approval and its renewal. |
| Old and current terminology | `filters`, `discussion` | term-201, term-202, term-301, term-302 | Apply the sole current rule for filters. Ask a person when two active terms disagree. |
| Missing authority or facts | `handoff`, `sharing` | term-54, change-601, change-602 | Leave the target blank while the term is pending or the behavior is unknown. |
| Simultaneous withdrawal | `reminder` | term-401, term-402 | Honor a withdrawal despite an active listing. |
| Same wording after the operation changed | `trash` | change-501, change-502, term-501, term-502 | Keep the wording only because the new destination has its own approval. Retain the placeholder. |
| Conflicting action descriptions | `call` | change-701, change-702 | Resolve the disagreement before choosing a term. |

## 2. Check the policy and the page

With Python 3.10+ and no third-party packages, run

```sh
python -B domain/test_review.py
python -B domain/review.py check
python -B domain/review.py benchmark --archive
python -I -B -S demo/build.py --check
```

The pack retains the earlier 33 review and nine batch tests. Two checks exercise the preserved terminology-only function directly. One covers a new control without release history. The other deliberately reproduces the old counting-unit error. They document the behavior of that layer. The separate [history tests](../domain/test_guard.py) exercise the protected entry point. Use the public review and batch commands for actual decisions.

Expect successful exits. The checks compare the current sources to the evidence inventory and saved outputs. They regenerate the decision data and page in memory. Read the [method definitions](../domain/BENCHMARK.md) before interpreting the results. Counts in the comparison describe card inspections, without the overhead of validating the archive. They do not measure elapsed time.

An [independent binary check](../experiments/README.md) reads the 48 original cards and ten requests without importing the review engine. At v12 a shortcut that accepts any active matching approval reuses five labels. Three of those five conflict with the stricter rule. Requiring a single active meaning still misses a withdrawal and a terminology conflict. This companion check also counts 55 context links to 33 distinct cards across both versions. It does not score fluency.

[The independent regression](../experiments/regression.py) renames and shuffles all 20 paired judgments. It also compares a set-based reference with the policy for 2,048 constructed combinations of action descriptions and terminology statuses in forward and reverse order. These are software invariants. They are not observations of real translators or additional production examples.

```sh
python -I -B -S experiments/reuse.py
python -I -B -S experiments/regression.py
python -B domain/test_batch.py
python -B domain/batch.py archive domain/examples/matched.json --json
```

Each command above should exit 0. The [three-row release example](../domain/examples/needs-review.json) deliberately stops the batch with exit 1 after printing the review. Input and handoff files must use UTF-8 without a BOM. A malformed batch or a broken evidence chain should exit 2 without a partial report.

Try a counterfactual in [probes.csv](../domain/probes.csv). When the pending term for the handoff panel becomes approved, the draft can say **送审**. Move the inbox renewal one version earlier and the carry becomes valid. The test harness changes one field per run in memory. For Share, both sides use a separately identified [hypothetical observation](../domain/probe-observation.json). Those altered catalogs have no archived receipts.

## 3. Give a skeptical colleague a decision

In **Load**, choose **Save decision** and download the unchanged first case. Save it beside `index.html`.

```sh
python -B domain/changes.py verify-handoff change-load-stale-v2.json --case load-stale --version 2
python -B domain/changes.py verify-handoff change-load-stale-v2.json --case load-rescoped --version 2
```

Expect exit 0 for the held decision and exit 2 for the wrong comparison. **Wording only** lets you try an unsaved edit. The download still contains the selected recorded case. See [the page guide](../demo/README.md).

In **Editing desk**, select **v12**, then **Save decision** and **Download JSON**. Put the saved file next to `index.html`.

```sh
python -B domain/review.py verify-handoff handoff-editor-v12.json --case editor --version 12
python -B domain/review.py verify-handoff handoff-editor-v12.json --case bulletin --version 12
```

The first run must exit 0. The second must exit 2 even though both surfaces use the same receipt. The colleague supplies the expected case and version from their assignment. Do not copy those arguments out of an untrusted handoff. The check compares a fresh derivation with the file. It cannot establish who created the file.

## 4. Reproduce the retrieval

These local tests check consistency without running Knolo. Use the [pinned official tools](../knolo/README.md) for actual receipt verification, citation, record recovery and a fresh build. The [original requests](../evidence/mcp/requests.jsonl), [original responses](../evidence/mcp/responses.jsonl), [bundles](../evidence/bundle/), [verified outputs](../evidence/verify/) and [citations](../evidence/cite/) are included for inspection.

| Recorded check | Observed result |
| --- | --- |
| Two source builds and two Core assemblies | Same V4 bytes and same V5 bytes |
| [Cold build](../knolo/README.md#cold-build-without-recorded-evidence) from 48 cards, fixed configuration and pinned tools, without prior evidence | [Six stable artifacts matched](../knolo/cold-run.json), eight fresh receipts verified and replayed |
| Eight family searches, up to 16 hits each | 48 distinct records read back in full, largest group 10 |
| Clean replay with one V5 and eight bundles as the only evidence inputs | All 48 original files recovered. Eight CLI verification outputs, eight citations and one image check reproduced byte for byte. |
| Wrong image, wrong pin, denied policy, incomplete set or damaged local copy | The six recorded command failures and the denied search and read match the expected outcomes |
| Replay program's additional tests using the isolated Windows environment | 13 replay checks and 35 cold-input checks rejected the test inputs |

The [second build log](recorded/second-build.txt), [V4 check](recorded/second-v4.json), [V5 check](recorded/second-v5.json), [replay inputs](recorded/replay-inputs.json), [negative runs](recorded/negative.json) and [offline test summary](recorded/offline-tests.json) record the local checks. The negative log is an extract. Two error messages omit temporary directory prefixes. The exported receipt files and official verify and cite outputs are preserved byte for byte. These records describe the run and carry no signature. The cold log uses “published” for the evidence distributed with this folder. The field names refer only to the reference build.

A new capture can have its own query IDs and times. Compare pins, returned records and authorization, then verify the new capture with its own bundles. Never mix artifacts between runs.

The recorded run used Python 3.12, Node 22.23.5 and reviewed tool archives in disposable, offline Windows AppContainers. It exercised the capture and replay logic through the Windows isolation controller. Direct Box returned no image on that host. A Linux guest could not start. The Linux launcher and native Box recipe remain untested. The shipped V5 is the result of the two-step CLI and Core build.

## Limits worth testing yourself

- An intact approval outside the requested scope is a sound piece of evidence for rejecting a translation.
- Inventory checks cannot expose an omitted real-world policy if the inventory itself was incomplete.
- The terminology owner must supply structured meanings, status, dates and wording. This pack cannot infer the action from a screenshot or translate arbitrary prose.
- No part of the demonstration publishes text, approves a production release or authenticates the author of the pack.
