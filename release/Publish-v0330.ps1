param([switch]$ZipOnly)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$root = Split-Path $PSScriptRoot -Parent
$repo = 'GRESHNIK2019/ProstoKVN'
$tag = 'v0.33.0'
$sourceCommit = (Get-Content -LiteralPath (Join-Path $root 'dist\release-source-v0330-commit.txt') -Raw).Trim()
if ($sourceCommit -notmatch '^[a-f0-9]{40}$') { throw 'Invalid source commit' }
$assets = @(
    'ProstoKVN-v0.33.0-win-x64.zip',
    'ProstoKVN-v0.33.0-win-x64.zip.sha256',
    'ProstoKVN-Setup-0.33.0-UNSIGNED.exe',
    'ProstoKVN-Setup-0.33.0-UNSIGNED.exe.sha256'
)
$hashes = @{}
$uploadAssets = if ($ZipOnly) { @($assets[0], $assets[1]) } else { $assets }
foreach ($name in $uploadAssets) {
    $path = Join-Path $root ('dist\' + $name)
    if (-not (Test-Path -LiteralPath $path)) { throw ('Missing release asset: ' + $name) }
    if (-not $name.EndsWith('.sha256')) {
        $hash = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
        $expected = (Get-Content -LiteralPath ($path + '.sha256') -Raw).Trim().Split(' ')[0]
        if ($hash -ne $expected) { throw ('Checksum mismatch: ' + $name) }
        $hashes[$name] = $hash
        if ((Get-Item -LiteralPath $path).Length -gt 220MB) { throw ('Asset too large: ' + $name) }
    }
}
$env:GCM_INTERACTIVE = 'never'
$env:GIT_TERMINAL_PROMPT = '0'
$credentialInput = @('protocol=https','host=github.com','') -join [char]10
$raw = $credentialInput | git credential fill 2>$null
$line = @($raw | Where-Object { $_ -like 'password=*' } | Select-Object -First 1)
if ($line.Count -ne 1) { throw 'GitHub release credential unavailable' }
$token = ([string]$line[0]).Substring(9)
$raw = $null
$line = $null
$headers = @{
    Authorization = ('Bearer ' + $token)
    Accept = 'application/vnd.github+json'
    'X-GitHub-Api-Version' = '2022-11-28'
    'User-Agent' = 'ProstoKVN-0.33.0-release'
}
try {
    $api = 'https://api.github.com/repos/' + $repo
    $head = Invoke-RestMethod -Uri ($api + '/commits/main') -Headers $headers -TimeoutSec 30
    if ($head.sha -ne $sourceCommit) { throw 'Remote main no longer matches the verified release source' }
    $release = $null
    try { $release = Invoke-RestMethod -Uri ($api + '/releases/tags/' + $tag) -Headers $headers -TimeoutSec 30 }
    catch { if ([int]$_.Exception.Response.StatusCode -ne 404) { throw } }
    if ($release -and -not $release.draft) { throw ('Release already public: ' + $release.html_url) }
    $notes = [IO.File]::ReadAllText((Join-Path $root 'release\RELEASE-BODY-v0.33.0.md'))
        $notes += "`n`n## SHA-256`n`n"
        foreach ($name in @($assets[0], $assets[2]) | Where-Object { $hashes.ContainsKey($_) }) {
            $notes += '- ' + $name + ': `' + $hashes[$name] + '`' + "`n"
        }
        $notes += "`nИсходники релиза: [" + $sourceCommit.Substring(0,7) + '](https://github.com/' + $repo + '/commit/' + $sourceCommit + ").`n"
    if (-not $release) {
        $payload = @{
            tag_name = $tag; target_commitish = $sourceCommit
            name = 'ProstoKVN 0.33.0 — выбор приложений, компактный интерфейс и VLESS'
            body = $notes; draft = $true; prerelease = $false; generate_release_notes = $false
        } | ConvertTo-Json -Depth 5
        $release = Invoke-RestMethod -Uri ($api + '/releases') -Headers $headers -Method Post `
            -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($payload)) -TimeoutSec 60
        Write-Output ('DRAFT_CREATED=' + $release.id)
    } else {
        $bodyUpdate = @{ body = $notes } | ConvertTo-Json
        $release = Invoke-RestMethod -Uri ($api + '/releases/' + $release.id) -Headers $headers -Method Patch `
            -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($bodyUpdate)) -TimeoutSec 60
    }
    foreach ($name in $uploadAssets) {
        $path = Join-Path $root ('dist\' + $name)
        $existing = @($release.assets | Where-Object name -eq $name)
        if ($existing.Count -eq 1) {
            if ([long]$existing[0].size -ne (Get-Item -LiteralPath $path).Length) { throw ('Existing asset mismatch: ' + $name) }
            Write-Output ('ASSET_ALREADY_UPLOADED=' + $name)
            continue
        }
        $upload = ($release.upload_url -replace '\{\?name,label\}$','') + '?name=' + [Uri]::EscapeDataString($name)
        $mime = if ($name.EndsWith('.zip')) { 'application/zip' } elseif ($name.EndsWith('.sha256')) { 'text/plain' } else { 'application/octet-stream' }
        $asset = Invoke-RestMethod -Uri $upload -Headers $headers -Method Post -ContentType $mime -InFile $path -TimeoutSec 600
        if ($asset.state -ne 'uploaded' -or [long]$asset.size -ne (Get-Item -LiteralPath $path).Length) { throw ('Incomplete upload: ' + $name) }
        Write-Output ('UPLOADED=' + $name + ' BYTES=' + $asset.size)
    }
    $release = Invoke-RestMethod -Uri ($api + '/releases/' + $release.id) -Headers $headers -TimeoutSec 30
    foreach ($name in $uploadAssets) {
        $matching = @($release.assets | Where-Object { $_.name -eq $name -and $_.state -eq 'uploaded' })
        if ($matching.Count -ne 1 -or [long]$matching[0].size -ne (Get-Item -LiteralPath (Join-Path $root ('dist\' + $name))).Length) {
            throw ('Uploaded asset missing or incorrect: ' + $name)
        }
        if ($hashes.ContainsKey($name)) {
            if (-not $matching[0].PSObject.Properties['digest'] -or $matching[0].digest -ne ('sha256:' + $hashes[$name])) {
                throw ('Remote SHA-256 mismatch: ' + $name)
            }
        }
    }
    Write-Output ('REMOTE_ASSETS_VERIFIED=' + $uploadAssets.Count)
    if ($ZipOnly) { Write-Output 'ZIP_DRAFT_READY'; return }
    $deadline = [DateTime]::UtcNow.AddMinutes(10)
    $previousCi = ''
    do {
        $runs = Invoke-RestMethod -Uri ($api + '/actions/runs?head_sha=' + $sourceCommit + '&event=push&per_page=20') -Headers $headers -TimeoutSec 30
        $builds = @($runs.workflow_runs | Where-Object name -eq 'Build ProstoKVN')
        $ciState = ($builds | ForEach-Object { $_.status + '/' + $_.conclusion }) -join ', '
        if ($ciState -ne $previousCi) { Write-Output ('GITHUB_CI=' + $ciState); $previousCi = $ciState }
        if ($builds.Count -gt 0 -and @($builds | Where-Object status -ne 'completed').Count -eq 0) {
            if (@($builds | Where-Object conclusion -ne 'success').Count -gt 0) { throw 'GitHub build failed; release remains a draft' }
            break
        }
        if ([DateTime]::UtcNow -gt $deadline) { throw 'GitHub build timed out; release remains a draft' }
        Start-Sleep -Seconds 10
    } while ($true)
    $published = Invoke-RestMethod -Uri ($api + '/releases/' + $release.id) -Headers $headers -Method Patch `
        -ContentType 'application/json' -Body '{"draft":false,"make_latest":"true"}' -TimeoutSec 60
    $latest = Invoke-RestMethod -Uri ($api + '/releases/latest') -Headers $headers -TimeoutSec 30
    if ($latest.tag_name -ne $tag -or $latest.draft -or $latest.prerelease) { throw 'Latest stable release verification failed' }
    Write-Output ('RELEASE_PUBLISHED=' + $published.html_url)
    Write-Output ('SOURCE_COMMIT=' + $sourceCommit)
} finally { $token = $null; $headers = $null }
