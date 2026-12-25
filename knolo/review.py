"""Reproduce the proof or run the separate Linux Box workflow. See README.md."""
import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from build import HERE, CLI, build, native_box, require, sha, sources
from capture import capture
from checks import negative_checks
from replay import recover, compare, portable
from runtime import LOCK, linux_runner, package_name, write_tree

ROOT = HERE.parent
MANIFEST = 'd48dfd1ff540c6eeda812d779ac35b11bae686a6e5688626a193b13de5fef774'
STATE_ROOT = 'sha256-fd170e5da83376561b50239e9330742a020572d8ee5e6a2b6827f3562f9ff467'


def manifest():
    path = HERE / 'proof.sha256'
    require(path.is_file() and not path.is_symlink(), 'Missing or linked proof manifest')
    raw = path.read_bytes()
    require(sha(raw) == MANIFEST, 'Unexpected proof manifest')
    return {name: h for h, name in (s.split('  ') for s in raw.decode().splitlines())}


def cold_sources(expected):
    folder = ROOT / 'domain/records'
    require(folder.is_dir() and folder.resolve() == folder, 'Missing or linked records directory')
    config = HERE / 'knolo.config.json'
    require(config.is_file() and not config.is_symlink() and
            sha(config.read_bytes()) == 'df818d4b1239552a1e19162c6c3d4bb6ffea96bd489c770c4fa1684430066bb4',
            'Unexpected build configuration')
    records = sources(folder)
    locked = {n: h for n, h in expected.items() if n.startswith('domain/records/')}
    require(len(records) == 48 and {'domain/' + n: sha(v) for n, v in records.items()} == locked,
            'Expected the 48 locked source records')
    return records


def check_cold_build(fresh, expected):
    # Build timing and platform separators can vary. No recorded receipt is an input.
    stable = {'source.knolo', 'files.v5', 'pin.json', 'policy.json', 'verify-v4.json', 'verify-v5.json'}
    require(set(fresh) == stable | {'build.txt'} and
            all(sha(fresh[n]) == expected['evidence/' + n] for n in stable) and
            json.loads(fresh['pin.json'])['stateRoot'] == STATE_ROOT, 'Cold build differs from the trusted pin')


def inventory(recovery_only=False):
    expected = manifest()
    dirs = ['evidence', 'domain/records'] if not recovery_only else ['evidence/bundle']
    items = {}
    for folder in dirs:
        base = ROOT / folder
        require(base.is_dir() and not base.is_symlink(), 'Missing or linked directory')
        for file in base.rglob('*'):
            require(not file.is_symlink() and file.resolve().is_relative_to(base.resolve()), 'Linked input')
            if file.is_file():
                items[file.relative_to(ROOT).as_posix()] = file.read_bytes()
    if recovery_only:
        image = ROOT / 'evidence/files.v5'
        require(not image.is_symlink(), 'Linked image')
        items['evidence/files.v5'] = image.read_bytes()
        expected = {n: h for n, h in expected.items() if n.startswith('evidence/bundle/') or n == 'evidence/files.v5'}
    require({k: sha(v) for k, v in items.items()} == expected, 'Source or evidence inventory differs')
    files = {k[9:]: v for k, v in items.items() if k.startswith('evidence/')}
    records = {k[7:]: v for k, v in items.items() if k.startswith('domain/')}
    if not recovery_only:
        require(records == sources(ROOT / 'domain/records'), 'Unexpected source bytes')
    return files, records


def execute(mode, stage, target=None):
    if target:
        require(not target.exists() and not target.is_symlink() and
                not target.resolve().is_relative_to(ROOT), 'Use a new output directory outside this pack')
    if mode == 'cold':
        require(target and target.parent.is_dir() and
                target.parent.resolve() == Path(os.path.abspath(target.parent)),
                'Choose a new directory under an existing, unlinked parent')
        expected = manifest()
        records = cold_sources(expected)
    else:
        files, records = inventory(mode == 'restore')
    if mode == 'restore':
        raw, _ = recover(stage, files)
        recovered = json.loads(raw)['records']
        write_tree(target, {'records/' + k + '.md': v['original'].encode() for k, v in recovered.items()})
        print('Recovered', len(recovered), 'records using the V5 and exported receipts')
        return
    box = mode == 'box'
    if mode in ('box', 'rebuild', 'cold'):
        fresh = (native_box if box else build)(stage, records)
        if mode == 'cold':
            check_cold_build(fresh, expected)
        elif not box:
            require(all(v == files[k] for k, v in fresh.items() if k != 'build.txt'),
                    'Rebuild differs from the recorded build')
        files = {**fresh, **capture(stage, fresh, records, box)}
    raw, outputs = recover(stage, files, box)
    compare(files, raw, outputs, records, box)
    if not box:
        with stage('validate-source', {'source.knolo': files['source.knolo']}) as job:
            require(job.run(CLI, 'verify', 'source.knolo') == files['verify-v4.json'], 'V4 verification differs')
        with stage('assemble', {'source.knolo': files['source.knolo']}) as job:
            require(job.run('../r/assemble.mjs') == files['pin.json'] and
                    all(job.out(n) == files[n] for n in ('files.v5', 'policy.json')),
                    'Reassembly from the supplied V4 differs')
    if mode == 'test':
        print('Rejected', ', '.join(negative_checks(files, raw, outputs, records)))
    if target:
        if mode == 'cold':
            target.mkdir(mode=0o700)
        write_tree(target / 'evidence', files)
    print(mode, 'OK', len(records), 'records,', len(portable(files)) - 1, 'verified and cited queries')
    print('V5 SHA-256', sha(files['files.v5']))
    if mode == 'cold':
        print('State root', json.loads(files['pin.json'])['stateRoot'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['urls', 'check', 'test', 'restore', 'rebuild', 'cold', 'box'])
    parser.add_argument('archives', nargs='?', type=Path)
    parser.add_argument('output', nargs='?', type=Path)
    args = parser.parse_args()
    if args.mode == 'urls':
        for name, item in LOCK.items():
            require(re.fullmatch(r'(@[a-z]+/)?[a-z]+', name), 'Unexpected package')
            require(item['url'] == 'https://registry.npmjs.org/' + name + '/-/' + name.split('/')[-1]
                    + '-' + item['version'] + '.tgz', 'Unexpected registry URL')
            print(package_name(name), item['url'])
        return
    needs_output = args.mode in ('restore', 'box', 'rebuild', 'cold')
    if not args.archives or needs_output != bool(args.output):
        parser.error('Provide an archive directory and a new output path only for restore, rebuild, cold or box')
    if args.mode == 'cold' and args.output.resolve().is_relative_to(args.archives.resolve()):
        parser.error('Write the cold build outside the tool archive directory')
    execute(args.mode, linux_runner(args.archives, args.mode), args.output)


if __name__ == '__main__':
    main()
