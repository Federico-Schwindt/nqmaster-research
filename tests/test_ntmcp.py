"""Servidor MCP de NinjaTrader (`ntmcp/`): solo lee, nunca opera ni escribe."""
import asyncio
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

from ntmcp import lectura as L

PKG = Path(__file__).resolve().parent.parent / "ntmcp"


class Static(unittest.TestCase):
    def test_package_cannot_write_trade_or_reach_out(self):
        forbidden = [
            r"(?<![.\w])open\(", r"\.open\(\s*['\"](?!r['\"])", r"write_text|write_bytes|\.write\(|\.unlink\(|\.rmdir\(|\.mkdir\(|\.touch\(",
            r"os\.(remove|rename|replace|makedirs|system|popen)|shutil|subprocess|socket|urllib|http\.client|requests|httpx|ctypes",
            r"SubmitOrder|PlaceOrder|CancelOrder|NTDirect|NinjaTrader\.Client|\bOIF\b|set_pause|sqlite",
        ]
        for p in PKG.glob("*.py"):
            src = p.read_text(encoding="utf-8")
            for pat in forbidden:
                self.assertIsNone(re.search(pat, src), f"{p.name}: {pat}")


def _nt(tmp: Path) -> Path:
    nt = tmp / "NinjaTrader 8"
    (nt / L.TELE_DIR).mkdir(parents=True)
    day = __import__("datetime").datetime.utcnow().strftime("%Y%m%d")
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

    def test_knowledge_search_finds_known_discard(self):
        r = L.buscar_conocimiento("ZigZag PA V4.1", 5)
        self.assertTrue(any("Estrategias TradingView" in h["archivo"] for h in r["resultados"]))


class Server(unittest.TestCase):
    def test_only_read_only_tools_are_exposed(self):
        try:
            from ntmcp import server
        except ImportError:
            self.skipTest("SDK mcp no instalado")
        tools = asyncio.run(server.mcp.list_tools())
        self.assertEqual(sorted(t.name for t in tools), sorted(server.TOOL_NAMES))
        for t in tools:
            self.assertTrue(t.annotations and t.annotations.read_only_hint, t.name)
            self.assertFalse(t.annotations.destructive_hint, t.name)


if __name__ == "__main__":
    unittest.main()
