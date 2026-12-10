$ErrorActionPreference = 'Stop'
$root = 'D:\VEGACRMP_DEV\tools\vega_vpn_client'
$dest = Join-Path $root 'backup-before-reliability-v0302-20261104'
if (Test-Path $dest) { throw 'Backup already exists' }
New-Item -ItemType Directory -Path $dest | Out-Null
foreach ($file in @(
'ProstoKVN\VpnCore.cs','ProstoKVN\App.xaml.cs','ProstoKVN\ModelsAndSubscription.cs',
'ProstoKVN\MainWindow.xaml.cs','ProstoKVN\SubscriptionTransport.cs',
'ProstoKVN\GitHubUpdateService.cs','Updater\Program.cs',
'release\ProstoKVN.iss','release\Build-Release.ps1')) {
  $target = Join-Path $dest $file
  New-Item -ItemType Directory -Path (Split-Path $target -Parent) -Force | Out-Null
  Copy-Item -LiteralPath (Join-Path $root $file) -Destination $target
}
Write-Output "BACKUP_DONE=$dest"
Write-Output "PYTHON=$(Get-Command python -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)"