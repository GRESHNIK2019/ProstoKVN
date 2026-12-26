using System.IO;
using System.Text.Json;
using System.Windows;
using Microsoft.Win32;

namespace ProstoKVN;

public partial class MainWindow
{
    private const string RouteShareFilter = "Список маршрутов ProstoKVN (*.prostokvn-routes.json)|*.prostokvn-routes.json|JSON (*.json)|*.json";

    private void RuleShareMenu_Click(object sender, RoutedEventArgs e)
    {
        RuleShareButton.ContextMenu.PlacementTarget = RuleShareButton;
        RuleShareButton.ContextMenu.IsOpen = true;
    }

    private void ExportRoutes_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            var export = RouteShare.Export(rules);
            if (export.Count == 0)
            {
                ShowRouteShareMessage("Нет правил, которые можно экспортировать. Правила с полным путём к программе не переносятся.");
                return;
            }
            var dialog = new SaveFileDialog
            {
                Title = "Поделиться маршрутами", Filter = RouteShareFilter,
                FileName = "Мои маршруты.prostokvn-routes.json", DefaultExt = ".prostokvn-routes.json"
            };
            if (dialog.ShowDialog(this) != true) return;
            if (!dialog.FileName.EndsWith(".prostokvn-routes.json", StringComparison.OrdinalIgnoreCase))
            {
                ShowRouteShareMessage("Укажите имя с окончанием .prostokvn-routes.json.", MessageBoxImage.Warning);
                return;
            }
            File.WriteAllBytes(dialog.FileName, export.Data);
            ShowRouteShareMessage($"В файл записано правил: {export.Count}. Пропущено: {export.Skipped}.");
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            ShowRouteShareMessage("Не удалось экспортировать маршруты. " + ex.Message, MessageBoxImage.Warning);
        }
    }

    private async void ImportRoutes_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFileDialog { Title = "Импорт маршрутов", Filter = RouteShareFilter };
        if (dialog.ShowDialog(this) != true) return;
        try
        {
            List<RouteRule> incoming;
            using (var stream = File.OpenRead(dialog.FileName)) incoming = RouteShare.Read(stream);
            var before = RouteShare.PlanImport(rules, incoming);
            if (before.Added.Count == 0)
            {
                ShowRouteShareMessage($"Новых правил нет. Пропущено совпадений: {before.Skipped}.");
                return;
            }
            var preview = before.Added.Take(20).Select(rule => $"{rule.DisplayTarget}: {rule.RouteCaption}"
                + (rule.BypassTun ? " (обход TUN)" : ""));
            string remainder = before.Added.Count > 20 ? $"\nИ ещё: {before.Added.Count - 20}." : "";
            string summary = $"Новых правил: {before.Added.Count}. Пропущено совпадений: {before.Skipped}.\n\n"
                + string.Join("\n", preview) + remainder + "\n\nИмпортировать эти правила?";
            if (ClientDialog.Show(this, summary, "Импорт маршрутов", MessageBoxButton.YesNo,
                    MessageBoxImage.Question, MessageBoxResult.No) != MessageBoxResult.Yes) return;

            // The dialog pumps messages, so recheck matches against the current list.
            var plan = RouteShare.PlanImport(rules, incoming);
            if (plan.Added.Count != before.Added.Count || !plan.Added.SequenceEqual(before.Added))
            {
                ShowRouteShareMessage("Список правил изменился. Повторите импорт.", MessageBoxImage.Warning);
                return;
            }
            var updated = rules.Concat(plan.Added).ToList();
            UserStore.SaveRules(updated);
            rules = updated;
            RuleSourceBox.SelectedIndex = 0;
            RefreshRules();
            await ReloadRulesSafeAsync();
            if (!isWindowClosing)
                ShowRouteShareMessage($"Добавлено: {plan.Added.Count}. Пропущено: {plan.Skipped}.\n{RulesApplyStatus.Text}");
        }
        catch (JsonException)
        {
            ShowRouteShareMessage("Файл не является списком маршрутов ProstoKVN.", MessageBoxImage.Warning);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            ShowRouteShareMessage("Не удалось импортировать маршруты. " + ex.Message, MessageBoxImage.Warning);
        }
    }

    private void ShowRouteShareMessage(string message, MessageBoxImage image = MessageBoxImage.Information)
        => ClientDialog.Show(this, message, "Обмен маршрутами", MessageBoxButton.OK, image);
}
