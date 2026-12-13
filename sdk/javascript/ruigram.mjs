// Server-side Node.js 22+. Do not bundle bot credentials in a browser app.
import { readFile, stat } from 'node:fs/promises';
import { createHmac, timingSafeEqual } from 'node:crypto';
import { basename } from 'node:path';

export class BotError extends Error {
  constructor(status) {
    super('RuiGram Bot API HTTP ' + status);
    this.status = status;
  }
}

export class Bot {
  #base;
  #appKey;
  constructor(token = process.env.RUIGRAM_BOT_TOKEN, endpoint = process.env.RUIGRAM_BOT_API || 'http://127.0.0.1:2500') {
    if (!/^[1-9][0-9]*:[A-Za-z0-9_-]+$/.test(token || '')) throw new TypeError('Invalid RUIGRAM_BOT_TOKEN');
    const url = new URL(endpoint);
    const local = ['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname);
    if (url.username || url.password || url.search || url.hash ||
        !(url.protocol === 'https:' || (local && url.protocol === 'http:'))) {
      throw new TypeError('Use HTTPS or a loopback Bot API');
    }
    this.#base = url.origin + url.pathname.replace(/\/+$/, '') + '/bot' + token + '/';
    this.#appKey = createHmac('sha256', 'WebAppData').update(token).digest();
  }

  // Server-side only. Preserve the decimal query_id string across JS runtimes.
  verifyInitData(raw) {
    const invalid = new TypeError('Invalid or expired RuiGram Mini App data');
    try {
      if (typeof raw !== 'string' || !raw.length || raw.length > 16384 || /[^\x00-\x7f]/.test(raw)) throw invalid;
      const fields = new Map();
      const decode = value => decodeURIComponent(value.replaceAll('+', ' '));
      for (const pair of raw.split('&')) {
        const index = pair.indexOf('=');
        if (index < 1 || fields.size >= 16) throw invalid;
        const key = decode(pair.slice(0, index)), value = decode(pair.slice(index + 1));
        if (!/^[a-z_]+$/.test(key) || fields.has(key) || /[\r\n]/.test(value)) throw invalid;
        fields.set(key, value);
      }
      const signature = fields.get('hash');
      if (!/^[0-9a-f]{64}$/.test(signature || '')) throw invalid;
      fields.delete('hash');
      const check = [...fields.keys()].sort().map(key => key + '=' + fields.get(key)).join('\n');
      const digest = createHmac('sha256', this.#appKey).update(check).digest();
      if (!timingSafeEqual(digest, Buffer.from(signature, 'hex'))) throw invalid;
      const issued = Number(fields.get('auth_date'));
      const age = Math.floor(Date.now() / 1000) - issued;
      if (!Number.isSafeInteger(issued) || age < -30 || age > 300 ||
          !/^-?[1-9][0-9]{0,18}$/.test(fields.get('query_id') || '')) throw invalid;
      const user = JSON.parse(fields.get('user'));
      if (!Number.isSafeInteger(user?.id) || user.id <= 0) throw invalid;
      return { ...Object.fromEntries(fields), user, auth_date: issued };
    } catch {
      throw invalid;
    }
  }

  async call(method, params = {}, signal) {
    if (!/^[a-zA-Z]+$/.test(method)) throw new TypeError('Invalid API method');
    const multipart = params instanceof FormData;
    const timeout = AbortSignal.timeout(65000);
    try {
      const response = await fetch(this.#base + method, {
        method: 'POST', redirect: 'error',
        signal: signal ? AbortSignal.any([timeout, signal]) : timeout,
        headers: multipart ? {} : { 'Content-Type': 'application/json' },
        body: multipart ? params : JSON.stringify(params)
      });
      if (!response.ok) {
        await response.body?.cancel();
        throw new BotError(response.status);
      }
      const data = await response.json();
      if (!data.ok) throw new BotError(data.error_code || response.status);
      return data.result;
    } catch (error) {
      if (error instanceof BotError) throw error;
      throw new BotError(0);
    }
  }

  sendMessage(chatId, text, options = {}) {
    return this.call('sendMessage', { ...options, chat_id: chatId, text });
  }

  async sendDocument(chatId, file, caption = '') {
    if ((await stat(file)).size > 25 * 1024 * 1024) throw new RangeError('File exceeds 25 MiB');
    const form = new FormData();
    form.set('chat_id', String(chatId));
    form.set('caption', caption);
    form.set('document', new Blob([await readFile(file)]), basename(file));
    return this.call('sendDocument', form);
  }

  async *updates({ offset = 0, timeout = 30, signal } = {}) {
    while (!signal?.aborted) {
      const batch = await this.call('getUpdates', { offset, timeout }, signal);
      for (const update of batch) {
        yield update;
        offset = update.update_id + 1;
      }
    }
  }
}
