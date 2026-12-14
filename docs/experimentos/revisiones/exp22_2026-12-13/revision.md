# Revisión adversarial del experimento 22 (2026-12-13)

Hecha por un agente, de solo lectura, sobre `research/mine/exp22_tramos.py` y su informe. Los scripts están en `scripts/` y se corren desde `research/mine` (las rutas `/tmp/...` de adentro son de esa corrida).

**Resultado: ningún hallazgo alto ni medio. "Sin cambio" se sostiene.**

- `w1_wiring.py`: cada Lucid *s* arranca el día 5·*s* con `contratos[s]` y `X[s]`; lo demás igual a la base del 02 (6 variantes + orden inverso, reglas del 02 y de diciembre, 3 edges): 0 diferencias.
- `w2_seatparity.py`: `seat_flow` contra `prop_wf.seat` en las cuentas nuevas (2 y 4 contratos, retiros de 4.600 a 8.000, reglas de diciembre): 5.040 cuentas, 0 diferencias. El autotest del motor solo cubría las de la base.
- `w3_recompute.py`: recálculo independiente (M2 por convolución, compras desde el flujo, caminos sorteados de nuevo con la semilla 4242): diferencia máxima 1,4e-14 en mediana, p10, M2 y pares sincronizados, bootstrap y contiguo; la comparación es pareada camino por camino.
- `w4_revdic_md.py`: orden inverso y reglas de diciembre recalculados, diferencia 0; el informe regenerado es idéntico.
- Ninguna variante llega a la condición 1 (mejora de M2 contiguo en T2 de 3,0 puntos): la mejor es 0,86 con edge completo (F2+X1) y 0,08 con −35 % (F1).

| # | Hallazgo bajo | Disposición |
|---|---|---|
| 1 | La condición 2 cuenta empates ("menor o igual", como dice el plan): con edge completo 55,2 % de los caminos empatan (casi todos con M2 = 0) y F2 es estrictamente mejor en 29,6 % | Queda como está en el 22 (regla escrita). En el 23 se informa además la fracción estrictamente mejor; para planes futuros, contar solo mejoras estrictas |
| 2 | La lectura decía que con −35 % la mejora "se da vuelta"; ya era negativa en las tres lecturas | Corregido en el script y en el informe |
| 3 | `docs/ESTADO.md` daba por descartado todo escalonado | Corregido: los cinco vectores probados; otros no se midieron |
| 4 | El corte de diciembre queda en 3240,0000000000005 por redondeo | Cosmético: con 3.240 exacto la diferencia es 0 |
