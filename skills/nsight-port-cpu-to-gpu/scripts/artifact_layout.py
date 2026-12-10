#!/usr/bin/env python3
"""Reserve a unique porting artifact and atomically record its provenance."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile


def component(value):
    if not isinstance(value, str) or not value:
        raise ValueError('context identifiers must be nonempty strings')
    slug = re.sub(r'[^A-Za-z0-9_-]+', '-', value).strip('-_')[:32] or 'item'
    return slug + '-' + hashlib.sha256(value.encode('utf-8')).hexdigest()


def reserve(root, kind, problem, round_id, kernel, filename):
    root = Path(root).resolve()
    if kind not in ('logs', 'reports'):
        raise ValueError('kind must be logs or reports')
    if not filename or Path(filename).name != filename or filename in ('.', '..'):
        raise ValueError('filename must be a single path component')
    root.mkdir(parents=True, exist_ok=True)
    target = root / kind / component(problem) / component(round_id)
    if kind == 'logs':
        target = target / component(kernel)
    if not target.resolve().is_relative_to(root):
        raise ValueError('artifact path escapes managed root')
    target.mkdir(parents=True, exist_ok=True)
    if not target.resolve().is_relative_to(root):
        raise ValueError('artifact path escapes managed root')
    manifest = root / 'artifact-manifest.json'
    lock = root / '.artifact-manifest.lock'
    with lock.open('a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        doc = json.loads(manifest.read_text()) if manifest.exists() else {'version': 1, 'artifacts': []}
        if doc.get('version') != 1 or not isinstance(doc.get('artifacts'), list):
            raise ValueError('unsupported or corrupt artifact manifest')
        listed = {entry.get('path') for entry in doc['artifacts'] if isinstance(entry, dict)}
        for existing in target.glob('attempt-*'):
            if existing.is_dir() and not any(
                str(child.relative_to(root)) in listed for child in existing.iterdir()
            ):
                raise ValueError(f'unlisted artifact reservation requires inspection: {existing}')
        attempt = 1
        while True:
            candidate = target / ('attempt-%04d' % attempt)
            try:
                candidate.mkdir()
                break
            except FileExistsError:
                attempt += 1
        path = candidate / filename
        path.touch(exist_ok=False)
        doc['artifacts'].append({'kind': kind, 'problem': problem, 'round': round_id,
                                 'kernel': kernel, 'attempt': attempt,
                                 'path': str(path.relative_to(root))})
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=root, delete=False) as out:
                tmp = Path(out.name)
                json.dump(doc, out, indent=2)
                out.write('\n')
            os.replace(tmp, manifest)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
        return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True)
    parser.add_argument('--kind', choices=('logs', 'reports'), required=True)
    parser.add_argument('--problem', required=True)
    parser.add_argument('--round', required=True)
    parser.add_argument('--kernel', required=True)
    parser.add_argument('--filename', required=True)
    args = parser.parse_args()
    print(reserve(args.root, args.kind, args.problem, args.round, args.kernel, args.filename))


if __name__ == '__main__':
    main()
