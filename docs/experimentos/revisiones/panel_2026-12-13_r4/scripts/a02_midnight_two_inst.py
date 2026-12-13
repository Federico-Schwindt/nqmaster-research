"""A (2): dos instancias en la misma cuenta toman la misma operación; una escribe el cierre a las 23:59:59 locales (archivo del día D) y la otra
a las 00:00:01 (archivo D+1, PC en UTC-3). Son dos operaciones reales (2 contratos en la cuenta): esperado 2."""
from h import *
T = dict(TRADE, in_et="2026-12-09 21:30:00", out_et="2026-12-09 21:59:58")
st = store("a02.sqlite")
write([line("2026-12-10T02:59:59Z", "trade", **T)], "SIM-1_20261209.jsonl")
write([line("2026-12-10T03:00:01Z", "trade", **T)], "SIM-1_20261210.jsonl")
I.scan(st, NT)
print("operaciones guardadas:", st.q("SELECT COUNT(*) n FROM trades")[0]["n"], "(esperado 2) | src:", [r["src"] for r in st.q("SELECT src FROM trades")])
done()
