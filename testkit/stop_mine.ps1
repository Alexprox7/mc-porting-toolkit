# Stops the java/javaw processes whose command line contains <Pattern> (e.g. the port's folder name), for test
# runs started in the background on Windows, where the pkill -f of the projects' own scripts does nothing.
# Never stops the Prism instance: a match on "PrismLauncher\instances" is refused.
# Usage: powershell -File stop_mine.ps1 -Pattern rats-1.21.4 [-List]
param([Parameter(Mandatory = $true)][string]$Pattern, [switch]$List)
if ($Pattern.Length -lt 4) { Write-Error 'pattern too short'; exit 1 }
$procs = Get-CimInstance Win32_Process -Filter "Name='java.exe' OR Name='javaw.exe'" |
    Where-Object { $_.CommandLine -and $_.CommandLine.Contains($Pattern) -and -not $_.CommandLine.Contains('PrismLauncher\instances') }
foreach ($p in $procs) {
    $cmd = $p.CommandLine
    if ($cmd.Length -gt 160) { $cmd = $cmd.Substring(0, 160) + '...' }
    Write-Output "$($p.ProcessId) $cmd"
    if (-not $List) { Stop-Process -Id $p.ProcessId -Force }
}
Write-Output "$(@($procs).Count) process(es) $(if ($List) { 'found' } else { 'stopped' })"
