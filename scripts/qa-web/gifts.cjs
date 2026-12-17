// Run only against the temporary database created by smoke.cjs. Use the
// licensed packs in the distribution and select all three attributes by ID.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { randomUUID } = require('node:crypto');

module.exports = async function checkGifts(db, owner, adminKey) {
  const base = 'http://127.0.0.1:2526/v1/';
  const meta = () => ({ command_id: randomUUID(), actor: 'browser-test', reason: 'pack verification' });
  async function request(route, data) {
    const headers = { Authorization: 'Bearer ' + adminKey };
    let body;
    if (data instanceof FormData) {
      body = data;
    } else if (data) {
      body = JSON.stringify(data);
      headers['Content-Type'] = 'application/json';
    }
    const response = await fetch(base + route, {
      method: data ? 'POST' : 'GET', body, headers, redirect: 'error',
      signal: AbortSignal.timeout(30000)
    });
    if (!response.ok) throw new Error('Gift API ' + route + ' returned ' + response.status);
    return response.json();
  }

  assert.equal((await fetch(base + 'gift-packs')).status, 401);
  const items = [];
  for (const [pack, count] of [['energy-pack', 1], ['grind-pack', 12]]) {
    const form = new FormData();
    const file = pack + '.zip';
    form.set('metadata', JSON.stringify(meta()));
    form.set('file', new Blob([await fs.readFile(path.join(__dirname, '../../gift-packs', file))]), file);
    const upload = await request('gift-packs/upload', form);
    assert.equal(upload.details.pack_id, pack);
    for (const status of ['would_create', 'created', 'skipped']) {
      const result = await request('gift-packs/import', {
        ...meta(), pack_id: pack, dry_run: status === 'would_create'
      });
      const gifts = result.details.gifts;
      assert.equal(gifts.length, count);
      assert.ok(gifts.every(item => item.status === status));
      if (status === 'created') items.push(...gifts);
    }
  }

  const counts = { models: 0, patterns: 0, backdrops: 0 };
  let chosen;
  // These three are base-only gifts in the original Grind Pack.
  const standard = new Set(['Morning Coffee', 'Birthday Cake', 'Gift Box']);
  for (const { gift_id, title } of items) {
    assert.ok(Number.isSafeInteger(gift_id));
    const route = 'star-gift-catalog/' + gift_id;
    const animation = await request(route + '/animation');
    assert.ok(animation.layers.length > 0);
    const preview = await request(route + '/collectibles');
    if (standard.delete(title)) {
      assert.equal(preview.found, false);
      continue;
    }
    assert.equal(preview.found, true);
    for (const key of Object.keys(counts)) counts[key] += preview[key].length;
    if (title === 'Energy Can' && preview.models.length && preview.patterns.length && preview.backdrops.length) {
      chosen = preview;
    }
  }
  assert.equal(standard.size, 0);
  assert.deepEqual(counts, { models: 106, patterns: 38, backdrops: 53 });
  const grant = {
    ...meta(), user_id: String(owner), gift_id: chosen.gift_id, upgrade: true,
    model_attribute_id: chosen.models[0].id, pattern_attribute_id: chosen.patterns[0].id,
    backdrop_attribute_id: chosen.backdrops[0].id
  };
  const route = 'star-gift-catalog/give';
  assert.equal((await fetch(base + route, { method: 'POST' })).status, 401);
  const instances = async () => (await db.query(
    'SELECT num,slug,model_attribute_id,pattern_attribute_id,backdrop_attribute_id ' +
    'FROM unique_star_gifts WHERE owner_peer_id=$1 AND gift_id=$2', [owner, grant.gift_id])).rows;
  await request(route, { ...grant, command_id: randomUUID(), dry_run: true });
  assert.equal((await instances()).length, 0);
  assert.equal((await request(route, grant)).status, 'completed');
  assert.equal((await request(route, grant)).already_executed, true);
  const rows = await instances();
  assert.equal(rows.length, 1);
  assert.ok(rows[0].num > 0 && rows[0].slug.length > 0);
  for (const key of ['model_attribute_id', 'pattern_attribute_id', 'backdrop_attribute_id']) {
    assert.equal(rows[0][key], grant[key]);
  }
  const standardGrant = {
    ...meta(), user_id: String(owner), gift_id: String(items.find(i => i.title === 'Morning Coffee').gift_id),
    message: 'A test delivery from RuiGram'
  };
  assert.equal((await request(route, standardGrant)).status, 'completed');
  assert.equal((await request(route, standardGrant)).already_executed, true);
  const standardRows = (await db.query(
    "SELECT msg_id,message,convert_stars,paid_stars FROM peer_star_gifts WHERE owner_peer_type='user' " +
    'AND owner_peer_id=$1 AND gift_id=$2 AND unique_gift_id IS NULL', [owner, standardGrant.gift_id])).rows;
  assert.equal(standardRows.length, 1);
  assert.ok(standardRows[0].msg_id > 0);
  assert.equal(standardRows[0].message, standardGrant.message);
  assert.equal(Number(standardRows[0].convert_stars), 0);
  assert.equal(Number(standardRows[0].paid_stars), 0);
  assert.equal(Number((await db.query('SELECT balance FROM stars_balances WHERE user_id=$1', [owner])).rows[0].balance), 1000);
  console.log('13 gift animations, collectible attributes and one standard and one collectible admin grant verified');
  return async userID => {
    const gift = { ...meta(), user_id: String(userID), gift_id: String(grant.gift_id) };
    assert.equal((await request(route, gift)).status, 'completed');
  };
};
