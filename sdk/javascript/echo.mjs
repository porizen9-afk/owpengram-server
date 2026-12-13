import { Bot } from './ruigram.mjs';
const bot = new Bot();
for await (const { message, callback_query } of bot.updates()) {
  if (message?.text) {
    await bot.sendMessage(message.chat.id, message.text, {
      reply_markup: { inline_keyboard: [[{ text: 'OK', callback_data: 'ok' }]] }
    });
  }
  if (callback_query) await bot.call('answerCallbackQuery', { callback_query_id: callback_query.id, text: 'OK' });
}
