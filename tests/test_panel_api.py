"""Servidor del panel local (nqpanel/app.py): acceso, alcance de cada ruta y la tarea de fondo. Necesita fastapi + httpx.

Lo que estos tests fijan:
- sin el token no se lee ni se cambia nada; con un Host que no es esta PC, tampoco (una página web cualquiera no puede hablarle al panel);
- lo único que el servidor escribe en la carpeta de NinjaTrader es el archivo de pausa;
- la caja fuerza el signo de cada movimiento, los ajustes se validan y los internos no se pueden pisar por la API;
- la tarea de fondo no se cae si la lectura o el supervisor fallan.
"""
import json, os, unittest
from pathlib import Path
from unittest import mock

try:
    import fastapi, httpx  # noqa: F401
    from fastapi.testclient import TestClient
    HAS_API = True
except ImportError:                                    # el panel es opcional en la nube: sin sus dependencias, estos tests se saltean
    HAS_API = False

from tests.test_panel import CSV_US, GOOD, PanelCase, STATE, TRADE, WED_10ET, line

from nqpanel import ingest as I, settings as ST, supervisor as SUP
from nqpanel.config import nt_dir

TOKEN = "token-de-prueba-0123456789"


@unittest.skipUnless(HAS_API, "sin fastapi / httpx")
class ApiCase(PanelCase):
    def setUp(self):
        super().setUp()
        from nqpanel import app as A
        self.A = A
        self.day(); I.scan(self.store, self.nt)
        self.app = A.create_app(self.store, token=TOKEN, background=False, allowed_hosts=("testserver",))
        self.c = TestClient(self.app, headers={"X-NQPanel-Token": TOKEN})
        self.addCleanup(self.c.close)

    def files(self):
        return sorted(str(p.relative_to(self.nt)) for p in self.nt.rglob("*") if p.is_file())


class Access(ApiCase):
    GETS = ("state", "equity", "calendar", "trades", "modules", "campaign", "events", "graph", "supervisor", "settings")

    def test_token_is_required_everywhere(self):
        anon = TestClient(self.app)
        for path in self.GETS:
            self.assertEqual(anon.get(f"/api/{path}").status_code, 401, path)
            self.assertEqual(anon.get(f"/api/{path}", headers={"X-NQPanel-Token": TOKEN[:-1] + "x"}).status_code, 401, path)
            self.assertEqual(self.c.get(f"/api/{path}").status_code, 200, path)
        for path in ("pause", "resume", "ledger", "settings", "import", "supervisor/run", "nt_dir"):
            self.assertEqual(anon.post(f"/api/{path}", json={}).status_code, 401, path)
        self.assertEqual(anon.delete("/api/ledger/1").status_code, 401)
        self.assertEqual(anon.get("/api/state", params={"token": TOKEN}).status_code, 401)       # el token no viaja en la URL
        self.assertFalse((self.nt / "pause_trading.txt").exists())

    def test_foreign_host_is_refused(self):
        for host in ("evil.example", "evil.example:8765", "127.0.0.1.evil.example", "192.168.1.20:8765", ""):
            r = self.c.get("/api/state", headers={"host": host})
            self.assertEqual(r.status_code, 403, host)
            self.assertEqual(self.c.get("/", headers={"host": host}).status_code, 403, host)
        for host in ("127.0.0.1:8765", "localhost:8765", "localhost", "[::1]:8765"):
            self.assertEqual(self.c.get("/api/state", headers={"host": host}).status_code, 200, host)

    def test_no_cross_origin_access(self):
        r = self.c.get("/api/state", headers={"Origin": "http://evil.example"})
        self.assertNotIn("access-control-allow-origin", {k.lower() for k in r.headers})
        pre = TestClient(self.app).options("/api/pause", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
        self.assertGreaterEqual(pre.status_code, 400)
        self.assertNotIn("access-control-allow-origin", {k.lower() for k in pre.headers})

    def test_page_and_headers(self):
        r = TestClient(self.app).get("/")                                # la página carga sin token; los datos no
        self.assertEqual(r.status_code, 200)
        self.assertIn("NQMASTER", r.text); self.assertNotIn(TOKEN, r.text)
        csp = r.headers["content-security-policy"]
        self.assertIn("default-src 'self'", csp); self.assertIn("script-src 'self'", csp); self.assertIn("frame-ancestors 'none'", csp)
        self.assertEqual(r.headers["x-content-type-options"], "nosniff")
        self.assertEqual(self.c.get("/api/state").headers["cache-control"], "no-store")
        for path in ("/docs", "/redoc", "/openapi.json", "/../nqpanel/store.py", "/api/inexistente"):
            self.assertIn(self.c.get(path).status_code, (401, 404), path)

    def test_token_file(self):
        with mock.patch.dict(os.environ, {"NQPANEL_TOKEN": "  del-entorno-0123456789  "}):
            self.assertEqual(self.A.resolve_token(self.store), ("del-entorno-0123456789", "env"))
        tok, origin = self.A.resolve_token(self.store)
        self.assertEqual(origin, "generado"); self.assertGreaterEqual(len(tok), 24)
        self.assertEqual(self.A.resolve_token(self.store), (tok, "archivo"))
        (self.store.path.parent / "panel_token").write_text("corto", encoding="utf-8")           # un archivo dañado no deja el panel con un token débil
        tok2, origin2 = self.A.resolve_token(self.store)
        self.assertEqual(origin2, "generado"); self.assertNotEqual(tok2, "corto")


class Views(ApiCase):
    def test_state(self):
        s = self.c.get("/api/state").json()
        a = s["accounts"][0]
        self.assertEqual((a["account"], a["mode"], a["trades"]["n"], a["trades"]["pnl"]), ("SIM-1", "Eval", 1, 38.1))
        self.assertAlmostEqual(a["cushion"], 938.6)
        self.assertEqual((s["live"]["nt_ok"], s["live"]["paused"], s["demo"], s["llm"]["backend"], s["llm"]["can_pause"]), (True, False, False, "off", False))
        self.assertEqual(len({k.split(" | ")[0] for k in s["seat"]["r"]}), 3)
        self.assertNotIn(TOKEN, json.dumps(s))

    def test_equity_calendar_trades(self):
        e = self.c.get("/api/equity", params={"account": "SIM-1"}).json()
        self.assertEqual((e["kind"], [p[1] for p in e["points"]], [p[1] for p in e["floor"]]), ("saldo", [25300.5, 25338.6], [24400.0, 24400.0]))
        e = self.c.get("/api/equity").json()                             # todas las cuentas: P&L cerrado acumulado
        self.assertEqual((e["kind"], [p[1] for p in e["points"]]), ("cerrado", [0.0, 38.1]))
        self.assertEqual(self.c.get("/api/equity", params={"account": "NO-EXISTE"}).status_code, 404)
        cal = self.c.get("/api/calendar").json()
        self.assertEqual((cal["month"], cal["total_pnl"], cal["trades"], cal["win_days"], cal["days"][0]["date"]), ("2026-12", 38.1, 1, 1, "2026-12-09"))
        t = self.c.get("/api/trades", params={"sig": "ORB60", "limit": 5}).json()
        self.assertEqual((t["total"], t["rows"][0]["exit_name"]), (1, "Profit target"))
        self.assertEqual(self.c.get("/api/trades", params={"sig": "x' OR 1=1 --"}).json()["total"], 0)
        self.assertEqual(self.c.get("/api/trades", params={"limit": -5, "offset": -3}).status_code, 200)

    def test_modules_campaign_graph_events(self):
        m = self.c.get("/api/modules").json()
        self.assertEqual(m["live"]["rows"][0]["sig"], "ORB60")
        self.assertGreaterEqual(len(m["reference"]), 20)
        c = self.c.get("/api/campaign").json()
        self.assertEqual(c["seat"]["id"], c["chosen"]); self.assertGreater(len(c["candidates"]), 10); self.assertIsNone(c["progress"])
        g = self.c.get("/api/graph").json()
        self.assertGreater(len(g["nodes"]), 50); self.assertGreater(len(g["edges"]), 100)
        ev = self.c.get("/api/events", params={"level": "avisos"}).json()["rows"]
        self.assertEqual([e["message"] for e in ev], ["Order rejected by broker"])
        self.assertEqual(len(self.c.get("/api/events", params={"limit": 2}).json()["rows"]), 2)

    def test_dayplan(self):
        p = self.c.get("/api/dayplan").json()
        self.assertEqual(len(p["rows"]), 23); self.assertEqual(p["account"], "SIM-1")
        self.assertTrue(all(r["rule"] and r["grade"] and r["status"] for r in p["rows"]))
        self.assertEqual(self.c.get("/api/dayplan", params={"account": "SIM-1"}).json()["account"], "SIM-1")
        self.assertEqual(self.c.get("/api/dayplan", params={"account": "NO-EXISTE"}).status_code, 404)
        from fastapi.testclient import TestClient
        self.assertEqual(TestClient(self.app).get("/api/dayplan").status_code, 401)

    def test_json_is_strict(self):
        self.assertEqual(self.A._clean({"a": float("nan"), "b": [float("inf"), 1.5], 3: (None,)}), {"a": None, "b": [None, 1.5], "3": [None]})


class Control(ApiCase):
    def test_malformed_bodies_are_a_client_error(self):
        raw = {"X-NQPanel-Token": TOKEN, "content-type": "application/json"}
        for path in ("ledger", "settings", "import", "nt_dir", "pause", "supervisor/run"):
            for body in ("{no es json", "[1,2]", '"texto"', "12"):
                r = self.c.post(f"/api/{path}", content=body, headers=raw)
                self.assertEqual(r.status_code, 400, f"{path} {body!r}: {r.text}")
        self.assertFalse((self.nt / "pause_trading.txt").exists())                   # un cuerpo roto no pausa nada
        self.assertEqual(self.c.post("/api/pause").status_code, 200)                 # sin cuerpo sigue valiendo

    def test_resume_never_deletes_anything_but_a_pause_note(self):
        prop = self.nt / "nqmaster_prop_SIM-1.txt"; prop.write_text("25400.00;20261209;25100.00;250.00", encoding="utf-8")
        for name in ("nqmaster_prop_SIM-1.txt", "Config.xml", "db.sqlite"):
            self.assertEqual(self.c.post("/api/settings", json={"key": "pause_file", "value": name}).status_code, 422, name)
        for saved in ("nqmaster_prop_SIM-1.txt", "pausa", "../afuera.txt"):          # un ajuste mal guardado por una versión anterior
            self.store.set("pause_file", saved)
            self.assertEqual(self.c.post("/api/resume").status_code, 200, saved)     # no bloquea: vale el nombre de fábrica
            self.assertEqual(self.c.post("/api/pause", json={}).status_code, 200, saved)
            self.assertEqual(sorted(p.name for p in self.nt.iterdir() if p.is_file()), ["nqmaster_prop_SIM-1.txt", "pause_trading.txt"], saved)
            self.assertIn("archivo_pausa", {a["code"] for a in self.c.get("/api/state").json()["alerts"]})      # y se avisa que el nombre guardado no sirve
            self.assertEqual(self.c.post("/api/resume").status_code, 200, saved)
            self.assertEqual(prop.read_text(encoding="utf-8"), "25400.00;20261209;25100.00;250.00")            # el archivo de la cuenta, intacto
            self.assertFalse((self.tmp / "afuera.txt").exists())
        self.store.set("pause_file", "pause_trading.txt")
        self.assertNotIn("archivo_pausa", {a["code"] for a in self.c.get("/api/state").json()["alerts"]})
        big = self.nt / "pause_trading.txt"; big.write_text("x" * 10_000, encoding="utf-8")          # un archivo grande con ese nombre no es una nota de pausa
        r = self.c.post("/api/resume")
        self.assertEqual(r.status_code, 409); self.assertIn("no parece un archivo de pausa", r.json()["detail"]); self.assertTrue(big.exists())

    def test_pause_shows_whether_the_strategy_took_it(self):
        now = self.A.now_ms()
        iso = lambda ms: __import__("datetime").datetime.fromtimestamp(ms / 1000, __import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        name = "SIM-9_" + iso(now)[:10].replace("-", "") + ".jsonl"
        self.assertEqual(self.c.post("/api/pause", json={"reason": "prueba"}).status_code, 200)
        os.utime(self.nt / "pause_trading.txt", ((now - 600_000) / 1000, (now - 600_000) / 1000))     # creado hace 10 minutos
        self.write([line(iso(now - 60_000), "state", acct="SIM-9", **{**STATE, "paused": False})], name=name)
        I.scan(self.store, self.nt)
        live = self.c.get("/api/state").json()
        self.assertEqual(live["live"]["pause_ack"]["no"], ["SIM-9"])
        with mock.patch("nqpanel.guard.market_open", return_value=True):
            codes = {a["code"]: a["level"] for a in self.c.get("/api/state").json()["alerts"]}
        self.assertEqual(codes.get("pausa_no_tomada"), "error")
        self.write([line(iso(now - 30_000), "state", acct="SIM-9", **{**STATE, "paused": True})], name=name, mode="a")
        I.scan(self.store, self.nt)
        st = self.c.get("/api/state").json()
        self.assertEqual((st["live"]["pause_ack"]["yes"], st["live"]["pause_ack"]["no"]), (["SIM-9"], []))
        self.assertNotIn("pausa_no_tomada", {a["code"] for a in st["alerts"]})
        self.assertEqual(self.c.post("/api/resume").status_code, 200)
        st = self.c.get("/api/state").json()                             # recién reanudado: la última foto todavía dice "en pausa" y no es una pausa ajena
        self.assertEqual(st["live"]["pause_ack"]["foreign"], []); self.assertNotIn("pausa_ajena", {a["code"] for a in st["alerts"]})
        self.store.set("pause_seen_ts", now - 400_000)                   # el panel dejó de ver su archivo hace rato y la estrategia sigue diciendo "en pausa"
        self.write([line(iso(now - 10_000), "state", acct="SIM-9", **{**STATE, "paused": True, "eq": 25301})], name=name, mode="a")
        I.scan(self.store, self.nt)
        st = self.c.get("/api/state").json()
        self.assertEqual(st["live"]["pause_ack"]["foreign"], ["SIM-9"]); self.assertIn("pausa_ajena", {a["code"] for a in st["alerts"]})

    def test_pause_and_resume_touch_only_the_pause_file(self):
        before = self.files()
        r = self.c.post("/api/pause", json={"reason": "noticia a las 14:00"})
        self.assertEqual(r.json(), {"paused": True})
        self.assertEqual(sorted(set(self.files()) - set(before)), ["pause_trading.txt"])
        self.assertIn("noticia a las 14:00", (self.nt / "pause_trading.txt").read_text(encoding="utf-8"))
        s = self.c.get("/api/state").json()
        self.assertTrue(s["live"]["paused"]); self.assertIn("pausa", {a["code"] for a in s["alerts"]})
        self.assertEqual(self.c.post("/api/resume").json(), {"paused": False})
        self.assertEqual(self.files(), before)
        acts = [d["action"] for d in self.store.q("SELECT action FROM decisions WHERE actor='human' ORDER BY id")]
        self.assertEqual(acts, ["pausar", "reanudar"])
        self.assertEqual(self.c.post("/api/pause").status_code, 200)     # sin cuerpo también vale

    def test_pause_file_name_follows_the_setting(self):
        self.assertEqual(self.c.post("/api/settings", json={"key": "pause_file", "value": "alto.txt"}).status_code, 200)
        self.c.post("/api/pause", json={})
        self.assertTrue((self.nt / "alto.txt").exists()); self.assertFalse((self.nt / "pause_trading.txt").exists())
        for bad in ("..\\..\\Windows\\x.txt", "../x.txt", "sub/x.txt", "C:\\x.txt"):
            self.assertEqual(self.c.post("/api/settings", json={"key": "pause_file", "value": bad}).status_code, 422, bad)

    def test_pause_warns_when_the_saved_file_name_is_not_valid(self):
        self.store.set("pause_file", "pausa")                            # guardado por una versión anterior: hoy no pasa la validación
        r = self.c.post("/api/pause", json={}).json()
        self.assertTrue(r["paused"]); self.assertIn("pause_trading.txt", r["warning"]); self.assertIn("PauseFile", r["warning"])
        self.assertTrue((self.nt / "pause_trading.txt").exists())        # la pausa se creó igual, con el nombre de fábrica
        self.c.post("/api/resume"); self.store.set("pause_file", "alto.txt")
        self.assertEqual(self.c.post("/api/pause", json={}).json(), {"paused": True})

    def test_pause_without_folder(self):
        with mock.patch.dict(os.environ, {"NQPANEL_NT_DIR": str(self.tmp / "no existe")}):
            self.assertEqual(self.c.post("/api/pause", json={}).status_code, 409)
            self.assertFalse(self.c.get("/api/state").json()["live"]["nt_ok"])

    def test_ledger_signs(self):
        add = lambda **b: self.c.post("/api/ledger", json=b)
        self.assertEqual(add(date="2026-12-01", kind="eval", amount=89).status_code, 200)          # una compra siempre resta
        self.assertEqual(add(date="2026-12-20", kind="cobro", amount=-800).status_code, 200)       # un cobro siempre suma
        self.assertEqual(add(date="2026-12-21", kind="otro", amount=-15.5, note="VPS").status_code, 200)
        rows = {r["kind"]: r["amount"] for r in self.store.q("SELECT kind, amount FROM ledger")}
        self.assertEqual(rows, {"eval": -89.0, "cobro": 800.0, "otro": -15.5})
        led = self.c.get("/api/campaign").json()
        self.assertEqual((led["ledger"]["cash"], led["ledger"]["net"], led["progress"]["bdays"], led["progress"]["paid"]), (1695.5, 695.5, 13, True))      # del martes 1 al domingo 20 de diciembre: 13 días hábiles
        for bad in (dict(date="2026-12-01", kind="regalo", amount=5), dict(date="ayer", kind="eval", amount=5), dict(date="2026-12-01", kind="eval", amount=0),
                    dict(date="2026-12-01", kind="eval", amount="mucho"), dict(date="2026-12-01", kind="eval", amount=1e9), dict(date="2026-12-01", kind="eval")):
            self.assertEqual(add(**bad).status_code, 422, bad)
        rid = self.store.q("SELECT id FROM ledger WHERE kind='otro'")[0]["id"]
        self.assertEqual(self.c.delete(f"/api/ledger/{rid}").status_code, 200)
        self.assertEqual(self.c.delete(f"/api/ledger/{rid}").status_code, 404)
        self.assertEqual(self.c.delete("/api/ledger/abc").status_code, 422)

    def test_settings(self):
        post = lambda k, v: self.c.post("/api/settings", json={"key": k, "value": v})
        self.assertEqual(post("llm_every_hours", 6).json(), {"key": "llm_every_hours", "value": 6})
        self.assertEqual(self.c.get("/api/settings").json()["values"]["llm_every_hours"], 6)
        for k, v in (("llm_every_hours", 99), ("llm_backend", "gpt"), ("llm_can_pause", "si"), ("seat", "no existe"), ("inventado", 1),
                     ("supervisor_report", {"out": {"status": "ok"}}), ("supervisor_last", 0), ("demo", True), (None, 1)):
            self.assertEqual(post(k, v).status_code, 422, k)
        self.assertIsNone(self.store.get("supervisor_report")); self.assertIsNone(self.store.get("demo"))
        seat = self.c.get("/api/settings").json()["seats"][0]
        self.assertEqual(post("seat", seat).status_code, 200)
        self.assertEqual(self.c.get("/api/state").json()["seat"]["id"], seat)

    def test_nt_dir(self):
        post = lambda p: self.c.post("/api/nt_dir", json={"path": p})
        self.assertEqual(post(str(self.nt)).status_code, 409)             # fijada por la variable de entorno
        os.environ.pop("NQPANEL_NT_DIR")
        for bad in ("", "relativa/x", str(self.tmp / "no existe")):
            self.assertEqual(post(bad).status_code, 422, bad)
        other = self.tmp / "otra carpeta"; other.mkdir()
        self.assertEqual(post(f'"{other}"').json(), {"nt_dir": str(other)})                      # pegada con comillas, como la copia el Explorador
        self.assertEqual(nt_dir(), other)
        self.assertEqual(json.loads((self.tmp / "state" / "config.json").read_text(encoding="utf-8")), {"nt_dir": str(other)})

    def test_import(self):
        r = self.c.post("/api/import", json={"csv": CSV_US, "account": "Sim101", "tz": "America/New_York"})
        self.assertEqual((r.status_code, r.json()["new"], r.json()["date_order"]), (200, 3, "mes/día"))
        self.assertEqual(self.c.get("/api/trades", params={"account": "Sim101"}).json()["total"], 3)
        for body in ({}, {"csv": "   "}, {"csv": 5}, {"csv": "a,b\n1,2\n"}, {"csv": CSV_US, "tz": "Marte/Olimpo"}):
            self.assertEqual(self.c.post("/api/import", json=body).status_code, 422, body)


class BusyDatabase(ApiCase):
    """r4: la base tomada por otro programa (otra ventana del panel, `nqpanel ingest`, un visor de SQLite). Una segunda conexión real la toma."""

    def hold(self):
        import sqlite3
        other = sqlite3.connect(str(self.store.path), isolation_level=None, timeout=0); self.addCleanup(other.close)
        other.execute("BEGIN IMMEDIATE")
        return other

    def test_the_view_and_the_pause_keep_working(self):
        import time
        from nqpanel import store as S
        other = self.hold()
        try:
            t = time.monotonic(); r = self.c.get("/api/state")
            self.assertEqual(r.status_code, 200); self.assertLess(time.monotonic() - t, S.BUSY_S + 3)    # antes: hasta 59 s
            t = time.monotonic(); r = self.c.post("/api/pause", json={"reason": "prueba"})
            self.assertLess(time.monotonic() - t, 2 * S.BUSY_S + 3)                                      # antes: 87 s
            self.assertEqual(r.status_code, 200)                         # antes: 500, con la pausa puesta igual
            b = r.json()
            self.assertTrue(b["paused"]); self.assertIn("quedó puesta", b["warning"]); self.assertIn("No hace falta volver a pausar", b["warning"])
            self.assertTrue((self.nt / "pause_trading.txt").exists())
            r = self.c.get("/api/state")
            self.assertEqual(r.status_code, 200); self.assertTrue(r.json()["live"]["paused"])
            r = self.c.post("/api/settings", json={"key": "llm_every_hours", "value": 6})                 # un cambio que sí depende de la base
            self.assertEqual(r.status_code, 503); self.assertIn("ocupada por otro programa", r.json()["detail"])
            r = self.c.post("/api/resume")
            self.assertEqual(r.status_code, 200); self.assertFalse(r.json()["paused"]); self.assertIn("quedó quitada", r.json()["warning"])
            self.assertFalse((self.nt / "pause_trading.txt").exists())
        finally:
            other.execute("ROLLBACK")
        self.assertEqual(self.c.post("/api/pause", json={}).json(), {"paused": True})        # con la base libre, sin aviso
        self.assertEqual([d["action"] for d in self.store.q("SELECT action FROM decisions WHERE actor='human'")], ["pausar"])
        self.assertNotEqual(ST.load(self.store)["llm_every_hours"], 6)                       # el 503 no guardó nada

    def test_a_reader_pass_does_not_hold_the_panel(self):
        import time
        from nqpanel import store as S
        w = self.A.Worker(self.store)
        self.write([line("2026-12-09T16:00:01Z", "trade", **{**TRADE, "sig": "VW13", "out_et": "2026-12-09 11:00:00"})], mode="a")
        other = self.hold()
        try:
            t = time.monotonic(); w.tick()
            self.assertLess(time.monotonic() - t, 3 * S.BUSY_S + 3)     # antes: casi un minuto con el candado del panel tomado
            self.assertEqual(w.health["streak"], 1); self.assertIn("locked", w.health["error"])
        finally:
            other.execute("ROLLBACK")
        w.tick()
        self.assertEqual((w.health["streak"], w.health["error"]), (0, ""))
        self.assertEqual(self.c.get("/api/trades").json()["total"], 2)  # la operación que llegó con la base tomada entró en la pasada siguiente


class SupervisorApi(ApiCase):
    def test_off_dry_and_run(self):
        self.assertEqual(self.c.post("/api/supervisor/run", json={}).status_code, 409)             # apagado
        dry = self.c.post("/api/supervisor/run", json={"dry": True}).json()
        self.assertIn("SIM-1", dry["prompt"]); self.assertNotIn(TOKEN, json.dumps(dry))
        v = self.c.get("/api/supervisor").json()
        self.assertEqual((v["report"], v["settings"]["llm_backend"], v["next_due"]), (None, "off", None))
        self.assertEqual(set(v["engines"]), {"claude_code", "api_sdk", "api_key"})
        self.c.post("/api/settings", json={"key": "llm_backend", "value": "claude_code"})
        out = dict(GOOD, status="pausar", reason="prueba")
        with mock.patch.object(SUP, "call_claude_code", lambda prompt, model="": (dict(out), {"backend": "claude_code"})):
            r = self.c.post("/api/supervisor/run").json()
            self.assertEqual((r["applied"], r["out"]["status"]), (False, "pausar"))                # sin permiso no pausa
            self.assertFalse((self.nt / "pause_trading.txt").exists())
            self.c.post("/api/settings", json={"key": "llm_can_pause", "value": True})
            self.assertTrue(self.c.post("/api/supervisor/run").json()["applied"])
        self.assertTrue((self.nt / "pause_trading.txt").exists())
        v = self.c.get("/api/supervisor").json()
        self.assertEqual((v["report"]["out"]["status"], v["report"]["applied"]), ("pausar", True))
        self.assertEqual(self.c.get("/api/state").json()["llm"]["status"], "pausar")

    def test_one_review_at_a_time(self):
        self.c.post("/api/settings", json={"key": "llm_backend", "value": "claude_code"})
        self.assertTrue(self.app.state.worker.sup_lock.acquire(blocking=False))
        try:
            self.assertEqual(self.c.post("/api/supervisor/run").status_code, 409)
        finally:
            self.app.state.worker.sup_lock.release()

    def test_engine_failure_is_a_normal_answer(self):
        self.c.post("/api/settings", json={"key": "llm_backend", "value": "claude_code"})
        with mock.patch.object(SUP.shutil, "which", return_value=None):
            r = self.c.post("/api/supervisor/run")
        self.assertEqual(r.status_code, 200); self.assertIn("no encuentro", r.json()["error"])
        self.assertEqual(self.c.get("/api/state").status_code, 200)


class Background(ApiCase):
    def test_tick_reads_new_lines(self):
        w = self.A.Worker(self.store)
        self.write([line("2026-12-09T16:00:01Z", "trade", **{**TRADE, "sig": "VW13", "out_et": "2026-12-09 11:00:00"})], mode="a")
        w.tick()
        self.assertEqual(self.c.get("/api/trades").json()["total"], 2)
        self.assertIn("ingest", self.c.get("/api/state").json()["heartbeat"])

    def test_one_unreadable_file_is_not_a_stopped_reader(self):
        # r4: un solo archivo ilegible con el resto al día daba «Hace 40 s que ninguna lectura termina bien» (nivel error) para siempre
        from nqpanel import overview as OV
        w = self.A.Worker(self.store)
        self.write([line("2026-12-09T16:00:01Z", "state", **{**STATE, "acct": "SIM-2"})], name="SIM-2_20261209.jsonl")
        real = I._tail
        def tail(store, p, src):
            if "SIM-2" in p.name:
                raise OSError("permiso denegado")
            return real(store, p, src)
        with mock.patch.object(I, "_tail", side_effect=tail):
            for _ in range(3):
                w.tick()
            self.assertEqual((w.health["streak"], w.health["error"]), (0, ""))
            codes = {a["code"]: a["level"] for a in OV.build_overview(self.store)["alerts"]}
            self.assertEqual(codes.get("ingesta"), "warn"); self.assertNotIn("ingesta_parada", codes)       # queda el aviso, no el error
        with mock.patch.object(I, "_tail", side_effect=OSError("disco")):                 # ninguno se puede leer: eso sí es una lectura que falla
            w.tick()
            self.assertEqual(w.health["streak"], 1); self.assertIn("disco", w.health["error"])

    def test_a_full_or_broken_database_is_a_stopped_reader(self):
        # r5: con la base llena, de solo lectura o dañada, un archivo viejo ya leído contaba como «leído bien» y la salud decía que todo andaba
        import sqlite3
        w = self.A.Worker(self.store)
        self.write([line("2026-12-08T16:00:01Z", "state", **STATE)], name="SIM-1_20261208.jsonl")
        w.tick(); self.assertEqual(w.health["streak"], 0)                                 # los dos archivos leídos: el de ayer ya no tiene nada nuevo
        self.write([line("2026-12-09T16:05:01Z", "state", **STATE)])
        with mock.patch.object(I, "_tele_line", side_effect=sqlite3.OperationalError("database or disk is full")):
            w.tick()
        self.assertEqual(w.health["streak"], 1); self.assertIn("disk is full", w.health["error"])

    def test_tick_survives_failures(self):
        w = self.A.Worker(self.store)
        ST.apply(self.store, "llm_backend", "claude_code"); ST.apply(self.store, "llm_every_hours", 1)
        with mock.patch.object(I, "scan", side_effect=RuntimeError("disco lleno")), mock.patch.object(SUP, "run_once", side_effect=RuntimeError("se rompió")):
            w.tick()                                                     # no lanza
            w.wait_supervisor(5)
        hb = {r["component"]: json.loads(r["info"]) for r in self.store.q("SELECT component, info FROM heartbeat")}
        self.assertEqual((hb["ingest"]["ok"], hb["supervisor"]["ok"]), (False, False))
        self.assertFalse(w.sup_lock.locked())

    def test_the_reading_thread_never_dies(self):
        # r3: con la base tomada más de una pasada, el latido sin proteger terminaba el hilo y el panel quedaba congelado con el último "ok"
        import sqlite3, time
        w = self.A.Worker(self.store, every_s=0.02)
        self.assertIs(self.store.ingest_health, w.health)
        boom = sqlite3.OperationalError("database is locked")
        with mock.patch.object(I, "scan", side_effect=boom), mock.patch.object(self.store, "beat", side_effect=boom):
            w.tick()                                                     # ni la lectura ni el latido se pudieron guardar: no lanza
            self.assertEqual((w.health["streak"], w.health["last_ok"]), (1, 0)); self.assertIn("database is locked", w.health["error"])
            with mock.patch.object(w, "tick", side_effect=RuntimeError("inesperado")):
                w.start(); time.sleep(0.2)
                self.assertTrue(w._thread.is_alive()); self.assertTrue(w.health["on"])          # el hilo sigue aunque una pasada explote
                self.assertGreaterEqual(w.health["streak"], 3); self.assertIn("inesperado", w.health["error"])
                w.stop(); self.assertFalse(w.health["on"])
        with mock.patch.object(I, "scan", return_value={"errors": 1, "last_error": "x.jsonl: OperationalError: database is locked"}):
            n = w.health["streak"]; w.tick()
            self.assertEqual(w.health["streak"], n + 1)                  # una pasada que no pudo guardar algún archivo también cuenta como fallida
        w.tick()
        self.assertEqual((w.health["streak"], w.health["error"]), (0, "")); self.assertGreater(w.health["last_ok"], 0)
        # el aviso sale por /api/state aunque la base tenga guardado un latido "ok"
        self.assertNotIn("ingesta_parada", {a["code"] for a in self.c.get("/api/state").json()["alerts"]})
        w.health.update(on=True, last_try=self.A.now_ms() - 200_000)
        al = {a["code"]: a for a in self.c.get("/api/state").json()["alerts"]}
        self.assertEqual(al["ingesta_parada"]["level"], "error"); self.assertIn("no hubo otra", al["ingesta_parada"]["detail"])

    def test_supervisor_runs_only_when_due(self):
        w = self.A.Worker(self.store)
        calls = []
        with mock.patch.object(SUP, "run_once", lambda store: calls.append(1) or store.set("supervisor_last", self.A.now_ms())):
            w.tick(); self.assertEqual(calls, [])                        # apagado
            ST.apply(self.store, "llm_backend", "claude_code")
            w.tick(); self.assertEqual(calls, [])                        # sin frecuencia: solo a mano
            ST.apply(self.store, "llm_every_hours", 2)
            w.tick(); w.wait_supervisor(5); w.tick(); w.wait_supervisor(5)
            self.assertEqual(calls, [1])                                 # una vez, y no otra hasta dentro de 2 h
            self.store.set("supervisor_last", self.A.now_ms() - 2 * 3_600_000 - 1)
            w.tick(); w.wait_supervisor(5); self.assertEqual(calls, [1, 1])

    def test_a_slow_review_does_not_stop_the_reading(self):
        import threading
        w = self.app.state.worker                                        # el del servidor: comparte el candado con «Revisar ahora»
        ST.apply(self.store, "llm_backend", "claude_code"); ST.apply(self.store, "llm_every_hours", 1)
        started, release, calls = threading.Event(), threading.Event(), []

        def slow(store):                                                 # una revisión que tarda (claude -p puede tardar minutos)
            calls.append(1); started.set(); release.wait(10); store.set("supervisor_last", self.A.now_ms())
        with mock.patch.object(SUP, "run_once", slow):
            w.tick()
            self.assertTrue(started.wait(5)); self.assertTrue(w.sup_lock.locked())
            self.write([line("2026-12-09T16:00:01Z", "trade", **{**TRADE, "sig": "VW13", "out_et": "2026-12-09 11:00:00"})], mode="a")
            w.tick()                                                     # vuelve enseguida y lee la línea nueva con la revisión todavía en curso
            self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM trades")[0]["n"], 2)
            self.assertEqual(calls, [1])                                 # y no lanza una segunda revisión encima
            self.assertEqual(self.c.post("/api/supervisor/run", json={}).status_code, 409)       # ni deja pedir otra a mano
            release.set(); w.wait_supervisor(5)
        self.assertFalse(w.sup_lock.locked())

    def test_start_and_stop(self):
        w = self.A.Worker(self.store, every_s=0.05)
        w.start(); w.start()
        w.stop()
        self.assertIsNone(w._thread)

    def test_app_lifecycle_runs_the_worker(self):
        app = self.A.create_app(self.store, token=TOKEN, background=True, allowed_hosts=("testserver",))
        with TestClient(app, headers={"X-NQPanel-Token": TOKEN}) as c:
            self.assertEqual(c.get("/api/state").status_code, 200)
            self.assertIsNotNone(app.state.worker._thread)
        self.assertIsNone(app.state.worker._thread)


class Launcher(ApiCase):
    """`python -m nqpanel open` dos veces no levanta dos servidores, y un puerto ajeno no se pisa."""

    def serve(self, app):
        import socket, threading, time, uvicorn
        with socket.socket() as sk:
            sk.bind(("127.0.0.1", 0)); port = sk.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error", access_log=False))
        th = threading.Thread(target=server.run, daemon=True); th.start()
        def stop():
            server.should_exit = True; th.join(timeout=10)
        self.addCleanup(stop)
        for _ in range(200):
            if server.started:
                return port
            time.sleep(0.02)
        self.fail("el servidor de prueba no arrancó")

    def test_detects_what_is_on_the_port(self):
        import socket
        with socket.socket() as sk:
            sk.bind(("127.0.0.1", 0)); free = sk.getsockname()[1]
        self.assertEqual(self.A._running_panel("127.0.0.1", free, TOKEN), "libre")
        with mock.patch.dict(os.environ, {"NQPANEL_ALLOWED_HOSTS": "127.0.0.1"}):
            port = self.serve(self.A.create_app(self.store, token=TOKEN, background=False, allowed_hosts=tuple(f"127.0.0.1:{p}" for p in range(1024, 65536))))
        self.assertEqual(self.A._running_panel("127.0.0.1", port, TOKEN), "panel")
        self.assertEqual(self.A._running_panel("localhost", port, TOKEN), "panel")
        self.assertEqual(self.A._running_panel("127.0.0.1", port, "otro-token-0123456789"), "otro_panel")
        with socket.socket() as other:                                   # un programa cualquiera escuchando
            other.bind(("127.0.0.1", 0)); other.listen(1)
            self.assertEqual(self.A._running_panel("127.0.0.1", other.getsockname()[1], TOKEN), "otro")

    def test_second_launch_only_opens_the_browser(self):
        import contextlib, io
        opened, out = [], io.StringIO()
        ctx = contextlib.redirect_stdout(out); ctx.__enter__(); self.addCleanup(ctx.__exit__, None, None, None)
        with mock.patch.object(self.A, "_running_panel", return_value="panel"), mock.patch("webbrowser.open", opened.append), \
             mock.patch.dict(os.environ, {"NQPANEL_TOKEN": TOKEN, "NQPANEL_PORT": "8799"}), mock.patch("uvicorn.run") as run:
            self.assertEqual(self.A.main(self.store, open_browser=True), 0)
            run.assert_not_called()
        self.assertEqual(opened, [f"http://127.0.0.1:8799/#token={TOKEN}"])
        for state in ("otro", "otro_panel"):
            with mock.patch.object(self.A, "_running_panel", return_value=state), mock.patch("uvicorn.run") as run:
                self.assertEqual(self.A.main(self.store, open_browser=True), 1)
                run.assert_not_called()
        self.assertIn("ya está abierto", out.getvalue()); self.assertIn("ocupado por otro programa", out.getvalue())


if __name__ == "__main__":
    unittest.main()
