$ErrorActionPreference = 'Stop'
$repo = 'GRESHNIK2019/ProstoKVN'
$env:GCM_INTERACTIVE = 'never'
$creds = @('protocol=https','host=github.com','') -join ([char]10)
$lines = @($creds | git credential fill 2>$null | Where-Object { $_ -like 'password=*' } | Select-Object -First 1)
if ($lines.Count -ne 1) { throw 'GitHub credentials unavailable' }
$token = ([string]$lines[0]).Substring(9)
$creds = $null
$lines = $null
$headers = @{ Authorization = ('Bearer ' + $token); Accept = 'application/vnd.github+json'; 'X-GitHub-Api-Version' = '2022-11-28'; 'User-Agent' = 'ProstoKVN-release-editor' }
$api = 'https://api.github.com/repos/' + $repo
$release = Invoke-RestMethod -Uri ($api + '/releases/tags/v0.29.1') -Headers $headers -Method Get
if ($release.tag_name -ne 'v0.29.1' -or $release.draft) { throw 'Unexpected release target' }
$newBody = [string]$release.body
$newBody = $newBody.Replace('ProstoKVN 0.29.1 — первый полностью переименованный релиз с поддержкой обновлений из GitHub Releases, без VegaVpn.exe и VegaVpn.dll.', 'ProstoKVN 0.29.1 — первый релиз с поддержкой обновлений через GitHub Releases.')
$newBody = $newBody.Replace('ProstoKVN 0.29.1 — fully renamed update-enabled GitHub Release, without legacy VegaVpn binaries.', 'ProstoKVN 0.29.1 — first release with updates via GitHub Releases.')
if ($newBody -match '(?i)VegaVpn|fully renamed|переименован') { throw 'Release description still has legacy migration commentary' }
$newName = 'ProstoKVN 0.29.1 — First Release'
$payload = @{ name=$newName; body=$newBody } | ConvertTo-Json -Depth 3
$updated = Invoke-RestMethod -Uri ($api + '/releases/' + $release.id) -Method Patch -Headers $headers -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($payload))
if ($updated.name -ne $newName -or $updated.body -match '(?i)VegaVpn|fully renamed|переименован') { throw 'Update verification failed' }
'RELEASE_UPDATED=' + $updated.html_url
'NAME=' + $updated.name
'DESCRIPTION_CLEAN=True'
'TAG=' + $updated.tag_name
'ASSET_COUNT=' + $updated.assets.Count
$token=$null; $headers=$null
