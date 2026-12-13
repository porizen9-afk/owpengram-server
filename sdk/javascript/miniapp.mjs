// A read-only identity card for a RuiGram Mini App. Terminate TLS at a
// reverse proxy, disable request logging for this path and keep the SDK local.
import { createServer } from 'node:http';
import { pathToFileURL } from 'node:url';
import { Bot } from './ruigram.mjs';

const escapeText = text => String(text).replaceAll('&', '&amp;')
  .replaceAll('<', '&lt;').replaceAll('>', '&gt;');

export function miniApp(bot = new Bot()) {
  return createServer((request, response) => {
    response.setHeader('Cache-Control', 'no-store');
    response.setHeader('Referrer-Policy', 'no-referrer');
    response.setHeader('X-Content-Type-Options', 'nosniff');
    response.setHeader('Content-Security-Policy',
      "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'");
    if (request.method !== 'GET') return response.writeHead(405, { Allow: 'GET' }).end();
    let user;
    try {
      const url = new URL(request.url, 'http://localhost');
      if (url.pathname !== '/') return response.writeHead(404).end();
      const values = url.searchParams.getAll('tgWebAppData');
      if (values.length === 1) user = bot.verifyInitData(values[0]).user;
    } catch {
      // Do not log request URLs, signed values or the token.
    }
    if (!user) {
      response.writeHead(401, { 'Content-Type': 'text/plain; charset=utf-8' });
      return response.end('Откройте приложение заново из меню бота RuiGram.');
    }
    response.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    response.end(`<!doctype html><html lang="ru"><meta charset="utf-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>Мой профиль RuiGram</title>
      <style>
        :root{color-scheme:light dark}body{margin:0;display:grid;place-items:center;
        min-height:100svh;font:16px/1.5 system-ui,sans-serif}
        main{padding:1.75rem;width:min(78vw,22rem);border-radius:1.4rem;
        background:linear-gradient(135deg,#087e95,#393cbe);color:white;overflow-wrap:anywhere}
        h1{line-height:1.18;margin:1.6rem 0 .45rem;font-size:1.8rem}
        p{margin:0;font-variant-numeric:tabular-nums}
      </style><main><strong>RuiGram</strong>
      <h1 dir="auto">${escapeText(user.first_name)}</h1>
      <p>Мой ID · ${user.id}</p></main></html>`);
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  miniApp().listen(3040, '127.0.0.1');
}
