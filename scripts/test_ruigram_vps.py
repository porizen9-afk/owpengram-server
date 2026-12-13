import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import unittest


class MaintenanceTest(unittest.TestCase):
    def test_install_backup_and_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'release'
            dst = Path(tmp) / 'installed'
            for name in ['bin', 'data/langpack', 'data/sticker-seed', 'deploy', 'docs', 'sdk', 'gift-packs', 'tools']:
                (src / name).mkdir(parents=True)
            for name in ['LICENSE', 'README.md', '.env.example', 'bin/owpengram-server',
                         'bin/owpengram-admin-panel', 'owpengram-ctl', 'tools/ruigram_auth_bot.py']:
                (src / name).write_text('v1')
            (src / 'start.sh').write_text('#!/bin/sh\necho "$GOMEMLIMIT/$GOMAXPROCS"\n')
            shutil.copyfile(Path(__file__).with_name('ruigram-vps.py'), src / 'ruigram-vps.py')

            def call(root, *args, fail=False):
                proc = subprocess.run([sys.executable, root / 'ruigram-vps.py', *args], env={'PATH': os.environ['PATH']},
                                      text=True, capture_output=True, timeout=15)
                self.assertEqual(proc.returncode == 0, not fail, proc.stderr)
                return proc.stdout
            call(src, 'install', dst)
            self.assertIn('1152MiB/2', call(dst, 'start'))
            call(src, 'install', dst, fail=True)
            env = dst / '.env'
            env.write_text('TELESRV_POSTGRES_MODE=external')
            call(dst, 'backup', fail=True)
            env.write_text('TELESRV_POSTGRES_MODE=embedded')
            (dst / 'data/postgres').mkdir()
            (dst / 'data/postgres/PG_VERSION').write_text('17')
            marker = dst / 'data/postgres/postmaster.pid'
            marker.touch()
            call(src, 'update', dst, fail=True)
            marker.unlink()
            call(dst, 'backup')
            archive = next(dst.parent.glob('*.tar.gz'))
            self.assertEqual(stat.S_IMODE(archive.stat().st_mode), 0o600)
            with tarfile.open(archive) as f:
                self.assertEqual(f.extractfile('installed/.env').read(), env.read_bytes())
                self.assertEqual(f.extractfile('installed/data/postgres/PG_VERSION').read(), b'17')
            (src / 'bin/owpengram-server').write_text('v2')
            call(src, 'update', dst)
            self.assertEqual((dst / 'bin/owpengram-server').read_text(), 'v2')
            self.assertEqual(env.read_text(), 'TELESRV_POSTGRES_MODE=embedded')
            self.assertEqual((dst / 'data/postgres/PG_VERSION').read_text(), '17')
            previous = next(dst.parent.glob('*.previous'))
            self.assertEqual((previous / 'bin/owpengram-server').read_text(), 'v1')

            prefix = b'TELESRV_MTPROTO_RPC_'
            original = b'# LOCAL\r\n' + b''.join(prefix + item + b'\r\n' for item in [
                b'GLOBAL_MAX_TASKS=512', b'EXECUTION_MAX_ENTRIES=262144',
                b'EXECUTION_AUTH_MAX_ENTRIES=32768', b'EXECUTION_SESSION_MAX_ENTRIES=16384',
                b'EXECUTION_PENDING_PER_AUTH=2048'])
            custom = original.replace(b'TASKS=512', b'TASKS=4096')
            env.write_bytes(custom)
            call(src, 'update', dst)
            self.assertEqual(env.read_bytes(), custom)
            env.write_bytes(original)
            call(src, 'update', dst)
            self.assertEqual(env.read_bytes(), original.replace(b'PENDING_PER_AUTH=2048', b'PENDING_PER_AUTH=64'))
            self.assertTrue(any((p / '.env').read_bytes() == original for p in dst.parent.glob('*.previous')))
