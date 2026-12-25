// Only one data input, the unmodified V4 artifact of "knolo build".
import { mountPack, createKnowledgeImageV5, mountKnowledgeImageV5,
  knowledgePolicyRootV5, verifyKnowledgeImageV5 } from '@knolo/core';
import { boxPolicy } from '@knolo/box';
import { readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';

const sha = b => createHash('sha256').update(b).digest('hex');
const src = new Uint8Array(await readFile('source.knolo'));
const pack = await mountPack({src});
assert.equal(pack.meta.version, 4);
assert(pack.blocks.length > 0);
const sourceSha256 = sha(src);
const inputs = {};
const objects = pack.blocks.map((text, i) => {
  const doc = pack.docIds[i];
  const row = JSON.parse(text);
  assert.match(row.id, /^[a-z][a-z0-9-]*$/);
  assert.match(row.bucket, /^[a-z]{8,24}$/);
  assert.equal(doc, 'records/' + row.id + '.md');
  assert.equal(pack.namespaces[i], 'review');
  assert.equal(text, JSON.stringify(row) + '\n');
  assert(!Object.hasOwn(inputs, doc));
  const bytes = new TextEncoder().encode(text);
  inputs[doc] = sha(bytes);
  return {kind:'chunk', bytes, meta:{path:doc, locator:row.id,
    sourcePack:'sha256-' + sourceSha256, legacyBlockId:i}};
});

// This is a separate application image for our synthetic records.
// The actor and metadata identify the application. No Box build is implied.
const policy = boxPolicy();
const image = createKnowledgeImageV5({actor:'translation-review', policy, objects});
const check = verifyKnowledgeImageV5(image.bytes);
const mounted = mountKnowledgeImageV5(image.bytes);
assert(check.valid && check.stateRoot === mounted.stateRoot);
assert.equal(mounted.objects.length, objects.length);
assert.equal(mounted.commit.policyRoot, knowledgePolicyRootV5(policy));
const pin = {sha256:sha(image.bytes), stateRoot:mounted.stateRoot,
  commitDigest:check.commitDigest, policyRoot:mounted.commit.policyRoot,
  sourceSha256, inputs};
await writeFile('../o/files.v5', image.bytes, {flag:'wx'});
await writeFile('../o/policy.json', JSON.stringify(policy, null, 2) + '\n', {flag:'wx'});
console.log(JSON.stringify(pin, null, 2));
