# Explorador de la ronda 9: ideas sobre las operaciones para las ventanas negativas de 60 días (2026-12-13)

Un agente, de solo lectura, buscó ideas no probadas sobre las operaciones o el portafolio que bajen la fracción de ventanas de 60 días en pérdida de la estrategia sin bajar el ingreso. Solo miró IS: `research_set('ultra_d4')` sobre NQ real (nqdb), 2020-10-15 a 2023-12-29, 830 días, por contrato base. No miró C24 ni REAL. Scripts en `scripts/` (`a1_load.py` a `a11_yield.py`; el pickle intermedio `is_daily.pkl` no se archiva). **Es un informe sin revisión ni pre-registro.**

## Diagnóstico en IS

- **Las ventanas malas vienen de que los días malos se agrupan, no de un Sharpe bajo.** Sharpe diario 3,43: con días independientes daría ~4,7 % de ventanas negativas; se ven 11,0 %. Razón de varianzas a 60 días 2,77 (barajado p95 1,48), 1,49 sacando la media de cada año (igual que el experimento 07). Dos episodios: enero-marzo de 2021 y julio-septiembre más diciembre de 2023.
- **El régimen malo es un mercado tranquilo, sin dirección clara y que sube de a poco.** Correlación del resultado de 60 días con el mercado de esos 60 días: rango RTH +0,79, eficiencia intradía +0,74, retorno de NQ −0,57, retorno nocturno −0,61.
- **Quién pierde en las ventanas negativas:** los cortos del grupo de reloj (MOM1030, MOM11, MOM13, VOLB, CPI09), −1.463 $ de media por ventana. Los cortos son 1.674 de 4.068 operaciones pero $39.000 de los $72.700 de IS.
- **Los módulos casi no se correlacionan día a día (0,033) pero sí a 60 días (0,18; 0,4-0,72 dentro del grupo de reloj y ORB).** Por eso repartir módulos entre cuentas (diagnóstico 11, experimento 23) no separa las rachas malas.
- **Lo que haría falta:** cada +$1 por contrato y operación (~7 % del neto de $14,64) baja la fracción de 11,0 a 9,1 %; bajar de 10 % en 2023-26 (13,3 %) pide +$1,5-2 por operación en todas las operaciones.

## Idea 1: una pata larga fija de NQ como cobertura

Tener 0,5 MNQ largo por contrato base desde las 18:00 hasta las 15:55 todos los días, sin stop ni filtro. El momentum intradía paga en caídas volátiles y falla en subas tranquilas, que es justo donde gana el índice. En IS: correlación diaria con la estrategia −0,02, a 60 días −0,56; ventanas negativas 11,0 → 7,3 %; media $/día 87,6 → 88,0; desvío diario +10 %; Sharpe diario 3,43 → 3,14; con k = 0,25, 9,6 %. Lo más cercano probado fue ONDRIFT (largo 18:00 → 07:00 con stops, que bloqueaba los cortos nocturnos), rechazado por Sharpe diario (`Conocimiento/Descartado/Ronda de mejoras 3-oct (techo del sistema).md:18`); esa ventana no cubre (+0,12 a 60 días) y la cobertura está entre las 07:00 y las 15:55.

**Choca con dos cosas:**
- La regla 3 del protocolo (`.claude/skills/validacion/SKILL.md`: sumada al portafolio tiene que subir el Sharpe en los dos períodos) la rechaza por construcción, porque baja el Sharpe diario. Evaluarla con la fracción de ventanas negativas de 60 días es una decisión de Federico.
- En `NQMaster.cs` las órdenes manejadas operan una sola posición neta: la pata larga bloquearía cada corto por la regla de conflicto o se cerraría con cada corto. Hacerlo bien exige lógica de posición propia (cambio grande), otra instancia (choca con el control de cuenta contra estrategia) u otro instrumento.

Riesgos: la anticorrelación se apoya en un año bajista (2022, el mejor de la estrategia); no cubre las caídas tranquilas (agosto-septiembre de 2023 creó 9 ventanas negativas nuevas); suma varianza diaria, que en cuentas prop puede subir quiebres y fees; su rendimiento es la prima del índice, no un edge.

## Idea 2: la misma pata, solo con el cierre anterior sobre su media de 200 días

Activa el 67 % de los días; en IS, ventanas negativas 7,5 % con k = 0,5, media +1,8 %, desvío +6 %. Un parámetro más.

## Lado de las operaciones: agotado para este objetivo

Las palancas están documentadas como fallidas fuera de muestra (`docs/historia/ifvg-sniper-nt8-project.md:87, 141, 269, 272`; `research/mine/foundations_report.md`; `docs/guia/validacion.md:310`; notas de `Conocimiento/Descartado/`; router del experimento 13 con AUC 0,486). Las pruebas nuevas en IS dieron nulo: salidas por tiempo solo para los cortos del grupo de reloj (ruido) y patas solo nocturnas (rinden ~0 y no cubren). Un tamaño constante dentro de una ventana de 60 días no puede cambiar su signo: solo resultado extra positivo en el régimen malo lo hace.

Nota de medición: el motor cobra $1,90 por MNQ ida y vuelta y Lucid cobra $1,00 (`.claude/skills/prop-rules/SKILL.md`); el protocolo fija $1,90, así que no se cambia.
