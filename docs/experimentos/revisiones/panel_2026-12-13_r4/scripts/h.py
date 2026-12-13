"""Helper de la revisión r4: carpeta NT temporal + estado temporal; importa nqpanel desde la FOTO (snap), nunca desde el repo."""
import json, os, shutil, sys, tempfile
from pathlib import Path
SNAP = __import__("os").environ.get("R4_SNAP", "/tmp/claude-0/s/213661026531/scratchpad/rev4/snap")
sys.path.insert(0, str(SNAP))
sys.dont_write_bytecode = True
TMP = Path(tempfile.mkdtemp(prefix="r4_", dir="/tmp/claude-0/s/213661026531/scratchpad/rev4"))
NT = TMP / "NinjaTrader 8"
(NT / "nqmaster_telemetry").mkdir(parents=True)
os.environ["NQPANEL_STATE_DIR"] = str(TMP / "state")
os.environ["NQPANEL_NT_DIR"] = str(NT)
for k in ("NQPANEL_TOKEN", "NQPANEL_HOST", "NQPANEL_PORT", "NQPANEL_ALLOWED_HOSTS"):
    os.environ.pop(k, None)
from nqpanel import dayplan as DP, guard as G, ingest as I, metrics as M, overview as OV, settings as ST, verify as V  # noqa
from nqpanel.store import Store  # noqa
STATE = dict(eq=25300.5, un=0, start=25000, thr=24400, peak=25400, day0=25100, best=250, mode="Eval", preset="Lucid25K", profile="Ultra", pos=0,
             paused=False, status="ok", target=1250, payout_at=0, dd=1000, contracts=1, sim=True, spos=0, qty=1, q_mom1030=4, q_cpi09=4)
START = dict(instrument="MNQ 03-27", profile="Ultra", contracts=1, mode="Eval", preset="Lucid25K", start=25000, dd=1000, target=1250, payout_at=0, sim=True)
TRADE = dict(sig="ORB60", dir=1, qty=1, in_px=21500.25, out_px=21520.25, pnl=38.1, comm=1.9, in_et="2026-12-09 10:05:00",
             out_et="2026-12-09 10:40:00", exit="Profit target", hist=False)
def line(t, ev, acct="SIM-1", bar="2026-12-09 10:00", **body):
    return json.dumps({"t": t, "ev": ev, "acct": acct, "bar": bar, **body}, separators=(",", ":"))
def tele(name="SIM-1_20261209.jsonl"):
    return NT / "nqmaster_telemetry" / name
def write(lines, name="SIM-1_20261209.jsonl", mode="w"):
    with open(tele(name), mode, encoding="utf-8", newline="") as f:
        f.write("".join(l + "\n" for l in lines))
def store(name="db.sqlite"):
    return Store(TMP / "state" / name)
def done():
    shutil.rmtree(TMP, True)
