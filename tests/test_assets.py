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
        self.temp = tempfile.TemporaryDirectory(prefix='games-assets-', dir='/tmp')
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
        self.assertEqual(len(first['media']), 11)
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

    def test_patch_header_and_checksum(self):
        import hashlib
        folder = self.root / 'hacks/md' / H / 'example'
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
issue_number = 1
screenshots = []
[patch]
file = "example.ips"
format = "ips"
sha1 = "''' + hashlib.sha1(payload).hexdigest() + '"\n[base]' + hashes + '[result]' + hashes
        (folder / 'hack.toml').write_text(text)
        index, _ = a.collect(self.root)
        self.assertIn(H, index['hacks']['md']['games'])
        (folder / 'example.ips').write_bytes(b'PATCHchanged')
        with self.assertRaisesRegex(ValueError, 'checksum'):
            a.collect(self.root)
        (folder / 'example.ips').write_bytes(b'version https://git-lfs.github.com/spec/v1')
        with self.assertRaisesRegex(ValueError, 'LFS pointer'):
            a.collect(self.root)
