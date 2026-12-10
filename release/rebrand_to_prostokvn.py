from pathlib import Path
import re
root=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client")
old=root/"VegaVpn"
new=root/"ProstoKVN"
assert old.is_dir() and not new.exists()
# Rename the project folder (source only, do not touch live binaries).
old.rename(new)
roots=[new,root/"Updater",root/"SmokeTest",root/"release"]
updated=[]
for folder in roots:
    for file in folder.rglob("*"):
        if not file.is_file() or any(s in file.parts for s in ("bin","obj")):
            continue
        if file.suffix.lower() not in (".cs",".xaml",".csproj",".ps1",".iss",".md",".yml",".json",".txt"):
            continue
        raw=file.read_bytes()
        if b"\x00" in raw[:200]:
            continue
        encoding="utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
        text=raw.decode(encoding)
        result=text.replace("VegaVpn","ProstoKVN").replace("VEGA_VPN_TEST_HOME","PROSTOKVN_TEST_HOME")
        # All documentation & tools now use the new app name. UserStore itself
        # retains exactly one legacy path for one-time migration.
        result=result.replace("VEGA VPN","ProstoKVN").replace("VEGA-VPN","ProstoKVN")
        if result!=text:
            file.write_text(result,encoding=encoding)
            updated.append(str(file.relative_to(root)))
project=new/"ProstoKVN.csproj"
# csproj has never specified assembly name: make it explicit and stable.
s=(new/"VegaVpn.csproj").read_text(encoding="utf-8-sig")
s=s.replace("<OutputType>WinExe</OutputType>","<OutputType>WinExe</OutputType>\n    <AssemblyName>ProstoKVN</AssemblyName>\n    <RootNamespace>ProstoKVN</RootNamespace>")
s=s.replace("0.29.0.0","0.29.1.0").replace("0.29.0","0.29.1")
project.write_text(s,encoding="utf-8")
(new/"VegaVpn.csproj").unlink()
# Do NOT copy the EXE over itself; the build now produces only ProstoKVN.exe.
build=root/"release"/"Build-Release.ps1"
s=build.read_text(encoding="utf-8-sig")
s=s.replace("    Copy-Item (Join-Path $out 'ProstoKVN.exe') (Join-Path $out 'ProstoKVN.exe')\n","")
s=s.replace("            (Join-Path $out 'ProstoKVN.exe'),\n            (Join-Path $out 'ProstoKVN.exe'),","            (Join-Path $out 'ProstoKVN.exe'),")
s=s.replace("'0.29.0'","'0.29.1'")
build.write_text(s,encoding="utf-8-sig")
iss=root/"release"/"ProstoKVN.iss"
s=iss.read_text(encoding="utf-8-sig").replace('0.29.0','0.29.1')
iss.write_text(s,encoding="utf-8-sig")
# Correct generated README first release name, test docs & build instructions
for path in [root/"release"/"README.md",root/"release"/"Prepare-PublicGit.ps1"]:
    s=path.read_text(encoding="utf-8-sig")
    s=s.replace('v0.29.0','v0.29.1').replace('0.29.0','0.29.1')
    path.write_text(s,encoding="utf-8-sig")
# UserStore migration is copy-only; never delete legacy content.
store=new/"ModelsAndSubscription.cs"
text=store.read_text(encoding="utf-8-sig")
start=text.index("    public static readonly string Home =")
end=text.index("    public static string ConfigPath",start)
replacement='''    private static readonly string? TestHome =
        Environment.GetEnvironmentVariable("PROSTOKVN_TEST_HOME");

    public static readonly string Home = string.IsNullOrWhiteSpace(TestHome)
        ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "ProstoKVN")
        : Path.GetFullPath(TestHome);

    // Retain this single legacy location only to import existing settings.
    private static readonly string LegacyHome = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "VEGA VPN");

    static UserStore()
    {
        if (string.IsNullOrWhiteSpace(TestHome)) MigrateLegacyData();
    }

    private static void MigrateLegacyData()
    {
        if (!Directory.Exists(LegacyHome)) return;
        // Copy rather than move. A previous client may still be running or a
        // rollback may need the original settings. Never overwrite newer data.
        Directory.CreateDirectory(Home);
        foreach (string name in new[] {
            "settings.json", "routes.json", "subscription-cache.json", "config.yaml"
        })
        {
            string source = Path.Combine(LegacyHome, name);
            string destination = Path.Combine(Home, name);
            if (!File.Exists(source) || File.Exists(destination)) continue;
            try { File.Copy(source, destination, overwrite: false); }
            catch (IOException) { /* Copy will be retried on next launch. */ }
        }
        string rules = Path.Combine(LegacyHome, "hot-rules");
        string target = Path.Combine(Home, "hot-rules");
        if (Directory.Exists(rules))
        {
            Directory.CreateDirectory(target);
            foreach (string file in Directory.EnumerateFiles(rules, "*.yaml"))
            {
                string destination = Path.Combine(target, Path.GetFileName(file));
                if (File.Exists(destination)) continue;
                try { File.Copy(file, destination, overwrite: false); }
                catch (IOException) { }
            }
        }
    }
'''
text=text[:start]+replacement+text[end:]
store.write_text(text,encoding="utf-8-sig")
# Update compilation test paths, and rename README project mention
for f in (root/"SmokeTest").rglob("*.cs"):
    if "bin" in f.parts or "obj" in f.parts:continue
    s=f.read_text(encoding="utf-8-sig")
    if s!=s.replace("v0.29.0-win-x64.zip","v0.29.1-win-x64.zip"):
        f.write_text(s.replace("v0.29.0-win-x64.zip","v0.29.1-win-x64.zip"),encoding="utf-8-sig")
print("REBRAND_SOURCE_FILES",len(updated))
for item in updated[:15]: print("UPDATED",item)
print("SOURCE_PROJECT",project)
print("LEGACY_COPY_ONLY_MIGRATION","present")
