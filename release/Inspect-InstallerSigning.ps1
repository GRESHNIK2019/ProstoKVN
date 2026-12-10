$ErrorActionPreference='Continue'
Write-Output '--- WINDOWS / TOOLS ---'
Get-Command iscc.exe,signtool.exe,winget.exe,certutil.exe -ErrorAction SilentlyContinue | Select-Object Name,Source | Format-Table -AutoSize
foreach($p in @('C:\Program Files (x86)\Inno Setup 6\ISCC.exe','C:\Program Files\Inno Setup 6\ISCC.exe','C:\Program Files (x86)\Inno Setup 7\ISCC.exe','C:\Program Files (x86)\Windows Kits\10\bin','C:\Program Files (x86)\Windows Kits\11\bin')) {
 Write-Output ((Test-Path -LiteralPath $p).ToString()+' '+$p)
 if((Test-Path $p) -and ($p -like '*Windows Kits*')) {
   Get-ChildItem -Path $p -Filter signtool.exe -Recurse -ErrorAction SilentlyContinue | Select-Object -First 5 -ExpandProperty FullName
 }
}
Write-Output '--- CODE-SIGNING CERTS: PUBLIC METADATA ONLY ---'
foreach($store in @('Cert:\CurrentUser\My','Cert:\LocalMachine\My')) {
 Write-Output $store
 Get-ChildItem -Path $store -ErrorAction SilentlyContinue | Where-Object {
  $_.NotAfter -gt (Get-Date) -and $_.EnhancedKeyUsageList.FriendlyName -contains 'Code Signing'
 } | Select-Object Subject,Issuer,Thumbprint,NotBefore,NotAfter,HasPrivateKey | Format-List
}
Write-Output '--- INSTALLED APPS ---'
Get-ChildItem 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall','HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall','HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall' -ErrorAction SilentlyContinue | ForEach-Object {Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue} | Where-Object {$_.DisplayName -match 'Inno Setup|Windows SDK'} | Select-Object DisplayName,DisplayVersion,InstallLocation | Format-Table
Write-Output '--- RELEASE ---'
Get-Item 'D:\VEGACRMP_DEV\tools\vega_vpn_client\dist\ProstoKVN-v0.30.2-win-x64.zip','D:\VEGACRMP_DEV\tools\vega_vpn_client\dist\ProstoKVN-v0.30.2-win-x64\ProstoKVN.exe' | Select-Object Name,Length
Get-AuthenticodeSignature 'D:\VEGACRMP_DEV\tools\vega_vpn_client\dist\ProstoKVN-v0.30.2-win-x64\ProstoKVN.exe' | Select-Object Status,StatusMessage