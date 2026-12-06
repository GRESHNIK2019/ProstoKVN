using System.ComponentModel;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;

namespace ProstoKVN;

internal partial class ProcessPickerWindow : Window
{
    private RunningExecutable[]? executables;
    private bool closed;

    public string? SelectedPath { get; private set; }

    public ProcessPickerWindow(Window owner)
    {
        InitializeComponent();
        Owner = owner;
        Icon = owner.Icon;
        ThemeManager.Apply(Resources, ThemeManager.IsDark(owner.Resources) ? ThemeManager.Dark : ThemeManager.Light);
    }

    protected override void OnClosed(EventArgs e)
    {
        closed = true;
        base.OnClosed(e);
    }

    private async void Window_Loaded(object sender, RoutedEventArgs e)
    {
        SearchBox.Focus();
        await RefreshAsync();
    }

    private async void Refresh_Click(object sender, RoutedEventArgs e) => await RefreshAsync();

    private async Task RefreshAsync()
    {
        if (!RefreshButton.IsEnabled) return;
        RefreshButton.IsEnabled = false;
        executables = null;
        ProcessList.ItemsSource = null;
        StatusText.Text = "Загрузка списка процессов…";
        try
        {
            var snapshot = await Task.Run(RunningExecutables.Capture);
            if (closed) return;
            executables = snapshot;
            ApplyFilter();
        }
        catch (Exception e) when (e is Win32Exception or InvalidOperationException)
        {
            if (closed) return;
            StatusText.Text = "Не удалось получить список процессов. Нажмите «Обновить» или выберите .exe вручную в редакторе.";
        }
        finally
        {
            if (!closed) RefreshButton.IsEnabled = true;
        }
    }

    private void Search_Changed(object sender, TextChangedEventArgs e)
    {
        ApplyFilter();
    }

    private void ApplyFilter()
    {
        if (executables == null) return;
        string query = SearchBox.Text.Trim();
        var matches = query.Length == 0 ? executables : executables
            .Where(exe => exe.Path.Contains(query, StringComparison.OrdinalIgnoreCase)).ToArray();
        ProcessList.ItemsSource = matches;
        StatusText.Text = executables.Length == 0 ? "Нет запущенных .exe с доступным путём. Запустите приложение и обновите список."
            : matches.Length == 0 ? "Ничего не найдено. Измените запрос."
            : $"Показано: {matches.Length} из {executables.Length} · Один пункт на путь к .exe";
    }

    private void ProcessSelection_Changed(object sender, SelectionChangedEventArgs e)
        => SelectButton.IsEnabled = ProcessList.SelectedItem is RunningExecutable;

    private void ProcessItem_DoubleClick(object sender, MouseButtonEventArgs e)
    {
        if (e.ChangedButton != MouseButton.Left || sender is not ListBoxItem { IsSelected: true }) return;
        e.Handled = true;
        ConfirmSelection();
    }

    private void Select_Click(object sender, RoutedEventArgs e) => ConfirmSelection();

    private void ConfirmSelection()
    {
        if (ProcessList.SelectedItem is not RunningExecutable executable) return;
        SelectedPath = executable.Path;
        DialogResult = true;
    }
}