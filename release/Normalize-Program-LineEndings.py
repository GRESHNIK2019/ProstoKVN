from pathlib import Path
p=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client\SmokeTest\Program.cs")
raw=p.read_bytes()
normalized=raw.replace(b"\r\r\n",b"\n").replace(b"\r\n",b"\n").replace(b"\r",b"\n")
assert normalized.count(b"\n") > 100
p.write_bytes(normalized.replace(b"\n",b"\r\n"))
print("NORMALIZED_PROGRAM_LINES",normalized.count(b"\n"))
