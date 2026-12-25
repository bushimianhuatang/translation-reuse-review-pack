# When a matching approval is insufficient

From the pack root, run this read-only check with Python 3.10 or later.

```sh
python -I -B -S experiments/reuse.py
```

The script reads only the [48 cards](../domain/records/) and [ten requests](../domain/requests.json). It assumes the supplied catalog and imports no project code. It asks one question per request at v12. **May the exact v11 translation stay in the draft?** Every other result counts as a stop, including an approved replacement. This check does not choose replacements or score language quality.

The old wording must be the sole surviving approval at v11. At v12, require one active scope and effect for this location, remove withdrawn phrases from matching approvals and keep only if the old text alone survives. Two requests qualify and eight require a stop.

| Shortcut at v12 | Keeps | Wrong among keeps | Missed among eight stops | False keeps |
| --- | ---: | ---: | ---: | --- |
| A live approval for the old text matches any active meaning | 5 | 3/5 | 3/8 | call, discussion, reminder |
| Also require one active meaning | 4 | 2/4 | 2/8 | discussion, reminder |

[Call controls](../domain/records/change-702.md) have two audio directions. Requiring one meaning catches this conflict but still misses [competing translations](../domain/records/term-302.md) and [a withdrawal](../domain/records/term-402.md). All checks use the same source cards and make no queries.

## Count repeated evidence separately

For each endpoint, take the active action cards and, for one meaning, its term history through that version. At a gap, retain the records on both sides of the gap. The v11 decision uses the earlier set. The v12 decision uses the union of both sets. Count a card at most once per decision. These 20 decisions have **55 context links to 33 distinct cards**. Context includes rejected alternatives. These counts say nothing about the minimum evidence necessary or the validity of a receipt.

The final seven rows use other locations already in these families. The script derives each old phrase from v11 approvals and checks it against v12. All seven keep their labels. They illustrate reuse within this synthetic catalog and are excluded from the ten-request comparison.

## What the new description check costs

The independent count above isolates approval logic. It has no user-input mode. Use [the guarded CLI](../domain/CHANGES.md) for an actual draft. To replay the failure and compare it with the current rule, run

```sh
python -I -B -S experiments/overhead.py
python -I -B -S experiments/regression.py
python -B domain/test_guard.py
```

The first experiment uses the preserved term-only function and the production rule on the same eight deliberately difficult comparisons. The term-only function uses the action keys and approvals. It has no way to check a local description against a frozen release. The new check can withhold a result. It cannot authorize a term. For the bulletin case the additional local note is outside the scope of the original receipt.

| Challenge | Terms alone | With observations | Follow-up |
| --- | --- | --- | --- |
| Load now applies a physical load | Keep 载入方案 | Review | Correct the action keys |
| Load with a new action and approval | Replace | Replace | Use 施加荷载 in the draft |
| Remove now counts folders | Keep 删除 {n} 个文件 | Review | Record the new unit |
| Folder action without a folder term | Review | Review | Obtain the corresponding approval |
| Small wording edit | Keep | Review | Ask whether the behavior changed |
| Same edit with the precise review | Keep | Keep | The independent term still applies |
| Later punctuation change | Keep | Review | Request a fresh review |
| Local bulletin note makes publication private | Keep | Review | Clarify audience and effect |

**One referral becomes six.** Three additional holds involve a change of behavior, two concern exact wording. Some of the extra work is deliberate friction for harmless edits. These are related cases with synthetic outcomes. They provide no population accuracy estimate.

With both control and action-ID checks enabled, one local run took **0.374 ms** for terms alone and **1.053 ms** with observations per eight decisions. Across three consecutive runs, the respective medians ranged from **0.367 to 0.374 ms** and **1.034 to 1.053 ms**. Each run used 101 paired rounds and alternated which function went first. These synthetic measurements vary with machine load. They do not predict a team's review time.

Both functions receive preloaded records. The protected timing includes looking up active IDs at both releases, hashing each pair and comparing observations. Timings exclude interpreter startup, file I/O, index construction, query checks and human work. Preparing and protecting the release snapshots and latest review register is additional work. Human review time was not measured.

The regression script repeats the original 2,048 combinations in both orders through **both** layers using an independent [past observation](history.json). It also renames and shuffles all twenty decisions, applying the same renaming map to the frozen observations. The guard tests include a second synthetic Load control, a shared interval with and without a second observation, mixed blocking facts and the seven additional surfaces. The original approval experiment and the eight description comparisons are outside the twenty reference judgments.
