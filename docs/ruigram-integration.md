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

Браузерный сценарий с локальным провайдером проверяет сам вход, синхронизацию, бот и баланс. Доставка через настоящий Telegram-бот требует отдельной проверки на разрешённых тестовых аккаунтах после настройки владельцем. Не отправляйте токены и пароли в чат или GitHub.

## Единый значок

Источник графики — существующие [ruigram.ico и ruigram.svg](https://github.com/porizen9-afk/owpengram-desktop-client/tree/8d20d5df9/Telegram/Resources/winrc) из Desktop. В internal/branding/ruigram.png и ресурсе Android ruigram_logo.png хранится исходный PNG 256×256 из ICO. После смены значка проверьте обе копии и пересоберите стандартные размеры Web командой `go run ./scripts/webicons`. После обновления пакета Web сохраните SVG из исходной ревизии для logo.svg, logo_plain.svg, logo_padded.svg и logo_filled.svg. Аватары аккаунтов и загруженный значок владельца сервера управляются отдельно.
