import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from build_catalog import asset, build, read_index


class CatalogTests(unittest.TestCase):
    def test_inventory(self):
        rows = read_index()
        self.assertEqual(len(rows), 140)
        self.assertEqual(len({r['title'].casefold() for r in rows}), 140)
        self.assertEqual(len({r['sha256'] for r in rows}), 140)
        self.assertEqual(sum(r['title'].startswith('Rare Bird') for r in rows), 2)
        self.assertLess(sum(int(r['bytes']) for r in rows), 32 << 20)

    def test_source_and_manifest(self):
        row = dict(read_index()[0])
        content = b'unit-test'
        row.update(bytes=len(content), sha256=hashlib.sha256(content).hexdigest())
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = directory / (row['source_id'] + '.tgs')
            path.write_bytes(content)
            archive = build([row], directory)
            self.assertEqual(archive, build([row], directory))
            with zipfile.ZipFile(io.BytesIO(archive)) as pack:
                spec = json.loads(pack.read('pack.json'))
                gift, = spec['gifts']
                self.assertEqual(gift['stars'], int(row['stars']))
                self.assertEqual(gift['convert_stars'], 0)
                self.assertEqual(pack.read(gift['base_animation']), content)
            for wrong in [b'unit-TesT', content[:-1], content + b'!']:
                path.write_bytes(wrong)
                with self.assertRaises(ValueError):
                    asset(row, directory)
