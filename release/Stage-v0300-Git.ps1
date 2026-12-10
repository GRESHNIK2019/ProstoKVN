$ErrorActionPreference='Stop'
$env:GIT_TERMINAL_PROMPT='0'
$env:GCM_INTERACTIVE='never'
$root='D:\VEGACRMP_DEV\tools\vega_vpn_client'
$work=Join-Path $env:TEMP ('ProstoKVN-v0300-staging-'+[guid]::NewGuid().ToString('N'))
git clone --quiet https://github.com/GRESHNIK2019/ProstoKVN.git $work
if($LASTEXITCODE -ne 0){throw 'GitHub clone failed'}
$expectedHead=(git -C $work rev-parse HEAD).Trim()
function Copy-SafeSource([string]$folder) {
    $base=Join-Path $root $folder
    $dest=Join-Path $work $folder
    $files=Get-ChildItem $base -File -Recurse -ErrorAction Stop | Where-Object {
        $_.FullName -notmatch '\\(bin|obj|\.vs|backup[^\\]*)\\' -and
        $_.Extension -in '.cs','.xaml','.csproj'
    }
    foreach($file in $files){
        $relative=$file.FullName.Substring($base.Length).TrimStart('\')
        $target=Join-Path $dest $relative
        New-Item -Path (Split-Path $target) -ItemType Directory -Force|Out-Null
        Copy-Item -LiteralPath $file.FullName -Destination $target
    }
}
foreach($folder in @('ProstoKVN','Updater','SmokeTest')){Copy-SafeSource $folder}
foreach($f in @('Build-Release.ps1','ProstoKVN.iss')){
    Copy-Item (Join-Path $root ('release\'+$f)) (Join-Path $work ('release\'+$f))
}
$licenseTarget=Join-Path $work 'release\licenses'
New-Item -Path $licenseTarget -ItemType Directory -Force|Out-Null
Copy-Item (Join-Path $root 'release\licenses\YamlDotNet-MIT.txt') (Join-Path $licenseTarget 'YamlDotNet-MIT.txt')
git -C $work add -- ProstoKVN Updater SmokeTest release/Build-Release.ps1 release/ProstoKVN.iss release/licenses/YamlDotNet-MIT.txt
if($LASTEXITCODE -ne 0){throw 'Cannot stage sources'}
$changed=@(git -C $work diff --cached --name-only)
if($changed.Count -lt 8){throw "Suspiciously small source delta: $($changed.Count)"}
$bad=@($changed|Where-Object{$_ -match '(?i)(settings\.json|routes\.json|subscriptions\.json|\.exe$|\.dll$|\.pfx$|\.pem$|\.zip$|^dist/|/bin/|/obj/|backup)'})
if($bad.Count){throw "Private/binary files staged: $($bad -join ',')"}
$patterns=@('ghp_[a-zA-Z0-9]{20,}','github_pat_[A-Za-z0-9_]{20,}',
 'sk-proj-[A-Za-z0-9_-]{20,}','BEGIN (?:RSA|OPENSSH|EC) PRIVATE KEY',
 'https?://[^\s"''<>]+/(?:sub|json)/[a-zA-Z0-9_-]{15,}')
$hits=@()
foreach($file in $changed){
    $full=Join-Path $work $file
    if(!(Test-Path $full) -or $file -notmatch '\.(cs|xaml|csproj|ps1|iss|txt)$'){continue}
    $data=[IO.File]::ReadAllText($full)
    foreach($pattern in $patterns){if($data -match $pattern){$hits+=$file;break}}
}
if($hits.Count){throw "Potential secret-bearing source files: $($hits -join ',')"}
git -C $work diff --cached --check
if($LASTEXITCODE -ne 0){throw 'Whitespace errors in commit'}
'STAGING_WORK='+$work
'HEAD_BEFORE='+$expectedHead
'CHANGED_SOURCE_FILES='+$changed.Count
'SECRET_SCAN=PASS'
'PREVIEW='
git -C $work diff --cached --stat|Select-Object -Last 26
