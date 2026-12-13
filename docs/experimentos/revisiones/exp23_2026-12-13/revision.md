# Revisión adversarial del experimento 23 (2026-12-13)

Hecha por un agente, de solo lectura, sobre `research/mine/exp23_paths.py`, `research/mine/exp23_firmas.py`, su JSON y su informe. Los scripts están en `scripts/` (cada `rN_*.py` escribe su `rN_*.out`; el código común está en `rev_lib.py`). Se corren desde `research/mine` con `python3 -B`; las rutas `/tmp/...` de adentro son de esa corrida, y `r4_qprime.py` escribe un pickle intermedio que no se archiva.

**Resultado: ningún hallazgo alto. "Sin cambio" se sostiene.**

| Script | Qué verificó | Resultado |
|---|---|---|
| `r1_inputs.py` | R0 y R1 de nuevo; el oro se suma y se resta una vez en U, Q y C; rendimiento medio por día de cada conjunto | diferencia 0; FIN = suma de operaciones − costos (5e-13); C rinde 12,6 $/día por contrato, Q 96, U 106 |
| `r2_wiring.py` | motor propio armado con las primitivas del 02, los 4 brazos, 3 edges, 2 períodos, bootstrap y contiguo (48 celdas) | diferencia 0 en mediana, p10, M2, correlación y caminos válidos; un A1 invertido a propósito da otras cifras |
| `r3_corr.py` | correlación Lucid–MFFU con varias definiciones y por qué hay «—» | A1 baja 0,05 con todas; en A2/A3 la caja de MFFU es cero en todos los caminos contiguos de T1 y en 751 de 1.000 del bootstrap |
| `r4_qprime.py` | Q recalculado con las reglas de confluencia de NinjaTrader (Q′) en vez de filtrado | 271 operaciones solo en Q′, 17 solo en Q, 35 con otro lote; A1 con Q′: condición 1 +0,42 / −0,71, el veredicto no cambia |
| `r5_cprime.py` | C recalculado (C′) | A2′ y A3′ quedan en 70,9 % y 76,1 % en la restricción (a), contra 95 % |
| `r6_cond56.py` | condiciones 5 y 6 recalculadas | diferencia 0 con el JSON; +4 ticks por lado = $4 por lote y vuelta |
| `r7_haircut.py` | restricción (a) con tres bases de recorte (propia del conjunto, la de U, proporcional a los lotes) | A2 64-76 %, A3 74-76 %; A1 −0,45 a −0,67 en la condición 1 con −35 % |
| `r8_selftest.py` | `objective.selftest(200)` y conteo de arranques contiguos | 2.400 cuentas, 0 diferencias; 84 y 132 arranques con la ventana de 277 días |

| # | Hallazgo | Severidad | Disposición |
|---|---|---|---|
| 1 | La lectura decía que A2 y A3 «cumplen el mecanismo». Con C las MFFU casi no producen: en la historia contigua de T1 aprueban 28 de 84 evals, no pierden ni cobran y su caja es cero entre los días 20 y 252. La correlación «cero» es la mediana de una minoría de caminos | media | Corregido en la lectura del informe, en `docs/ESTADO.md`, el changelog y la nota del vault |
| 2 | El plan dice 89 y 137 arranques contiguos; el código da 84 y 132 (ventana de 277 días, igual que el 02). 89 y 137 son los de una cuenta de 252 días | baja | Anotado en el informe; el plan queda como se escribió |
| 3 | El control S corrió `selftest(50)` y no el valor por defecto (200) | baja | Repetido con 200: 0 diferencias. Anotado en el informe |
| 4 | Las tablas no decían sobre cuántos caminos sale la correlación | baja | El informe ahora lo muestra entre paréntesis y explica «—» |

Fuera del pre-registro, la revisión midió el reparto inverso (Lucid Q, MFFU U). En la historia contigua de T1 se ve fuerte (M2 5,7 contra 12,5 %), pero en T2 falla: 23,6 contra 22,4 % con edge completo y 35,5 contra 27,5 % con −35 %; en el bootstrap de T2 da 10,7 contra 8,5 %.
