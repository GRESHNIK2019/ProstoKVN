from pathlib import Path
import re
r=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client\release")
old=r/"Publish-Release-v0300.ps1"
new=r/"Publish-Release-v0301.ps1"
assert old.is_file() and not new.exists()
s=old.read_text(encoding="utf-8-sig")
s=s.replace("v0.30.0","v0.30.1").replace("0.30.0","0.30.1")
s=s.replace("61f225c6f102a29d5f80e8551b54acac69a4625d",
            "bb05d77c5600a7b9ed113963a2a4d447f2d64420")
s=s.replace("name='ProstoKVN 0.30.1 — Multiple Subscriptions and UI Improvements'",
            "name='ProstoKVN 0.30.1 — Subscription Interface Fix'")
notes="""ProstoKVN 0.30.1 — исправление оформления подписок.

- Убрана яркая белая область за карточками подписок в тёмной теме
- Список подписок теперь использует прозрачный фон и не рисует стандартную рамку WPF
- Корректное оформление подтверждено в тёмной и светлой темах
- Сохранены несколько подписок, автоопределение форматов, маршрутизация и автообновление

Требуется Windows x64 и .NET Desktop Runtime 10.
Сборка пока без цифровой подписи Authenticode. Проверяйте SHA-256 и не отключайте защиту Windows.

---

ProstoKVN 0.30.1 — subscription interface fix.

- Removed the unwanted bright white background behind subscription cards in dark mode
- Transparent list surface without WPF's default white border
- Verified the layout in both dark and light themes
- Preserved multi-subscription support, auto-detection, routing and updater

Requires Windows x64 and .NET Desktop Runtime 10.
This build is unsigned; check the SHA-256 checksum and keep your security software enabled."""
pat=r"(\$notes=@'\n).*?(\n'@\n  \$body=)"
s,n=re.subn(pat,lambda m:m.group(1)+notes+m.group(2),s,count=1,flags=re.S)
assert n==1 and "$tag='v0.30.1'" in s and "ProstoKVN-v0.30.1-win-x64.zip" in s
assert "bb05d77c5600a7b9ed113963a2a4d447f2d64420" in s
new.write_text(s,encoding="utf-8-sig")
print("READY",new)
