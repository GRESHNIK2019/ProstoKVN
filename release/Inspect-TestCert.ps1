Get-ChildItem Cert:\CurrentUser\My | Where-Object { $_.Subject -eq 'CN=ProstoKVN Development (TEST ONLY)' } | ForEach-Object {
 Write-Output ('CERT=' + $_.Subject)
 Write-Output ('PRIVATE=' + $_.HasPrivateKey)
 $_.EnhancedKeyUsageList | Format-List *
 $_.Extensions | Where-Object { $_.Oid.Value -eq '2.5.29.37' } | ForEach-Object {Write-Output ('RAW_EKU=' + $_.Format($false)) }
}