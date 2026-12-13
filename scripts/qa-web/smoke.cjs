// Test only on a disposable, loopback PostgreSQL instance. The database is
// generated here. The application never opens the supplied control database.
const { chromium } = require('playwright-core');
const { Client } = require('pg');
const { randomBytes, randomInt, randomUUID } = require('node:crypto');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const { setTimeout: delay } = require('node:timers/promises');
const fs = require('node:fs/promises');
const path = require('node:path');
const os = require('node:os');
const assert = require('node:assert/strict');

const root = path.resolve(__dirname, '../..');
const base = 'http://127.0.0.1:2398';
const admin = 'http://127.0.0.1:2526/v1/bots/create';
const code = String(randomInt(100000, 1000000));
const secret = () => randomBytes(32).toString('hex');
const adminKey = secret();
const phone = '15550004243';
let step = 'startup';

async function until(label, action, timeout = 60000) {
  step = label;
  const end = Date.now() + timeout;
  do {
    const value = await action();
    if (value) return value;
    await delay(350);
  } while (Date.now() < end);
  throw new Error('timeout');
}

async function device(browser, register) {
  step = register ? 'initial registration' : 'second device sign-in';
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
  await page.locator('input:visible').last().pressSequentially(code, { delay: 120 });
  if (register) {
    await page.getByText(/^start messaging$/i).waitFor();
    await page.locator('[contenteditable=true]').first().fill('RuiTestAlpha');
    await page.getByText(/^start messaging$/i).click();
  }
  return page;
}

async function openChat(page) {
  await page.getByText('TestEcho', { exact: true }).first().click();
  await page.getByText('RuiGram SDK • verification', { exact: false }).last().waitFor();
  await page.getByText('README.md', { exact: false }).last().waitFor();
}

async function run() {
  const dsn = new URL(process.env.TELESRV_TEST_POSTGRES_DSN);
  assert.equal(dsn.hostname, '127.0.0.1');
  assert.equal(dsn.pathname, '/ruigram_test');
  assert.ok(dsn.protocol === 'postgres:' || dsn.protocol === 'postgresql:');
  const dbName = 'rg_browser_' + randomBytes(8).toString('hex');
  const control = new Client({ connectionString: dsn.href });
  await control.connect();
  const temp = await fs.mkdtemp(path.join(os.tmpdir(), 'ruigram-web-'));
  let browser, backend, db, created = false;
  try {
    await control.query('CREATE DATABASE ' + dbName);
    created = true;
    dsn.pathname = '/' + dbName;
    db = new Client({ connectionString: dsn.href });
    await db.connect();
    await fs.mkdir(path.join(temp, 'data'));
    for (const dir of ['langpack', 'sticker-seed']) {
      await fs.symlink(path.join(root, 'data', dir), path.join(temp, 'data', dir));
    }
    await fs.copyFile(path.join(root, '.env.example'), path.join(temp, '.env'));
    const env = {
      PATH: process.env.PATH, HOME: temp, LANG: 'C.UTF-8', GOMAXPROCS: '2',
      TELESRV_LISTEN: '127.0.0.1:2398', TELESRV_ADMIN_API_ADDR: '127.0.0.1:2526',
      TELESRV_POSTGRES_DSN: dsn.href, TELESRV_POSTGRES_MODE: 'external',
      TELESRV_ADMIN_API_TOKEN: adminKey, TELESRV_ADMIN_UI_PASSWORD: secret(),
      TELESRV_ADMIN_SESSION_KEY: secret(), TELESRV_DEV_AUTH_CODE: code,
      TELESRV_PHONE_CODE_DELIVERY_PROVIDER: 'development',
      TELESRV_TURN_ENABLE: 'false', TELESRV_SFU_ENABLE: 'false',
      TELESRV_LIVESTREAM_RTMP_ADDR: '127.0.0.1:2400', TELESRV_STICKER_SEED_MAX_SETS: '2'
    };
    for (const url of [base, admin, 'http://127.0.0.1:2500']) {
      const probe = await fetch(url, { signal: AbortSignal.timeout(1000) }).catch(() => null);
      if (probe) throw new Error('test port already in use');
    }
    backend = spawn(path.join(root, 'bin/owpengram-server'), [], { cwd: temp, env, stdio: 'ignore' });
    await once(backend, 'spawn');
    await until('server initialization', async () => {
      if (backend.exitCode !== null) throw new Error('server exited');
      const info = await fetch(base + '/owpengram/server-info').catch(() => null);
      if (!info?.ok) return false;
      const identity = await info.json();
      assert.equal(identity.name, 'RuiGram');
      assert.equal(identity.has_icon, true);
      const icon = await fetch(base + '/owpengram/server-icon');
      assert.equal(icon.headers.get('content-type'), 'image/png');
      assert.deepEqual(Buffer.from(await icon.arrayBuffer()),
        await fs.readFile(path.join(root, 'internal/branding/ruigram.png')));
      return true;
    }, 300000);
    step = 'web cache validation';
    const home = await fetch(base);
    const tag = home.headers.get('etag');
    assert.ok(tag);
    assert.ok((await home.text()).includes('RuiGram Web'));
    assert.equal((await fetch(base, { headers: { 'If-None-Match': tag } })).status, 304);
    browser = await chromium.launch({ executablePath: process.env.CHROME_BIN || '/usr/bin/chromium',
      headless: true, args: ['--disable-dev-shm-usage'] });
    const first = await device(browser, true);
    const owner = await until('signup and Stars grant', async () => {
      const { rows } = await db.query(
        'SELECT u.id,b.balance FROM users u JOIN stars_balances b ON b.user_id=u.id WHERE u.phone=$1', [phone]);
      if (!rows.length) return false;
      assert.equal(Number(rows[0].balance), 1000);
      return Number(rows[0].id);
    });
    console.log('Registered first Web client with 1000 Stars');
    step = 'authenticated bot creation';
    assert.equal((await fetch(admin, { method: 'POST' })).status, 401);
    const response = await fetch(admin, { method: 'POST', headers: {
      Authorization: 'Bearer ' + adminKey, 'Content-Type': 'application/json'
    }, body: JSON.stringify({ command_id: randomUUID(), actor: 'browser-test', reason: 'smoke test',
      owner_user_id: owner, name: 'TestEcho', username: 'ruigramecho_bot' }) });
    assert.ok(response.ok);
    const { rows: [record] } = await db.query(
      'SELECT bot_user_id,token_secret FROM bots WHERE owner_user_id=$1', [owner]);
    const { Bot } = await import('../../sdk/javascript/ruigram.mjs');
    const bot = new Bot(record.bot_user_id + ':' + record.token_secret, 'http://127.0.0.1:2500');
    assert.equal((await bot.call('getMe')).username, 'ruigramecho_bot');
    step = 'Mini App menu persistence';
    const menu = { type: 'web_app', text: 'My profile', web_app: { url: 'https://mini.example.org/' } };
    assert.equal(await bot.call('setChatMenuButton', { menu_button: menu }), true);
    assert.deepEqual(await bot.call('getChatMenuButton'), menu);
    step = 'text, inline keyboard and file';
    await bot.sendMessage(owner, 'RuiGram SDK • verification');
    await bot.sendDocument(owner, path.join(root, 'sdk/README.md'));
    await openChat(first);
    step = 'start bot from first device';
    const start = first.locator('[contenteditable=true]:visible').last();
    await start.click();
    await first.keyboard.type('/start');
    await first.keyboard.press('Enter');
    const started = await until(step, async () => (await bot.call('getUpdates', { timeout: 1 }))
      .find(u => u.message?.text === '/start'));
    step = 'callback round trip';
    await bot.sendMessage(owner, 'Callback check', {
      reply_markup: { inline_keyboard: [[{ text: 'OK', callback_data: 'confirmed' }]] }
    });
    await first.getByText('OK', { exact: true }).last().click();
    const callback = await until(step, async () => (await bot.call('getUpdates', { offset: started.update_id + 1, timeout: 1 }))
      .find(u => u.callback_query?.data === 'confirmed'));
    await bot.call('answerCallbackQuery', { callback_query_id: callback.callback_query.id, text: 'OK' });
    const second = await device(browser, false);
    await openChat(second);
    step = 'cross-device sync';
    const message = 'Synced ' + randomUUID().slice(-9);
    const composer = second.locator('[contenteditable=true]:visible').last();
    await composer.click();
    await second.keyboard.type(message);
    await second.keyboard.press('Enter');
    await first.getByText(message, { exact: false }).last().waitFor();
    await until('polling', async () => (await bot.call('getUpdates', {
      offset: callback.update_id + 1, timeout: 1
    })).some(u => u.message?.text === message));
    step = 'session and balance consistency';
    const { rows: [row] } = await db.query(
      'SELECT balance, (SELECT count(*) FROM authorizations WHERE user_id=$1) AS sessions FROM stars_balances WHERE user_id=$1', [owner]);
    assert.equal(Number(row.sessions), 2);
    assert.equal(Number(row.balance), 1000);
    console.log('Two devices, one grant, document, callback, polling and sync OK');
    step = 'authorized gift pack import and collectible grant';
    await require('./gifts.cjs')(db, owner, adminKey);
  } finally {
    await browser?.close();
    if (backend?.pid && backend.exitCode === null && !backend.signalCode) {
      const done = once(backend, 'exit');
      backend.kill('SIGTERM');
      const timer = setTimeout(() => backend.kill('SIGKILL'), 15000);
      await done;
      clearTimeout(timer);
    }
    await db?.end();
    if (created) await control.query('DROP DATABASE ' + dbName);
    await control.end();
    await fs.rm(temp, { recursive: true, force: true });
  }
}

run().catch(error => {
  // Avoid exposing request URLs, connection strings or login codes in CI.
  console.error('Browser check failed during ' + step + ' (' + error.name + ')');
  process.exitCode = 1;
});
