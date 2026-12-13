# RuiGram Bot API

В своём RuiGram откройте **@RuiFather**, отправьте `/newbot`, задайте имя и уникальный username с окончанием `bot`. Команды `/mybots`, `/token`, `/revoke`, `/setcommands`, `/setinline`, `/setprivacy` и `/deletebot` управляют вашими ботами. Удаление подтверждается точной фразой за пять минут. После ротации обновите секрет на сервере приложения.

SDK работают на сервере без сторонних пакетов. Токен этого бота отличается от токена Telegram-бота, доставляющего коды входа. Укажите его через переменную окружения процесса. Клиент Mini App не должен получать токен. Прокси должен исключать из логов URL с токеном.

В Bash запустите **один** пример. Затем напишите своему боту и нажмите кнопку OK.

```bash
read -rs -p 'RuiGram bot token ' RUIGRAM_BOT_TOKEN
export RUIGRAM_BOT_TOKEN
export RUIGRAM_BOT_API=http://127.0.0.1:2500
python3 sdk/python/echo.py   # Python 3.10+
# Либо node sdk/javascript/echo.mjs  (Node.js 22+)
```

По умолчанию используется локальный шлюз. Для другого хоста задайте HTTPS URL без /bot и без токена. HTTP POST идёт на `/bot<TOKEN>/<method>`. Для JSON передавайте объект параметров. Успех возвращает `{"ok":true,"result":...}`. Ошибки содержат `error_code` и `description`. SDK скрывают путь и возвращают BotError со статусом (0 при сбое транспорта). Повторяйте запросы осознанно, особенно операции записи.

| Задача | Метод и параметры |
|---|---|
| Профиль и команды | getMe, setMyCommands с массивом commands, getMyCommands, deleteMyCommands |
| События | getUpdates с offset, limit до 100, timeout до 50 секунд |
| Сообщение | sendMessage с chat_id, text и необязательной reply_markup |
| Медиа | sendPhoto, sendDocument, sendVoice, sendVideo, sendVideoNote, sendSticker, sendAudio, sendAnimation. Поле с файлом — photo, document, voice, video, video_note, sticker, audio или animation. Лимит загрузки 25 МиБ |
| Кнопки | inline_keyboard с callback_data или url, ответ через answerCallbackQuery с callback_query_id |
| Mini App | setChatMenuButton с menu_button типа web_app, getChatMenuButton, answerWebAppQuery, savePreparedInlineMessage |
| Входящие запросы | setWebhook с HTTPS url и secret_token, getWebhookInfo, deleteWebhook |

```python
from ruigram import Bot
bot = Bot()
me = bot.call("getMe")
bot.call("setMyCommands", commands=[{"command": "start", "description": "Начать"}])
# chat_id берётся из полученного сообщения
bot.send_document(chat_id, "guide.pdf", caption="Инструкция")
bot.call("sendPhoto", chat_id=chat_id, upload=("photo", "photo.jpg"))
```

```js
import { Bot } from './ruigram.mjs';
const bot = new Bot();
const me = await bot.call('getMe');
await bot.sendDocument(chatId, 'guide.pdf', 'Инструкция');
await bot.call('setChatMenuButton', {
  menu_button: { type: 'web_app', text: 'Открыть', web_app: { url: 'https://app.example.org/' } }
});
```

Для webhook остановите polling. Принимайте POST только после сравнения заголовка `X-Telegram-Bot-Api-Secret-Token` с вашим отдельным секретом за постоянное время. Сохраняйте обработанные update_id, возвращайте 2xx после успешного приёма. Перед переходом к polling вызовите deleteWebhook. Допускается один активный poller на бота. Оба итератора запрашивают следующий пакет с offset последнего обработанного события плюс один. Для восстановления после сбоя сохраните следующий offset в своём хранилище. Для polling и webhook обработчик должен выдерживать повтор события.

Шлюз реализует подмножество методов. Платёжные запросы answerShippingQuery и answerPreCheckoutQuery возвращают 501. Поддержку конкретного типа клавиатуры и Mini App проверяйте на целевой версии клиента.
