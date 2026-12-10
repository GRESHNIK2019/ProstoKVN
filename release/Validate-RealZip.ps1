$ErrorActionPreference='Stop'
$root='D:\VEGACRMP_DEV\tools\vega_vpn_client'
$folder=Join-Path $env:TEMP ('ProstoKVN-release-test-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $folder | Out-Null
$env:PROSTOKVN_TEST_HOME=$folder
$env:PROSTOKVN_GITHUB_UPDATER_TEST='1'
$env:PROSTOKVN_RELEASE_VALIDATION_ZIP=Join-Path $root 'dist\ProstoKVN-v0.30.2-win-x64.zip'
Write-Output ('VALIDATING_ZIP='+$env:PROSTOKVN_RELEASE_VALIDATION_ZIP)
dotnet run --project (Join-Path $root 'SmokeTest\SmokeTest.csproj') -c Release --no-launch-profile
if($LASTEXITCODE -ne 0){throw 'Archive validation failed'}
Write-Output 'PRODUCTION_ARCHIVE_VALIDATION=SUCCESS'
Write-Output ('ISOLATED_TEST_DIR='+$folder)