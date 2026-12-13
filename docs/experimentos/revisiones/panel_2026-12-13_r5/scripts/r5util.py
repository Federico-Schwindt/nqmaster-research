"""Ayudantes de la revisión r5: carpeta de NinjaTrader y base temporales, líneas de telemetría como las escribe NQMaster.cs.
WT (variable de entorno R5_WT) elige la copia del repo que se importa: la del commit revisado o la del anterior."""
import json, os, sys, tempfile
from pathlib import Path
WT = os.environ.get("R5_WT", "/tmp/claude-0/s/213661026531/scratchpad/rev5/wt")
sys.path.insert(0, WT)
_tmp = Path(tempfile.mkdtemp(prefix="r5_"))
os.environ["NQPANEL_STATE_DIR"] = str(_tmp / "state"); os.environ["NQPANEL_NT_DIR"] = str(_tmp / "NT")
from nqpanel import ingest as I, dayplan as DP, verify as V          # noqa: E402
from nqpanel.store import Store                                      # noqa: E402

STATE = dict(eq=25300.5, un=0, start=25000, thr=24400, peak=25400, day0=25100, best=250, mode="Eval", preset="Lucid25K", profile="Ultra", pos=0,
             paused=False, status="ok", target=1250, payout_at=0, dd=1000, contracts=1, sim=True, spos=0, qty=1, q_mom1030=1, q_cpi09=1)
START = dict(instrument="MNQ 03-27", profile="Ultra", contracts=1, mode="Eval", preset="Lucid25K", start=25000, dd=1000, target=1250, payout_at=0, sim=True)
TRADE = dict(sig="ORB60", dir=1, qty=1, in_px=21500.25, out_px=21520.25, pnl=38.1, comm=1.9, in_et="2026-12-08 10:05:00",
             out_et="2026-12-08 10:40:00", exit="Profit target", hist=False)


def line(t, ev, acct="SIM-1", **body):
    return json.dumps({"t": t, "ev": ev, "acct": acct, "bar": t[:10] + " " + t[11:16], **body}, separators=(",", ":"))


class Env:
    def __init__(self, name):
        self.root = _tmp / name
        self.nt = self.root / "NT"
        (self.nt / I.TELE_DIR).mkdir(parents=True)
        self.store = Store(self.root / "db.sqlite")

    def write(self, lines, name="SIM-1_20261208.jsonl", mode="a"):
        with open(self.nt / I.TELE_DIR / name, mode, encoding="utf-8", newline="") as f:
            f.write("".join(l + "\n" for l in lines))

    def scan(self):
        return I.scan(self.store, self.nt)

    def plan(self, iso):
        return DP.build(self.store, now=I.parse_utc(iso))

    def status(self, iso, *sigs):
        p = self.plan(iso)
        st = {r["sig"]: r["status"] for r in p["rows"]}
        return {s: st.get(s) for s in sigs}, [f["title"] for f in p["flags"] if f["level"] != "info" or "virtual" in f["title"]], p["unexpected"]


def beats(day="2026-12-08", h0=7 * 60 + 30, h1=16 * 60 + 30, **extra):
    """Un latido plano cada 5 minutos (hora UTC)."""
    return [line(f"{day}T{m // 60:02d}:{m % 60:02d}:01Z", "state", **{**STATE, **extra}) for m in range(h0, h1 + 1, 5)]
