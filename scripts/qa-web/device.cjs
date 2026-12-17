// Test fixture only. This login always targets the disposable local server.
const assert = require('node:assert/strict');
const base = 'http://127.0.0.1:2398';

module.exports = async function device(browser, receiveCode, register = false, recipient = false) {
  const phone = recipient ? '15550004244' : '15550004243';
  const page = await browser.newPage({ viewport: { width: 1250, height: 840 }, locale: 'en-US' });
  page.setDefaultTimeout(75000);
  await page.goto(base, { waitUntil: 'domcontentloaded' });
  await page.getByText(/log in by RuiGram number/i).first().waitFor();
  assert.equal(await page.title(), 'RuiGram Web');
  await page.getByText(/log in by RuiGram number/i).first().click();
  await page.getByText(/virtual number from RuiGram Auth/i).first().waitFor();
  const field = page.locator('[contenteditable=true]').last();
  await field.waitFor();
  await page.waitForTimeout(1000);
  await field.press('Control+a');
  await page.keyboard.type('+' + phone, { delay: 50 });
  await page.getByText(/^next$/i).first().click();
  await page.getByText(/code from RuiGram Auth/i).first().waitFor();
  const code = await receiveCode();
  if (!/^[0-9]{4,8}$/.test(code)) throw new Error('Invalid test delivery');
  await page.locator('input:visible').last().pressSequentially(code, { delay: 120 });
  if (register) {
    await page.getByText(/^start messaging$/i).waitFor();
    await page.locator('[contenteditable=true]').first().fill(recipient ? 'RuiTestBeta' : 'RuiTestAlpha');
    await page.getByText(/^start messaging$/i).click();
  }
  return page;
};
