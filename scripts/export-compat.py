#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Validate complete issue metadata, then write deterministic Pages JSON."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SYSTEM_LABELS = {'md': 'gen', '32x': '32x', 'mcd': 'mcd', 'sms': 'sms', 'gg': 'gg',
                 'sg1000': 'sg1000', '32x-cd': '32x-cd', 'mega-ld': 'mega-ld',
                 'gen-msu': 'gen-msu', 'gen-mdplus': 'gen-mdplus', 'full-tower': 'full-tower',
                 'neogeo': 'neogeo', 'ngp': 'ngp', 'ngpc': 'ngpc', 'snes': 'snes', 'tdo': 'tdo',
                 'pce': 'pce', 'sgx': 'sgx', 'pcecd': 'pcecd', 'ldrom2': 'ldrom2',
                 'pcfx': 'pcfx', 'gba': 'gba', 'jag': 'jag', 'jagcd': 'jagcd'}
SYSTEMS = tuple(SYSTEM_LABELS)
STATES = {'perfect', 'playable', 'ingame', 'intro', 'loads', 'nothing', 'untested'}
CLASSES = {'ok', 'hypotheses', 'device_stop', 'stuck', 'no_picture', 'black',
           'load_error', 'needs_board_profile', 'skipped'}
REGIONS = {'usa', 'europe', 'japan', 'brazil', 'korea', 'asia', 'world'}
# A release can have its own name where `regions` says only `europe`.
NAME_REGIONS = REGIONS | {'france'}
REPO = 'Tower-of-Power/games'
URL = f'https://github.com/{REPO}/issues/'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def timestamp(value):
    require(isinstance(value, str) and value.endswith('Z'), 'UTC timestamp required')
    datetime.fromisoformat(value.replace('Z', '+00:00'))
    return value


def block(body, marker):
    matches = re.findall(r'<!-- ' + re.escape(marker) + r'\n(.*?)\n-->', body or '', re.S)
    require(len(matches) <= 1, f'duplicate {marker} block')
    return json.loads(matches[0]) if matches else None


def sha(value):
    require(isinstance(value, str) and re.fullmatch(r'[0-9a-f]{40}', value), 'invalid SHA-1')
    return value


def build(value):
    require(isinstance(value, str) and re.fullmatch(r'[0-9a-f]{8,40}', value), 'invalid build')
    return value


def validate_dump(entry):
    for key, length in [('crc32', 8), ('md5', 32)]:
        value = entry.get(key)
        require(value == 'pending' or (isinstance(value, str) and
                re.fullmatch(r'[0-9a-f]{' + str(length) + '}', value)), 'invalid dump checksum')
    size = entry.get('size_bytes')
    require(size == 'pending' or (type(size) is int and size > 0), 'invalid file size')


def validate_names(names):
    """The names of one dump by region. They are shown to a player, never used as a path."""
    require(isinstance(names, list) and names, 'names must not be empty')
    for entry in names:
        require(isinstance(entry, dict) and set(entry) == {'region', 'name', 'source'}, 'invalid name fields')
        require(isinstance(entry['region'], str) and entry['region'] in NAME_REGIONS, 'unknown name region')
        for key in ('name', 'source'):
            value = entry[key]
            require(isinstance(value, str) and 0 < len(value) <= 256 and value == value.strip()
                    and value.isprintable(), f'invalid {key} of a regional name')
    require(len({entry['region'] for entry in names}) == len(names), 'one name per region')


def validate_identity(record):
    require(set(record) <= {'schema_version', 'system', 'hashes', 'duplicate_of'}, 'unknown identity field')
    require(record.get('schema_version') == 1, 'unsupported identity schema')
    require(record.get('system') in SYSTEMS, 'unknown system')
    require(isinstance(record.get('hashes'), list) and record['hashes'], 'missing hashes')
    require(record['system'] not in {'mcd', '32x-cd', 'mega-ld', 'ldrom2', 'pcfx'}, 'disc identity is not defined')
    if 'duplicate_of' in record:
        require(type(record['duplicate_of']) is int and record['duplicate_of'] > 0, 'invalid duplicate target')
    hashes = set()
    for entry in record['hashes']:
        require(set(entry) - {'names'} == {'sha1', 'title', 'regions', 'serial', 'crc32', 'md5', 'size_bytes'}, 'invalid identity fields')
        if 'names' in entry:
            validate_names(entry['names'])
        validate_dump(entry)
        digest = sha(entry['sha1'])
        require(digest not in hashes, 'repeated identity hash')
        hashes.add(digest)
        require(isinstance(entry['title'], str) and 0 < len(entry['title']) <= 256, 'invalid title')
        require(not any(c in entry['title'] for c in '\n\r\x00') and '/' not in entry['title'] and '\\' not in entry['title'], 'title must not be a path')
        require(entry['serial'] is None or isinstance(entry['serial'], str), 'invalid serial')
        require(isinstance(entry['regions'], list) and
                len(set(entry['regions'])) == len(entry['regions']) and
                set(entry['regions']) <= REGIONS, 'invalid regions')
    return record


def validate_auto(record, allowed_hashes):
    require(set(record) == {'schema_version', 'observations'} and record['schema_version'] == 1,
            'invalid automated record')
    require(isinstance(record['observations'], dict), 'invalid observations')
    for digest, observations in record['observations'].items():
        sha(digest)
        require(digest in allowed_hashes and isinstance(observations, list) and observations,
                'observation does not belong to issue identity')
        builds = set()
        for item in observations:
            require(set(item) == {'build', 'version', 'date', 'class', 'fields', 'stale', 'notes', 'state', 'dump', 'observed'}, 'invalid observation fields')
            build(item['build'])
            require(isinstance(item['version'], str) and 0 < len(item['version']) <= 81, 'invalid version')
            validate_dump(item['dump'])
            evidence = item['observed']
            require({'picture', 'audio', 'title_checked', 'start_checked'} <= set(evidence) <=
                    {'picture', 'audio', 'title_checked', 'start_checked', 'gameplay'} and
                    all(type(evidence[k]) is bool for k in ('picture', 'audio', 'title_checked', 'start_checked')), 'invalid AI evidence')
            gameplay = evidence.get('gameplay')
            if gameplay is not None:
                require(isinstance(gameplay, dict) and set(gameplay) == {'configuration', 'capture'},
                        'gameplay requires configuration and capture')
                require(isinstance(gameplay['configuration'], str) and gameplay['configuration'].strip(),
                        'gameplay requires configuration')
                require(isinstance(gameplay['capture'], str) and re.fullmatch(
                    r'https://tower-of-power\.github\.io/games/(media|hacks)/[A-Za-z0-9_./-]+\.png',
                    gameplay['capture']), 'gameplay requires a public native capture reference')
                require(len(item['build']) == 40 and type(item['fields']) is int and item['fields'] > 0
                        and evidence['picture'], 'gameplay requires commit, fields and picture')
            # Current short sweeps do not carry recorded full-playthrough evidence.
            expected = ('untested' if item['class'] == 'skipped' else 'nothing'
                        if item['class'] in {'stuck', 'load_error', 'needs_board_profile'} or item['fields'] == 0
                        else 'ingame' if gameplay is not None else 'intro' if evidence['title_checked'] or evidence['start_checked'] else 'loads')
            require(item['state'] == expected, 'AI state exceeds recorded evidence')
            require(item['build'] not in builds, 'duplicate observation build')
            builds.add(item['build'])
            timestamp(item['date'])
            require(item['class'] in CLASSES, 'unknown automated class')
            require(type(item['fields']) is int and 0 <= item['fields'] <= 10000000, 'invalid field budget')
            require(type(item['stale']) is bool and isinstance(item['notes'], str), 'invalid observation')
    return record['observations']


def export(issues, comments, trust):
    output = {s: {'schema_version': 1, 'system': s, 'games': {}} for s in SYSTEMS}
    canonical = {}
    duplicates = []
    for issue in issues:
        if 'pull_request' in issue:
            continue
        record = block(issue.get('body'), 'top-identity-v1')
        if record is None:
            continue  # Intake reports are not game identities.
        require(issue['user']['login'] in trust['identity_authors'], 'untrusted identity author')
        validate_identity(record)
        if 'duplicate_of' in record:
            duplicates.append((issue['number'], record['duplicate_of'], record['system']))
            continue
        labels = {label['name'] for label in issue['labels']}
        require({x for x in labels if x.startswith('sys:')} == {f'sys:{SYSTEM_LABELS[record["system"]]}'},
                'exactly one matching system label required')
        require(len({x for x in labels if x.startswith('state:')}) == 1 and
                all(x[6:] in STATES for x in labels if x.startswith('state:')), 'one valid state label required')
        canonical[issue['number']] = record['system']
        allowed = {e['sha1'] for e in record['hashes']}
        observations = {}
        accepted_comments = 0
        for comment in comments.get(issue['number'], []):
            if comment['user']['login'] not in trust['automation_authors']:
                continue
            auto = block(comment.get('body'), 'top-auto-v1')
            if auto is None:
                continue
            accepted_comments += 1
            require(accepted_comments == 1, 'multiple authorized automated comments')
            observations = validate_auto(auto, allowed)
        for entry in record['hashes']:
            digest, system = entry['sha1'], record['system']
            require(digest not in output[system]['games'], 'SHA-1 belongs to two canonical issues')
            approved = trust['curation'].get(f'{system}:{digest}')
            if approved is not None:
                require(set(approved) == {'state', 'build', 'date', 'evidence'}, 'invalid curation fields')
                require(approved['state'] in STATES - {'untested'}, 'invalid approved state')
                require(len(build(approved['build'])) == 40, 'human build requires full commit')
                timestamp(approved['date'])
                require(isinstance(approved['evidence'], list) and approved['evidence'], 'approval requires evidence')
                require(all(isinstance(link, str) and re.fullmatch(
                    re.escape(URL + str(issue['number'])) + r'#issuecomment-[0-9]+', link)
                    for link in approved['evidence']), 'evidence must be a public report comment on canonical issue')
            candidates = observations.get(digest, [])
            auto = max(candidates, key=lambda x: (x['date'], x['build'])) if candidates else None
            dates = [timestamp(issue['created_at'])]
            if auto:
                dates.append(auto['date'])
            if approved:
                dates.append(approved['date'])
            output[system]['games'][digest] = {
                'state': approved['state'] if approved else auto['state'] if auto else 'untested',
                'auto_class': auto['class'] if auto else None,
                'title': entry['title'], 'issue_number': issue['number'],
                'issue_url': URL + str(issue['number']), 'updated_at': max(dates),
                'tested_by': (['ai'] if auto and auto['class'] != 'skipped' else []) + (['human'] if approved else []),
                'serial': entry['serial'], 'regions': sorted(entry['regions']),
                'crc32': entry['crc32'], 'md5': entry['md5'], 'size_bytes': entry['size_bytes'],
                'human_build': approved['build'] if approved else None,
                'auto_build': auto['build'] if auto else None,
                'auto_stale': auto['stale'] if auto else False,
                'auto_version': auto['version'] if auto else None,
                'auto_fields': auto['fields'] if auto else None,
                'auto_observed': auto['observed'] if auto else None,
                'evidence': approved['evidence'] if approved else []}
            if 'names' in entry:
                output[system]['games'][digest]['names'] = sorted(entry['names'], key=lambda x: x['region'])
    for number, target, system in duplicates:
        require(number != target and canonical.get(target) == system, 'invalid canonical duplicate reference')
    exported = {f'{system}:{digest}' for system, data in output.items() for digest in data['games']}
    require(set(trust['curation']) <= exported, 'orphaned human approval')
    return output


def api_pages(path):
    result = subprocess.check_output(['gh', 'api', '--paginate', '--slurp', f'repos/{REPO}/{path}'], text=True)
    return [row for page in json.loads(result) for row in page]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--fixture', type=Path, help='offline fixture with issues and comments')
    args = parser.parse_args()
    trust = json.loads((ROOT / 'config/trust.json').read_text())
    if args.fixture:
        fixture = json.loads(args.fixture.read_text())
        issues = fixture['issues']
        comments = {int(k): v for k, v in fixture['comments'].items()}
    else:
        issues = api_pages('issues?state=all&sort=created&direction=asc&per_page=100')
        # One paginated endpoint avoids 1,046 per-issue comment reads.
        all_comments = api_pages('issues/comments?per_page=100')
        comments = {}
        for comment in all_comments:
            number = int(comment['issue_url'].rsplit('/', 1)[1])
            comments.setdefault(number, []).append(comment)
    snapshots = export(issues, comments, trust)  # Validate everything before touching output.
    args.output.mkdir(parents=True, exist_ok=True)
    compat = args.output / 'compat'
    compat.mkdir(exist_ok=True)
    for system, snapshot in snapshots.items():
        (compat / f'{system}.json').write_text(json.dumps(snapshot, ensure_ascii=False,
            indent=2, sort_keys=True) + '\n')
    (args.output / '.nojekyll').touch()
    (args.output / 'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Tower of Power games</title><h1>Tower of Power games JSON v1</h1>' +
        ''.join(f'<p><a href="compat/{s}.json">{s}.json</a></p>' for s in SYSTEMS) +
        ''.join(f'<p><a href="index/{kind}/{s}.json">{kind}/{s}.json</a></p>' for kind in ('media', 'cheats', 'hacks') for s in SYSTEMS) +
        f'<p><a href="https://github.com/{REPO}">Reports, data and permissions</a></p>')
    print(json.dumps({s: len(v['games']) for s, v in snapshots.items()}, sort_keys=True))


if __name__ == '__main__':
    main()
