// Server-side Node.js 22+. Do not bundle bot credentials in a browser app.
import { readFile, stat } from 'node:fs/promises';
import { basename } from 'node:path';

export class BotError extends Error {
  constructor(status) {
    super('RuiGram Bot API HTTP ' + status);
    this.status = status;
  }
}

export class Bot {
  #base;
  constructor(token = process.env.RUIGRAM_BOT_TOKEN, endpoint = process.env.RUIGRAM_BOT_API || 'http://127.0.0.1:2500') {
    if (!/^[1-9][0-9]*:[A-Za-z0-9_-]+$/.test(token || '')) throw new TypeError('Invalid RUIGRAM_BOT_TOKEN');
    const url = new URL(endpoint);
    const local = ['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname);
    if (url.username || url.password || url.search || url.hash ||
        !(url.protocol === 'https:' || (local && url.protocol === 'http:'))) {
      throw new TypeError('Use HTTPS or a loopback Bot API');
    }
    this.#base = url.origin + url.pathname.replace(/\/+$/, '') + '/bot' + token + '/';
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
