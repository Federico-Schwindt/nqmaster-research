"""Generador de sesiones de telemetría "como las escribe NQMaster" para probar el verificador y el plan del día.
Una instancia = una línea de tiempo en hora ET (diciembre: UTC-5). Fotos: al cierre de cada minuto (segundo :02) si cambió la clave
o pasaron 300 s (55 s con posición), como TeleState()."""
import json
from datetime import datetime, timedelta, timezone

class Inst:
    def __init__(self, acct="SIM-1", sim=True, mode="Eval", preset="Lucid25K", start=25000.0, eq=25000.0, peak=25000.0, dd=1000.0, utc_off=5):
        self.acct, self.sim, self.mode, self.preset, self.start, self.eq, self.peak, self.dd = acct, sim, mode, preset, start, eq, peak, dd
        self.pos = self.spos = 0; self.un = 0.0; self.paused = False; self.day0 = eq; self.off = utc_off
        self.lines = []            # (utc datetime, seq, json text)
        self._last_key = None; self._last_at = None; self._seq = 0
    def _utc(self, et): return datetime.strptime(et, "%Y-%m-%d %H:%M:%S") + timedelta(hours=self.off)
    def _emit(self, et, ev, **body):
        u = self._utc(et); self._seq += 1
        row = {"t": u.strftime("%Y-%m-%dT%H:%M:%SZ"), "ev": ev, "acct": self.acct, "bar": et[:16], **body}
        self.lines.append((u, self._seq, json.dumps(row, separators=(",", ":"))))
    def start_ev(self, et):
        self._emit(et, "start", instrument="MNQ 03-27", profile="Ultra", contracts=1, mode=self.mode, preset=self.preset, start=self.start, dd=self.dd, target=1250, payout_at=0, sim=self.sim)
        self._last_key = None
    def state(self, et, force=False):
        key = (self.pos, self.spos, self.paused, round(self.eq))
        u = self._utc(et)
        lim = 55 if (self.pos or self.spos) else 300
        if not force and key == self._last_key and self._last_at is not None and (u - self._last_at).total_seconds() < lim: return
        self._last_key, self._last_at = key, u
        thr = self.peak - self.dd
        self._emit(et, "state", eq=round(self.eq, 2), un=round(self.un, 2), start=self.start, thr=thr, peak=self.peak, day0=self.day0, best=0, mode=self.mode, preset=self.preset,
                   profile="Ultra", pos=self.pos, paused=self.paused, status="trading", target=1250, payout_at=0, dd=self.dd, contracts=1, sim=self.sim, spos=self.spos, qty=1, q_mom1030=4, q_cpi09=4)
    def beats(self, et_from, et_to):
        """fotos al cierre de cada minuto entre dos horas ET (incluidas), según la regla de cadencia"""
        t = datetime.strptime(et_from, "%Y-%m-%d %H:%M:%S").replace(second=2); end = datetime.strptime(et_to, "%Y-%m-%d %H:%M:%S")
        if t < datetime.strptime(et_from, "%Y-%m-%d %H:%M:%S"): t += timedelta(minutes=1)
        while t <= end:
            self.state(t.strftime("%Y-%m-%d %H:%M:%S")); t += timedelta(minutes=1)
    def fill(self, et, sig, d=1, qty=1, px=21500.25, hist=False, pos=None, spos=None):
        self._emit(et, "fill", sig=sig, dir=d, qty=qty, px=px, hist=hist)
        self.spos += d * qty if spos is None else 0
        if spos is not None: self.spos = spos
        if pos is not None: self.pos = pos
        elif not hist: self.pos += d * qty
    def close(self, et, sig, in_et, pnl, comm=1.9, qty=1, d=1, hist=False, write_at=None, cash=None, exit_ev=True, pos=0, spos=0):
        """cierre: evento exit en `et`, posición plana, y el evento trade al cierre del minuto (o en write_at)"""
        if exit_ev: self._emit(et, "exit", sig=sig, name="Profit target" if pnl > 0 else "Stop loss", qty=qty, px=21520.25)
        self.pos, self.spos = pos, spos
        w = write_at or (datetime.strptime(et, "%Y-%m-%d %H:%M:%S").replace(second=2) + timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M:%S")
        if (self.sim or not hist): self.eq += pnl if cash is None else cash
        self._emit(w, "trade", sig=sig, dir=d, qty=qty, in_px=21500.25, out_px=21520.25, pnl=pnl, comm=comm, in_et=in_et, out_et=et, exit="Profit target" if pnl > 0 else "Stop loss", hist=hist)
    def warn(self, et, id_, msg): self._emit(et, "warn", id=id_, msg=msg)

def dump(nt, *insts):
    """escribe los archivos <cuenta>_<yyyyMMdd local>.jsonl (PC en UTC-3: Argentina) mezclando las instancias por hora"""
    files = {}
    rows = sorted((l for i in insts for l in [(u, n, s, i.acct) for u, n, s in i.lines]), key=lambda r: (r[0], r[1]))
    for u, _, s, acct in rows:
        files.setdefault(f"{acct}_{(u - timedelta(hours=3)).strftime('%Y%m%d')}.jsonl", []).append(s)
    d = nt / "nqmaster_telemetry"; d.mkdir(parents=True, exist_ok=True)
    for name, ls in files.items():
        with open(d / name, "a", encoding="utf-8", newline="") as f: f.write("".join(x + "\n" for x in ls))
    return sorted(files)
