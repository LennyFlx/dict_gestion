# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo
"""Build the QGIS distribution from tracked project files."""
import configparser
import os
import re
import subprocess
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DIRS = set('cerfa_template context controllers declaration_xml emprise export folios layout mail mapper resources services ui vendor'.split())
FILES = set('__init__.py plugin.py metadata.txt LICENSE README.md CHANGELOG.md THIRD_PARTY_NOTICES.md'.split())


def main():
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(ROOT / 'metadata.txt', encoding='utf-8-sig')
    version = cfg['general']['version']
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise ValueError(f'Invalid version: {version}')
    if os.getenv('GITHUB_REF_TYPE') == 'tag' and os.environ['GITHUB_REF_NAME'] != f'v{version}':
        raise ValueError('Git tag and metadata.txt version differ')
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode('utf-8').split('\0')
    selected = []
    for name in filter(None, tracked):
        p = PurePosixPath(name)
        if not (name in FILES or p.parts[0] in DIRS):
            continue
        if any(part.startswith('.') or part == '__pycache__' for part in p.parts):
            continue
        if p.suffix.lower() in {'.pyc', '.pyo', '.log', '.tmp', '.bak', '.swp'}:
            continue
        path = ROOT / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f'Unexpected file: {name}')
        selected.append(name)
    required = FILES | {'vendor/pypdf/LICENSE', cfg['general']['icon']}
    if missing := required - set(selected):
        raise ValueError(f'Missing tracked files: {sorted(missing)}')
    output = ROOT / 'dist' / f'dict_gestion_{version}.zip'
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, 'w', compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name in sorted(selected):
            archive.write(ROOT / name, f'dict_gestion/{name}')
    with ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise ValueError('Invalid ZIP')
    print(f'{output.name}: {len(selected)} files, {output.stat().st_size:,} bytes')
    if os.getenv('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
            f.write(f'version={version}\narchive=dist/{output.name}\n')


if __name__ == '__main__':
    main()
