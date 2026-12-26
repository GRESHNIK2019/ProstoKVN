using System.IO;
using Microsoft.Win32;

namespace ProstoKVN;

internal static class WindowsStartup
{
    private const string RunKey = @"Software\Microsoft\Windows\CurrentVersion\Run";
    private const string EntryName = "ProstoKVN";

    internal static bool IsRegistered()
    {
        using var key = Registry.CurrentUser.OpenSubKey(RunKey);
        return key?.GetValue(EntryName) is string value && value.Length > 0;
    }

    internal static void SetRegistered(bool enabled)
    {
        if (!enabled)
        {
            using var existing = Registry.CurrentUser.OpenSubKey(RunKey, writable: true);
            existing?.DeleteValue(EntryName, throwOnMissingValue: false);
            return;
        }

        string command = BuildCommand(Environment.ProcessPath);
        using var key = Registry.CurrentUser.CreateSubKey(RunKey)
            ?? throw new IOException("Не удалось открыть список автозапуска Windows.");
        key.SetValue(EntryName, command, RegistryValueKind.String);
    }

    internal static string BuildCommand(string? executable)
    {
        if (executable == null || !Path.IsPathFullyQualified(executable) || executable.Contains('"')
            || !string.Equals(Path.GetFileName(executable), "ProstoKVN.exe", StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("Автозапуск доступен из сборки ProstoKVN.exe.");
        return $"\"{executable}\"";
    }
}
