#!/usr/bin/env python3
"""Build a single RuiGram gift pack using the local index and original animations.

Collection attributes by @GiftChanges (api.changes.tg). See README.md for
source conditions and the distinction between indexed and downloaded assets.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

from build_catalog import INDEX, build, read_collections, read_index

GROUPS = ('models', 'patterns', 'backdrops')
COLORS = ('center', 'edge', 'pattern', 'text')
TGS_MAX = 512 * 1024
JSON_MAX = 4 * 1024 * 1024


def collections():
    items = read_collections()
    additional = json.loads(INDEX.with_name('additional-collections.json').read_text(encoding='utf-8'))
    base = {r['source_id']: r for r in read_index()}
    prefixes = {item['slug_prefix'] for item in items.values()}
    for uid, item in additional.items():
        slug = item['slug_prefix']
        if (uid not in base or uid in items or slug in prefixes
                or not re.fullmatch('[a-z0-9-]{1,48}', slug)
                or item['name'] != base[uid]['title'].replace('’', "'")
                or not 1 <= item['supply_total'] <= 2**31 - 1
                or not 1 <= item['upgrade_stars'] <= 2**31 - 1):
            raise ValueError(f'Bad collection identity {uid}')
        prefixes.add(slug)
        for group in GROUPS:
            variants = []
            for name, weight, *colors in item[group]:
                if not name.strip() or type(weight) is not int or not 1 <= weight <= 1000:
                    raise ValueError(f'Bad attribute in {slug}')
                if (len(colors) != (4 if group == 'backdrops' else 0)
                        or not all(re.fullmatch(r'#[0-9a-fA-F]{6}', c) for c in colors)):
                    raise ValueError(f'Bad backdrop in {slug}')
                variants.append(dict(name=name, permille=weight, **dict(zip(COLORS, colors))))
            if (not 2 <= len(variants) <= 512
                    or sum(r['permille'] for r in variants) != 1000
                    or len({r['name'].casefold() for r in variants}) != len(variants)):
                raise ValueError(f'Incomplete {group} in {slug}')
            item[group] = variants
        items[uid] = item
    return items


def verify_animation(raw):
    if not 0 < len(raw) <= TGS_MAX:
        raise ValueError('Unexpected TGS size')
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        decoded = stream.read(JSON_MAX + 1)
    if len(decoded) > JSON_MAX:
        raise ValueError('Animation is too large')
    data = json.loads(decoded)
    if (data.get('w') != 512 or data.get('h') != 512 or not data.get('layers')
            or any(a.get('p') or a.get('u') for a in data.get('assets', []))):
        raise ValueError('Expected a self-contained 512x512 animation')
    changed = False
    todo = [data]
    while todo:
        node = todo.pop()
        if isinstance(node, dict):
            if isinstance(node.get('x'), str) and node['x']:
                # Retain only the exported static value or keyframes. Do not
                # evaluate third-party expressions or bypass server validation.
                if 'k' not in node:
                    raise ValueError('Animation expression has no fallback keyframes')
                del node['x']
                changed = True
            todo.extend(node.values())
        elif isinstance(node, list):
            todo.extend(node)
    if not changed:
        return raw
    clean = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()
    cleaned = gzip.compress(clean, mtime=0)
    if len(cleaned) > TGS_MAX or len(clean) > JSON_MAX:
        raise ValueError('Normalized animation is too large')
    return cleaned


def fetch(url):
    request = Request(url, headers={'User-Agent': 'RuiGram-Catalog/1.0 (+https://github.com/porizen9-afk/owpengram-server)'})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=25) as response:
                return response.read(TGS_MAX + 1)
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def prepare(item, root, offline=False):
    # File names use the validated slug and ordinal, never provider labels.
    folder = root / item['slug_prefix']
    folder.mkdir(exist_ok=True, parents=True)

    def download(task):
        group, i, variant = task
        target = folder / f'{group}{i}.tgs'
        if target.is_file() or offline:
            with target.open('rb') as stream:
                raw = stream.read(TGS_MAX + 1)
        else:
            title = quote(item['name'], safe='')
            name = quote(variant['name'].replace('’', "'"), safe='')
            raw = fetch(f'https://cdn.changes.tg/gifts/{group}/{title}/{name}.tgs')
        raw = verify_animation(raw)
        digest = hashlib.sha256(raw).hexdigest()
        if 'sha256' in variant and digest != variant['sha256']:
            raise ValueError(f'Animation mismatch for {target.name}')
        variant.update(bytes=len(raw), sha256=digest)
        if not target.is_file():
            with target.open('xb') as stream:
                stream.write(raw)

    tasks = [(g, i, v) for g in GROUPS[:2] for i, v in enumerate(item[g])]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download, tasks))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--list', action='store_true')
    action.add_argument('--gift', help='Exact collection name, slug or source ID')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--cache', type=Path, help='Private directory for this snapshot of TGS files')
    parser.add_argument('--from-dir', type=Path, help='Local tgs/by_id folder for the base animation')
    parser.add_argument('--offline', action='store_true', help='Require local files and a previous checksum manifest')
    args = parser.parse_args()
    items = collections()
    print('Gift attributes by @GiftChanges (api.changes.tg)')
    if args.list:
        for uid, item in sorted(items.items(), key=lambda pair: pair[1]['name']):
            counts = '/'.join(str(len(item[k])) for k in GROUPS)
            print(uid, item['slug_prefix'], item['name'], counts, item['upgrade_stars'], 'Stars', sep='\t')
        return
    if not args.output or args.output.exists():
        parser.error('Choose a new ZIP path using --output')
    if args.offline and not (args.from_dir and args.cache):
        parser.error('Offline mode needs both --from-dir and --cache')
    needle = args.gift.casefold().replace('’', "'")
    selected = [k for k, item in items.items() if needle in (k, item['name'].casefold(), item['slug_prefix'])]
    if len(selected) != 1:
        parser.error('Unknown collection. Run --list to see the available names.')
    uid, = selected
    item = items[uid]
    row = next(r for r in read_index() if r['source_id'] == uid)
    with tempfile.TemporaryDirectory() as temp:
        cache = args.cache or Path(temp)
        directory = cache / item['slug_prefix']
        lock = directory / 'files.json'
        if args.offline or lock.is_file():
            saved = json.loads(lock.read_text(encoding='utf-8'))
            for group in GROUPS[:2]:
                for variant in item[group]:
                    digest = saved[group][variant['name']]
                    if not re.fullmatch('[a-f0-9]{64}', digest) or variant.get('sha256', digest) != digest:
                        raise ValueError(f'Checksum manifest conflicts with catalog for {variant["name"]}')
                    variant['sha256'] = digest
        prepare(item, cache, args.offline)
        package = build([row], args.from_dir, {uid: item}, cache)
        if not lock.exists():
            hashes = {k: {v['name']: v['sha256'] for v in item[k]} for k in GROUPS[:2]}
            with lock.open('x', encoding='utf-8') as stream:
                json.dump(hashes, stream, sort_keys=True, ensure_ascii=False, indent=2)
        with args.output.open('xb') as stream:
            stream.write(package)
    print(item['name'], 'SHA-256', hashlib.sha256(package).hexdigest())


if __name__ == '__main__':
    main()
