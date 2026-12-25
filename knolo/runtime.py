"""Offline runner for a clean, network-disabled Linux environment with no credentials."""
import base64
import contextlib
import hashlib
import io
import json
import re
import selectors
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from build import HERE, MCP, mount, require, sha

LOCK_BYTES = (HERE / 'tools.lock.json').read_bytes()
require(sha(LOCK_BYTES) == 'd6743b75f464ce7e7d37ec787aab0a64d2f0b0a5a8c1ccba093929a4453bf1ef',
        'Unexpected tool lock')
LOCK = json.loads(LOCK_BYTES)
REPLAY = {'@knolo/core', '@knolo/cli'}


def package_name(name):
    return name.replace('/', '_') + '-' + LOCK[name]['version'] + '.tgz'


def read_package(folder, name):
    """Read only the exact pinned npm archive. No installer, lifecycle scripts or external links."""
    item = LOCK[name]
    archive = folder / package_name(name)
    require(archive.is_file() and not archive.is_symlink() and archive.stat().st_size == item['compressed'],
            'Missing or wrong-size archive ' + archive.name)
    data = archive.read_bytes()
    sri = 'sha512-' + base64.b64encode(hashlib.sha512(data).digest()).decode()
    require(sri == item['integrity'], 'Wrong archive ' + archive.name)
    contents = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tar:
        for entry in tar:
            if entry.isdir():
                continue
            parts = entry.name.split('/')
            require(parts[0] == 'package' and len(parts) > 1 and entry.isreg() and not entry.issparse()
                    and all(re.fullmatch(r'[-A-Za-z0-9_@.() +$]+', part) and part not in
                            ('.', '..', 'node_modules') for part in parts), 'Unsafe archive entry')
            path = '/'.join(parts[1:])
            if name == '@knolo/cli' and path.startswith('templates/'):
                continue
            require(path not in contents, 'Duplicate archive member')
            contents[path] = tar.extractfile(entry).read()
    package = json.loads(contents['package.json'])
    hashes = {k: sha(v) for k, v in contents.items()}
    require(package['name'] == name and package['version'] == item['version'] and
            len(contents) == item['files'] and sha(json.dumps(hashes, sort_keys=True).encode()) ==
            item['treeSHA256'], 'Package tree mismatch for ' + name)
    return contents


def write_tree(folder, files):
    for name, body in files.items():
        path = folder / name
        require(path.resolve().is_relative_to(folder.resolve()), 'Unsafe output filename')
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(body)


class Job:
    def __init__(self, root, node):
        self.r, self.w, self.o, temp = (root / k for k in 'rwot')
        for folder in (self.r, self.w, self.o, temp):
            folder.mkdir(mode=0o700)
        self.env = dict(HOME=str(temp), TMPDIR=str(temp), TZ='UTC', LC_ALL='C.UTF-8', NO_COLOR='1')
        self.base = [node, '--permission', '--no-addons', '--disable-sigusr1', '--no-global-search-paths',
                     '--preserve-symlinks-main', '--preserve-symlinks', '--allow-fs-write=' + str(temp)]
        self.base += ['--allow-fs-read=' + str(p) for p in (self.r, self.w, self.o, temp)]
        self.write = '--allow-fs-write=' + str(self.o)

    def out(self, name):
        return (self.o / name).read_bytes()

    def run(self, *args):
        writing = args[0].endswith('/assemble.mjs') or args[1:2] == ('build',)
        command = self.base + ([self.write] if writing else []) + list(args)
        result = subprocess.run(command, cwd=self.w, env=self.env, input=b'', capture_output=True, timeout=60)
        if result.returncode or result.stderr:
            raise RuntimeError(result.stderr.decode() or 'Command failed')
        return result.stdout

    def rpc(self, callback):
        command = self.base + [self.write, MCP, '--config', str(self.w / 'mount.json')]
        with subprocess.Popen(command, cwd=self.w, env=self.env, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(proc.stdout, selectors.EVENT_READ)

                    def exchange(data, reply):
                        proc.stdin.write(data)
                        proc.stdin.flush()
                        if reply:
                            require(selector.select(30), 'Timeout waiting for MCP')
                            line = proc.stdout.readline(2**20)
                            require(line.endswith(b'\n'), 'Incomplete or oversized MCP reply')
                            return line

                    result = callback(exchange)
                proc.stdin.close()
                require(proc.wait(15) == 0 and not proc.stdout.read() and
                        proc.stderr.read().strip() == b'knolo-mcp: serving stdio', 'MCP exit mismatch')
                return result
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()


def linux_runner(archives, mode):
    require(sys.platform == 'linux', 'Use a clean, offline Linux environment for this runner')
    node = shutil.which('node')
    require(node, 'Missing Node.js')
    needed = {'restore': REPLAY, 'check': REPLAY | {'@knolo/box'}, 'test': REPLAY | {'@knolo/box'}}
    packages = {name: read_package(archives, name) for name in needed.get(mode, LOCK)}
    version = subprocess.run([node, '--version'], env={}, input=b'', capture_output=True,
                             check=True, timeout=10).stdout.strip()
    require(version == b'v22.23.5', 'Expected Node.js 22.23.5')

    @contextlib.contextmanager
    def stage(mode, files, pin=None):
        with tempfile.TemporaryDirectory(prefix='review-') as tmp:
            job = Job(Path(tmp).resolve(), node)
            names = set(REPLAY)
            if mode in ('box', 'assemble'):
                names.add('@knolo/box')
            if mode == 'live':
                names = set(LOCK)
            for name in names:
                write_tree(job.r / 'node_modules' / name, packages[name])
            if mode in ('assemble', 'replay'):
                script = 'assemble.mjs' if mode == 'assemble' else 'recover.mjs'
                write_tree(job.r, {script: (HERE / script).read_bytes()})
            if pin is not None:
                files = {**files, 'mount.json': mount(job.w, job.o, pin)}
            write_tree(job.w, files)
            yield job
    return stage
