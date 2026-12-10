$ErrorActionPreference='Stop'
$env:GIT_TERMINAL_PROMPT='0'
$env:GCM_INTERACTIVE='never'
$root='D:\VEGACRMP_DEV\tools\vega_vpn_client'
$work=Join-Path $env:TEMP ('ProstoKVN-v0301-staging-'+[guid]::NewGuid().ToString('N'))
git clone --quiet 'https://github.com/GRESHNIK2019/ProstoKVN.git' $work
if($LASTEXITCODE -ne 0){throw 'Cannot clone GitHub repository'}
$old=(git -C $work rev-parse HEAD).Trim()
if($old -ne '61f225c6f102a29d5f80e8551b54acac69a4625d'){throw ('Unexpected branch head: '+$old)}
foreach($p in @(
    'ProstoKVN\ProstoKVN.csproj',
    'SmokeTest\GitHubUpdateTests.cs',
    'release\Build-Release.ps1',
    'release\ProstoKVN.iss'
)){
    Copy-Item -LiteralPath (Join-Path $root $p) -Destination (Join-Path $work $p)
    git -C $work add -- ($p.Replace('\','/'))
    if($LASTEXITCODE -ne 0){throw "Git staging failed: $p"}
}
$files=@(git -C $work diff --cached --name-only)
if($files.Count -ne 4){throw "Expected 4 changed files, got $($files.Count)"}
git -C $work diff --cached --check
if($LASTEXITCODE -ne 0){throw 'Whitespace problems in source changes'}
foreach($f in $files){
    if((Get-Content (Join-Path $work $f) -Raw) -notmatch '0\.30\.1')
        {throw ('Version inconsistent: '+$f)}
}
'STAGING_WORK='+$work
'EXPECTED_HEAD='+$old
'FILES='+($files -join ',')
'VERSION_STAGE_VERIFIED=True'
