from pathlib import Path
path=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client\ProstoKVN\MainWindow.xaml.cs")
source=path.read_text(encoding="utf-8-sig")
source=source.replace("    private List<ProxyNode> nodes = new();","""    private List<ProxyNode> nodes = new();
    private List<SubscriptionProfile> profiles = new();
    private readonly Dictionary<string, List<ProxyNode>> profileNodes = new();
    private bool suppressProfileSelection;""",1)
source=source.replace('        SubscriptionBox.Text = UserStore.DecryptUrl(settings.ProtectedUrl);',"""        profiles = SubscriptionProfileStore.Load(settings);
        RefreshSubscriptionList(profiles.FirstOrDefault());""",1)
start=source.index("    private async Task LoadSavedSubscriptionAsync()")
end=source.index("    private async void Connect_Click(",start)
replacement=r'''    private void RefreshSubscriptionList(SubscriptionProfile? chosen = null)
    {
        suppressProfileSelection = true;
        string? id = chosen?.Id ?? (SubscriptionList.SelectedItem as SubscriptionProfile)?.Id;
        SubscriptionList.ItemsSource = null;
        SubscriptionList.ItemsSource = profiles.ToList();
        SubscriptionList.SelectedItem = profiles.FirstOrDefault(p => p.Id == id);
        suppressProfileSelection = false;
        DisplaySelectedSubscription();
        ImportSummary.Text = $"{profiles.Count} подписок • {nodes.Count} серверов";
    }

    private void DisplaySelectedSubscription()
    {
        if (suppressProfileSelection) return;
        var selected = SubscriptionList.SelectedItem as SubscriptionProfile;
        SubscriptionNameBox.Text = selected?.Name ?? "";
        SubscriptionBox.Text = selected?.Url ?? "";
        string selectedFormat = selected?.Format ?? "auto";
        foreach (var option in SubscriptionFormatBox.Items.OfType<ComboBoxItem>())
            if ((string?)option.Tag == selectedFormat)
            {
                SubscriptionFormatBox.SelectedItem = option;
                break;
            }
        RemoveSubscriptionButton.IsEnabled = selected != null;
        ProfileStatusText.Text = selected == null
            ? "Укажи название и HTTPS-ссылку нового источника"
            : $"{selected.NodeCount} серверов • {selected.DetectedFormat}" +
              (selected.LastUpdatedUtc.HasValue
                  ? $" • {selected.LastUpdatedUtc.Value.ToLocalTime():dd.MM HH:mm}" : "");
    }

    private void SubscriptionList_SelectionChanged(object sender, SelectionChangedEventArgs e)
        => DisplaySelectedSubscription();

    private void NewSubscription_Click(object sender, RoutedEventArgs e)
    {
        SubscriptionList.SelectedItem = null;
        SubscriptionNameBox.Focus();
    }

    private void RemoveSubscription_Click(object sender, RoutedEventArgs e)
    {
        if (importing || SubscriptionList.SelectedItem is not SubscriptionProfile selected) return;
        if (MessageBox.Show(this,
            $"Удалить подписку «{selected.Name}» и убрать её серверы из списка?\n" +
            "Текущее VPN-соединение не будет разорвано.",
            "Удаление подписки", MessageBoxButton.YesNo, MessageBoxImage.Question,
            MessageBoxResult.No) != MessageBoxResult.Yes) return;
        try
        {
            var next = profiles.Where(p => p.Id != selected.Id).ToList();
            SubscriptionProfileStore.Save(next);
            profiles = next;
            profileNodes.Remove(selected.Id);
            if (profiles.Count == 0) settings.ProtectedUrl = "";
            else settings.ProtectedUrl = profiles[0].ProtectedUrl;
            UserStore.SaveSettings(settings);
            RebuildServerList();
            RefreshSubscriptionList(profiles.FirstOrDefault());
            AppendLog("Удалена подписка: " + selected.Name);
        }
        catch (Exception ex)
        {
            AppendLog("Не удалось удалить подписку: " + ex.GetType().Name);
            ProfileStatusText.Text = "Не удалось сохранить удаление.";
        }
    }

    private void RebuildServerList()
    {
        var preferred = (ServerBox.SelectedItem as ProxyNode)?.Name ?? settings.SelectedNode;
        var merged = SubscriptionProfileStore.Merge(profiles
            .Where(p => profileNodes.ContainsKey(p.Id))
            .Select(p => (p, (IReadOnlyList<ProxyNode>)profileNodes[p.Id])));
        nodes = merged;
        // Rebinding the list must never cause a VPN reconnect on its own.
        bool wasImporting = importing;
        importing = true;
        try
        {
            ServerBox.ItemsSource = null;
            ServerBox.ItemsSource = nodes;
            ServerBox.SelectedItem = nodes.FirstOrDefault(n => n.Name == preferred)
                ?? nodes.FirstOrDefault(n => n.Name.EndsWith(" · " + preferred, StringComparison.Ordinal))
                ?? nodes.FirstOrDefault();
            RefreshNodeChoices();
            UpdateEngineInfo();
        }
        finally { importing = wasImporting; }
        ImportSummary.Text = $"{profiles.Count} подписок • {nodes.Count} серверов";
    }

    private void StoreImportedProfile(SubscriptionProfile profile,
        SubscriptionImporter.Result imported, bool persist)
    {
        profileNodes[profile.Id] = imported.Nodes;
        profile.NodeCount = imported.Nodes.Count;
        profile.LastUpdatedUtc = DateTime.UtcNow;
        profile.DetectedFormat = imported.DetectedFormat;
        if (persist)
        {
            SubscriptionProfileStore.Save(profiles);
            SubscriptionCache.Save(profile.Url, imported.Nodes);
        }
        RebuildServerList();
        RefreshSubscriptionList(profile);
    }

    private void ApplyImportedSubscription(SubscriptionImporter.Result imported)
    {
        var profile = profiles.FirstOrDefault(p =>
            string.Equals(p.Url, imported.SubscriptionUrl, StringComparison.Ordinal))
            ?? new SubscriptionProfile
            {
                Name = "ProstoKVN — основная",
                ProtectedUrl = UserStore.EncryptUrl(imported.SubscriptionUrl),
                Format = "auto"
            };
        if (!profiles.Contains(profile)) profiles.Add(profile);
        settings.ProtectedUrl = profile.ProtectedUrl; // Keep rollback compatibility.
        StoreImportedProfile(profile, imported, persist: true);
        UserStore.SaveSettings(settings);
        AppendLog($"Подписка настроена: {profile.Name}, {imported.Nodes.Count} серверов.");
    }

    private async Task LoadSavedSubscriptionAsync()
    {
        if (startupSubscriptionLoadStarted) return;
        startupSubscriptionLoadStarted = true;
        if (profiles.Count == 0) return;

        foreach (var profile in profiles)
        {
            if (!SubscriptionCache.TryLoad(profile.Url, out var cached, out _)) continue;
            profileNodes[profile.Id] = cached;
            profile.NodeCount = cached.Count;
        }
        if (profileNodes.Count > 0)
        {
            RebuildServerList();
            RefreshSubscriptionList(profiles.FirstOrDefault());
            AppendLog($"Восстановлено {nodes.Count} серверов из защищённого кэша.");
        }
        await RefreshAllSubscriptionsAsync(startup: true);
    }

    private async void RefreshAllSubscriptions_Click(object sender, RoutedEventArgs e)
        => await RefreshAllSubscriptionsAsync();

    private async Task RefreshAllSubscriptionsAsync(bool startup = false)
    {
        if (importing || profiles.Count == 0) return;
        importing = true;
        ImportButton.IsEnabled = false;
        RefreshButton.IsEnabled = false;
        RefreshAllSubscriptionsButton.IsEnabled = false;
        try
        {
            int failures = 0;
            var snapshot = profiles.ToArray();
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
                        ImportSummary.Text = "Ссылка изменена";
                        AppendLog("Устаревший ответ подписки пропущен.");
                        continue;
                    }
                    StoreImportedProfile(profile, result, persist: true);
                    AppendLog($"Обновлена подписка «{profile.Name}»: {result.Nodes.Count} серверов.");
                }
                catch (Exception ex)
                {
                    failures++;
                    AppendLog($"Не удалось обновить «{profile.Name}»: {ex.GetType().Name}.");
                }
            }
            RebuildServerList();
            RefreshSubscriptionList(SubscriptionList.SelectedItem as SubscriptionProfile
                ?? profiles.FirstOrDefault());
            if (failures > 0)
                ImportSummary.Text = nodes.Count > 0
                    ? $"{nodes.Count} серверов • кэш, обновление недоступно"
                    : "Не удалось обновить подписки";
            else
                ImportSummary.Text = $"{profiles.Count} подписок • {nodes.Count} серверов";
        }
        finally
        {
            importing = false;
            if (!isWindowClosing)
            {
                ImportButton.IsEnabled = true;
                RefreshButton.IsEnabled = true;
                RefreshAllSubscriptionsButton.IsEnabled = true;
            }
        }
    }

    private async Task ImportAsync()
    {
        if (importing) return;
        string url = SubscriptionBox.Text.Trim();
        string name = SubscriptionNameBox.Text.Trim();
        string format = (SubscriptionFormatBox.SelectedItem as ComboBoxItem)?.Tag as string ?? "auto";
        if (!SubscriptionImporter.IsValidUrl(url))
        {
            ProfileStatusText.Text = "Укажи корректную HTTPS-ссылку.";
            return;
        }
        if (name.Length == 0) name = "Подписка " + (profiles.Count + 1);
        if (profiles.Count >= 30 && SubscriptionList.SelectedItem is not SubscriptionProfile)
        {
            ProfileStatusText.Text = "Максимум 30 подписок.";
            return;
        }

        importing = true;
        ImportButton.IsEnabled = false;
        RefreshButton.IsEnabled = false;
        RefreshAllSubscriptionsButton.IsEnabled = false;
        ProfileStatusText.Text = "Определяю формат и загружаю серверы...";
        try
        {
            var imported = await SubscriptionImporter.LoadAsync(url, format);
            if (isWindowClosing) return;
            var selected = SubscriptionList.SelectedItem as SubscriptionProfile;
            var duplicate = profiles.FirstOrDefault(p => p.Url == url && p.Id != selected?.Id);
            if (duplicate != null)
                throw new InvalidOperationException("Эта подписка уже добавлена.");
            if (selected == null)
            {
                selected = new SubscriptionProfile();
                profiles.Add(selected);
            }
            string previousId = selected.Id;
            string previousUrl = selected.Url;
            selected.Name = name;
            selected.ProtectedUrl = UserStore.EncryptUrl(url);
            selected.Format = format;
            if (previousUrl.Length > 0 && previousUrl != url)
                profileNodes.Remove(previousId);
            settings.ProtectedUrl = selected.ProtectedUrl; // One legacy fallback for rollback.
            StoreImportedProfile(selected, imported, persist: true);
            UserStore.SaveSettings(settings);
            AppendLog($"Добавлена/обновлена подписка «{selected.Name}»: {imported.Nodes.Count} серверов.");
        }
        catch (Exception ex)
        {
            ProfileStatusText.Text = "Не удалось импортировать. Проверь ссылку и формат.";
            AppendLog("Импорт подписки: " + ex.GetType().Name);
        }
        finally
        {
            importing = false;
            ImportButton.IsEnabled = true;
            RefreshButton.IsEnabled = true;
            RefreshAllSubscriptionsButton.IsEnabled = true;
        }
    }

    private async void Import_Click(object sender, RoutedEventArgs e) => await ImportAsync();
    private async void Refresh_Click(object sender, RoutedEventArgs e)
        => await RefreshAllSubscriptionsAsync();

'''
source=source[:start]+replacement+source[end:]
# Changing unrelated settings must not persist a half-edited new subscription
src='''        var url = SubscriptionBox.Text.Trim();
        if (Uri.TryCreate(url, UriKind.Absolute, out var uri) && uri.Scheme == "https")
            settings.ProtectedUrl = UserStore.EncryptUrl(url);'''
dst='''        if (SubscriptionList.SelectedItem is SubscriptionProfile selectedProfile)
            settings.ProtectedUrl = selectedProfile.ProtectedUrl;'''
assert source.count(src)==1
source=source.replace(src,dst,1)
# Connect should load all sources instead of attempting a blank editor import.
src='''            if (nodes.Count == 0 && !SubscriptionImporter.IsValidUrl(SubscriptionBox.Text))
            {
                ShowOnboarding();
                return;
            }
            if (nodes.Count == 0 && SubscriptionImporter.IsValidUrl(SubscriptionBox.Text))
                await ImportAsync();'''
dst='''            if (nodes.Count == 0 && profiles.Count == 0)
            {
                if (SubscriptionImporter.IsValidUrl(SubscriptionBox.Text))
                    await ImportAsync();
                else
                {
                    ShowOnboarding();
                    return;
                }
            }
            if (nodes.Count == 0 && profiles.Count > 0)
                await RefreshAllSubscriptionsAsync();'''
assert source.count(src)==1
source=source.replace(src,dst,1)
path.write_text(source,encoding="utf-8-sig",newline="\r\n")
print("MAINWINDOW_MULTI_SUBSCRIPTIONS_WIRED")
print("SOURCE_LINES",len(source.splitlines()))
