"""H1: base llena (SQLITE_FULL real, con PRAGMA max_page_count) con un archivo viejo ya leído y el archivo de hoy creciendo.
¿La salud del panel (Worker.tick + guard) avisa que dejó de leer?"""
import json, os, sys, tempfile
from pathlib import Path
WT = "/tmp/claude-0/s/213661026531/scratchpad/rev5/wt_prev"
sys.path.insert(0, WT)
tmp = Path(tempfile.mkdtemp(prefix="r5h01_"))
os.environ["NQPANEL_STATE_DIR"] = str(tmp / "state"); os.environ["NQPANEL_NT_DIR"] = str(tmp / "NT")
from nqpanel import ingest as I, app as A, overview as OV
from nqpanel.store import Store
tele = tmp / "NT" / I.TELE_DIR; tele.mkdir(parents=True)
ST = dict(eq=25300.5, un=0, start=25000, thr=24400, peak=25400, day0=25100, best=250, mode="Eval", preset="Lucid25K", profile="Ultra", pos=0,
          paused=False, status="ok", target=1250, payout_at=0, dd=1000, contracts=1, sim=True, spos=0, qty=1, q_mom1030=1, q_cpi09=1)
def L(t, ev, **b): return json.dumps({"t": t, "ev": ev, "acct": "SIM-1", "bar": "2026-12-09 10:00", **b})
(tele / "SIM-1_20261208.jsonl").write_text("\n".join(L(f"2026-12-08T15:{m:02d}:00Z", "state", **ST) for m in range(5)) + "\n")
live = tele / "SIM-1_20261209.jsonl"
live.write_text(L("2026-12-09T15:00:00Z", "state", **ST) + "\n")
store = Store(tmp / "state" / "db.sqlite")
w = A.Worker(store)
w.tick()
print("1) pasada normal:", {k: w.health[k] for k in ("streak", "error")})
pc = store.q("PRAGMA page_count")[0]["page_count"]
store.q(f"PRAGMA max_page_count = {pc}")            # la base no puede crecer más: SQLITE_FULL, como un disco lleno
big = "\n".join(L(f"2026-12-09T15:{m // 60:02d}:{m % 60:02d}Z", "log", msg="x" * 500 + str(m)) for m in range(1, 400)) + "\n"
with open(live, "a") as f: f.write(big)
import time
for i in range(4):
    st = I.scan(store, tmp / "NT")
    print(f"   scan {i}: errors={st['errors']} read_ok={st.get('read_ok')} busy={st.get('busy')} last_error={st.get('last_error','')[:90]!r}")
for i in range(4):
    w.tick()
w.health["on"] = True; w.health["last_ok"] = (w.health["last_ok"] or w.health["started"]) - 120_000; w.health["started"] -= 120_000   # dos minutos así
print("2) con la base llena:", {k: w.health[k] for k in ("streak", "error")})
hb = store.q("SELECT info FROM heartbeat WHERE component='ingest'")[0]["info"]
print("   latido guardado:", hb[:160])
alerts = {a["code"]: (a["level"], a["title"]) for a in OV.build_overview(store)["alerts"]}
print("   alertas de lectura:", {k: v for k, v in alerts.items() if k.startswith("ingest")})
print("   filas de estado de hoy en la base:", store.q("SELECT COUNT(*) AS n FROM state WHERE ts >= ?", (I.parse_utc("2026-12-09T15:00:00Z"),))[0]["n"],
      "| eventos de hoy:", store.q("SELECT COUNT(*) AS n FROM events WHERE ts >= ?", (I.parse_utc("2026-12-09T15:00:00Z"),))[0]["n"])
