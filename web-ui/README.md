# Исходники RuiGram Web

Встроенный клиент собирается из [Telegram WebK 2.3 (691)](https://github.com/morethanwords/tweb/tree/e37907d1a27e39f07743571e68fbf13aa803f7c7) и [OwpenGram Web](https://github.com/owpengram/owpengram-web-client/tree/9443a8d207a46e578868bbe46b2518d3e76809a6). Оба проекта распространяются по GNU GPL v3. Условия находятся в `internal/webclient/dist/COPYING.txt`. Сведения о компонентах и подарках доступны в меню «Настройки → О RuiGram».

`build.py` проверяет SHA-256 исходных архивов. `fork-files.txt` задаёт файлы протокола и совместимости из OwpenGram. `overrides/` и `ruigram.patch` содержат изменения клиента, в том числе выбор сервера, регистрацию без SMS, оформление и показ баланса в окнах подарков. `package.py` добавляет манифесты, фирменную графику и лицензию. Ключ сервера клиент получает у текущего узла. Для сборки не требуется токен бота или ключ админки.

## Сборка

Проверено с Python 3.12+, Git, Node.js 24 и pnpm 11.16.0 в Linux. Запускайте из корня репозитория. Целевая папка должна быть новой. Для первого запуска нужен доступ к GitHub и реестру npm.

```bash
stage="$(mktemp -d)"
python3 -B web-ui/build.py --cache "$stage/sources" "$stage/dist"
cat "$stage/dist/version"
```

Можно заранее положить оба архива codeload в папку кэша с именами `<полный SHA коммита>.tar.gz`. Для установки сохраните предыдущую сборку и замените папку целиком, чтобы не смешивать модули разных версий.

```bash
mv internal/webclient/dist "$stage/previous"
cp -R "$stage/dist" internal/webclient/dist
go test ./internal/webclient ./internal/app/langpack
go build -o bin/owpengram-server ./cmd/telesrv
```

Для полной проверки понадобятся изолированная БД PostgreSQL, Chromium и пакеты из `scripts/qa-web/package-lock.json`. Шаги запуска описаны в `.github/workflows/ruigram-server.yml`. В тесте используются временные аккаунты и локальная доставка кодов. Для работы Web нужен сервер RuiGram, который обслуживает ресурсы и соединения MTProto на одном адресе.
