# Informe del explorador de la ronda 8 (2026-12-13)

Un agente, de solo lectura, buscó la próxima idea sin probar para bajar M2 (ventanas de 60 días con caja negativa) o subir el ingreso del plan de campaña. Sus scripts están en `scripts/` (se corren desde `research/mine`; las rutas `/tmp/...` de adentro son de esa corrida; solo `out_mffu.txt` y `out_pre.txt` guardaron salida). Todas las cifras de candidatos son de T1 (2020-22); T2 lo usó solo para diagnosticar la base y repreciarla. **Es un informe sin revisión**: el experimento 24 (`docs/PLAN_2026-12-13_exp24.md`) recalcula lo que usa.

## Diagnóstico de M2 (sin revisar)

1. **M2 sigue a la estrategia, no a las cuentas.** Las ventanas negativas del plan coinciden en 89-93 % con las ventanas en que la estrategia sola gana menos de unos $0-1.500 en 60 días por contrato base (`diag_thr.py`). La estrategia sola tiene 60 días negativos el 11,0 % del tiempo en T1 y el 14,2 % en T2 con edge completo (22,7 / 26,1 % con −35 %): ya por encima del tope de 10 %.
2. **Las ventanas negativas son de fees.** En T2 con edge completo, el 89 % no tiene retiros y el 99 % no tiene retiro de Lucid; las fees medias en ellas son $6.100 ($9.000 con −35 %). Solo 2,0 puntos de ventanas terminan a menos de $2.000 del cero (0,6 puntos a menos de $3.000 con −35 %): ninguna palanca de fees da vuelta 3 puntos (`diag_m2.py`).
3. **Un episodio malo lo explica casi todo:** junio de 2023 a marzo de 2024, más agosto de 2024 (unos −$2.500 por contrato base). Una plaza de Lucid que arranca el 2023-05-01 aprueba 4 evals, quema las 4 fondeadas sin cobrar, quema 14 evals y cobra por primera vez el 2024-04-23 (`diag_ep.py`).
4. **El M2 contiguo es ruidoso.** Cambiar el tamaño de la eval de Lucid (6, 7 u 8 contratos con la fondeada en 3) da 12,5 / 15,4 / 7,3 en T1 sin un mecanismo detrás (`t1_size.py`). Con 84 y 132 arranques muy solapados (unos 3 años independientes) el ruido es de unos ±5 puntos; una regla de "mejora ≥ 3 puntos contiguos" puede dar falsos positivos.

**Conclusión del explorador:** con esta estrategia, M2 por debajo de 10 % en la historia contigua de T2 no se alcanza con reglas de cuenta; solo lo mueve el edge por trade. Es una decisión para Federico: redefinir M2, relajarlo o aceptarlo.

## Precios de diciembre

El motor usa Lucid Flex 150K a $215 con cupón / $285 de lista, consistencia 50 % y 1 día (`objective.py:33-36`), y MFFU a $157. En diciembre: Lucid $379 sin límite diario ($323 con él), consistencia 40 % con 3 días (50 % con 2 días es un adicional pago); MFFU Rapid EOD 50K $165 con CLUB (`research/mine/propfirms_2026-12-12.md`). Con Lucid a $379 y MFFU a $165 (reglas de octubre), la base en T2 pasa de M2 bootstrap 8,5 a 10,4 % con edge completo y de 22,6 a 26,5 % con −35 %; p10 con −35 % de $1.801 a $176; con edge cero, de −$566 a −$2.891 por mes (`reprice_base.py`).

## Candidatos (cifras de T1, reglas y precios de octubre)

| Candidato | Edge completo | −35 % | Edge cero | M2 |
|---|---|---|---|---|
| 5 MFFU con DLL a $120 en vez de 3 sin DLL a $157 (`t1_mffu_dll.py`) | bootstrap +$2.716/mes (98,7 % de caminos mejor); contiguo +$2.543, los 84 arranques mejor | bootstrap +$1.325 (84 %); contiguo mediana −$69, media +$763 | mediana −$107 | −0,3 / −0,8 completo; −0,6 / 0,0 con −35 % |
| Eval de Lucid comprada tras el 4.º retiro, una fondeada por plaza (`t1_prestart_cap.py`) | mediana 16.173 → 17.240 (+6,6 %); emparejado +$1.017 (76 % mejor) | emparejado mediana 0, media +$390 | media −$12 | 4,5 → 4,2 bootstrap; 12,5 → 10,0 contiguo |

Descartados por el explorador: Lucid 150K con DLL ($323; peor salvo con edge cero, como el experimento 18), eval de 7-8 contratos o fondeada de 4 (sin ganancia estable, más pérdida con edge cero), y disparar la eval al 3.er retiro (rompe el tope de 5 fondeadas en 7,8-13,2 % de los días).

## Sugerencias de medición

- Juzgar con diferencias emparejadas camino por camino, no solo con el M2 contiguo.
- Agregar un bootstrap con bloques de 63-126 días: la razón de varianzas a 63 días es 2,3-2,5 (experimento 07), así que los bloques de 21 días subestiman cuánto se agrupan los tramos malos y el 8,5 % de M2 bootstrap es probablemente optimista.
