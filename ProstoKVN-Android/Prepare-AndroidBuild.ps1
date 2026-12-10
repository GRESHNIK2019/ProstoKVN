$ErrorActionPreference='Stop'
$root='D:\VEGACRMP_DEV\tools\vega_vpn_client\ProstoKVN-Android'
$tools=Join-Path $root 'build-tools'
$libs=Join-Path $root 'app\libs'
New-Item -ItemType Directory -Force -Path $tools,$libs|Out-Null
$g=Join-Path $tools 'gradle-8.13-bin.zip'
$aar=Join-Path $libs 'libbox.aar'
if(!(Test-Path $g)){
    & curl.exe -fLsS --retry 4 --retry-delay 2 --connect-timeout 20 --max-time 650 -o $g 'https://services.gradle.org/distributions/gradle-8.13-bin.zip'
    if($LASTEXITCODE -ne 0){throw 'Failed to download Gradle'}
}
'GRADLE_ARCHIVE_MB='+[Math]::Round((Get-Item $g).Length/1MB,1)
$release=Invoke-RestMethod 'https://api.github.com/repos/singbox-android/libbox/releases/tags/1.14.3'
$asset=@($release.assets|Where-Object{$_.name -eq 'libbox.aar'})[0]
if(!(Test-Path $aar)){
    & curl.exe -fLsS --retry 4 --retry-delay 2 --connect-timeout 20 --max-time 650 -o $aar $asset.browser_download_url
    if($LASTEXITCODE -ne 0){throw 'Failed to download libbox AAR'}
}
$expected=($asset.digest -split ':')[-1].ToLowerInvariant()
$actual=(Get-FileHash $aar -Algorithm SHA256).Hash.ToLowerInvariant()
if($actual -ne $expected){throw 'Native VPN library checksum mismatch'}
'LIBBOX_SHA256='+$actual
'LIBBOX_AAR_MB='+[Math]::Round((Get-Item $aar).Length/1MB,1)
$unpack=Join-Path $tools 'gradle-8.13'
if(!(Test-Path (Join-Path $unpack 'bin\gradle.bat'))){
    Expand-Archive -LiteralPath $g -DestinationPath $tools
}
'GRADLE_READY='+(Test-Path (Join-Path $unpack 'bin\gradle.bat'))
