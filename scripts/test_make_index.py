import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import make_index


class IndexTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.index = self.root / 'index.json'
        (self.root / 'last-publish.txt').write_text('2026-11-28 h12 OK placed')

    def generate(self, inspiration):
        (self.root / 'log.md').write_text(
            f'2026-11-28 | h12 | Daily\xa0News | {inspiration}\n', encoding='utf-8')
        with patch.multiple(make_index, DIR=str(self.root), OUT=str(self.index)):
            self.assertEqual(make_index.main(), 0)

    def test_printable_fields(self):
        self.generate('Café co\xadlor')
        doc = json.loads(self.index.read_text(encoding='utf-8'))
        self.assertEqual(doc['format'], 'Daily News')
        self.assertEqual(doc['inspiration'], 'Café color')
        self.assertTrue(all(value.isprintable() for value in doc.values()))

    def test_empty_inspiration_preserves_index(self):
        self.index.write_text('previous')
        for text in ('', '  ', '\xad', '\u200b'):
            with self.subTest(text=text):
                self.generate(text)
                self.assertEqual(self.index.read_text(), 'previous')


if __name__ == '__main__':
    unittest.main()
