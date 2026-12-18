# Crea una COPIA di test di un'istanza Prism (-Source) con i jar del porting e, a
# richiesta, i jar di test. L'istanza originale viene solo letta. Esclusi mondi, dati Distant Horizons, mappe
# Xaero, backup, log, screenshot. Generalizzato da rustic-engineer-1.21.4\tools\make_test_instance.ps1.
#
# Uso:
#   .\make_test_instance.ps1 -Source "My Pack" -Suffix "RE test" -Jars ..\mod\build\libs\rustic_engineer-1.1.4+fabric.1.jar
#   .\make_test_instance.ps1 -Source "My Pack" -Suffix "RE test" -Jars a.jar -Tests b-gametest.jar,mcport-mixin-audit-TEST-ONLY.jar
# -Tests aggiunge anche il modulo fabric-client-gametest-api-v1 (-GametestVersion, default quello di MC 1.21.4).
# Per avviare i test: nelle impostazioni Java della copia in Prism aggiungi -Dfabric.client.gametest
# (con Prism CHIUSO se modifichi instance.cfg a mano: Prism lo riscrive).
param(
    [Parameter(Mandatory = $true)][string]$Suffix,
    [Parameter(Mandatory = $true)][string[]]$Jars,
    [string[]]$Tests = @(),
    [Parameter(Mandatory = $true)][string]$Source,
    [string]$GametestVersion = '4.1.1+6816ccd404',
    [string]$Dest = ''   # solo per provare lo script fuori da Prism
)
$ErrorActionPreference = 'Stop'
$inst = Join-Path $env:APPDATA 'PrismLauncher\instances'
$src = Join-Path $inst $Source
$name = "$Source - $Suffix"
$dst = if ($Dest) { $Dest } else { Join-Path $inst $name }

if (-not (Test-Path (Join-Path $src 'minecraft\mods'))) { throw "Istanza non trovata: $src" }
if ((Resolve-Path $src).Path -eq [IO.Path]::GetFullPath($dst)) { throw "La destinazione e' l'istanza originale" }
if (Test-Path $dst) { throw "La copia esiste gia': $dst (eliminala a mano se vuoi ricrearla)" }
foreach ($j in $Jars + $Tests) { if (-not (Test-Path $j)) { throw "Jar non trovato: $j" } }

$mc = Join-Path $src 'minecraft'
$exclude = @('saves', 'Distant_Horizons_server_data', 'xaero', 'backups', 'screenshots', 'logs', 'crash-reports', 'debug') |
    ForEach-Object { Join-Path $mc $_ }
robocopy $src $dst /E /NFL /NDL /NJH /NP /R:1 /W:1 /XD $exclude | Out-Host
if ($LASTEXITCODE -ge 8) { throw "robocopy fallito ($LASTEXITCODE)" }

# Nome distinto in Prism; la copia non e' piu' legata all'aggiornamento del modpack.
$cfg = Join-Path $dst 'instance.cfg'
$lines = @(Get-Content $cfg | Where-Object { $_ -notmatch '^(name|ManagedPack)=' })
$lines += "name=$name"
$lines += 'ManagedPack=false'
Set-Content -Path $cfg -Value $lines -Encoding UTF8

$mods = Join-Path $dst 'minecraft\mods'
foreach ($j in $Jars + $Tests) { Copy-Item $j $mods }
if ($Tests.Count -gt 0) {
    # Il jar di Fabric API distribuito non contiene il modulo dei client gametest: si aggiunge quello ufficiale.
    $gt = Get-ChildItem "$env:USERPROFILE\.gradle\caches\modules-2\files-2.1\net.fabricmc.fabric-api\fabric-client-gametest-api-v1\$GametestVersion" -Recurse -Filter '*.jar' |
        Where-Object { $_.Name -notlike '*sources*' } | Select-Object -First 1
    if (-not $gt) { throw "fabric-client-gametest-api-v1 $GametestVersion non e' nella cache Gradle" }
    Copy-Item $gt.FullName $mods
}
Write-Host "Copia pronta: $dst"
Write-Host "Jar aggiunti: $(($Jars + $Tests | ForEach-Object { Split-Path $_ -Leaf }) -join ', ')"
exit 0  # robocopy leaves 1 ("files copied") in $LASTEXITCODE
