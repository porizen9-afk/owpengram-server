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

    def test_collection_sources(self):
        from build_catalog import read_collections
        entries = read_collections()
        self.assertEqual(len(entries), 3)
        for group, count in [('models', 155), ('patterns', 676), ('backdrops', 180)]:
            self.assertEqual(sum(len(e[group]) for e in entries.values()), count)
        for entry in entries.values():
            self.assertEqual(entry['upgrade_stars'], 25)
            for item in entry['models'] + entry['patterns']:
                self.assertRegex(item['sha256'], r'^[0-9a-f]{64}$')
                self.assertTrue(0 < item['bytes'] <= 512 * 1024)
            for item in entry['backdrops']:
                for key in ('center', 'edge', 'text', 'pattern'):
                    self.assertRegex(item[key], r'^#[0-9a-fA-F]{6}$')


class SingleCollectionTests(unittest.TestCase):
    def test_collection_matrix(self):
        from one_collection import collections
        entries = collections()
        self.assertEqual(len(entries), 107)
        for group, expected in [('models', 6668), ('patterns', 22560), ('backdrops', 7660)]:
            self.assertEqual(sum(len(row[group]) for row in entries.values()), expected)
        self.assertEqual(len({e['slug_prefix'] for e in entries.values()}), len(entries))

    def test_single_pack_and_integrity(self):
        from one_collection import collections, prepare, verify_animation
        import gzip
        raw = gzip.compress(b'{"w":512,"h":512,"layers":[{"ty":4}]}')
        row = dict(read_index()[0], bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
        item = collections()[row['source_id']]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / (row['source_id'] + '.tgs')).write_bytes(raw)
            folder = root / item['slug_prefix']
            folder.mkdir()
            for group in ('models', 'patterns'):
                item[group] = [{'name': str(i), 'permille': 500} for i in range(2)]
                for i in range(2):
                    (folder / f'{group}{i}.tgs').write_bytes(raw)
            prepare(item, root, offline=True)
            data = build([row], root, {row['source_id']: item}, root)
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                manifest = json.loads(archive.read('pack.json'))
                gift, = manifest['gifts']
                self.assertEqual(gift['id_slug'], manifest['icon'])
                self.assertIn(b'@GiftChanges', archive.read('CREDITS.txt'))
                self.assertIn(row['title'], manifest['pack_name'])
                for attr in gift['upgrade']['models'] + gift['upgrade']['patterns']:
                    self.assertEqual(archive.read(attr['animation']), raw)
            (folder / 'patterns1.tgs').write_bytes(gzip.compress(b'{"w":512,"h":512,"layers":[{"ty":2}]}'))
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                prepare(item, root, offline=True)
        with_keys = gzip.compress(b'{"w":512,"h":512,"layers":[{"k":[12],"x":"untrusted"}]}')
        sanitized = verify_animation(with_keys)
        self.assertEqual(json.loads(gzip.decompress(sanitized))['layers'], [{'k': [12]}])
        self.assertEqual(verify_animation(sanitized), sanitized)
        for content in [b'{}', b'{"w":512,"h":512,"layers":[{"x":"expr"}]}',
                        b'{"w":512,"h":512,"layers":[{}],"assets":[{"p":"external.png"}]}']:
            with self.assertRaises(ValueError):
                verify_animation(gzip.compress(content))
