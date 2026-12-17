# RuiGram integration

Development branch, based on the existing OwpenGram fork. Do not deploy as a finished release.

## Components
- Server: this Go / PostgreSQL repository, retaining its existing server-side authorization and StarGift catalog.
- Android: https://github.com/porizen9-afk/owpengram-android-client/tree/ruigram/continuation
- Windows: https://github.com/porizen9-afk/owpengram-desktop-client/tree/ruigram/continuation
- Web: embedded OwpenGram Web with RuiGram server metadata, title and manifest.

## Collectible gifts
See [gift-packs.md](gift-packs.md). A fresh server has no catalog. Use an authorized pack containing pack.json and the actual Lottie/TGS assets, validate with the import preview, then publish deliberately. The two Apache-licensed OwpenGram packs in gift-packs are ready for a deliberate import. See gift-packs/README.md for provenance.

StaticGram has public client-side gift views, not a confirmed public server catalog:
- https://github.com/serrov3061/Static-Android (GPL-2.0)
- https://github.com/serrov3061/Static-Desktop (GPL-3.0)

The full official or StaticGram collectible model/pattern/backdrop catalog was not found in these trees. Do not substitute invented assets or claim on-chain ownership. Stars and collectibles are internal and non-redeemable.

## Before deployment
Set the server identity, your own public hostname, download URL and passkey relying-party ID in the setup wizard/config. Generate independent secrets and signing keys. Use only a verified server address and keep operator permissions server-side. The development client build does not establish protocol compatibility or verify the gift lifecycle. Test on a separate local instance before deploying; retain upstream notices and observe the GPL requirements for distributed client changes.


## Source review

The native clients retain the Telegram-derived Android and Desktop sources and their license notices. The optional RuiGram.WebDesktop project hosts this server’s existing Web application, with its own Windows build. The public exepka-beep/duxogram-android-build project describes an APK build pipeline and has no declared license in its repository metadata. No code or assets were imported from it. StaticGram clients are references only. No rights to an official Telegram gift asset dump are assumed.

## Как продолжить проверку

Все три репозитория используют ветку `ruigram/continuation`. [Общий журнал с результатами](../PROGRESS.md) находится в репозитории сервера. Перед работой сохраните локальные изменения, сравните текущие ревизии с журналом и проверьте запуски Actions для своего коммита.

1. Для тестовой установки на Linux x64 используйте [инструкцию VPS](ruigram-deploy.ru.md#установка-на-linux-x64-из-артефакта-actions). Установите архив сервера вместе с ресурсами. Статические файлы Web отдельно не обеспечивают работу мессенджера.
2. Проверьте конфигурацию, права доступа и резервную копию перед обновлением. Согласуйте закрытый реестр номеров SQLite с той же точкой восстановления в PostgreSQL. Не публикуйте порты администрирования и доставки кодов.
3. Для локальной проверки соберите панель через npm ci и npm run build из cmd/telesrv-admin/web. В корне выполните `go test -p 2 -timeout=5m ./...` без переменной тестовой базы.
4. Создайте **отдельную пустую** ruigram_test на локальной PostgreSQL 17. С переменной TELESRV_TEST_POSTGRES_DSN, указывающей только на неё, выполните `go test ./internal/store/postgres -count=1 -timeout=15m`. Этот набор изменяет данные, в том числе выполняет очистку событий и проверяет ёмкость пустого каталога. Не используйте рабочую базу. Для проверки двух браузеров следуйте [инструкции Playwright](../scripts/qa-web/README.md).
5. Проверьте Python и JavaScript по [руководству Bot API](../sdk/README.md). Для воспроизведения CI доступны команды в [ruigram-server.yml](../.github/workflows/ruigram-server.yml).
6. Клиенты подключайте к доверенному адресу своего сервера. [Инструкция для Windows Web Desktop](https://github.com/porizen9-afk/owpengram-desktop-client/blob/ruigram/continuation/RuiGram.WebDesktop/README.md) описывает проверку отпечатка и системные требования. Используйте коды, выпущенные вашим RuiGram.

Браузерный сценарий с подписанным webhook RuiGram Auth проверяет вход, синхронизацию, бота, баланс и отзыв сеанса. Временный получатель на стенде заменяет внешнюю отправку сообщения. Доставка через настоящий Telegram-бот требует отдельной проверки на разрешённых тестовых аккаунтах после настройки владельцем. Не отправляйте токены и пароли в чат или GitHub.

## Единый значок

Источник графики — существующие [ruigram.ico и ruigram.svg](https://github.com/porizen9-afk/owpengram-desktop-client/tree/8d20d5df9/Telegram/Resources/winrc) из Desktop. В internal/branding/ruigram.png и ресурсе Android ruigram_logo.png хранится исходный PNG 256×256 из ICO. После смены значка проверьте обе копии и пересоберите стандартные размеры Web командой `go run ./scripts/webicons`. После обновления пакета Web сохраните SVG из исходной ревизии для logo.svg, logo_plain.svg, logo_padded.svg и logo_filled.svg. Аватары аккаунтов и загруженный значок владельца сервера управляются отдельно.

## Сборки из общего CI

На 14 декабря 2026 г. GitHub возвращает 422 при ручном запуске Actions в репозиториях Android и сервера. Не нужно переносить исходники в другой репозиторий. В [общем процессе Desktop](https://github.com/porizen9-afk/owpengram-desktop-client/blob/ruigram/continuation/.github/workflows/ruigram-integration.yml) используются два вызываемых процесса этого репозитория. Все три проекта остаются в своих ветках. Процессу предоставлено только чтение содержимого и артефактов. Секреты рабочего сервера и постоянные ключи подписи ему не нужны.

1. Зафиксируйте изменения Android в ветке ruigram/continuation. В ruigram-clients.yml обновите полный SHA в checkout и переменную expected для обычной сборки. Значения для повторной проверки готового APK должны указывать на уже созданный артефакт.
2. Зафиксируйте изменения сервера и обоих процессов в том же ответвлении сервера. В ruigram-integration.yml репозитория Desktop обновите обе ссылки uses и оба значения server_revision одним и тем же полным SHA сервера. Публикация этого файла в ruigram/continuation запускает сборку. Нативный Qt и WebView2 имеют отдельные процессы.
3. Проверьте именно те задания, для которых нужны результаты. Бинарные файлы и ZIP находятся в репозитории, откуда вызваны процессы. Проверка Android использует APK и VPS из одного запуска. На чистом Android 15 тест подключается к изолированному серверу. Для проверки входа используется временный локальный код. Живой Telegram-бот к этому стенду не подключается.
4. Чтобы повторить проверку без новой подписи, задайте репозиторий, номер запуска, номер APK, его ожидаемый SHA исходников и проверенный VPS в запасной ветке ruigram-clients.yml. Обновите ссылку и server_revision в ruigram-android-check.yml репозитория Desktop. Изменение этого файла с пометкой `[apk-smoke]` в сообщении коммита запускает только проверку. Не указывайте токены в файлах или URL.

5. Для обновления только сервера добавьте в сообщение коммита с изменением ruigram-integration.yml пометку `[server-only]`. В этом случае сохраняется существующая подпись APK. В общем тесте сервера запускается также восстановление PostgreSQL и SQLite из закрытой резервной копии. В артефакты попадает только чистая поставка.

## Обновление Web и карточки подарков

WebK 2.3 (691) собирается [из исходников](../web-ui/README.md). Изменения карточек находятся в компонентах sendGift, starGiftInfo и starGiftUpgrade. Общий GiftStarsBalance подписан на баланс текущего аккаунта и открывает историю. Убраны прежние переопределения через import map и изменение платёжного модуля в обработчике HTTP. После обновления исходников проверьте вход через RuiGram Auth, английский и русский языки, баланс получателя до и после улучшения, условия обмена и ссылку «О RuiGram». Запустите тесты webclient, langpack и scripts/qa-web на отдельной базе.
