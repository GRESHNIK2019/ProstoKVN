# ProstoKVN 0.30.2 — автономная версия для Windows x64

**Главное обновление:** для запуска ProstoKVN больше не нужно отдельно устанавливать .NET 10. Необходимые компоненты включены в дистрибутив.

## Скачать

| Вариант | Для кого | Размер |
|---|---|---:|
| [Установщик Windows](https://github.com/GRESHNIK2019/ProstoKVN/releases/download/v0.30.2/ProstoKVN-Setup-0.30.2-UNSIGNED.exe) | Новая установка и ручное обновление | 91,5 МБ |
| [Автономный ZIP](https://github.com/GRESHNIK2019/ProstoKVN/releases/download/v0.30.2/ProstoKVN-v0.30.2-win-x64.zip) | Портативная версия и встроенное обновление | 128,3 МБ |

[SHA-256 установщика](https://github.com/GRESHNIK2019/ProstoKVN/releases/download/v0.30.2/ProstoKVN-Setup-0.30.2-UNSIGNED.exe.sha256) · [SHA-256 ZIP](https://github.com/GRESHNIK2019/ProstoKVN/releases/download/v0.30.2/ProstoKVN-v0.30.2-win-x64.zip.sha256)

## Что изменилось

- **Автономная сборка:** .NET 10 Desktop Runtime теперь входит в комплект.
- **Компактный обновлятор:** отдельный Native AOT-файл вместо второй копии среды .NET. ZIP стал примерно на 21% меньше ранней сборки 0.30.2.
- **Восстановление прокси:** после аварийного завершения ProstoKVN при следующем запуске может восстановить прежний системный прокси, если настройки ещё принадлежат клиенту.
- **Безопасность настроек:** атомарная запись `settings.json` и `routes.json` с резервными копиями.
- **Стабильность VPN:** синхронизация подключения, отключения, переключения серверов и применения маршрутов; восстановление соединения после повторных неуспешных проверок.
- **Подписки:** обновление до трёх источников одновременно, защита от устаревших ответов и ограничение размера ответа до 8 МБ.
- **Обновления:** безопасная очистка старых временных файлов.

## Как обновить ProstoKVN

**Если программа запускается (версии с поддержкой обновлений):** откройте **Настройки → Обновления приложения → Проверить обновления**. Приложение скачает ZIP, проверит SHA-256 и предложит установить новую версию.

**Если старая программа не запускается из-за отсутствия .NET:** скачайте установщик выше или распакуйте новый автономный ZIP вручную.

Настройки, маршруты и подписки сохраняются в `%LOCALAPPDATA%\ProstoKVN` вне папки программы. Старые портативные копии не переносятся автоматически в папку установщика.

## Безопасность

**Установщик и архив пока не подписаны доверенным сертификатом издателя.** Windows SmartScreen может предупредить о неизвестном издателе. Не отключайте Windows Defender или SmartScreen; сверяйте опубликованные SHA-256. Для TUN могут потребоваться права администратора.

После выпуска продолжается практическая проверка обновления со старых портативных версий и восстановления после аварийных сбоев.

Исходный код и подробный список изменений: [репозиторий](https://github.com/GRESHNIK2019/ProstoKVN) · [changelog 0.30.2](https://github.com/GRESHNIK2019/ProstoKVN/blob/main/release/CHANGELOG-v0.30.2-reliability.md).

---

**English summary:** ProstoKVN 0.30.2 for Windows x64 includes .NET 10 Desktop Runtime, a compact native updater, crash-safe proxy recovery, safer settings storage, connection synchronization, and faster subscription refresh. The binaries are unsigned. Existing clients with working update support can upgrade through the app; older clients that cannot start without .NET need a one-time manual install.
