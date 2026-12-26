using System.IO;
using System.Security;
using System.Windows;

namespace ProstoKVN;

public partial class MainWindow
{
    private string? startupPreferredNode;
    private string? startupConnectionMessage;
    private bool IsStartupTest => !string.IsNullOrWhiteSpace(Environment.GetEnvironmentVariable("PROSTOKVN_TEST_HOME"));
    private Func<Task>? startupConnectOverride = null;

    private void InitializeStartupOptions()
    {
        AutoConnectOnStartupBox.IsChecked = settings.AutoConnectOnStartup;
        if (IsStartupTest) { WindowsStartupBox.IsEnabled = false; return; }
        try { WindowsStartupBox.IsChecked = WindowsStartup.IsRegistered(); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or SecurityException)
        {
            WindowsStartupBox.IsEnabled = false;
            StartupOptionsStatus.Text = "Не удалось прочитать автозапуск Windows.";
        }
    }

    private void AutoConnectOnStartup_Click(object sender, RoutedEventArgs e)
    {
        bool previous = settings.AutoConnectOnStartup;
        settings.AutoConnectOnStartup = AutoConnectOnStartupBox.IsChecked == true;
        try { UserStore.SaveSettings(settings); StartupOptionsStatus.Text = ""; }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            settings.AutoConnectOnStartup = previous;
            AutoConnectOnStartupBox.IsChecked = previous;
            StartupOptionsStatus.Text = "Не удалось сохранить настройку автоподключения.";
        }
    }

    private void WindowsStartup_Click(object sender, RoutedEventArgs e)
    {
        if (IsStartupTest) return;
        bool enabled = WindowsStartupBox.IsChecked == true;
        try { WindowsStartup.SetRegistered(enabled); StartupOptionsStatus.Text = ""; }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or SecurityException or InvalidOperationException)
        {
            WindowsStartupBox.IsChecked = !enabled;
            StartupOptionsStatus.Text = "Не удалось изменить автозапуск Windows. " + ex.Message;
        }
    }

    private async Task<bool> TryAutoConnectOnStartupAsync(int revision)
    {
        if (startupPreferredNode is not { } name || !settings.AutoConnectOnStartup
            || isWindowClosing || connectionBusy || core.IsRunning || recovery.Desired || connectionRevision != revision)
            return false;
        var node = nodes.FirstOrDefault(n => n.Name == name);
        if (node == null)
        {
            var matches = nodes.Where(n => n.Name.EndsWith(" · " + name, StringComparison.Ordinal)).Take(2).ToArray();
            if (matches.Length != 1) return false;
            node = matches[0];
        }
        if (IsStartupTest && startupConnectOverride == null) return true;
        if (!IsStartupTest && (settings.Tun || RoutingPolicy.RequiresTun(settings.Mode)) && !VpnCore.IsAdmin())
        {
            ReportStartupConnection("Автоподключение: для TUN нужны права администратора.");
            return true;
        }
        settings.SelectedNode = node.Name;
        if (IsStartupTest) await startupConnectOverride!();
        else await ConnectAsync(automatic: true);
        return true;
    }

    private void ReportStartupConnection(string message)
    {
        startupConnectionMessage = message;
        AppendLog(message);
        UpdateConnectionUi();
    }
}
