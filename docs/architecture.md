# Which approval still applies?

A release engineer sees the same English string, component and translation in two builds. A translation memory returns a perfect string match. The reviewer has a different question. **What will happen if a user presses the button now?**

Consider **Load** in a materials tester. The old button opened a plan. The new one applies a physical load. The key and label survived the change. If the action keys also stayed the same, a check of approved terminology alone would carry over **载入方案**. The changed description is enough reason to stop. A reviewer must record the real effect and obtain terminology for it before **施加荷载** becomes a recommendation.

## Follow a change across releases

1. **Freeze what was observed.** The release owner keeps an earlier action record with its control, version and exact description. The [history register](../domain/history.json) illustrates versioned observations. A current directory and its newly generated inventory cannot establish what used to be true.
2. **Retrieve the candidates.** The CLI's `knolo build` creates a V4 pack from 48 files. Core reads those packed records and assembles a V5 image with a read-only Box policy. A local MCP client queries a family such as `skiffrelease`. The same query finds several controls, stale approvals and attempted renewals. It reads every hit. The CLI exports, verifies and cites a bundle per search.
3. **Check what was retrieved.** Bind the image, state root, query, object references and bytes to the expected inventory. Reject broken evidence. A complete retrieval can legitimately contain conflicting instructions. A separate working note can challenge an archived decision without changing the archived bytes.
4. **Compare the actions.** Identify the control by product, source label, target locale, component, control type and surface. Resolve each release independently. Look for each frozen observation in two ways, by control and version, then by action ID and version. A recorded action cannot silently move to a different control. Check the earlier observation and any frozen target. One action spanning both versions needs matching observations at both ends. Missing, ambiguous or contradictory history cannot authorize reuse.
5. **Test the wording.** With the same scope and effect, a different note requires review. For a genuine copy edit, a language owner can record one precise confirmation. A change in the object, quantity, audience, permission or business effect needs accurate action keys and a matching term. Check locale, scope, effect, status and inclusive version limits even after copy-edit review. Retain the rejected alternatives.
6. **Pass it on.** A reviewer supplies the expected case and version independently. The checker recomputes the decision and compares the entire handoff. For new source lists, verify a report against the expected request, inputs and trusted pins. A valid file establishes consistency under those inputs. A person still decides whether to ship.

## A narrow exception for copy edits

The release owner supplies the trusted history digest separately. The language owner controls a separate, current review register and its digest. A confirmation binds the request and versions to a comparison of the historical pin, the relevant source cards in stable order and any separate draft. A punctuation edit, a change to an applicable card, an expired review or a new release can invalidate that match. A confirmed copy edit cannot renew an expired term, reverse a withdrawal or select between conflicting approvals.

The [copy-edit walkthrough](../domain/CHANGES.md) includes an exact match and a one-character change. Users supply UTF-8 files without a byte order mark. Notes must be in NFC, without surrounding whitespace. Internal spaces and punctuation matter. The scratch field on the page only compares characters. It never creates a confirmation.

## A receipt that is right for the wrong button

All three Release surfaces have one shared query. The returned cards explain why the same approval can be accepted once and rejected elsewhere.

| Surface at v12 | Controlling evidence | Decision |
| --- | --- | --- |
| Bulletin board | `change-31` still publishes immediately. `term-14` authorizes the existing translation through v13. | Keep **发布** |
| Editing desk | `change-57` now releases a lock. `term-14` is still in date, but covers publication. `term-36` expired and `term-41` was revoked. `term-37` covers the new action. | Replace with **解除锁定** |
| Handoff panel | `change-72` only queues the draft. `term-54` proposes **送审** and awaits approval. | Hold for review |

Switch the editing desk back to v11. The button used to publish the draft, so the earlier approval was appropriate. A version number can change the applicable records even when every word on the button stays the same.

[Release query bundle](../evidence/bundle/qr_e01ebfc5cefc46d3ae3497ca.json) · [CLI verification](../evidence/verify/qr_e01ebfc5cefc46d3ae3497ca.json) · [CLI citation](../evidence/cite/qr_e01ebfc5cefc46d3ae3497ca.json) · [Retrieved object index](../evidence/index.json)

## Where proof stops

| Question | Check | What still needs judgment |
| --- | --- | --- |
| What did the query return? | Image pin, portable query bundle, official verification and citation | Is this the right pin, and did the catalog include everything important? |
| Which approval applies? | Separate history, action, status, scope, version and recorded exclusions | Are the action descriptions and the two registers truthful and current? |
| Is this wording safe to ship? | Decision and replayable rationale for the specified control | A language owner reviews actual meaning, fluency, placeholders and product behavior. |

Digests detect substitution against trusted values. They do not establish a signer's identity or the freshness of the trust source. Replacing both a register and its trusted pin, or replaying an old pair together, defeats that protection. **If actual behavior changes while every input stays the same, this review cannot detect it.**

## When to use this

A small team already sharing one trusted table can use a local index. Grouping reduces the number of cards to read in this exercise. A Knolo bundle adds a portable record for a second reviewer who needs to replay a retrieval away from the original machine. It also costs a build, a capture and verification. [Compare the methods](../domain/BENCHMARK.md).

No live model is needed. A future advisory step could flag a changed audience or object and suggest a question for the reviewer. With synthetic data and no measured benefit on real translations, the pack leaves this out. Such a hint must never write the register, change a decision, or clear a hold.
