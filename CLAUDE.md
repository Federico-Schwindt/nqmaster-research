# NQMaster: trading algorítmico NQ / MNQ (NinjaTrader 8)

Federico es el usuario. Empezá cada respuesta con "Federico — ...", en español y directo. Si falta un dato, resolvelo vos.
Antes de trabajar leé `docs/ESTADO.md` (estado y 5 problemas abiertos). Reglas de git: commit local siempre, `git push` solo si él lo pide.

## Comandos

```bash
bash tools/cloud_setup.sh                       # una vez: pip install + reconstruye los datos .xz (si falta research/data/nq_1m.npz)
python3 tools/restore_data.py --check           # solo verifica SHA-256
cd research/mine && python3 parity_check.py <csv de Strategy Analyzer> --set ultra_d4_mnq   # paridad NT vs investigación (set sobre MNQ; ultra_d4 = set de campaña sobre NQ)
bash tools/nt8_stub/check.sh NQMaster.cs        # chequeo de sintaxis C# 5 contra un stub
bash tools/run_tests.sh                         # tests (unittest): NQMaster.cs estático + mono, cadena de datos, motores; --rapido sin el SHA de los datos
python3 tools/propcycle_test/run_test.py        # tras tocar PropCycle: tiene que dar 0 diferencias
python tools/compress_data.py                   # antes de commitear cualquier archivo > 40 MB
python3 -m nqpanel demo                         # panel local con datos de demostración (http://127.0.0.1:8766); `python3 -m nqpanel` lee la carpeta real de NinjaTrader
```

- Los scripts de `research/mine/` se corren desde su carpeta, los de `research/` desde `research/`. `core.Data("nq_1m.npz")` carga desde `research/data/`.
- `NQMaster.cs` es la fuente única desde el 2026-11-04: se edita directamente. Los `patch_*.py` históricos están en `archive/patches/` (no se corren; los docs viejos los citan como `research/mine/patch_*.py`). Antes de pedir F5: `bash tools/nt8_stub/check.sh NQMaster.cs` y `bash tools/run_tests.sh`.
- Un script de `research/mine/` que se importa y trabaja a nivel de módulo se re-ejecuta y puede borrar datos densos: usá `if __name__ == "__main__"`.

## Compilar

`NQMaster.cs` solo se compila en la PC de Windows con NinjaTrader 8 (F5 en el NinjaScript Editor). En la nube el stub chequea sintaxis, no sustituye F5.
NinjaTrader rechaza palabras contextuales como nombre de parámetro (`when`, `value`, `var`, `from`, `with`, `and`, `or`, `not`, `on`) aunque mcs las acepte.

## Períodos y costos

- IS = CFD 2020-23 (acá se elige todo). C24 = CFD 2024-26. REAL = futuros MNQ 2024-26. Régimen = 2015-19 (`nqhd_long.npz`) y `nqdb.npz` (NQ real 2010-26).
- Costos: $1,90 de comisión por contrato + 1 tick por lado. Estrés: +4 ticks.
- Detalle del protocolo: `.claude/skills/validacion/SKILL.md`.

## Reglas

- **Validación:** una idea entra solo si funciona en IS, C24 y REAL sin re-optimizar.
- **Techo:** nunca afirmes que algo no se puede mejorar sin mostrar el experimento que lo prueba. El techo del edge por trade está documentado en `docs/historia`; el del sistema no.
- **Antes de proponer:** buscá la idea en `docs/historia/ifvg-sniper-nt8-project.md` y `Conocimiento/Descartado/`. Muchas ya se probaron.
- **Cifras de cuentas:** dá tres casos (edge completo, −35% y edge cero). No prometas ingresos.
- **Simulaciones:** máquina de estados barra por barra. Un fill con lookahead dio un edge falso más de una vez.

## Dónde está cada cosa

- `NQMaster.cs`: la estrategia (perfiles Ultra, UltraQ, WR70Plus, Durable, Custom). También `NQAccountGuard.cs`, `OrderFlowRecorder.cs`, `BarExporterUTC.cs`.
- `docs/ESTADO.md`: estado actual. `docs/guia/INDICE.md`: guía por tema. `docs/historia/`: veredictos por fecha. `RUNBOOK_OPERACION.md`: operación diaria.
- `.claude/skills/prop-rules/`: reglas de Lucid Flex 150K y MFFU Rapid 50K. `.claude/skills/validacion/`: protocolo de validación.
- `Conocimiento/`: vault de Obsidian (`00 - MAPA.md`; `Descartado/` lista lo rechazado). `Mapa.canvas` y `.obsidian/` son su vista.
- `research/`: motor de backtest (numpy + numba). `research/data/`: precios en 1 minuto. `research/mine/`: minería, auditorías, simulación de cuentas.
- `archive/legacy/`: estrategias viejas y sus guías. `archive/backups/`: copias `*_backup_pre_*.cs`. `archive/patches/`: los `patch_*.py` históricos (README con la última cadena). No se editan.
- `tests/`: tests con unittest (`bash tools/run_tests.sh`). Huellas de la cadena de datos en `tests/fixtures/`; se regraban solo a propósito (`python3 -m tests.test_data_chain --record`).
- `nqpanel/`: panel local para la PC de NinjaTrader (FastAPI + SQLite, solo lectura salvo el archivo de pausa). Lee la telemetría que escribe `NQMaster.cs`. Guía: `docs/guia/panel-local.md`. Si cambiás una clave de la telemetría, `tests/test_panel.py` (clase `Contract`) tiene que seguir pasando. Si cambiás el calendario (`BuiltinFomc`, `BuiltinCpi`, `BuiltinNews`) o agregás un módulo, corré `python3 -m nqpanel.build_data` (clase `DayPlan`).
- `ntmcp/`: servidor MCP entre Claude y NinjaTrader 8. Lee telemetría, posiciones y barras exportadas; opera por la ATI de NT8 (órdenes con vista previa y `confirmar`, cerrar, aplanar, pausar) con los topes de `~/.ntmcp/config.json`, que solo edita Federico; corre tests, verificador y paridad. Nunca opera NQ/MNQ en una cuenta donde corre NQMaster. Guía: `docs/guia/mcp-ninjatrader.md`. `tests/test_ntmcp.py` fija que `lectura.py` no escriba, que no haya red ni shell y las guardas de las órdenes.
- `binance/`: HELIX, sistema aparte para perpetuos de Binance con capital propio (no es NQMaster). Tiene su `CLAUDE.md`, `README.md` y `PLAN.md`; tests con `cd binance && python -m pytest tests -q`.
- `claude/global-CLAUDE.md`: instrucciones globales de Federico.
