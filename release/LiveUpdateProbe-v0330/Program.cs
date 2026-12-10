using ProstoKVN;
var expectedHash = Environment.GetEnvironmentVariable("PROSTOKVN_EXPECTED_RELEASE_SHA256")
    ?? throw new Exception("Expected release checksum is required");
var update = await GitHubUpdateService.CheckAsync(new Version(0,30,2));
if (update?.Tag != "v0.33.0" || update.Version != new Version(0,33,0))
    throw new Exception("Old client does not discover 0.33.0");
if (!update.ZipUrl.EndsWith("/v0.33.0/ProstoKVN-v0.33.0-win-x64.zip", StringComparison.Ordinal)
    || !update.Sha256.Equals(expectedHash, StringComparison.OrdinalIgnoreCase))
    throw new Exception("Published archive URL or checksum does not match the verified package");
Console.WriteLine("LIVE_UPGRADE_DISCOVERY=PASS; tag=" + update.Tag + "; bytes=" + update.DownloadSize);
if (await GitHubUpdateService.CheckAsync(new Version(0,33,0)) != null)
    throw new Exception("Current client is offered the same version");
Console.WriteLine("UP_TO_DATE_CLIENT_CHECK=PASS");
