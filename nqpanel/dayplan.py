"""Plan del día: qué setups de NQMaster están armados en la próxima sesión, a qué hora, con qué historia, qué tamaño y por qué regla.

Es una descripción, no una predicción. NQMaster ya decide solo: cada módulo entra únicamente cuando aparece su setup. Un modelo
que intentó elegir entre esas operaciones según el contexto del día se probó y se descartó (experimento 13,
`docs/experimentos/13_router_contexto.md`): por eso el plan muestra la historia validada de cada setup y no un pronóstico.

Datos: `data/dayplan.json` y `data/reference.json` (los genera `python -m nqpanel.build_data`). Sin FastAPI: lo usan el servidor,
el supervisor y los tests.
"""
from __future__ import annotations

import re
from bisect import bisect_right
from datetime import date, datetime, timedelta, timezone

from . import metrics as M
from .guard import et_from_utc, market_open, utc_ms_from_et
from .ingest import EXIT_NAME_RE
from .store import Store, now_ms

PLAN = M.load_json("dayplan.json")
_REF = M.load_json("reference.json")
SETS = ("IS", "C24", "REAL")
HAIRCUT = 0.35                      # el caso de planificación del proyecto: 35 % menos de edge
GRADE_MIN_N = 30                    # con menos operaciones en algún período no se califica
GRADE_FIRM_PF = 1.15
STALE_S = 15 * 60                   # con el mercado abierto, telemetría más vieja que esto: el panel no sabe qué está pasando
GAP_MS = 11 * 60_000                # la estrategia escribe al menos cada 5 minutos: un hueco mayor a dos latidos es que no estaba corriendo
HW_QTY = {"MOM1030": "q_mom1030", "CPI09": "q_cpi09"}       # los dos módulos de winrate alto: su tamaño viene aparte en la telemetría

# Regla de cada setup, tomada de la documentación del repo (la fuente va al lado). Sesión: Londres < 08:00, Apertura < 11:00, Mediodía < 14:00, Tarde.
SETUPS: dict[str, tuple[str, str]] = {
    "LON": ("Ruptura del rango de 00:00 a 03:00 a favor de la tendencia diaria; entra con límite en el primer FVG después de la ruptura (válido hasta las 08:00). "
            "Stop al otro lado del rango, objetivo 2R, cierre 09:30.", "Conocimiento/Modulos/LON London FVG.md"),
    "SO04": ("04:00: si el precio está a 0,35 ATR o más de la apertura de las 18:00, sigue esa dirección, solo a favor de la tendencia. Objetivo 1R.", "docs/guia/changelog.md"),
    "LF0430": ("04:30: si el precio se movió 0,1 ATR o más desde las 04:00, opera en contra, solo a favor de la tendencia diaria. Stop 0,35 ATR, objetivo 0,5R, máximo 240 min.",
               "docs/guia/modulos.md"),
    "NF05": ("05:00: si el precio se movió 0,35 ATR o más desde las 20:00, opera en contra, en cualquier dirección. Stop 0,2 ATR, objetivo 2R, máximo 240 min.", "docs/guia/modulos.md"),
    "LF06": ("06:00: si el precio se movió 0,2 ATR o más desde las 04:00, opera en contra, en cualquier dirección. Stop 0,2 ATR, objetivo 0,5R, máximo 240 min.", "docs/guia/modulos.md"),
    "REV06": ("06:00: va contra el movimiento de los últimos 30 minutos, a favor de la tendencia. Objetivo 0,3R. No opera si LON ya entró en la misma dirección.",
              "Conocimiento/Modulos/Modulos por horario.md"),
    "ON07": ("07:00: sigue el movimiento de los últimos 30 minutos, a favor de la tendencia. Objetivo 1R, máximo 60 min.", "Conocimiento/Modulos/Modulos por horario.md"),
    "CPI09": ("Solo los días de CPI: a las 09:30 va contra el movimiento de 08:30 a 09:29 si fue de 0,05 ATR o más. Stop 0,35 ATR, objetivo 0,5R, máximo 60 min.", "encabezado de NQMaster.cs"),
    "ICT": ("De 09:30 a 10:30 en velas de 5 minutos: barrido de un nivel no tomado (extremo de ayer, de la noche o de Londres) y cambio de estructura en las 4 velas siguientes, "
            "a favor de la tendencia. Límite en el retest, objetivo 1R.", "Conocimiento/Modulos/ICT Open.md"),
    "VOLB": ("Ruptura de volatilidad: orden stop en la apertura de las 09:30 más o menos 0,45 veces el rango del día anterior, en las dos direcciones. Stop en la apertura, "
             "objetivo 2R, entradas hasta las 15:00.", "Conocimiento/Modulos/Ultra (11 años, volatility breakout).md"),
    "ORFAIL": ("Ruptura fallida del rango de los primeros 15 minutos: rompe 0,1 ATR o más y vuelve a cerrar adentro, a favor de la tendencia. Objetivo: el otro lado del rango.",
               "docs/guia/changelog.md"),
    "MOM1030": ("10:30: a favor de la tendencia, objetivo 0,3R, máximo 60 min. Solo entra si otro módulo ya está abierto en la misma dirección.", "Conocimiento/Modulos/Modulos por horario.md"),
    "ORB60": ("Ruptura del rango de 09:30 a 10:30 en días de retroceso (ayer se movió menos de 0,44 ATR a favor de la tendencia): orden stop del lado de la tendencia, de 10:30 a 13:00. "
              "Stop al otro lado del rango con tope de 0,35 ATR, objetivo 0,6R.", "Conocimiento/Modulos/ORB60 Pullback Day.md"),
    "MOM11": ("11:00: compra si el precio está sobre la apertura de las 09:30 y vende si está debajo, siempre que esté del mismo lado del VWAP. Stop 0,25 ATR, objetivo 0,3R.",
              "Conocimiento/Modulos/MOM11.md"),
    "RV11": ("11:00: con volumen relativo de 0,8 o menos y el precio a 0,25 ATR o más del cierre anterior, sigue esa dirección. Objetivo 1R.", "docs/guia/changelog.md"),
    "ORB90": ("Como ORB60 con el rango de 90 minutos (09:30 a 11:00), solo en días de retroceso y a favor de la tendencia. Objetivo 0,6R.", "Conocimiento/Modulos/MaxPlus (ORB90 + MSEQS).md"),
    "CRT11": ("12:00: la vela de 11:00 a 12:00 barre un extremo de la de 10:00 a 11:00 y cierra de vuelta adentro; entra a favor de la tendencia diaria. "
              "Stop detrás del extremo, objetivo 2R.", "Conocimiento/Modulos/CRT11.md"),
    "CAM3": ("Falso quiebre del nivel Camarilla L3 (tendencia alcista) o H3 (bajista) entre las 10:00 y las 15:30, a favor de la tendencia. Objetivo: el VWAP.", "docs/guia/changelog.md"),
    "MOM13": ("13:00: a favor de la tendencia, objetivo 1R, máximo 240 min. Solo entra si otro módulo ya está abierto en la misma dirección.", "Conocimiento/Modulos/Modulos por horario.md"),
    "VW13": ("13:01: precio a 0,15 ATR o más del VWAP, a favor de la tendencia (2 lotes desde 0,30 ATR). Stop 0,15 ATR, objetivo 0,5R.", "docs/guia/modulos.md"),
    "MSEQ": ("Secuencia de momentum en velas de 5 minutos, solo en días alcistas, de 10:30 a 15:45: una vela bajista y cinco alcistas seguidas con cierres cada vez más altos. "
             "Objetivo 0,5R.", "Conocimiento/Modulos/MSEQ Momentum Sequence.md"),
    "MSEQS": ("La misma secuencia en corto, solo los días en que ORB60 entró en corto.", "Conocimiento/Modulos/MaxPlus (ORB90 + MSEQS).md"),
    "LATE15": ("15:00: si el precio ya se movió 0,5 ATR o más desde la apertura de las 09:30 a favor de la tendencia diaria, entra a favor. Stop 0,3 ATR, objetivo 0,5R, cierre 15:55.",
               "docs/guia/modulos.md"),
}

# Módulos que cada perfil deja apagados respecto de Ultra (encabezado de NQMaster.cs). Custom no se conoce desde el panel.
PROFILE_OFF = {
    "Ultra": (),
    "UltraQ": ("ON07", "LON", "ICT", "SO04", "RV11", "ORFAIL", "CAM3"),
    "WR70Plus": ("LON", "ON07", "MOM13", "MOM1030", "SO04", "RV11", "ORFAIL", "CAM3"),
    "Durable": tuple(k for k in SETUPS if k not in ("ORB60", "ORB90", "MSEQS", "CRT11", "VOLB", "NF05")),
}
PROFILE_NOTE = {
    "UltraQ": "UltraQ además opera VW13 solo desde 0,30 ATR.",
    "WR70Plus": "WR70Plus usa otros objetivos en ORB60 y VOLB, y los nocturnos NF05, LF06 y LF0430 dependen de su interruptor: la historia de abajo es la del perfil Ultra.",
    "Durable": "Durable opera solo los seis módulos que aguantaron 16 años de futuros reales.",
    "Custom": "Perfil Custom: el panel no sabe qué módulos tenés prendidos; se muestran todos.",
}
DOW = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


QTY_RE = re.compile(r" x(\d+) @|\((\d+) contrato")         # cantidad en el texto de una entrada / salida («x2 @») o de un cierre («(2 contrato(s)»)


def _minutes(hhmm: str) -> int:
    return int(hhmm[:2]) * 60 + int(hhmm[3:5])


def session_of(hhmm: str) -> str:
    m = _minutes(hhmm)
    return "Londres" if m < 8 * 60 else "Apertura" if m < 11 * 60 else "Mediodía" if m < 14 * 60 else "Tarde"


def trading_day(now: int | None = None) -> tuple[date, datetime, bool]:
    """Día de operación al que pertenece `now` (ms UTC): (fecha, hora de Nueva York, si ese día ya empezó a correr).

    La sesión del CME cierra a las 17:00 de Nueva York; desde ahí y durante el fin de semana el plan es el del próximo día hábil.
    Todos los setups entran entre las 03:00 y las 15:45, así que el día de operación es la fecha de calendario. No conoce feriados."""
    et = et_from_utc(datetime.fromtimestamp((now or now_ms()) / 1000, timezone.utc))
    d = et.date()
    if et.hour >= 17:
        d += timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d, et, d == et.date()


def grade(sets: dict | None) -> tuple[str, str]:
    """Etiqueta descriptiva de la historia de un setup en los tres períodos del proyecto. No predice nada."""
    rows = [(sets or {}).get(k) for k in SETS]
    if any(r is None for r in rows) or min(r["n"] for r in rows) < GRADE_MIN_N:
        return "pocas operaciones", f"menos de {GRADE_MIN_N} operaciones en algún período"
    pfs = [r["pf"] or 0.0 for r in rows]
    txt = "PF " + " / ".join(f"{p:.2f}".replace(".", ",") for p in pfs)
    if min(pfs) >= GRADE_FIRM_PF:
        return "firme", txt
    if min(pfs) > 1.0:
        return "positiva", txt
    return "floja", txt


def covered(beats: list[int], a: int, b: int, now: int, gap: int = GAP_MS) -> bool:
    """¿La estrategia estuvo escribiendo durante toda la ventana [a, b] (ms UTC)? `beats` son las horas de sus fotos, ordenadas.

    Hace falta una foto poco antes del comienzo y ningún hueco mayor a `gap` hasta el final (o hasta ahora, si la ventana no terminó)."""
    b = min(b, now)
    i = bisect_right(beats, a)
    if i == 0 or a - beats[i - 1] > gap:
        return False
    t = beats[i - 1]
    for x in beats[i:]:
        if x > b:
            break
        if x - t > gap:
            return False
        t = x
    return b - t <= gap


def _account(store: Store, account: str, accounts: list[dict]) -> dict | None:
    if account:
        return next((a for a in accounts if a["account"] == account), None)
    live = [a for a in accounts if not a.get("inactive")]
    return (live or accounts or [None])[0]


def build(store: Store, account: str = "", now: int | None = None, accounts: list[dict] | None = None, paused: bool | None = None) -> dict:
    """El plan de la próxima sesión para una cuenta (la más reciente si no se indica)."""
    now = now or now_ms()
    if accounts is None:
        from .overview import build_overview
        ov = build_overview(store, now)
        accounts, paused = ov["accounts"], ov["live"]["paused"]
    ref = _REF
    day, et, started = trading_day(now)
    iso = day.isoformat()
    cal = PLAN.get("calendar") or {}
    fomc, cpi = iso in set(cal.get("fomc") or []), iso in set(cal.get("cpi") or [])
    news = sorted(t[11:] for t in (cal.get("news") or []) if t.startswith(iso))
    cal_to = max((cal.get("fomc") or [""])[-1][:10], (cal.get("cpi") or [""])[-1][:10])
    a = _account(store, account, accounts)
    profile = (a or {}).get("profile") or "Ultra"
    contracts = int((a or {}).get("contracts") or 1)
    # tamaño que la estrategia usa AHORA en una entrada normal (regla de la fase, escalera): viene en la telemetría; si no, el parámetro Contracts
    base = int((a or {}).get("qty") or contracts)
    scale = M.scale_of((a or {}).get("instrument"))
    off = set(PROFILE_OFF.get(profile, ()))
    today = [t for t in M.trades_of(store, a["account"] if a else None) if t["day"] == iso] if started else []
    done: dict[str, dict] = {}
    for t in today:
        d = done.setdefault(t["sig"], {"n": 0, "pnl": 0.0})
        d["n"] += 1
        d["pnl"] = round(d["pnl"] + t["pnl"], 2)
    now_min = et.hour * 60 + et.minute
    age = (a or {}).get("age_s")
    blind = a is None or age is None or age > STALE_S       # sin telemetría reciente no se sabe si un setup tuvo señal
    # fotos de la estrategia desde la apertura de la sesión (18:00 del día anterior): dicen en qué tramos estuvo corriendo
    beats: list[int] = []
    if a is not None and started:
        day0 = utc_ms_from_et((day - timedelta(days=1)).isoformat() + " 18:00:00")
        beats = [r["ts"] for r in store.q("SELECT ts FROM state WHERE account=? AND ts>=? AND ts<=? ORDER BY ts", (a["account"], day0, now))]
    # Qué hizo hoy cada setup según sus propios eventos (solo con telemetría: el log de texto no trae el cierre de cada operación):
    #   abierta = le queda cantidad real abierta (entradas reales menos salidas y cierres) y desde su última entrada ninguna foto mostró todo plano;
    #   entró   = entrada real cuyo cierre no quedó anotado como operación (después hubo una foto con todo plano, o su salida pasó hace más de un
    #             minuto sin el cierre);
    #   virtual = lo único suyo de hoy son entradas o cierres virtuales (no llegaron a la cuenta).
    # Se mira por setup y por cantidad (r4): una entrada virtual posterior no tapa una real sin cierre, una salida parcial no lo da por cerrado,
    # y la salida propia de un setup lo cierra aunque OTRO módulo siga con posición.
    opened: set[str] = set()
    entered: set[str] = set()
    virtual: set[str] = set()
    if a is not None and started and a.get("state_ts"):
        open_q: dict[str, int] = {}
        pend: dict[str, int] = {}                           # salidas todavía sin su línea de operación (la operación se escribe después)
        old_p: dict[str, int] = {}                          # salidas de una vuelta anterior cuya operación todavía no llegó (r5: reentrada antes del cierre)
        fill_ts: dict[str, int] = {}
        exit_ts: dict[str, int] = {}
        trade_ts: dict[str, int] = {}
        for e in store.q("SELECT ts, ev, message FROM events WHERE account=? AND ts>=? AND ts<=? AND src LIKE 't:%' AND ev IN ('fill','exit','trade','virtual') "
                         "ORDER BY ts, CASE ev WHEN 'trade' THEN 1 ELSE 0 END, id", (a["account"], day0, now)):   # en el mismo segundo, la salida antes que su operación (r5)
            msg = e["message"] or ""
            sig = msg.split(" ", 1)[0]
            m = QTY_RE.search(msg)
            q = int(m.group(1) or m.group(2)) if m else 1
            if e["ev"] == "virtual":
                virtual.add(sig)
            elif e["ev"] == "fill":
                open_q[sig] = open_q.get(sig, 0) + q
                old_p[sig] = old_p.get(sig, 0) + pend.pop(sig, 0)   # r5: antes se tiraban y la operación de la vuelta anterior restaba la nueva
                fill_ts[sig] = e["ts"]
            elif e["ev"] == "exit" and open_q.get(sig, 0) > 0:
                k = min(q, open_q[sig])
                open_q[sig] -= k
                pend[sig] = pend.get(sig, 0) + k
                exit_ts[sig] = e["ts"]
            elif e["ev"] == "trade":
                k0 = min(q, old_p.get(sig, 0))                  # el cierre de una salida ya restada no se resta dos veces: primero la vuelta anterior,
                old_p[sig] = old_p.get(sig, 0) - k0             # después la actual y lo que quede, de lo abierto
                k = min(q - k0, pend.get(sig, 0))
                pend[sig] = pend.get(sig, 0) - k
                open_q[sig] = max(0, open_q.get(sig, 0) - (q - k0 - k))
                trade_ts[sig] = e["ts"]
        flat = store.q("SELECT MAX(ts) AS ts FROM state WHERE account=? AND ts>=? AND ts<=? AND COALESCE(pos,0)=0 AND COALESCE(spos,0)=0",
                       (a["account"], day0, now))[0]["ts"] or 0
        for sig, ts in fill_ts.items():                     # con una entrada real, lo virtual del mismo setup no decide (el estado real va primero)
            flat_after = flat > ts + 1000                   # una foto del mismo segundo de la entrada todavía puede decir plano: cuenta recién la posterior
            if open_q.get(sig, 0) > 0:
                (entered if flat_after else opened).add(sig)
            elif trade_ts.get(sig, 0) < ts:                 # salió (o quedó todo plano) y la operación no se anotó
                if flat_after or now - exit_ts.get(sig, now) > 60_000:
                    entered.add(sig)
                else:
                    opened.add(sig)                         # la salida acaba de pasar: la línea de la operación llega enseguida
    rows = []
    setups = PLAN.get("setups") or {}
    # r5: la operación que abre una salida sobrellenada lleva el nombre de la salida («Stop loss», «StopX»): no es un setup fuera del plan
    overfilled = sorted(k for k in done if k not in setups and EXIT_NAME_RE.match(k))
    unexpected = sorted({k for k in (*done, *opened, *entered) if k not in setups and k not in overfilled})
    for sig, w in setups.items():
        rule, src = SETUPS.get(sig, ("", ""))
        sets = (ref.get("modules") or {}).get(sig) or {}
        g, why = grade(sets)
        real = sets.get("REAL") or sets.get("C24") or {}
        lots = float(w.get("lots") or 1.0)
        qty = lots * base
        hw = (a or {}).get(HW_QTY.get(sig, ""))
        if hw:                                              # MOM1030 y CPI09: el tamaño exacto que informa la estrategia
            qty = float(hw)
        gated = hw == 0 and hw is not None                  # la estrategia informa 0: hoy ese módulo está apagado (marcha segura de la cuenta)
        if gated:
            qty = 0.0                                       # apagado no arriesga nada: ni tamaño ni pérdida típica
        unit = qty * scale
        if sig in opened or sig in done or sig in entered:  # lo que pasó manda: si operó algo que el plan no esperaba, se ve
            status = "abierta" if sig in opened else ("entró" if sig in entered else "operó")      # una entrada sin cierre se ve aunque antes haya operado
            if (sig in off or fomc or (sig == "CPI09" and not cpi)) and sig not in unexpected:
                unexpected.append(sig)
        elif sig in virtual:
            status = "virtual"
        elif sig in off:
            status = "apagado"
        elif fomc:
            status = "no opera"
        elif sig == "CPI09" and not cpi:
            status = "no aplica"
        elif gated:
            status = "apagado hoy"
        elif not started or now_min < _minutes(w["from"]):
            status = "pendiente"
        elif now_min <= _minutes(w["to"]) + 1:
            status = "en ventana"
        elif a is None or not a.get("state_ts"):
            status = "sin datos"                            # cuenta sin telemetría: no se afirma nada
        elif not covered(beats, utc_ms_from_et(f"{iso} {w['from']}:00"), utc_ms_from_et(f"{iso} {w['to']}:00"), now):
            status = "no corría"                            # la estrategia no escribió durante esa ventana: no pudo operar ese setup
        else:
            status = "sin señal"                            # la estrategia escribió durante toda la ventana y no entró: vale aunque ahora esté callada
        rows.append({"sig": sig, "session": session_of(w["mid"]), "from": w["from"], "to": w["to"], "mid": w["mid"], "hold_min": w.get("hold_min"),
                     "long": w.get("long"), "day_freq": 1.0 if sig == "CPI09" and cpi else (0.0 if sig == "CPI09" else w.get("day_freq")),
                     "rule": rule, "source": src, "grade": g, "grade_why": why, "status": status, "done": done.get(sig),
                     "sets": {k: ({"n": s["n"], "wr": s["wr"], "pf": s["pf"], "avg": s["avg"]} if s else None) for k, s in ((k, sets.get(k)) for k in SETS)},
                     "lots": lots, "qty": round(qty, 2),
                     "typ_loss": round(real["avg_loss"] * unit, 0) + 0.0 if real.get("avg_loss") is not None else None,      # + 0.0: nunca "-0"
                     "typ_win": round(real["avg_win"] * unit, 0) + 0.0 if real.get("avg_win") is not None else None})
    rows.sort(key=lambda r: (_minutes(r["mid"]), r["sig"]))
    armed = [r for r in rows if r["status"] in ("pendiente", "en ventana", "abierta", "operó", "entró", "virtual", "sin señal", "sin datos")]
    dly = (PLAN.get("daily") or {}).get("REAL") or {}
    k = base * scale
    expect = None
    if dly and not fomc:
        expect = {"full": round(dly["avg"] * k, 0), "haircut": round(dly["avg"] * (1 - HAIRCUT) * k, 0), "zero": 0.0, "p10": round(dly["p10"] * k, 0), "p90": round(dly["p90"] * k, 0),
                  "worst": round(dly["worst"] * k, 0), "win_days": dly["win_days"], "trades": dly["trades"], "days": dly["days"]}
    flags = []
    if a is not None and started and market_open(now) and blind:
        flags.append({"level": "warn", "title": "Sin señal reciente de la estrategia",
                      "detail": ("La última foto es de hace " + (f"{int(age // 60)} min" if age is not None else "más de un día") if a.get("state_ts") else "Esta cuenta no tiene telemetría")
                                + ": el panel no sabe qué pasó desde entonces. Los setups cuya ventana quedó sin cubrir figuran como «no corría»."})
    if any(r["status"] == "no corría" for r in rows):
        flags.append({"level": "info", "title": "La estrategia no estuvo corriendo en parte de la sesión",
                      "detail": "Setups cuya ventana pasó sin telemetría: " + ", ".join(r["sig"] for r in rows if r["status"] == "no corría")
                                + ". No es que no hubo señal: la estrategia no estaba activa (o no escribía) a esa hora."})
    if any(r["status"] == "entró" for r in rows):
        flags.append({"level": "warn", "title": "Entradas de hoy sin cierre anotado: " + ", ".join(r["sig"] for r in rows if r["status"] == "entró"),
                      "detail": "La telemetría trae la entrada y después la cuenta figura plana o pasó más de un minuto desde la salida, pero falta el evento de cierre con su resultado. "
                                "El resultado de hoy que muestra el panel puede no incluirla: miralo en NinjaTrader (pestaña Trades)."})
    if any(r["status"] == "virtual" for r in rows):
        flags.append({"level": "info", "title": "Entradas virtuales de hoy: " + ", ".join(r["sig"] for r in rows if r["status"] == "virtual"),
                      "detail": "La estrategia las tomó mientras esperaba quedar plana después de activarla: no llegaron a la cuenta y no cuentan."})
    if any(r["status"] == "apagado hoy" for r in rows):
        flags.append({"level": "info", "title": "Módulos que la estrategia tiene apagados hoy: " + ", ".join(r["sig"] for r in rows if r["status"] == "apagado hoy"),
                      "detail": "La estrategia informa tamaño 0 para esos módulos: los apagó la marcha segura de la cuenta (colchón bajo) o el apagado automático tras una mala racha. Vuelven solos cuando esa condición se levanta."})
    if base != contracts:
        flags.append({"level": "info", "title": f"Tamaño actual: {base} por entrada",
                      "detail": f"El parámetro Contracts es {contracts}, pero la regla de tamaño de la fase (final de la evaluación, escalera de la fondeada o tamaño adaptativo) "
                                f"hace que hoy una entrada normal sea de {base}. El plan usa ese tamaño."})
    if fomc:
        flags.append({"level": "warn", "title": "Día de FOMC", "detail": "NQMaster no opera los días de decisión de la Fed mientras «No operar los días de FOMC» esté encendido (viene encendido). "
                                                                         "El panel no ve ese interruptor: si lo apagaste, lo que opere aparece como fuera del plan."})
    if cpi:
        flags.append({"level": "info", "title": "Día de CPI", "detail": "Queda armado CPI09 a las 09:30. El dato sale a las 08:30."})
    if news:
        flags.append({"level": "info", "title": "Noticias con hora: " + ", ".join(news),
                      "detail": "Con el bloqueo de noticias activo (MFFU fondeada) NQMaster no tiene posiciones ni órdenes 2 minutos alrededor."})
    if unexpected:
        flags.append({"level": "warn", "title": "Operaciones fuera del plan: " + ", ".join(sorted(unexpected)),
                      "detail": "Operaron setups que el plan daba por apagados, sin referencia o en un día sin operación. Si cambiaste a mano los interruptores de la estrategia "
                                "es esperado; si no, revisá su configuración en NinjaTrader."})
    if overfilled:
        flags.append({"level": "warn", "title": "Operación abierta por una salida sobrellenada: " + ", ".join(overfilled),
                      "detail": "Una salida se ejecutó por más contratos que la posición y abrió una del otro lado. La estrategia avisa nqm_overfill y la aplana; "
                                "su resultado ya está en el del día. Si se repite, revisá en NinjaTrader que no haya dos instancias en la misma cuenta."})
    if paused:
        flags.append({"level": "warn", "title": "En pausa", "detail": "Existe el archivo de pausa: NQMaster no abre operaciones nuevas hasta que lo saques."})
    if a and (a.get("status") or "ok") not in ("ok", ""):
        flags.append({"level": "info", "title": "Estado de la estrategia", "detail": str(a.get("status"))})
    if iso > cal_to:
        flags.append({"level": "warn", "title": "Calendario vencido", "detail": f"Las fechas de FOMC y CPI de NQMaster.cs llegan hasta {cal_to}."})
    if profile in PROFILE_NOTE:
        flags.append({"level": "info", "title": f"Perfil {profile}", "detail": PROFILE_NOTE[profile]})
    return {"date": iso, "weekday": DOW[day.weekday()], "started": started, "now_et": et.strftime("%Y-%m-%d %H:%M"), "fomc": fomc, "cpi": cpi, "news": news, "paused": bool(paused),
            "account": a["account"] if a else None, "profile": profile, "mode": (a or {}).get("mode"), "contracts": contracts, "size": base, "instrument": (a or {}).get("instrument"),
            "sim": bool((a or {}).get("sim")), "rows": rows, "armed": len(armed), "unexpected": sorted(unexpected), "traded": {"n": len(today), "pnl": round(sum(t["pnl"] for t in today), 2)},
            "expect": expect, "flags": flags, "generated": PLAN.get("generated"), "source": PLAN.get("source"), "note": PLAN.get("note"),
            "grade_rule": f"Firme = PF de {str(GRADE_FIRM_PF).replace('.', ',')} o más en los tres períodos (NQ 2020-23, NQ 2024-26 y MNQ real 2024-26). Positiva = PF mayor a 1 en los tres. "
                          f"Floja = PF de 1 o menos en alguno. Con menos de {GRADE_MIN_N} operaciones en algún período no se califica."}


def brief(plan: dict) -> dict:
    """Versión compacta para el supervisor."""
    return {"fecha": plan["date"], "dia": plan["weekday"], "sesion_en_curso": plan["started"], "hora_ny": plan["now_et"], "fomc": plan["fomc"], "cpi": plan["cpi"],
            "noticias_ny": plan["news"], "cuenta": plan["account"], "perfil": plan["profile"], "contratos": plan["contracts"], "tamano_por_entrada": plan["size"],
            "operado_hoy": plan["traded"], "fuera_del_plan": plan["unexpected"], "esperado_dia_usd": plan["expect"] and {"edge_completo": plan["expect"]["full"], "edge_menos_35": plan["expect"]["haircut"], "edge_cero": 0,
                                                                                 "dia_p10": plan["expect"]["p10"], "dia_p90": plan["expect"]["p90"]},
            "setups": [{"sig": r["sig"], "ventana_ny": r["from"] if r["from"] == r["to"] else f"{r['from']}-{r['to']}", "estado": r["status"], "historia": r["grade"],
                        "frecuencia_dias": r["day_freq"], "contratos": r["qty"], "wr_real": (r["sets"].get("REAL") or {}).get("wr"), "pf_real": (r["sets"].get("REAL") or {}).get("pf"),
                        "perdida_tipica_usd": r["typ_loss"], "hoy": r["done"]} for r in plan["rows"] if r["status"] != "apagado"]}

