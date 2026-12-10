$root='D:\VEGACRMP_DEV\tools\vega_vpn_client'
Write-Output '--CLI--'
Get-Command gh,git -ErrorAction SilentlyContinue | Select-Object Name,Source | Format-Table
Write-Output '--GITHUB-CLI-AUTH-STATUS--'
if (Get-Command gh -ErrorAction SilentlyContinue) { gh auth status 2>&1 | Select-Object -First 16 }
Write-Output '--ARTIFACTS--'
foreach($name in @('ProstoKVN-v0.30.2-win-x64.zip','ProstoKVN-v0.30.2-win-x64.zip.sha256','ProstoKVN-Setup-0.30.2-UNSIGNED.exe','ProstoKVN-Setup-0.30.2-UNSIGNED.exe.sha256')){
 $path=Join-Path $root ('dist\'+$name)
 if(Test-Path $path){
    $item=Get-Item $path
    Write-Output ("FOUND name=$name size=$($item.Length)")
    if($name -like '*.zip' -or $name -like '*.exe'){Write-Output ('SHA256='+ (Get-FileHash $path -Algorithm SHA256).Hash)}
 }else {Write-Output "NOT_FOUND=$name"}
}
Write-Output '--REPO-DIRS--'
Get-ChildItem -Path $root -Force -Directory -ErrorAction SilentlyContinue | Select-Object -First 20 Name
Write-Output '--RELEASE-SCRIPTS--'
Get-ChildItem -Path (Join-Path $root 'release') -File | Select-Object Name
