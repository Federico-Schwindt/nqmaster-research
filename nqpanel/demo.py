"""Datos de DEMOSTRACIÓN para ver el panel sin NinjaTrader: una carpeta falsa con telemetría simulada.

No es un backtest ni un resultado. Sortea operaciones con la frecuencia, el winrate y el tamaño medio de ganadora y
perdedora de cada módulo en la referencia (edge completo, sin costos adicionales) y las escribe con el mismo formato
que NQMaster.cs. Vive en `nqpanel/state_demo/`, separada de la base real, y el panel lo marca en todas las pantallas.
"""
from __future__ import annotations

import json
import random
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .config import PKG
from .guard import et_from_utc, utc_ms_from_et
from .ingest import TELE_DIR
from .metrics import load_json

DEMO_DIR = PKG / "state_demo"
ACCT_EVAL, ACCT_FUNDED = "DEMO-EVAL-25K", "DEMO-FONDEADA-25K"      # dos cuentas, como en la firma: la fondeada es una cuenta nueva
HOURS = {"LON": 3, "LF0430": 4, "SO04": 4, "NF05": 5, "LF06": 6, "REV06": 6, "ON07": 7, "CPI09": 9, "ICT": 10, "MOM1030": 10, "ORB60": 10, "ORFAIL": 10,
         "CRT11": 11, "MOM11": 11, "RV11": 11, "ORB90": 11, "MSEQ": 12, "MSEQS": 12, "MOM13": 13, "VW13": 13, "CAM3": 14, "VOLB": 14, "LATE15": 15}


def _z(utc: datetime) -> str:
    return utc.strftime("%Y-%m-%dT%H:%M:%SZ")


def generate(days: int = 34, seed: int = 12, now: datetime | None = None) -> Path:
    """Escribe la carpeta falsa de NinjaTrader y devuelve su ruta. Borra la demo anterior."""
    rng = random.Random(seed)
    ref = load_json("reference.json").get("modules") or {}
    if not ref:
        raise RuntimeError("falta nqpanel/data/reference.json")
    if DEMO_DIR.exists():
        shutil.rmtree(DEMO_DIR)
    nt = DEMO_DIR / "nt"
    (nt / TELE_DIR).mkdir(parents=True)
    now = now or datetime.now(timezone.utc)
    today = et_from_utc(now).date()
    sessions, d = [], today
    while len(sessions) < days:
        if d.weekday() < 5:
            sessions.append(d)
        d -= timedelta(days=1)
    sessions.reverse()

    acct, mode, start, dd, target, payout_at = ACCT_EVAL, "Eval", 25000.0, 1000.0, 1250.0, 0.0
    eq, peak, best = start, start, 0.0
    files: dict[tuple[str, str], list[str]] = {}
    announce = True                                                     # la primera línea de cada cuenta es el evento start

    def emit(utc: datetime, ev: str, **body) -> None:
        if utc > now:
            return
        row = {"t": _z(utc), "ev": ev, "acct": acct, "bar": et_from_utc(utc).strftime("%Y-%m-%d %H:%M"), **body}
        files.setdefault((acct, utc.strftime("%Y%m%d")), []).append(json.dumps(row, ensure_ascii=False, separators=(",", ":")))

    def state(utc: datetime, day0: float, pos: int = 0, status: str = "ok", eq_: float | None = None, un_: float = 0.0) -> None:
        thr = min(start, peak - dd) if mode == "Funded" else peak - dd
        emit(utc, "state", eq=round(eq if eq_ is None else eq_, 2), un=round(un_, 2), start=start, thr=round(thr, 2), peak=round(peak, 2), day0=round(day0, 2), best=round(best, 2), mode=mode,
             preset="Lucid25K", profile="Ultra", pos=pos, paused=False, status=status, target=target, payout_at=payout_at, dd=dd, contracts=1, sim=True,
             spos=pos, qty=1, q_mom1030=4, q_cpi09=4)

    px, last_day0 = 21500.0, start
    for n, day in enumerate(sessions):
        opened = datetime.fromtimestamp(utc_ms_from_et(f"{day} 02:30:00") / 1000, timezone.utc)
        day0 = last_day0 = eq
        if announce:
            emit(opened, "start", instrument="MNQ 03-27", profile="Ultra", contracts=1, mode=mode, preset="Lucid25K", start=start, dd=dd, target=target,
                 payout_at=payout_at, sim=True)
            announce = False
        state(opened, day0)
        px += rng.gauss(0, 120)
        day_tr: list[tuple[datetime, datetime, int, float]] = []
        for sig in sorted(ref, key=lambda s: HOURS.get(s, 12)):
            r = ref[sig].get("REAL") or ref[sig].get("C24") or ref[sig].get("IS")
            if not r or rng.random() > min(0.95, r["per_year"] / 252.0):
                continue
            hh = HOURS.get(sig, 12)
            tin = datetime.fromtimestamp(utc_ms_from_et(f"{day} {hh:02d}:{rng.randrange(0, 50):02d}:00") / 1000, timezone.utc)
            tout = tin + timedelta(minutes=rng.randrange(6, 95))
            win = rng.random() < r["wr"]
            base = (r["avg_win"] if win else r["avg_loss"]) or (20.0 if win else -30.0)
            pnl = round(base * rng.lognormvariate(0, 0.45) * (0.92 if win else 1.0), 2)
            dr = rng.choice((1, -1))
            pin = round((px + rng.gauss(0, 40)) * 4) / 4
            pout = round((pin + dr * (pnl + 2.9) / 2.0) * 4) / 4
            day_tr.append((tin, tout, dr, pnl))
            emit(tin, "fill", sig=sig, dir=dr, qty=1, px=pin, hist=False)
            state(tin, day0, pos=dr)
            emit(tout, "exit", sig=sig, name="Profit target" if win else "Stop loss", qty=1, px=pout)
            if tout <= now:
                eq += pnl
            emit(tout, "trade", sig=sig, dir=dr, qty=1, in_px=pin, out_px=pout, pnl=pnl, comm=1.9,
                 in_et=et_from_utc(tin).strftime("%Y-%m-%d %H:%M:%S"), out_et=et_from_utc(tout).strftime("%Y-%m-%d %H:%M:%S"),
                 exit="Profit target" if win else "Stop loss", hist=False)
            state(tout, day0)
        close = datetime.fromtimestamp(utc_ms_from_et(f"{day} 16:55:00") / 1000, timezone.utc)
        if n >= len(sessions) - 2:
            # latido cada 5 minutos en las dos últimas sesiones, como la estrategia real: con eso el plan del día distingue «sin señal» de
            # «no corría». Con una operación abierta lleva su P&L abierto (crece lineal hasta el resultado final).
            hb = opened + timedelta(minutes=5)
            while hb < min(close, now):
                live = [(ti, to, d, p) for ti, to, d, p in day_tr if ti <= hb < to]
                state(hb, day0, pos=sum(d for _, _, d, _ in live), eq_=day0 + sum(p for _, to, _, p in day_tr if to <= hb),
                      un_=sum(p * (hb - ti) / (to - ti) for ti, to, _, p in live))
                hb += timedelta(minutes=5)
        if close <= now:
            peak, best = max(peak, eq), max(best, eq - day0)
            state(close, day0)
            if mode == "Eval" and eq - start >= target:                 # eval aprobada: la fondeada es una cuenta nueva
                emit(close, "log", msg="DEMO: objetivo de la evaluación alcanzado; desde mañana se opera la cuenta fondeada")
                acct, mode, target, payout_at, announce = ACCT_FUNDED, "Funded", 0.0, 1000.0, True
                eq = peak = last_day0 = start
                best = 0.0
    if True:                                                            # un par de avisos para que la bitácora tenga de todo
        emit(now - timedelta(hours=30), "warn", id="orden", msg="DEMO: orden rechazada por el bróker (ejemplo de aviso)")
        emit(now - timedelta(minutes=4), "log", msg="DEMO: latido de la estrategia")
        state(now - timedelta(minutes=1), last_day0)
    for (name, day_key), lines in files.items():
        (nt / TELE_DIR / f"{name}_{day_key}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (nt / f"nqmaster_prop_{acct}.txt").write_text(f"{peak:.2f};{today:%Y%m%d};{eq:.2f};{best:.2f};0;{eq:.2f}", encoding="utf-8")
    first = sessions[0].isoformat()
    (DEMO_DIR / "ledger.json").write_text(json.dumps([{"date": first, "kind": "eval", "amount": -97.0, "account": ACCT_EVAL, "note": "DEMO: compra de la eval"}]),
                                          encoding="utf-8")
    return nt


def seed_store(store) -> None:
    """Marca la base como demo y carga la caja de ejemplo (una sola vez)."""
    if store.get("demo"):
        return
    store.set("demo", True)
    try:
        rows = json.loads((DEMO_DIR / "ledger.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        rows = []
    for r in rows:
        store.x("INSERT INTO ledger (date, kind, amount, account, note, created_at) VALUES (?,?,?,?,?,?)",
                (r["date"], r["kind"], r["amount"], r.get("account", ""), r.get("note", ""), 0))
