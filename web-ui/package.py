"""Pack the built RuiGram Web client into a fresh staging directory."""
import re
import shutil
import sys
from pathlib import Path

here = Path(__file__).resolve().parent


def package(source, out):
    if out.exists():
        raise FileExistsError(f"Choose a new staging directory: {out}")
    version = (source / "public/version").read_text().strip()
    if version != '2.3 (691)':
        raise ValueError(f"Unexpected WebK version {version}")
    shutil.copytree(source / "dist", out)
    for child in (source / "public").iterdir():
        if child.name in ("index.html", "snapshot.html") or re.search(r"-[A-Za-z0-9_-]{8}\.", child.name):
            continue
        if child.is_dir():
            shutil.copytree(child, out / child.name, dirs_exist_ok=True)
        elif child.suffix != '.map':
            shutil.copyfile(child, out / child.name)
    shutil.copytree(here / 'assets', out / 'assets', dirs_exist_ok=True)
    for item in ('site.webmanifest', 'site_apple.webmanifest', 'browserconfig.xml', 'ruigram-about.html'):
        shutil.copyfile(here / item, out / item)
    shutil.copyfile(source / "LICENSE", out / "COPYING.txt")
    index = out / "index.html"
    html = index.read_text()
    marker = '    <link rel="manifest" id="manifest">\n'
    if html.count(marker) != 1 or '<title>RuiGram Web</title>' not in html:
        raise ValueError("Check the built manifest and branding")
    index.write_text(html.replace(marker, marker + (here / 'identity.html').read_text()))


if __name__ == '__main__':
    package(Path(sys.argv[1]), Path(sys.argv[2]))
