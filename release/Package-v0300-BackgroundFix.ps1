$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root='D:\VEGACRMP_DEV\tools\vega_vpn_client'
$dist=Join-Path $root 'dist'
$previous=Join-Path $dist 'ProstoKVN-v0.30.0-win-x64'
$work=Join-Path $dist 'ProstoKVN-v0.30.0-background-fixed'
$zip=Join-Path $dist 'ProstoKVN-v0.30.0-win-x64.zip'
$checksum=$zip+'.sha256'
$temporary=Join-Path $dist 'ProstoKVN-v0.30.0-candidate.zip'
$backup=Join-Path $dist ('archive-before-background-fix-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
if(!(Test-Path (Join-Path $previous 'core\mihomo.exe'))){throw 'Packaged cores missing'}
foreach($p in @($work,$temporary,$backup)){if(Test-Path $p){throw ('Path already in use: '+$p)}}
New-Item -ItemType Directory -Path $work -Force | Out-Null
Push-Location $root
try{
    dotnet publish '.\ProstoKVN\ProstoKVN.csproj' -c Release -r win-x64 --self-contained false -o $work --nologo -v quiet
    if($LASTEXITCODE -ne 0){throw 'Client publish failed'}
    $helper=Join-Path $work 'updater'
    New-Item -ItemType Directory -Path $helper -Force | Out-Null
    dotnet publish '.\Updater\ProstoKVN.Updater.csproj' -c Release -r win-x64 --self-contained false -o $helper --nologo -v quiet
    if($LASTEXITCODE -ne 0){throw 'Updater publish failed'}
    Copy-Item (Join-Path $previous 'core') (Join-Path $work 'core') -Recurse
    Copy-Item (Join-Path $previous 'licenses') (Join-Path $work 'licenses') -Recurse
    Copy-Item (Join-Path $root 'release\licenses\YamlDotNet-MIT.txt') (Join-Path $work 'licenses\YamlDotNet-MIT.txt') -Force
    @'
ProstoKVN 0.30.0 — Windows x64
Multiple subscriptions: Base64/V2Ray, Mihomo YAML, sing-box JSON, Xray JSON.
Fixed bright WPF background behind subscription cards in both themes.
Subscription settings are encrypted with Windows DPAPI and stored outside this folder.
SHA-256 verified GitHub updates, separate updater. .NET Desktop Runtime 10 required.
Unsigned developer build: Microsoft SmartScreen may warn. Do not disable security software.
'@ | Set-Content -Path (Join-Path $work 'RELEASE.txt') -Encoding UTF8
    $required=@('ProstoKVN.exe','ProstoKVN.dll','YamlDotNet.dll',
        'licenses\YamlDotNet-MIT.txt','core\mihomo.exe',
        'updater\ProstoKVN.Updater.exe','updater\ProstoKVN.Updater.runtimeconfig.json')
    foreach($f in $required){if(!(Test-Path (Join-Path $work $f))){throw "Missing packaged file: $f"}}
    $files=@(Get-ChildItem $work -File -Recurse)
    $private=@($files|Where-Object{$_.Name -match '^(settings|routes|subscriptions|subscription-cache)\.json$'})
    if($private.Count){throw 'Private user settings accidentally included'}
    $assembly=[Reflection.AssemblyName]::GetAssemblyName((Join-Path $work 'ProstoKVN.dll')).Version.ToString()
    if($assembly -ne '0.30.0.0'){throw ('Unexpected application version: '+$assembly)}
    Compress-Archive -Path (Join-Path $work '*') -DestinationPath $temporary -CompressionLevel Optimal
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $archive=[IO.Compression.ZipFile]::OpenRead($temporary)
    try {
        $names=@($archive.Entries|ForEach-Object{$_.FullName.Replace('\','/')})
        foreach($requiredEntry in @('ProstoKVN.exe','ProstoKVN.dll','YamlDotNet.dll',
            'licenses/YamlDotNet-MIT.txt','core/mihomo.exe','updater/ProstoKVN.Updater.exe')){
            if($names -notcontains $requiredEntry){throw ('ZIP missing '+$requiredEntry)}
        }
    } finally{$archive.Dispose()}
    $sha=(Get-FileHash $temporary -Algorithm SHA256).Hash.ToLowerInvariant()
    New-Item -ItemType Directory -Path $backup -Force | Out-Null
    Copy-Item $zip (Join-Path $backup 'ProstoKVN-v0.30.0-win-x64.zip')
    Copy-Item $checksum (Join-Path $backup 'ProstoKVN-v0.30.0-win-x64.zip.sha256')
    Move-Item -LiteralPath $temporary -Destination $zip -Force
    Set-Content -Path $checksum -Value ($sha+'  ProstoKVN-v0.30.0-win-x64.zip') -Encoding ascii
    if((Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'Final ZIP hash mismatch'}
    'FINAL_RELEASE_ZIP='+$zip
    'FINAL_RELEASE_SHA256='+$sha
    'FINAL_RELEASE_MB='+[Math]::Round((Get-Item $zip).Length/1MB,1)
    'PREVIOUS_ARCHIVE_BACKUP='+$backup
    'PREVIOUS_PACKAGE_FOLDER_UNCHANGED=True'
    'PACKAGE_VERSION='+$assembly
    'RELEASE_READY=True'
}
finally{Pop-Location}
