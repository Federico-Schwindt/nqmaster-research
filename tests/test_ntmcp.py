"""Servidor MCP de NinjaTrader (`ntmcp/`): lecturas sin efectos, órdenes con guardas, procesos fijos."""
import asyncio
import json
import os
import re
import tempfile
import threading
import time
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

from ntmcp import acciones as X
from ntmcp import ajustes as A
from ntmcp import ati
from ntmcp import lectura as L
from ntmcp import procesos as P

PKG = Path(__file__).resolve().parent.parent / "ntmcp"
NO_NET = r"socket|urllib|http\.client|requests|httpx|ctypes|NTDirect|NinjaTrader\.Client|os\.(system|popen)|shell\s*=\s*True|sqlite"


class Static(unittest.TestCase):
    def _src(self, name):
        return (PKG / name).read_text(encoding="utf-8")

    def test_reading_module_cannot_write_trade_or_reach_out(self):
        forbidden = [
            r"(?<![.\w])open\(", r"\.open\(\s*['\"](?!r['\"])", r"write_text|write_bytes|\.write\(|\.unlink\(|\.rmdir\(|\.mkdir\(|\.touch\(",
            r"os\.(remove|rename|replace|makedirs|system|popen)|shutil|subprocess|socket|urllib|http\.client|requests|httpx|ctypes",
            r"SubmitOrder|PlaceOrder|CancelOrder|NTDirect|NinjaTrader\.Client|set_pause|sqlite|ati\.(enviar|place|cancel|change|close_position|flatten)",
        ]
        src = self._src("lectura.py")
        for pat in forbidden:
            self.assertIsNone(re.search(pat, src), f"lectura.py: {pat}")

    def test_no_network_no_shell_and_processes_only_in_procesos(self):
        for p in PKG.glob("*.py"):
            src = p.read_text(encoding="utf-8")
            self.assertIsNone(re.search(NO_NET, src), p.name)
            if p.name != "procesos.py":
                self.assertNotIn("subprocess", src, p.name)

    def test_orders_only_through_the_ati_writer(self):
        """Solo ati.enviar escribe en incoming, y solo acciones.py lo llama; ninguna herramienta escribe el config de topes."""
        for p in PKG.glob("*.py"):
            src = p.read_text(encoding="utf-8")
            if p.name not in ("acciones.py", "ati.py"):
                self.assertIsNone(re.search(r"\benviar\(|/\s*\"incoming\"", src), p.name)
            if p.name not in ("ajustes.py", "server.py"):
                self.assertNotIn("crear_config", src, p.name)
        server_src = self._src("server.py")
        self.assertEqual(server_src.count("crear_config_si_falta"), 1, "solo el --crear-config del instalador")
        self.assertLess(server_src.index("crear_config_si_falta"), server_src.index("mcp.run("))
        self.assertGreater(server_src.index("crear_config_si_falta"), server_src.index("def main("))


def _nt(tmp: Path) -> Path:
    nt = tmp / "NinjaTrader 8"
    (nt / L.TELE_DIR).mkdir(parents=True)
    day = __import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y%m%d")
    lines = [
        {"t": "2026-12-13T14:00:00Z", "ev": "start", "acct": "LFE1", "instrument": "MNQ 03-27"},
        {"t": "2026-12-13T14:30:00Z", "ev": "state", "acct": "LFE1", "eq": 25400.0, "thr": 24000.0, "mode": "Eval", "preset": "Lucid25K",
         "profile": "Ultra", "pos": 0, "status": "ok", "contracts": 1, "sim": True},
        {"t": "2026-12-13T14:31:00Z", "ev": "trade", "acct": "LFE1", "sig": "ORB60", "dir": 1, "qty": 1, "in_px": 21000.0, "out_px": 21020.0,
         "pnl": 38.1, "comm": 1.9, "in_et": "2026-12-13 09:45:00", "out_et": "2026-12-13 10:31:00", "exit": "TP"},
        {"t": "2026-12-13T14:32:00Z", "ev": "trade", "acct": "LFE1", "sig": "ORB60", "dir": -1, "qty": 1, "in_px": 1, "out_px": 1,
         "pnl": 999.0, "in_et": "2026-12-12 09:45:00", "out_et": "2026-12-12 10:00:00", "hist": True},
        {"t": "2026-12-13T14:33:00Z", "ev": "warn", "acct": "LFE1", "msg": "colchón chico"},
    ]
    (nt / L.TELE_DIR / f"LFE1_{day}.jsonl").write_text("\n".join(json.dumps(x) for x in lines) + "\nbasura\n", encoding="utf-8")
    rows = []
    for d in range(3):
        for m in range(120):
            px = 21000 + 10 * d + (m % 7)
            rows.append(f"2026121{d} {m // 60:02d}{m % 60:02d}00;{px};{px + 2};{px - 2};{px + 1};10")
    (nt / "export_MNQ 03-27_1 Minute.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return nt


class Lecturas(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.nt = _nt(Path(self.tmp.name))
        self.before = {p: p.stat().st_mtime_ns for p in Path(self.tmp.name).rglob("*")}

    def tearDown(self):
        after = {p: p.stat().st_mtime_ns for p in Path(self.tmp.name).rglob("*")}
        self.assertEqual(self.before, after, "una lectura creó o modificó archivos")
        self.tmp.cleanup()

    def test_estado_and_trades_skip_virtual_history(self):
        e = L.estado(self.nt)
        self.assertTrue(e["existe"])
        a = e["cuentas"]["LFE1"]
        self.assertEqual(a["instrumento"], "MNQ 03-27")
        self.assertEqual(a["colchon_hasta_el_limite"], 1400.0)
        ops = L.operaciones(self.nt, dias=3)
        self.assertEqual(ops["cantidad"], 1)
        self.assertEqual(ops["operaciones"][0]["pnl_usd"], 38.1)
        r = L.resumen_por_modulo(self.nt, dias=3)
        self.assertEqual(r["modulos"]["ORB60"]["operaciones"], 1)
        self.assertEqual(L.bitacora(self.nt, solo_avisos=True)["cantidad"], 1)

    def test_exports_and_asset_cost_filter(self):
        ex = L.exportaciones(self.nt)
        self.assertEqual([x["archivo"] for x in ex["archivos"]], ["export_MNQ 03-27_1 Minute.csv"])
        self.assertEqual(ex["archivos"][0]["barras"], 360)
        rb = L.resumen_barras("export_MNQ 03-27_1 Minute.csv", self.nt)
        self.assertEqual(rb["raiz"], "MNQ")
        y = rb["por_anio"]["2026"]
        self.assertEqual(y["dias"], 3)
        self.assertAlmostEqual(y["rango_diario_medio_puntos"], 10.0)
        self.assertAlmostEqual(y["costo_ida_vuelta_puntos"], 2 * 0.25 + 1.9 / 2.0)

    def test_paths_outside_the_folder_are_rejected(self):
        for bad in ("../export_x.csv", "export_x.csv/../../etc", "C:\\export_x.csv", "/etc/passwd", "export_a/b.csv", "otro.csv"):
            self.assertIn("error", L.resumen_barras(bad, self.nt), bad)

    def test_positions_day_plan_and_prop_rules(self):
        self.assertFalse(L.posiciones(self.nt)["ati_prendida"])
        pl = L.plan_del_dia("2026-12-09")
        self.assertTrue(pl["fomc_hoy"])
        self.assertIn("ORB60", pl["setups"])
        self.assertEqual(list(L.reglas_prop("lucid")["secciones"])[0][:10], "Lucid Flex")

    def test_knowledge_search_finds_known_discard(self):
        r = L.buscar_conocimiento("ZigZag PA V4.1", 5)
        self.assertTrue(any("Estrategias TradingView" in h["archivo"] for h in r["resultados"]))


class Server(unittest.TestCase):
    def test_tools_and_annotations(self):
        try:
            from ntmcp import server
        except ImportError:
            self.skipTest("SDK mcp no instalado")
        tools = {t.name: t for t in asyncio.run(server.mcp.list_tools())}
        self.assertEqual(sorted(tools), sorted(server.TOOL_NAMES))
        for n in server.TOOLS_READ:
            self.assertTrue(tools[n].annotations.read_only_hint, n)
        for n in server.TOOLS_ORDER:
            self.assertTrue(tools[n].annotations.destructive_hint, n)
            if n not in ("cancelar_mis_ordenes", "aplanar_todo"):
                self.assertIn("confirmar", tools[n].input_schema["properties"] if hasattr(tools[n], "input_schema") else tools[n].inputSchema["properties"], n)


# ---------------------------------------------------------------------------- órdenes
class FakeNT(threading.Thread):
    """Hace de NinjaTrader: toma los oif*.txt de incoming, los borra y escribe el estado de cada orden y la posición en outgoing."""
    def __init__(self, nt: Path, fill_px: float = 21000.0, state_for_market: str = "FILLED"):
        super().__init__(daemon=True)
        self.nt, self.px, self.state = nt, fill_px, state_for_market
        self.lines, self.stop = [], threading.Event()

    def run(self):
        inc, og = self.nt / "incoming", self.nt / "outgoing"
        while not self.stop.is_set():
            for f in sorted(inc.glob("oif*.txt")):
                try:
                    txt = f.read_text(encoding="ascii")
                    f.unlink()
                except OSError:
                    continue
                for ln in [x for x in txt.splitlines() if x.strip()]:
                    self.lines.append(ln)
                    a = ln.split(";")
                    if a[0] == "PLACE" and a[10]:
                        st = self.state if a[5] == "MARKET" else "WORKING"
                        filled = int(a[4]) if st == "FILLED" else 0
                        (og / f"{a[10]}.txt").write_text(f"{st};{filled};{self.px if filled else 0}", encoding="utf-8")
                        if filled:
                            side = "LONG" if a[3] == "BUY" else "SHORT"
                            (og / f"{a[2]} Globex_{a[1]}_Position.txt").write_text(f"{side};{filled};{self.px}", encoding="utf-8")
                    if a[0] == "CANCEL":
                        (og / f"{a[10]}.txt").write_text("CANCELLED;0;0", encoding="utf-8")
            time.sleep(0.02)


class Ordenes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.nt = _nt(root)
        (self.nt / "incoming").mkdir(); (self.nt / "outgoing").mkdir()
        self.home = root / "ntmcp_home"
        self.old = {k: os.environ.get(k) for k in ("NTMCP_HOME",)}
        os.environ["NTMCP_HOME"] = str(self.home)
        self.cfg({"espera_consumo_s": 1.0, "espera_estado_s": 1.0})
        self.fake = None

    def tearDown(self):
        if self.fake:
            self.fake.stop.set(); self.fake.join(2)
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def cfg(self, d):
        self.home.mkdir(parents=True, exist_ok=True)
        (self.home / A.CONFIG_NAME).write_text(json.dumps(d), encoding="utf-8")

    def send(self, *args, **kw):
        """Vista previa y después confirmación con su código, como tiene que hacerlo Claude."""
        pv = X.colocar_orden(*args, nt=self.nt, **kw)
        self.assertTrue(pv.get("vista_previa"), pv)
        return X.colocar_orden(*args, nt=self.nt, confirmar=True, codigo=pv["codigo"], **kw)

    def start_fake(self, **kw):
        self.fake = FakeNT(self.nt, **kw); self.fake.start()

    def tele_now(self, acct):
        now = datetime.now(timezone.utc)
        t, day = now.strftime("%Y-%m-%dT%H:%M:%SZ"), now.strftime("%Y%m%d")
        (self.nt / L.TELE_DIR / f"{acct}_{day}.jsonl").write_text(json.dumps({"t": t, "ev": "state", "acct": acct, "pos": 0}) + "\n", encoding="utf-8")

    def test_oif_lines_follow_the_nt8_syntax(self):
        self.assertEqual(ati.place("Sim101", "MNQ 03-27", "BUY", 1, "LIMIT", 21000.25, None, "DAY", "", "x1"),
                         "PLACE;Sim101;MNQ 03-27;BUY;1;LIMIT;21000.25;;DAY;;x1;;")
        self.assertEqual(ati.place("Sim101", "MNQ 03-27", "SELL", 2, "STOPMARKET", None, 20990, "GTC", "o", "x2"),
                         "PLACE;Sim101;MNQ 03-27;SELL;2;STOPMARKET;;20990;GTC;o;x2;;")
        self.assertEqual(ati.cancel("x1"), "CANCEL;;;;;;;;;;x1;;")
        self.assertEqual(ati.change("x1", 0, 0, 20995.5), "CHANGE;;;;0;;0;20995.5;;;x1;;")
        self.assertEqual(ati.close_position("Sim101", "MNQ 03-27"), "CLOSEPOSITION;Sim101;MNQ 03-27;;;;;;;;;;")
        self.assertEqual(ati.flatten_everything(), "FLATTENEVERYTHING;;;;;;;;;;;;")
        for line in (ati.cancel("a"), ati.close_position("A", "MNQ 03-27"), ati.flatten_everything()):
            self.assertEqual(line.count(";"), 12, line)

    def test_front_month_rolls_eight_days_before_expiry(self):
        self.assertEqual(ati.contrato_frente("MNQ", date(2026, 12, 9)), "MNQ 12-26")
        self.assertEqual(ati.contrato_frente("MNQ", date(2026, 12, 10)), "MNQ 03-27")
        self.assertEqual(ati.contrato_frente("ES", date(2027, 1, 5)), "ES 03-27")
        self.assertIsNone(ati.contrato_frente("MGC", date(2027, 1, 5)))

    def test_preview_writes_nothing(self):
        r = X.colocar_orden("Sim101", "compra", 1, nt=self.nt)
        self.assertTrue(r["vista_previa"])
        self.assertEqual(r["plan"]["lineas_oif"][0].split(";")[:6], ["PLACE", "Sim101", "MNQ 03-27", "BUY", "1", "MARKET"])
        self.assertEqual(list((self.nt / "incoming").iterdir()), [])
        self.assertFalse((self.home / A.AUDIT_NAME).exists())

    def test_confirm_needs_the_code_of_an_identical_preview(self):
        self.start_fake()
        pv = X.colocar_orden("Sim101", "compra", 1, stop_puntos=20, nt=self.nt)
        r = X.colocar_orden("Sim101", "compra", 1, stop_puntos=20, confirmar=True, nt=self.nt)
        self.assertTrue(any("código de la vista previa" in e for e in r["rechazada"]))
        r = X.colocar_orden("Sim101", "compra", 2, stop_puntos=20, confirmar=True, codigo=pv["codigo"], nt=self.nt)
        self.assertTrue(any("código de la vista previa" in e for e in r["rechazada"]), "otra cantidad, otro código")
        self.assertEqual(self.fake.lines, [])
        self.assertTrue(X.colocar_orden("Sim101", "compra", 1, stop_puntos=20, confirmar=True, codigo=pv["codigo"], nt=self.nt)["ok"])

    def test_guards(self):
        self.assertIn("cuentas_permitidas", X.colocar_orden("LFE1", "compra", 1, nt=self.nt)["rechazada"][0])
        self.assertTrue(any("Cantidad" in e for e in X.colocar_orden("Sim101", "compra", 3, nt=self.nt)["rechazada"]))
        self.assertTrue(any("instrumentos_permitidos" in e for e in X.colocar_orden("Sim101", "compra", 1, instrumento="CL 02-27", nt=self.nt)["rechazada"]))
        self.assertTrue(any("precio_limite" in e for e in X.colocar_orden("Sim101", "compra", 1, tipo="LIMIT", nt=self.nt)["rechazada"]))
        self.assertTrue(any("solo van con órdenes MARKET" in e for e in
                            X.colocar_orden("Sim101", "compra", 1, tipo="LIMIT", precio_limite=21000, stop_puntos=10, nt=self.nt)["rechazada"]))
        self.assertTrue(any("Instrumento inválido" in e for e in X.colocar_orden("Sim101", "compra", 1, instrumento="MNQ;BUY", nt=self.nt)["rechazada"]))
        self.cfg({"ordenes_habilitadas": False})
        self.assertTrue(any("apagadas" in e for e in X.colocar_orden("Sim101", "compra", 1, nt=self.nt)["rechazada"]))

    def test_never_trades_nq_where_nqmaster_runs(self):
        self.cfg({"cuentas_permitidas": ["Sim*", "LFE1"]})
        self.tele_now("LFE1")
        r = X.colocar_orden("LFE1", "compra", 1, nt=self.nt)
        self.assertTrue(any("NQMaster está corriendo" in e for e in r["rechazada"]))
        r = X.colocar_orden("LFE1", "compra", 1, instrumento="MES 03-27", nt=self.nt)
        self.assertTrue(any("Otros instrumentos" in e for e in r["rechazada"]))

    def test_hedge_ban_across_accounts(self):
        (self.nt / "outgoing" / "MNQ 03-27 Globex_Sim102_Position.txt").write_text("SHORT;1;21010", encoding="utf-8")
        self.assertTrue(any("opuesta" in e for e in X.colocar_orden("Sim101", "compra", 1, instrumento="NQ 03-27", nt=self.nt)["rechazada"]))
        self.assertTrue(X.colocar_orden("Sim101", "venta", 1, nt=self.nt)["ok"])
        (self.nt / "outgoing" / "MNQ 03-27 Globex_Sim102_Position.txt").unlink()
        pd_ = self.nt / X.NQ_POS_DIR; pd_.mkdir()
        ticks = int(time.time() * 1e7) + 621355968000000000
        (pd_ / f"LUCID_LFE9_NQ.txt").write_text(f"0;1;0;{ticks}", encoding="utf-8")
        self.assertTrue(any("NQMaster con posición u orden de entrada larga" in e for e in X.colocar_orden("Sim101", "venta", 1, nt=self.nt)["rechazada"]))
        (pd_ / f"LUCID_LFE9_NQ.txt").write_text(f"0;1;0;{ticks - int(600 * 1e7)}", encoding="utf-8")
        self.assertTrue(X.colocar_orden("Sim101", "venta", 1, nt=self.nt)["ok"], "un archivo de más de 3 minutos no cuenta")

    def test_market_order_with_oco_bracket(self):
        self.start_fake(fill_px=21000.0)
        r = self.send("Sim101", "compra", 1, stop_puntos=20, objetivo_puntos=30.1)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["estado"]["estado"], "FILLED")
        pr = r["proteccion"]
        self.assertTrue(pr["ok"], pr)
        self.assertEqual((pr["stop"], pr["objetivo"]), (20980.0, 21030.0))
        sl, tp = [ln.split(";") for ln in self.fake.lines[1:3]]
        self.assertEqual(sl[3:9], ["SELL", "1", "STOPMARKET", "", "20980", "GTC"])
        self.assertEqual(tp[3:9], ["SELL", "1", "LIMIT", "21030", "", "GTC"])
        self.assertEqual(sl[9], tp[9]); self.assertTrue(sl[9].endswith("-OCO"))
        audit = A.leer_auditoria()
        self.assertEqual([x["tipo"] for x in audit], ["orden", "proteccion"])
        self.assertEqual(A.ordenes_de_hoy(), 1)
        pos = L.posiciones(self.nt)["ati"]
        self.assertEqual([(x["cuenta"], x["neta"], x["familia"]) for x in pos], [("Sim101", 1, "NQ")])

    def test_unfilled_entry_gets_no_bracket(self):
        self.start_fake(state_for_market="ACCEPTED")
        r = self.send("Sim101", "venta", 1, stop_puntos=10)
        self.assertIn("aviso_proteccion", r)
        self.assertEqual(len(self.fake.lines), 1)

    def test_file_not_taken_by_ninjatrader_is_removed(self):
        self.cfg({"espera_consumo_s": 0.3})
        r = self.send("Sim101", "compra", 1)
        self.assertFalse(r["ok"])
        self.assertEqual(list((self.nt / "incoming").glob("oif*.txt")), [])
        self.assertEqual(A.ordenes_de_hoy(), 0)

    def test_daily_cap(self):
        self.cfg({"max_ordenes_por_dia": 1, "espera_consumo_s": 1.0, "espera_estado_s": 0.5})
        self.start_fake()
        self.assertTrue(self.send("Sim101", "compra", 1)["ok"])
        self.assertTrue(any("órdenes hoy" in e for e in X.colocar_orden("Sim101", "venta", 1, nt=self.nt)["rechazada"]))

    def test_cancel_and_modify_only_own_orders(self):
        self.assertFalse(X.cancelar_orden("STOP1", nt=self.nt)["ok"])
        self.assertFalse(X.cancelar_orden("ntmcp-20260101-000000-abcdef", nt=self.nt)["ok"])
        self.start_fake()
        r = self.send("Sim101", "compra", 1, tipo="LIMIT", precio_limite=20900.1)
        self.assertTrue(r["ok"], r)
        self.assertEqual(self.fake.lines[0].split(";")[6], "20900", "precio redondeado al tick de 0,25")
        oid = r["id"]
        self.assertTrue(X.modificar_orden(oid, precio_limite=20901, nt=self.nt)["vista_previa"])
        self.assertTrue(X.cancelar_mis_ordenes(nt=self.nt)["vista_previa"])
        c = X.cancelar_orden(oid, confirmar=True, nt=self.nt)
        self.assertTrue(c["ok"], c)
        self.assertEqual(c["estado"]["estado"], "CANCELLED")

    def test_emergency_close_works_on_any_account_and_flatten_pauses(self):
        self.tele_now("LFE1")
        r = X.cerrar_posicion("LFE1", "MNQ 03-27", nt=self.nt)
        self.assertEqual(r["lineas_oif"], ["CLOSEPOSITION;LFE1;MNQ 03-27;;;;;;;;;;"])
        self.assertTrue(any("NQMaster corre" in a for a in r["avisos"]))
        self.start_fake()
        r = X.aplanar_todo(confirmar=True, motivo="prueba", nt=self.nt)
        self.assertTrue(r["ok"], r)
        self.assertTrue((self.nt / L.PAUSE_FILE).exists())
        self.assertEqual(self.fake.lines, ["FLATTENEVERYTHING;;;;;;;;;;;;"])
        self.assertTrue(X.reanudar_nqmaster(nt=self.nt)["vista_previa"])
        self.assertTrue((self.nt / L.PAUSE_FILE).exists())
        X.reanudar_nqmaster(confirmar=True, nt=self.nt)
        self.assertFalse((self.nt / L.PAUSE_FILE).exists())

    def test_config_loader_ignores_bad_values(self):
        self.cfg({"max_contratos_por_orden": "99", "cuentas_permitidas": "*", "ordenes_habilitadas": 1, "espera_estado_s": 2, "otro": 5})
        c = A.cargar()
        self.assertEqual((c["max_contratos_por_orden"], c["cuentas_permitidas"], c["ordenes_habilitadas"], c["espera_estado_s"]), (2, ["Sim*"], True, 2.0))


class Procesos(unittest.TestCase):
    def test_parity_rejects_bad_inputs(self):
        self.assertIn("error", P.chequear_paridad("/no/existe.csv"))
        with tempfile.NamedTemporaryFile(suffix=".csv") as f:
            self.assertIn("Conjunto desconocido", P.chequear_paridad(f.name, "rm -rf")["error"])


if __name__ == "__main__":
    unittest.main()
