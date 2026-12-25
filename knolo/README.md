# Check the translation evidence

[The index](../evidence/index.json) maps eight control families to eight real MCP query receipts. It contains the 48 JSON records read with `knolo_get`. The [pin](../evidence/pin.json) lists each original file digest. All data and the local caller identity are synthetic.

**Recorded build.** `knolo build` from CLI 6.2.11 made [a V4 pack](../evidence/source.knolo). In a fresh working directory, [assemble.mjs](assemble.mjs) read only that pack, using `mountPack` and `createKnowledgeImageV5` from Core 6.2.4 and `boxPolicy()` from Box 0.1.2. Each chunk keeps the V4 digest, block number, document path and record ID. The new image grants `box:reader` only query and read on chunks. Two independent builds gave identical V4 and V5 bytes.

| Recorded V5 property | Value |
| --- | --- |
| SHA-256 | `f42dc79821f21331c0c46fdf87cda3f1700ad34c1206bc75d3c3931a93a4965c` |
| State root | `sha256-fd170e5da83376561b50239e9330742a020572d8ee5e6a2b6827f3562f9ff467` |
| Replay material | [files.v5](../evidence/files.v5) and the eight [exported bundles](../evidence/bundle/) |

**What ran.** The capture and replay used Windows AppContainers with zero capabilities, isolated temporary storage and Node file permissions. The [native Box workflow below](#independent-native-box-build) is separate. On the capture host, the container could read the source directory, but Windows denied canonical DOS path lookup. Box reported `missing-root` in its pins, printed `[]` with exit status 0 and produced no image. The supplied V5 came from the two-step build above. On Windows, QEMU stopped during DLL initialization before Linux booted. The Linux launcher and native Linux Box recipe remain untested.

## Inspect one result

For [skiffapply](../evidence/bundle/qr_55c1b1f14e11403ea6b59bfb.json), compare `receipt.returned` with `receipt.authorization.allowedHits` and the object IDs in the index. The [verification](../evidence/verify/qr_55c1b1f14e11403ea6b59bfb.json) reports the replay decision. The [citation](../evidence/cite/qr_55c1b1f14e11403ea6b59bfb.json) binds the exported bytes to a pack digest and state root. Use the returned object and its byte range for record-level evidence. A citation alone cannot determine a translation's applicability or the accuracy of the source.

[Requests](../evidence/mcp/requests.jsonl) and [responses](../evidence/mcp/responses.jsonl) are the original stdio streams, one JSON message per line. The server verified the image, then received one exact lowercase word per bucket, with a limit of 16. The largest bucket had ten hits. Every hit was read in full. The index is derived from these responses. The timestamps and receipt IDs belong to this capture.

## Reproduce in a clean Linux environment

Use a disposable Linux environment with Python 3.12, Node.js 22.23.5 on PATH, an empty home, no credentials and networking disabled during execution. Start in the pack root. The runner uses temporary directories and [Node permissions](https://nodejs.org/download/release/v22.23.5/docs/api/permissions.html). Provide OS-level isolation separately. Keep the files byte-for-byte intact, including LF endings.

The [tool lock](tools.lock.json) lists eight npm archives and their SHA-512 integrity values. The pack includes no third-party executable files. If you already have these archives, place them under the names printed by the following command in a sibling directory named `archives`.

```sh
python3 -I -B -S knolo/review.py urls
```

For a new cache, the following optional download step runs on a separate clean networked machine with curl. It makes anonymous HTTPS reads of the listed public npm archives. Transfer the completed archive directory to the offline environment.

```sh
set -eu
mkdir ../archives
python3 -I -B -S knolo/review.py urls |
while read -r file url; do
  curl -q --fail --silent --show-error --proto '=https' --output "../archives/$file" "$url"
done
```

The runner checks compressed size, integrity, package identity and the digest of every staged file tree before executing package code. It never runs an installer or package lifecycle script. CLI templates are excluded. The unused Exchange command and TypeScript compiler are outside this runtime subset.

| Offline command | What it checks |
| --- | --- |
| `python3 -I -B -S knolo/review.py check ../archives` | Checks the [byte inventory](proof.sha256), runs receipt verification and citation in a fresh directory, recovers every record, validates both recorded streams and the index, verifies V4 and repeats V5 assembly. Requires CLI, Core and Box. |
| `python3 -I -B -S knolo/review.py test ../archives` | Runs the same check plus 13 rejection tests including a missing source, switched authentic bundles, a truncated image, a missing reply and a changed citation link. |
| `python3 -I -B -S knolo/review.py restore ../archives ../restored` | Uses only CLI and Core. The only evidence inputs needed are the V5 and its eight bundles in their original locations. Writes the 48 recovered source files under `../restored/records`. |
| `python3 -I -B -S knolo/review.py rebuild ../archives ../rebuilt` | Requires the complete recorded inventory. Repeats the two-step build, compares bytes with the archive, then captures and replays new receipts. Requires all eight tools. |
| `python3 -I -B -S knolo/review.py cold ../archives ../cold-output` | [Build from the 48 cards alone](#cold-build-without-recorded-evidence). Requires all eight tools and the trusted manifest. Reads no files under `evidence/`. |

Every output directory must be new. The scripts fail on a missing bucket, wrong source, changed bytes, unauthorized or partial hit, mismatched response, invalid citation or unexpected file. The manifest is a local consistency check. Establish the authenticity of the distributed pack separately.

## Cold build without recorded evidence

Start at the original pack root in the offline environment above. Put the eight locked tool archives in `../archives`. The following steps create a separate input tree with exactly 48 cards and 11 controller, configuration and lock files. Both `../cold-input` and `../cold-output` must be new.

```sh
set -eu
mkdir ../cold-input
mkdir ../cold-input/knolo ../cold-input/domain
cp -RP domain/records ../cold-input/domain/
cp -P knolo/review.py knolo/runtime.py knolo/build.py knolo/capture.py \
  knolo/replay.py knolo/checks.py knolo/assemble.mjs knolo/recover.mjs \
  knolo/knolo.config.json knolo/tools.lock.json knolo/proof.sha256 ../cold-input/knolo/
cd ../cold-input
python3 -I -B -S knolo/review.py cold ../archives ../cold-output
```

The controller checks the manifest digest, the fixed configuration and all original card names and bytes. The manifest contains checksums, including those for the published evidence. Cold mode consults only the card entries and six stable build digests. It builds V4 with `knolo build`, assembles V5 with Core, and checks both images, both verification outputs, the policy, the complete pin and the expected state root **before** starting local stdio MCP.

The new run searches eight buckets and reads 48 objects. It exports, verifies and cites its own receipts, then replays them with just the new V5 and eight bundles as data. A successful run writes 34 files under `../cold-output/evidence/`. Keep them together. Timing, receipt IDs and timestamps belong to that run. The original `check` and `test` commands still require the published byte inventory.

The [recorded run](../docs/recorded/offline-tests.json) produced the packaged evidence. The [cold run summary](cold-run.json) describes a second Windows AppContainer run from a separate input tree with the same controller and no archived evidence. All six stable digests matched. The second run obtained eight new receipt IDs and replayed its own exports. Only the first run's bundles are distributed. The [replay input list](../docs/recorded/replay-inputs.json) gives their digests and the image digest. The Linux launcher and shell commands above remain untested on Linux.

## Independent native Box build

```sh
python3 -I -B -S knolo/review.py box ../archives ../native
```

This **untested Linux route** uses [box.json](box.json) and the unmodified `knolo-box build --config box.json` entry point, with only the files scope enabled. The runner stages the 48 originals under `records/`, checks for a nonempty files pin and zero skipped paths, verifies the image, runs the same eight queries and checks every full object against its original. It also checks the source and locator header added by Box 0.1.2. A failure stops the run. A successful run would write its own image, pins, receipts, queries and citations under `../native/evidence/`. Box adds headers and different metadata, so that evidence must stay together and will have its own pin.

## Commands behind the checks

The controller runs official entry points directly through Node. Relative names below follow the temporary layout with `w` as working directory, `../r` for reviewed code and `../o` for outputs. Each stage starts fresh. [build.py](build.py), [capture.py](capture.py), [replay.py](replay.py) and [runtime.py](runtime.py) contain the complete staging and argument lists. MCP requires an absolute configuration path. The controller generates it only at runtime, points it at local temporary files and discards it at exit.

```text
node ../r/node_modules/@knolo/cli/bin/knolo.mjs build
node ../r/node_modules/@knolo/cli/bin/knolo.mjs verify ../o/source.knolo
node ../r/assemble.mjs
node ../r/node_modules/@knolo/cli/bin/knolo.mjs verify ../o/files.v5
node ../r/node_modules/@knolo/mcp/bin/knolo-mcp.mjs --config <temporary-mount-path>
node ../r/node_modules/@knolo/cli/bin/knolo.mjs receipt export <id> --config mount.json
node ../r/node_modules/@knolo/cli/bin/knolo.mjs receipt verify <id>.json --pack files.v5
node ../r/node_modules/@knolo/cli/bin/knolo.mjs receipt cite <id>.json --pack files.v5
node ../r/recover.mjs review
```

The caller is a small local Python client. There is no model, host agent, remote service or automatic rebuild. The first verification used the export on stdout, saved as `../o/<id>.json`. A second, clean run used `<id>.json` and `files.v5` alone as data. All eight verification responses, eight citations and the V5 verification were byte-identical. The raw [build transcript](../evidence/build.txt) uses the relative separator from the capture platform.
