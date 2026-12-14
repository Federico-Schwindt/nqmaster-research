# Experimento 24: el plan de campaña con precios y reglas de diciembre, y dos cambios — 2026-12-13

Regla pre-registrada: `docs/PLAN_2026-12-13_exp24.md` (commit `50543a5`). Script: `research/mine/exp24_diciembre.py` → `research/mine/exp24_diciembre.json`. Motor: `objective.py` y `prop_wf.py` sin tocar. Plan: Lucid Flex 150K + MFFU Rapid EOD 50K, arranques cada 5 días. Cada celda es T1 / T2 (arranques 2020-22 / 2023-26). Es una simulación: no promete ingresos.

**Controles:** R0 (mezcla = `prop_wf_mix.pkl`) diferencia 0; R2 (octubre = `objective_baseline.json`, 12 celdas) diferencia 0; R4 (MFFU armada a mano = motor, 600 caminos) diferencia 0; R5 (Lucid de B2 con el disparador apagado = motor, 1200 caminos) diferencia 0; R6 (fondeadas vivas por plaza en B2, máximo) 1; S (`objective.selftest(200)`) 0 diferencias. Todos pasan.

## Lectura

**Parte A: con los precios y las reglas de diciembre el plan rinde menos.** En el bootstrap de 2023-26 la mediana pasa de 14.689 a 13.710 $/mes con edge completo, de 8.418 a 7.057 con −35 % y de −566 a −3.105 con edge cero. M2 con edge completo sube de 8,5 a 11,3 %: ahora supera el tope de 10 % aun con todo el edge. En la historia contigua de 2020-22 con −35 % la mediana cae de 6.163 a 3.769 $/mes y M2 sube de 30,8 a 47,4 %. Ahí pesan sobre todo las reglas (consistencia 40 % y 3 días): con las reglas de octubre y los precios nuevos queda en 5.231 y 31,7 %. Con edge cero pesa el precio. Si el cupón de octubre siguiera en la misma proporción (Lucid a $286), el bootstrap de 2023-26 daría 14.214 / 7.692 / −1.769.

**B1 (5 MFFU con DLL en vez de 3 sin DLL): la regla lo acepta con el motor tal cual, pero no se adopta.** Con el motor gana 1.683 $/mes en promedio con edge completo (mejor en 85,6 % de los caminos) y 649 con −35 %; M2 queda igual y con edge cero pierde unos 180 $/mes más. La revisión adversarial mostró que eso no es robusto:
- El motor corta el día de la eval cuando el **cierre** de un minuto llega a −$1.000; una firma en tiempo real corta al **tocarlo**. Con el corte al tocar, B1 falla la condición f (edge cero, contiguo: −509 $/mes contra −200 permitido) y, en otras variantes, la b. La eval de MFFU opera ×8 y esos lotes bajan y se recuperan dentro del minuto a menudo.
- Las condiciones e y f están dentro del ruido del sorteo: con otras tres semillas, dos rechazan B1.
- Sin el código CLUB, B1 falla la d (M2 contiguo con −35 % sube 2,5 puntos) y la f (−306 / −287 $/mes).
- No es «la misma economía por cuenta»: en 2023-26 una MFFU con DLL a $120 deja 12 % menos que una sin DLL a $165 con edge completo y 19-28 % menos con −35 %. La ganancia de B1 son dos cuentas más menos ese castigo por cuenta.

Queda como pregunta para MFFU, no como cambio: (1) ¿el DLL de la Rapid EOD 50K rige también en la eval y cómo se dispara? Si rige solo en la fondeada, B1 sale más fuerte en todas las variantes; si rige en la eval al tocar, B1 no pasa. (2) ¿Cómo se combinan los topes de 3 sin DLL y 5 con DLL? La revisión vio, fuera del pre-registro y con T1 y T2 ya leídos, que 3 sin DLL más 2 con DLL rinde más que B1 en todos los casos (+2.107 / +989 $/mes en el bootstrap de 2023-26); como ya no hay datos sin mirar, eso es una hipótesis y no un resultado.

**B2 (eval de Lucid tras el 4.º retiro) no pasa:** en la historia contigua con −35 % pierde 36 $/mes en promedio (se pedía ≥ 0), y la revisión lo confirma en las cinco fases de la grilla de arranques (−16 a −65). Con edge completo la ganancia se concentra en pocos caminos (mediana 0; mejor en 40 %, peor en 44 % de los arranques contiguos).

Nota de procedimiento: una prueba corta con 20 caminos, para buscar errores, mostró las medianas contiguas de 2023-26 de D, B1 y B2 antes de la corrida completa. La regla ya estaba commiteada (`50543a5`) y no se tocó. La sensibilidad sin CLUB se agregó después de leer el veredicto y no cuenta para él.

## Revisión adversarial

Revisión adversarial hecha por un agente con un motor propio armado desde el texto del plan (solo reusa `race`, `dayvec`, `seat_flow` y `fund_flow`); archivada en `docs/experimentos/revisiones/exp24_2026-12-13/`. Reprodujo todas las celdas de T2 de D, B1 y B2 y las siete condiciones con diferencia 0 (máximo 3e-15). Verificó los vectores de la MFFU con DLL contra `ep_of` y `Fund.vec`, que el DLL suave corta el día y nunca quiebra la cuenta, el cableado de las cinco MFFU, los caminos compartidos entre brazos, el mundo de +4 ticks, la plaza de B2 escrita aparte en Python puro y la firma de Lucid de diciembre contra el relevamiento. Hallazgos: (alto) B1 depende de que el DLL de la eval se dispare al cierre del minuto; (medio) e y f dentro del ruido de la semilla; (medio) la frase «misma economía por cuenta» es falsa en 2023-26; (medio) sin CLUB B1 falla d y f; (bajo) R6 de B1 es por construcción y la revisión lo confirmó; (bajo) el recorte del edge se resta desde la apertura en cada minuto, lo que adelanta el DLL y juega en contra de B1. Sobre el diagnóstico del explorador: sus cifras se reproducen, pero con todas las ventanas de 60 días del período la estrategia sola queda negativa el 8,2 % (T1) y el 13,3 % (T2) del tiempo con edge completo, así que «ya por encima de 10 %» vale solo para 2023-26; y el ruido del M2 contiguo, con un bootstrap de bloques de 60 días, es de 4,3 puntos (T1) y 9,2 (T2).

## Parte A: el plan con precios y reglas de diciembre

**Bootstrap, 1.000 caminos**

| Plan | Edge | Mediana $/mes | p10 $/mes | M2 % | P(año en pérdida) % | Evals perdidas/mes |
|---|---|---|---|---|---|---|
| Octubre (reglas del 02, Lucid $215, MFFU $157) | completo | 16.173 / 14.689 | 9.243 / 7.041 | 4,5 / 8,5 | 0,0 / 0,6 | 1,89 / 3,28 |
| Octubre (reglas del 02, Lucid $215, MFFU $157) | −35 % | 8.824 / 8.418 | 2.464 / 1.801 | 22,3 / 22,6 | 3,9 / 4,2 | 4,00 / 5,72 |
| Octubre (reglas del 02, Lucid $215, MFFU $157) | cero | -789 / -566 | -3.712 / -4.182 | 63,4 / 63,1 | 56,4 / 55,3 | 12,42 / 14,25 |
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) | completo | 15.268 / 13.710 | 8.372 / 5.596 | 5,8 / 11,3 | 0,3 / 1,0 | 1,87 / 3,45 |
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) | −35 % | 7.517 / 7.057 | 747 / -72 | 26,2 / 28,2 | 7,2 / 10,1 | 3,99 / 5,92 |
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) | cero | -3.297 / -3.105 | -6.364 / -7.148 | 72,5 / 71,5 | 72,7 / 71,2 | 12,77 / 14,50 |
| Diciembre con Lucid a $286 | completo | 15.570 / 14.214 | 8.736 / 6.227 | 5,2 / 10,1 | 0,1 / 0,5 | 1,87 / 3,45 |
| Diciembre con Lucid a $286 | −35 % | 7.982 / 7.692 | 1.368 / 901 | 24,8 / 25,4 | 5,7 / 7,6 | 3,99 / 5,92 |
| Diciembre con Lucid a $286 | cero | -2.092 / -1.769 | -4.939 / -5.505 | 69,1 / 67,2 | 67,4 / 63,3 | 12,77 / 14,50 |
| Reglas de octubre, Lucid $379 y MFFU $165 | completo | 15.583 / 13.859 | 8.682 / 5.969 | 5,6 / 10,4 | 0,1 / 1,1 | 1,89 / 3,28 |
| Reglas de octubre, Lucid $379 y MFFU $165 | −35 % | 7.944 / 7.361 | 1.489 / 176 | 24,7 / 26,5 | 6,2 / 9,0 | 4,00 / 5,72 |
| Reglas de octubre, Lucid $379 y MFFU $165 | cero | -2.806 / -2.891 | -6.222 / -7.063 | 69,5 / 70,6 | 69,9 / 72,3 | 12,42 / 14,25 |

**Historia contigua, arranques cada 5 días**

| Plan | Edge | Mediana $/mes | p10 $/mes | M2 % | P(año en pérdida) % | Evals perdidas/mes |
|---|---|---|---|---|---|---|
| Octubre (reglas del 02, Lucid $215, MFFU $157) | completo | 12.685 / 18.522 | 6.925 / 2.101 | 12,5 / 22,4 | 0,0 / 5,3 | 2,62 / 3,48 |
| Octubre (reglas del 02, Lucid $215, MFFU $157) | −35 % | 6.163 / 11.285 | 894 / -1.502 | 30,8 / 27,5 | 0,0 / 14,4 | 5,03 / 7,20 |
| Octubre (reglas del 02, Lucid $215, MFFU $157) | cero | -3.583 / 512 | -4.212 / -5.078 | 79,3 / 73,2 | 59,5 / 49,2 | 13,68 / 16,01 |
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) | completo | 12.117 / 16.175 | 6.453 / 1.682 | 15,9 / 20,0 | 0,0 / 6,8 | 2,25 / 3,64 |
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) | −35 % | 3.769 / 9.943 | -2.880 / -3.126 | 47,4 / 29,8 | 26,2 / 16,7 | 4,66 / 6,91 |
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) | cero | -5.969 / -1.490 | -6.978 / -8.634 | 81,7 / 76,1 | 64,3 / 55,3 | 13,95 / 15,59 |
| Diciembre con Lucid a $286 | completo | 12.493 / 16.679 | 6.849 / 2.245 | 13,4 / 17,8 | 0,0 / 4,5 | 2,25 / 3,64 |
| Diciembre con Lucid a $286 | −35 % | 4.375 / 10.654 | -2.131 / -2.022 | 46,7 / 27,7 | 25,0 / 15,2 | 4,66 / 6,91 |
| Diciembre con Lucid a $286 | cero | -4.636 / -196 | -5.428 / -6.704 | 81,7 / 74,4 | 63,1 / 50,0 | 13,95 / 15,59 |
| Reglas de octubre, Lucid $379 y MFFU $165 | completo | 11.882 / 17.775 | 6.188 / 841 | 15,2 / 24,1 | 0,0 / 8,3 | 2,62 / 3,48 |
| Reglas de octubre, Lucid $379 y MFFU $165 | −35 % | 5.231 / 9.930 | -397 / -3.479 | 31,7 / 30,6 | 11,9 / 18,2 | 5,03 / 7,20 |
| Reglas de octubre, Lucid $379 y MFFU $165 | cero | -5.953 / -1.923 | -6.978 / -8.379 | 79,3 / 74,9 | 63,1 / 57,6 | 13,68 / 16,01 |

## Parte B: veredicto por la regla (T2, contra diciembre)

**B1: 5 MFFU con DLL a $120: la regla lo acepta con el motor tal cual** (no se adopta: ver la lectura y la revisión adversarial).

| Condición | Detalle | Cumple |
|---|---|---|
| a. Bootstrap, edge completo: ganancia media > 0 y P(ganancia > 0) ≥ umbral (75 %) | media 1.683 $/mes, mejor en 85,6 %, peor en 14,4 % | sí |
| b. Bootstrap, −35 %: ganancia (B1: media > 0 y P ≥ 60 %; B2: media ≥ 0) | media 649 $/mes, mejor en 64,3 %, peor en 35,7 % | sí |
| c. Contiguo: ganancia media > 0 (completo) y ≥ 0 (−35 %) | completo: media 1.684 $/mes, mejor en 84,8 %, peor en 15,2 %; −35 %: media 456 $/mes, mejor en 60,6 %, peor en 39,4 % | sí |
| d. M2 no empeora más de 1,0 (bootstrap) ni 2,0 (contiguo) | boot completo -0,2; boot −35 % -0,0; cont completo -0,5; cont −35 % 0,9 | sí |
| e. p10 con −35 % (bootstrap) no baja más de $200 | -56 $/mes | sí |
| f. Edge cero: mediana no empeora más de $200 | bootstrap -183; contiguo -172 $/mes | sí |
| g. +4 ticks, contiguo: ganancia media > 0 y M2 ≤ +2,0 | media 628 $/mes, mejor en 72,7 %, peor en 27,3 %; M2 0,3 | sí |

**B2: eval de Lucid tras el 4.º retiro: sin cambio.** Falla: c.

| Condición | Detalle | Cumple |
|---|---|---|
| a. Bootstrap, edge completo: ganancia media > 0 y P(ganancia > 0) ≥ umbral (60 %) | media 773 $/mes, mejor en 60,6 %, peor en 31,1 % | sí |
| b. Bootstrap, −35 %: ganancia (B1: media > 0 y P ≥ 60 %; B2: media ≥ 0) | media 206 $/mes, mejor en 36,9 %, peor en 41,8 % | sí |
| c. Contiguo: ganancia media > 0 (completo) y ≥ 0 (−35 %) | completo: media 208 $/mes, mejor en 40,2 %, peor en 43,9 %; −35 %: media -36 $/mes, mejor en 33,3 %, peor en 50,0 % | no |
| d. M2 no empeora más de 1,0 (bootstrap) ni 2,0 (contiguo) | boot completo -0,6; boot −35 % -0,0; cont completo 0,1; cont −35 % 0,3 | sí |
| e. p10 con −35 % (bootstrap) no baja más de $200 | 0 $/mes | sí |
| f. Edge cero: mediana no empeora más de $200 | bootstrap -24; contiguo -183 $/mes | sí |
| g. +4 ticks, contiguo: ganancia media > 0 y M2 ≤ +2,0 | media 389 $/mes, mejor en 38,6 %, peor en 43,9 %; M2 0,2 | sí |

## Tres casos de los cambios

| Plan | Edge | Mediana $/mes | p10 $/mes | M2 % | P(año en pérdida) % | Evals perdidas/mes |
|---|---|---|---|---|---|---|
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) (bootstrap) | completo | 15.268 / 13.710 | 8.372 / 5.596 | 5,8 / 11,3 | 0,3 / 1,0 | 1,87 / 3,45 |
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) (bootstrap) | −35 % | 7.517 / 7.057 | 747 / -72 | 26,2 / 28,2 | 7,2 / 10,1 | 3,99 / 5,92 |
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) (bootstrap) | cero | -3.297 / -3.105 | -6.364 / -7.148 | 72,5 / 71,5 | 72,7 / 71,2 | 12,77 / 14,50 |
| B1: 5 MFFU con DLL a $120 (bootstrap) | completo | 17.823 / 15.471 | 9.688 / 5.954 | 5,3 / 11,1 | 0,3 / 0,9 | 1,92 / 3,66 |
| B1: 5 MFFU con DLL a $120 (bootstrap) | −35 % | 8.673 / 7.615 | 847 / -128 | 25,5 / 28,2 | 6,8 / 10,5 | 4,23 / 6,40 |
| B1: 5 MFFU con DLL a $120 (bootstrap) | cero | -3.391 / -3.288 | -6.520 / -7.340 | 72,3 / 71,9 | 72,1 / 72,9 | 14,30 / 16,41 |
| B2: eval de Lucid tras el 4.º retiro (bootstrap) | completo | 16.327 / 14.454 | 8.839 / 5.665 | 5,5 / 10,7 | 0,3 / 1,0 | 2,05 / 3,71 |
| B2: eval de Lucid tras el 4.º retiro (bootstrap) | −35 % | 7.748 / 7.237 | 741 / -72 | 26,1 / 28,1 | 7,2 / 10,3 | 4,21 / 6,28 |
| B2: eval de Lucid tras el 4.º retiro (bootstrap) | cero | -3.304 / -3.129 | -6.364 / -7.148 | 72,6 / 71,8 | 74,0 / 72,7 | 12,95 / 14,73 |
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) (contiguo) | completo | 12.117 / 16.175 | 6.453 / 1.682 | 15,9 / 20,0 | 0,0 / 6,8 | 2,25 / 3,64 |
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) (contiguo) | −35 % | 3.769 / 9.943 | -2.880 / -3.126 | 47,4 / 29,8 | 26,2 / 16,7 | 4,66 / 6,91 |
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) (contiguo) | cero | -5.969 / -1.490 | -6.978 / -8.634 | 81,7 / 76,1 | 64,3 / 55,3 | 13,95 / 15,59 |
| B1: 5 MFFU con DLL a $120 (contiguo) | completo | 13.708 / 18.004 | 6.962 / 1.675 | 13,5 / 19,4 | 0,0 / 6,8 | 2,30 / 3,83 |
| B1: 5 MFFU con DLL a $120 (contiguo) | −35 % | 3.704 / 10.148 | -2.995 / -3.262 | 49,1 / 30,7 | 26,2 / 17,4 | 5,25 / 7,53 |
| B1: 5 MFFU con DLL a $120 (contiguo) | cero | -6.114 / -1.661 | -7.163 / -8.803 | 81,7 / 76,1 | 63,1 / 56,1 | 16,14 / 17,54 |
| B2: eval de Lucid tras el 4.º retiro (contiguo) | completo | 12.275 / 16.240 | 6.563 / 1.672 | 12,0 / 20,1 | 0,0 / 6,8 | 2,22 / 3,72 |
| B2: eval de Lucid tras el 4.º retiro (contiguo) | −35 % | 4.538 / 10.160 | -2.880 / -3.126 | 46,9 / 30,1 | 26,2 / 17,4 | 5,45 / 7,41 |
| B2: eval de Lucid tras el 4.º retiro (contiguo) | cero | -5.969 / -1.672 | -6.978 / -8.634 | 81,7 / 76,1 | 64,3 / 56,8 | 13,66 / 15,91 |

## Sensibilidad sin el código CLUB (informativa, no pre-registrada)

B1 contra diciembre con MFFU a precio de lista en los dos lados ($200 con DLL, $275 sin DLL). Ganancia emparejada en T2.

| Fuente | Edge | Ganancia media $/mes | Mejor en % | Peor en % |
|---|---|---|---|---|
| bootstrap | completo | 1.661 | 85,0 | 15,0 |
| bootstrap | −35 % | 607 | 63,2 | 36,8 |
| bootstrap | cero | -252 | 16,6 | 83,2 |
| contiguo | completo | 1.665 | 83,3 | 16,7 |
| contiguo | −35 % | 415 | 59,1 | 40,9 |
| contiguo | cero | -190 | 15,2 | 84,8 |

## +4 ticks por lado (condición g, contiguo)

| Plan | Edge | Mediana $/mes | p10 $/mes | M2 % |
|---|---|---|---|---|
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) | completo | 5.659 / 11.863 | -432 / -1.920 | 36,5 / 31,2 |
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) | −35 % | 1.790 / 5.341 | -4.528 / -5.153 | 53,0 / 48,6 |
| Diciembre (Lucid 40 %, 3 días, $379; MFFU $165) | cero | -5.818 / -3.711 | -6.812 / -8.613 | 82,0 / 84,3 |
| B1: 5 MFFU con DLL a $120 | completo | 6.228 / 12.230 | -433 / -2.039 | 36,1 / 31,5 |
| B1: 5 MFFU con DLL a $120 | −35 % | 1.734 / 5.438 | -4.641 / -5.243 | 52,9 / 50,6 |
| B1: 5 MFFU con DLL a $120 | cero | -5.969 / -3.942 | -6.999 / -8.856 | 82,0 / 84,4 |
| B2: eval de Lucid tras el 4.º retiro | completo | 6.045 / 12.208 | -432 / -1.920 | 36,1 / 31,3 |
| B2: eval de Lucid tras el 4.º retiro | −35 % | 589 / 5.448 | -4.528 / -5.153 | 53,5 / 48,6 |
| B2: eval de Lucid tras el 4.º retiro | cero | -5.818 / -3.713 | -6.812 / -8.613 | 82,0 / 85,4 |

## Riesgos que el motor no modela

- B1: cómo se combinan los topes de MFFU (3 sin DLL, 5 con DLL) no está escrito; el apagón de noticias de ±2 minutos en la fondeada no está modelado; el DLL se aplica al cierre del minuto en la eval y al mínimo del minuto en la fondeada; el descuento CLUB puede no durar.
- B2: depende de la convención del motor al 5.º retiro (el saldo que queda no se cobra), distinta del paso a LucidLive; puede que Lucid no permita demorar la activación de una fondeada.
- Los precios de Lucid son de terceros (sin cupón confirmado); confirmarlos en el checkout.

## Cómo repetirlo

```bash
cd research/mine
python3 exp24_diciembre.py        # JSON + este informe
python3 exp24_diciembre.py --md   # rearma el informe desde el JSON
```

Corrida: 133 s.
