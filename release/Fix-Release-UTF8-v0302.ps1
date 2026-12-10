$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$repo='GRESHNIK2019/ProstoKVN'
$releaseId=433637374
$markdownFile='D:\VEGACRMP_DEV\tools\vega_vpn_client\release\RELEASE-BODY-v0.30.2-UTF8.md'
$body=[IO.File]::ReadAllText($markdownFile,[Text.Encoding]::UTF8)
$title=($body -split "\r?\n",2)[0].Substring(2)
if(-not $title.StartsWith('ProstoKVN 0.30.2') -or $title.IndexOf([char]0x0430) -lt 0){throw 'Title is not correctly decoded as Cyrillic'}
if($body.Length -lt 1700 -or $body.IndexOf([char]0x041F) -lt 0){throw 'Release description failed UTF8 check'}
$env:GCM_INTERACTIVE='never'
$env:GIT_TERMINAL_PROMPT='0'
$inputData= @('protocol=https','host=github.com','') -join ([char]10)
$raw=$inputData | git credential fill 2>$null
$match=@($raw | Where-Object {$_ -like 'password=*'} | Select-Object -First 1)
if($match.Count -ne 1){throw 'Cannot get authorized GitHub credential'}
$token=([string]$match[0]).Substring(9)
$raw=$null
$match=$null
$headers=@{Authorization=('Bearer '+$token);Accept='application/vnd.github+json';'X-GitHub-Api-Version'='2022-11-28';'User-Agent'='ProstoKVN-utf8-hotfix'}
$url="https://api.github.com/repos/$repo/releases/$releaseId"
$original=Invoke-RestMethod -Uri $url -Headers $headers -Method Get -TimeoutSec 30
if($original.tag_name -ne 'v0.30.2' -or $original.draft){throw 'Unexpected release; refusing to patch'}
$oldAssets=@($original.assets | ForEach-Object {$_.id} | Sort-Object)
$payload=@{name=$title;body=$body} | ConvertTo-Json -Depth 5
$bytes=[Text.Encoding]::UTF8.GetBytes($payload)
$updated=Invoke-RestMethod -Uri $url -Headers $headers -Method Patch -ContentType 'application/json; charset=utf-8' -Body $bytes -TimeoutSec 60
if($updated.name -cne $title){throw 'Returned release title does not match correct Cyrillic'}
if($updated.body -cne $body){throw 'Returned release body differs from UTF8 description'}
$newAssets=@($updated.assets | ForEach-Object {$_.id} | Sort-Object)
if(($oldAssets -join ',') -ne ($newAssets -join ',')){throw 'Release asset set unexpectedly changed'}
Write-Output ('RELEASE_FIXED='+$updated.html_url)
Write-Output ('TITLE='+$updated.name)
Write-Output ('CYRILLIC_BODY_CHARACTERS='+$updated.body.Length)
Write-Output ('ASSETS_PRESERVED='+$newAssets.Count)
Write-Output ('TAG='+$updated.tag_name)
$token=$null;$headers=$null
