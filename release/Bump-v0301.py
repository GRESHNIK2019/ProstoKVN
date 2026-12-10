from pathlib import Path
r=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client")
items=[
    r/"ProstoKVN"/"ProstoKVN.csproj",
    r/"SmokeTest"/"GitHubUpdateTests.cs",
    r/"release"/"Build-Release.ps1",
    r/"release"/"ProstoKVN.iss"
]
for f in items:
    content=f.read_text(encoding="utf-8-sig")
    assert "0.30.0" in content, f.name
    content=content.replace("0.30.0","0.30.1")
    if f.name=="GitHubUpdateTests.cs":
        content=content.replace("Version(0,30,0)","Version(0,30,1)")
    f.write_text(content,encoding="utf-8-sig",newline="\r\n")
    print("VERSION_UPDATED",f.name)
