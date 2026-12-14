# NQMaster

Estrategia algorítmica para futuros del Nasdaq (MNQ / NQ) en NinjaTrader 8, con toda la investigación que la respalda.

## Contenido
| Carpeta / archivo | Qué es |
|---|---|
| `NQMaster.cs` | Estrategia final (NinjaTrader 8). Guía de uso en `docs/guia/INDICE.md`. |
| `Conocimiento/` | Base de conocimiento (Obsidian). Empezar por `00 - MAPA.md`. |
| `research/` | Backtests en Python, minería de estrategias, auditorías y simulaciones de prop firms. |
| `research/data/` | Historial de precios en 1 minuto: Nasdaq (CFD 2015-2026, futuros MNQ/NQ 2024-2026), oro (CFD y futuros MGC), S&P, euro, plata y petróleo. |
| `claude/` | Memoria e instrucciones de Claude para este proyecto. |
| `tools/` | Instaladores para la PC, tests, chequeo de sintaxis de C#, compresión y restauración de los datos grandes. |
| `nqpanel/` | Panel local para la PC de NinjaTrader (solo lectura). Guía en `docs/guia/panel-local.md`. |
| `docs/ESTADO.md` | Estado actual y próximos pasos. Operación diaria en `RUNBOOK_OPERACION.md`. |

## Empezar (nube o PC nueva)
```bash
git clone https://github.com/kiwiplusapp/nqmaster-research.git
cd nqmaster-research
bash tools/cloud_setup.sh
```
`cloud_setup.sh` instala las dependencias de Python y descomprime los 26 archivos de datos grandes (guardados como `.xz`, ~400 MB en el repo, ~3,1 GB descomprimidos). Cada archivo se verifica con SHA-256.

## En la PC de NinjaTrader (Windows)
```powershell
powershell -ExecutionPolicy Bypass -File "<carpeta del repo>\tools\instalar_en_pc.ps1"     # copia NQMaster.cs y los indicadores; después F5 en el NinjaScript Editor
powershell -ExecutionPolicy Bypass -File "<carpeta del repo>\tools\instalar_panel.ps1"     # panel local (opcional)
```
Los pasos que siguen, en orden, están en `Conocimiento/Proximos pasos.md`.

## Trabajar desde la nube con Claude Code
1. Abrí [claude.ai/code](https://claude.ai/code) y elegí este repositorio.
2. En la configuración del entorno, poné como script de setup: `bash tools/cloud_setup.sh`.
3. Claude lee `CLAUDE.md` y el estado de `docs/ESTADO.md` al empezar cada sesión.

NinjaTrader solo corre en Windows: la estrategia se edita en la nube, pero se compila y se opera en la PC.
