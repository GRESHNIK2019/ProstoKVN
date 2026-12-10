$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root='D:\VEGACRMP_DEV\tools\vega_vpn_client'
$env:GIT_TERMINAL_PROMPT='0'
$env:GCM_INTERACTIVE='never'
$work=Join-Path $env:TEMP ('ProstoKVN-v0302-public-'+[guid]::NewGuid().ToString('N'))
git clone --quiet https://github.com/GRESHNIK2019/ProstoKVN.git $work
if($LASTEXITCODE -ne 0){throw 'Failed cloning repository'}
$head=(git -C $work rev-parse HEAD).Trim()
if($head -ne 'bb05d77c5600a7b9ed113963a2a4d447f2d64420'){
 throw ('Unexpected current main commit; abort publication: '+$head)
}
$syncFolders=@('ProstoKVN','ProstoKVN\Themes','Updater','SmokeTest','SmokeTest\UpdaterFixture')
foreach($folder in $syncFolders) {
 $from=Join-Path $root $folder
 $to=Join-Path $work $folder
 New-Item -Path $to -ItemType Directory -Force | Out-Null
 Get-ChildItem -Path $from -File | Where-Object {
  $_.Name -match '\.(cs|csproj|xaml)$' -and
  $_.Name -notmatch '\.before-|\.bak$'
 } | ForEach-Object {
  Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $to $_.Name) -Force
  $relative=Join-Path $folder $_.Name
  git -C $work add -- ($relative.Replace('\','/'))
  if($LASTEXITCODE -ne 0){throw ('Unable to stage '+$relative)}
 }
}
$releaseFiles=@(
 'Build-Release.ps1','Build-Installer.ps1','ProstoKVN.iss','README.md',
 'INSTALLER-SIGNING.md','CHANGELOG-v0.30.2-reliability.md'
)
foreach($name in $releaseFiles){
 $src=Join-Path $root ('release\'+$name)
 if(!(Test-Path $src)){throw ('Missing release script: '+$src)}
 $target=Join-Path $work ('release\'+$name)
 Copy-Item -LiteralPath $src -Destination $target -Force
 git -C $work add -- ('release/'+$name)
 if($LASTEXITCODE -ne 0){throw ('Unable to stage '+$name)}
}
$files=@(git -C $work diff --cached --name-only)
if($files.Count -lt 4){throw ('Unreasonably small changeset: '+$files.Count)}
$bad=@($files|Where-Object {
 $_ -match '(^|/)(bin|obj|core|dist|backup-[^/]+)/|\.before-|settings\.json|routes\.json|subscription-cache|\.pfx$|\.pem$|\.key$|\.exe$|\.zip$'
})
if($bad.Count){throw ('Disallowed staged path(s): '+($bad -join ', '))}
$patterns=@(
 'ghp_[A-Za-z0-9]{20,}',
 'github_pat_[A-Za-z0-9_]{20,}',
 'sk-proj-[A-Za-z0-9_-]{20,}',
 'BEGIN (?:RSA|OPENSSH|EC) PRIVATE KEY',
 'https?://[^\s"'']+/(?:sub|json)/[A-Za-z0-9_-]{16,}'
)
foreach($file in $files){
 $content=Get-Content -LiteralPath (Join-Path $work $file) -Raw -ErrorAction Stop
 foreach($rx in $patterns) {
  if($content -match $rx){throw ('Possible secret pattern in '+$file)}
 }
}
git -C $work diff --cached --check
if($LASTEXITCODE -ne 0){throw 'Whitespace errors'}
$manifest=Join-Path $root 'dist\release-staging-v0302-path.txt'
if(Test-Path $manifest){throw 'Staging manifest already exists'}
Set-Content -LiteralPath $manifest -Value $work -Encoding utf8
Write-Output ('STAGING_PATH='+$work)
Write-Output ('BASE_SHA='+$head)
Write-Output ('STAGED_FILES='+$files.Count)
foreach($name in $files){Write-Output ('CHANGED='+$name)}
Write-Output '--DIFF-STAT--'
git -C $work diff --cached --stat
Write-Output 'SOURCE_STAGE_READY'
