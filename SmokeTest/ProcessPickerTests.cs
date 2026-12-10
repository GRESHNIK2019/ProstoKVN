using System.IO;
using System.Reflection;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Threading;
using ProstoKVN;

public static class ProcessPickerTests
{
    private static void Check(bool ok, string message)
    {
        if (!ok) throw new Exception("PROCESS_PICKER_FAILED: " + message);
        Console.WriteLine("PASS " + message);
    }

    public static void Run()
    {
        Check(!string.IsNullOrEmpty(Environment.GetEnvironmentVariable("PROSTOKVN_TEST_HOME")), "Isolated settings required");
        Exception? failure = null;
        var thread = new Thread(() =>
        {
            MainWindow? window = null;
            try
            {
                window = new MainWindow { Left = -2200, Top = -2200, ShowInTaskbar = false, ShowActivated = false };
                window.Show();
                typeof(MainWindow).GetMethod("HideOnboarding", BindingFlags.Instance | BindingFlags.NonPublic)!.Invoke(window, null);
                Get<TabControl>(window, "MainTabs").SelectedIndex = 2;
                Click(Get<Button>(window, "NewRuleButton"));
                var chooseProcess = Get<Button>(window, "ChooseProcessButton");
                Check(chooseProcess.Visibility == Visibility.Collapsed, "Site editor does not expose the process picker");

                Click(Get<Button>(window, "ApplicationsRulesButton"));
                Click(Get<Button>(window, "NewRuleButton"));
                Check(chooseProcess.Visibility == Visibility.Visible
                    && Get<Button>(window, "ChooseApplicationButton").Visibility == Visibility.Visible,
                    "Application editor exposes both process and file pickers");

                string ownExe = Environment.ProcessPath ?? throw new Exception("Current executable path unavailable");
                var target = Get<TextBox>(window, "DomainBox");
                var label = Get<TextBox>(window, "RuleLabelBox");
                target.Text = "previous.exe";
                label.Text = "Предыдущее название";
                DrivePicker(window, chooseProcess, picker =>
                {
                    picker.Close();
                    return true;
                });
                Check(target.Text == "previous.exe" && label.Text == "Предыдущее название", "Cancel leaves editor fields unchanged");

                label.Clear();
                bool refreshed = false;
                DrivePicker(window, chooseProcess, picker =>
                {
                    var list = Get<ListBox>(picker, "ProcessList");
                    var search = Get<TextBox>(picker, "SearchBox");
                    var refresh = Get<Button>(picker, "RefreshButton");
                    var select = Get<Button>(picker, "SelectButton");
                    if (!refresh.IsEnabled || list.ItemsSource == null) return false;
                    if (!refreshed)
                    {
                        search.Text = Guid.NewGuid().ToString();
                        Check(list.Items.Count == 0 && !select.IsEnabled, "Unmatched search disables selection");
                        refreshed = true;
                        Click(refresh);
                        search.Text = ownExe.ToUpperInvariant();
                        return false;
                    }

                    Check(list.Items.Count == 1, "Refreshed snapshot finds the current executable by full path, ignoring case");
                    list.SelectedIndex = 0;
                    Check(select.IsEnabled, "Selecting a process enables confirmation");
                    Click(select);
                    return true;
                });

                Check(target.Text.Equals(ownExe, StringComparison.OrdinalIgnoreCase)
                    && label.Text.Equals(Path.GetFileNameWithoutExtension(ownExe), StringComparison.OrdinalIgnoreCase),
                    "Confirming a process fills the exact path and default label");
                Check(!UserStore.LoadRules().Any(rule => rule.Manual), "Picking a process does not save the rule");
                Click(Get<Button>(window, "SaveRuleButton"));
                var rule = UserStore.LoadRules().Single(r => r.Manual);
                Check(rule.Domain.Equals("process-path:" + ownExe, StringComparison.OrdinalIgnoreCase),
                    "Saving persists a full-path application rule");
            }
            catch (Exception e) { failure = e; }
            finally { window?.Close(); }
        }) { IsBackground = true };
        thread.SetApartmentState(ApartmentState.STA);
        thread.Start();
        if (!thread.Join(TimeSpan.FromSeconds(40))) throw new TimeoutException("Process picker test timed out");
        if (failure != null) throw new Exception("Process picker regression", failure);
        Console.WriteLine("ALL_PROCESS_PICKER_TESTS_PASS");
    }

    private static T Get<T>(Window window, string name) where T : FrameworkElement => (T)window.FindName(name);

    private static void Click(Button button) => button.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));

    private static void DrivePicker(Window owner, Button open, Func<Window, bool> step)
    {
        Exception? failure = null;
        var timer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(30) };
        var started = DateTime.UtcNow;
        timer.Tick += (_, _) =>
        {
            var picker = owner.OwnedWindows.OfType<Window>().SingleOrDefault(w => w.GetType().Name == "ProcessPickerWindow");
            if (picker == null) return;
            try
            {
                if (DateTime.UtcNow - started > TimeSpan.FromSeconds(10)) throw new TimeoutException("Process list not ready");
                if (step(picker)) timer.Stop();
            }
            catch (Exception e)
            {
                failure = e;
                timer.Stop();
                picker.Close();
            }
        };
        timer.Start();
        try { Click(open); }
        finally { timer.Stop(); }
        if (failure != null) throw new Exception("Unable to drive process picker", failure);
    }
}