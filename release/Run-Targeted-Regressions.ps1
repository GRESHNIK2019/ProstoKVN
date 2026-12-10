$ErrorActionPreference='Stop'
$root='D:\VEGACRMP_DEV\tools\vega_vpn_client'
$tests = @(
 'PROSTOKVN_GITHUB_UPDATER_TEST',
 'PROSTOKVN_MULTI_SUB_TEST',
 'PROSTOKVN_MULTI_SUB_UI_TEST',
 'PROSTOKVN_CONNECTION_VERIFY_TEST',
 'PROSTOKVN_STARTUP_SUB_TEST'
)
foreach($test in $tests) {
 $testFolder=Join-Path $env:TEMP ('ProstoKVN-regression-'+[Guid]::NewGuid().ToString('N'))
 New-Item -ItemType Directory -Path $testFolder | Out-Null
 $env:PROSTOKVN_TEST_HOME=$testFolder
 [Environment]::SetEnvironmentVariable($test,'1','Process')
 Write-Output ('RUN='+$test)
 dotnet run --no-build --project (Join-Path $root 'SmokeTest\SmokeTest.csproj') -c Release --no-launch-profile
 $exit=$LASTEXITCODE
 [Environment]::SetEnvironmentVariable($test,$null,'Process')
 if($exit -ne 0) { throw ('REGRESSION_FAILURE='+$test+' EXIT='+$exit) }
 Write-Output ('PASS_TEST='+$test)
}
Write-Output 'ALL_TARGETED_REGRESSIONS_PASS'