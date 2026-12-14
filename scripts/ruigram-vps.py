#!/usr/bin/env python3
"""Offline installer and backup for an unpacked RuiGram Linux release."""
import argparse
import contextlib
import fcntl
import gzip
import json
import os
from pathlib import Path
import shutil
import stat
import tarfile
import tempfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
PROGRAMS = ("owpengram-ctl", "bin/owpengram-server", "bin/owpengram-admin-panel", "start.sh")
PAYLOAD = (*PROGRAMS, "LICENSE", "README.md", ".env.example", "ruigram-vps.py",
           "sdk", "tools/ruigram_auth_bot.py", "docs", "deploy", "gift-packs",
           "data/langpack", "data/sticker-seed", "data/pgcache")


def check(ok, message):
    if not ok:
        raise SystemExit(message)


@contextlib.contextmanager
def lock(root, exclusive):
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_NB | (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH))
        except BlockingIOError:
            raise SystemExit("Stop RuiGram and RuiGram Auth before maintenance.")
        yield fd
    finally:
        os.close(fd)


def offline(root):
    check((root / "owpengram-ctl").is_file() and (root / ".env").is_file(),
          "Expected an initialized RuiGram installation.")
    state = root / ".server_panel.json"
    if state.exists():
        for key, pid in json.loads(state.read_text()).items():
            if key.endswith("_pid") and pid and int(pid) > 0:
                try:
                    os.kill(int(pid), 0)
                except ProcessLookupError:
                    continue
                raise SystemExit("A service is still running. Stop it first.")
    env = {}
    for line in (root / ".env").read_text().splitlines():
        key, sep, value = line.partition("=")
        if sep:
            env[key.strip()] = value.strip().strip('"').strip("'")
    if (env.get("TELESRV_POSTGRES_DSN") or env.get("TELESRV_POSTGRES_MODE") == "external"
            or env.get("TELESRV_S3_ENDPOINT") or env.get("TELESRV_BLOB_BACKEND") == "s3"):
        raise SystemExit("External PostgreSQL or S3 requires a coordinated external backup.")
    for key, value in env.items():
        if value and key.endswith(("_DIR", "_FILE", "_RSA_KEY", "_AUTH_DB")):
            check((root / value).resolve().is_relative_to(root), f"External path in {key}.")
    for base, dirs, files in os.walk(root, onerror=fail_walk):
        check("postmaster.pid" not in files, "PostgreSQL may still be running.")
        for name in dirs + files:
            path = Path(base) / name
            mode = path.lstat().st_mode
            check(stat.S_ISREG(mode) or stat.S_ISDIR(mode), f"Unsupported file or symlink {path}")


def fail_walk(error):
    raise error


def backup(root):
    offline(root)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    dst = root.with_name(root.name + "-" + stamp + ".tar.gz")
    with tempfile.NamedTemporaryFile(dir=root.parent, prefix=".backup-") as tmp:
        with tarfile.open(fileobj=tmp, mode="w:gz", compresslevel=2) as archive:
            archive.add(root, arcname=root.name)
        tmp.flush()
        os.fsync(tmp.fileno())
        offline(root)
        os.link(tmp.name, dst)
    print("Private backup", dst, flush=True)
    return dst


def unpack_backup(source, stage):
    # RuiGram backups have a single directory, regular files and no links.
    # Never extract ownership, special files, setuid bits or external paths.
    prefix = None
    with gzip.open(source, 'rb') as raw, tarfile.open(fileobj=raw, mode='r:') as archive:
        for entry in archive:
            parts = entry.name.split('/')
            check(all(p not in ('', '.', '..') for p in parts), "Invalid backup path.")
            if prefix is None:
                check(len(parts) == 1 and entry.isdir(), "Expected an installation directory.")
                prefix = parts[0]
                continue
            check(parts[0] == prefix and len(parts) > 1, "Unexpected backup root.")
            dst = stage.joinpath(*parts[1:])
            if entry.isdir():
                dst.mkdir(mode=0o700)
                continue
            check(entry.type in (tarfile.REGTYPE, tarfile.AREGTYPE) and not entry.sparse,
                  "Only ordinary files can be restored.")
            with archive.extractfile(entry) as src, dst.open("xb") as out:
                shutil.copyfileobj(src, out, length=1024 * 1024)
            dst.chmod(0o700 if entry.mode & stat.S_IXUSR else 0o600)
        # tarfile stops at the tar end marker. Read through the gzip trailer
        # as well so a truncated file or CRC mismatch aborts before publication.
        while raw.read(1024 * 1024):
            pass


def restore(source, target):
    check(source.is_file(), "Specify a private RuiGram backup.")
    check(not target.is_symlink() and not target.exists(), "Use a new recovery directory.")
    target = target.resolve()
    check(not target.is_relative_to(ROOT), "Restore outside the installation.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with lock(target.parent, True), tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "restored"
        stage.mkdir(mode=0o700)
        try:
            unpack_backup(source, stage)
        except (tarfile.TarError, EOFError, OSError) as exc:
            raise SystemExit("Cannot read the backup or write the recovery directory.") from exc
        check(all((stage / x).is_file() for x in (*PROGRAMS, 'ruigram-vps.py', '.env')),
              "Incomplete backup. Use the archive from the backup command.")
        offline(stage)
        for name in PROGRAMS:
            (stage / name).chmod(0o700)
        (stage / ".env").chmod(0o600)
        check(not target.exists() and not target.is_symlink(), "Recovery directory already exists.")
        stage.rename(target)
    print("Restored without starting services", target)


def repair_first_release_limits(path):
    # Only the unmodified, invalid small-VPS preset. Keep manual settings
    # and every unrelated byte, including comments and line endings.
    prefix = b"TELESRV_MTPROTO_RPC_"
    old = {
        b"GLOBAL_MAX_TASKS": b"512",
        b"EXECUTION_MAX_ENTRIES": b"262144",
        b"EXECUTION_AUTH_MAX_ENTRIES": b"32768",
        b"EXECUTION_SESSION_MAX_ENTRIES": b"16384",
        b"EXECUTION_PENDING_PER_AUTH": b"2048",
    }
    data = path.read_bytes()
    lines = data.splitlines(keepends=True)
    for key, value in old.items():
        name = prefix + key
        matching = [line.rstrip(b"\r\n") for line in lines if line.partition(b"=")[0].strip() == name]
        if matching != [name + b"=" + value]:
            return
    key = prefix + b"EXECUTION_PENDING_PER_AUTH="
    path.write_bytes(b"".join(line.replace(key + b"2048", key + b"64")
                               if line.startswith(key) else line for line in lines))
    print("Fixed incompatible legacy RPC pending limit (2048 to 64).")


def install(target, update):
    check(not target.is_symlink(), "Refusing a symbolic link.")
    target = target.resolve()
    check(not (ROOT.is_relative_to(target) or target.is_relative_to(ROOT)), "Use separate directories.")
    check(not (ROOT / ".env").exists(), "Run install/update from a clean unpacked release.")
    check(all((ROOT / x).is_file() for x in PROGRAMS), "Unpack the Linux distribution first.")
    check(target.is_dir() if update else not target.exists(), "Use install for a new path or update for an existing installation.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with lock(target if update else target.parent, True), tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "new"
        if update:
            previous = backup(target).with_suffix(".previous")
            shutil.copytree(target, stage)
            repair_first_release_limits(stage / ".env")
        else:
            stage.mkdir(mode=0o700)
        for rel in PAYLOAD:
            src, dst = ROOT / rel, stage / rel
            if rel == "data/pgcache" and not src.exists():
                continue
            if src.is_dir():
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
        for name in PROGRAMS:
            (stage / name).chmod(0o700)
        stage.chmod(0o700)
        if update:
            offline(target)
            target.rename(previous)
        try:
            stage.rename(target)
        except BaseException:
            if update:
                previous.rename(target)
            raise
        if update:
            print("Previous installation", previous)
        print("Installed", target)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("install", "update"):
        commands.add_parser(name).add_argument("target", type=Path)
    recovery = commands.add_parser("restore")
    recovery.add_argument("archive", type=Path)
    recovery.add_argument("target", type=Path)
    for name in ("start", "stop", "status", "backup"):
        commands.add_parser(name)
    args = parser.parse_args()
    if args.action in ("install", "update"):
        install(args.target, args.action == "update")
    elif args.action == "restore":
        restore(args.archive, args.target)
    elif args.action == "backup":
        with lock(ROOT, True):
            backup(ROOT)
    else:
        os.chdir(ROOT)
        os.environ.setdefault("GOMEMLIMIT", "1152MiB")
        os.environ.setdefault("GOMAXPROCS", "2")
        with lock(ROOT, False) as fd:
            os.set_inheritable(fd, True)
            os.execv("./start.sh", ["./start.sh"] + ([] if args.action == "start" else [args.action]))


if __name__ == "__main__":
    main()
