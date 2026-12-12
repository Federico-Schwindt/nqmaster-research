"""Guardia: avisos calculados con reglas fijas sobre lo que el panel ve. No usa IA y no toca nada: solo avisa."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .store import Store, now_ms


def _usd(v: float, nd: int = 0) -> str:
    """Dólares como los escribe el panel: $1.234, −$650 y −$12,3."""
    return ("−" if v < 0 else "") + "$" + f"{abs(v):,.{nd}f}".replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def et_from_utc(utc: datetime) -> datetime:
    """Hora de Nueva York con la regla de horario de verano de EE. UU. (misma que UsEtFromUtc de NQMaster.cs); sin base de zonas."""
    utc = utc.astimezone(timezone.utc).replace(tzinfo=None)
    y = utc.year
    mar = datetime(y, 3, 1)
    dst_start = mar + timedelta(days=(6 - mar.weekday()) % 7 + 7, hours=7)       # 2.º domingo de marzo, 07:00 UTC
    nov = datetime(y, 11, 1)
    dst_end = nov + timedelta(days=(6 - nov.weekday()) % 7, hours=6)             # 1.er domingo de noviembre, 06:00 UTC
    return utc + timedelta(hours=-4 if dst_start <= utc < dst_end else -5)


def utc_ms_from_et(et: str) -> int:
    """'YYYY-MM-DD HH:MM:SS' en hora de Nueva York -> ms UTC (inversa de et_from_utc)."""
    dt = datetime.strptime(et[:19], "%Y-%m-%d %H:%M:%S")
    for off in (4, 5):
        utc = dt + timedelta(hours=off)
        if et_from_utc(utc.replace(tzinfo=timezone.utc)) == dt:
            return int(utc.replace(tzinfo=timezone.utc).timestamp() * 1000)
    return int((dt + timedelta(hours=5)).replace(tzinfo=timezone.utc).timestamp() * 1000)      # la hora que no existe al adelantar el reloj


def market_open(now: int | None = None) -> bool:
    """Futuros de índices del CME: domingo 18:00 ET a viernes 17:00 ET, con corte diario de 17:00 a 18:00. No conoce feriados."""
    et = et_from_utc(datetime.fromtimestamp((now or now_ms()) / 1000, timezone.utc))
    wd, hm = et.weekday(), et.hour * 60 + et.minute                               # lunes = 0
    if wd == 5:
        return False
    if wd == 6:
        return hm >= 18 * 60
    if wd == 4:
        return hm < 17 * 60
    return not 17 * 60 <= hm < 18 * 60


def alerts(store: Store, live: dict, accounts: list[dict], mods: dict, ledger: dict, seat: dict | None, settings: dict, now: int | None = None) -> list[dict]:
    now = now or now_ms()
    out: list[dict] = []

    def add(level, code, title, detail, account=""):
        out.append({"level": level, "code": code, "title": title, "detail": detail, "account": account})

    if not live.get("nt_ok"):
        add("error", "carpeta", "No encuentro la carpeta de NinjaTrader", f"Busqué en {live.get('nt_dir')}. Corregila en Ajustes o con NQPANEL_NT_DIR.")
        return out
    if live.get("paused"):
        add("warn", "pausa", "Trading en pausa", "Existe el archivo de pausa: NQMaster no abre operaciones nuevas hasta que lo quites (botón Reanudar).")
    tele = [a for a in accounts if a.get("state_ts")]
    if not accounts:
        add("info", "sin_datos", "Todavía no hay datos de NQMaster",
            "Compilá el NQMaster.cs nuevo (F5), dejá encendida la telemetría (grupo 07. Panel) y activá la estrategia. También podés importar un CSV de operaciones en Bitácora.")
    elif not tele:
        add("info", "sin_telemetria", "Solo hay logs de texto o CSV",
            "Sin la telemetría no hay saldo, colchón ni P&L por operación en vivo. Compilá el NQMaster.cs nuevo y dejá encendida la telemetría.")
    stale = float(settings.get("stale_minutes", 15)) * 60
    open_now = market_open(now)
    for a in accounts:
        acct = a["account"]
        if a.get("inactive"):
            continue
        if a.get("state_ts") and open_now and a["age_s"] > stale:
            add("error" if a.get("pos") else "warn", "sin_senal", f"{acct}: sin señal hace {int(a['age_s'] // 60)} min",
                "El mercado está abierto y la estrategia no escribe. Revisá que NinjaTrader esté conectado y la estrategia activa"
                + (" — hay una posición abierta." if a.get("pos") else "."), acct)
        cf = a.get("cushion_frac")
        if cf is not None and a.get("mode") in ("Eval", "Funded"):
            if a.get("cushion", 1) <= 0:
                add("error", "limite", f"{acct}: saldo en el límite de pérdida", "El saldo llegó al límite del drawdown: verificá la cuenta en la firma.", acct)
            elif cf < 0.10:
                add("error", "colchon", f"{acct}: queda {cf * 100:.0f} % del drawdown", f"Colchón de {_usd(a['cushion'])} sobre {_usd(a.get('dd') or 0)}.", acct)
            elif cf < 0.25:
                add("warn", "colchon", f"{acct}: queda {cf * 100:.0f} % del drawdown", f"Colchón de {_usd(a['cushion'])} sobre {_usd(a.get('dd') or 0)}.", acct)
        if a.get("day_pnl") is not None and a.get("dd") and a["day_pnl"] <= -0.4 * a["dd"]:
            add("warn", "dia", f"{acct}: día de {_usd(a['day_pnl'])}", "Pérdida del día mayor al 40 % del drawdown de la cuenta.", acct)
        g = a.get("goal")
        if g and g["frac"] >= 1.0:
            if a.get("mode") == "Funded":
                add("info", "retiro", f"{acct}: retiro disponible", f"Ganancia de {_usd(g['done'])} ≥ {_usd(g['at'])}. Pedilo en la firma según la regla del panel de NinjaTrader (línea Retiro).", acct)
            else:
                add("info", "objetivo", f"{acct}: objetivo de la evaluación alcanzado", "Verificá en la firma que la eval quedó aprobada y pasá la estrategia a Fondeada.", acct)
        e = a.get("edge_file")
        if e and e.get("alarm"):
            add("error", "borde", f"{acct}: alarma del monitor de borde", f"El monitor de NQMaster marca rendimiento por debajo del backtest desde {e.get('start') or '—'}"
                + (f"; módulos apagados: {', '.join(e['modules_off'])}" if e.get("modules_off") else "") + ". Seguí el RUNBOOK antes de seguir operando.", acct)
    t = (mods or {}).get("total")
    if t and t["status"] == "muy por debajo":
        add("error", "seguimiento", "Lo operado está muy por debajo de la investigación", f"{_usd(t['actual'])} contra {_usd(t['expected'])} esperados en {t['n']} operaciones (z = {t['z']}).")
    elif t and t["status"] == "por debajo":
        add("warn", "seguimiento", "Lo operado está por debajo de la investigación", f"{_usd(t['actual'])} contra {_usd(t['expected'])} esperados en {t['n']} operaciones (z = {t['z']}).")
    for r in (mods or {}).get("rows", []):
        if r.get("status") == "muy por debajo":
            add("warn", "modulo", f"Módulo {r['sig']} muy por debajo de su referencia",
                f"{_usd(r['avg'], 1)} por operación contra {_usd(r['ref_avg'], 1)} en {r['n']} operaciones (z = {r['z']}).")
    if seat and ledger and ledger.get("rows") is not None:
        fee = float(seat.get("fee") or 0)
        if fee and ledger["cash"] < fee:
            add("warn", "caja", "La caja no alcanza para otra eval", f"Quedan {_usd(ledger['cash'])} y la eval de {seat.get('plaza')} cuesta {_usd(fee)}.")
    n_warn = store.q("SELECT COUNT(*) AS n FROM events WHERE level IN ('warn','error') AND ev IN ('warn','log') AND ts>=?", (now - 86_400_000,))[0]["n"]
    if n_warn:
        add("warn" if n_warn < 10 else "error", "avisos", f"{n_warn} avisos de NQMaster en las últimas 24 h", "Están en Bitácora, filtrando por avisos.")
    order = {"error": 0, "warn": 1, "info": 2}
    out.sort(key=lambda x: order.get(x["level"], 3))
    return out
