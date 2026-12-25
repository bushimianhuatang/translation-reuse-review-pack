# Translation Reuse Review Pack

**Yesterday “Load” opened a test plan. Today it applies force to a specimen. Would you ship the old translation?**

A localization reviewer can use this offline pack to check an existing label against two releases, see which approvals still apply and hand the evidence to a colleague. A verified Knolo query can stay valid even when the proposed translation has to change.

## Try it in a minute

Download the repository, extract it and open [index.html](index.html) locally. No account, server or build is needed.

1. **Load** shows the danger of unchanged action keys. Read the two descriptions. Choose **See the correction** to see what justifies **施加荷载** (apply a load).
2. **Knolo + draft** pairs a real archived query with a proposed local change. Compare the original public release with the private preview. Open **Receipt & cite** to see exactly which evidence can travel.
3. **Wording only** → **See exact confirmation** → **Try changing the note**. Add a single period. The exact match disappears.

![The old rule keeps the translation for opening a plan even though the new button applies force. The review holds the label.](docs/preview.png)

The page shows recorded decisions. Only the scratch field compares your typing live. It never approves, saves or uploads your changes. Seven change examples are local fixtures. The eighth adds a draft to archived records. **Editing desk** opens ten archived cases with eight real queries and two versions per case.

## Check it with your own inputs

From the root, use Python 3.10+ and its standard library. Replace `python` with `python3` where appropriate.

```sh
python -I -B -S quickcheck.py
```

Expect **PASS**. This checks local files and behavior. [Try one control or a draft batch](domain/CHANGES.md), then [recheck a colleague's decision](docs/testing.md#3-give-a-skeptical-colleague-a-decision). Keep trusted history and review pins separate from editable files. If every input stays the same, a change in the product itself is invisible.

## Replay one receipt

With official Knolo CLI 6.2.11 available, verify the **Release** query from the repository root.

```sh
knolo receipt verify evidence/bundle/qr_e01ebfc5cefc46d3ae3497ca.json --pack evidence/files.v5
knolo receipt cite evidence/bundle/qr_e01ebfc5cefc46d3ae3497ca.json --pack evidence/files.v5
```

| [Image](evidence/files.v5) · [Pin](evidence/pin.json) | Value |
| --- | --- |
| SHA-256 | `f42dc79821f21331c0c46fdf87cda3f1700ad34c1206bc75d3c3931a93a4965c` |
| State root | `sha256-fd170e5da83376561b50239e9330742a020572d8ee5e6a2b6827f3562f9ff467` |

[Verify output](evidence/verify/qr_e01ebfc5cefc46d3ae3497ca.json) · [Cite output](evidence/cite/qr_e01ebfc5cefc46d3ae3497ca.json) · [All queries](evidence/index.json) · [Tool lock and full replay](knolo/README.md)

**Build provenance.** Official `knolo build` 6.2.11 produced [V4](evidence/source.knolo). Core 6.2.4 assembled the mounted V5 from that pack with the Box 0.1.2 reader policy. MCP 0.2.4 served V5 over local stdio. Direct Box returned no image on the restricted Windows host. Native Linux Box remains unverified.

## What the evidence adds

Across the ten synthetic v12 cases, full scan, a Python index and Knolo retrieval with the same rules all matched the ten reference decisions. Both grouped methods inspected 68 cards. Six decisions required review. The reason to use Knolo here is the portable evidence behind a decision.

[Architecture](docs/architecture.md) · [Tests](docs/testing.md) · [Comparisons](domain/BENCHMARK.md) · [Independent checks](experiments/README.md)

For the [Knolo Challenge, Lane 3](https://github.com/HiveForensics-AI/knolo-core/issues/294). AI agents built and tested the original code, synthetic records, reference decisions, demo and documentation. The examples include fictional approvals. There is no claim of human linguistic validation. [Apache-2.0](LICENSE) · [Sources and third-party licenses](docs/provenance.md)
