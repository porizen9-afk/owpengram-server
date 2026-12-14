// Server-side Node.js 22+. Do not bundle bot credentials in a browser app.
import { openAsBlob } from 'node:fs';
import { stat } from 'node:fs/promises';
import { createHmac, timingSafeEqual } from 'node:crypto';
import { basename, extname } from 'node:path';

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

  async #upload(method, field, chatId, file, options) {
    if (typeof options === 'string') options = { caption: options };
    const info = await stat(file);
    if (!info.isFile()) throw new TypeError('Expected a regular file');
    if (info.size > 25 * 1024 * 1024) throw new RangeError('File exceeds 25 MiB');
    const mime = {
      '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp',
      '.gif': 'image/gif', '.mp4': 'video/mp4', '.webm': 'video/webm', '.mp3': 'audio/mpeg',
      '.ogg': 'audio/ogg', '.opus': 'audio/ogg', '.m4a': 'audio/mp4', '.pdf': 'application/pdf'
    }[extname(file).toLowerCase()] || 'application/octet-stream';
    const form = new FormData();
    for (const [key, value] of Object.entries(options)) {
      if (!/^[a-z_]+$/.test(key) || key === field || key === 'chat_id') {
        throw new TypeError('Invalid upload field');
      }
      if (value != null) form.set(key, typeof value === 'string' ? value : JSON.stringify(value));
    }
    form.set('chat_id', String(chatId));
    const blob = await openAsBlob(file, { type: mime });
    if (blob.size > 25 * 1024 * 1024) throw new RangeError('File exceeds 25 MiB');
    form.set(field, blob, basename(file));
    return this.call(method, form);
  }

  sendDocument(chatId, file, options = {}) {
    return this.#upload('sendDocument', 'document', chatId, file, options);
  }

  sendPhoto(chatId, file, options = {}) {
    return this.#upload('sendPhoto', 'photo', chatId, file, options);
  }

  sendAudio(chatId, file, options = {}) {
    return this.#upload('sendAudio', 'audio', chatId, file, options);
  }

  sendVoice(chatId, file, options = {}) {
    return this.#upload('sendVoice', 'voice', chatId, file, options);
  }

  sendVideo(chatId, file, options = {}) {
    return this.#upload('sendVideo', 'video', chatId, file, options);
  }

  sendVideoNote(chatId, file, options = {}) {
    return this.#upload('sendVideoNote', 'video_note', chatId, file, options);
  }

  sendSticker(chatId, file, options = {}) {
    return this.#upload('sendSticker', 'sticker', chatId, file, options);
  }

  sendAnimation(chatId, file, options = {}) {
    return this.#upload('sendAnimation', 'animation', chatId, file, options);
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
