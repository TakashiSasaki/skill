#!/usr/bin/env python3
# Copyright (c) 2026 佐々木隆志 (Takashi Sasaki) <takashi316@gmail.com> (https://x.com/TakashiSasaki)
# SPDX-License-Identifier: MIT
"""Inspect extracted skill snapshots or copy one verified version into a new directory."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re


def contained(root, name):
    path = Path(name)
    if (not path.parts or path.is_absolute() or str(path) != name
            or any(v in ('', '..', '.', '.git') for v in path.parts)
            or '\\' in name or ':' in name):
        raise ValueError('unsafe relative path')
    current = root
    for part in path.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError('refusing symlink')
    return current


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='directory containing inventory.json')
    parser.add_argument('--version', help='24-character snapshot identifier')
    parser.add_argument('--out', type=Path, help='a new directory for one snapshot')
    parser.add_argument('--verify', action='store_true', help='verify all stored snapshots')
    args = parser.parse_args()
    if bool(args.out) != bool(args.version) or (args.verify and args.out):
        parser.error('use --version with --out, or --verify alone')
    root = args.root.resolve(strict=True)
    index = json.loads(contained(root, 'inventory.json').read_text(encoding='utf-8'))
    available = set()
    for source, entry in index['sources'].items():
        for group in ('trees', 'backups'):
            for version in entry[group]:
                if not re.fullmatch(r'[0-9a-f]{24}', version):
                    raise ValueError('invalid identifier')
                available.add(version)
                if not args.verify and not args.version:
                    state = 'latest' if version == entry.get('latest') else group
                    print(source, state, version)
    if not args.version and not args.verify:
        return
    if args.version and args.version not in available:
        parser.error('unknown snapshot')
    verified = {}
    if args.out:
        os.umask(0o077)
        args.out.mkdir(mode=0o700, exist_ok=False)
    for version in sorted(available if args.verify else [args.version]):
        manifest = contained(root, 'versions/maps/' + version + '.json')
        files = json.loads(manifest.read_text(encoding='utf-8'))
        check = (json.dumps(sorted(files.items()), ensure_ascii=False, indent=1) + '\n').encode()
        if sha256(check).hexdigest()[:24] != version:
            raise ValueError('snapshot index mismatch')
        for name, (digest, mode) in files.items():
            if mode not in (0o644, 0o755) or not re.fullmatch(r'[0-9a-f]{64}', digest):
                raise ValueError('invalid file record')
            if digest not in verified:
                origin = index['latest_files'].get(digest, 'versions/files/' + digest)
                file = contained(root, origin)
                if not file.is_file() or sha256(file.read_bytes()).hexdigest() != digest:
                    raise ValueError('file checksum mismatch')
                verified[digest] = file
            if args.out:
                dest = contained(args.out, name)
                dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                data = verified[digest].read_bytes()
                if sha256(data).hexdigest() != digest:
                    raise ValueError('file changed during copy')
                with dest.open('xb') as stream:
                    stream.write(data)
                dest.chmod(mode & 0o700)
    print('Verified', len(verified), 'distinct file contents')


if __name__ == '__main__':
    main()
