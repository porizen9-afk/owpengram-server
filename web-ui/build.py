"""Rebuild the Telegram WebK interface with the RuiGram transport and settings."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
from urllib.request import urlopen

from package import package

HERE = Path(__file__).resolve().parent
SOURCES = {
    "webk": ("morethanwords/tweb", "e37907d1a27e39f07743571e68fbf13aa803f7c7",
             "c8abad18e27c21c1bd881a2a4316c2c5eac69731073f1860b9cefa181ae87720"),
    "fork": ("owpengram/owpengram-web-client", "9443a8d207a46e578868bbe46b2518d3e76809a6",
             "c4b62b4c5d9c638bbb41ce8ee52954a9daab512741e3138ec8f8d1714b69d1ea"),
}


def source(key, root, cache):
    repo, commit, expected = SOURCES[key]
    archive = cache / f"{commit}.tar.gz"
    if not archive.exists():
        url = f"https://codeload.github.com/{repo}/tar.gz/{commit}"
        with urlopen(url, timeout=180) as response, tempfile.NamedTemporaryFile(dir=cache, delete=False) as tmp:
            shutil.copyfileobj(response, tmp)
        if hashlib.sha256(Path(tmp.name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"{repo}: unexpected download")
        os.replace(tmp.name, archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
        raise ValueError(f"{repo}: unexpected archive")
    with tarfile.open(archive, "r:gz") as src:
        src.extractall(root / key, filter="data")
    return root / key / f"{repo.split('/')[1]}-{commit}"


def prepare(root, cache):
    web = source("webk", root, cache)
    fork = source("fork", root, cache)
    for name in (HERE / "fork-files.txt").read_text().splitlines():
        target = web / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fork / name, target)
    shutil.copytree(HERE / 'overrides', web, dirs_exist_ok=True)
    subprocess.run(["git", "apply", "--whitespace=nowarn", str(HERE / "ruigram.patch")], cwd=web, check=True)
    env = (web / ".env").read_text()
    # The embedded client uses the current host and its own handshake.
    # No Telegram credentials, push gateway keys or external HTTP fallback.
    for field, value in [("VITE_API_HASH", "0" * 32), ("VITE_PUSH_SERVER_KEY", ""), ("VITE_MTPROTO_HAS_HTTP", "")]:
        env, hits = re.subn("^" + field + "=.*$", field + "=" + value, env, flags=re.MULTILINE)
        if hits != 1:
            raise ValueError(field)
    (web / ".env").write_text(env)
    return web


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="New directory for the packaged app")
    parser.add_argument("--cache", type=Path, help="Directory for verified source archives")
    opts = parser.parse_args()
    if opts.out.exists():
        parser.error("Choose a new directory")
    with tempfile.TemporaryDirectory() as temp:
        cache = opts.cache or Path(temp)
        cache.mkdir(exist_ok=True, parents=True)
        web = prepare(Path(temp), cache)
        subprocess.run(["pnpm", "install", "--frozen-lockfile", "--ignore-scripts"], cwd=web, check=True)
        env = {k: v for k, v in os.environ.items() if not k.startswith('VITE_')}
        env['VITE_OWPENGRAM_EMBEDDED'] = 'true'
        subprocess.run(["node", "node_modules/vite/bin/vite.js", "build", "--sourcemap", "false"],
                       env=env, cwd=web, check=True)
        package(web, opts.out)


if __name__ == "__main__":
    main()
