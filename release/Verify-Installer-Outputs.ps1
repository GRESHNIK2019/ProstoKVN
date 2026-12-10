$root='D:\VEGACRMP_DEV\tools\vega_vpn_client\dist'
foreach($name in @('ProstoKVN-Setup-0.30.2.exe','ProstoKVN-Setup-0.30.2-TEST-SIGNED.exe','ProstoKVN-v0.30.2-win-x64.zip')){
 $p=Join-Path $root $name
 if(-not (Test-Path $p)){Write-Output ('MISSING='+$name);continue}
 Write-Output ('FILE='+$name)
 Write-Output ('SIZE='+(Get-Item $p).Length)
 Write-Output ('SHA256='+(Get-FileHash $p -Algorithm SHA256).Hash)
 if($name -like '*.exe') {
   $sig=Get-AuthenticodeSignature -FilePath $p
   Write-Output ('SIGN_STATUS='+$sig.Status)
   Write-Output ('SIGN_SUBJECT=' + $(if ($sig.SignerCertificate) {$sig.SignerCertificate.Subject} else {'NONE'}))
 }
}
Write-Output '---ZIP HASH FILE---'
Get-Content (Join-Path $root 'ProstoKVN-v0.30.2-win-x64.zip.sha256')
Write-Output '---TEST SETUP HASH FILE---'
Get-Content (Join-Path $root 'ProstoKVN-Setup-0.30.2-TEST-SIGNED.exe.sha256')