"""Recover from a minimal handoff, then compare every published claim to the recovered data."""
import json
import re
from build import CLI, RECOVER, require, sha
from capture import query_log, verify_pair


def portable(files):
    data = {'files.v5': files['files.v5']}
    for path, raw in files.items():
        if path.startswith('bundle/'):
            require(re.fullmatch(r'bundle/qr_[0-9a-f]{24}\.json', path), 'Invalid bundle filename')
            data[path.split('/')[1]] = raw
    require(len(data) > 1, 'Missing receipts')
    return data


def recover(stage, files, box=False):
    """Only image and bundles are staged, even if the caller has other files."""
    data = portable(files)
    with stage('replay', data) as job:
        raw = job.run(RECOVER, 'box' if box else 'review')
        proof = json.loads(raw)
        require(proof['sha256'] == sha(data['files.v5']), 'Image pin mismatch')
        outputs = {'verify-v5.json': job.run(CLI, 'verify', 'files.v5')}
        for name, bundle in sorted(data.items()):
            if name != 'files.v5':
                outputs.update(verify_pair(job, name, 'files.v5', bundle, proof, name[:-5]))
    return raw, outputs


def compare(files, raw, outputs, originals=None, box=False):
    proof = json.loads(raw)
    records = {'records/' + k + '.md': v['original'].encode() for k, v in proof['records'].items()}
    if originals is not None:
        require(records == originals, 'Source set or bytes differ')
    for name, output in outputs.items():
        require(files[name] == output, 'Official CLI bytes differ for ' + name)
    pin = json.loads(files['pin.json'])
    for key in ('sha256', 'stateRoot', 'commitDigest'):
        require(proof[key] == pin[key], 'Pin mismatch for ' + key)
    require(sha(files['files.v5']) == pin['sha256'], 'Wrong V5 bytes')
    expected = {'files.v5', 'pin.json', 'policy.json', 'mcp/requests.jsonl',
                'mcp/responses.jsonl', 'index.json', *outputs}
    if box:
        expected.update(['pins.json', 'box-status.json'])
        native = json.loads(files['pins.json'])
        require(not native['skipped'] and native['scopes']['files'] ==
                {k: v for k, v in pin.items() if k != 'commitDigest'}, 'Box pin mismatch')
    else:
        expected.update(['source.knolo', 'build.txt', 'verify-v4.json'])
        require(proof['sourcePack'] == 'sha256-' + pin['sourceSha256'] and
                pin['sourceSha256'] == sha(files['source.knolo']) and proof['policyRoot'] == pin['policyRoot']
                and pin['inputs'] == {k: sha(v) for k, v in records.items()}, 'V4 lineage mismatch')
        for block, name in enumerate(pin['inputs']):
            require(proof['records'][name[8:-3]]['block'] == block, 'Wrong V4 block for ' + name)

    # Validate the original two stdio streams. This never produces new MCP evidence.
    lines = iter(files['mcp/responses.jsonl'].splitlines(keepends=True))
    transcript = query_log(lambda request, reply: next(lines) if reply else None, pin, records, box)
    require(next(lines, None) is None and all(files[name] == data for name, data in transcript.items()),
            'Transcript or index mismatch')
    index = json.loads(transcript['index.json'])
    queries = proof['queries']
    require(len(index['queries']) == len(queries), 'Bucket coverage mismatch')
    responses = [json.loads(line)['result'] for line in files['mcp/responses.jsonl'].splitlines()]
    receipts = [s['structuredContent']['receipts'][0] for s in responses
                if 'receipts' in s.get('structuredContent', {})]
    for q, response in zip(index['queries'], receipts, strict=True):
        verified = queries[q['bucket']]
        rid = q['receipt']
        path = 'bundle/' + rid + '.json'
        expected.add(path)
        require(rid == verified['receipt'] and [h['objectId'] for h in q['hits']] == verified['ids']
                and all(response[k] == verified[k] for k in ('planRoot', 'resultRoot')),
                'Receipt and RPC disagree for ' + rid)
        bundle = json.loads(files[path])
        require(bundle['policy'] == json.loads(files['policy.json']) and
                bundle['receipt']['query'] == q['bucket'] and bundle['receipt']['receiptId'] == rid,
                'Wrong policy, query or receipt')
        for hit in q['hits']:
            record = proof['records'][hit['id']]
            require(record['objectId'] == hit['objectId'] and json.loads(record['original']) == hit['record'],
                    'Index points to wrong object')
    require(set(files) == expected, 'Unexpected evidence inventory')
    return records
