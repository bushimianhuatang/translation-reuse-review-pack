"""A small stdio client for one immutable image and one search per control family."""
import json
import re
from build import CLI, as_json, groups, require, sha


def query_log(exchange, pin, records, box=False):
    """Use this exact conversation for capture, then check it against the saved bytes on replay."""
    sent, received, queries = [], [], []
    request_id = 0

    def call(method, params, reply=True):
        nonlocal request_id
        request = dict(jsonrpc='2.0', method=method, params=params)
        if reply:
            request_id += 1
            request['id'] = request_id
        line = (json.dumps(request, separators=(',', ':')) + '\n').encode()
        sent.append(line)
        raw = exchange(line, reply)
        if not reply:
            return
        received.append(raw)
        response = json.loads(raw)
        require(response['jsonrpc'] == '2.0' and response['id'] == request_id and
                'error' not in response, 'Bad reply to ' + method)
        return response['result']

    def tool(name, **args):
        result = call('tools/call', dict(name=name, arguments=args))
        require(not result.get('isError') and json.loads(result['content'][0]['text']) ==
                result['structuredContent'], 'Tool or text mismatch for ' + name)
        return result['structuredContent']

    init = call('initialize', dict(protocolVersion='2025-11-25', capabilities={},
                                 clientInfo=dict(name='translation-review', version='1.0.0')))
    require(init['serverInfo'] == dict(name='knolo', version='0.2.4') and
            init['protocolVersion'] == '2025-11-25', 'Unexpected handshake')
    call('notifications/initialized', {}, False)
    tools = call('tools/list', {})['tools']
    require(sorted(t['name'] for t in tools) ==
            ['knolo_get', 'knolo_search', 'knolo_status', 'knolo_verify'], 'Unexpected tool list')
    root = pin['stateRoot']
    mount, = tool('knolo_status')['mounts']
    require(mount == dict(imageId='files', stateRoot=root, source='local', status='ready'), 'Bad mount')
    checked, = tool('knolo_verify', imageId='files')['results']
    require(checked['valid'] and checked['imageId'] == 'files' and checked['byteSha256'] == pin['sha256']
            and checked['stateRoot'] == root and checked['commitDigest'] == pin['commitDigest'], 'Bad pin')
    receipts, objects = set(), set()
    for bucket, expected in groups(records).items():
        result = tool('knolo_search', query=bucket, imageIds=['files'], limit=16)
        receipt, = result['receipts']
        rid = receipt['receiptId']
        require(re.fullmatch('qr_[a-f0-9]{24}', rid) and rid not in receipts and
                receipt['match'] == 'all' and receipt['stateRoot'] == root and
                receipt['imageId'] == 'files', 'Unexpected receipt for ' + bucket)
        receipts.add(rid)
        hits = []
        for hit in result['hits']:
            oid = hit['objectId']
            require(re.fullmatch('sha256-[a-f0-9]{64}', oid) and oid not in objects and
                    all(hit[k] == receipt[k] for k in
                        ('receiptId', 'planRoot', 'resultRoot', 'stateRoot', 'imageId', 'match')),
                    'Unexpected or repeated hit for ' + bucket)
            objects.add(oid)
            got = tool('knolo_get', imageId='files', stateRoot=root, objectId=oid)
            text = got['content']
            require(text == hit['excerpt'] and hit['start'] == 0 and hit['kind'] == 'chunk' and
                    hit['end'] == len(text.encode()) and all(got[k] == hit[k] for k in
                    ('objectId', 'imageId', 'stateRoot', 'start', 'end', 'kind')), 'Incomplete object ' + oid)
            # Box puts a location header before each single-line JSON object.
            row = json.loads(text.split('\n\n', 1)[1] if box else text)
            name = 'records/' + row['id'] + '.md'
            original = records[name].decode()
            if box:
                original = 'source: ' + name + '\nlocator: lines 1-2\n\n' + original.removesuffix('\n')
            require(text == original and row['bucket'] == bucket, 'Source mismatch for ' + name)
            hits.append(dict(id=row['id'], objectId=oid, record=row))
        require(len(hits) == len(expected) and {h['id'] for h in hits} == expected,
                'Missing or extraneous records in ' + bucket)
        paths = {key: 'evidence/' + key + '/' + rid + '.json' for key in ('bundle', 'verify', 'cite')}
        queries.append(dict(bucket=bucket, query=bucket, receipt=rid, hits=hits, **paths))
    index = dict(schema=1, pin=dict(sha256=pin['sha256'], stateRoot=root), queries=queries)
    return {'mcp/requests.jsonl': b''.join(sent), 'mcp/responses.jsonl': b''.join(received),
            'index.json': as_json(index)}


def verify_pair(job, bundle_path, image_path, raw, pin, rid):
    """Preserve both CLI responses exactly and bind the citation to the actual exported bytes."""
    outputs = {}
    for command in ('verify', 'cite'):
        outputs[command + '/' + rid + '.json'] = job.run(CLI, 'receipt', command, bundle_path, '--pack', image_path)
    verified, citation = map(json.loads, outputs.values())
    pack = dict(byteSha256=pin['sha256'], stateRoot=pin['stateRoot'])
    require(verified['ok'] and verified['receiptId'] == rid and verified['integrity'] == 'record-and-replay'
            and verified['decision'] == 'allow' and verified['principal'] == 'box:reader' and
            not verified['redactedCaller'] and all(verified[k] == v for k, v in pack.items()),
            'Receipt verification failed for ' + rid)
    require(citation == dict(version='knolo-verified-answer-v1', bundleSha256='sha256-' + sha(raw),
                             pack=pack), 'Citation mismatch for ' + rid)
    return outputs


def capture(stage, files, records, box=False):
    pin = json.loads(files['pin.json'])
    data = {n: files[n] for n in ('files.v5', 'policy.json')}
    with stage('live', data, pin) as job:
        captured = job.rpc(lambda exchange: query_log(exchange, pin, records, box))
        for query in json.loads(captured['index.json'])['queries']:
            rid = query['receipt']
            # Omitting --out gives the original bundle on stdout without an absolute path.
            raw = job.run(CLI, 'receipt', 'export', rid, '--config', 'mount.json')
            original = job.out('audit/' + rid + '.json')
            bundle = json.loads(raw)
            require(bundle['receipt'] == json.loads(original) and
                    bundle['policy'] == json.loads(data['policy.json']), 'Export mismatch for ' + rid)
            captured['bundle/' + rid + '.json'] = raw
            with (job.o / (rid + '.json')).open('xb') as output:
                output.write(raw)
            captured.update(verify_pair(job, '../o/' + rid + '.json', 'files.v5', raw, pin, rid))
    return captured
