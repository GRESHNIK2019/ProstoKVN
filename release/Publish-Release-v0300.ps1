$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
$repo='GRESHNIK2019/ProstoKVN'
$tag='v0.30.0'
$commit='61f225c6f102a29d5f80e8551b54acac69a4625d'
$folder='D:\VEGACRMP_DEV\tools\vega_vpn_client\dist'
$zip=Join-Path $folder 'ProstoKVN-v0.30.0-win-x64.zip'
$sum=$zip+'.sha256'
if(!(Test-Path $zip) -or !(Test-Path $sum)){throw 'Release assets missing'}
$expected=(Get-Content $sum -Raw).Trim().Split(' ')[0].ToLowerInvariant()
$actual=(Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant()
if($expected -ne $actual){throw 'Archive/checksum mismatch; abort'}
if((Get-Item $zip).Length -gt 220MB){throw 'Oversize release'}
$env:GCM_INTERACTIVE='never'
$inputData= @('protocol=https','host=github.com','') -join ([char]10)
$raw= $inputData | git credential fill 2>$null
$lines=@($raw | Where-Object {$_ -like 'password=*'} | Select-Object -First 1)
if($lines.Count -ne 1){throw 'Git Credential Manager cannot authorize GitHub API'}
$token=([string]$lines[0]).Substring(9)
$raw=$null;$lines=$null
$headers=@{
  Authorization=('Bearer '+$token)
  Accept='application/vnd.github+json'
  'X-GitHub-Api-Version'='2022-11-28'
  'User-Agent'='ProstoKVN-release-publisher'
}
$api="https://api.github.com/repos/$repo"
$existing=$null
try{$existing=Invoke-RestMethod -Uri "$api/releases/tags/$tag" -Headers $headers -Method Get -TimeoutSec 30}
catch {
 $status=$_.Exception.Response.StatusCode.value__
 if($status -ne 404){throw ('Cannot read release tag: HTTP '+$status)}
}
if($existing -and !$existing.draft){throw ('Release already public: '+$existing.html_url)}
$release=$existing
if(!$release){
  $notes=@'
ProstoKVN 0.30.0 — несколько подписок и улучшения интерфейса.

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
This unsigned build may trigger SmartScreen reputation warnings. Check the SHA-256 checksum; do not disable security software.
'@
  $body=@{
    tag_name=$tag
    target_commitish=$commit
    name='ProstoKVN 0.30.0 — Multiple Subscriptions and UI Improvements'
    body=$notes
    draft=$true
    prerelease=$false
    generate_release_notes=$false
  }|ConvertTo-Json -Depth 8
  $release=Invoke-RestMethod -Uri "$api/releases" -Method Post -Headers $headers -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 60
  'DRAFT_CREATED='+$release.html_url
}
foreach($file in @($zip,$sum)){
  $name=[IO.Path]::GetFileName($file)
  $check=@($release.assets|Where-Object{$_.name -eq $name})
  if($check.Count -gt 0){
    if([long]$check[0].size -ne (Get-Item $file).Length){throw ('Existing asset size mismatch: '+$name)}
    'ALREADY_UPLOADED='+$name
    continue
  }
  $base=$release.upload_url -replace '\{\?name,label\}$',''
  $url=$base+'?name='+[uri]::EscapeDataString($name)
  $type=if($name -like '*.zip'){'application/zip'}else{'text/plain'}
  $asset=Invoke-RestMethod -Uri $url -Method Post -Headers $headers -ContentType $type -InFile $file -TimeoutSec 420
  if($name -like '*.zip' -and $asset.digest -and $asset.digest -ne ('sha256:'+$actual)) {
    throw 'GitHub asset SHA-256 mismatch'
  }
  if($asset.state -ne 'uploaded' -or [long]$asset.size -ne (Get-Item $file).Length){
    throw ('Asset verification failed: '+$name)
  }
  'ASSET_UPLOADED='+$name+' '+$asset.size
  $release=Invoke-RestMethod -Uri "$api/releases/$($release.id)" -Headers $headers -Method Get -TimeoutSec 30
}
foreach($required in @([IO.Path]::GetFileName($zip),[IO.Path]::GetFileName($sum))){
  if(@($release.assets|Where-Object{$_.name -eq $required -and $_.state -eq 'uploaded'}).Count -ne 1){
    throw ('Required asset missing before publication: '+$required)
  }
}
if($release.draft){
  $body='{"draft":false,"prerelease":false,"make_latest":"true"}'
  $release=Invoke-RestMethod -Uri "$api/releases/$($release.id)" -Headers $headers -Method Patch -ContentType 'application/json' -Body $body -TimeoutSec 60
}
$latest=Invoke-RestMethod -Uri "$api/releases/latest" -Headers $headers -Method Get -TimeoutSec 30
if($latest.tag_name -ne $tag -or $latest.draft){throw 'Latest stable release verification failed'}
if(@($latest.assets|Where-Object{$_.name -eq [IO.Path]::GetFileName($zip)}).Count -ne 1){throw 'ZIP absent from latest release'}
'RELEASE_PUBLISHED='+$latest.html_url
'TAG='+$latest.tag_name
'ASSETS='+(@($latest.assets|ForEach-Object{$_.name}) -join ', ')
'SHA256='+$actual
$token=$null;$headers=$null
