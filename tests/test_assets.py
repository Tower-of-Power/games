import importlib.util
import json
from pathlib import Path
import shutil
import struct
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('assets', Path(__file__).resolve().parents[1] / 'scripts/export-assets.py')
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
H = 'a' * 40


class AssetsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='games-assets-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(a.ROOT / 'schema', self.root / 'schema')
        for kind in ('media', 'cheats', 'hacks'):
            (self.root / kind).mkdir()

    def media(self):
        folder = self.root / 'media' / 'md' / H
        folder.mkdir(parents=True)
        # Only the PNG header is inspected; no image library runs on contributor data.
        (folder / 'front.png').write_bytes(b'\x89PNG\r\n\x1a\n' + b'\x00\x00\x00\x0dIHDR' + struct.pack('>II', 320, 224))
        data = dict(schema_version=1, source='Public source', permission='Owner approved',
                    front='front.png', title='front.png', screenshots=[])
        (folder / 'media.json').write_text(json.dumps(data))
        return folder, data

    def test_all_systems_empty_and_stable(self):
        first, files = a.collect(self.root)
        self.assertEqual(len(first), 3)
        self.assertEqual(set(first['media']), set(a.compat.SYSTEMS))
        for systems in first.values():
            self.assertEqual(systems['snes'], dict(schema_version=1, system='snes', games={}))
            self.assertEqual(systems['tdo'], dict(schema_version=1, system='tdo', games={}))
        self.assertFalse(files)
        self.assertEqual(first, a.collect(self.root)[0])

    def test_media_urls_and_path_rejection(self):
        folder, data = self.media()
        index, files = a.collect(self.root)
        self.assertEqual(len(files), 3)
        self.assertTrue(index['media']['md']['games'][H][0]['data']['front'].endswith('/front.png'))
        data['front'] = '../front.png'
        (folder / 'media.json').write_text(json.dumps(data))
        with self.assertRaises(Exception):
            a.collect(self.root)

    def test_one_picture_is_enough(self):
        folder, data = self.media()
        for keys in ({'front': 'front.png'}, {'title': 'front.png'}, {'screenshots': ['front.png']}):
            one = {k: v for k, v in data.items() if k not in ('front', 'title')}
            (folder / 'media.json').write_text(json.dumps(dict(one, **keys)))
            self.assertIn(H, a.collect(self.root)[0]['media']['md']['games'])
        (folder / 'media.json').write_text(json.dumps(one))
        with self.assertRaises(a.jsonschema.ValidationError):
            a.collect(self.root)
        index = json.loads((self.root / 'schema/media-index-v1.schema.json').read_text())
        published = dict(schema_version=1, system='md', games={H: [dict(data=one, url=a.BASE + 'media/md')]})
        with self.assertRaisesRegex(a.jsonschema.ValidationError, 'non-empty'):
            a.jsonschema.validate(published, index)

    def test_jaguar_cover_reference_exports_metadata_only(self):
        folder = self.root / 'media' / 'jagcd' / H
        folder.mkdir(parents=True)
        reference = folder / 'front.json'
        cover = 'https://atari-computermuseum.de/games/jagboxart/j9069.png'
        data = dict(schema_version=1, source='Public source', permission='External reference', front=cover)
        reference.write_text(json.dumps(data))
        indices, files = a.collect(self.root)
        self.assertEqual(indices['media']['jagcd']['games'][H][0]['data']['front'], cover)
        self.assertEqual(files, [reference])

        data['front'] = 'https://example.com/image.png'
        reference.write_text(json.dumps(data))
        with self.assertRaises(Exception):
            a.collect(self.root)

    def test_png_budget_and_symlink(self):
        folder, _ = self.media()
        png = folder / 'front.png'
        png.write_bytes(png.read_bytes()[:16] + struct.pack('>II', 9999, 9999))
        with self.assertRaisesRegex(ValueError, 'dimensions'):
            a.collect(self.root)
        png.unlink()
        png.symlink_to(self.root / 'schema/media-v1.schema.json')
        with self.assertRaisesRegex(ValueError, 'asset path'):
            a.collect(self.root)

    def test_cheat_validation_hash_required(self):
        folder = self.root / 'cheats/md'
        folder.mkdir()
        (folder / f'{H}.toml').write_text('''schema_version = 1
name = "Example"
source = "Public source"
permission = "Approved"
[rom]
sha1 = "''' + H + '''"
crc32 = "00000000"
md5 = "00000000000000000000000000000000"
size_bytes = 12
[[cheats]]
name = "Example"
type = "ram"
codes = ["000000:00"]
validated_sha1 = "''' + 'b' * 40 + '''"
evidence = "Public validation"
''')
        with self.assertRaisesRegex(ValueError, 'validation hash'):
            a.collect(self.root)

    def patch_fixture(self, system):
        import hashlib
        folder = self.root / 'hacks' / system / H / 'example'
        folder.mkdir(parents=True)
        payload = b'PATCH' + b'EOF'
        (folder / 'example.ips').write_bytes(payload)
        hashes = '\nsha1 = "' + H + '"\ncrc32 = "00000000"\nmd5 = "' + '0' * 32 + '"\nsize_bytes = 12\n'
        text = '''schema_version = 1
id = "example"
name = "Example"
author = "Test author"
version = "1"
description = "Synthetic patch"
permission = "Synthetic test"
game_issue = 2
issue_number = 1
screenshots = []
[patch]
file = "example.ips"
format = "ips"
sha1 = "''' + hashlib.sha1(payload).hexdigest() + '"\n[base]' + hashes + '[result]' + hashes
        (folder / 'hack.toml').write_text(text)
        return folder, text

    def test_patch_header_and_checksum(self):
        folder, text = self.patch_fixture('md')
        index, _ = a.collect(self.root)
        self.assertIn(H, index['hacks']['md']['games'])
        (folder / 'hack.toml').write_text(text.replace('game_issue = 2\n', ''))
        with self.assertRaisesRegex(Exception, 'game_issue'):
            a.collect(self.root)
        (folder / 'hack.toml').write_text(text)
        (folder / 'example.ips').write_bytes(b'PATCHchanged')
        with self.assertRaisesRegex(ValueError, 'checksum'):
            a.collect(self.root)
        (folder / 'example.ips').write_bytes(b'version https://git-lfs.github.com/spec/v1')
        with self.assertRaisesRegex(ValueError, 'LFS pointer'):
            a.collect(self.root)

    def test_snes_patch_input_declaration(self):
        folder, text = self.patch_fixture('snes')
        metadata = folder / 'hack.toml'
        with self.assertRaisesRegex(ValueError, 'SNES hacks require'):
            a.collect(self.root)

        for representation, base_hash in [('unheadered', H), ('headered', 'b' * 64)]:
            with self.subTest(representation=representation):
                declaration = f'base_hash = "{base_hash}"\ninput_representation = "{representation}"\n'
                metadata.write_text(declaration + text)
                index, _ = a.collect(self.root)
                data = index['hacks']['snes']['games'][H][0]['data']
                self.assertEqual(data['base_hash'], base_hash)
                self.assertEqual(data['input_representation'], representation)

        metadata.write_text('base_hash = "' + H + '"\n' + text)
        with self.assertRaisesRegex(a.jsonschema.ValidationError, 'input_representation'):
            a.collect(self.root)
        metadata.write_text('base_hash = "short"\ninput_representation = "linear"\n' + text)
        with self.assertRaises(a.jsonschema.ValidationError):
            a.collect(self.root)
        metadata.write_text('base_hash = "' + 'b' * 40 + '"\ninput_representation = "unheadered"\n' + text)
        with self.assertRaisesRegex(ValueError, 'differs from base.sha1'):
            a.collect(self.root)

    def test_a_hosted_hack_and_its_base_are_compatibility_records(self):
        R = 'c' * 40
        index = {'hacks': {'md': {'system': 'md', 'games': {H: [dict(data=dict(
            issue_number=1, game_issue=2, base=dict(sha1=H), result=dict(sha1=R)))]}}}}
        good = {H: dict(issue_number=2), R: dict(issue_number=1, kind=['hack'])}
        a.validate_hacks(index, {'md': {'games': good}})
        a.validate_hacks(index, {'md': {'games': {H: {}, R: dict(kind=['hack'])}}})  # No open problem in either.
        for invalid in ({R: good[R]}, {H: good[H]}, dict(good, **{R: dict(issue_number=1)}),
                        dict(good, **{R: dict(issue_number=3, kind=['hack'])}),
                        dict(good, **{H: dict(issue_number=2, kind=['hack'])}), dict(good, **{H: dict(issue_number=3)})):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                a.validate_hacks(index, {'md': {'games': invalid}})
        index['hacks']['md']['games'][H] *= 2
        with self.assertRaisesRegex(ValueError, 'own issue'):
            a.validate_hacks(index, {'md': {'games': good}})

    def test_a_capture_is_a_hosted_screenshot_of_the_same_dump(self):
        R = 'c' * 40
        media = {'md': {'games': {H: [dict(data=dict(front='cover', screenshots=['game']))]}}}
        hacks = {'md': {'games': {H: [dict(data=dict(result=dict(sha1=R), screenshots=['hack']))]}}}
        index = {'media': media, 'hacks': hacks}
        for digest, capture, valid in ((H, 'game', True), (R, 'hack', True), (H, 'hack', False),
                                       (R, 'game', False), (H, 'cover', False), (H, 'missing', False)):
            games = {'md': {'games': {digest: dict(auto_observed=dict(gameplay=dict(capture=capture)))}}}
            with self.subTest(digest=digest, capture=capture):
                if valid:
                    a.validate_captures(index, games)
                else:
                    with self.assertRaisesRegex(ValueError, 'hosted screenshot'):
                        a.validate_captures(index, games)
        a.validate_captures(index, {'md': {'games': {H: dict(auto_observed=None)}}})
