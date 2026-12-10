$ErrorActionPreference='Stop'
$dir=Join-Path $env:TEMP ('ProstoKVN-live-update-check-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $dir | Out-Null
$csproj=@'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0-windows</TargetFramework>
    <UseWPF>true</UseWPF>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
  </PropertyGroup>
  <ItemGroup>
    <ProjectReference Include="D:\VEGACRMP_DEV\tools\vega_vpn_client\ProstoKVN\ProstoKVN.csproj" />
  </ItemGroup>
</Project>
'@
$program=@'
using ProstoKVN;
var old = await GitHubUpdateService.CheckAsync(new Version(0,30,1));
if (old is null || old.Tag != "v0.30.2")
    throw new Exception("OLD_CLIENT_UPDATE_NOT_DETECTED");
if (!old.ZipUrl.EndsWith("/v0.30.2/ProstoKVN-v0.30.2-win-x64.zip", StringComparison.Ordinal))
    throw new Exception("UNEXPECTED_ASSET_URL");
var expected = "57e0c8da50914a980841dc356deb3cf8376be6f4412455f3135ff5de96f31a75";
if (!string.Equals(old.Sha256, expected, StringComparison.OrdinalIgnoreCase))
    throw new Exception("ASSET_HASH_MISMATCH");
Console.WriteLine("LIVE_CLIENT_UPGRADE_DISCOVERY=PASS; tag="+old.Tag+"; bytes="+old.DownloadSize);
var current = await GitHubUpdateService.CheckAsync(new Version(0,30,2));
if (current != null) throw new Exception("UP_TO_DATE_CLIENT_OFFERED_SAME_VERSION");
Console.WriteLine("ALREADY_UPDATED_CLIENT_CHECK=PASS");
'@
Set-Content -LiteralPath (Join-Path $dir 'LiveUpdateProbe.csproj') -Value $csproj -Encoding utf8
Set-Content -LiteralPath (Join-Path $dir 'Program.cs') -Value $program -Encoding utf8
Write-Output ('TEST_PROJECT='+$dir)
dotnet run --project (Join-Path $dir 'LiveUpdateProbe.csproj') -c Release --nologo
if($LASTEXITCODE -ne 0){throw 'Live client update check failed'}
Write-Output 'REAL_GITHUB_UPDATE_DETECTION=PASS'
