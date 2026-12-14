"""Guardia: avisos calculados con reglas fijas sobre lo que el panel ve. No usa IA y no toca nada: solo avisa."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from .settings import DEFAULTS, pause_name_error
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


def open_for_s(now: int | None = None) -> float | None:
    """Segundos desde que abrió la sesión en curso (18:00 de Nueva York), o None con el mercado cerrado."""
    now = now or now_ms()
    if not market_open(now):
        return None
    et = et_from_utc(datetime.fromtimestamp(now / 1000, timezone.utc))
    start = et.replace(hour=18, minute=0, second=0, microsecond=0)
    if et < start:
        start -= timedelta(days=1)
    return (et - start).total_seconds()


PAUSE_ACK_S = 150            # la estrategia mira el archivo de pausa en cada barra de un minuto: pasado esto ya tendría que haberlo dicho


def pause_ack(live: dict, accounts: list[dict], stale_s: float, now: int) -> dict:
    """Quién confirmó la pausa: cuentas cuya última foto (posterior al archivo) dice en pausa, las que dicen que no, y las que no dijeron nada."""
    out = {"yes": [], "no": [], "unknown": [], "foreign": []}
    since = live.get("pause_since") or 0
    for a in accounts:
        if a.get("inactive") or not a.get("state_ts"):
            continue
        fresh = a["age_s"] is not None and a["age_s"] <= stale_s
        if live.get("paused"):
            if a.get("paused") and fresh:
                out["yes"].append(a["account"])
            elif fresh and a["state_ts"] >= since + PAUSE_ACK_S * 1000:
                out["no"].append(a["account"])
            else:
                out["unknown"].append(a["account"])
        elif a.get("paused") and fresh and a["state_ts"] >= (live.get("pause_seen") or 0) + PAUSE_ACK_S * 1000:
            # la estrategia ve un archivo de pausa que el panel no ve. Solo cuenta una foto posterior al momento en que el panel dejó de ver
            # el suyo (más el tiempo que la estrategia tarda en mirar): recién reanudado, la última foto todavía dice "en pausa" y no es ajena
            out["foreign"].append(a["account"])
    return out


def ingest_stuck(h: dict | None, wall: int | None = None) -> str:
    """Por qué el hilo que lee NinjaTrader no está al día, o "" si lo está (o si no corre a propósito). Usa el reloj real: mide un hilo vivo."""
    if not h or not h.get("on"):
        return ""
    wall = wall or now_ms()
    every = float(h.get("every_s") or 3.0)
    last_try, last_ok = int(h.get("last_try") or 0), int(h.get("last_ok") or 0)
    idle = (wall - (last_try or int(h.get("started") or wall))) / 1000
    if idle > max(120.0, 10 * every):         # ninguna pasada en dos minutos: el hilo está colgado (base o disco que no responden) o terminó
        return f"La última lectura empezó hace {_age(idle)} y no hubo otra."
    bad = (wall - (last_ok or int(h.get("started") or wall))) / 1000
    if int(h.get("streak") or 0) >= 2 and bad > max(30.0, 5 * every):      # varias pasadas seguidas sin poder guardar
        return f"Hace {_age(bad)} que ninguna lectura termina bien ({str(h.get('error') or 'sin detalle')[:160]})."
    return ""


def _age(s: float) -> str:
    return f"{int(s)} s" if s < 120 else f"{int(s // 60)} min"


def alerts(store: Store, live: dict, accounts: list[dict], mods: dict, ledger: dict, seat: dict | None, settings: dict, now: int | None = None) -> list[dict]:
    now = now or now_ms()
    out: list[dict] = []

    def add(level, code, title, detail, account=""):
        out.append({"level": level, "code": code, "title": title, "detail": detail, "account": account})

    if not live.get("nt_ok"):
        add("error", "carpeta", "No encuentro la carpeta de NinjaTrader", f"Busqué en {live.get('nt_dir')}. Corregila en Ajustes o con NQPANEL_NT_DIR.")
        return out
    stale = float(settings.get("stale_minutes", 15)) * 60
    saved = store.get("pause_file")
    if saved is not None and pause_name_error(saved):
        add("warn", "archivo_pausa", "El nombre guardado del archivo de pausa no sirve",
            f"«{str(saved)[:60]}» no es un nombre válido: el panel usa {DEFAULTS['pause_file']}. Si en NQMaster cambiaste el parámetro PauseFile, "
            "poné en Ajustes el mismo nombre (terminado en .txt); si no, la estrategia no va a ver la pausa del panel.")
    ack = pause_ack(live, accounts, stale, now)
    if live.get("paused"):
        add("warn", "pausa", "Trading en pausa", "Existe el archivo de pausa: NQMaster no abre operaciones nuevas hasta que lo quites (botón Reanudar)."
            + (f" Confirmado por la estrategia en: {', '.join(ack['yes'])}." if ack["yes"] else "")
            + (f" Sin confirmar todavía en: {', '.join(ack['unknown'])}." if ack["unknown"] else ""))
        for acct in ack["no"]:
            add("error", "pausa_no_tomada", f"{acct}: la estrategia NO está en pausa",
                "El archivo de pausa existe pero la estrategia sigue diciendo que opera. Revisá que el parámetro PauseFile de NQMaster tenga el mismo nombre "
                f"que el ajuste del panel ({live.get('pause_file')}) y que sea una ruta relativa a la carpeta de NinjaTrader.", acct)
    for acct in ack["foreign"]:
        add("warn", "pausa_ajena", f"{acct}: en pausa por un archivo que el panel no ve",
            "La estrategia dice que está en pausa pero el archivo de pausa del panel no existe: su parámetro PauseFile apunta a otro archivo. "
            "El botón Reanudar del panel no la va a destrabar.", acct)
    tele = [a for a in accounts if a.get("state_ts")]
    if not accounts:
        add("info", "sin_datos", "Todavía no hay datos de NQMaster",
            "Compilá el NQMaster.cs nuevo (F5), dejá encendida la telemetría (grupo 07. Panel) y activá la estrategia. También podés importar un CSV de operaciones en Bitácora.")
    elif not tele:
        add("info", "sin_telemetria", "Solo hay logs de texto o CSV",
            "Sin la telemetría no hay saldo, colchón ni P&L por operación en vivo. Compilá el NQMaster.cs nuevo y dejá encendida la telemetría.")
    opened = open_for_s(now)                 # None = mercado cerrado
    for a in accounts:
        acct = a["account"]
        if a.get("inactive"):
            continue
        held = bool(a.get("pos"))                    # posición de la cuenta (con telemetría vieja, la de la estrategia: es lo que hay)
        virtual = not held and bool(a.get("spos"))   # la cuenta está plana y la estrategia sigue una posición propia (virtual)
        # el silencio se cuenta desde la reapertura de las 18:00: el corte diario y el fin de semana no son una falla
        quiet = min(a["age_s"], opened) if a.get("state_ts") and opened is not None else None
        if quiet is not None and quiet > stale:
            add("error" if held else "warn", "sin_senal", f"{acct}: sin señal hace {int(quiet // 60)} min",
                "El mercado está abierto y la estrategia no escribe. Revisá que NinjaTrader esté conectado y la estrategia activa"
                + (" — hay una posición abierta." if held else " — la cuenta estaba plana; la estrategia seguía una posición virtual." if virtual else "."), acct)
        elif a.get("open_stale") and opened is not None:
            add("warn", "abierto_viejo", f"{acct}: posición abierta con datos de hace {int(a['age_s'] // 60)} min",
                "Con una posición abierta la estrategia manda una foto por minuto. El colchón y el resultado del día que ves no incluyen lo que se movió desde entonces.", acct)
        sp = a.get("spos")
        # hacen falta dos fotos seguidas con la diferencia: la estrategia misma tolera una barra de desfase entre el fill y la cuenta
        if sp is not None and sp != (a.get("pos") or 0) and a.get("age_s") is not None and a["age_s"] <= stale and (a.get("pos_mismatch_n") or 0) >= 2:
            if not a.get("pos"):
                add("warn", "posicion", f"{acct}: la estrategia sigue una posición que no está en la cuenta",
                    f"La cuenta está plana y la estrategia cree tener {sp:+d}. Pasa al activarla con una posición virtual del historial: hasta que esa posición "
                    "se cierre no manda órdenes. Si dura más de una sesión, revisá la pestaña Estrategias de NinjaTrader.", acct)
            else:
                add("error", "posicion", f"{acct}: la cuenta y la estrategia no coinciden",
                    f"La cuenta tiene {a['pos']:+d} y la estrategia cree tener {sp:+d}. Revisá posiciones y órdenes en NinjaTrader antes de seguir.", acct)
        cf = a.get("cushion_frac")
        if cf is not None and a.get("mode") in ("Eval", "Funded"):
            con = " (con lo abierto)" if a.get("un") else ""
            if a.get("cushion", 1) <= 0:
                add("error", "limite", f"{acct}: saldo en el límite de pérdida", f"El saldo{con} llegó al límite del drawdown: verificá la cuenta en la firma.", acct)
            elif cf < 0.10:
                add("error", "colchon", f"{acct}: queda {cf * 100:.0f} % del drawdown", f"Colchón de {_usd(a['cushion'])}{con} sobre {_usd(a.get('dd') or 0)}.", acct)
            elif cf < 0.25:
                add("warn", "colchon", f"{acct}: queda {cf * 100:.0f} % del drawdown", f"Colchón de {_usd(a['cushion'])}{con} sobre {_usd(a.get('dd') or 0)}.", acct)
        if a.get("day_pnl") is not None and a.get("dd") and a["day_pnl"] <= -0.4 * a["dd"]:
            add("warn", "dia", f"{acct}: día de {_usd(a['day_pnl'])}", "Pérdida del día (con lo abierto) mayor al 40 % del drawdown de la cuenta.", acct)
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
    hb = store.q("SELECT info FROM heartbeat WHERE component='ingest'")
    try:
        ing = json.loads(hb[0]["info"]) if hb and hb[0]["info"] else {}
    except ValueError:
        ing = {}
    stuck = ingest_stuck(getattr(store, "ingest_health", None))
    if stuck:
        add("error", "ingesta_parada", "El panel dejó de leer NinjaTrader",
            f"{stuck} Lo que muestra el panel puede estar viejo: mirá la cuenta en NinjaTrader. Cerrá otros programas que tengan abierta la base "
            "del panel, revisá el espacio en disco y, si sigue, cerrá y volvé a abrir el panel (no se pierde nada: relee los archivos).")
    elif ing.get("error") or ing.get("errors"):
        add("warn", "ingesta", "El panel no pudo guardar parte de la telemetría",
            f"Última falla: {ing.get('last_error') or ing.get('error')}. Lo que faltó se vuelve a leer solo en la próxima pasada; si el aviso no se va, "
            "revisá el espacio en disco y que ningún otro programa tenga abierta la base del panel.")
    if ing.get("skipped"):
        add("info", "copias", f"{ing['skipped']} archivo(s) de nqmaster_telemetry sin leer",
            "Su nombre no es <cuenta>_<fecha>.jsonl (suelen ser copias que deja Windows o OneDrive). No se leen para no contar dos veces las mismas operaciones; se pueden borrar.")
    n_warn = store.q("SELECT COUNT(*) AS n FROM events WHERE level IN ('warn','error') AND ev IN ('warn','log','trade') AND ts>=?", (now - 86_400_000,))[0]["n"]
    if n_warn:
        add("warn" if n_warn < 10 else "error", "avisos", f"{n_warn} avisos de NQMaster en las últimas 24 h", "Están en Bitácora, filtrando por avisos.")
    order = {"error": 0, "warn": 1, "info": 2}
    out.sort(key=lambda x: order.get(x["level"], 3))
    return out
