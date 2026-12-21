const assert = require('node:assert/strict');

// Keep the authenticated origin, but discard the running WebK document.
module.exports = async function checkGiftLinks(page, until) {
  const link = new URL('/#/gift/can-1', page.url());
  const popup = page.locator('.popup:visible');
  await page.goto('about:blank');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(link.href, { waitUntil: 'domcontentloaded' });
  for (const mode of ['fresh page', 'same document']) {
    if (mode === 'same document') {
      await page.evaluate(hash => { location.hash = hash; }, link.hash);
    }
    await until('gift link on ' + mode, async () => {
      if (await popup.count() !== 1) return false;
      const text = await popup.first().innerText();
      return /Energy Can/.test(text) && /Collectible\s*#1\b/.test(text) && /Original Green/.test(text);
    }, 30000);
    assert.equal(await popup.locator('.ruigram-stars-balance:visible').count(), 1);
    // A duplicated dialog would leave another gift on screen after Escape.
    await page.keyboard.press('Escape');
    await until('dismiss single gift on ' + mode, async () =>
      await popup.count() === 0 && new URL(page.url()).hash !== link.hash, 8000);
  }
  console.log('One Energy Can #1 card on direct and repeated WebK navigation');
};
