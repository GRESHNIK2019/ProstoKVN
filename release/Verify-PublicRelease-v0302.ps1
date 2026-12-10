$ErrorActionPreference='Stop'
$headers=@{'User-Agent'='ProstoKVN-v0302-public-verifier';Accept='application/vnd.github+json'}
$api='https://api.github.com/repos/GRESHNIK2019/ProstoKVN/releases/latest'
$release=Invoke-RestMethod -Method Get -Uri $api -Headers $headers -TimeoutSec 30
if($release.tag_name -ne 'v0.30.2' -or $release.draft -or $release.prerelease){throw 'Stable 0.30.2 not visible via unauthenticated latest endpoint'}
$names=@(
 'ProstoKVN-v0.30.2-win-x64.zip',
 'ProstoKVN-v0.30.2-win-x64.zip.sha256',
 'ProstoKVN-Setup-0.30.2-UNSIGNED.exe',
 'ProstoKVN-Setup-0.30.2-UNSIGNED.exe.sha256'
)
$dir='D:\VEGACRMP_DEV\tools\vega_vpn_client\dist'
foreach($name in $names) {
 $matching=@($release.assets | Where-Object { $_.name -eq $name -and $_.state -eq 'uploaded' })
 if($matching.Count -ne 1){throw ('Missing asset: '+$name)}
 $asset=$matching[0]
 if($asset.size -ne (Get-Item (Join-Path $dir $name)).Length){throw ('Size mismatch: '+$name)}
 if($asset.digest -and $name -notlike '*.sha256') {
  $sha=(Get-FileHash (Join-Path $dir $name) -Algorithm SHA256).Hash.ToLowerInvariant()
  if($asset.digest -ne ('sha256:'+$sha)){throw ('Digest mismatch '+$name)}
 }
 Write-Output ('PUBLIC_ASSET_OK='+$name+' size='+$asset.size)
}
$shaUrl='https://github.com/GRESHNIK2019/ProstoKVN/releases/download/v0.30.2/ProstoKVN-v0.30.2-win-x64.zip.sha256'
$webContent=(Invoke-WebRequest -Uri $shaUrl -UseBasicParsing -TimeoutSec 60).Content
$checksumText=if($webContent -is [byte[]]){[Text.Encoding]::UTF8.GetString($webContent)}else{[string]$webContent}
$checksum=$checksumText.Trim().Split(' ')[0].ToLowerInvariant()
$local=(Get-FileHash (Join-Path $dir $names[0]) -Algorithm SHA256).Hash.ToLowerInvariant()
if($checksum -ne $local){throw 'Live download checksum differs from local ZIP'}
Write-Output 'PUBLIC_CHECKSUM_DOWNLOAD_PASS'
Write-Output ('PUBLIC_RELEASE='+$release.html_url)
Write-Output ('LATEST_TAG='+$release.tag_name)
Write-Output 'PUBLIC_RELEASE_VERIFIED'
