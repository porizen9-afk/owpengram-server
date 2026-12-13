from ruigram import Bot

bot = Bot()
for update in bot.updates():
    message = update.get("message", {})
    if message.get("text"):
        bot.send_message(message["chat"]["id"], message["text"],
                         reply_markup={"inline_keyboard": [[{"text": "OK", "callback_data": "ok"}]]})
    if query := update.get("callback_query"):
        bot.call("answerCallbackQuery", callback_query_id=query["id"], text="OK")
