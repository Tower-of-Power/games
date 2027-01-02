#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Validate the compatibility records in compat/, then write the Pages JSON.

compat/<system>.json is the source. Without arguments the script only validates.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
# Systems that the app asks for and that have no record yet. A system leaves this
# list when README.md says how to hash its games.
RESERVED = ('a52', 'a78', 'a8', 'arcade', 'channelf', 'coleco', 'cps_changer', 'dc', 'fds',
            'gamecom', 'gb', 'gbc', 'intv', 'lynx', 'marty', 'n64', 'nes', 'ngcd', 'odyssey',
            'odyssey2', 'pippin', 'psx', 'pyuta', 'saturn', 'sc', 'tvboy', 'vb', 'wswan')
SYSTEMS = ('md', '32x', 'mcd', 'sms', 'gg', 'sg1000', '32x-cd', 'mega-ld', 'gen-msu',
           'gen-mdplus', 'full-tower', 'neogeo', 'ngp', 'ngpc', 'snes', 'tdo', 'pce', 'sgx',
           'pcecd', 'ldrom2', 'pcfx', 'gba', 'jag', 'jagcd', 'a2600', *RESERVED)
# Systems whose games have no defined identity hash yet.
NO_IDENTITY = {'mcd', '32x-cd', 'mega-ld', 'ldrom2', 'pcfx', 'neogeo', *RESERVED}
REPO = 'Tower-of-Power/games'
URL = f'https://github.com/{REPO}/issues/'
AUTO = ('auto_class', 'auto_build', 'auto_version', 'auto_fields', 'auto_observed')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def timestamp(value):
    require(isinstance(value, str) and value.endswith('Z'), 'UTC timestamp required')
    datetime.fromisoformat(value.replace('Z', '+00:00'))
    return value


def sha(value):
    require(isinstance(value, str) and re.fullmatch(r'[0-9a-f]{40}', value), 'invalid SHA-1')
    return value


def validate_names(names):
    """The names of one dump by region. They are shown to a player, never used as a path."""
    for entry in names:
        for key in ('name', 'source'):
            value = entry[key]
            require(value == value.strip() and value.isprintable(), f'invalid {key} of a regional name')
    regions = [entry['region'] for entry in names]
    require(regions == sorted(set(regions)), 'one name per region, sorted by region')


def automated_state(game):
    """The most that the recorded automated evidence supports."""
    observed, fields = game['auto_observed'], game['auto_fields']
    if game['auto_class'] in {None, 'skipped'}:
        return 'untested'
    if game['auto_class'] in {'stuck', 'load_error', 'needs_board_profile'} or fields == 0:
        return 'nothing'
    if 'gameplay' in observed:
        return 'ingame'
    return 'intro' if observed['title_checked'] or observed['start_checked'] else 'loads'


def validate_game(game):
    """Rules that the schema cannot express."""
    title = game['title']
    require(title == title.strip() and title.isprintable() and '/' not in title and '\\' not in title,
            'title must not be a path')
    timestamp(game['updated_at'])
    require(game['regions'] == sorted(game['regions']), 'regions must be sorted')
    validate_names(game.get('names', []))
    if 'issue_number' in game:
        require(game['issue_url'] == URL + str(game['issue_number']), 'issue_url does not match issue_number')

    automated = game['auto_class'] is not None
    require(all((game[key] is not None) == automated for key in AUTO), 'incomplete automated evidence')
    require(automated or not game['auto_stale'], 'nothing to mark stale')
    if automated and 'gameplay' in game['auto_observed']:
        require(len(game['auto_build']) == 40 and game['auto_fields'] > 0 and game['auto_observed']['picture'],
                'gameplay requires commit, fields and picture')
        require(game['auto_observed']['gameplay']['configuration'].strip(), 'gameplay requires a configuration')

    human = game['human_build'] is not None
    require(human == bool(game['evidence']), 'a human result requires a full commit and evidence')
    testers = (['ai'] if automated and game['auto_class'] != 'skipped' else []) + (['human'] if human else [])
    require(game['tested_by'] == testers, 'tested_by does not match the evidence')
    if human:
        require(game['state'] != 'untested', 'a human result requires a tested state')
    else:
        require(game['state'] == automated_state(game), 'AI state exceeds or contradicts recorded evidence')


def unique(pairs):
    """json.loads keeps the last of two equal keys; a repeated SHA-1 is an error here."""
    result = dict(pairs)
    require(len(result) == len(pairs), 'repeated key')
    return result


def text(data):
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + '\n'


def load(folder=ROOT / 'compat'):
    """Every system, validated. Raises on the first invalid record."""
    schema = json.loads((ROOT / 'schema/compat-v1.schema.json').read_text())
    validator = jsonschema.Draft202012Validator(schema)
    require({p.name for p in folder.iterdir()} == {f'{s}.json' for s in SYSTEMS}, 'one file per system required')
    output = {}
    for system in SYSTEMS:
        source = (folder / f'{system}.json').read_text()
        # In Python, $ in a schema pattern also matches before a final newline.
        require('\\n' not in source, f'{system}: a value must not hold a newline')
        data = json.loads(source, object_pairs_hook=unique)
        validator.validate(data)
        require(data['system'] == system, f'{system}: wrong system')
        require(not data['games'] or system not in NO_IDENTITY, f'{system}: identity is not defined')
        for digest, game in data['games'].items():
            try:
                validate_game(game)
            except ValueError as error:
                raise ValueError(f'{system} {digest}: {error}') from error
        require(source == text(data), f'{system}: run export-compat.py --format')
        output[system] = data
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='site folder to write; omit it to only validate')
    parser.add_argument('--format', action='store_true', help='add the missing systems and rewrite compat/ in the canonical format first')
    args = parser.parse_args()
    if args.format:
        for system in SYSTEMS:
            path = ROOT / 'compat' / f'{system}.json'
            if not path.exists():
                path.write_text(text({'schema_version': 1, 'system': system, 'games': {}}))
        for path in sorted((ROOT / 'compat').glob('*.json')):
            path.write_text(text(json.loads(path.read_text(), object_pairs_hook=unique)))
    snapshots = load()  # Validate everything before touching output.
    print(json.dumps({s: len(v['games']) for s, v in snapshots.items()}, sort_keys=True))
    if args.output is None:
        return
    compat = args.output / 'compat'
    compat.mkdir(parents=True, exist_ok=True)
    for system, snapshot in snapshots.items():
        (compat / f'{system}.json').write_text(text(snapshot))
    (args.output / '.nojekyll').touch()
    (args.output / 'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Tower of Power games</title><h1>Tower of Power games JSON v1</h1>' +
        ''.join(f'<p><a href="compat/{s}.json">{s}.json</a></p>' for s in SYSTEMS) +
        ''.join(f'<p><a href="index/{kind}/{s}.json">{kind}/{s}.json</a></p>' for kind in ('media', 'cheats', 'hacks') for s in SYSTEMS) +
        f'<p><a href="https://github.com/{REPO}">Reports, data and permissions</a></p>')


if __name__ == '__main__':
    main()
