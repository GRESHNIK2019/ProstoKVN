$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$api='https://api.github.com/repos/GRESHNIK2019/ProstoKVN'
$oldTag='v0.29.0'
$newTag='v0.29.1'
$env:GCM_INTERACTIVE='never'
$credentials=@('protocol=https','host=github.com','') -join ([char]10)
$secretLines=@($credentials|git credential fill 2>$null|Where-Object{$_ -like 'password=*'}|Select-Object -First 1)
if($secretLines.Count -ne 1){throw 'GitHub authentication unavailable'}
$token=([string]$secretLines[0]).Substring(9)
$credentials=$null;$secretLines=$null
$headers=@{
 Authorization=('Bearer '+$token)
 Accept='application/vnd.github+json'
 'X-GitHub-Api-Version'='2022-11-28'
 'User-Agent'='ProstoKVN-release-cleanup'
}
$latest=Invoke-RestMethod -Uri "$api/releases/latest" -Headers $headers -TimeoutSec 30
if($latest.tag_name -ne $newTag -or $latest.draft){throw 'New stable release is not the latest published version'}
$assetName="ProstoKVN-$newTag-win-x64.zip"
$sumName=$assetName+'.sha256'
if(@($latest.assets|Where-Object {$_.name -eq $assetName -and $_.state -eq 'uploaded'}).Count -ne 1 -or
   @($latest.assets|Where-Object {$_.name -eq $sumName -and $_.state -eq 'uploaded'}).Count -ne 1){
   throw 'New release assets are incomplete; old release must be retained'
}
$oldRelease=$null
try {$oldRelease=Invoke-RestMethod -Uri "$api/releases/tags/$oldTag" -Headers $headers -TimeoutSec 30}
catch {if($_.Exception.Response.StatusCode.value__ -ne 404){throw}}
if($oldRelease){
  if($oldRelease.tag_name -ne $oldTag){throw 'Old tag mismatch; refused'}
  Invoke-RestMethod -Uri "$api/releases/$($oldRelease.id)" -Method Delete -Headers $headers -TimeoutSec 30 | Out-Null
  'OLD_RELEASE_DELETED='+$oldTag
}
else{'OLD_RELEASE_ALREADY_ABSENT='+$oldTag}
try{
  Invoke-RestMethod -Uri "$api/git/refs/tags/$oldTag" -Method Delete -Headers $headers -TimeoutSec 30 | Out-Null
  'OLD_TAG_DELETED='+$oldTag
}
catch{
  if($_.Exception.Response.StatusCode.value__ -ne 404){throw}
  'OLD_TAG_ALREADY_ABSENT='+$oldTag
}
$newLatest=Invoke-RestMethod -Uri "$api/releases/latest" -Headers $headers -TimeoutSec 30
if($newLatest.tag_name -ne $newTag -or $newLatest.draft){throw 'Latest version changed unexpectedly'}
'CONFIRMED_LATEST='+$newLatest.html_url
try{
  $oldCheck=Invoke-RestMethod -Uri "$api/releases/tags/$oldTag" -Headers $headers -TimeoutSec 30
  throw 'Old published release still exists'
}
catch{
  if($_.Exception.Response.StatusCode.value__ -ne 404){throw}
  'CONFIRMED_OLD_RELEASE_ABSENT'
}
$token=$null;$headers=$null
