"""Exercise the comparison logic on independent in-memory inputs. Original receipts stay intact."""
import json
from build import as_json, require
from replay import compare


def negative_checks(files, raw, outputs, records):
    rejections = []

    def refuse(label, changed=files, source=records):
        try:
            compare(changed, raw, outputs, source)
        except (ValueError, KeyError, StopIteration):
            rejections.append(label)
        else:
            raise AssertionError('Accepted ' + label)

    first, second = sorted(records)[:2]
    refuse('wrong original', source={**records, first: records[second]})
    refuse('missing source', source={k: v for k, v in records.items() if k != first})
    for section in ('bundle', 'cite', 'verify'):
        a, b = sorted(n for n in files if n.startswith(section + '/'))[:2]
        refuse('swapped ' + section, {**files, a: files[b], b: files[a]})
    refuse('wrong V4', {**files, 'source.knolo': files['files.v5']})
    refuse('truncated V5', {**files, 'files.v5': files['files.v5'][:-1]})
    refuse('missing reply', {**files, 'mcp/responses.jsonl':
                             b''.join(files['mcp/responses.jsonl'].splitlines(keepends=True)[:-1])})
    for change in ('wrong word', 'omitted bucket', 'changed content', 'wrong object', 'wrong citation'):
        index = json.loads(files['index.json'])
        q = index['queries'][0]
        if change == 'wrong word':
            q['bucket'] = index['queries'][1]['bucket']
        elif change == 'omitted bucket':
            index['queries'].pop()
        elif change == 'changed content':
            q['hits'][0]['record']['source'] += '?'
        elif change == 'wrong object':
            q['hits'][0]['objectId'] = q['hits'][1]['objectId']
        else:
            q['cite'] = index['queries'][1]['cite']
        refuse(change, {**files, 'index.json': as_json(index)})
    require(len(rejections) == 13, 'Incomplete negative checks')
    return rejections
