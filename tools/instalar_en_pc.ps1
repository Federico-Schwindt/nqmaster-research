# Instala NQMaster (+ grabador de order flow y exportador de barras) en ESTA PC.
# Uso (PowerShell, en la PC donde esta NinjaTrader 8):
#   powershell -ExecutionPolicy Bypass -File "<carpeta del repo>\tools\instalar_en_pc.ps1"
# Opciones:
#   -Destino "D:\NinjaTrader Strategy"   carpeta del repo (por defecto: Documentos\NinjaTrader Strategy)
#   -ConDatos                            tambien instala Python y restaura los datos de investigacion (~3 GB, para nt_compare.py)
param([string]$Destino = (Join-Path ([Environment]::GetFolderPath("MyDocuments")) "NinjaTrader Strategy"), [switch]$ConDatos)
$ErrorActionPreference = "Stop"
$repo = "https://github.com/kiwiplusapp/nqmaster-research.git"

function Paso($t) { Write-Host ""; Write-Host "==> $t" -ForegroundColor Cyan }

Paso "1/4 Repositorio"
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "Falta Git. Instalalo desde https://git-scm.com/download/win y volve a correr este script." -ForegroundColor Red; exit 1
}
if (Test-Path (Join-Path $Destino ".git")) { git -C $Destino pull --ff-only }
else { git clone $repo $Destino }      # repo privado: Git pide iniciar sesion en GitHub la primera vez

Paso "2/4 NinjaTrader 8"
$custom = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "NinjaTrader 8\bin\Custom"
if (-not (Test-Path $custom)) {
    Write-Host "No encuentro $custom. Instala NinjaTrader 8, abrilo una vez, cerralo y volve a correr este script." -ForegroundColor Red; exit 1
}
if (Get-Process -Name NinjaTrader -ErrorAction SilentlyContinue) { Write-Host "NinjaTrader esta abierto: no hay problema, compilas con F5 al terminar." -ForegroundColor Yellow }
# archivo de la raiz del repo -> carpeta dentro de bin\Custom. NQMaster.cs es obligatorio; si falta otro, se avisa y se sigue.
$archivos = @(
    @{ Nombre = "NQMaster.cs";          Carpeta = "Strategies"; Obligatorio = $true },
    @{ Nombre = "OrderFlowRecorder.cs"; Carpeta = "Indicators"; Obligatorio = $false },
    @{ Nombre = "BarExporterUTC.cs";    Carpeta = "Indicators"; Obligatorio = $false }
)
foreach ($a in $archivos) {
    if ($a.Obligatorio -and -not (Test-Path (Join-Path $Destino $a.Nombre))) {
        Write-Host ("No encuentro " + (Join-Path $Destino $a.Nombre) + ". El repo esta incompleto: corre 'git status' en esa carpeta o clonalo de nuevo.") -ForegroundColor Red; exit 1
    }
}
$bk = Join-Path $custom ("backup_nqmaster_" + (Get-Date -Format "yyyyMMdd_HHmmss"))
New-Item -ItemType Directory -Force $bk | Out-Null
foreach ($a in $archivos) {
    $p = Join-Path (Join-Path $custom $a.Carpeta) $a.Nombre
    if (Test-Path $p) { Copy-Item $p $bk -Force }                       # copia de lo que habia antes
}

Paso "3/4 Copiando la estrategia y los indicadores"
$mal = 0
foreach ($a in $archivos) {
    $origen = Join-Path $Destino $a.Nombre
    $carpeta = Join-Path $custom $a.Carpeta
    $rel = $a.Carpeta + "\" + $a.Nombre
    if (-not (Test-Path $origen)) { Write-Host ("  {0,-34} no esta en el repo: se omite" -f $rel) -ForegroundColor Yellow; continue }
    New-Item -ItemType Directory -Force $carpeta | Out-Null
    Copy-Item $origen $carpeta -Force
    $h1 = (Get-FileHash $origen).Hash; $h2 = (Get-FileHash (Join-Path $carpeta $a.Nombre)).Hash
    if ($h1 -eq $h2) { Write-Host ("  {0,-34} OK" -f $rel) }
    else { Write-Host ("  {0,-34} DISTINTO" -f $rel) -ForegroundColor Red; $mal = $mal + 1 }
}
Write-Host "  Copia de seguridad de los archivos anteriores: $bk"
if ($mal -gt 0) { Write-Host "Algun archivo no quedo igual al del repo. Cerra NinjaTrader y volve a correr este script." -ForegroundColor Red; exit 1 }

Paso "4/4 Datos de investigacion (opcional)"
if ($ConDatos) {
    if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Write-Host "Falta Python 3.11+: https://www.python.org/downloads/ (marca 'Add to PATH')." -ForegroundColor Red; exit 1 }
    Push-Location $Destino
    python -m pip install -r requirements.txt
    python tools\restore_data.py
    Pop-Location
} else { Write-Host "  Omitido (agrega -ConDatos para poder correr nt_compare.py y la investigacion en esta PC)." }

Write-Host ""
Write-Host "LISTO. Falta un paso en NinjaTrader:" -ForegroundColor Green
Write-Host "  Control Center > New > NinjaScript Editor > presionar F5 (compila). Abajo no debe aparecer ningun error."
Write-Host "  Operacion diaria: $Destino\RUNBOOK_OPERACION.md"
Write-Host "  Estado y proximos pasos: $Destino\docs\ESTADO.md"
Write-Host "  Panel local (opcional): powershell -ExecutionPolicy Bypass -File `"$Destino\tools\instalar_panel.ps1`"   (guia: docs\guia\panel-local.md)"
