import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

import jsonschema

spec = importlib.util.spec_from_file_location('exporter', Path(__file__).parents[1] / 'scripts/export-compat.py')
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)
H = '0' * 40
COMMIT = 'a' * 40
CAPTURE = f'https://tower-of-power.github.io/games/media/md/{H}/fight.png'


def untested(**changes):
    return dict({'state': 'untested', 'auto_class': None, 'auto_build': None, 'auto_version': None,
                 'auto_fields': None, 'auto_observed': None, 'auto_stale': False, 'title': 'Synthetic (World)',
                 'updated_at': '2026-12-05T00:00:00Z', 'serial': None, 'regions': ['world'], 'human_build': None,
                 'evidence': [], 'tested_by': [], 'crc32': 'pending', 'md5': 'pending',
                 'size_bytes': 'pending'}, **changes)


def swept(**changes):
    return untested(**dict({'state': 'loads', 'auto_class': 'hypotheses', 'auto_build': COMMIT,
                            'auto_version': '0.1.0', 'auto_fields': 2700, 'tested_by': ['ai'],
                            'auto_observed': observed()}, **changes))


def observed(**changes):
    return dict({'picture': True, 'audio': True, 'title_checked': False, 'start_checked': False}, **changes)


class CompatTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for system in e.SYSTEMS:
            self.write(system, {})

    def write(self, system, games):
        (self.root / f'{system}.json').write_text(e.text({'schema_version': 1, 'system': system, 'games': games}))

    def load(self, game, system='md'):
        self.write(system, {H: game})
        return e.load(self.root)[system]['games'][H]

    def rejects(self, game, message=''):
        with self.assertRaisesRegex((ValueError, jsonschema.ValidationError), message):
            self.load(game)

    def test_the_committed_records_are_valid(self):
        self.assertEqual(set(e.load()), set(e.SYSTEMS))

    def test_a_game_needs_no_issue(self):
        self.assertNotIn('issue_number', self.load(untested()))
        self.assertEqual(self.load(swept())['state'], 'loads')

    def test_an_issue_is_a_number_with_its_own_url(self):
        self.load(untested(issue_number=7, issue_url=e.URL + '7'))
        self.rejects(untested(issue_number=7), 'issue_url')
        self.rejects(untested(issue_url=e.URL + '7'), 'issue_number')
        self.rejects(untested(issue_number=7, issue_url=e.URL + '8'), 'does not match')

    def test_the_automated_state_is_what_the_evidence_supports(self):
        gameplay = observed(gameplay={'configuration': 'NTSC, joystick', 'capture': CAPTURE})
        for state, changes in (('untested', {'auto_class': 'skipped', 'tested_by': []}),
                               ('nothing', {'auto_class': 'stuck'}), ('nothing', {'auto_fields': 0}),
                               ('loads', {}), ('intro', {'auto_observed': observed(title_checked=True)}),
                               ('intro', {'auto_observed': observed(start_checked=True)}),
                               ('ingame', {'auto_observed': gameplay})):
            with self.subTest(state=state, changes=changes):
                self.assertEqual(self.load(swept(state=state, **changes))['state'], state)
                for other in e.json.loads((e.ROOT / 'schema/compat-v1.schema.json').read_text())['properties'][
                        'games']['additionalProperties']['properties']['state']['enum']:
                    if other != state:
                        self.rejects(swept(**dict(changes, state=other)), 'AI state')

    def test_gameplay_requires_a_public_capture_configuration_commit_and_fields(self):
        gameplay = {'configuration': 'NTSC, joystick', 'capture': CAPTURE}
        good = swept(state='ingame', auto_observed=observed(gameplay=gameplay))
        self.load(good)
        self.rejects(dict(good, auto_build='a' * 8), 'gameplay requires')
        self.rejects(dict(good, auto_observed=observed(gameplay=dict(gameplay, configuration=' '))), 'gameplay requires')
        self.rejects(dict(good, auto_observed=observed(picture=False, gameplay=gameplay)), 'gameplay requires')
        self.rejects(dict(good, auto_fields=0, state='nothing'), 'gameplay requires')
        for bad in ({'capture': CAPTURE}, {'configuration': 'x'}, dict(gameplay, capture='/private/fight.png')):
            self.rejects(dict(good, auto_observed=observed(gameplay=bad)))

    def test_automated_evidence_is_complete_or_absent(self):
        for key in e.AUTO:
            self.rejects(swept(**{key: None}))
        self.rejects(untested(auto_stale=True), 'stale')
        self.rejects(swept(auto_class='playable'))
        self.rejects(swept(tested_by=[]), 'tested_by')

    def test_a_human_result_needs_a_commit_and_public_evidence(self):
        link = e.URL + '7#issuecomment-123'
        good = swept(state='playable', human_build=COMMIT, evidence=[link], tested_by=['ai', 'human'])
        self.assertEqual(self.load(good)['state'], 'playable')
        self.load(untested(state='perfect', human_build=COMMIT, evidence=[link], tested_by=['human']))
        self.rejects(dict(good, evidence=[]), 'human result')
        self.rejects(dict(good, human_build=None), 'human result')
        self.rejects(dict(good, human_build='a' * 8))
        self.rejects(dict(good, evidence=['https://example.com/report']))
        self.rejects(dict(good, tested_by=['ai']), 'tested_by')
        self.rejects(dict(good, state='untested'), 'tested state')

    def test_titles_dates_regions_and_checksums(self):
        for title in ('', ' x', 'a/b', 'a\\b', 'a\nb', 'x' * 257):
            with self.subTest(title=title):
                self.rejects(untested(title=title))
        self.rejects(untested(updated_at='2026-12-05'), 'timestamp')
        self.rejects(untested(regions=['world', 'usa']), 'sorted')
        self.rejects(untested(regions=['france']))
        self.rejects(untested(crc32='0' * 7))
        self.rejects(untested(size_bytes=0))
        self.rejects(untested(extra=1))

    def test_names_by_region(self):
        usa = {'region': 'usa', 'name': 'Synthetic! / Test!', 'source': 'Box'}
        brazil = {'region': 'brazil', 'name': 'Teste Sintético!', 'source': 'Manual'}
        france = {'region': 'france', 'name': 'Essai', 'source': 'Box'}
        self.assertEqual(self.load(untested(names=[brazil, france, usa]))['title'], 'Synthetic (World)')
        for names in ([], {}, None, ['usa'], [usa, brazil], [usa, dict(usa, name='Other')],
                      [dict(usa, region='mars')], [dict(usa, name='')], [dict(usa, name=' x')],
                      [dict(usa, name='a\nb')], [dict(usa, name='x' * 257)], [dict(usa, source='')],
                      [dict(usa, name=1)], [{'region': 'usa', 'name': 'x'}], [dict(usa, extra=1)]):
            with self.subTest(names=names):
                self.rejects(untested(names=names))

    def test_optional_facts_about_a_modification(self):
        base = {'title': 'Base (Japan)', 'sha1': '1' * 40, 'crc32': 'pending', 'md5': 'pending', 'size_bytes': 4}
        self.load(untested(kind=['hack'], note='Pre-patched.', catalogue='https://example.com/dat', base=base))
        self.rejects(untested(kind=['remix']))
        self.rejects(untested(note=''))
        self.rejects(untested(catalogue='/home/dat'))
        self.rejects(untested(base={'title': 'Base'}))

    def test_systems_without_a_defined_identity_stay_empty(self):
        for system in sorted(e.NO_IDENTITY):
            with self.subTest(system=system), self.assertRaisesRegex(ValueError, 'identity is not defined'):
                self.load(untested(), system)
            self.write(system, {})
        for system in sorted(set(e.SYSTEMS) - e.NO_IDENTITY):
            self.assertIn('title', self.load(untested(), system))

    def test_files_are_complete_canonical_and_free_of_repeated_hashes(self):
        good = copy.deepcopy(untested())
        self.load(good)
        path = self.root / 'md.json'
        source = path.read_text()
        path.write_text(json.dumps(json.loads(source)))
        with self.assertRaisesRegex(ValueError, '--format'):
            e.load(self.root)
        record = json.dumps(good)
        path.write_text(f'{{"games": {{"{H}": {record}, "{H}": {record}}}, "schema_version": 1, "system": "md"}}')
        with self.assertRaisesRegex(ValueError, 'repeated key'):
            e.load(self.root)
        path.write_text(source.replace(H, H + '\\n'))
        with self.assertRaisesRegex(ValueError, 'newline'):
            e.load(self.root)
        path.write_text(source.replace('"system": "md"', '"system": "gg"'))
        with self.assertRaisesRegex(ValueError, 'wrong system'):
            e.load(self.root)
        path.unlink()
        with self.assertRaisesRegex(ValueError, 'one file per system'):
            e.load(self.root)


if __name__ == '__main__':
    unittest.main()
