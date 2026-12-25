"""Shared file build. The process runner supplies disposable input and output directories."""
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLI = '../r/node_modules/@knolo/cli/bin/knolo.mjs'
BOX = '../r/node_modules/@knolo/box/bin/knolo-box.mjs'
MCP = '../r/node_modules/@knolo/mcp/bin/knolo-mcp.mjs'
APP = '../r/assemble.mjs'
RECOVER = '../r/recover.mjs'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def as_json(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode()


def sources(folder):
    records = {}
    for file in sorted(folder.iterdir()):
        require(file.is_file() and not file.is_symlink() and
                re.fullmatch(r'[a-z][a-z0-9-]*\.md', file.name), 'Unexpected source file')
        data = file.read_bytes()
        row = json.loads(data.decode('utf-8'))
        require(data == (json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n').encode()
                and row['id'] == file.stem and re.fullmatch('[a-z]{8,24}', row['bucket']),
                'Expected one compact JSON record and LF in ' + file.name)
        records['records/' + file.name] = data
    require(records, 'Missing source records')
    return records


def groups(records):
    by_bucket = {}
    for name, data in records.items():
        row = json.loads(data)
        by_bucket.setdefault(row['bucket'], set()).add(row['id'])
    require(all(0 < len(ids) <= 12 for ids in by_bucket.values()), 'Bucket size outside review limits')
    return dict(sorted(by_bucket.items()))


def mount(w, o, pin):
    # Absolute paths are required by MCP. This file only exists during the run.
    return as_json(dict(agentId='review', sessionId='synthetic', auditDir=str(o/'audit'),
                        mounts=[dict(id='files', path=str(w/'files.v5'), sha256=pin['sha256'],
                                     stateRoot=pin['stateRoot'], policyPath=str(w/'policy.json'),
                                     agents=['review'], principal='box:reader')],
                        maxHits=16, maxQueryBytes=128, maxExcerptBytes=4096,
                        maxAuditRecords=128, maxAuditBytes=4000000, maxImageBytes=8000000))


def build(stage, records):
    """Two independent data boundaries. Only V4 crosses from the CLI to the assembler."""
    files = {}
    config = (HERE / 'knolo.config.json').read_bytes()
    with stage('build', {**records, 'knolo.config.json': config}) as job:
        files['build.txt'] = job.run(CLI, 'build')
        files['source.knolo'] = job.out('source.knolo')
        files['verify-v4.json'] = job.run(CLI, 'verify', '../o/source.knolo')
        report = json.loads(files['verify-v4.json'])
        require(report['verified'] and report['format'] == 'v4' and report['blocks'] == len(records),
                'V4 inventory mismatch')
    with stage('assemble', {'source.knolo': files['source.knolo']}) as job:
        files['pin.json'] = job.run(APP)
        files['files.v5'] = job.out('files.v5')
        files['policy.json'] = job.out('policy.json')
        files['verify-v5.json'] = job.run(CLI, 'verify', '../o/files.v5')
    pin = json.loads(files['pin.json'])
    report = json.loads(files['verify-v5.json'])
    require(report['verified'] and report['version'] == 5 and
            all(report[k] == pin[k] for k in ('stateRoot', 'commitDigest')) and
            sha(files['files.v5']) == pin['sha256'] and sha(files['source.knolo']) == pin['sourceSha256']
            and pin['inputs'] == {k: sha(v) for k, v in records.items()}, 'V5 identity or input mismatch')
    return files


def native_box(stage, records):
    """Independent Linux workflow. Reject a zero exit with missing, skipped or stale input."""
    with stage('box', {**records, 'box.json': (HERE / 'box.json').read_bytes()}) as job:
        status = job.run(BOX, 'build', '--config', 'box.json')
        pins = job.out('box/pins.json')
        parsed = json.loads(pins)
        require(not parsed['skipped'] and set(parsed['scopes']) == {'files'}, 'Missing or skipped Box inputs')
        scope, = json.loads(status)
        pin = parsed['scopes']['files']
        require(scope['id'] == 'files' and scope['pinMatches'] and not scope['stale'] and
                scope['stateRoot'] == pin['stateRoot'], 'Box status mismatch')
        image = job.out('box/files.v5')
        policy = job.out('box/policy.json')
        v5 = job.run(CLI, 'verify', '../o/box/files.v5')
        verified = json.loads(v5)
        require(verified['verified'] and verified['version'] == 5 and
                verified['stateRoot'] == pin['stateRoot'] and sha(image) == pin['sha256'], 'Bad Box pin')
        return {'files.v5': image, 'policy.json': policy, 'box-status.json': status,
                'pins.json': pins, 'pin.json': as_json({**pin, 'commitDigest': verified['commitDigest']}),
                'verify-v5.json': v5}
