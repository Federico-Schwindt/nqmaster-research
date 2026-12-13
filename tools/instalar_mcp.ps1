# Instala el servidor MCP de solo lectura hacia NinjaTrader 8 (carpeta ntmcp) y lo registra en Claude Code.
# Uso (PowerShell, en la PC de NinjaTrader, despues de tools\instalar_panel.ps1):
#   powershell -ExecutionPolicy Bypass -File "<carpeta del repo>\tools\instalar_mcp.ps1"
# Opciones:
#   -SinRegistrar    solo instala el paquete; no corre "claude mcp add"
# El servidor solo lee: no envia ordenes, no cambia parametros, no pausa. Ver docs\guia\mcp-ninjatrader.md.
param([switch]$SinRegistrar)
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
function Paso($t) { Write-Host ""; Write-Host "==> $t" -ForegroundColor Cyan }
function Falla($t) { Write-Host $t -ForegroundColor Red; exit 1 }

$vpy = Join-Path $repo "nqpanel\.venv\Scripts\python.exe"
if (-not (Test-Path $vpy)) { Falla "No encuentro $vpy. Corre primero tools\instalar_panel.ps1 (crea el entorno de Python que usa tambien el MCP)." }

Paso "1/3 Paquete mcp en el entorno del panel"
& $vpy -m pip install --disable-pip-version-check -r (Join-Path $repo "ntmcp\requirements.txt")
if ($LASTEXITCODE -ne 0) { Falla "pip no pudo instalar el paquete mcp. Revisa la conexion a internet." }

Paso "2/3 Prueba sin cliente"
$env:PYTHONPATH = $repo
& $vpy -m ntmcp --probar
if ($LASTEXITCODE -ne 0) { Falla "El servidor no arranco. Copia el error de arriba." }

Paso "3/3 Registro"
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
Write-Host "Listo. En Claude preguntale, por ejemplo: como estan mis cuentas, o evalua el export de MYM." -ForegroundColor Green
