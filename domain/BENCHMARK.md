# What the comparison measures

**Grouping narrows the list of cards to inspect.** An ordinary Python dictionary and the recorded searches deliver the same cards to the same rule here. The archive adds a portable chain from a saved query to an image, returned objects, verification results and a citation. A reviewer working alone with a small stable table can use the local rule directly.

## Audit before scoring

Open [requests.json](requests.json) and [the source cards](records/) first. For each request, judge the old version, then change only `version` to the target. Write down the outcome, exact target or no target, and IDs needed to defend it. Include the old authority and any decisive reason to reject an apparent match. The matching policy is described in [the guide](README.md#how-the-rule-works).

Start with the three Release locations. All use the same component, type, source, locale, old text and query. Then try the reminder with a simultaneous approval and withdrawal. Finally inspect the review sheet, where a complete retrieval still leaves a missing version.

[reference.csv](reference.csv) contains 20 explicit judgments with short rationales. These were authored case by case from the synthetic cards before running the rule, separately from the implementation. They are an AI-authored reference for a reproducible check. Independent human adjudication and real product validation have not been performed. The policy and the handoff verifier never read this file. The benchmark reads it to score results and stop publication when a required basis is missing.

## Repeat the scoring

From the directory containing `index.html`, run

```sh
python -B domain/review.py benchmark --archive
python -B domain/review.py benchmark --archive --json
python -B domain/test_review.py
```

The JSON report keeps the three displayed methods under `metrics.methods`. The separate `plainIndex` control includes the IDs actually selected per decision. Its dictionary is built from local cards without reading any query outputs. In all three rule runs the decision function receives a request and cards. It has no scenario-name branches, lookup table of outcomes or access to the reference judgments.

### Target version alone

This is the more informative slice for an editor shipping v12. Ten old translations were eligible at v11. Only two remain eligible at v12.

| Method | Exact decision and text | Wrong / reused | Missed stops | Human | Supporting IDs | Card inspections | Decisions with archived query links |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Copy the unchanged label's old translation | 2/10 | 8/10 | 8/8 | 0 | 0/35 | 0 | 0 |
| Same rule on every source card | 10/10 | 0/2 | 0/8 | 6 | 35/35 | 480 | 0 |
| Same rule on plain Python groups | 10/10 | 0/2 | 0/8 | 6 | 35/35 | 68 | 0 |
| Same rule on archived hits | 10/10 | 0/2 | 0/8 | 6 | 35/35 | 68 | 10 |

The rule recommends two replacements, explicitly blocks two expired or withdrawn uses, and holds four cases for review. The last two categories account for all six human referrals. Copying all old labels avoids referrals by making eight unsafe carries under this policy.

### Both versions

The ten v11 controls are positive examples by construction. Counting them dilutes the copy baseline's error rate from 80% to 40%. These 20 decisions come from ten paired requests with shared evidence.

| Method | Exact decision and text | Wrong / reused | Missed stops | Human | Supporting IDs | Card inspections | Decisions with archived query links |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Copy the unchanged label's old translation | 12/20 | 8/20 | 8/8 | 0 | 0/55 | 0 | 0 |
| Same rule on every source card | 20/20 | 0/12 | 0/8 | 6 | 55/55 | 960 | 0 |
| Same rule on plain Python groups | 20/20 | 0/12 | 0/8 | 6 | 55/55 | 136 | 0 |
| Same rule on archived hits | 20/20 | 0/12 | 0/8 | 6 | 55/55 | 136 | 20 |

- **Wrong / reused** counts decisions to retain the old label when the reference withholds it, divided by all decisions to retain it. **Missed stops** uses the eight reference cases that forbid or hold reuse. Neither rate estimates performance on another catalog. An empty denominator gives an undefined rate.
- **Exact** requires both the outcome and the exact target, including an unset target. The lexical baseline copies the old pair in the input row. It reads zero action or term cards.
- **Supporting IDs** counts distinct required card IDs per decision that the rule actually cites. It includes historical authority, expiry, conflicts, pending wording and withdrawals. The JSON distinguishes availability in the input subset from use in the resulting explanation. Both are 55/55 for the three rule runs. The same physical card may matter to several decisions.
- **Card inspections** sums the number of records supplied per decision, before caching. The full scan supplies 20 × 48. The ten locations use groups of 10, 10, 10, 5, 5, 5, 6, 6, 5 and 6, repeated for two versions. The three Release locations share one group. Across the whole panel the union is all 48 cards. Inventory validation, image checks, dictionary construction and search work are additional. The counts establish no speed, cost or accuracy advantage over local grouping.
- **Traceability** counts decisions with complete cited support and a linked archived query. Twenty such decisions reuse eight receipts. A local rule can still list supporting document IDs. The archived method additionally binds them to actual read objects.

## What the offline check reads

The [index](../evidence/index.json) lists eight family queries. The [saved requests](../evidence/mcp/requests.jsonl) and [responses](../evidence/mcp/responses.jsonl) contain eight searches and 48 object reads in addition to setup and status calls. There are eight [bundles](../evidence/bundle/), eight archived [verification outputs](../evidence/verify/) and eight [citations](../evidence/cite/). Reproducing the comparison uses the packaged files and Python only. It makes zero live queries.

1. The loader checks the independent file inventory, the saved input digests, the V5 image's byte digest and its recorded state and commit identifiers.
2. It joins raw calls by message ID and object ID. It compares query words and limits, saved receipt IDs, recorded policy, plan and result identifiers, allowed objects, ranges, full excerpts and read payloads. The text and structured forms of each search and read must agree.
3. It checks the archived allow result and the citation's bundle digest against the same image and query. The complete returned family must match the source inventory, including competing and withdrawn cards. Even an irrelevant missing card stops the run.
4. Only the saved hit records supply action and term cards in the archived evaluation. All three rule paths also check the same independently pinned release observations. Those additional history lookups are outside the card inspection counts. The full and plain-index evaluations run separately. A displayed decision includes a checkable handoff for its own version.

This is a consistency check against recorded outputs. The Python code does not execute an official verifier, recreate an image, certify an organization's authority or judge natural-language fluency. The snapshot requires its original records and saved files for these cross-checks. Rebuilding a new query archive is a separate operation.

## Challenge the result

- [probes.csv](probes.csv) changes exactly one status or interval endpoint per test in a local in-memory copy. Eight expected reversals cover pending approval, withdrawal, renewal, overlapping terms, the new recovery destination, missing action coverage and competing action descriptions. They create no new receipts. Version pairs test one changed request field and may cross several effective dates at once.
- A separate [hypothetical observation](probe-observation.json) is fixed on **both** sides of the local tests. The Share exercise asks whether extending an existing action through v12 would close a gap if a reviewer also had a v12 observation of that same action. Without the extension there is no active card. Without the separate observation the shared action remains unverified. Neither the archived run nor user requests use this fixture.
- [test_review.py](test_review.py) removes each of the 48 indexed hits in turn and checks that evaluation stops. It swaps object IDs of equal-length cards, crosses real receipt and citation paths, reverses ordering, and checks empty and duplicated hits.
- Each of the 55 required handoff links is removed in turn. Other tests change a verdict, swap two Release cases with the same receipt and identical v11 verdict, substitute a different valid receipt, and move an evidence object. Every altered handoff must fail.
- A new synthetic control with fresh IDs, a different label and a named placeholder exercises the rule outside the showcase. The [guide's settings example](README.md#review-your-own-request) provides an additional location to try manually.
