#!/usr/bin/env python3
"""Build a verified, optional RuiGram catalog without accessing a Telegram account."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import time
from urllib.parse import quote
from urllib.request import Request, urlopen
import zipfile

REVISION = "1eb0666fff81b63f9002004084ff0ee3a9eed10f"
REPO = "ssamy2/TelegramGiftsAssests"
INDEX = Path(__file__).with_name("catalog-140.csv")


def read_index(path=INDEX):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 140:
        raise ValueError("Expected 140 gifts")
    for field in ("source_id", "title", "sha256"):
        if len({r[field] for r in rows}) != len(rows):
            raise ValueError(f"Duplicate {field}")
    for row in rows:
        if not (re.fullmatch("[0-9]{19}", row["source_id"]) and row["title"].strip()
                and 0 < int(row["bytes"]) <= 512 * 1024 and int(row["stars"]) > 0
                and re.fullmatch("[a-f0-9]{64}", row["sha256"])):
            raise ValueError("Invalid catalog row")
    return rows


def verified_file(row, name, url, directory):
    if not (0 < int(row["bytes"]) <= 512 * 1024 and re.fullmatch("[a-f0-9]{64}", row["sha256"])):
        raise ValueError(f"Bad asset index for {name}")
    size = int(row["bytes"])
    if directory is not None:
        with (directory / name).open("rb") as stream:
            data = stream.read(size + 1)
    else:
        request = Request(url, headers={"User-Agent": "RuiGram-Catalog/1.0 (+https://github.com/porizen9-afk/owpengram-server)"})
        for attempt in range(3):
            try:
                with urlopen(request, timeout=25) as stream:
                    data = stream.read(size + 1)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
    if len(data) != size or hashlib.sha256(data).hexdigest() != row["sha256"]:
        raise ValueError(f"Unexpected data for {name}")
    return data


def asset(row, directory):
    name = row["source_id"] + ".tgs"
    url = f"https://raw.githubusercontent.com/{REPO}/{REVISION}/tgs/by_id/{name}"
    return verified_file(row, name, url, directory)


def read_collections():
    entries = json.loads(INDEX.with_name("collections.json").read_text(encoding="utf-8"))
    by_id = {r["source_id"]: r for r in read_index()}
    for uid, entry in entries.items():
        if not (re.fullmatch("[a-z0-9-]{1,48}", entry["slug_prefix"])
                and entry["name"] == by_id[uid]["title"].replace("’", "'")
                and entry["upgrade_stars"] > 0 and entry["supply_total"] > 0):
            raise ValueError("Invalid collection identity")
        for group in ("models", "patterns", "backdrops"):
            variants = entry[group]
            if not (2 <= len(variants) <= 512
                    and len({v["name"].casefold() for v in variants}) == len(variants)
                    and all(v["permille"] > 0 for v in variants)
                    and sum(v["permille"] for v in variants) == 1000):
                raise ValueError(f"Incomplete {group} in {entry['name']}")
    return entries


def upgrade_spec(source, archive, pool, directory):
    spec = {key: source[key] for key in ("slug_prefix", "supply_total", "upgrade_stars", "backdrops")}
    prefix = spec["slug_prefix"]
    for group in ("models", "patterns"):
        def load(pair):
            number, row = pair
            name = row["name"].replace("’", "'")
            url = ("https://cdn.changes.tg/gifts/" + group + "/" + quote(source["name"], safe="")
                   + "/" + quote(name, safe="") + ".tgs")
            file = f"{prefix}/{group}{number}.tgs"
            data = verified_file(row, file, url, directory)
            return {"name": row["name"], "permille": row["permille"], "animation": file}, data

        spec[group] = []
        for variant, data in pool.map(load, enumerate(source[group])):
            archive.writestr(zipfile.ZipInfo(variant["animation"]), data)
            spec[group].append(variant)
    return spec


def build(rows, directory=None, collections=None, attributes=None):
    spec = {
        "pack_name": "RuiGram 140",
        "author": REPO,
        "description": "Internal RuiGram gifts. No cash value or external ownership.",
        "icon": "gift-5933629604416717361",
        "gifts": [],
    }
    if collections:
        spec["pack_name"] = "RuiGram 140 Collectibles"
        spec["description"] += " Models, symbols and backdrops by @GiftChanges (api.changes.tg)."
    if collections and len(rows) == 1:
        spec["pack_name"] = "RuiGram " + rows[0]["title"]
        spec["icon"] = "gift-" + rows[0]["source_id"]
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive, ThreadPoolExecutor(max_workers=4) as pool:
        files = pool.map(lambda row: asset(row, directory), rows)
        for row, data in zip(rows, files):
            slug = "gift-" + row["source_id"]
            name = slug + ".tgs"
            spec["gifts"].append({
                "title": row["title"], "id_slug": slug, "stars": int(row["stars"]),
                "convert_stars": 0, "base_animation": name,
            })
            archive.writestr(zipfile.ZipInfo(name), data)
            if collections and row["source_id"] in collections:
                entry = collections[row["source_id"]]
                spec["gifts"][-1]["upgrade"] = upgrade_spec(entry, archive, pool, attributes)
        archive.writestr(zipfile.ZipInfo("pack.json"), json.dumps(
            spec, indent=2, ensure_ascii=False).encode("utf-8"))
        archive.writestr(zipfile.ZipInfo("SOURCE.txt"),
                         f"https://github.com/{REPO}/tree/{REVISION}#license\n")
        if collections:
            archive.writestr(zipfile.ZipInfo("CREDITS.txt"),
                             "Gift attributes powered by @GiftChanges (api.changes.tg)\n")
    if len(out.getvalue()) > 32 << 20:
        raise ValueError("Pack exceeds the server's 32 MiB upload limit")
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-dir", type=Path, help="Local authorized tgs/by_id folder")
    parser.add_argument("--collections", action="store_true", help="Include upgraded models by @GiftChanges")
    parser.add_argument("--attributes", type=Path, help="Local verified model and pattern directories")
    parser.add_argument("--output", type=Path, default=Path("ruigram-140.zip"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output file")
    if args.attributes and not args.collections:
        parser.error("--attributes requires --collections")
    if args.collections:
        print("Gift attributes powered by @GiftChanges (api.changes.tg)")
    data = build(read_index(), args.from_dir, read_collections() if args.collections else None, args.attributes)
    with args.output.open("xb") as stream:
        stream.write(data)
    print("140 verified base animations. SHA-256:", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
