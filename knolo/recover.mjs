// Run in a directory containing only files.v5 and the qr_*.json bundles.
// No source text, original audit state, index, pin file or previous output is read.
import { mountKnowledgeImageV5, verifyKnowledgeImageV5, verifyKnoloReceiptBundleV1 } from '@knolo/core';
import { readFile, readdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';

const bytes = new Uint8Array(await readFile('files.v5'));
const check = verifyKnowledgeImageV5(bytes);
assert(check.valid);
const image = mountKnowledgeImageV5(bytes);
const sha256 = createHash('sha256').update(bytes).digest('hex');
const objects = new Map(image.objects.map(x => [x.id, x]));
const records = new Map(), queries = new Map();
const box = process.argv[2] === 'box';
assert.equal(image.commit.actor, box ? 'knolo-box' : 'translation-review');
const blocks = new Set();
let sourcePack;

for (const name of (await readdir('.')).sort()) {
  if (name === 'files.v5') continue;
  assert.match(name, /^qr_[0-9a-f]{24}\.json$/);
  const bundle = JSON.parse(await readFile(name, 'utf8'));
  const report = verifyKnoloReceiptBundleV1(bundle, bytes);
  const r = bundle.receipt;
  assert(report.ok && report.decision === 'allow' && report.integrity === 'record-and-replay');
  assert(!report.redactedCaller && report.principal === 'box:reader');
  assert.equal(name, report.receiptId + '.json');
  assert.equal(r.imageId, 'files');
  assert.deepEqual(r.caller, {agentId:'review', sessionId:'synthetic'});
  assert.match(r.query, /^[a-z]{8,24}$/);
  assert(!queries.has(r.query));
  assert.equal(r.match, 'all');
  assert.deepEqual(r.queryResult.plan, {
    version:1, source:'knowledge-image-v5', kind:'chunk', filters:[], search:null, limit:16,
    textQuery:{mode:'all', terms:[{text:r.query, phrase:false}], rank:'relevance'}
  });
  const ids = r.returned.map(hit => hit.objectId);
  assert(ids.length > 0 && ids.length <= 12 && ids.length === r.hitCount);
  assert.deepEqual(r.queryResult.hits, ids.map(objectId => ({objectId, kind:'chunk'})));
  assert.deepEqual(r.authorization.allowedHits, r.queryResult.hits);
  assert.deepEqual(r.authorization.deniedHits, []);
  queries.set(r.query, {receipt:r.receiptId, ids, planRoot:r.queryResult.planRoot,
    resultRoot:r.queryResult.resultRoot});
  for (const {objectId, start, end} of r.returned) {
    const obj = objects.get(objectId);
    assert(obj && obj.kind === 'chunk' && start === 0 && end === obj.bytes.length);
    const text = new TextDecoder('utf-8', {fatal:true}).decode(obj.bytes);
    const row = JSON.parse(box ? text.slice(text.indexOf('\n\n') + 2) : text);
    assert.match(row.id, /^[a-z][a-z0-9-]*$/);
    assert(!records.has(row.id) && row.bucket === r.query);
    const path = 'records/' + row.id + '.md';
    const original = JSON.stringify(row) + '\n';
    if (box) {
      assert.deepEqual(obj.meta, {path, scope:'files', locator:'lines 1-2'});
      assert.equal(text, 'source: ' + path + '\nlocator: lines 1-2\n\n' + original.slice(0,-1));
    } else {
      const {legacyBlockId} = obj.meta;
      sourcePack ??= obj.meta.sourcePack;
      assert.match(sourcePack, /^sha256-[a-f0-9]{64}$/);
      // The Core CBOR decoder returns integers in custom metadata as bigint.
      assert(typeof legacyBlockId === 'bigint' && legacyBlockId >= 0n && legacyBlockId < BigInt(image.objects.length));
      assert(!blocks.has(legacyBlockId));
      blocks.add(legacyBlockId);
      assert.deepEqual(obj.meta, {path, locator:row.id, legacyBlockId, sourcePack});
      assert.equal(text, original);
    }
    records.set(row.id, {objectId, original, ...(!box ? {block:Number(obj.meta.legacyBlockId)} : {})});
    objects.delete(objectId);
  }
}
assert(records.size && !objects.size && records.size === image.objects.length, 'Incomplete coverage');
console.log(JSON.stringify({sha256, stateRoot:image.stateRoot, commitDigest:check.commitDigest,
  policyRoot:image.commit.policyRoot, sourcePack, records:Object.fromEntries(records),
  queries:Object.fromEntries(queries)}));
