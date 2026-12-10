from pathlib import Path
p=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client\SmokeTest\MultiSubscriptionUiTests.cs")
s=p.read_text(encoding="utf-8-sig")
for ctl,n in [
    ("ListBox","SubscriptionList"),("TextBox","SubscriptionNameBox"),
    ("TextBox","SubscriptionBox"),("ComboBox","SubscriptionFormatBox"),
    ("Button","ImportButton"),("Button","NewSubscriptionButton"),
    ("Button","RemoveSubscriptionButton"),("Button","RefreshAllSubscriptionsButton"),
    ("ComboBox","ServerBox")
]:
    s=s.replace(f'({ctl})window.FindName("{n}")',f'({ctl})window.FindName("{n}")!')
p.write_text(s,encoding="utf-8-sig")
print("NULLABLE_UI_TEST_ASSERTIONS_UPDATED")
