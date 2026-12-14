"""Cross-file dedupe of _insert_trade: can a REAL trade be dropped / can a duplicate still get in?"""
import shutil
from _h import *

st = store()
n = lambda: st.q("SELECT COUNT(*) AS n, ROUND(SUM(pnl),2) AS p FROM trades")[0]
rows = lambda: [(r["src"], r["sig"], r["pnl"]) for r in st.q("SELECT src, sig, pnl FROM trades ORDER BY id")]

print("== A. Playback / Sim replay: the SAME market day replayed on two different PC days (file name = PC date, in_et = replay time)")
T = dict(TRADE, in_et="2026-10-13 10:05:00", out_et="2026-10-13 10:40:00")
write([line("2026-12-12T15:40:01Z", "trade", acct="Playback101", **T)], name="Playback101_20261212.jsonl")
write([line("2026-12-13T18:10:01Z", "trade", acct="Playback101", **T)], name="Playback101_20261213.jsonl")
s = I.scan(st, NT); print("   scan trades:", s["trades"], "| in base:", n(), "| events 'trade':", st.q("SELECT COUNT(*) AS n FROM events WHERE ev='trade'")[0]["n"])
print("   same replay twice on the SAME PC day (one file):")
write([line("2026-12-14T15:40:01Z", "trade", acct="Playback101", **dict(T, sig="MOM11")), line("2026-12-14T19:40:01Z", "trade", acct="Playback101", **dict(T, sig="MOM11"))], name="Playback101_20261214.jsonl")
s = I.scan(st, NT); print("   scan trades:", s["trades"], "->", rows())

print("== B. shrunk original + a valid-named copy: OLD rows are excluded from `other`")
st.x("DELETE FROM trades"); st.x("DELETE FROM events"); st.x("DELETE FROM files")
for p in (NT / "nqmaster_telemetry").glob("*"): p.unlink()
write([line("2026-12-09T07:30:01Z", "state", **STATE), line("2026-12-09T15:40:01Z", "trade", **TRADE)])
I.scan(st, NT); print("   after original:", n())
shutil.copy(tele(), tele("Copia de SIM-1_20261209.jsonl"))          # Windows XP/7 style name; matches ^.+_\d{8}\.jsonl$
s = I.scan(st, NT); print("   after 'Copia de ...' (valid name):", n(), "skipped:", s["skipped"], "events:", s["events"], "| events total", st.q("SELECT COUNT(*) AS n FROM events")[0]["n"])
write([line("2026-12-09T07:30:01Z", "state", **STATE)])              # the original is replaced by a shorter one (trade gone from the file)
I.scan(st, NT); print("   original shrunk:", rows())
tele("Copia de SIM-1_20261209.jsonl").write_text(tele("Copia de SIM-1_20261209.jsonl").read_text()[:0])   # copy emptied ...
I.scan(st, NT)
write([line("2026-12-09T15:40:01Z", "trade", **TRADE)], name="Copia de SIM-1_20261209.jsonl")               # ... and rewritten: re-read
I.scan(st, NT); print("   copy re-read:", rows(), n())

print("== C. a copy read BEFORE the original gets the trades; the copy is then deleted and the original shrinks")
st.x("DELETE FROM trades"); st.x("DELETE FROM events"); st.x("DELETE FROM files")
for p in (NT / "nqmaster_telemetry").glob("*"): p.unlink()
write([line("2026-12-09T07:30:01Z", "state", **STATE), line("2026-12-09T15:40:01Z", "trade", **TRADE)])
shutil.copy(tele(), tele("A_copia_20261209.jsonl"))
I.scan(st, NT); print("   ", rows())

print("== D. warn events duplicated by a valid-named copy (alert 'avisos' counts them twice)")
st.x("DELETE FROM trades"); st.x("DELETE FROM events"); st.x("DELETE FROM files")
for p in (NT / "nqmaster_telemetry").glob("*"): p.unlink()
write([line("2026-12-09T07:30:01Z", "state", **STATE), line("2026-12-09T14:41:00Z", "warn", id="x", msg="Order rejected"), line("2026-12-09T14:40:01Z", "trade", **TRADE)])
shutil.copy(tele(), tele("SIM-1_20261209_20261209.jsonl"))
I.scan(st, NT)
print("    events:", [(e["ev"], e["src"]) for e in st.q("SELECT ev, src FROM events ORDER BY id")])
print("    alerts:", [(a["code"], a["title"]) for a in OV.build_overview(st, WED_10ET)["alerts"] if a["code"] in ("avisos", "copias")])
dp = DP.build(st, now=WED_10ET)
print("    dayplan traded:", dp["traded"])
done()
