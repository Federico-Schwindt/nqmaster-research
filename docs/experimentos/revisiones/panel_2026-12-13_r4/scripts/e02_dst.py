"""E: 'Hora de Nueva York' en los cambios de horario. et_from_utc / utc_ms_from_et contra la base de zonas (America/New_York), minuto a minuto,
2026-01-01 a 2027-12-31, solo con el mercado abierto (market_open)."""
from h import *
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
NY = ZoneInfo("America/New_York")
t = datetime(2026, 1, 1, tzinfo=timezone.utc); end = datetime(2028, 1, 1, tzinfo=timezone.utc)
bad_open = bad_closed = n = 0; first = None
while t < end:
    ms = int(t.timestamp() * 1000)
    ref = t.astimezone(NY).replace(tzinfo=None)
    got = G.et_from_utc(t)
    back = G.utc_ms_from_et(ref.strftime("%Y-%m-%d %H:%M:%S"))
    if got != ref or back != ms:
        if G.market_open(ms):
            bad_open += 1; first = first or (t, ref, got, back - ms)
        else: bad_closed += 1
    n += 1; t += timedelta(minutes=1)
print(f"minutos probados: {n} | diferencias con el mercado abierto: {bad_open} | con el mercado cerrado (hora repetida del domingo): {bad_closed}", first or "")
for d in ("2026-03-08 18:30:00", "2026-03-09 09:45:00", "2026-11-01 18:30:00", "2026-11-02 09:45:00", "2027-03-14 18:30:00", "2027-03-15 09:45:00"):
    ms = G.utc_ms_from_et(d); print("  ", d, "ET ->", datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "| base de zonas:", datetime.strptime(d, "%Y-%m-%d %H:%M:%S").replace(tzinfo=NY).astimezone(timezone.utc).strftime("%H:%M UTC"))
done()
