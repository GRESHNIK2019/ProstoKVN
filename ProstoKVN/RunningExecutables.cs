using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace ProstoKVN;

internal sealed record RunningExecutable(string Name, string Path);

internal static class RunningExecutables
{
    private const uint ProcessQueryLimitedInformation = 0x1000;

    // This permission is enough to read the executable path without requesting
    // access to the process's memory or requiring the client to be elevated.
    [DllImport("kernel32.dll", ExactSpelling = true)]
    private static extern SafeProcessHandle OpenProcess(uint access, [MarshalAs(UnmanagedType.Bool)] bool inherit, int processId);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, ExactSpelling = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool QueryFullProcessImageNameW(SafeProcessHandle process, uint flags, [Out] char[] path, ref int length);

    public static RunningExecutable[] Capture()
    {
        var entries = new Dictionary<string, RunningExecutable>(StringComparer.OrdinalIgnoreCase);
        var buffer = new char[32768];
        foreach (var process in Process.GetProcesses())
        {
            using (process)
            {
                using var handle = OpenProcess(ProcessQueryLimitedInformation, false, process.Id);
                int length = buffer.Length;
                if (handle.IsInvalid || !QueryFullProcessImageNameW(handle, 0, buffer, ref length)
                    || !RouteTarget.TryParseApplication(new string(buffer, 0, length), out var target, nameOnly: false))
                    continue;

                string path = target.DisplayValue;
                entries.TryAdd(path, new RunningExecutable(Path.GetFileName(path), path));
            }
        }

        return entries.Values.OrderBy(x => x.Name, StringComparer.CurrentCultureIgnoreCase)
            .ThenBy(x => x.Path, StringComparer.OrdinalIgnoreCase).ToArray();
    }
}