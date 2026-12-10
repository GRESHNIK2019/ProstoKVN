$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root='D:\VEGACRMP_DEV\tools\vega_vpn_client'
$work=(Get-Content (Join-Path $root 'dist\release-staging-v0302-path.txt') -Raw).Trim()
if($work -notlike ($env:TEMP+'\ProstoKVN-v0302-public-*')){throw 'Staging path cannot be verified'}
$env:GIT_TERMINAL_PROMPT='0'
$env:GCM_INTERACTIVE='never'
Copy-Item -LiteralPath (Join-Path $root 'release\README.md') -Destination (Join-Path $work 'release\README.md')
git -C $work add -- release/README.md
if($LASTEXITCODE -ne 0){throw 'Could not update README'}
git -C $work diff --cached --check
if($LASTEXITCODE -ne 0){throw 'Whitespace check failed'}
$head=(git -C $work rev-parse HEAD).Trim()
$remoteHead=(git ls-remote 'https://github.com/GRESHNIK2019/ProstoKVN.git' refs/heads/main).Split([char]9)[0].Trim()
if($head -ne 'bb05d77c5600a7b9ed113963a2a4d447f2d64420' -or $head -ne $remoteHead){
 throw ('Git branch changed; abort: local='+$head+' remote='+$remoteHead)
}
$expected=@(git -C $work diff --cached --name-only)
if($expected.Count -lt 19 -or $expected.Count -gt 25){throw ('Unexpected staged file count '+$expected.Count)}
git -C $work config user.name 'GRESHNIK2019'
git -C $work config user.email '45656626+GRESHNIK2019@users.noreply.github.com'
git -C $work commit -m 'Release v0.30.2: self-contained Windows client and stability fixes'
if($LASTEXITCODE -ne 0){throw 'Commit failed'}
$newSha=(git -C $work rev-parse HEAD).Trim()
Write-Output ('LOCAL_COMMIT='+$newSha)
git -C $work push origin HEAD:main
if($LASTEXITCODE -ne 0){throw 'Push failed; release must not be published'}
$published=(git ls-remote 'https://github.com/GRESHNIK2019/ProstoKVN.git' refs/heads/main).Split([char]9)[0].Trim()
if($published -ne $newSha){throw 'Remote HEAD mismatch after push; do not publish release'}
Set-Content -LiteralPath (Join-Path $root 'dist\release-source-v0302-commit.txt') -Value $newSha -Encoding ascii
Write-Output ('SOURCE_COMMIT_PUBLISHED='+$newSha)
Write-Output ('SOURCE_URL=https://github.com/GRESHNIK2019/ProstoKVN/commit/'+$newSha)
