# HELIX (carpeta `binance/`)

Sistema sistemático para perpetuos USDⓈ-M de Binance con capital propio. Vale todo lo del `CLAUDE.md` de la raíz (respuestas a Federico, git, validación, tres casos). Esto agrega lo propio de esta carpeta.

## Antes de tocar nada

- Leé `PLAN.md` (qué se espera y en qué fase está) y `research/RESULTADOS.md` (qué pasó la validación).
- Estado real del servidor: `python -m helix status` y `python -m helix track`.

## Comandos

```bash
python -m pytest tests -q            # 87 tests; no usan internet ni leen el .env real
python -m helix doctor               # entorno, datos, claves, permisos. No opera
python -m helix research             # protocolo completo: reescribe research/results.json y RESULTADOS.md
python -m helix.research.report --md # solo re-redacta RESULTADOS.md desde results.json
python -m helix.research.nq_modules   # anexo H: NQMaster por módulo con costos de Binance (pide los datos de NQ restaurados)
python -m helix.research.zigzag_pa    # anexo I: script ZigZag PA V4.1 de TradingView sobre SOLUSDT (pide velas de 1m y 5m de SOL)
python -m helix replay --start 2024-01-01 --reset   # historia real por el corredor; después, reset --yes antes de run
```

Se corren desde `binance/`.

## Reglas de esta carpeta

- **Secretos.** Las claves viven solo en `binance/.env` del servidor (ignorado por git). Nunca en código, tests, commits, bitácora ni respuestas. Si aparece una clave en un chat o en un archivo subido, no se copia: se le pide a Federico que la revoque.
- **Protocolo.** Una idea nueva se escribe en `research/PROTOCOLO.md` (regla, grilla y criterio) y se commitea **antes** de calcular, como el anexo G. Se elige en IS 2020-23 y se comprueba en OOS 2024-26 sin re-optimizar. Lo que se miró después de ver resultados se declara como ronda 2 y no cuenta como validación.
- **Datos posteriores al 2026-11-30** son un tercer período que nadie miró al elegir: sirven para comprobar, no para elegir.
- **Un solo camino de código.** El backtest y el corredor calculan pesos con las mismas funciones (`helix/research/protocol.py` vía `helix/live/portfolio.py`). `tests/test_live.py::test_replay_matches_the_research_engine` lo exige; si cambiás el motor o el corredor, ese test tiene que seguir pasando.
- **Riesgo.** Los topes de `HARD` en `helix/settings.py` no se relajan para mejorar un resultado. El supervisor solo puede bajar su escala y pausar (`LLM_WRITABLE`); no le agregues permisos.
- **El adaptador de Binance no mueve fondos.** `tests/test_live.py::test_adapter_has_no_way_to_move_funds_out` falla si aparece un endpoint de retiro o transferencia.
- **`research/RESULTADOS.md` se genera.** No se edita a mano: se cambia `helix/research/report.py` y se corre `--md`.
- **Modo live.** Nadie lo activa por Federico: pide `HELIX_ALLOW_LIVE=1` en el `.env` y el modo en el panel.

## Trampas conocidas

- Binance devuelve HTTP 451 desde regiones que no atiende (incluida la nube donde se desarrolló). No se rodea con proxy.
- Después de un `replay`, `run` se niega a arrancar hasta `reset --yes`.
- `daily.ret` es de cierre a cierre por día UTC. Con una hora de rebalanceo distinta de 00:00, el día del corredor y el paso del modelo no coinciden.
- `replay` no aplica el stop de catástrofe; el corredor en vivo sí.
- `helix/panel/demo_seed.py` escribe datos sintéticos marcados DEMO. Ningún número de ahí es un resultado.
- En papel, el deslizamiento medido es el del modelo por construcción. El dato de ejecución que vale es el de `live`.
