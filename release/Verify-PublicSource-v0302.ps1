$ErrorActionPreference='Stop'
$root='D:\VEGACRMP_DEV\tools\vega_vpn_client'
$pathFile=Join-Path $root 'dist\release-staging-v0302-path.txt'
$work=(Get-Content $pathFile -Raw).Trim()
if($work -notlike ($env:TEMP+'\ProstoKVN-v0302-public-*')){throw 'Unsafe staging path'}
Write-Output ('STAGE='+$work)
dotnet build (Join-Path $work 'SmokeTest\SmokeTest.csproj') -c Release --nologo
if($LASTEXITCODE -ne 0){throw 'Staged repo did not compile'}
Write-Output 'STAGED_SOURCE_BUILD=PASS'
$before=(git -C $work rev-parse HEAD).Trim()
if($before -ne 'bb05d77c5600a7b9ed113963a2a4d447f2d64420'){throw 'Remote HEAD changed while staging'}
git -C $work diff --cached --check
if($LASTEXITCODE -ne 0){throw 'Whitespace checks failed'}
Write-Output 'SOURCE_PREFLIGHT_PASS'
