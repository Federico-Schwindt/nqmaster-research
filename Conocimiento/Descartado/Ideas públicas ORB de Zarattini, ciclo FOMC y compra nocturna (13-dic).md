# Ideas públicas: ORB de Zarattini, ciclo FOMC y compra nocturna (13-dic) ❌
Volver a [[00 - MAPA]]

Experimento 25. Regla escrita antes de calcular: `docs/PLAN_2026-12-13_exp25.md` (commit `c60ac2e`). Informe: `docs/experimentos/25_ideas_publicas.md`. Script: `research/mine/exp25_ideas_publicas.py`. Relevamiento de métodos (incluido Fede Esses): `docs/experimentos/revisiones/ideas_2026-12-13_r10/informe_metodos.md`.

- **Fede Esses:** ICT con IFVG sobre NQ, sin reglas cerradas ni registro auditado. Ya probado: ver [[IFVG y SMC]].
- **ORB de 5 minutos (Zarattini y Aziz 2023), reglas exactas** ❌: PF 1,09 / 1,06 / 1,03 (IS / C24 / REAL); 0,98 en REAL con +4 ticks. Baja el Sharpe del portafolio. Funcionaba en 2010-19 y se apagó.
- **Sin cortos en semanas pares del ciclo FOMC (Cieslak et al. 2019)** ❌: los cortos que saca ganan $15.000-19.500 por período y el Sharpe baja en los tres conjuntos. En NQ 2020-26 las semanas pares no rinden más que las impares.
- **Compra nocturna tras un día RTH bajista (Boyarchenko et al. 2023)** ❌: PF 1,16 / 1,30 / 1,20 y 1,21 en 2010-19, casi sin correlación con el sistema. Falla el PF de IS, IS con +4 ticks y la regla 3 en T2. Es la única con señal: su Sharpe solo, de 0,3-0,7, diluye un sistema de 3,5-4 a 1 MNQ.
- **Queda sin probar:** la última media hora condicionada al gamma de los dealers (necesita datos pagos de GEX).
