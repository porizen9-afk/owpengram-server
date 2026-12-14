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
bot.send_photo(chat_id, "photo.jpg", caption="Обложка")
```

```js
import { Bot } from './ruigram.mjs';
const bot = new Bot();
const me = await bot.call('getMe');
await bot.sendDocument(chatId, 'guide.pdf', 'Инструкция');
await bot.sendPhoto(chatId, 'photo.jpg', { caption: 'Обложка' });
await bot.call('setChatMenuButton', {
  menu_button: { type: 'web_app', text: 'Открыть', web_app: { url: 'https://app.example.org/' } }
});
```

### Вложения с диска

Методы принимают идентификатор чата, путь к файлу на машине бота и параметры запроса. Для Python используйте именованные параметры. Для JavaScript передайте объект третьим аргументом. Строка подписи для sendDocument также поддерживается. Используйте файлы, выбранные кодом вашего бота. Не подставляйте в путь произвольный текст сообщения пользователя.

| Вложение | Python | Node.js |
|---|---|---|
| Фотография | send_photo | sendPhoto |
| Документ | send_document | sendDocument |
| Звуковая дорожка | send_audio | sendAudio |
| Голосовое сообщение | send_voice | sendVoice |
| Видео | send_video | sendVideo |
| Кружок | send_video_note | sendVideoNote |
| Стикер | send_sticker | sendSticker |
| Анимация | send_animation | sendAnimation |

SDK использует multipart/form-data и проверяет размер до передачи. Допустимые типы содержимого и параметры зависят от метода. К файлу можно передать reply_markup как объект. Для повторной отправки серверного file_id используйте call с соответствующим именем поля вместо локального пути.

Для webhook остановите polling. Принимайте POST только после сравнения заголовка `X-Telegram-Bot-Api-Secret-Token` с вашим отдельным секретом за постоянное время. Сохраняйте обработанные update_id, возвращайте 2xx после успешного приёма. Перед переходом к polling вызовите deleteWebhook. Допускается один активный poller на бота. Оба итератора запрашивают следующий пакет с offset последнего обработанного события плюс один. Для восстановления после сбоя сохраните следующий offset в своём хранилище. Для polling и webhook обработчик должен выдерживать повтор события.

Шлюз реализует подмножество методов. Платёжные запросы answerShippingQuery и answerPreCheckoutQuery возвращают 501. Поддержку конкретного типа клавиатуры и Mini App проверяйте на целевой версии клиента.

## Mini App с проверкой пользователя

В комплект входит пример профиля только для чтения. Задайте на сервере токен своего бота, созданного в RuiFather, через RUIGRAM_BOT_TOKEN, как для echo, и запустите `node sdk/javascript/miniapp.mjs`. Он слушает 127.0.0.1:3040. Направьте корневой путь своего HTTPS-домена на этот порт. Сохраните параметры запроса, отключите журналирование URL и кеширование на прокси. Укажите этот адрес в setChatMenuButton из примера выше. Откройте меню бота в RuiGram. При успешной проверке на странице появятся имя и ID пользователя. При обычном открытии ссылки сервер вернёт 401.

Из URL запуска извлеките единственное значение параметра tgWebAppData. Передайте его после однократного декодирования внешней строки запроса в метод SDK на стороне сервера.

```python
launch = bot.verify_init_data(raw)
user_id = launch["user"]["id"]
query_id = launch["query_id"]
```

```js
const launch = bot.verifyInitData(raw);
const userId = launch.user.id;
const queryId = launch.query_id;
```

Проверка использует HMAC-SHA256 и секрет конкретного бота. Срок действия составляет пять минут, допустимое опережение часов составляет 30 секунд. Метод отвергает повторяющиеся поля, подмену полей и запуск от другого бота. При ошибке Python выдаёт ValueError, Node.js выдаёт TypeError. Верните 401 без подробностей. Никогда не передавайте токен в WebView и не сохраняйте URL запуска в логах.

Оставляйте query_id строкой для точности. Подпись не защищает от повторного использования запроса в пределах срока действия. Для операций записи храните использованные query_id в базе, проверяйте права пользователя и отклоняйте повтор в одной транзакции с операцией. Для проверки совместимости в репозитории с установленными Go, Node.js и Python запустите `TELESRV_TEST_RUIGRAM_SDK=1 go test ./internal/rpc -run TestRuiGramMiniAppSDKCompatibility -count=1`.
