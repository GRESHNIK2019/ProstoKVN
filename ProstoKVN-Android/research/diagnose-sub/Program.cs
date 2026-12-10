using ProstoKVN;
using System;
using System.Linq;
using System.Threading.Tasks;
using System.Text.Json;
using System.Diagnostics;
using System.IO;
var settings=UserStore.LoadSettings();
var profiles=SubscriptionProfileStore.Load(settings);
Console.WriteLine("SAVED_PROFILE_COUNT="+profiles.Count);
var profile=profiles.FirstOrDefault();
if(profile==null){Console.WriteLine("NO_SUBSCRIPTION_TO_TEST");return;}
string url=profile.Url;
Console.WriteLine("URL_VALID="+SubscriptionImporter.IsValidUrl(url));
if(args.Contains("--push-private-to-isolated-phone")) {
    string adb=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "Android","Sdk","platform-tools","adb.exe");
    var psi=new ProcessStartInfo(adb){
        UseShellExecute=false,CreateNoWindow=true,
        RedirectStandardInput=true,RedirectStandardError=true,
        RedirectStandardOutput=true
    };
    foreach(var arg in new[]{"exec-in","run-as","online.prostokvn.android.protocoltest",
        "sh","-c","cat > files/import-diagnostic.tmp"}) psi.ArgumentList.Add(arg);
    using var process=Process.Start(psi) ?? throw new Exception("Unable to start ADB");
    await process.StandardInput.WriteAsync(url);
    await process.StandardInput.FlushAsync();
    process.StandardInput.Close();
    await process.WaitForExitAsync();
    if(process.ExitCode!=0)throw new Exception("ADB secure import handoff failed "+process.ExitCode);
    Console.WriteLine("SECURE_IN_APP_IMPORT_TEST_FILE_READY=True");
    return;
}
var urls=new[]{url};
if(url.Contains("/sub/",StringComparison.Ordinal)) urls=new[]{url,url.Replace("/sub/","/json/",StringComparison.Ordinal)};
for(int k=0;k<urls.Length;k++){
    try{
        var response=await SubscriptionTransport.GetStringAsync(urls[k]);
        var stripped=response.TrimStart();
        string kind=stripped.StartsWith("[")?"json_array":stripped.StartsWith("{")?"json_object":stripped.Contains("://")?"plain_share_links":stripped.StartsWith("proxies:")?"yaml":"base64_or_unknown";
        Console.WriteLine("ENDPOINT_INDEX="+k+" BODY_TYPE="+kind+" LENGTH="+response.Length);
        try {
            var parsed=UniversalSubscriptionParser.Parse(response);
            Console.WriteLine("PARSE_OK="+parsed.Nodes.Count+" FORMAT="+parsed.Format);
            Console.WriteLine("PARSED_PROTOCOL_COUNTS="+string.Join(",",
                parsed.Nodes.GroupBy(n=>n.Values.TryGetValue("type",out var val)?val?.ToString():"unknown")
                    .Select(g=>g.Key+":"+g.Count())));
        }catch(Exception ex){Console.WriteLine("PARSE_ERROR_CLASS="+ex.GetType().Name);}
    }catch(Exception ex){Console.WriteLine("FETCH_ERROR_INDEX="+k+" CLASS="+ex.GetType().Name);}
}
