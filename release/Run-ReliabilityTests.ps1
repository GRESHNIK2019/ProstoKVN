$ErrorActionPreference = 'Stop'
$root = 'D:\VEGACRMP_DEV\tools\vega_vpn_client'
$testFolder = Join-Path $env:TEMP ('ProstoKVN-reliability-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $testFolder | Out-Null
$env:PROSTOKVN_TEST_HOME = $testFolder
$env:PROSTOKVN_RELIABILITY_TEST = '1'
Write-Output "ISOLATED_TEST_HOME=$testFolder"
dotnet run --project (Join-Path $root 'SmokeTest\SmokeTest.csproj') -c Release --no-launch-profile
if ($LASTEXITCODE -ne 0) { throw "Reliability tests failed: $LASTEXITCODE" }
$env:PROSTOKVN_RELIABILITY_TEST = $null
Write-Output "TESTS_COMPLETE=SUCCESS"