"""Helper for the review scripts: temp NT folder + temp state dir, never the real data.

Archivado desde la revisión r3 del panel (2026-12-13). Cambios al archivar: el repo entra al path desde la ubicación de este archivo y la
carpeta temporal va al directorio temporal del sistema (antes, al lado de los scripts). Correr: `python3 -W ignore <script>` desde esta carpeta.
"""
import json, os, shutil, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))     # raíz del repo: se revisa el árbol de trabajo
TMP = Path(tempfile.mkdtemp(prefix="r3_"))
NT = TMP / "NinjaTrader 8"
(NT / "nqmaster_telemetry").mkdir(parents=True)
os.environ["NQPANEL_STATE_DIR"] = str(TMP / "state")
os.environ["NQPANEL_NT_DIR"] = str(NT)
for k in ("NQPANEL_TOKEN", "NQPANEL_HOST", "NQPANEL_PORT", "NQPANEL_ALLOWED_HOSTS"):
    os.environ.pop(k, None)

from nqpanel import dayplan as DP, guard as G, ingest as I, metrics as M, overview as OV, settings as ST, supervisor as SUP  # noqa: E402
from nqpanel.store import Store  # noqa: E402

STATE = dict(eq=25300.5, un=0, start=25000, thr=24400, peak=25400, day0=25100, best=250, mode="Eval", preset="Lucid25K", profile="Ultra", pos=0,
             paused=False, status="ok", target=1250, payout_at=0, dd=1000, contracts=1, sim=True)
TRADE = dict(sig="ORB60", dir=1, qty=1, in_px=21500.25, out_px=21520.25, pnl=38.1, comm=1.9, in_et="2026-12-09 10:05:00",
             out_et="2026-12-09 10:40:00", exit="Profit target")
WED_10ET = I.parse_utc("2026-12-09T15:00:00Z")


def line(t, ev, acct="SIM-1", **body):
    return json.dumps({"t": t, "ev": ev, "acct": acct, "bar": "2026-12-09 10:00", **body}, separators=(",", ":"))


def tele(name="SIM-1_20261209.jsonl"):
    return NT / "nqmaster_telemetry" / name


def write(lines, name="SIM-1_20261209.jsonl", mode="w"):
    with open(tele(name), mode, encoding="utf-8", newline="") as f:
        f.write("".join(l + "\n" for l in lines))


def store():
    return Store(TMP / "state" / "db.sqlite")


def done():
    shutil.rmtree(TMP, True)
