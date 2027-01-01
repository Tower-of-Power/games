#!/usr/bin/env python3
"""Validate hosted metadata and assets before producing all per-system indices."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import struct
import tomllib

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://tower-of-power.github.io/games/'
spec = importlib.util.spec_from_file_location('compat', ROOT / 'scripts/export-compat.py')
compat = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compat)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def asset(folder, name, cap, dimensions=None):
    path = folder / name
    require(path.is_file() and not path.is_symlink() and path.resolve().parent == folder.resolve(), 'invalid asset path')
    require(path.stat().st_size <= cap, 'asset exceeds size budget')
    if dimensions:
        header = path.read_bytes()[:24]
        require(header[:8] == b'\x89PNG\r\n\x1a\n' and header[12:16] == b'IHDR', 'invalid PNG')
        width, height = struct.unpack('>II', header[16:24])
        require(0 < width <= dimensions[0] and 0 < height <= dimensions[1], 'PNG dimensions exceed budget')
    return path


def collect(root=ROOT):
    result = {kind: {s: {'schema_version': 1, 'system': s, 'games': {}} for s in compat.SYSTEMS}
              for kind in ('media', 'cheats', 'hacks')}
    files = []
    for kind, pattern, schema in [('media', '*/*/media.json', 'media'),
                                  ('media', '*/*/front.json', 'cover-reference'),
                                  ('cheats', '*/*.toml', 'cheats'),
                                  ('hacks', '*/*/*/hack.toml', 'hack')]:
        validator = jsonschema.Draft202012Validator(json.loads((root / f'schema/{schema}-v1.schema.json').read_text()))
        for path in sorted((root / kind).glob(pattern)):
            require(not path.is_symlink() and not any(p.is_symlink() for p in path.parents if p != root.parent), 'symlink metadata')
            parts = path.relative_to(root).parts
            system, digest = parts[1], path.stem if kind == 'cheats' else parts[2]
            require(system in compat.SYSTEMS, 'unknown asset system')
            compat.sha(digest)
            data = json.loads(path.read_text()) if kind == 'media' else tomllib.loads(path.read_text())
            validator.validate(data)
            folder = path.parent
            hosted = [path]
            if schema == 'cover-reference':
                require(system in {'jag', 'jagcd'}, 'unsupported external cover system')
                require(not (folder / 'media.json').exists(), 'choose hosted or external cover')
            elif kind == 'media':
                for key in ('front', 'back', 'cart', 'title'):
                    if key in data:
                        cap, dims = ((1048576, (1200, 1800)) if key in {'front', 'back'} else
                                     (524288, (1200, 1200)) if key == 'cart' else (262144, (512, 512)))
                        hosted.append(asset(folder, data[key], cap, dims))
            elif kind == 'cheats':
                require(data['rom']['sha1'] == digest, 'cheat ROM hash differs from filename')
                require(all(c['validated_sha1'] == digest for c in data['cheats']), 'cheat validation hash mismatch')
            else:
                require(data['base']['sha1'] == digest and data['id'] == parts[3], 'hack path mismatch')
                if system == 'snes':
                    require('base_hash' in data and 'input_representation' in data,
                            'SNES hacks require base_hash and input_representation')
                    if data['input_representation'] == 'unheadered' and len(data['base_hash']) == 40:
                        require(data['base_hash'] == digest, 'unheadered base_hash differs from base.sha1')
                patch = data['patch']
                require(Path(patch['file']).suffix == '.' + patch['format'], 'patch format mismatch')
                patch_path = asset(folder, patch['file'], 10 * 1024 * 1024)
                payload = patch_path.read_bytes()
                require(payload.startswith({'ips': b'PATCH', 'bps': b'BPS1', 'ups': b'UPS1'}[patch['format']]), 'invalid patch header or LFS pointer')
                require(hashlib.sha1(payload).hexdigest() == patch['sha1'], 'patch checksum mismatch')
                hosted.append(patch_path)
            for name in data.get('screenshots', []):
                hosted.append(asset(folder, name, 262144, (512, 512)))
            if kind == 'media':
                require(sum(p.stat().st_size for p in set(hosted)) <= 4 * 1024 * 1024, 'game media exceeds budget')
            # Index data uses fully qualified URLs only for asset references.
            exported = json.loads(json.dumps(data))
            prefix = BASE + folder.relative_to(root).as_posix() + '/'
            for key in ('front', 'back', 'cart', 'title') if schema == 'media' else ():
                if key in exported:
                    exported[key] = prefix + exported[key]
            if 'screenshots' in exported:
                exported['screenshots'] = [prefix + n for n in exported['screenshots']]
            if kind == 'hacks':
                exported['patch']['file'] = prefix + exported['patch']['file']
                exported['issue_url'] = compat.URL + str(data['issue_number'])
            result[kind][system]['games'].setdefault(digest, []).append({'data': exported, 'url': BASE + path.relative_to(root).as_posix()})
            files.extend(hosted)
    for kind, systems in result.items():
        validator = jsonschema.Draft202012Validator(json.loads((root / f'schema/{kind}-index-v1.schema.json').read_text()))
        for data in systems.values():
            validator.validate(data)
    return result, files


def validate_captures(indices, compatibility):
    """A gameplay capture is a hosted picture of the same dump."""
    captures = {system: {} for system in compatibility}
    for kind in ('media', 'hacks'):
        for system, snapshot in indices[kind].items():
            for digest, entries in snapshot['games'].items():
                for data in (entry['data'] for entry in entries):
                    dump = data['result']['sha1'] if kind == 'hacks' else digest
                    for picture in data.get('screenshots', []):
                        captures[system][picture] = dump
    for system, snapshot in compatibility.items():
        for digest, game in snapshot['games'].items():
            gameplay = (game['auto_observed'] or {}).get('gameplay')
            require(gameplay is None or captures[system].get(gameplay['capture']) == digest,
                    f'{system} {digest}: the capture is not a hosted screenshot of this dump')


def validate_hacks(indices, compatibility):
    """A hosted hack and its base game are both compatibility records.

    The numbers in hack.toml are identifiers that the app needs. A record has an
    issue only while the game has a problem, and then it is the same number.
    """
    seen_issues = set()
    for system, snapshot in indices['hacks'].items():
        games = compatibility[system]['games']
        for entries in snapshot['games'].values():
            for entry in entries:
                data = entry['data']
                number = data['issue_number']
                require(number not in seen_issues, 'each hack needs its own issue')
                seen_issues.add(number)
                hack = games.get(data['result']['sha1'], {})
                require('hack' in hack.get('kind', []) and hack.get('issue_number', number) == number,
                        'result.sha1 requires a compatibility record of kind hack, without another issue')
                base = games.get(data['base']['sha1'])
                require(base is not None and 'hack' not in base.get('kind', [])
                        and base.get('issue_number', data['game_issue']) == data['game_issue'] != number,
                        'base.sha1 requires a compatibility record of a game, without another issue')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    indices, files = collect()  # No output until all assets validate.
    records = compat.load()
    validate_hacks(indices, records)
    validate_captures(indices, records)
    for kind, systems in indices.items():
        folder = args.output / 'index' / kind
        folder.mkdir(parents=True, exist_ok=True)
        for system, data in systems.items():
            (folder / f'{system}.json').write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + '\n')
    for source in sorted(set(files)):
        target = args.output / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    require(sum(p.stat().st_size for p in args.output.rglob('*') if p.is_file()) < 1024 ** 3, 'Pages site exceeds 1 GiB')


if __name__ == '__main__':
    main()
