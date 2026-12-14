"""Verificador de la telemetría de una sesión. Solo lee: no toca la base del panel ni escribe nada en la carpeta de NinjaTrader.

    python -m nqpanel verificar [carpeta de NinjaTrader] [--cuenta NOMBRE] [--dias N]

Pensado para la primera sesión en Sim después de compilar con F5: dice, punto por punto, si lo que la estrategia escribió es lo que el panel
espera (claves, tipos, cadencia de las fotos, posición de la cuenta contra la de la estrategia, entradas con su cierre, saldo contra operaciones,
marca de lo virtual, hora de Nueva York, comisión, tamaños, pausa). Cada punto termina en PASA, FALLA, AVISO o S/D (sin datos para decidir).
Sale con 0 si no hay fallas, 1 si hay alguna y 2 si no encontró telemetría.
"""
from __future__ import annotations

import json
import math
import statistics
from datetime import datetime, timezone
from pathlib import Path

from .guard import et_from_utc, market_open, utc_ms_from_et
from .ingest import EXIT_NAME_RE, TELE_DIR, TELE_NAME_RE, parse_utc

# lo que la estrategia escribe en cada evento. tests/test_panel.py (clase Verify) lo compara con la fuente de la estrategia: si allá cambia una
# clave y acá no, falla el test y no la primera sesión.
KEYS = {
    "start": ("instrument", "profile", "contracts", "mode", "preset", "start", "dd", "target", "payout_at", "sim"),
    "state": ("eq", "un", "start", "thr", "peak", "day0", "best", "mode", "preset", "profile", "pos", "paused", "status", "target", "payout_at",
              "dd", "contracts", "sim", "spos", "qty", "q_mom1030", "q_cpi09"),
    "fill": ("sig", "dir", "qty", "px", "hist"),
    "exit": ("sig", "name", "qty", "px"),
    "trade": ("sig", "dir", "qty", "in_px", "out_px", "pnl", "comm", "in_et", "out_et", "exit", "hist"),
    "warn": ("id", "msg"),
    "log": ("msg",),
}
ENVELOPE = ("t", "ev", "acct", "bar")
NUMBERS = {"state": ("eq", "un", "start", "thr", "peak", "day0", "best", "target", "payout_at", "dd"), "start": ("start", "dd", "target", "payout_at"),
           "fill": ("px",), "exit": ("px",), "trade": ("in_px", "out_px", "pnl", "comm")}
INTS = {"state": ("pos", "spos", "contracts", "qty", "q_mom1030", "q_cpi09"), "start": ("contracts",), "fill": ("dir", "qty"), "exit": ("qty",),
        "trade": ("dir", "qty")}
BOOLS = {"state": ("paused", "sim"), "start": ("sim",), "fill": ("hist",), "trade": ("hist",)}
NEW_KEYS = {"hist", "spos", "qty", "q_mom1030", "q_cpi09"}       # agregadas en las revisiones del 12-dic: si faltan, el archivo compilado es anterior
GAP_FLAT_S, GAP_OPEN_S = 400, 150                                # la estrategia escribe al cierre de una barra de un minuto si pasaron 300 segundos (55 con posición): la foto siguiente puede llegar una barra tarde
CLOCK_S, ZONE_S = 180, 1500                                      # una operación se escribe en el minuto en que cierra; más de 25 minutos ya no es un reloj corrido, es la zona horaria
SETTLE_S = 90                                                    # el efectivo de una cuenta real tarda en reflejar un cierre: una foto tan cerca de un cierre no sirve de extremo
START_SLACK_S = 120                                              # margen entre el reloj de la PC y la hora de las ejecuciones al comparar una entrada con la activación
WARN_AT_START_S = 10                                             # la estrategia escribe el aviso de Start behavior justo antes del evento start de esa activación
BAL_TOL = 0.25                                                   # saldo contra operaciones: los dos salen de las mismas ejecuciones, al centavo. Con 1,0 una comisión de $1 sin descontar pasaba (r4)
TWO_INST = (" Si corrés dos instancias de NQMaster en la misma cuenta, este chequeo no sirve: la activación de una corta la de la otra en estos "
            "archivos. El runbook usa una sola instancia por cuenta.")
RESEARCH_COMM = 1.90                                             # comisión por contrato, ida y vuelta, de la investigación
PROP_ONLY = ("thr", "peak", "day0", "best")                      # sin modo prop la estrategia no los calcula: pueden venir vacíos
LABEL = {"ok": "PASA ", "fail": "FALLA", "warn": "AVISO", "nd": "S/D  "}


def _et(ms: int) -> str:
    return et_from_utc(datetime.fromtimestamp(ms / 1000, timezone.utc)).strftime("%d-%m %H:%M:%S")


def _usd(v: float) -> str:
    s = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−" if v < 0 else "+") + "$" + s


def _fin(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def read(nt: Path, account: str = "", days: int = 3) -> dict:
    """Lee los últimos `days` archivos de cada cuenta (0 = todos). No abre nada para escribir."""
    tele = nt / TELE_DIR
    out = {"dir": str(nt), "found": tele.is_dir(), "skipped": [], "accounts": {}}
    if not tele.is_dir():
        return out
    by_stem: dict[str, list[Path]] = {}
    for p in sorted(tele.glob("*.jsonl")):
        if not TELE_NAME_RE.match(p.name):
            out["skipped"].append(p.name)
            continue
        by_stem.setdefault(p.stem.rsplit("_", 1)[0], []).append(p)
    for stem, files in by_stem.items():
        files.sort(key=lambda p: p.stem.rsplit("_", 1)[1])
        for p in files[-days:] if days else files:
            raw = p.read_bytes()
            half = bool(raw) and not raw.endswith(b"\n")              # la última línea todavía se está escribiendo: no es un error
            lines = raw.split(b"\n")
            for n, b in enumerate(lines[:-1], 1):                    # lo que sigue al último salto de línea está vacío o a medio escribir
                text = b.decode("utf-8", "replace").strip()
                if not text:
                    continue
                why = None
                try:
                    o = json.loads(text)
                    if not isinstance(o, dict):
                        why = "no es un objeto"
                    elif not isinstance(o.get("ev"), str) or not isinstance(o.get("acct"), str):
                        why = "falta ev o acct"
                    else:
                        ts = parse_utc(o["t"])
                except (ValueError, KeyError, TypeError, RecursionError):
                    why = "no se pudo leer (JSON o fecha)"
                acct = (o.get("acct") if why is None else None) or stem
                if account and acct != account:
                    continue
                a = out["accounts"].setdefault(acct, {"files": [], "rows": [], "bad": [], "half": 0})
                if p.name not in a["files"]:
                    a["files"].append(p.name)
                if why:
                    a["bad"].append((p.name, n, why))
                else:
                    a["rows"].append((ts, o["ev"], o, p.name, n))
            if half:
                for a in out["accounts"].values():
                    if p.name in a["files"]:
                        a["half"] += 1
    for a in out["accounts"].values():
        a["rows"].sort(key=lambda r: r[0])                           # estable: a igual segundo vale el orden del archivo
    return out


def _sessions(rows: list) -> list[list]:
    """Parte las filas en tramos: cada evento start abre uno (la estrategia se activó de nuevo)."""
    out: list[list] = [[]]
    for r in rows:
        if r[1] == "start" and out[-1]:
            out.append([])
        out[-1].append(r)
    return [s for s in out if s]


def _num(v) -> str:
    """Un entero con signo; cualquier otra cosa tal como vino (un archivo dañado no puede tumbar al verificador: r4)."""
    return f"{v:+d}" if isinstance(v, int) and not isinstance(v, bool) else repr(v)


def _closed_between(a: int, b: int) -> bool:
    t = a + 60_000
    while t < b:
        if not market_open(t):
            return True
        t += 600_000
    return not market_open(max(a, b - 60_000))


def check_account(acct: str, a: dict) -> list[dict]:
    rows, out = a["rows"], []

    def add(level, title, detail=""):
        out.append({"level": level, "title": title, "detail": detail})

    # ---- 1. lectura
    n = len(rows) + len(a["bad"])
    if a["bad"]:
        f, ln, why = a["bad"][0]
        few = len(a["bad"]) <= max(1, n // 200)                         # una línea cortada por un cierre brusco de NinjaTrader no es un problema de la estrategia
        add("warn" if few else "fail", f"Líneas legibles: {len(rows)} de {n}", f"Primera ilegible: {f} línea {ln} ({why}). El panel las saltea"
            + (": suele ser una línea cortada cuando NinjaTrader se cerró de golpe." if few else "; son demasiadas para un corte: guardá el archivo y revisalo antes de seguir."))
    else:
        add("ok" if rows else "nd", f"Líneas legibles: {len(rows)} de {n}", "Hay una línea a medio escribir al final (normal con la estrategia activa)." if a["half"] else "")
    if not rows:
        return out
    by_ev: dict[str, list] = {}
    for r in rows:
        by_ev.setdefault(r[1], []).append(r)

    # ---- 2. claves
    missing: dict[tuple, int] = {}
    extra: dict[tuple, int] = {}
    unknown = sorted(set(by_ev) - set(KEYS))
    for ts, ev, o, _, _ in rows:
        for k in ENVELOPE:
            if k not in o:
                missing[("sobre", k)] = missing.get(("sobre", k), 0) + 1
        if ev in KEYS:
            for k in KEYS[ev]:
                if k not in o:
                    missing[(ev, k)] = missing.get((ev, k), 0) + 1
            for k in o:
                if k not in KEYS[ev] and k not in ENVELOPE:
                    extra[(ev, k)] = extra.get((ev, k), 0) + 1
    if missing:
        old = all(k in NEW_KEYS for _, k in missing)
        add("fail", "Claves de cada evento: faltan " + ", ".join(f"{ev}.{k} ({c})" for (ev, k), c in sorted(missing.items())),
            "Son las claves agregadas el 12-dic: el archivo compilado en NinjaTrader es anterior. Copiá el de la estrategia actual, F5 y reactivá."
            if old else "La estrategia escribe menos de lo que el panel espera: el archivo compilado y el panel no son de la misma versión.")
    else:
        add("ok", "Claves de cada evento: completas (" + ", ".join(f"{ev} {len(by_ev[ev])}" for ev in KEYS if ev in by_ev) + ")")
    if extra or unknown:
        add("warn", "La estrategia escribe cosas que este panel no conoce: "
            + ", ".join([f"{ev}.{k}" for ev, k in sorted(extra)] + [f"evento {e}" for e in unknown]),
            "No rompe nada (se ignoran), pero el panel es más viejo que la estrategia: actualizá la carpeta del repo.")

    # ---- 3. tipos
    bad_t: dict[str, int] = {}
    for ts, ev, o, _, _ in rows:
        for k in NUMBERS.get(ev, ()):
            if k in o and o[k] is None and k in PROP_ONLY and o.get("mode") == "Off":
                continue
            if k in o and not _fin(o[k]):
                bad_t[f"{ev}.{k}"] = bad_t.get(f"{ev}.{k}", 0) + 1
        for k in INTS.get(ev, ()):
            if k in o and not (isinstance(o[k], int) and not isinstance(o[k], bool)):
                bad_t[f"{ev}.{k}"] = bad_t.get(f"{ev}.{k}", 0) + 1
            elif k == "qty" and ev in ("fill", "exit", "trade") and k in o and o[k] <= 0:   # r5: una ejecución de 0 o menos contratos no existe
                bad_t[f"{ev}.{k}"] = bad_t.get(f"{ev}.{k}", 0) + 1
        for k in BOOLS.get(ev, ()):
            if k in o and not isinstance(o[k], bool):
                bad_t[f"{ev}.{k}"] = bad_t.get(f"{ev}.{k}", 0) + 1
    if bad_t:
        add("fail", "Tipos de los valores: " + ", ".join(f"{k} ({c})" for k, c in sorted(bad_t.items())),
            "Un número vacío (la estrategia escribe null cuando no pudo calcularlo) o un texto donde va un número. El panel lo guarda vacío y las cuentas de esa foto no salen.")
    else:
        add("ok", "Tipos de los valores: correctos")

    sessions = _sessions(rows)
    playback = acct.lower().startswith("playback")                   # en Playback las ejecuciones llevan la hora de la repetición y las líneas la del reloj: no se comparan
    sim = any(r[2].get("sim") is True for r in rows if r[1] in ("state", "start"))
    states = by_ev.get("state", [])
    trades = [r for r in by_ev.get("trade", []) if all(k in r[2] for k in ("sig", "qty", "pnl", "in_et", "out_et"))]
    real = [r for r in trades if r[2].get("hist") is not True]
    virt = [r for r in trades if r[2].get("hist") is True]

    # ---- 4. arranque
    starts = by_ev.get("start", [])
    if starts:
        o = starts[-1][2]
        add("ok", f"Arranque: {len(starts)} activación(es); la última {_et(starts[-1][0])} ET",
            f"{o.get('instrument')} · perfil {o.get('profile')} · {o.get('mode')} · preset {o.get('preset')} · {o.get('contracts')} contrato(s)"
            + (" · cuenta de simulación" if o.get("sim") else " · CUENTA REAL"))
    else:
        add("nd", "Arranque: no hay un evento start en estos archivos", "La estrategia ya estaba activa desde antes del primer archivo leído. Usá --dias 0 para leer todo.")

    # ---- 5. cadencia de las fotos
    if playback:
        add("nd", "Cadencia de las fotos: en Playback depende de la velocidad de la repetición, no se mide")
    elif len(states) >= 2:
        gaps = []
        for s in sessions:
            st = [r for r in s if r[1] == "state"]
            for p, q in zip(st, st[1:]):
                gap = (q[0] - p[0]) / 1000
                lim = GAP_OPEN_S if (p[2].get("pos") or p[2].get("spos")) else GAP_FLAT_S
                if gap > lim and not _closed_between(p[0], q[0]):
                    gaps.append((gap, p[0], bool(p[2].get("pos") or p[2].get("spos"))))
        if gaps:
            g = max(gaps)
            add("warn", f"Cadencia de las fotos: {len(gaps)} hueco(s) con el mercado abierto",
                f"El mayor: {int(g[0] // 60)} min {int(g[0] % 60)} s desde {_et(g[1])} ET" + (" con una posición abierta" if g[2] else "")
                + ". La estrategia escribe al menos cada 5 minutos (cada 55 segundos con posición): un hueco es NinjaTrader desconectado o sin barras.")
        else:
            add("ok", f"Cadencia de las fotos: {len(states)} fotos sin huecos con el mercado abierto")
    else:
        add("nd", "Cadencia de las fotos: menos de dos fotos de estado")

    # ---- 6. posición de la cuenta contra la de la estrategia
    with_spos = [r for r in states if isinstance(r[2].get("spos"), int) and not isinstance(r[2].get("spos"), bool)]
    if with_spos:
        runs, cur = [], []
        for r in with_spos:
            if r[2]["spos"] != (r[2].get("pos") or 0):
                cur.append(r)
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = []
        if len(cur) >= 2:
            runs.append(cur)
        hard = [c for c in runs if any(r[2].get("pos") for r in c)]
        soft = [c for c in runs if not any(r[2].get("pos") for r in c)]
        if hard:
            c = hard[0]
            add("fail", f"Posición de la cuenta y de la estrategia: distintas en {sum(len(x) for x in hard)} fotos seguidas",
                f"Desde {_et(c[0][0])} ET la cuenta tiene {_num(c[0][2].get('pos'))} y la estrategia {_num(c[0][2]['spos'])}. Una orden manual, otra estrategia en la "
                "misma cuenta o una posición que quedó de antes: revisalo en NinjaTrader antes de seguir.")
        elif soft:
            c = soft[0]
            add("warn", f"Posición virtual: la estrategia siguió una posición que no estaba en la cuenta ({sum(len(x) for x in soft)} fotos)",
                f"Desde {_et(c[0][0])} ET hasta {_et(c[-1][0])} ET. Es lo esperado si la activaste con una posición del historial abierta "
                "(Wait until flat): hasta que cierra no opera en la cuenta.")
        else:
            add("ok", f"Posición de la cuenta y de la estrategia: coinciden en las {len(with_spos)} fotos")
    else:
        add("nd", "Posición de la cuenta y de la estrategia: las fotos no traen spos")

    # ---- 7. entradas con su cierre
    fills = by_ev.get("fill", [])
    if fills or trades:
        open_q: dict[str, int] = {}
        last_hist: dict[str, object] = {}
        orphan, mixed, carried, overfill = [], [], [], []
        t_on = rows[0][0]
        for ts, ev, o, _, _ in rows:
            qty_ok = isinstance(o.get("qty"), int) and not isinstance(o.get("qty"), bool) and o["qty"] > 0      # qty <= 0 lo marca «Tipos» (r5)
            if ev == "start":
                # una activación nueva arranca sin nada propio abierto: lo que traiga del historial es virtual y su cierre sale hist:true. Sin
                # este reinicio, la receta de la guía (reactivar con la posición abierta) daba FALLA de marca mezclada (r4). Lo real que quedaba
                # abierto se anota: su cierre no va a figurar como operación real del panel (r5)
                carried += [(s, ts) for s, q in open_q.items() if q > 0 and last_hist.get(s) is False]
                open_q.clear(); last_hist.clear(); t_on = ts
            elif ev == "fill" and qty_ok:
                s = str(o.get("sig"))
                open_q[s] = open_q.get(s, 0) + o["qty"]
                last_hist[s] = o.get("hist")
            elif ev == "trade" and qty_ok:
                s = str(o.get("sig"))
                if EXIT_NAME_RE.match(s) and open_q.get(s, 0) == 0:
                    if o.get("hist") is not True:
                        overfill.append((s, ts))       # la abrió una salida sobrellenada: no es un cierre sin entrada (r5)
                    continue
                try:
                    before = playback or utc_ms_from_et(str(o.get("in_et"))) < t_on - START_SLACK_S * 1000
                except (ValueError, TypeError):
                    before = False
                if open_q.get(s, 0) < o["qty"]:
                    if not before and o.get("hist") is not True:
                        orphan.append((s, ts))
                    open_q[s] = 0
                else:
                    open_q[s] = open_q.get(s, 0) - o["qty"]
                    if s in last_hist and isinstance(last_hist[s], bool) and isinstance(o.get("hist"), bool) and last_hist[s] != o["hist"]:
                        mixed.append((s, ts))
        still = {s: q for s, q in open_q.items() if q}
        tail = (" · sin cerrar al final: " + ", ".join(f"{s} x{q}" for s, q in sorted(still.items()))) if still else ""
        if mixed:
            add("fail", f"Entradas y cierres: {len(mixed)} operación(es) con la entrada y el cierre marcados distinto (virtual / real)",
                f"La primera: {mixed[0][0]} cerrada {_et(mixed[0][1])} ET. La entrada y su cierre tienen que llevar la misma marca hist." + tail)
        elif orphan or carried or overfill:
            ws = []
            if orphan:
                ws.append((f"{len(orphan)} cierre(s) sin una entrada escrita antes", f"El primero: {orphan[0][0]} cerrada {_et(orphan[0][1])} ET."))
            if carried:
                ws.append((f"{len(carried)} entrada(s) real(es) seguían abiertas al reactivar la estrategia",
                           f"La primera: {carried[0][0]}, reactivada {_et(carried[0][1])} ET. La estrategia la sigue como virtual: si la cuenta la "
                           "cerró por fuera (stop del bróker o a mano), ese resultado real no figura como operación del panel. Miralo en "
                           "Executions de NinjaTrader."))
            if overfill:
                ws.append((f"{len(overfill)} operación(es) abierta(s) por una salida sobrellenada",
                           f"La primera: {overfill[0][0]} cerrada {_et(overfill[0][1])} ET. La estrategia avisa nqm_overfill y aplana; el resultado se cuenta."))
            add("warn", "Entradas y cierres: " + ws[0][0] + (f" (y {len(ws) - 1} aviso(s) más)" if len(ws) > 1 else ""),
                " ".join(f"{t}: {d}" if k else d for k, (t, d) in enumerate(ws)) + tail)
        else:
            add("ok", f"Entradas y cierres: {len(fills)} entrada(s), {len(trades)} operación(es) cerrada(s), todas con su entrada" + tail)
    else:
        add("nd", "Entradas y cierres: no hubo operaciones en estos archivos")

    # ---- 8. saldo contra operaciones
    seg = []
    closes = [r[0] for r in by_ev.get("trade", [])]
    settled = lambda ts: not any(ts - SETTLE_S * 1000 < c <= ts for c in closes)
    for s in sessions:
        flat = [r for r in s if r[1] == "state" and not r[2].get("pos") and not r[2].get("spos") and _fin(r[2].get("eq")) and settled(r[0])]
        if len(flat) < 2 or flat[0][2].get("start") != flat[-1][2].get("start") or flat[0][2].get("mode") != flat[-1][2].get("mode"):
            continue
        # en simulación la estrategia arma el saldo con todas sus operaciones, también las virtuales; en una cuenta real el efectivo solo se mueve con las reales
        tr = [r for r in s if r[1] == "trade" and (sim or r[2].get("hist") is not True) and flat[0][0] < r[0] <= flat[-1][0] and _fin(r[2].get("pnl"))]
        if tr:
            seg.append((flat[-1][2]["eq"] - flat[0][2]["eq"], sum(r[2]["pnl"] for r in tr), sum(r[2].get("comm") or 0 for r in tr if _fin(r[2].get("comm") or 0)), len(tr), flat[0][0]))
    if seg:
        d_eq, pnl, comm, k = sum(x[0] for x in seg), sum(x[1] for x in seg), sum(x[2] for x in seg), sum(x[3] for x in seg)
        tol = max(BAL_TOL, 0.02 * k)
        base = f"Entre fotos planas el saldo cambió {_usd(d_eq)} y las {k} operaciones {'de la estrategia' if sim else 'reales'} suman {_usd(pnl)}"
        if abs(d_eq - pnl) <= tol:
            add("ok", "Saldo contra operaciones: coinciden", base + (". En simulación la estrategia arma el saldo con sus propias operaciones: esto prueba que no se perdió "
                "ninguna, no la comisión. La prueba completa es en una cuenta real, donde el saldo es el efectivo de la cuenta." if sim else ". El saldo es el efectivo de la cuenta: el resultado informado ya trae la comisión descontada."))
        elif comm and abs(d_eq - (pnl - comm)) <= tol:
            add("fail", "Saldo contra operaciones: el resultado informado no trae descontada la comisión",
                base + f"; restando la comisión ({_usd(-comm)}) sí coincide. El panel estaría mostrando de más: avisame para corregir la lectura.")
        elif comm and abs(d_eq - (pnl + comm)) <= tol:
            add("fail", "Saldo contra operaciones: la comisión se está descontando dos veces", base + f"; sumando la comisión ({_usd(comm)}) sí coincide.")
        else:
            add("warn", f"Saldo contra operaciones: difieren en {_usd(d_eq - pnl)}",
                base + ". Puede ser otra estrategia u órdenes manuales en la misma cuenta, un depósito, un reinicio de la cuenta de simulación, "
                "o el saldo de la plaza simulada (PropCycle), que no es el efectivo de la cuenta.")
    else:
        add("nd", "Saldo contra operaciones: hace falta al menos una operación entre dos fotos planas")

    # ---- 9. marca de lo virtual
    if playback and (trades or fills):
        add("nd", "Marca de lo virtual: en Playback no se puede comparar la hora de las entradas con la de la activación")
    elif trades or fills:
        wrong_real, wrong_virt, virt_sb = [], [], []
        warns_sb = [r[0] for r in by_ev.get("warn", []) if r[2].get("id") == "nqm_startbeh"]
        for s in sessions:
            if s[0][1] != "start":
                continue
            t0 = s[0][0]
            # el aviso de Start behavior vale solo para la activación que lo escribió (r4: uno de ayer tapaba la FALLA de hoy)
            sb = any(abs(t - t0) <= WARN_AT_START_S * 1000 for t in warns_sb)
            flat_at = next((r[0] for r in s if r[1] == "state" and r[2].get("spos") == 0), None)
            for r in s:
                if r[1] != "trade":
                    continue
                try:
                    t_in = utc_ms_from_et(str(r[2]["in_et"]))
                except (ValueError, TypeError, KeyError):
                    continue
                if r[2].get("hist") is not True and t_in < t0 - START_SLACK_S * 1000:
                    wrong_real.append(r)
                # r5: con «Immediately submit» toda operación marcada virtual de esa activación pudo ir a la cuenta, también la que venía del
                # historial (entrada antes de activar): esa es justo la que manda sus órdenes enseguida
                if r[2].get("hist") is True and sb:
                    virt_sb.append(r)
                elif r[2].get("hist") is True and flat_at is not None and t_in > flat_at + START_SLACK_S * 1000:
                    wrong_virt.append(r)
        # una operación marcada real durante la cual todas las fotos muestran a la estrategia con posición y a la cuenta plana (dos o más):
        # es el caso que NinjaTrader no documenta, una orden de entrada ya puesta cuando la estrategia quedó plana por primera vez
        flat_real = []
        for r in real:
            try:
                a, b = utc_ms_from_et(str(r[2]["in_et"])), utc_ms_from_et(str(r[2]["out_et"]))
            except (ValueError, TypeError, KeyError):
                continue
            inside = [x for x in states if a < x[0] < b and isinstance(x[2].get("spos"), int) and not isinstance(x[2].get("spos"), bool) and x[2]["spos"] != 0]
            if len(inside) >= 2 and not any(x[2].get("pos") for x in inside):
                flat_real.append((r, len(inside)))
        nf = sum(1 for r in fills if r[2].get("hist") is True)
        base = f"{len(real)} operación(es) real(es), {len(virt)} virtual(es); {len(fills) - nf} entrada(s) real(es), {nf} virtual(es)"
        if wrong_real:
            r = wrong_real[0]
            add("fail", f"Marca de lo virtual: {len(wrong_real)} operación(es) contada(s) como real(es) con la entrada anterior a la activación",
                f"{r[2].get('sig')} entró {r[2].get('in_et')} ET, antes del arranque. Esa posición venía del historial y nunca estuvo en la cuenta. " + base + "." + TWO_INST)
        elif flat_real:
            r, k = flat_real[0]
            add("fail", f"Marca de lo virtual: {len(flat_real)} operación(es) contada(s) como real(es) con la cuenta plana",
                f"{r[2].get('sig')} ({r[2].get('in_et')} a {str(r[2].get('out_et'))[11:]} ET): en las {k} fotos de ese rato la estrategia tenía la posición y la cuenta no. "
                "Mirá la pestaña Executions de NinjaTrader: si esa operación no está en la cuenta, fue virtual y el panel la está contando (pasa si la orden "
                "de entrada ya estaba puesta cuando la estrategia quedó plana por primera vez). Si sí está, hay otra estrategia u órdenes manuales en la "
                "misma cuenta que la dejaron plana. " + base + "." + TWO_INST)
        elif wrong_virt:
            r = wrong_virt[0]
            add("fail", f"Marca de lo virtual: {len(wrong_virt)} operación(es) marcada(s) virtual(es) que entraron con la estrategia ya plana",
                f"{r[2].get('sig')} entró {r[2].get('in_et')} ET. Esa operación sí fue a la cuenta y el panel no la está contando. " + base + ".")
        elif warns_sb:
            add("warn", "Marca de lo virtual: la estrategia arrancó con un Start behavior distinto de «Wait until flat»",
                "Con «Immediately submit» una posición que venía del historial manda sus órdenes a la cuenta enseguida, y el panel la marca virtual "
                "(no la cuenta). Volvé a «Wait until flat», que es el valor por defecto, y activá de nuevo. "
                + (f"En esas activaciones hay {len(virt_sb)} operación(es) marcada(s) virtual(es) que pudieron ir a la cuenta. " if virt_sb else "") + base + ".")
        else:
            add("ok", "Marca de lo virtual: coherente con las activaciones", base + ".")
    else:
        add("nd", "Marca de lo virtual: no hubo operaciones")

    # ---- 10. hora de Nueva York
    if trades and not playback:
        diffs = []
        for r in trades:                                                  # también las virtuales: el cierre siempre es en tiempo real
            try:
                diffs.append((r[0] - utc_ms_from_et(str(r[2]["out_et"]))) / 1000)
            except (ValueError, TypeError):
                pass
        off = [d for d in diffs if abs(d) > ZONE_S]
        skew = [d for d in diffs if CLOCK_S < abs(d) <= ZONE_S]
        # la zona horaria corre todas las operaciones, casi siempre una hora justa; una escrita antes de su cierre tampoco es un retraso. Una sola
        # escrita mucho después (NinjaTrader desconectado: la ejecución llega al reconectar) no es la zona (r4: 1 de 2 operaciones daba FALLA)
        zoneish = [d for d in off if d < 0 or abs(d - 3600 * round(d / 3600)) < 300]
        late = [d for d in off if d not in zoneish]
        if off and not zoneish and len(off) * 2 <= len(diffs):
            add("warn", f"Hora de Nueva York: {len(late)} de {len(diffs)} operaciones se escribieron mucho después de su cierre (la mayor, {max(late) / 60:.0f} min)",
                "Pasa cuando NinjaTrader estuvo desconectado: la ejecución llega al reconectar con su hora real. Las demás coinciden con el reloj, así "
                "que la zona horaria está bien. Si se repite en todas, es la zona horaria de NinjaTrader.")
        elif off:
            m = statistics.median(off)
            add("fail", f"Hora de Nueva York: {len(off)} de {len(diffs)} operaciones cerraron a una hora que no coincide con el reloj",
                f"Diferencia típica: {m / 60:+.0f} min. " + ("Es una hora justa: zona horaria de NinjaTrader o cambio de horario de verano. " if abs(abs(m) - 3600) < 300 else "")
                + "Los módulos de reloj entran a la hora de Nueva York: con esto corrido el resultado no es el validado. No operes hasta corregirlo.")
        elif skew:
            m = statistics.median(skew)
            add("warn", f"Hora de Nueva York: el reloj de la PC está corrido unos {abs(m) / 60:.0f} min respecto de la hora de las ejecuciones ({len(skew)} de {len(diffs)} operaciones)",
                "La zona horaria está bien, el reloj no: sincronizá la hora de Windows (Configuración → Hora e idioma → Sincronizar ahora). Los módulos de reloj dependen de eso.")
        elif diffs:
            add("ok", f"Hora de Nueva York: las {len(diffs)} operaciones cerraron a la hora que marca el reloj (desvío mayor {max(abs(d) for d in diffs):.0f} s)")
    elif trades:
        add("nd", "Hora de Nueva York: en Playback el reloj es el de la repetición, no se puede comparar")
    else:
        add("nd", "Hora de Nueva York: hace falta al menos una operación cerrada")

    # ---- 11. comisión
    costed = [r for r in real if _fin(r[2].get("comm")) and isinstance(r[2].get("qty"), int) and r[2]["qty"] > 0]
    if costed:
        per = sum(r[2]["comm"] for r in costed) / sum(r[2]["qty"] for r in costed)
        if per <= 0:
            add("warn", f"Comisión: NinjaTrader no está cobrando comisión en esta cuenta ({len(costed)} operaciones a $0)",
                f"La investigación descuenta ${RESEARCH_COMM:.2f} por contrato (ida y vuelta). Sin una plantilla de comisiones en la cuenta, lo que ves acá sale mejor que lo real: "
                "cargala en NinjaTrader (Cuentas → clic derecho en la cuenta → Editar cuenta → Comisión).")
        elif per > RESEARCH_COMM * 1.5:
            add("warn", f"Comisión: ${per:.2f} por contrato, más que los ${RESEARCH_COMM:.2f} de la investigación",
                "Con una comisión más alta el resultado real queda por debajo del validado. Revisá la plantilla de comisiones o el plan de la firma.")
        else:
            add("ok", f"Comisión: ${per:.2f} por contrato (la investigación usa ${RESEARCH_COMM:.2f})")
    else:
        add("nd", "Comisión: hace falta al menos una operación real")

    # ---- 12. tamaños
    sized = [r for r in states if isinstance(r[2].get("qty"), int) and not isinstance(r[2].get("qty"), bool)]
    if sized:
        bad = [r for r in sized if r[2]["qty"] < 1 or any(isinstance(r[2].get(k), int) and r[2][k] != 0 and r[2][k] < r[2]["qty"] for k in ("q_mom1030", "q_cpi09"))]
        o = sized[-1][2]
        now = f"Ahora: {o['qty']} por entrada, MOM1030 {o.get('q_mom1030')}, CPI09 {o.get('q_cpi09')} (0 = módulo apagado hoy)."
        if bad:
            add("fail", f"Tamaños: {len(bad)} foto(s) con un tamaño imposible",
                f"La primera {_et(bad[0][0])} ET: qty {bad[0][2]['qty']}, MOM1030 {bad[0][2].get('q_mom1030')}, CPI09 {bad[0][2].get('q_cpi09')}. " + now)
        else:
            add("ok", "Tamaños: coherentes", now)
    else:
        add("nd", "Tamaños: las fotos no traen qty")

    # ---- 13. pausa
    paused = [r for r in states if r[2].get("paused") is True]
    if paused:
        add("ok", f"Pausa: la estrategia la confirmó ({_et(paused[0][0])} ET)")
    else:
        add("nd", "Pausa: no se probó en estos archivos", "Apretá Pausar en el panel, esperá dos minutos y volvé a correr esto: tiene que decir que la estrategia la confirmó.")

    # ---- 14. límite de pérdida
    is_lim = lambda r: r[1] == "state" and _fin(r[2].get("thr")) and _fin(r[2].get("eq")) and r[2].get("mode") not in (None, "Off") and r[2]["thr"] > 0
    lim = [r for r in states if is_lim(r)]
    if lim:
        drops, under, react = [], [], []
        prev = None
        for s in sessions:
            st = [r for r in s if is_lim(r)]
            for p, q in zip(st, st[1:]):
                if q[2]["thr"] < p[2]["thr"] - 0.5 and q[2].get("start") == p[2].get("start") and q[2].get("mode") == p[2].get("mode"):
                    drops.append(q)
            # entre la última foto de una activación y la primera de la siguiente: es justo cuando el límite se pierde (archivo nqmaster_prop_*
            # borrado o de otra PC, PropPeakOverride mal cargado). r4: bajaba 800 al reactivar y decía «nunca bajó»
            # r5: en Sim/Playback cada activación abre una cuenta simulada nueva (simBase = netPnl, pico = StartBalance) y no hay archivo prop:
            # que el límite arranque más abajo es lo esperado, no un pico perdido
            if prev is not None and st and st[0][2]["thr"] < prev[2]["thr"] - 0.5 and st[0][2].get("start") == prev[2].get("start") \
                    and st[0][2].get("mode") == prev[2].get("mode") and st[0][2].get("sim") is not True:
                react.append((prev, st[0]))
            if st:
                prev = st[-1]
            under += [r for r in st if r[2]["eq"] + (r[2].get("un") if _fin(r[2].get("un")) else 0) < r[2]["thr"]]
        # r5: los tres avisos juntos, el saldo por debajo primero (antes un «bajó al reactivar» tapaba un saldo que había cruzado el límite)
        warns = []
        if under:
            warns.append((f"Límite de pérdida: el saldo con lo abierto quedó por debajo en {len(under)} foto(s)", f"La primera {_et(under[0][0])} ET."))
        if react:
            p, q = react[0]
            warns.append((f"Límite de pérdida: bajó al reactivar la estrategia ({len(react)} vez/veces)",
                          f"{_et(q[0])} ET: de {p[2]['thr']:,.0f} a {q[2]['thr']:,.0f}. Si reseteaste la cuenta o empezaste una nueva, es lo esperado. Si no, la "
                          "estrategia perdió el pico del drawdown (archivo nqmaster_prop_<cuenta>.txt borrado o copiado de otra PC, o PropPeakOverride mal cargado) "
                          "y ahora cree que tenés más margen que el que te da la firma: cargá el pico real en PropPeakOverride y reactivá."))
        if drops:
            warns.append((f"Límite de pérdida: bajó {len(drops)} vez/veces dentro de la misma activación",
                          f"La primera {_et(drops[0][0])} ET (quedó en {drops[0][2]['thr']:,.0f}). El límite de un drawdown que sigue al saldo no baja: revisá PropPeakOverride / PropThresholdOverride."))
        if warns:
            title = warns[0][0] + (f" (y {len(warns) - 1} aviso(s) más)" if len(warns) > 1 else "")
            add("warn", title, " ".join(w[1] if i == 0 else f"{w[0]}: {w[1]}" for i, w in enumerate(warns)))
        else:
            add("ok", f"Límite de pérdida: nunca bajó ni fue cruzado (último {lim[-1][2]['thr']:,.0f}, saldo {lim[-1][2]['eq']:,.2f})")
    else:
        add("nd", "Límite de pérdida: la estrategia corre sin modo prop (PropMode Off)")
    return out


def verify(nt: Path, account: str = "", days: int = 3) -> dict:
    data = read(nt, account, days)
    rep = {"dir": data["dir"], "found": data["found"], "skipped": data["skipped"], "accounts": []}
    for acct in sorted(data["accounts"]):
        a = data["accounts"][acct]
        ts = [r[0] for r in a["rows"]]
        rep["accounts"].append({"account": acct, "files": a["files"], "lines": len(a["rows"]) + len(a["bad"]),
                                "from": _et(min(ts)) if ts else None, "to": _et(max(ts)) if ts else None, "checks": check_account(acct, a)})
    rep["fails"] = sum(1 for a in rep["accounts"] for c in a["checks"] if c["level"] == "fail")
    rep["warns"] = sum(1 for a in rep["accounts"] for c in a["checks"] if c["level"] == "warn") + (1 if rep["skipped"] else 0)
    return rep


def render(rep: dict) -> str:
    out = [f"Verificación de la telemetría · carpeta {rep['dir']}"]
    if not rep["found"]:
        return out[0] + f"\n  No existe la carpeta {TELE_DIR}: la estrategia todavía no escribió nada (¿está activa y en tiempo real, con «Telemetría para el panel local» encendida?)."
    if rep["skipped"]:
        out.append(f"  [AVISO] {len(rep['skipped'])} archivo(s) con otro nombre, sin leer: " + ", ".join(rep["skipped"][:4]) + (" …" if len(rep["skipped"]) > 4 else ""))
    if not rep["accounts"]:
        out.append("  No hay archivos de telemetría para verificar.")
    for a in rep["accounts"]:
        out.append("")
        out.append(f"Cuenta {a['account']} · {len(a['files'])} archivo(s) · {a['lines']} líneas" + (f" · {a['from']} → {a['to']} ET" if a["from"] else ""))
        for c in a["checks"]:
            out.append(f"  [{LABEL[c['level']]}] {c['title']}")
            if c["detail"]:
                out.append(f"          {c['detail']}")
    out.append("")
    if rep["accounts"]:
        out.append(f"Resultado: {rep['fails']} falla(s), {rep['warns']} aviso(s). " + ("Corregí las fallas antes de operar una cuenta." if rep["fails"] else
                   "Nada que corregir." if not rep["warns"] else "Sin fallas; leé los avisos."))
        out.append("S/D quiere decir que en estos archivos no pasó lo que hace falta para comprobar ese punto (por ejemplo, ninguna operación).")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    from .config import nt_dir
    account, days, folder = "", 3, None
    it = iter(argv)
    for x in it:
        if x == "--cuenta":
            account = next(it, "")
        elif x == "--dias":
            try:
                days = max(0, int(next(it, "3")))
            except ValueError:
                print("--dias lleva un número (0 = todos los archivos)")
                return 2
        elif not x.startswith("--"):
            folder = Path(x)
    rep = verify(folder or nt_dir(), account, days)
    print(render(rep))
    if not rep["found"] or not rep["accounts"]:
        return 2
    return 1 if rep["fails"] else 0
