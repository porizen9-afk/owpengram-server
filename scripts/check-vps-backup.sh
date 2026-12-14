#!/usr/bin/env bash
# Use only the temporary, stopped CI installation created from the VPS archive.
# Create the isolated cluster in a new directory, without a TCP listener.
set -euo pipefail
umask 077
stage="$1"
pg="$2"
root="$stage/ruigram"
pgdata="$root/data/postgres/data"
test ! -e "$pgdata"
test ! -e "$root/data/ruigram-auth"
test ! -e "$stage/recovered"
mkdir -p "$stage/socket" "$(dirname "$pgdata")"
export LD_LIBRARY_PATH="$pg/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
"$pg/bin/initdb" -D "$pgdata" --auth-local=trust --auth-host=reject --locale=C --encoding=UTF8 > "$stage/initdb.log"
start_fixture() {
  "$pg/bin/pg_ctl" -D "$pgdata" -l "$stage/pg-test.log" -o "-h '' -p 15439 -k $stage/socket" -w start
  trap 'stop_fixture' EXIT
}
stop_fixture() {
  "$pg/bin/pg_ctl" -D "$pgdata" -m fast -w stop
  trap - EXIT
}
query_fixture() {
  NODE_PATH="$PWD/scripts/qa-web/node_modules" node - "$stage/socket" "$1" <<'JS'
const { Client } = require('pg');
const assert = require('node:assert/strict');
async function run() {
  const client = new Client({ host: process.argv[2], port: 15439, database: 'postgres' });
  await client.connect();
  try {
    if (process.argv[3] === 'create') {
      await client.query('CREATE TABLE backup_test (id int PRIMARY KEY, balance int)');
      await client.query('INSERT INTO backup_test VALUES(73452,1000)');
    }
    const { rows } = await client.query('SELECT id,balance FROM backup_test');
    assert.deepEqual(rows, [{ id: 73452, balance: 1000 }]);
  } finally { await client.end(); }
}
run().catch(() => { console.error('Restoration check failed'); process.exitCode = 1; });
JS
}
start_fixture
query_fixture create
if python3 "$root/ruigram-vps.py" backup; then
  echo 'Online backup should have been rejected'
  exit 1
fi
stop_fixture
(cd "$root" && python3 tools/ruigram_auth_bot.py --reserve 73452 15550004243)
python3 "$root/ruigram-vps.py" backup
python3 "$root/ruigram-vps.py" restore "$stage"/ruigram-*.tar.gz "$stage/recovered"
cmp "$root/.env" "$stage/recovered/.env"
cmp "$root/bin/owpengram-server" "$stage/recovered/bin/owpengram-server"
test "$(stat -c %a "$stage/recovered/.env")" = 600
(cd "$stage/recovered" && python3 -B - <<'PY'
from tools.ruigram_auth_bot import Registry
assert Registry("data/ruigram-auth/accounts.sqlite3").recipient("15550004243") == 73452
PY
)
pgdata="$stage/recovered/data/postgres/data"
start_fixture
query_fixture restored
stop_fixture
echo 'PostgreSQL table, RuiGram Auth assignment, server binary and private configuration restored'
