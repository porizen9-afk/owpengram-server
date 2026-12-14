// Runs after Android registration, with the same disposable local fixture.
const { chromium } = require('playwright-core');
const { randomUUID } = require('node:crypto');
const { readFile } = require('node:fs/promises');
const { execFile } = require('node:child_process');
const { promisify } = require('node:util');
const path = require('node:path');
const assert = require('node:assert/strict');
const device = require('./device.cjs');

let stage = 'Web login';
async function sync() {
  const code = await readFile(path.join(process.env.RUNNER_TEMP, 'fixture-code'), 'utf8');
  assert.match(code, /^\d{6}$/);
  const browser = await chromium.launch({ executablePath: process.env.CHROME_BIN,
    headless: true, args: ['--disable-dev-shm-usage'] });
  try {
    const page = await device(browser, () => code);
    stage = 'Android history';
    await page.getByText('MobileEcho', { exact: true }).first().click();
    await page.getByText(/MobileReply[0-9a-f]{8}/).last().waitFor();
    await page.getByText('Reply received', { exact: false }).last().waitFor();
    stage = 'Web to Android';
    const id = randomUUID().slice(0, 8);
    const composer = page.locator('[contenteditable=true]:visible').last();
    await composer.click();
    await page.keyboard.type('FromWeb' + id);
    await page.keyboard.press('Enter');
    // Keep the browser open to observe the answer on this same connection.
    await promisify(execFile)('python3', [path.join(__dirname, '../qa-android/sync.py'), id],
      { timeout: 125000 });
    stage = 'Android to Web';
    await page.getByText('FromAndroid' + id, { exact: false }).last().waitFor();
    console.log('Android history and live two-way Web synchronization verified');
  } finally {
    await browser.close();
  }
}

sync().catch(error => {
  // Avoid leaking request URLs, connection strings or sign-in codes in CI.
  console.error('Cross-device check failed during ' + stage + ' (' + error.name + ')');
  process.exitCode = 1;
});
