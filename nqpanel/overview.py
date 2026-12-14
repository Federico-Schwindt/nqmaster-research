"""El estado completo que el panel calcula en un momento dado. Sin FastAPI: lo usan el servidor, el supervisor y los tests."""
from __future__ import annotations

import sqlite3

from . import guard as G, ingest as I, metrics as M, settings as ST
from .config import nt_dir
from .store import Store, now_ms

REF = M.load_json("reference.json")
CAMPAIGN = M.load_json("campaign.json")


def seat_of(store: Store) -> dict | None:
    """La configuración de campaña que se muestra: la del ajuste `seat` o la elegida por el experimento de campaña vigente."""
    cands = CAMPAIGN.get("candidates") or {}
    key = store.get("seat", "") or CAMPAIGN.get("chosen")
    if key not in cands:
        key = CAMPAIGN.get("chosen")
    if key not in cands:
        return None
    return {"id": key, **cands[key]}


def build_overview(store: Store, now: int | None = None, record: bool = True) -> dict:
    """Todo lo que el panel sabe en este momento. Lo usan /api/state y el supervisor.

    Es una lectura, con una sola anotación: cuándo vio el panel su archivo de pausa por última vez. `record=False` (una revisión de prueba, un
    informe) ni siquiera anota eso; y si la base no deja escribir, la vista sale igual."""
    now = now or now_ms()
    s = ST.load(store)
    live = I.read_live(nt_dir(), s["pause_file"])
    # última vez que el panel vio su archivo de pausa: una foto de la estrategia anterior a eso que diga "en pausa" no es una pausa ajena
    seen = int(store.get("pause_seen_ts", 0) or 0)
    # a lo sumo una escritura cada 20 s mientras dura la pausa; una marca del futuro (el reloj retrocedió) se corrige con o sin pausa,
    # porque mientras quede adelante ninguna foto puede ser posterior a ella y una pausa ajena no se vería nunca
    if seen > now or (live.get("paused") and now - seen > 20_000):
        seen = now
        if record:
            try:
                store.set("pause_seen_ts", now)
            except sqlite3.Error:
                pass                          # base ocupada: se anota en la próxima vista
    live["pause_seen"] = seen
    accts = [M.account_view(store, a, live, now) for a in store.q("SELECT * FROM accounts ORDER BY last_ts DESC")]
    live["pause_ack"] = G.pause_ack(live, accts, float(s.get("stale_minutes", 15)) * 60, now)      # qué cuentas confirmaron (o no) la pausa
    scales = {a["account"]: M.scale_of(a.get("instrument")) for a in accts}
    trades = M.trades_of(store)
    mods = M.modules(trades, REF, scales)
    led = M.ledger_view(store)
    seat = seat_of(store)
    return {"now": now, "market_open": G.market_open(now), "live": live, "accounts": accts, "modules": mods, "ledger": led, "seat": seat,
            "totals": M.kpis([t["pnl"] for t in trades]), "alerts": G.alerts(store, live, accts, mods, led, seat, s, now), "settings": s}
