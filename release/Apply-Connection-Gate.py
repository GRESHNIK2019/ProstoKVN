from pathlib import Path
p=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client\ProstoKVN\MainWindow.xaml.cs")
s=p.read_text(encoding="utf-8-sig")
def patch(old,new):
    global s
    n=s.count(old)
    if n!=1: raise RuntimeError(f"Expected 1, found {n}: {old[:140]!r}")
    s=s.replace(old,new)
patch(
'''    private readonly System.Threading.SemaphoreSlim reloadGate = new(1, 1);''',
'''    private readonly System.Threading.SemaphoreSlim reloadGate = new(1, 1);
    private readonly System.Threading.SemaphoreSlim connectionGate = new(1, 1);
    private bool shutdownFinalized;
    private int consecutiveFailedVpnChecks;''')
patch(
'''        Closing += (_, _) =>
        {
            isWindowClosing = true;
            recovery.Disable();
            monitorTimer.Stop();
            learnTimer.Stop();
            learnedRulesBatchTimer.Stop();
            learner.Dispose();
            core.Dispose();
        };''',
'''        Closing += async (_, args) =>
        {
            if (shutdownFinalized) return;
            // Delay closing until an in-flight StartAsync releases the gate,
            // otherwise the core can turn the system proxy back on after exit.
            args.Cancel = true;
            isWindowClosing = true;
            recovery.Disable();
            ++connectionRevision;
            monitorTimer.Stop();
            learnTimer.Stop();
            learnedRulesBatchTimer.Stop();
            await connectionGate.WaitAsync();
            try
            {
                learner.Dispose();
                core.Dispose();
            }
            finally
            {
                shutdownFinalized = true;
                connectionGate.Release();
                Close();
            }
        };''')
patch(
'''    private async void Connect_Click(object sender, RoutedEventArgs e)''',
'''    /// <summary>
    /// Serialize connection transitions and abandon stale requests after a
    /// server change, manual disconnect, or application shutdown.
    /// </summary>
    private async Task<bool> StartCoreForRevisionAsync(int revision)
    {
        if (isWindowClosing) return false;
        await connectionGate.WaitAsync();
        try
        {
            if (isWindowClosing || !recovery.Desired || revision != connectionRevision)
                return false;
            await core.StartAsync(nodes, rules, settings);
            if (isWindowClosing || !recovery.Desired || revision != connectionRevision)
            {
                core.Stop();
                return false;
            }
            return true;
        }
        finally { connectionGate.Release(); }
    }

    private async void Connect_Click(object sender, RoutedEventArgs e)''')
patch(
'''            recovery.Enable();
            ++connectionRevision;
            vpnExitVerified = false;
            await core.StartAsync(nodes, rules, settings);
            meter.Reset();''',
'''            recovery.Enable();
            int revision = ++connectionRevision;
            vpnExitVerified = false;
            consecutiveFailedVpnChecks = 0;
            if (!await StartCoreForRevisionAsync(revision)) return;
            meter.Reset();''')
patch(
'''    private void Disconnect_Click(object sender, RoutedEventArgs e)
    {
        ++connectionRevision;
        vpnExitVerified = false;
        recovery.Disable();
        core.Stop();
        meter.Reset();
        RecoveryText.Text = "Автовосстановление отключено вручную";
        LatencyText.Text = "HTTPS-задержка: нет данных";
        UdpText.Text = "UDP: нет данных";
        StatusLabel.Text = "Не подключено";
        StatusLabel.Foreground = System.Windows.Media.Brushes.LightGray;
        AppendLog("Подключение остановлено, прежний системный прокси восстановлен.");
    }''',
'''    private async void Disconnect_Click(object sender, RoutedEventArgs e)
    {
        ++connectionRevision;
        vpnExitVerified = false;
        consecutiveFailedVpnChecks = 0;
        recovery.Disable();
        await connectionGate.WaitAsync();
        try { core.Stop(); }
        finally { connectionGate.Release(); }
        if (isWindowClosing) return;
        meter.Reset();
        RecoveryText.Text = "Автовосстановление отключено вручную";
        LatencyText.Text = "HTTPS-задержка: нет данных";
        UdpText.Text = "UDP: нет данных";
        StatusLabel.Text = "Не подключено";
        StatusLabel.Foreground = System.Windows.Media.Brushes.LightGray;
        AppendLog("Подключение остановлено, прежний системный прокси восстановлен.");
    }''')
patch(
'''            ++connectionRevision;
            vpnExitVerified = false;
            await core.StartAsync(nodes, rules, settings);
            learner.ResetExitCountries();''',
'''            int revision = ++connectionRevision;
            vpnExitVerified = false;
            consecutiveFailedVpnChecks = 0;
            if (!await StartCoreForRevisionAsync(revision)) return;
            learner.ResetExitCountries();''')
patch(
'''            vpnExitVerified = verification.Verified;
            StatusLabel.Text = verification.Verified''',
'''            vpnExitVerified = verification.Verified;
            consecutiveFailedVpnChecks = verification.Verified
                ? 0 : Math.Min(10, consecutiveFailedVpnChecks + 1);
            StatusLabel.Text = verification.Verified''')
patch(
'''            vpnExitVerified = false;
            StatusLabel.Text = "Соединение запущено • проверка VPN-выхода недоступна.";''',
'''            vpnExitVerified = false;
            consecutiveFailedVpnChecks = Math.Min(10, consecutiveFailedVpnChecks + 1);
            StatusLabel.Text = "Соединение запущено • проверка VPN-выхода недоступна.";''')
patch(
'''                        ++connectionRevision;
                        vpnExitVerified = false;
                        await core.StartAsync(nodes, rules, settings);
                        meter.Reset();''',
'''                        int revision = ++connectionRevision;
                        vpnExitVerified = false;
                        consecutiveFailedVpnChecks = 0;
                        if (!await StartCoreForRevisionAsync(revision)) return;
                        meter.Reset();''')
patch(
'''            recovery.ObserveHealthy(DateTime.UtcNow);
            // If the first verification ran before the VPN dial completed,''',
'''            if (vpnExitVerified || settings.Mode == "direct")
                recovery.ObserveHealthy(DateTime.UtcNow);
            // If the first verification ran before the VPN dial completed,''')
patch(
'''            if (monitorRevision != connectionRevision || !recovery.Desired || !core.IsRunning)
                return;
            RecoveryText.Text = ConnectionStatusPolicy.MonitorText(vpnExitVerified,
                settings.Mode == "direct");''',
'''            if (monitorRevision != connectionRevision || !recovery.Desired || !core.IsRunning)
                return;
            // Never restart on a single failed IP service. Only after three
            // consecutive complete checks, and with the existing bounded backoff.
            if (settings.Mode != "direct" && consecutiveFailedVpnChecks >= 3
                && recovery.ShouldRecover(false, DateTime.UtcNow))
            {
                recovery.Failed(DateTime.UtcNow);
                RecoveryText.Text = $"VPN-выход не отвечает, переподключаю ({recovery.Attempts}/5)";
                AppendLog(RecoveryText.Text);
                int revision = ++connectionRevision;
                consecutiveFailedVpnChecks = 0;
                vpnExitVerified = false;
                try
                {
                    if (!await StartCoreForRevisionAsync(revision)) return;
                    meter.Reset();
                    await VerifyConnectedAsync();
                }
                catch (Exception ex)
                {
                    AppendLog("Автовосстановление VPN: " + ex.GetType().Name);
                }
                return;
            }
            RecoveryText.Text = ConnectionStatusPolicy.MonitorText(vpnExitVerified,
                settings.Mode == "direct");''')
p.write_text(s,encoding="utf-8-sig")
print("PATCHED concurrency and verified-recovery",p)
