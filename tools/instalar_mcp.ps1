# Instala el servidor MCP hacia NinjaTrader 8 (carpeta ntmcp), crea el archivo de topes y lo registra en Claude Code.
# Uso (PowerShell, en la PC de NinjaTrader, despues de tools\instalar_panel.ps1):
#   powershell -ExecutionPolicy Bypass -File "<carpeta del repo>\tools\instalar_mcp.ps1"
# Opciones:
#   -SinRegistrar    solo instala el paquete; no corre "claude mcp add"
# Lee, opera por la ATI de NinjaTrader (con vista previa y confirmacion) y corre los tests. Los topes viven en
# %USERPROFILE%\.ntmcp\config.json (por defecto solo cuentas Sim). Ver docs\guia\mcp-ninjatrader.md.
param([switch]$SinRegistrar)
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
function Paso($t) { Write-Host ""; Write-Host "==> $t" -ForegroundColor Cyan }
function Falla($t) { Write-Host $t -ForegroundColor Red; exit 1 }

$vpy = Join-Path $repo "nqpanel\.venv\Scripts\python.exe"
if (-not (Test-Path $vpy)) { Falla "No encuentro $vpy. Corre primero tools\instalar_panel.ps1 (crea el entorno de Python que usa tambien el MCP)." }

Paso "1/4 Paquete mcp en el entorno del panel"
& $vpy -m pip install --disable-pip-version-check -r (Join-Path $repo "ntmcp\requirements.txt")
if ($LASTEXITCODE -ne 0) { Falla "pip no pudo instalar el paquete mcp. Revisa la conexion a internet." }

Paso "2/4 Archivo de topes (solo se crea si no existe; editalo a mano para habilitar cuentas reales)"
$env:PYTHONPATH = $repo
& $vpy -m ntmcp --crear-config
if ($LASTEXITCODE -ne 0) { Falla "No pude crear el archivo de topes." }

Paso "3/4 Prueba sin cliente"
& $vpy -m ntmcp --probar
if ($LASTEXITCODE -ne 0) { Falla "El servidor no arranco. Copia el error de arriba." }

Paso "4/4 Registro"
$claude = Get-Command claude -ErrorAction SilentlyContinue
if ($SinRegistrar -or -not $claude) {
    if (-not $claude) { Write-Host "  No encuentro el comando claude (Claude Code). Registralo a mano:" -ForegroundColor Yellow }
    Write-Host "  claude mcp add --scope user ninjatrader -e PYTHONPATH=""$repo"" -- ""$vpy"" -m ntmcp"
} else {
    & claude mcp add --scope user ninjatrader -e "PYTHONPATH=$repo" -- "$vpy" -m ntmcp
    if ($LASTEXITCODE -ne 0) { Write-Host "  claude mcp add fallo (puede que ya este registrado: claude mcp list)." -ForegroundColor Yellow }
}
$py = $vpy.Replace("\", "\\"); $rp = $repo.Replace("\", "\\")
Write-Host ""
Write-Host "Para Claude Desktop, agrega esto dentro de ""mcpServers"" en %APPDATA%\Claude\claude_desktop_config.json:"
Write-Host "  ""ninjatrader"": { ""command"": ""$py"", ""args"": [""-m"", ""ntmcp""], ""env"": { ""PYTHONPATH"": ""$rp"" } }"
Write-Host ""
Write-Host "Para que las ordenes lleguen: NinjaTrader > Tools > Options (o Settings) > Automated trading interface > AT Interface."
Write-Host "Primera prueba en una cuenta Sim (docs\guia\mcp-ninjatrader.md). Las cuentas reales se habilitan en el archivo de topes."
Write-Host "Listo. En Claude preguntale, por ejemplo: como estan mis cuentas, o compra 1 MNQ en Sim101 con stop de 20 puntos." -ForegroundColor Green
