// Exercise the shared WebK balance, the actual invoice and the resulting
// collectible against a separate recipient in smoke.cjs's disposable DB.
const assert = require('node:assert/strict');
const device = require('./device.cjs');

module.exports = async function checkUpgrade({ browser, readDelivery, db, give, until }) {
  const page = await device(browser, readDelivery, true, true);
  await page.setViewportSize({ width: 390, height: 844 });
  const owner = await until('gift recipient signup', async () => (await db.query(
    'SELECT id FROM users WHERE phone=$1', ['15550004244'])).rows[0]?.id);
  await give(owner);
  const popup = page.locator('.popup:visible').last();
  const balance = popup.locator('.ruigram-stars-balance:visible');
  const checkBalance = async (label, amount) => {
    await until(label, async () => {
      if (await balance.count() !== 1) return false;
      const view = await balance.boundingBox();
      if (!view || view.y < 0 || view.x + view.width > 390) return false;
      return (await balance.locator('.currency-balance-subtitle').innerText()).replace(/\D/g, '') === amount;
    }, 20000);
  };
  await page.getByText('RuiGram', { exact: true }).filter({ visible: true }).first().click();
  await page.getByText(/^View$/i).last().click();
  await checkBalance('gift card balance', '1000');
  await popup.getByText(/^Upgrade$/i).last().click();
  await page.locator('.popup-star-gift-upgrade:visible').waitFor();
  await checkBalance('upgrade balance', '1000');
  assert.doesNotMatch(await popup.innerText(), /@GiftChanges/);
  await popup.locator('button.popup-footer-button').click();
  await checkBalance('balance after upgrade', '600');
  const { rows } = await db.query(
    'SELECT u.slug,b.balance FROM unique_star_gifts u JOIN stars_balances b ON b.user_id=u.owner_peer_id ' +
    "WHERE u.owner_peer_type='user' AND u.owner_peer_id=$1", [owner]);
  assert.deepEqual(rows.map(row => [row.slug, Number(row.balance)]), [['can-2', 600]]);
  console.log('Gift balance 1000 → 600 verified in Web and PostgreSQL, one new collectible');

  await popup.getByText(/^sell$/i).last().click();
  const amount = popup.locator('input.input-field-input:visible');
  await amount.waitFor();
  // WebK pre-fills the floor price when a previous listing exists.
  await amount.fill('');
  await until('seller share', async () => /100\s*%/.test(await popup.innerText()), 8000);
  await amount.fill('250');
  const submit = popup.locator('button.popup-footer-button');
  await until('reject listing below the catalog minimum', async () => {
    return await submit.isDisabled() && (await popup.innerText()).includes('500');
  }, 8000);
  await amount.fill('550');
  await until('seller proceeds', async () => {
    const offer = (await popup.innerText()).replace(/\s+/g, ' ');
    assert.doesNotMatch(offer, /NaN|undefined/);
    return offer.includes('550 Stars') && offer.includes('$5.50');
  }, 10000);
  await popup.getByText(/^list for sale$/i).last().click();
  await until('private fixture listing', async () => {
    const result = await db.query(
      'SELECT currency,amount FROM star_gift_listings WHERE seller_peer_id=$1', [owner]);
    return result.rows.length === 1 && result.rows[0].currency === 'XTR' && Number(result.rows[0].amount) === 550;
  }, 10000);
  const price = popup.locator('.popup-star-gift-info-change-price');
  await price.waitFor();
  const [a, b] = await Promise.all([price.boundingBox(), balance.boundingBox()]);
  assert.ok(a && b && (a.y >= b.y + b.height || a.x + a.width <= b.x), 'listing covers balance');
  console.log('Gift price, seller share and 550 Stars listing verified');
};
