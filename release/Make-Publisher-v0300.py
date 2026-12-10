from pathlib import Path
import re
root=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client\release")
old=root/"Publish-Release-v0292.ps1"
new=root/"Publish-Release-v0300.ps1"
assert old.is_file() and not new.exists()
src=old.read_text(encoding="utf-8-sig")
src=src.replace("$tag='v0.29.2'","$tag='v0.30.0'")
src=src.replace("$commit='main'","$commit='61f225c6f102a29d5f80e8551b54acac69a4625d'")
src=src.replace("ProstoKVN-v0.29.2-win-x64.zip","ProstoKVN-v0.30.0-win-x64.zip")
src=src.replace("name='ProstoKVN 0.29.2 — Compact Interface'",
                "name='ProstoKVN 0.30.0 — Multiple Subscriptions and UI Improvements'")
notes="""ProstoKVN 0.30.0 — несколько подписок и улучшения интерфейса.

- Несколько подписок с добавлением, редактированием, удалением и объединением серверов
- Автоопределение Base64/V2Ray, Mihomo/Clash YAML, sing-box JSON и Xray JSON
- Сохранение существующей 3x-ui подписки и раздельный защищённый кэш Windows DPAPI
- Исправлен белый фон вокруг карточек подписок в тёмной теме
- Выделение правил маршрутизации и контекстное меню по правому клику (изменить / удалить)
- Повторная проверка VPN-выхода после временной неудачи без перезапуска туннеля
- Доработаны компактные раскрывающиеся разделы настроек и маршрутов
- Проверки всех 19 наборов тестов, включая WPF в обеих темах

**Важно:** файл предназначен для Windows x64 и требует .NET Desktop Runtime 10.
Сборка пока не подписана цифровым сертификатом Authenticode. Проверяйте SHA-256 и не отключайте SmartScreen/Defender.

---

ProstoKVN 0.30.0 — multiple subscriptions and UI improvements.

- Manage multiple subscriptions and merge imported server nodes
- Auto-detect Base64/V2Ray, Mihomo/Clash YAML, sing-box JSON and Xray JSON
- Preserve existing 3x-ui subscriptions; encrypted per-source Windows DPAPI cache
- Fix bright white background around subscription cards in dark mode
- Highlight selected routing rules and add a right-click edit/delete menu
- Retry transient VPN exit verification failures without reconnecting
- Refined compact expandable route and settings sections
- All 19 test suites and both WPF themes verified

**Note:** Windows x64, .NET Desktop Runtime 10 required.
This unsigned build may trigger SmartScreen reputation warnings. Check the SHA-256 checksum; do not disable security software."""
pat=r"(\$notes=@'\n).*?(\n'@\n  \$body=)"
src,count=re.subn(pat,lambda m:m.group(1)+notes+m.group(2),src,count=1,flags=re.S)
assert count==1
assert "0.29.2" not in src
assert "v0.30.0" in src
src=src.replace("if($asset.state -ne 'uploaded' -or [long]$asset.size -ne (Get-Item $file).Length){",
"""if($name -like '*.zip' -and $asset.digest -and $asset.digest -ne ('sha256:'+$actual)) {
    throw 'GitHub asset SHA-256 mismatch'
  }
  if($asset.state -ne 'uploaded' -or [long]$asset.size -ne (Get-Item $file).Length){""")
new.write_text(src,encoding="utf-8-sig")
print("PUBLISHER_READY",new)
print("RELEASE_TAG","v0.30.0")
print("DESCRIPTION_LANGUAGES","ru,en")
