from pathlib import Path
import re

root=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client")
old=root/"release"/"Publish-FirstGitHubRelease.ps1"
new=root/"release"/"Publish-Release-v0292.ps1"
assert old.exists() and not new.exists()
contents=old.read_text(encoding="utf-8-sig")
contents=contents.replace("v0.29.1","v0.29.2").replace("0.29.1","0.29.2")
contents=contents.replace("ProstoKVN 0.29.2 — First Release","ProstoKVN 0.29.2 — Compact Interface")
notes="""ProstoKVN 0.29.2 — компактные разделы интерфейса.

- «Маршруты»: добавление исключений и диагностика сворачиваются в компактную строку.
- Группы правил занимают меньше места в закрытом виде; список правил доступен сразу.
- «Настройки»: подписка, маршрутизация и обновления теперь раскрывающиеся разделы.
- «Журнал»: просмотр событий и подсказки можно сворачивать; длинные строки прокручиваются горизонтально.
- Проверена работа обеих тем и окна размером 750×485.
- Существующие VPN-подключения, настройки маршрутизации и механизм обновления сохранены.

Для Windows x64. Требуется .NET 10 Desktop Runtime.
Внимание: сборка пока не подписана Authenticode. Проверяйте SHA-256 и не отключайте защиту Windows.

---

ProstoKVN 0.29.2 — compact interface update.

- Routes: collapse add-rule and diagnostics panels into compact one-line sections.
- Rule groups take less space when collapsed.
- Settings: subscription, routing and updates are expandable sections.
- Journal: collapsible event log and help, horizontal scrolling for long technical lines.
- Tested in both light and dark modes, including 750×485 minimum window size.
- VPN networking, saved settings, and updater behavior are preserved.

Windows x64; requires .NET 10 Desktop Runtime.
This build is currently unsigned. Verify SHA-256 and keep Windows security enabled."""
contents,count=re.subn(r"(?<=  \$notes=@')\n.*?\n(?='@\n  \$body=)", "\n"+notes+"\n", contents, count=1, flags=re.S)
if count!=1:
    # Alternate with leading spaces/publisher script indentation.
    contents,count=re.subn(r"(\$notes=@'\n).*?(\n'@\n  \$body=)",lambda m:m.group(1)+notes+m.group(2),contents,count=1,flags=re.S)
assert count==1, "Could not locate release notes"
assert "$tag='v0.29.2'" in contents
assert "ProstoKVN-v0.29.2-win-x64.zip" in contents
assert "0.29.1" not in contents
new.write_text(contents,encoding="utf-8-sig")
print("CREATED",new)
print("BODY_UPDATED", "компактные разделы интерфейса" in contents)
