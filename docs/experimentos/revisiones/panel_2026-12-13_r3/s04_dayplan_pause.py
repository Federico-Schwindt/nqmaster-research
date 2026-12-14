"""dayplan `opened`, `gated`; pause_seen clock; mismatch counter."""
from _h import *
st = store()
at = I.parse_utc
T0 = "2026-12-08"
def beats(a, b, **k):      # one state per 5 min between a and b (UTC HH:MM)
    out = []
    h, m = map(int, a.split(":")); h2, m2 = map(int, b.split(":"))
    t = h * 60 + m
    while t <= h2 * 60 + m2:
        out.append(line(f"{T0}T{t // 60:02d}:{t % 60:02d}:00Z", "state", **{**STATE, **k})); t += 5
    return out
name = "SIM-1_20261208.jsonl"
rowst = lambda now: {r["sig"]: r["status"] for r in DP.build(st, now=at(now))["rows"]}

print("== 1. fill real, la estrategia se apaga con la posición abierta (sin evento trade); más tarde OTRO módulo abre")
write([line(f"{T0}T05:00:00Z", "start", instrument="MNQ 03-27", profile="Ultra", contracts=1, mode="Eval", preset="Lucid25K", start=25000, dd=1000, target=1250, payout_at=0, sim=True)]
      + beats("05:00", "15:55", spos=0, qty=1, q_mom1030=4, q_cpi09=4)
      + [line(f"{T0}T16:00:00Z", "fill", sig="MOM11", dir=1, qty=1, px=21500.25, hist=False), line(f"{T0}T16:00:05Z", "state", **{**STATE, "pos": 1, "spos": 1})]
      # strategy disabled 16:10 (NinjaTrader closes the position, no "trade" line), enabled again 16:20, flat
      + [line(f"{T0}T16:20:00Z", "start", instrument="MNQ 03-27", profile="Ultra", contracts=1, mode="Eval", preset="Lucid25K", start=25000, dd=1000, target=1250, payout_at=0, sim=True)]
      + beats("16:20", "17:55", spos=0), name=name)
I.scan(st, NT)
print("   17:58 UTC, plana:           MOM11 =", rowst(f"{T0}T17:58:00Z")["MOM11"])
write([line(f"{T0}T18:01:00Z", "fill", sig="VW13", dir=1, qty=1, px=21500.25, hist=False), line(f"{T0}T18:01:05Z", "state", **{**STATE, "pos": 1, "spos": 1})], name=name, mode="a")
I.scan(st, NT)
r = rowst(f"{T0}T18:02:00Z"); print("   18:02 UTC, VW13 abre:        MOM11 =", r["MOM11"], "| VW13 =", r["VW13"])

print("== 2. entrada virtual en su ventana: ¿qué dice el plan?  (fill hist:true de MOM1030 a las 10:30 ET)")
write([line(f"{T0}T15:30:00Z", "fill", sig="MOM1030", dir=1, qty=4, px=21500.25, hist=True)], name=name, mode="a"); I.scan(st, NT)
print("   MOM1030 =", rowst(f"{T0}T18:05:00Z")["MOM1030"])

print("== 3. q_mom1030 = 0 informado: fila y contratos")
write(beats("18:05", "18:05", pos=1, spos=1, qty=2, q_mom1030=0, q_cpi09=0), name=name, mode="a"); I.scan(st, NT)
p = DP.build(st, now=at(f"{T0}T18:06:00Z"))
print("   ", [(r["sig"], r["status"], r["qty"], r["typ_loss"]) for r in p["rows"] if r["sig"] in ("MOM1030", "CPI09")])

print("== 4. pause_seen en el futuro (el reloj de la PC estuvo adelantado mientras había pausa): pausa AJENA real sin avisar")
st2 = Store(TMP / "state" / "db2.sqlite")
now = I.now_ms()
iso = lambda ms: __import__("datetime").datetime.fromtimestamp(ms / 1000, __import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
for p_ in (NT / "nqmaster_telemetry").glob("*"): p_.unlink()
(NT / "pause_trading.txt").write_text("x")
OV.build_overview(st2, now + 3 * 3600_000)                     # PC clock 3 h ahead while paused (or a caller passing another clock)
(NT / "pause_trading.txt").unlink()                             # resumed; clock corrected afterwards
write([line(iso(now - 20_000), "state", acct="SIM-9", **{**STATE, "paused": True})], name="SIM-9_" + iso(now)[:10].replace("-", "") + ".jsonl"); I.scan(st2, NT)
ov = OV.build_overview(st2, now)
print("   la estrategia dice paused=true, el archivo del panel no existe -> foreign:", ov["live"]["pause_ack"]["foreign"], "| pausa_ajena:", "pausa_ajena" in {a["code"] for a in ov["alerts"]},
      "| pause_seen - now (min):", round((ov["live"]["pause_seen"] - now) / 60000))
done()
