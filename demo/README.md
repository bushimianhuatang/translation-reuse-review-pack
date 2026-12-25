# Translation Reuse Review Pack

Open [index.html](../index.html) directly in a modern browser with JavaScript enabled. The page works offline without a server. It uses system fonts, so Chinese text requires a font with Chinese glyphs. Keep the rest of the pack for independent checks and rebuilding.

## Try it in a minute

1. Start on **Load**. A test plan becomes a physical load. The action description changes while the stored scope and effect stay the same. Compare what the earlier rule would keep with the current review hold.
2. Select **See the correction**. The second test updates the action and supplies its own approved term. **Source & history** shows the older approval alongside the new one, the earlier and current reasoning, and the original test inputs. **Remove** shows what happens when the action is corrected without a new term.
3. Choose **Wording only**, then **See exact confirmation**. A fictional review covers one precise edit to the Save description. Open **Try changing the note**. Add a space or change a letter, then restore the original. Close the dialog and choose **See the next edit** to inspect an independently computed punctuation change.
4. Choose **Knolo + draft**. An archived query retrieved the original bulletin records. A proposed private preview changes only the local note. Open **Receipt & cite**, then **See original decision** to compare the saved public release. **Back to draft** returns to the same comparison.

These eight local tests are separate from the scored archive. Only the bulletin test uses retrieved records. Its receipt covers the original records alone. The browser selects saved results. It never records a real confirmation or changes an approval.

The note editor checks one string live against the confirmed description with every other field held fixed. It preserves spaces and performs no Unicode normalization. An exact text match alone cannot validate a request or authorize a translation. The full rule checks the release history, inputs and review register separately. Closing the dialog discards your text. The draft cannot enter a handoff.

## Explore the ten archive cases

Open **Editing desk** from the first screen. Compare v11 with v12. The label stays **Release**, but the later action returns an editing slot and keeps the story private. Select the highlighted approval to see why an entry still within its date range cannot authorize the old wording here.

Switch to **Bulletin board** and **Handoff panel**. The location changes while the query stays the same. The small English glosses explain the Chinese wording. Pending wording leaves the review target empty. **All 10 cases** opens the complete set. The ten cases use eight archived queries. Local rules decide which records apply.

Use Tab to reach controls, Enter or Space to activate them, and Escape to close a dialog. Left and right arrows also select a neighboring example, stage, Release location or version. Home and End select the first or last option in those groups.

- **Inspect evidence** shows every retrieved record for this control family. Open a row to see the original text and object ID. “Cited” and “Ruled out” can overlap. An expired approval may explain a past choice while doing nothing to authorize it today.
- **Receipt & cite** displays the saved verification output, citation and exported bundle. Expand any of them to read the embedded text and its relative source path. These outputs concern the recorded query and image. A verified query alone cannot approve a translation.
- **Compare methods** separates a direct text carryover, a full scan, a plain Python bucket index and the archived Knolo hits. Switch between all decisions and the later version alone. Inspection counts describe inputs to the rule. The [comparison notes](../domain/BENCHMARK.md) explain how the synthetic references and counts were made.

## Change one condition

Select **What if…** on the v12 editing desk. The term for unlocking a draft has an approval in the recorded case. What happens if that approval is still pending? Compare **As recorded** with **Hypothetical**. Select either side or use the left and right arrow keys to inspect the reasoning. Escape returns to the original decision.

Eight v12 cases have [local tests](../domain/probes.csv). At build time the policy runs on a copy of the source catalog with one status or version boundary changed. The seventh test, **Share** on the review sheet, also needs a separate [hypothetical v12 observation](../domain/probe-observation.json). The recorded history has no such observation. Both runs of that test hold the extra observation fixed and vary only the end version. The builder checks that the unedited test yields the same displayed decision as the archive.

The builder checks the computed outcome and target against the test expectation. It embeds the measured result and explanation. The fixed request stays the same. The test creates no query receipt and never changes the archived evidence or the downloadable decision. Cases without a test have no **What if…** button.

## Take one decision away

**Save decision** offers the selected handoff as UTF-8 JSON and shows its independent check command. Confirm the expected case and version yourself. If your browser blocks local downloads, choose **Select JSON**, copy the text and save it under the displayed filename. The page cannot tell whether your browser wrote a file.

For the opening Load example, save the file next to the page and run the displayed command.

```sh
python -B domain/changes.py verify-handoff change-load-stale-v2.json --case load-stale --version 2
```

This checks a saved test against the pack’s comparison inputs. It does not verify a newly typed draft. For the v12 editing desk, place the saved file next to the page and run

```sh
python -B domain/review.py verify-handoff handoff-editor-v12.json --case editor --version 12
```

The [review tool](../domain/README.md) recomputes the result from the fixed request and archived evidence. It checks consistency within this pack. The handoff is unsigned and does not contain the full archive.

## Rebuild the page

Use Python 3.10 or newer and its standard library. From the directory containing `index.html`, build the page in one command.

```sh
python -I -B -S demo/build.py
```

To compare the existing HTML against a fresh in-memory build without writing it, run

```sh
python -I -B -S demo/build.py --check
```

The builder reads [showcase.json](../domain/showcase.json), [changes.json](../domain/changes.json), [the query index](../evidence/index.json), the original source records and the archived artifacts. It calls the pack’s Python checks, recomputes both presentations and requires exact data matches. The draft’s original records must match the saved query. It separately runs the plain Python index control on the local records. The page includes those measured control scores alongside the three showcase methods.

If the underlying inputs change, first complete the matching archive and verify the history and review sources. Recompute both presentations before rebuilding the page.

```sh
python -B domain/review.py build
python -B domain/changes.py build
python -I -B -S demo/build.py
python -I -B -S demo/build.py --check
```

A failed build exits with an error. It leaves any previous page unchanged, so treat that page as stale until the check passes.

[The template](shell.html.in), [styles](layout.css), [review script](review.js) and [action comparisons](journey.js) are build inputs. Edit them here and rebuild. Each generated page embeds the checked data, original records, full receipt texts and locally drawn SVGs. Its content security policy allows the specific inline script and stylesheet by hash. The hashes protect execution within the page. They cannot authenticate a replacement pack.

The browser displays evidence, checks draft text equality and prepares user-requested exports. It issues no queries, runs no verification command, requests no external resources and uses no persistent browser storage. No decision publishes or edits a translation.
