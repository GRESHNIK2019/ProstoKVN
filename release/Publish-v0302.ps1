$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
$repo='GRESHNIK2019/ProstoKVN'
$tag='v0.30.2'
$folder='D:\VEGACRMP_DEV\tools\vega_vpn_client\dist'
$sourceCommit=(Get-Content (Join-Path $folder 'release-source-v0302-commit.txt') -Raw).Trim()
if($sourceCommit -ne 'ff537f5c345dd7e87ab80bc96aa1dc55e5e13237'){throw 'Unexpected release source commit'}
$assetPaths=@(
 (Join-Path $folder 'ProstoKVN-v0.30.2-win-x64.zip'),
 (Join-Path $folder 'ProstoKVN-v0.30.2-win-x64.zip.sha256'),
 (Join-Path $folder 'ProstoKVN-Setup-0.30.2-UNSIGNED.exe'),
 (Join-Path $folder 'ProstoKVN-Setup-0.30.2-UNSIGNED.exe.sha256')
)
foreach($p in $assetPaths){ if(!(Test-Path -LiteralPath $p)){throw ('Release asset missing: '+$p)} }
$hashes=@{}
foreach($file in @($assetPaths[0],$assetPaths[2])){
 $expected=(Get-Content ($file+'.sha256') -Raw).Trim().Split(' ')[0].ToLowerInvariant()
 $actual=(Get-FileHash $file -Algorithm SHA256).Hash.ToLowerInvariant()
 if($expected -ne $actual){throw ('SHA mismatch for '+$file)}
 if((Get-Item $file).Length -gt 220MB){throw ('Asset size outside updater constraints: '+$file)}
 $hashes[[IO.Path]::GetFileName($file)]=$actual
 Write-Output ('PRECHECK_PASS='+[IO.Path]::GetFileName($file)+' SHA256='+$actual)
}
$signature=Get-AuthenticodeSignature $assetPaths[2]
if($signature.Status -ne 'NotSigned'){throw 'Wrong release installer: expected explicitly unsigned file'}
$env:GCM_INTERACTIVE='never'
$env:GIT_TERMINAL_PROMPT='0'
$inputData=@('protocol=https','host=github.com','') -join ([char]10)
$raw= $inputData | git credential fill 2>$null
$line=@($raw | Where-Object {$_ -like 'password=*'} | Select-Object -First 1)
if($line.Count -ne 1){throw 'Git credential manager is not authorized to create GitHub Releases'}
$token=([string]$line[0]).Substring(9)
$raw=$null;$line=$null
$headers=@{
 Authorization=('Bearer '+$token)
 Accept='application/vnd.github+json'
 'X-GitHub-Api-Version'='2022-11-28'
 'User-Agent'='ProstoKVN-v0.30.2-release'
}
$api="https://api.github.com/repos/$repo"
$repository=Invoke-RestMethod -Uri $api -Headers $headers -Method Get -TimeoutSec 30
$head=Invoke-RestMethod -Uri "$api/commits/main" -Headers $headers -Method Get -TimeoutSec 30
if($head.sha -ne $sourceCommit){throw 'Source commit no longer HEAD; refuse to attach binaries to a different source'}
$existing=$null
try{ $existing=Invoke-RestMethod -Uri "$api/releases/tags/$tag" -Headers $headers -Method Get -TimeoutSec 30 }
catch{
 $status=$_.Exception.Response.StatusCode.value__
 if($status -ne 404){throw ('Failed checking release tag: HTTP '+$status)}
}
if($existing -and !$existing.draft){throw ('Release already public: '+$existing.html_url)}
$release=$existing
if(!$release) {
 $notes=@'
## ProstoKVN 0.30.2 — Windows x64

**Автономная версия: установка .NET 10 больше не требуется.**

### Что изменилось
- Исправлен запуск на ПК без отдельно установленного .NET Desktop Runtime.
- Добавлен установщик Windows и небольшой автономный Native AOT-обновлятор.
- Автоматическое восстановление системного прокси после аварийного завершения программы — только если настройки всё ещё принадлежат ProstoKVN.
- Защита файлов настроек и маршрутизации: атомарная запись и резервные копии.
- Синхронизация подключения, отключения и переключения VPN-серверов.
- Улучшено восстановление при длительной потере VPN-выхода.
- Импорт и обновление нескольких подписок, максимум три загрузки одновременно.
- Ограничение размера ответа подписки и очистка временных файлов старых обновлений.
- Архив стал примерно на 21% меньше, чем в версии 0.30.1/ранней тестовой 0.30.2.

### Как установить и обновить
- **Новые пользователи:** скачайте `ProstoKVN-Setup-0.30.2-UNSIGNED.exe`.
- **Старые версии 0.29–0.30.1:** откройте ProstoKVN → Настройки → Обновления приложения. Программа предложит ZIP-обновление.
- **Если старая версия не запускается из-за отсутствия .NET:** один раз установите новую версию через установщик или распакуйте автономный ZIP вручную.
- Настройки и подписки хранятся в `%LOCALAPPDATA%\ProstoKVN` и не удаляются при обновлении.

### Безопасность и известные ограничения
**Файлы пока не имеют доверенной цифровой подписи издателя.** Microsoft SmartScreen может показывать предупреждение о неизвестном издателе. Не отключайте Windows Defender или SmartScreen. Проверяйте контрольные суммы SHA-256, опубликованные рядом с файлами.

Переход со старой портативной версии в папку установщика не выполняется автоматически. Реальные сценарии перехода и восстановления после аварийного завершения продолжаем проверять после релиза.

Исходники и список изменений: [репозиторий](https://github.com/GRESHNIK2019/ProstoKVN) и `release/CHANGELOG-v0.30.2-reliability.md`.

---
**English:** v0.30.2 bundles .NET 10 Desktop Runtime, includes a compact native updater, improves crash-safe proxy restoration, settings backups, connection synchronization, subscription import and update housekeeping. Installer and ZIP are **unsigned**. Existing clients can update through GitHub; clients that fail to start without .NET must install this version manually once.
'@
 # Here-string escapes remain literal; backtick escape chars are formatting and do not contain secrets.
 $json=@{
  tag_name=$tag; target_commitish=$sourceCommit
  name='ProstoKVN 0.30.2 — Autonomous Windows Installer & Reliability'
  body=$notes; draft=$true; prerelease=$false; generate_release_notes=$false
 } | ConvertTo-Json -Depth 10
 $release=Invoke-RestMethod -Uri "$api/releases" -Headers $headers -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($json)) -TimeoutSec 90
 Write-Output ('DRAFT_CREATED='+$release.html_url)
}
foreach($file in $assetPaths){
 $name=[IO.Path]::GetFileName($file)
 $existingAsset=@($release.assets|Where-Object{$_.name -eq $name})
 if($existingAsset.Count){
  if($existingAsset.Count -ne 1 -or [long]$existingAsset[0].size -ne (Get-Item $file).Length){
   throw ('Existing asset mismatch, abort: '+$name)
  }
  Write-Output ('ASSET_EXISTS='+$name)
  continue
 }
 $base=$release.upload_url -replace '\{\?name,label\}$',''
 $url=$base+'?name='+[uri]::EscapeDataString($name)
 $mime=if($name.EndsWith('.zip')){'application/zip'}elseif($name.EndsWith('.exe')){'application/octet-stream'}else{'text/plain'}
 $asset=Invoke-RestMethod -Uri $url -Method Post -Headers $headers -ContentType $mime -InFile $file -TimeoutSec 600
 if($asset.state -ne 'uploaded' -or [long]$asset.size -ne (Get-Item $file).Length){throw ('Bad uploaded asset: '+$name)}
 if($hashes.ContainsKey($name) -and $asset.digest -and $asset.digest -ne ('sha256:'+$hashes[$name])) {
  throw ('Uploaded asset digest mismatch: '+$name)
 }
 Write-Output ('UPLOADED='+$name+' bytes='+$asset.size)
 $release=Invoke-RestMethod -Uri "$api/releases/$($release.id)" -Headers $headers -Method Get -TimeoutSec 30
}
foreach($file in $assetPaths) {
 $name=[IO.Path]::GetFileName($file)
 $matching=@($release.assets|Where-Object { $_.name -eq $name -and $_.state -eq 'uploaded' })
 if($matching.Count -ne 1 -or [long]$matching[0].size -ne (Get-Item $file).Length){throw ('Missing or incorrect release asset: '+$name)}
}
Write-Output 'ALL_FOUR_ASSETS_VERIFIED'
if($release.draft){
 $body='{"draft":false,"prerelease":false,"make_latest":"true"}'
 $release=Invoke-RestMethod -Uri "$api/releases/$($release.id)" -Headers $headers -Method Patch -ContentType 'application/json' -Body $body -TimeoutSec 90
}
$latest=Invoke-RestMethod -Uri "$api/releases/latest" -Headers $headers -Method Get -TimeoutSec 30
if($latest.tag_name -ne $tag -or $latest.draft -or $latest.prerelease){throw 'Stable release latest endpoint mismatch'}
if(@($latest.assets|Where-Object { $_.name -eq 'ProstoKVN-v0.30.2-win-x64.zip' }).Count -ne 1){throw 'Client auto-update ZIP absent from latest'}
Write-Output ('RELEASE_PUBLISHED='+$latest.html_url)
Write-Output ('RELEASE_TAG='+$latest.tag_name)
Write-Output ('ASSET_NAMES='+(@($latest.assets|ForEach-Object {$_.name}) -join ', '))
Write-Output ('SOURCE_COMMIT='+$sourceCommit)
$token=$null;$headers=$null
