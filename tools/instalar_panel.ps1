# Instala el panel local de NQMaster (carpeta nqpanel) en ESTA PC: entorno de Python, carpeta de NinjaTrader y acceso directo.
# Uso (PowerShell, en la PC donde esta NinjaTrader 8, con el repo ya clonado por tools\instalar_en_pc.ps1):
#   powershell -ExecutionPolicy Bypass -File "<carpeta del repo>\tools\instalar_panel.ps1"
# Opciones:
#   -Puerto 8765            puerto local del panel (solo escucha en 127.0.0.1: no se ve desde otra maquina)
#   -CarpetaNT "D:\..."     carpeta de datos de NinjaTrader 8, si no es Documentos\NinjaTrader 8
#   -ConSupervisorApi       instala el paquete anthropic (solo para el motor "api" del supervisor, con ANTHROPIC_API_KEY)
#   -AlIniciarSesion        el panel arranca solo al iniciar sesion en Windows (util en un VPS)
#   -SinAccesoDirecto       no crea el acceso directo del Escritorio
# Se puede correr de nuevo sin romper nada: actualiza los paquetes y conserva la base, el token y los ajustes.
param([int]$Puerto = 8765, [string]$CarpetaNT = "", [switch]$ConSupervisorApi, [switch]$AlIniciarSesion, [switch]$SinAccesoDirecto)
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$panel = Join-Path $repo "nqpanel"

function Paso($t) { Write-Host ""; Write-Host "==> $t" -ForegroundColor Cyan }
function Falla($t) { Write-Host $t -ForegroundColor Red; exit 1 }
function VersionDePython($exe, $pre) {
    # la version "3.13", o $null si ese comando no es un Python que funcione (por ejemplo el alias de la Microsoft Store)
    $antes = $ErrorActionPreference; $ErrorActionPreference = "Continue"; $v = $null
    try { $v = & $exe @pre -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null; if ($LASTEXITCODE -ne 0) { $v = $null } } catch { $v = $null }
    $ErrorActionPreference = $antes
    return $v
}

if (-not (Test-Path (Join-Path $panel "app.py"))) { Falla "No encuentro $panel\app.py. Este script va en la carpeta tools del repo." }
if ($Puerto -lt 1024 -or $Puerto -gt 65535) { Falla "El puerto tiene que estar entre 1024 y 65535." }

Paso "1/5 Python"
$pyExe = $null; $pyPre = @()
foreach ($cand in @("py -3", "python", "python3")) {
    $partes = $cand.Split(" "); $exe = $partes[0]; $pre = @(); if ($partes.Count -gt 1) { $pre = @($partes[1]) }
    if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
    $v = VersionDePython $exe $pre
    if ($v -and ("$v" -match '^(\d+)\.(\d+)$')) {
        if ([int]$Matches[1] -eq 3 -and [int]$Matches[2] -ge 11) { $pyExe = $exe; $pyPre = $pre; Write-Host "  Python $v ($exe)"; break }
        Write-Host "  $exe es Python ${v}: hace falta 3.11 o mas nuevo" -ForegroundColor Yellow
    }
}
if (-not $pyExe) { Falla "Falta Python 3.11 o mas nuevo. Instalalo desde https://www.python.org/downloads/ (marca 'Add python.exe to PATH'), abri una ventana nueva de PowerShell y volve a correr este script." }

Paso "2/5 Entorno del panel (queda dentro de nqpanel\.venv, no toca el Python del sistema)"
$venv = Join-Path $panel ".venv"
$vpy = Join-Path $venv "Scripts\python.exe"
if (-not (Test-Path $vpy)) {
    & $pyExe @pyPre -m venv $venv
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $vpy)) { Falla "No pude crear el entorno en $venv." }
}
& $vpy -m pip install --disable-pip-version-check -r (Join-Path $panel "requirements.txt")
if ($LASTEXITCODE -ne 0) { Falla "pip no pudo instalar los paquetes. Revisa la conexion a internet y volve a correr este script." }
if ($ConSupervisorApi) {
    & $vpy -m pip install --disable-pip-version-check "anthropic>=2.20"
    if ($LASTEXITCODE -ne 0) { Falla "pip no pudo instalar anthropic." }
}

Paso "3/5 Carpeta de NinjaTrader"
$state = Join-Path $panel "state"
New-Item -ItemType Directory -Force $state | Out-Null
$cfgPath = Join-Path $state "config.json"
$cfg = @{}
if (Test-Path $cfgPath) {
    try { ([IO.File]::ReadAllText($cfgPath) | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $cfg[$_.Name] = $_.Value } } catch { $cfg = @{} }
}
if (-not $CarpetaNT) {
    if ($cfg["nt_dir"]) { $CarpetaNT = [string]$cfg["nt_dir"] }                 # la que ya estaba elegida (por ejemplo desde Ajustes)
    else { $CarpetaNT = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "NinjaTrader 8" }
}
$cfg["port"] = $Puerto
if (Test-Path $CarpetaNT) { $cfg["nt_dir"] = $CarpetaNT; Write-Host "  $CarpetaNT" }
else { Write-Host "  No encuentro $CarpetaNT. El panel abre igual: elegi la carpeta en la pantalla Ajustes, o volve a correr con -CarpetaNT." -ForegroundColor Yellow }
[IO.File]::WriteAllText($cfgPath, ($cfg | ConvertTo-Json), (New-Object Text.UTF8Encoding($false)))

Paso "4/5 Prueba de lectura"
Push-Location $repo
& $vpy -m nqpanel ingest
$lectura = $LASTEXITCODE
$enlace = & $vpy -m nqpanel token
Pop-Location
if ($lectura -ne 0) { Write-Host "  Sin carpeta de NinjaTrader todavia: el panel va a abrir vacio." -ForegroundColor Yellow }

Paso "5/5 Accesos directos"
$bat = Join-Path $repo "tools\abrir_panel.bat"
function Acceso($carpeta, $nombre, $argumentos, $ventana) {
    $ws = New-Object -ComObject WScript.Shell
    $lnk = $ws.CreateShortcut((Join-Path $carpeta ($nombre + ".lnk")))
    $lnk.TargetPath = $bat; $lnk.Arguments = $argumentos; $lnk.WorkingDirectory = $repo
    $lnk.WindowStyle = $ventana; $lnk.Description = "Panel local de NQMaster (solo esta PC)"; $lnk.Save()
}
# ventana normal (1) en el Escritorio, para ver un error si lo hay; minimizada (7) en el inicio de Windows
if (-not $SinAccesoDirecto) { Acceso ([Environment]::GetFolderPath("Desktop")) "Panel NQMaster" "" 1; Write-Host "  Escritorio: Panel NQMaster" }
if ($AlIniciarSesion) { Acceso ([Environment]::GetFolderPath("Startup")) "Panel NQMaster (inicio)" "fondo" 7; Write-Host "  Inicio de Windows: el panel arranca solo al iniciar sesion" }
if ($SinAccesoDirecto -and -not $AlIniciarSesion) { Write-Host "  Omitidos. Para abrir el panel: $bat" }

Write-Host ""
Write-Host "LISTO." -ForegroundColor Green
Write-Host "  1. Copia y compila el NQMaster.cs nuevo: tools\instalar_en_pc.ps1 y despues F5 en el NinjaScript Editor."
Write-Host "  2. Activa la estrategia. El grupo '07. Panel' trae la telemetria encendida."
Write-Host "  3. Doble clic en 'Panel NQMaster' (Escritorio). Deja abierta la ventana negra: es el panel."
Write-Host "     Enlace directo (incluye el token; no lo compartas): $enlace"
Write-Host "  Para verlo sin NinjaTrader, con datos de demostracion:  tools\abrir_panel.bat demo"
Write-Host "  Guia: $repo\docs\guia\panel-local.md"
