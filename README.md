# ProstoKVN

VPN-клиент для Windows с macOS-стилем интерфейса, умной маршрутизацией и split tunneling.

## Возможности

- **macOS-стиль интерфейс** — traffic lights, компактные контролы, Apple color system
- **Умная маршрутизация** — автоматическое обучение правилам на основе трафика
- **Split tunneling** — per-site и per-application правила (VPN / DIRECT / REJECT)
- **Множественные подписки** — HTTPS, Base64/V2Ray, Mihomo YAML, sing-box JSON, Xray JSON
- **Живой мониторинг** — активные соединения в реальном времени с маршрутами
- **Диагностика качества** — HTTPS jitter, Discord UDP, проверка сайтов
- **Автообновления** — GitHub releases с индикатором в UI
- **TUN-адаптер** — перехват всего трафика включая игры и UDP
- **Пресеты** — YouTube, Discord, Telegram, AI-сервисы одним кликом

## Стек

- WPF / .NET 10 (net10.0-windows, win-x64)
- Mihomo (Clash Meta) — основной движок маршрутизации
- Xray / sing-box — совместимые транспорты
- YamlDotNet — парсинг конфигураций

## Структура

| Папка | Назначение |
|-------|-----------|
| ProstoKVN/ | Основной WPF-клиент |
| ProstoKVN/Themes/ | Трёхслойная тема (Palette → StudioTheme → LayoutTheme) |
| Updater/ | Автообновлятор |
| SmokeTest/ | Интеграционные тесты |
| ProstoKVN-Android/ | Android-клиент (экспериментальный) |
| elease/ | Скрипты сборки и публикации |

## Навигация (6 вкладок)

1. **Главная** ⚡ — статус подключения, выбор сервера, быстрые ссылки
2. **Подписки** 📋 — управление источниками серверов
3. **Маршруты** 🛡️ — режимы и правила маршрутизации
4. **Мониторинг** 📊 — живые соединения в реальном времени
5. **Диагностика** 🔬 — качество HTTPS, проверка сайтов, журнал
6. **Настройки** ⚙️ — TUN-параметры, обновления

## Дизайн-система

Трёхслойная архитектура тем:

- **Palette** (PaletteLight.xaml / PaletteDark.xaml) — цветовые токены
- **StudioTheme** (StudioTheme.xaml) — шаблоны контролов
- **LayoutTheme** (LayoutTheme.xaml) — примитивы компоновки и навигация

Акцент: Apple Blue `#0A84FF` · Успех: `#30D158` · Ошибка: `#FF453A`

## Сборка

```bash
dotnet build ProstoKVN/ProstoKVN.csproj -c Release
```

## Лицензия

MIT