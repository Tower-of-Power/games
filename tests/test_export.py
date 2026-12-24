import copy
import importlib.util
import json
from pathlib import Path
import unittest

import jsonschema

spec = importlib.util.spec_from_file_location('exporter', Path(__file__).parents[1] / 'scripts/export-compat.py')
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)
H = '0' * 40
H2 = '1' * 40


def marker(name, value):
    import json
    return '<!-- ' + name + '\n' + json.dumps(value) + '\n-->'


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.identity = {'schema_version': 1, 'system': 'md', 'hashes': [
            {'sha1': H, 'title': 'Synthetic (World)', 'regions': ['world'], 'serial': None, 'crc32': 'pending', 'md5': 'pending', 'size_bytes': 'pending'}]}
        self.issue = {'number': 1, 'user': {'login': 'trusted'},
            'body': marker('top-identity-v1', self.identity), 'state': 'closed',
            'labels': [{'name': 'sys:gen'}, {'name': 'state:perfect'}],
            'created_at': '2026-12-01T00:00:00Z', 'updated_at': '2026-12-07T00:00:00Z'}
        self.trust = {'identity_authors': ['trusted'], 'automation_authors': ['bot'], 'curation': {}}
        self.auto = {'schema_version': 1, 'observations': {H: [
            {'build': 'a' * 8, 'date': '2026-12-05T00:00:00Z', 'class': 'hypotheses',
             'fields': 2700, 'stale': True, 'notes': 'Synthetic observation', 'version': '0.1.0',
             'state': 'loads', 'dump': {'crc32': 'pending', 'md5': 'pending', 'size_bytes': 'pending'},
             'observed': {'picture': True, 'audio': True, 'title_checked': False, 'start_checked': False}}]}}
        self.comment = {'user': {'login': 'bot'}, 'body': marker('top-auto-v1', self.auto)}

    def run_export(self, issues=None, comments=None):
        return e.export(issues or [self.issue], comments or {}, self.trust)

    def test_closed_identity_kept_and_labels_do_not_approve(self):
        data = self.run_export()
        self.assertEqual(data['md']['games'][H]['state'], 'untested')
        self.assertEqual(data['mcd']['games'], {})
        self.assertEqual(data['md']['games'][H]['updated_at'], '2026-12-01T00:00:00Z')

    def test_trusted_observation_and_deterministic_output(self):
        data = self.run_export(comments={1: [self.comment]})
        self.assertEqual(data, self.run_export(comments={1: [self.comment]}))
        game = data['md']['games'][H]
        self.assertEqual(game['auto_class'], 'hypotheses')
        self.assertTrue(game['auto_stale'])
        self.assertEqual(game['updated_at'], '2026-12-05T00:00:00Z')

    def test_spoofed_comment_ignored(self):
        self.comment['user']['login'] = 'stranger'
        self.assertIsNone(self.run_export(comments={1: [self.comment]})['md']['games'][H]['auto_class'])

    def test_duplicate_hash_fails(self):
        second = copy.deepcopy(self.issue)
        second['number'] = 2
        with self.assertRaisesRegex(ValueError, 'two canonical'):
            self.run_export(issues=[self.issue, second])

    def test_unknown_class_fails(self):
        self.auto['observations'][H][0]['class'] = 'playable'
        self.comment['body'] = marker('top-auto-v1', self.auto)
        with self.assertRaisesRegex(ValueError, 'AI state exceeds|unknown automated'):
            self.run_export(comments={1: [self.comment]})

    def test_hash_approval_does_not_spread(self):
        self.identity['hashes'].append({'sha1': H2, 'title': 'Synthetic rev 2', 'regions': ['usa'], 'serial': None, 'crc32': 'pending', 'md5': 'pending', 'size_bytes': 'pending'})
        self.issue['body'] = marker('top-identity-v1', self.identity)
        self.trust['curation']['md:' + H] = {'state': 'playable', 'build': 'a' * 40,
            'date': '2026-12-06T00:00:00Z',
            'evidence': [e.URL + '1#issuecomment-123']}
        games = self.run_export()['md']['games']
        self.assertEqual(games[H]['state'], 'playable')
        self.assertEqual(games[H2]['state'], 'untested')

    def test_newest_observation_wins(self):
        newer = copy.deepcopy(self.auto['observations'][H][0])
        newer.update(build='b' * 8, date='2026-12-06T00:00:00Z', **{'class': 'ok'})
        self.auto['observations'][H].insert(0, newer)
        self.comment['body'] = marker('top-auto-v1', self.auto)
        self.assertEqual(self.run_export(comments={1: [self.comment]})['md']['games'][H]['auto_class'], 'ok')

    def test_structured_duplicate_excluded(self):
        duplicate = copy.deepcopy(self.issue)
        duplicate['number'] = 2
        record = dict(self.identity, duplicate_of=1)
        duplicate['body'] = marker('top-identity-v1', record)
        self.assertEqual(len(self.run_export(issues=[self.issue, duplicate])['md']['games']), 1)

    def test_untrusted_identity_and_disc_identity_rejected(self):
        self.issue['user']['login'] = 'stranger'
        with self.assertRaisesRegex(ValueError, 'untrusted identity'):
            self.run_export()
        self.issue['user']['login'] = 'trusted'
        self.identity['system'] = 'mcd'
        self.issue['body'] = marker('top-identity-v1', self.identity)
        with self.assertRaisesRegex(ValueError, 'disc identity'):
            self.run_export()

    def test_pc_engine_systems_publish_and_reject_disc_identity(self):
        for system in ('pce', 'sgx', 'pcecd', 'gba'):
            self.identity['system'] = system
            self.issue['body'] = marker('top-identity-v1', self.identity)
            self.issue['labels'][0] = {'name': 'sys:' + system}
            self.assertIn(H, self.run_export()[system]['games'])
        for system in ('ldrom2', 'pcfx'):
            self.identity['system'] = system
            self.issue['body'] = marker('top-identity-v1', self.identity)
            with self.assertRaisesRegex(ValueError, 'disc identity'):
                self.run_export()

    def run_names(self, names):
        self.identity['hashes'][0]['names'] = names
        self.issue['body'] = marker('top-identity-v1', self.identity)
        return self.run_export()

    def test_names_by_region_are_optional_and_keep_the_schema_version(self):
        self.assertNotIn('names', self.run_export()['md']['games'][H])
        usa = {'region': 'usa', 'name': 'Synthetic! / Test!', 'source': 'Box'}
        brazil = {'region': 'brazil', 'name': 'Teste Sintético!', 'source': 'Manual'}
        data = self.run_names([usa, brazil])['md']
        self.assertEqual(data['schema_version'], 1)
        self.assertEqual(data['games'][H]['names'], [brazil, usa])
        self.assertEqual(data['games'][H]['title'], 'Synthetic (World)')
        for kind, value in (('compat', data), ('issue-record', self.identity)):
            schema = json.loads((Path(e.ROOT) / f'schema/{kind}-v1.schema.json').read_text())
            jsonschema.validate(value, schema)

    def test_a_france_name_does_not_make_france_a_dump_region(self):
        self.run_names([{'region': 'france', 'name': 'Essai', 'source': 'Box'}])
        self.identity['hashes'][0]['regions'] = ['france']
        self.issue['body'] = marker('top-identity-v1', self.identity)
        with self.assertRaisesRegex(ValueError, 'invalid regions'):
            self.run_export()

    def test_invalid_names_fail(self):
        good = {'region': 'usa', 'name': 'Synthetic', 'source': 'Box'}
        for names in ([], {}, None, ['usa'], [good, dict(good, name='Other')],
                      [dict(good, region='mars')], [dict(good, region=['usa'])],
                      [dict(good, name='')], [dict(good, name=' x')], [dict(good, name='a\nb')],
                      [dict(good, name='x' * 257)], [dict(good, source='')], [dict(good, name=1)],
                      [{'region': 'usa', 'name': 'x'}], [dict(good, extra=1)]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                self.run_names(names)

    def test_ai_cannot_claim_intro_without_screen_or_start_check(self):
        self.auto['observations'][H][0]['state'] = 'intro'
        self.comment['body'] = marker('top-auto-v1', self.auto)
        with self.assertRaisesRegex(ValueError, 'AI state exceeds'):
            self.run_export(comments={1: [self.comment]})

    def test_ai_cannot_claim_playability_without_playthrough(self):
        self.auto['observations'][H][0]['state'] = 'playable'
        self.comment['body'] = marker('top-auto-v1', self.auto)
        with self.assertRaisesRegex(ValueError, 'AI state exceeds'):
            self.run_export(comments={1: [self.comment]})

    def test_ai_gameplay_requires_public_capture_configuration_commit_and_fields(self):
        item = self.auto['observations'][H][0]
        item.update(state='ingame', build='a'*40)
        gameplay = {'configuration':'NTSC USA, default hypotheses, 3-button pad',
                    'capture':'https://tower-of-power.github.io/games/media/md/' + H + '/fight.png'}
        item['observed']['gameplay'] = gameplay
        def run():
            self.comment['body'] = marker('top-auto-v1', self.auto)
            return self.run_export(comments={1:[self.comment]})['md']['games'][H]
        result = run()
        self.assertEqual(result['state'], 'ingame')
        self.assertEqual(result['tested_by'], ['ai'])
        for key in ('configuration', 'capture'):
            value = gameplay.pop(key)
            with self.assertRaises(ValueError): run()
            gameplay[key] = value
        for key, invalid in [('build','a'*8), ('fields',0), ('state','playable'), ('state','perfect')]:
            value = item[key]; item[key] = invalid
            with self.assertRaises(ValueError): run()
            item[key] = value
        gameplay['capture'] = '/private/fight.png'
        with self.assertRaises(ValueError): run()
        del item['observed']['gameplay']
        with self.assertRaises(ValueError): run()
        item['state'] = 'intro'; item['observed']['start_checked'] = True
        self.assertEqual(run()['state'], 'intro')
