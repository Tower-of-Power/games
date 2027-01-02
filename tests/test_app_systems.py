import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('app_systems', Path(__file__).resolve().parents[1] / 'scripts/check-app-systems.py')
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


class AppSystemsTests(unittest.TestCase):
    def test_only_unpublished_systems_are_missing(self):
        self.assertEqual(c.missing('# A remark\nmd\na2600\nnes\n'), [])
        self.assertEqual(c.missing('md\nnew_console\n'), ['new_console'])

    def test_an_empty_list_is_an_error(self):
        with self.assertRaisesRegex(ValueError, 'empty'):
            c.missing('# A remark\n')
