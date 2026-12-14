"""Cuentas del panel: resumen por cuenta, resultado diario y lo operado por módulo contra la investigación."""
from __future__ import annotations

import json
import math
from typing import Any

from .config import DATA
from .store import Store, now_ms

MIN_N = 20                    # operaciones mínimas de un módulo para opinar
Z_WATCH, Z_BAD = -1.5, -2.5   # umbrales de seguimiento (no son una regla validada: el monitor auditado es el de NQMaster.cs)
REF_ORDER = ("REAL", "C24", "IS")
INACTIVE_DAYS = 4            # más que el fin de semana más largo con feriado
OPEN_STALE_S = 150           # con posición abierta la estrategia manda una foto por barra: más viejo que esto, el P&L abierto ya no es de fiar


def load_json(name: str) -> dict:
    try:
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def scale_of(instrument: str | None) -> float:
    """Tamaño del contrato respecto del MNQ (la referencia está en USD por contrato MNQ): NQ = 10, MNQ = 1."""
    s = (instrument or "").upper().strip()
    return 10.0 if s.startswith("NQ") else 1.0


def kpis(pnls: list[float]) -> dict:
    n = len(pnls)
    if not n:
        return {"n": 0, "pnl": 0.0, "wr": None, "pf": None, "avg": None, "avg_win": None, "avg_loss": None, "max_dd": 0.0}
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]
    gp, gl = sum(wins), -sum(losses)
    cum = peak = dd = 0.0
    for p in pnls:
        cum += p
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return {"n": n, "pnl": round(sum(pnls), 2), "wr": len(wins) / n, "pf": (gp / gl) if gl > 0 else None, "avg": sum(pnls) / n,
            "avg_win": (gp / len(wins)) if wins else None, "avg_loss": (-gl / len(losses)) if losses else None, "max_dd": round(dd, 2)}


def trades_of(store: Store, account: str | None = None) -> list[dict]:
    if account:
        return store.q("SELECT * FROM trades WHERE account=? ORDER BY out_et, id", (account,))
    return store.q("SELECT * FROM trades ORDER BY out_et, id")


def daily(trades: list[dict]) -> list[dict]:
    by: dict[str, dict] = {}
    for t in trades:
        d = by.setdefault(t["day"], {"date": t["day"], "pnl": 0.0, "trades": 0, "wins": 0})
        d["pnl"] += t["pnl"]
        d["trades"] += 1
        d["wins"] += 1 if t["pnl"] > 0 else 0
    out = [by[k] for k in sorted(by)]
    cum = 0.0
    for d in out:
        cum += d["pnl"]
        d["pnl"] = round(d["pnl"], 2)
        d["cum"] = round(cum, 2)
    return out


def ref_stats(ref: dict, sig: str) -> tuple[str | None, dict | None]:
    m = (ref.get("modules") or {}).get(sig)
    if not m:
        return None, None
    for k in REF_ORDER:
        if m.get(k) and m[k].get("n", 0) >= 20:
            return k, m[k]
    return None, None


def modules(trades: list[dict], ref: dict, scales: dict[str, float]) -> dict:
    """Por módulo: lo operado (por contrato MNQ) contra la referencia de la investigación."""
    by: dict[str, list[tuple[float, int, float]]] = {}
    for t in trades:
        sc = scales.get(t["account"], 1.0)
        q = max(1, int(t["qty"] or 1))
        by.setdefault(t["sig"], []).append((t["pnl"] / q / sc, q, sc))
    rows, act_tot, exp_tot, var_tot, n_ref = [], 0.0, 0.0, 0.0, 0
    for sig, xs in by.items():
        u = [x[0] for x in xs]
        n = len(u)
        wr, avg = sum(1 for v in u if v > 0) / n, sum(u) / n
        usd = sum(v * q * sc for v, q, sc in xs)
        key, r = ref_stats(ref, sig)
        row: dict[str, Any] = {"sig": sig, "n": n, "wr": wr, "avg": avg, "usd": round(usd, 2), "ref_set": key}
        if r:
            exp = sum(r["avg"] * q * sc for _, q, sc in xs)
            var = sum((r["sd"] * q * sc) ** 2 for _, q, sc in xs)
            act_tot, exp_tot, var_tot, n_ref = act_tot + usd, exp_tot + exp, var_tot + var, n_ref + n
            z = (avg - r["avg"]) / (r["sd"] / math.sqrt(n)) if r["sd"] > 0 else 0.0
            p = r["wr"]
            zw = (wr - p) / math.sqrt(p * (1 - p) / n) if 0 < p < 1 else 0.0
            row.update(ref_wr=r["wr"], ref_avg=r["avg"], ref_pf=r["pf"], ref_n=r["n"], expected=round(exp, 2), z=round(z, 2), z_wr=round(zw, 2),
                       status="pocas operaciones" if n < MIN_N else "muy por debajo" if z <= Z_BAD else "por debajo" if z <= Z_WATCH else "en línea")
        else:
            row.update(status="sin referencia")
        rows.append(row)
    rows.sort(key=lambda r: -r["n"])
    total = None
    if n_ref:
        z = (act_tot - exp_tot) / math.sqrt(var_tot) if var_tot > 0 else 0.0
        total = {"n": n_ref, "actual": round(act_tot, 2), "expected": round(exp_tot, 2), "gap": round(act_tot - exp_tot, 2), "z": round(z, 2),
                 "status": "pocas operaciones" if n_ref < 3 * MIN_N else "muy por debajo" if z <= Z_BAD else "por debajo" if z <= Z_WATCH else "en línea"}
    return {"rows": rows, "total": total, "min_n": MIN_N, "z_watch": Z_WATCH, "z_bad": Z_BAD}


def account_view(store: Store, a: dict, live: dict, now: int | None = None) -> dict:
    """Una cuenta: su última foto de la telemetría (o lo que se sepa por operaciones) con las cuentas hechas."""
    now = now or now_ms()
    acct = a["account"]
    st = store.q("SELECT * FROM state WHERE account=? ORDER BY ts DESC LIMIT 3", (acct,))
    s = st[0] if st else {}
    # fotos seguidas (de la última hacia atrás) en que la posición de la cuenta y la de la estrategia no coinciden: una sola puede ser el
    # desfase de una barra entre el fill y la cuenta
    mismatch = 0
    for r in st:
        if r.get("spos") is None or r["spos"] == (r.get("pos") or 0):
            break
        mismatch += 1
    tr = store.q("SELECT pnl, day FROM trades WHERE account=? ORDER BY out_et, id", (acct,))
    k = kpis([t["pnl"] for t in tr])
    start = s.get("start") if s.get("start") else a.get("start")
    eq = s.get("eq")                         # saldo CERRADO de la cuenta (lo realizado)
    un = s.get("un") or 0.0                  # P&L de la posición abierta en la última foto
    eq_live = eq + un if eq is not None else None    # lo que mira el límite de pérdida: saldo más lo abierto
    age = max(0.0, (now - s["ts"]) / 1000) if s else None      # un reloj que retrocede no da edades negativas
    pos, spos = (s.get("pos") or 0, s.get("spos")) if s else (None, None)
    mode = s.get("mode") or a.get("mode") or ""
    out: dict[str, Any] = {
        "account": acct, "instrument": a.get("instrument"), "profile": s.get("profile") or a.get("profile"), "mode": mode,
        "preset": s.get("preset") or a.get("preset"), "sim": bool(s.get("sim") if s else a.get("sim")), "contracts": s.get("contracts") or a.get("contracts"),
        "start": start, "eq": eq, "un": s.get("un"), "eq_live": eq_live, "pos": pos, "spos": spos, "paused": bool(s.get("paused")) if s else None,
        # tamaño que la estrategia usaría ahora en una entrada normal y en los dos módulos de winrate alto (None con telemetría vieja)
        "qty": s.get("qty"), "q_mom1030": s.get("q_mom1030"), "q_cpi09": s.get("q_cpi09"),
        "status": s.get("status"), "state_ts": s.get("ts"), "age_s": age, "last_ts": a.get("last_ts"),
        "source": a.get("source"), "trades": k, "days": len({t["day"] for t in tr}),
        # una cuenta plana que no escribe hace días es historia (eval terminada, estrategia apagada): no genera avisos. Con posición abierta
        # nunca. Cuenta la posición de la CUENTA: una posición solo de la estrategia (virtual, del historial) no la mantiene activa. La
        # telemetría anterior a `spos` mandaba en `pos` la de la estrategia: ahí es lo único que se sabe.
        "inactive": bool(s) and not pos and (now - s["ts"]) > INACTIVE_DAYS * 86_400_000,
        "pos_mismatch_n": mismatch,
        # hay posición y la foto es vieja: el colchón y el resultado del día pueden estar lejos de lo real
        "open_stale": bool(s) and bool(pos or spos) and age > OPEN_STALE_S,
    }
    if eq is not None and start:
        out["profit"] = eq - start
    thr, dd = s.get("thr"), s.get("dd") or a.get("dd")
    if eq_live is not None and thr is not None:
        out.update(thr=thr, cushion=eq_live - thr, dd=dd, cushion_frac=((eq_live - thr) / dd) if dd else None)
    if eq_live is not None and s.get("day0") is not None:
        out["day_pnl"] = eq_live - s["day0"]
    target, payout_at = s.get("target") or a.get("target"), s.get("payout_at") or a.get("payout_at")
    if mode == "Eval" and target and eq is not None and start:
        out["goal"] = {"kind": "objetivo de la evaluación", "at": target, "done": eq - start, "frac": max(0.0, min(1.0, (eq - start) / target))}
    elif mode == "Funded" and payout_at and eq is not None and start:
        out["goal"] = {"kind": "ganancia para pedir el retiro", "at": payout_at, "done": eq - start, "frac": max(0.0, min(1.0, (eq - start) / payout_at))}
    out["prop_file"] = (live.get("prop") or {}).get(acct)
    out["edge_file"] = (live.get("edge") or {}).get(acct)
    return out


def ledger_view(store: Store) -> dict:
    rows = store.q("SELECT * FROM ledger ORDER BY date, id")
    start = float(store.get("bankroll_start", 1000.0))
    cash, low = start, start
    for r in rows:
        cash += r["amount"]
        low = min(low, cash)
        r["cash"] = round(cash, 2)
    spent = -sum(r["amount"] for r in rows if r["amount"] < 0)
    paid = sum(r["amount"] for r in rows if r["amount"] > 0)
    first_fee = next((r["date"] for r in rows if r["kind"] in ("eval", "activacion")), None)
    first_pay = next((r["date"] for r in rows if r["kind"] == "cobro"), None)
    return {"start": start, "cash": round(cash, 2), "low": round(low, 2), "spent": round(spent, 2), "paid": round(paid, 2), "net": round(paid - spent, 2),
            "evals": sum(1 for r in rows if r["kind"] == "eval"), "payouts": sum(1 for r in rows if r["kind"] == "cobro"),
            "first_fee": first_fee, "first_payout": first_pay, "rows": rows[::-1]}
