from pathlib import Path
p=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client\release\Build-Release.ps1")
s=p.read_text(encoding="utf-8-sig")
start=s.index("    # Release must work on Windows x64 without installing the .NET Desktop Runtime.")
end=s.index("    Copy-Item (Join-Path $old 'core')",start)
replacement=r'''    # GUI is self-contained WPF; updater is a compact standalone NativeAOT exe.
    foreach ($required in @('ProstoKVN.exe', 'ProstoKVN.dll',
        'ProstoKVN.runtimeconfig.json', 'coreclr.dll', 'hostfxr.dll',
        'hostpolicy.dll', 'PresentationFramework.dll')) {
        if (-not (Test-Path (Join-Path $out $required))) {
            throw "Self-contained app is missing: $required"
        }
    }
    $runtime = Get-Content (Join-Path $out 'ProstoKVN.runtimeconfig.json') -Raw | ConvertFrom-Json
    if ($runtime.runtimeOptions.PSObject.Properties.Name -contains 'frameworks' -or
        $runtime.runtimeOptions.PSObject.Properties.Name -contains 'framework') {
        throw 'Framework-dependent app configuration detected'
    }
    $nativeHelper = Join-Path $helper 'ProstoKVN.Updater.exe'
    if (-not (Test-Path $nativeHelper) -or (Get-Item $nativeHelper).Length -lt 500000) {
        throw 'Native updater is missing or unexpectedly small'
    }
    if (Test-Path (Join-Path $helper 'coreclr.dll')) {
        throw 'Updater unexpectedly includes a second .NET runtime'
    }
    # Symbols stay on the development machine rather than in the public ZIP.
    $symbolDir = Join-Path $dist 'symbols'
    foreach ($entry in @(
        @{ Source = (Join-Path $out 'ProstoKVN.pdb'); Name = "ProstoKVN-$tag.pdb" },
        @{ Source = (Join-Path $helper 'ProstoKVN.Updater.pdb'); Name = "ProstoKVN.Updater-$tag.pdb" }
    )) {
        if (Test-Path $entry.Source) {
            New-Item -ItemType Directory -Path $symbolDir -Force | Out-Null
            $symbolTarget = Join-Path $symbolDir $entry.Name
            if (Test-Path $symbolTarget) { throw "Symbol backup already exists: $symbolTarget" }
            Move-Item -LiteralPath $entry.Source -Destination $symbolTarget
        }
    }
'''
p.write_text(s[:start]+replacement+s[end:],encoding="utf-8-sig")
print("Updated Build-Release to NativeAOT updater validation")