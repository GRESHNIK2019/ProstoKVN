$root='D:\VEGACRMP_DEV\tools\vega_vpn_client'
Write-Output '--- FILE SIZES ---'
Get-ChildItem (Join-Path $root 'ProstoKVN') -Filter *.cs -File | Sort-Object Length -Descending | Select-Object -First 14 Name,Length | Format-Table -AutoSize
Write-Output '--- KEY PATTERNS ---'
$patterns=@('DispatcherTimer','Task.Delay\(','PeriodicTimer','Thread.Sleep','\.Result\b','\.Wait\(','async void','Process.Start','ReadAllBytes','ReadAllText','WriteAllText','HttpClient\(','GetStringAsync','File\.Delete','Directory\.Delete','ProxyEnable','ConnectionVerifier','IsTransportHealthy','GetLatest','CheckAsync','Startup','Process.Exited')
Select-String -Path (Join-Path $root 'ProstoKVN\*.cs') -Pattern $patterns | Where-Object {$_.Path -notmatch 'before-'} | Group-Object Path | ForEach-Object { Write-Output ('FILE '+([IO.Path]::GetFileName($_.Name))); $_.Group | Select-Object -First 50 | ForEach-Object {Write-Output ($_.LineNumber.ToString()+': '+$_.Line.Trim()) }}
Write-Output '--- ARCHIVE TOP SIZES ---'
Get-ChildItem (Join-Path $root 'dist\ProstoKVN-v0.30.2-win-x64') -Recurse -File | Sort-Object Length -Descending | Select-Object -First 25 FullName,Length | Format-Table -AutoSize
Write-Output '--- FULL PACKAGE ---'
$items=Get-ChildItem (Join-Path $root 'dist\ProstoKVN-v0.30.2-win-x64') -Recurse -File
Write-Output ('COUNT='+$items.Count+' UNCOMPRESSED_MB='+[Math]::Round((($items|Measure-Object Length -Sum).Sum)/1MB,1))
