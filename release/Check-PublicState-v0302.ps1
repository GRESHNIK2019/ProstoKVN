$ErrorActionPreference='Stop'
$env:GIT_TERMINAL_PROMPT='0'
$env:GCM_INTERACTIVE='never'
Write-Output '---REMOTE-HEAD---'
git ls-remote 'https://github.com/GRESHNIK2019/ProstoKVN.git' refs/heads/main
Write-Output '---PUBLIC-RELEASES---'
try {
 $u='https://api.github.com/repos/GRESHNIK2019/ProstoKVN/releases/latest'
 $r=Invoke-RestMethod -Uri $u -Headers @{'User-Agent'='ProstoKVN-release-preflight'; 'Accept'='application/vnd.github+json'} -TimeoutSec 20
 Write-Output ('LATEST_TAG='+$r.tag_name)
 Write-Output ('LATEST_ASSETS='+(@($r.assets | ForEach-Object {$_.name}) -join ','))
 Write-Output ('LATEST_RELEASE_URL='+$r.html_url)
} catch { Write-Output ('LATEST_CHECK_ERROR='+$_.Exception.Message) }
Write-Output '---VERSION--'
Get-Content 'D:\VEGACRMP_DEV\tools\vega_vpn_client\ProstoKVN\ProstoKVN.csproj' | Select-String 'Version|SelfContained|TargetFramework'
Write-Output '---SIGNATURE---'
Get-AuthenticodeSignature 'D:\VEGACRMP_DEV\tools\vega_vpn_client\dist\ProstoKVN-Setup-0.30.2-UNSIGNED.exe' | Select-Object Status
