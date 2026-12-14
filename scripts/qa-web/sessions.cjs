// Exercise revocation on the two synthetic browser sessions in smoke.cjs.
const { randomUUID } = require('node:crypto');
const assert = require('node:assert/strict');

module.exports = async function checkSessions(db, owner, adminKey, first, second, bot) {
  const url = 'http://127.0.0.1:2526/v1/accounts/revoke-sessions';
  const sessions = async () => (await db.query(
    'SELECT hash FROM authorizations WHERE user_id=$1 ORDER BY created_at', [owner]
  )).rows.map(r => String(r.hash));
  const before = await sessions();
  assert.equal(before.length, 2);
  assert.match(before[1], /^-?[1-9][0-9]{0,18}$/);
  const revoke = async (authorized, dry_run) => {
    const headers = { 'Content-Type': 'application/json' };
    if (authorized) headers.Authorization = 'Bearer ' + adminKey;
    // Keep the entire signed int64 in the request, without Number rounding.
    const body = JSON.stringify({ command_id: randomUUID(), actor: 'browser-test',
      reason: 'single session revocation', user_id: owner, dry_run,
      hash: JSON.rawJSON(before[1]) });
    const res = await fetch(url, { method: 'POST', headers, body, redirect: 'error',
      signal: AbortSignal.timeout(15000) });
    assert.equal(res.status, authorized ? 200 : 401);
    if (authorized) return (await res.json()).details;
  };
  await revoke(false, false);
  assert.deepEqual(await sessions(), before);
  assert.equal((await revoke(true, true)).target_count, 1);
  assert.deepEqual(await sessions(), before);
  assert.equal((await revoke(true, false)).revoked_count, 1);
  assert.deepEqual(await sessions(), [before[0]]);
  await second.reload({ waitUntil: 'domcontentloaded' });
  await second.getByText(/log in by RuiGram number/i).first().waitFor();
  const marker = 'Surviving session ' + randomUUID().slice(-9);
  await bot.sendMessage(owner, marker);
  await first.getByText(marker, { exact: false }).last().waitFor();
  assert.deepEqual(await sessions(), [before[0]]);
  console.log('Revoked browser returned to sign-in and the retained one received a new message');
};
