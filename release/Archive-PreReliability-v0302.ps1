$ErrorActionPreference='Stop'
$dist='D:\VEGACRMP_DEV\tools\vega_vpn_client\dist'
$archive=Join-Path $dist 'archive-0.30.2-before-reliability-20261104'
if(Test-Path $archive){throw 'Archive destination already exists; do not overwrite.'}
New-Item -ItemType Directory -Path $archive | Out-Null
$names=@(
 'ProstoKVN-v0.30.2-win-x64',
 'ProstoKVN-v0.30.2-win-x64.zip',
 'ProstoKVN-v0.30.2-win-x64.zip.sha256',
 'ProstoKVN-Setup-0.30.2.exe',
 'ProstoKVN-Setup-0.30.2-TEST-SIGNED.exe',
 'ProstoKVN-Setup-0.30.2-TEST-SIGNED.exe.sha256',
 'installer-stage-v0.30.2-TEST-SIGNED'
)
foreach($name in $names){
 $source=Join-Path $dist $name
 if(-not (Test-Path $source)){Write-Output "SKIPPED_NOT_FOUND=$name";continue}
 $destination=Join-Path $archive $name
 if(Test-Path $destination){throw "Destination conflict: $destination"}
 Move-Item -LiteralPath $source -Destination $destination
 Write-Output "ARCHIVED=$name"
}
Write-Output "ARCHIVE_PATH=$archive"