"""C: base tomada por otro programa -> ¿qué pasa con el botón Pausar (/api/pause)?"""
from h import *
import time, sqlite3
from fastapi.testclient import TestClient
from nqpanel.app import create_app
st = store()
write([line("2026-12-09T15:00:00Z", "state", **STATE)])
app = create_app(st, token="tok", background=True)
with TestClient(app, base_url="http://127.0.0.1:8765", raise_server_exceptions=False) as c:
    H = {"X-NQPanel-Token": "tok"}
    time.sleep(1.0)
    print("estado normal: /api/state", c.get("/api/state", headers=H).status_code, flush=True)
    other = sqlite3.connect(str(st.path), timeout=1); other.execute("BEGIN IMMEDIATE"); other.execute("INSERT INTO settings (key,value) VALUES ('x','1')")
    write([line("2026-12-09T15:05:00Z", "state", **STATE)], mode="a")
    time.sleep(5.0)                         # el hilo de lectura ya está esperando la base
    t0 = time.time()
    r = c.post("/api/pause", headers=H, json={"reason": "prueba"})
    dt = time.time() - t0
    print(f"POST /api/pause con la base tomada: HTTP {r.status_code} en {dt:.1f} s | cuerpo: {r.text[:120]!r}", flush=True)
    print("¿existe el archivo de pausa?", (NT / "pause_trading.txt").exists(), flush=True)
    other.rollback(); other.close()
done()
