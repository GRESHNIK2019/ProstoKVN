from pathlib import Path
p=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client\ProstoKVN\MainWindow.xaml.cs")
data=p.read_text(encoding="utf-8-sig")
old='''            var snapshot = profiles.ToArray();
            foreach (var profile in snapshot)
            {
                if (isWindowClosing) return;
                string url = profile.Url;
                if (!SubscriptionImporter.IsValidUrl(url)) continue;
                try
                {
                    // The injectable loader is retained for offline startup tests.
                    var result = startup && profile.Format == "auto"
                        ? await StartupSubscriptionLoader(url)
                        : await SubscriptionImporter.LoadAsync(url, profile.Format);
                    if (isWindowClosing) return;
                    if (!profiles.Contains(profile) || profile.Url != url) continue;
                    // Don't overwrite an in-progress edit for the currently selected URL.
                    if (startup && ReferenceEquals(SubscriptionList.SelectedItem, profile)
                        && SubscriptionBox.Text.Trim() != url)
                    {
                        staleEdit = true;
                        ImportSummary.Text = "Ссылка изменена";
                        AppendLog("Устаревший ответ подписки пропущен.");
                        continue;
                    }
                    StoreImportedProfile(profile, result, persist: true, select: false);
                    AppendLog($"Обновлена подписка «{profile.Name}»: {result.Nodes.Count} серверов.");
                }
                catch (Exception ex)
                {
                    failures++;
                    AppendLog($"Не удалось обновить «{profile.Name}»: {ex.GetType().Name}.");
                }
            }'''
new='''            var snapshot = profiles.ToArray();
            ImportSummary.Text = $"Обновляю подписки: {snapshot.Length} источников...";
            // Fetch at most three subscriptions concurrently; apply UI/data
            // changes strictly in profile order after all requests finish.
            using var limiter = new System.Threading.SemaphoreSlim(3, 3);
            var loads = snapshot.Select(async profile =>
            {
                string url = profile.Url;
                if (!SubscriptionImporter.IsValidUrl(url))
                    return (Profile: profile, Url: url,
                        Result: (SubscriptionImporter.Result?)null, Error: (Exception?)null);
                await limiter.WaitAsync();
                try
                {
                    var imported = startup && profile.Format == "auto"
                        ? await StartupSubscriptionLoader(url)
                        : await SubscriptionImporter.LoadAsync(url, profile.Format);
                    return (Profile: profile, Url: url,
                        Result: (SubscriptionImporter.Result?)imported, Error: (Exception?)null);
                }
                catch (Exception ex)
                {
                    return (Profile: profile, Url: url,
                        Result: (SubscriptionImporter.Result?)null, Error: (Exception?)ex);
                }
                finally { limiter.Release(); }
            }).ToArray();
            var responses = await Task.WhenAll(loads);
            foreach (var response in responses)
            {
                if (isWindowClosing) return;
                var profile = response.Profile;
                string url = response.Url;
                if (response.Error != null)
                {
                    failures++;
                    AppendLog($"Не удалось обновить «{profile.Name}»: {response.Error.GetType().Name}.");
                    continue;
                }
                if (response.Result == null || !profiles.Contains(profile) || profile.Url != url)
                    continue;
                // Do not overwrite an edit made while the requests were in flight.
                if (startup && ReferenceEquals(SubscriptionList.SelectedItem, profile)
                    && SubscriptionBox.Text.Trim() != url)
                {
                    staleEdit = true;
                    ImportSummary.Text = "Ссылка изменена";
                    AppendLog("Устаревший ответ подписки пропущен.");
                    continue;
                }
                StoreImportedProfile(profile, response.Result, persist: true, select: false);
                AppendLog($"Обновлена подписка «{profile.Name}»: {response.Result.Nodes.Count} серверов.");
            }'''
assert data.count(old)==1, f"Exact profile loop not found: {data.count(old)}"
p.write_text(data.replace(old,new),encoding="utf-8-sig")
print("PATCHED bounded parallel subscription downloads")