"""Panel local de NQMaster (nqpanel/): ingesta, cuentas, guardia, ajustes, supervisor y demo. No necesita FastAPI.

Lo que estos tests fijan:
- la ingesta es idempotente, sobrevive a líneas rotas, a líneas a medio escribir y a archivos reemplazados, y entiende CRLF;
- el contrato con NQMaster.cs: cada clave que la estrategia escribe en la telemetría llega a la base, y el panel no lee claves que la estrategia no escribe;
- el supervisor solo puede crear el archivo de pausa (con permiso), nunca borrarlo, nunca cambiar ajustes, y sus fallos no se propagan;
- la llamada a Claude Code va sin herramientas, sin la clave de API ni el token del panel en el entorno, y con el estado por la entrada estándar.
"""
import json, os, re, shutil, stat, subprocess, sys, tempfile, types, unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from tests._util import ROOT as _ROOT, read

from nqpanel import dayplan as DP, demo as DEMO, guard as G, ingest as I, metrics as M, overview as OV, settings as ST, supervisor as SUP, verify as V
from nqpanel.store import Store

STATE = dict(eq=25300.5, un=0, start=25000, thr=24400, peak=25400, day0=25100, best=250, mode="Eval", preset="Lucid25K", profile="Ultra", pos=0,
             paused=False, status="ok", target=1250, payout_at=0, dd=1000, contracts=1, sim=True)
TRADE = dict(sig="ORB60", dir=1, qty=1, in_px=21500.25, out_px=21520.25, pnl=38.1, comm=1.9, in_et="2026-12-09 10:05:00",
             out_et="2026-12-09 10:40:00", exit="Profit target")
START = dict(instrument="MNQ 03-27", profile="Ultra", contracts=1, mode="Eval", preset="Lucid25K", start=25000, dd=1000, target=1250, payout_at=0, sim=True)
ROOT = Path(_ROOT)
WED_10ET = I.parse_utc("2026-12-09T15:00:00Z")          # miércoles 10:00 de Nueva York: mercado abierto


def line(t, ev, acct="SIM-1", **body):
    return json.dumps({"t": t, "ev": ev, "acct": acct, "bar": "2026-12-09 10:00", **body}, separators=(",", ":"))


class PanelCase(unittest.TestCase):
    """Carpeta de NinjaTrader y base temporales; las rutas del panel apuntan ahí."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="nqpanel_test_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.nt = self.tmp / "NinjaTrader 8"
        (self.nt / I.TELE_DIR).mkdir(parents=True)
        env = mock.patch.dict(os.environ, {"NQPANEL_STATE_DIR": str(self.tmp / "state"), "NQPANEL_NT_DIR": str(self.nt)})
        env.start(); self.addCleanup(env.stop)
        for k in ("NQPANEL_TOKEN", "NQPANEL_HOST", "NQPANEL_PORT", "NQPANEL_ALLOWED_HOSTS"):
            os.environ.pop(k, None)
        self.store = Store(self.tmp / "state" / "db.sqlite")
        self.addCleanup(self.store.close)

    def tele(self, name="SIM-1_20261209.jsonl"):
        return self.nt / I.TELE_DIR / name

    def write(self, lines, name="SIM-1_20261209.jsonl", mode="w", nl="\n"):
        with open(self.tele(name), mode, encoding="utf-8", newline="") as f:
            f.write("".join(l + nl for l in lines))

    def day(self):
        self.write([line("2026-12-09T07:30:00Z", "start", **START), line("2026-12-09T07:30:01Z", "state", **STATE),
                    line("2026-12-09T15:05:00Z", "fill", sig="ORB60", dir=1, qty=1, px=21500.25),
                    line("2026-12-09T15:40:00Z", "exit", sig="ORB60", name="Profit target", qty=1, px=21520.25),
                    line("2026-12-09T15:40:01Z", "trade", **TRADE), line("2026-12-09T15:40:02Z", "state", **{**STATE, "eq": 25338.6}),
                    line("2026-12-09T15:41:00Z", "warn", id="orden", msg="Order rejected by broker"),
                    line("2026-12-09T15:42:00Z", "log", msg="health ORB60 n=12"), line("2026-12-09T15:43:00Z", "log", msg="heartbeat")])


# ---------------------------------------------------------------------------- ingesta
class Ingest(PanelCase):
    def test_reads_everything_once(self):
        self.day()
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["files"], st["trades"], st["state"], st["bad"]), (1, 1, 2, 0))
        self.assertEqual(st["events"], 6)                               # start, fill, exit, trade, warn, log (el informe health no entra)
        again = I.scan(self.store, self.nt)
        self.assertEqual((again["files"], again["events"], again["trades"], again["state"]), (0, 0, 0, 0))
        t = self.store.q("SELECT * FROM trades")[0]
        self.assertEqual((t["account"], t["sig"], t["dir"], t["qty"], t["pnl"], t["comm"], t["day"], t["exit_name"], t["source"]),
                         ("SIM-1", "ORB60", 1, 1, 38.1, 1.9, "2026-12-09", "Profit target", "telemetry"))
        a = self.store.q("SELECT * FROM accounts")[0]
        self.assertEqual((a["instrument"], a["profile"], a["mode"], a["preset"], a["start"], a["dd"], a["target"], a["contracts"], a["sim"]),
                         ("MNQ 03-27", "Ultra", "Eval", "Lucid25K", 25000.0, 1000.0, 1250.0, 1, 1))
        lv = {r["ev"]: r["level"] for r in self.store.q("SELECT ev, level FROM events")}
        self.assertEqual(lv["warn"], "warn"); self.assertEqual(lv["trade"], "info")

    def test_windows_line_endings(self):
        self.write([line("2026-12-09T07:30:01Z", "state", **STATE), line("2026-12-09T15:40:01Z", "trade", **TRADE)], nl="\r\n")
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["trades"], st["state"], st["bad"]), (1, 1, 0))
        self.assertEqual(self.store.q("SELECT exit_name FROM trades")[0]["exit_name"], "Profit target")

    def test_append_and_half_written_line(self):
        self.write([line("2026-12-09T07:30:01Z", "state", **STATE)])
        self.assertEqual(I.scan(self.store, self.nt)["state"], 1)
        half = line("2026-12-09T15:40:01Z", "trade", **TRADE)
        with open(self.tele(), "a", encoding="utf-8", newline="") as f:
            f.write(half[:40])                                          # NinjaTrader todavía está escribiendo la línea
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["trades"], st["bad"]), (0, 0))
        with open(self.tele(), "a", encoding="utf-8", newline="") as f:
            f.write(half[40:] + "\n")
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["trades"], st["bad"]), (1, 0))

    def test_broken_lines_do_not_stop_the_rest(self):
        self.write(["{no es json", "", line("2026-12-09T07:30:01Z", "state", **STATE), '{"t":"ayer","ev":"state"}', "[1,2]",
                    line("2026-12-09T15:40:01Z", "trade", **{**TRADE, "pnl": "mucho"}), line("2026-12-09T15:40:01Z", "trade", **TRADE),
                    line("2026-12-09T15:44:00Z", "nuevo_evento", x=1)])
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["trades"], st["state"], st["bad"]), (1, 1, 4))
        self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM events WHERE ev='nuevo_evento'")[0]["n"], 1)      # un evento futuro se guarda igual

    def test_non_finite_numbers_become_null(self):
        self.write([line("2026-12-09T07:30:01Z", "state", **{**STATE, "thr": None, "peak": "x"})])
        I.scan(self.store, self.nt)
        s = self.store.q("SELECT thr, peak, eq FROM state")[0]
        self.assertEqual((s["thr"], s["peak"], s["eq"]), (None, None, 25300.5))

    def test_replaced_file_is_read_again(self):
        self.day()
        I.scan(self.store, self.nt)
        self.write([line("2026-12-09T16:00:00Z", "warn", id="x", msg="archivo nuevo")])        # más corto que el anterior
        st = I.scan(self.store, self.nt)
        self.assertEqual(st["events"], 1)
        msgs = [r["message"] for r in self.store.q("SELECT message FROM events WHERE src='t:SIM-1_20261209.jsonl'")]
        self.assertEqual(msgs, ["archivo nuevo"])
        self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM trades")[0]["n"], 1)           # las operaciones ya guardadas no se pierden
        self.assertEqual(self.store.q("SELECT src FROM trades")[0]["src"], "t:SIM-1_20261209.jsonl" + I.OLD)

    def test_identical_trades_on_two_lines_both_count(self):
        # dos entradas reales del mismo módulo, al mismo segundo y al mismo precio (dos lotes que salen juntos): son dos operaciones
        self.write([line("2026-12-09T15:40:01Z", "trade", **TRADE), line("2026-12-09T15:40:01Z", "trade", **TRADE)])
        self.assertEqual(I.scan(self.store, self.nt)["trades"], 2)
        self.assertEqual(I.scan(self.store, self.nt)["trades"], 0)                              # y releer no agrega nada
        self.assertEqual(self.store.q("SELECT COUNT(*) AS n, SUM(pnl) AS p FROM trades")[0], {"n": 2, "p": 76.2})

    def test_same_trade_from_telemetry_and_csv_is_one(self):
        csv = ('Trade number,Instrument,Account,Market pos.,Qty,Entry price,Exit price,Entry time,Exit time,Entry name,Exit name,Profit,Commission\n'
               '1,MNQ 03-27,SIM-1,Long,1,21500.25,21520.25,12/09/2026 10:05:00 AM,12/09/2026 10:40:00 AM,ORB60,Profit target,$38.10,$1.90\n')
        self.day(); I.scan(self.store, self.nt)
        self.assertEqual(I.import_csv(self.store, csv, tz="America/New_York")["new"], 0)        # ya estaba por la telemetría
        self.assertEqual(self.store.q("SELECT source FROM trades"), [{"source": "telemetry"}])
        other = Store(self.tmp / "otra.sqlite"); self.addCleanup(other.close)                   # al revés: primero el CSV, después la telemetría
        self.assertEqual(I.import_csv(other, csv, tz="America/New_York")["new"], 1)
        self.assertEqual(I.scan(other, self.nt)["trades"], 0)                                   # no es una operación nueva: reemplaza a la del CSV
        self.assertEqual(other.q("SELECT source, pnl FROM trades"), [{"source": "telemetry", "pnl": 38.1}])

    def test_replaced_file_with_the_same_trades_does_not_duplicate(self):
        self.day(); I.scan(self.store, self.nt)
        self.write([line("2026-12-09T15:40:01Z", "trade", **TRADE)])                            # reemplazado por uno más corto que trae la misma operación
        self.assertEqual(I.scan(self.store, self.nt)["trades"], 0)
        self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM trades")[0]["n"], 1)
        self.assertEqual(self.store.q("SELECT src, pos FROM trades")[0], {"src": "t:SIM-1_20261209.jsonl", "pos": 0})

    def test_wrong_types_never_stall_the_file(self):
        # JSON válido con tipos inesperados: cada línea rara se cuenta y la que sigue se lee igual
        weird = ['{"t":"2026-12-09T07:30:01Z","ev":"state","acct":"SIM-1","pos":"larga","contracts":[1],"mode":{"x":1},"spos":"?","qty":{}}',
                 '{"t":"2026-12-09T07:30:02Z","ev":"start","acct":"SIM-1","contracts":"dos","instrument":["MNQ"]}',
                 '{"t":"2026-12-09T07:30:03Z","ev":"fill","acct":"SIM-1","dir":"arriba","qty":null}',
                 '{"t":"2026-12-09T07:30:04Z","ev":"state","acct":["SIM-1"],"eq":"x"}', '"solo un texto"', "12", "null",
                 '{"t":"2026-12-09T07:30:05Z","ev":"trade","acct":"SIM-1","sig":"X","dir":1,"qty":1,"in_px":1,"out_px":2,"pnl":1,"in_et":"ayer","out_et":"hoy"}']
        self.write(weird + [line("2026-12-09T15:40:01Z", "trade", **TRADE)])
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["trades"], st["errors"]), (1, 0))                                  # la última línea, la buena, entró
        self.assertGreaterEqual(st["bad"], 4)                                                   # los cuatro que no son un objeto con cuenta de texto
        self.assertEqual([a["account"] for a in self.store.q("SELECT account FROM accounts")], ["SIM-1"])       # una cuenta que no es texto no crea una cuenta fantasma
        self.assertEqual(self.store.q("SELECT offset FROM files")[0]["offset"], self.tele().stat().st_size)      # y el archivo quedó leído entero
        s = self.store.q("SELECT pos, contracts, mode, spos, qty FROM state WHERE account='SIM-1'")[0]
        self.assertEqual(s, {"pos": 0, "contracts": 0, "mode": None, "spos": None, "qty": None})
        self.write([line("2026-12-09T16:00:00Z", "log", msg="otra")], mode="a")
        with mock.patch.object(I, "_tele_line", side_effect=ValueError("explota")):             # una falla de datos dentro del lector: se cuenta y el archivo avanza
            st = I.scan(self.store, self.nt)
        self.assertEqual((st["bad"], st["files"], st["errors"]), (1, 1, 0))

    def test_a_busy_database_or_a_reader_failure_loses_nothing(self):
        import sqlite3
        self.write([line("2026-12-09T07:30:01Z", "state", **STATE), line("2026-12-09T15:40:01Z", "trade", **TRADE)])
        self.write([line("2026-12-10T07:30:01Z", "state", acct="SIM-2", **STATE)], name="SIM-2_20261210.jsonl")
        real = I._tele_line
        # la base tomada por otro programa va primero: es de toda la base, así que la pasada se corta ahí (no espera 30 s por cada archivo)
        for exc in (sqlite3.OperationalError("database is locked"), sqlite3.OperationalError("disk I/O error"), OSError("disco lleno"), RuntimeError("explota")):
            def flaky(store, src, pos, text, stats, exc=exc):
                if "SIM-1_" in src and '"trade"' in text:            # falla en la segunda línea del primer archivo
                    raise exc
                return real(store, src, pos, text, stats)
            with mock.patch.object(I, "_tele_line", side_effect=flaky):
                st = I.scan(self.store, self.nt)
            self.assertEqual((st["errors"], st["bad"], st["trades"]), (1, 0, 0), repr(exc)); self.assertIn(str(exc), st["last_error"])
            self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM files WHERE path LIKE '%SIM-1_%'")[0]["n"], 0)      # el archivo no avanzó
            self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM state WHERE account='SIM-1'")[0]["n"], 0)           # ni quedó la primera línea a medias
            # cualquier otra falla es de ese archivo: el otro se lee igual (si se cortara, un archivo roto dejaría sin leer a los demás para siempre)
            self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM state WHERE account='SIM-2'")[0]["n"], 0 if "locked" in str(exc) else 1, repr(exc))
            new2 = "disk I/O" in str(exc)                                # la pasada en la que el otro archivo se lee por primera vez
            self.assertEqual((st["state"], st["files"]), (1, 1) if new2 else (0, 0), repr(exc))       # la foto del archivo que falló no queda contada
            self.assertIn(("ingesta", "warn"), {(a["code"], a["level"]) for a in OV.build_overview(self.store, WED_10ET)["alerts"]})
        st = I.scan(self.store, self.nt)                                 # la pasada siguiente, ya sin la falla, lo lee entero
        self.assertEqual((st["errors"], st["trades"], st["state"]), (0, 1, 1))
        self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM events WHERE ev='trade'")[0]["n"], 1)
        self.assertNotIn("ingesta", {a["code"] for a in OV.build_overview(self.store, WED_10ET)["alerts"]})

    def test_batch_is_all_or_nothing(self):
        with self.assertRaises(RuntimeError):
            with self.store.batch():
                self.store.set("prueba", 1)
                with self.store.batch():                                 # anidado: decide el de afuera
                    self.store.set("otra", 1)
                raise RuntimeError("corte")
        self.assertEqual((self.store.get("prueba"), self.store.get("otra")), (None, None))
        with self.store.batch():
            self.store.set("prueba", 2)
        self.assertEqual(self.store.get("prueba"), 2)

    def test_a_failed_write_leaves_no_open_transaction(self):
        # r3: una escritura suelta que fallaba al confirmar dejaba la transacción abierta, y el commit siguiente (de otra cosa) la arrastraba
        import sqlite3
        real = self.store._db

        class Flaky:                                                     # la conexión real, salvo que el primer commit falla
            fail = True

            def __getattr__(s, k):
                return getattr(real, k)

            def commit(s):
                if s.fail:
                    s.fail = False
                    raise sqlite3.OperationalError("database is locked")
                real.commit()
        for write in (lambda: self.store.set("prueba", 1),
                      lambda: self.store.ins("INSERT OR IGNORE INTO settings (key, value, updated_at, updated_by) VALUES ('prueba','1',0,'t')")):
            self.store._db = Flaky(); self.addCleanup(setattr, self.store, "_db", real)
            with self.assertRaises(sqlite3.OperationalError):
                write()
            self.assertFalse(real.in_transaction)                        # lo que no se pudo confirmar se deshizo
            self.store.set("otra", 2)
            self.assertEqual((self.store.get("otra"), self.store.get("prueba")), (2, None))
            self.store._db = real

    def test_a_heartbeat_that_cannot_be_saved_does_not_raise(self):
        import sqlite3
        self.day()
        with mock.patch.object(self.store, "beat", side_effect=sqlite3.OperationalError("database is locked")):
            st = I.scan(self.store, self.nt)                             # la pasada leyó todo; lo único que no pudo fue anotar su latido
            self.assertEqual((st["trades"], st["errors"]), (1, 1)); self.assertIn("latido", st["last_error"])
            st = I.scan(self.store, self.tmp / "no existe")              # lo mismo cuando la carpeta no está
            self.assertEqual((st["ok"], st["errors"]), (False, 1))

    def test_a_database_held_by_another_program_does_not_freeze_the_panel(self):
        # r4: con la base tomada de verdad por otro programa, cada escritura esperaba 30 s con el candado del panel tomado. Nadie más del panel
        # podía leer mientras tanto: la pantalla quedaba congelada casi un minuto por pasada. Acá la toma una segunda conexión real, no un mock.
        import sqlite3, time
        from nqpanel import store as S
        self.assertLessEqual(S.BUSY_S, 5.0)
        self.assertEqual(list(self.store.q("PRAGMA busy_timeout")[0].values())[0], int(S.BUSY_S * 1000))     # la espera corta es la que rige
        self.day()
        other = sqlite3.connect(str(self.store.path), isolation_level=None, timeout=0); self.addCleanup(other.close)
        other.execute("BEGIN IMMEDIATE")
        try:
            t = time.monotonic(); st = I.scan(self.store, self.nt); took = time.monotonic() - t
            self.assertEqual(st["trades"], 0); self.assertIn("locked", st["last_error"])
            self.assertLess(took, 2 * S.BUSY_S + 3)                     # una espera por la pasada y otra por el latido, no 30 s cada una
            t = time.monotonic(); self.store.q("SELECT COUNT(*) AS n FROM files")
            self.assertLess(time.monotonic() - t, 1.0)                  # leer no espera: la base está en modo WAL
            t = time.monotonic()
            with self.assertRaises(sqlite3.OperationalError):
                self.store.set("prueba", 1)
            self.assertLess(time.monotonic() - t, S.BUSY_S + 2)
        finally:
            other.execute("ROLLBACK")
        st = I.scan(self.store, self.nt)                                 # suelta la base, la pasada siguiente lee todo sin perder nada
        self.assertEqual((st["errors"], st["trades"]), (0, 1))

    def test_the_text_log_reader_fails_the_same_way(self):
        # el respaldo por log de texto tiene las mismas dos redes que la telemetría: un dato raro se saltea, una falla del lector no avanza el archivo
        import sqlite3
        logs = self.nt / I.LOG_DIR; logs.mkdir()
        (logs / "SIM-3_20261209.txt").write_text("10:00:00 LIVE on MNQ 03-27 | profile Ultra | contracts 1 | prop Eval\n10:05:00 ORB60 filled @ 21500.25\n", encoding="utf-8")
        real = I._log_line
        for exc, data in ((sqlite3.IntegrityError("dato raro"), True), (ValueError("dato raro"), True), (RuntimeError("explota"), False), (sqlite3.OperationalError("disk I/O error"), False)):
            def flaky(store, src, pos, text, acct, day, stats, exc=exc):
                if "filled" in text:
                    raise exc
                return real(store, src, pos, text, acct, day, stats)
            with mock.patch.object(I, "_log_line", side_effect=flaky):
                st = I.scan(self.store, self.nt)
            if data:                                                     # se cuenta, se saltea y el archivo avanza
                self.assertEqual((st["bad"], st["errors"], st["files"], st["events"]), (1, 0, 1, 1), repr(exc))
                self.store.x("DELETE FROM files"); self.store.x("DELETE FROM events")
            else:                                                        # el archivo no avanza y lo contado se descuenta
                self.assertEqual((st["bad"], st["errors"], st["files"], st["events"]), (0, 1, 0, 0), repr(exc))
                self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM files")[0]["n"], 0)
        self.assertEqual(I.scan(self.store, self.nt)["events"], 2)
        with mock.patch.object(I, "_tele_line", side_effect=sqlite3.IntegrityError("dato raro")):      # y en la telemetría un error de datos de la base también es "línea rara"
            self.write([line("2026-12-09T07:30:01Z", "state", **STATE)])
            st = I.scan(self.store, self.nt)
        self.assertEqual((st["bad"], st["errors"], st["files"]), (1, 0, 1))

    def test_an_account_that_is_not_text_is_a_bad_line(self):
        # r3: 0, [] o false como cuenta creaban la cuenta fantasma "acct". Sin cuenta (o vacía) sí vale: NQMaster escribe ese archivo como acct_<fecha>
        self.write([line("2026-12-09T07:30:01Z", "state", acct=a, **STATE) for a in (0, [], False, 1.5, {"x": 1})])
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["bad"], st["state"], self.store.q("SELECT account FROM accounts")), (5, 0, []))
        raw = json.loads(line("2026-12-09T07:33:01Z", "state", **STATE)); del raw["acct"]
        self.write([line("2026-12-09T07:31:01Z", "state", acct="", **STATE), line("2026-12-09T07:32:01Z", "state", acct=None, **STATE), json.dumps(raw)],
                   name="acct_20261209.jsonl")
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["bad"], st["state"]), (0, 3))
        self.assertEqual([a["account"] for a in self.store.q("SELECT account FROM accounts")], ["acct"])

    def test_a_shrunk_original_and_its_copy_count_once(self):
        # r3: las filas de un archivo reemplazado (#viejo) no contaban como "esa operación en otro archivo", y su copia la duplicaba
        self.write([line("2026-12-09T07:30:01Z", "state", **STATE), line("2026-12-09T15:40:01Z", "trade", **TRADE)]); I.scan(self.store, self.nt)
        copy = "Copia de SIM-1_20261209.jsonl"
        shutil.copy(self.tele(), self.tele(copy)); I.scan(self.store, self.nt)
        self.write([line("2026-12-09T07:30:01Z", "state", **STATE)]); I.scan(self.store, self.nt)        # el original se reemplazó por uno más corto
        self.assertEqual([r["src"] for r in self.store.q("SELECT src FROM trades")], ["t:SIM-1_20261209.jsonl" + I.OLD])
        self.write([], name=copy); I.scan(self.store, self.nt)                                           # la copia se vacía...
        self.write([line("2026-12-09T15:40:01Z", "trade", **TRADE)], name=copy)                           # ...y se vuelve a escribir: se relee entera
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["trades"], self.store.q("SELECT COUNT(*) AS n, SUM(pnl) AS p FROM trades")[0]), (0, {"n": 1, "p": 38.1}))

    def test_two_instances_across_local_midnight_keep_both_trades(self):
        # r4: dos instancias en la misma cuenta, la misma operación; una escribe el cierre a las 23:59:59 locales y la otra a las 00:00:01,
        # cada una en el archivo de su día. Son dos operaciones reales (la cuenta tuvo 2 contratos) y se descartaba una
        tr = dict(TRADE, in_et="2026-12-09 21:30:00", out_et="2026-12-09 21:59:58")
        self.write([line("2026-12-10T02:59:59Z", "trade", **tr)], name="SIM-1_20261209.jsonl")
        self.write([line("2026-12-10T03:00:01Z", "trade", **tr)], name="SIM-1_20261210.jsonl")
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["trades"], self.store.q("SELECT COUNT(*) AS n FROM trades")[0]["n"]), (2, 2))
        shutil.copy(self.tele("SIM-1_20261210.jsonl"), self.tele("SIM-1_20261211.jsonl"))   # una copia (mismas líneas, mismo segundo) sigue sin sumar
        self.assertEqual(I.scan(self.store, self.nt)["trades"], 0)
        self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM trades")[0]["n"], 2)

    def test_a_copy_with_a_valid_name_does_not_repeat_the_events(self):
        self.day(); I.scan(self.store, self.nt)
        n0 = self.store.q("SELECT COUNT(*) AS n FROM events")[0]["n"]
        shutil.copy(self.tele(), self.tele("SIM-1_20261209_20261209.jsonl"))                             # nombre válido: se lee
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["events"], self.store.q("SELECT COUNT(*) AS n FROM events")[0]["n"]), (0, n0))
        self.assertIn("1 avisos de NQMaster", " ".join(a["title"] for a in OV.build_overview(self.store, WED_10ET + 3_600_000)["alerts"]))
        w = line("2026-12-09T15:50:00Z", "warn", id="orden", msg="Order rejected by broker")
        self.write([w, w], mode="a")
        self.assertEqual(I.scan(self.store, self.nt)["events"], 2)       # dos avisos iguales en un mismo archivo son dos avisos

    def test_a_trade_while_the_account_was_flat_is_counted_and_flagged(self):
        # la estrategia la da por real y las fotos de ese rato dicen que la cuenta estaba plana: se cuenta igual (una foto no es prueba contra
        # una ejecución, y dos instancias opuestas en la misma cuenta la dejan plana siendo reales), pero queda como aviso para mirarla
        snap = lambda t, pos, spos: line(t, "state", **{**STATE, "pos": pos, "spos": spos})
        tr = lambda t, sig, a, b: line(t, "trade", **{**TRADE, "sig": sig, "in_et": f"2026-12-09 {a}", "out_et": f"2026-12-09 {b}"})
        self.write([snap("2026-12-09T15:04:00Z", 0, 1),                                                  # antes de la entrada: no cuenta
                    snap("2026-12-09T15:10:00Z", 0, 1), snap("2026-12-09T15:20:00Z", 0, 1), tr("2026-12-09T15:40:01Z", "ORB60", "10:05:00", "10:40:00"),
                    snap("2026-12-09T16:10:00Z", 0, 1), snap("2026-12-09T16:11:00Z", 1, 1), tr("2026-12-09T16:40:01Z", "MOM11", "11:05:00", "11:40:00"),
                    snap("2026-12-09T18:10:00Z", 0, 1), tr("2026-12-09T18:40:01Z", "VW13", "13:05:00", "13:40:00")])
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["trades"], self.store.q("SELECT COUNT(*) AS n FROM trades")[0]["n"]), (3, 3))
        ev = self.store.q("SELECT level, message FROM events WHERE ev='trade' ORDER BY id")
        self.assertEqual([e["level"] for e in ev], ["warn", "info", "info"])     # con una foto que sí muestra la posición, o con una sola foto, no hay aviso
        self.assertIn("en las 2 fotos", ev[0]["message"]); self.assertIn("Executions", ev[0]["message"])
        self.assertIn("1 avisos de NQMaster", " ".join(a["title"] for a in OV.build_overview(self.store, WED_10ET + 4 * 3_600_000)["alerts"]))

    def test_a_copy_of_the_day_file_is_not_read_twice(self):
        self.day(); I.scan(self.store, self.nt)
        for name in ("SIM-1_20261209 - copia.jsonl", "SIM-1_20261209-DESKTOP-7F3K2.jsonl", "SIM-1_20261209 (1).jsonl", "notas.jsonl"):
            shutil.copy(self.tele(), self.tele(name))
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["skipped"], st["trades"], st["events"], st["files"]), (4, 0, 0, 0))       # un nombre que no es <cuenta>_<fecha>.jsonl no se lee
        self.assertIn(("copias", "info"), {(a["code"], a["level"]) for a in OV.build_overview(self.store, WED_10ET)["alerts"]})
        shutil.copy(self.tele(), self.tele("SIM-1_20261210.jsonl"))      # una copia con nombre válido: las operaciones repetidas no suman
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["trades"], self.store.q("SELECT COUNT(*) AS n, SUM(pnl) AS p FROM trades")[0]), (0, {"n": 1, "p": 38.1}))
        two = [line("2026-12-11T15:40:01Z", "trade", **dict(TRADE, in_et="2026-12-11 10:05:00", out_et="2026-12-11 10:40:00"))] * 2
        self.write(two, name="SIM-1_20261211.jsonl"); self.write(two, name="SIM-1_20261212.jsonl")
        self.assertEqual(I.scan(self.store, self.nt)["trades"], 2)       # dos idénticas en un archivo valen dos; su copia entera, cero
        self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM trades")[0]["n"], 3)

    def test_entry_taken_while_still_virtual_is_shown_as_virtual(self):
        self.write([line("2026-12-09T15:05:00Z", "fill", sig="MOM1030", dir=1, qty=4, px=21500.25, hist=True),
                    line("2026-12-09T15:06:00Z", "fill", sig="ORB60", dir=1, qty=1, px=21500.25, hist=False),
                    line("2026-12-09T15:40:01Z", "trade", **{**TRADE, "sig": "MOM1030", "qty": 4, "pnl": -487.6, "hist": True})])
        st = I.scan(self.store, self.nt)
        ev = self.store.q("SELECT ev, message FROM events ORDER BY id")
        self.assertEqual([e["ev"] for e in ev], ["virtual", "fill", "virtual"]); self.assertIn("no llegó a la cuenta", ev[0]["message"])
        self.assertEqual((st["trades"], self.store.q("SELECT COUNT(*) AS n FROM trades")[0]["n"]), (0, 0))       # ni la entrada ni su cierre cuentan como reales

    def test_virtual_trade_from_the_loaded_history_is_not_counted(self):
        self.write([line("2026-12-09T15:40:01Z", "trade", **{**TRADE, "hist": True}), line("2026-12-09T15:50:01Z", "trade", **{**TRADE, "sig": "MOM11", "hist": False})])
        st = I.scan(self.store, self.nt)
        self.assertEqual(st["trades"], 1)
        self.assertEqual([t["sig"] for t in self.store.q("SELECT sig FROM trades")], ["MOM11"])
        ev = self.store.q("SELECT ev, message FROM events ORDER BY id")
        self.assertEqual([e["ev"] for e in ev], ["virtual", "trade"]); self.assertIn("posición virtual", ev[0]["message"])

    def test_source_is_upgraded_and_csv_does_not_overwrite(self):
        csv = ('Trade number,Instrument,Account,Market pos.,Qty,Entry price,Exit price,Entry time,Exit time,Entry name,Exit name,Profit,Commission\n'
               '1,NQ 03-27,SIM-1,Long,1,21000,21010,11/02/2026 10:05:00 AM,11/02/2026 10:40:00 AM,ORB60,Profit target,$18.10,$1.90\n')
        I.import_csv(self.store, csv, tz="America/New_York")
        a = self.store.q("SELECT * FROM accounts")[0]
        self.assertEqual((a["source"], a["instrument"], a["last_ts"]), ("csv", "NQ 03-27", G.utc_ms_from_et("2026-11-02 10:40:00")))    # la hora de la operación, no la de hoy
        self.day(); I.scan(self.store, self.nt)
        a = self.store.q("SELECT * FROM accounts")[0]
        self.assertEqual((a["source"], a["instrument"]), ("telemetry", "MNQ 03-27"))            # la telemetría manda
        I.import_csv(self.store, csv.replace("11/02", "11/03"), tz="America/New_York")
        a = self.store.q("SELECT * FROM accounts")[0]
        self.assertEqual((a["source"], a["instrument"]), ("telemetry", "MNQ 03-27"))            # un CSV posterior no la pisa
        self.assertEqual(a["last_ts"], I.parse_utc("2026-12-09T15:40:02Z"))                    # la última foto de la telemetría, no la hora de importar

    def test_text_log_is_fallback_only(self):
        logs = self.nt / I.LOG_DIR; logs.mkdir()
        body = ("07:30:00 2026-12-09 02:30 | NQM | LIVE on MNQ 03-27 | profile Ultra | contracts 2 | prop Funded | max open contracts 4\r\n"
                "10:05:01 2026-12-09 10:05 | NQM | ORB60 filled @ 21500.25\r\n10:40:00 2026-12-09 10:40 | NQM | ORB60 exit fill: Profit target x1 @ 21520.25\r\n"
                "10:41:00 2026-12-09 10:41 | NQM | health ORB60 n=3\r\n10:42:00 2026-12-09 10:42 | NQM | WARNING order rejected\r\nlínea suelta sin hora\r\n")
        (logs / "LOG-1_20261209.txt").write_text(body, encoding="utf-8", newline="")
        (logs / "SIM-1_20261209.txt").write_text(body, encoding="utf-8", newline="")
        (logs / "sinfecha.txt").write_text(body, encoding="utf-8", newline="")
        self.day()
        I.scan(self.store, self.nt)
        ev = self.store.q("SELECT ev, level FROM events WHERE account='LOG-1' ORDER BY id")
        self.assertEqual([e["ev"] for e in ev], ["start", "fill", "exit", "log"])
        self.assertEqual(ev[-1]["level"], "warn")
        a = self.store.q("SELECT * FROM accounts WHERE account='LOG-1'")[0]
        self.assertEqual((a["instrument"], a["profile"], a["contracts"], a["mode"], a["source"]), ("MNQ 03-27", "Ultra", 2, "Funded", "log"))
        self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM events WHERE src LIKE 'l:SIM-1%'")[0]["n"], 0)    # ese día ya tiene telemetría
        self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM events WHERE src LIKE 'l:sinfecha%'")[0]["n"], 0)

    def test_missing_folder(self):
        st = I.scan(self.store, self.tmp / "no existe")
        self.assertFalse(st["ok"])
        self.assertFalse(I.read_live(self.tmp / "no existe")["nt_ok"])

    def test_trade_day_rolls_at_18_et(self):
        self.assertEqual(I.trade_day("2026-12-09 17:59:59"), "2026-12-09")
        self.assertEqual(I.trade_day("2026-12-09 18:00:00"), "2026-12-10")
        self.assertEqual(I.trade_day("2026-12-31 20:00:00"), "2027-01-01")

    def test_read_live_files(self):
        (self.nt / "nqmaster_prop_SIM-1.txt").write_text("25400.00;20261209;25100.00;250.00;0;25300.50", encoding="utf-8")
        (self.nt / "nqmaster_edge_SIM-1.txt").write_text("Ultra;20261209;-1.5;12;1;3;LON ON07;x;20261101", encoding="utf-8")
        (self.nt / I.POS_DIR).mkdir(); (self.nt / I.POS_DIR / "G1_SIM-1_NQ.txt").write_text("-2;0;1", encoding="utf-8")
        (self.nt / "nqmaster_prop_ROTO.txt").write_text("basura", encoding="utf-8")
        lv = I.read_live(self.nt)
        self.assertEqual(lv["prop"]["SIM-1"]["peak"], 25400.0)
        self.assertNotIn("ROTO", lv["prop"])
        e = lv["edge"]["SIM-1"]
        self.assertEqual((e["alarm"], e["modules_off"], e["start"]), (True, ["LON", "ON07"], "20261101"))
        self.assertEqual((lv["positions"][0]["group"], lv["positions"][0]["account"], lv["positions"][0]["pos"], lv["positions"][0]["short"]), ("G1", "SIM-1", -2, True))
        self.assertFalse(lv["paused"])

    def test_pause_file(self):
        self.assertTrue(I.set_pause(self.nt, True, "test", "motivo uno"))
        p = self.nt / "pause_trading.txt"
        self.assertIn("motivo uno", p.read_text(encoding="utf-8"))
        I.set_pause(self.nt, True, "otro", "motivo dos")                 # ya estaba: no pisa la nota original
        self.assertIn("motivo uno", p.read_text(encoding="utf-8"))
        lv = I.read_live(self.nt)
        self.assertTrue(lv["paused"]); self.assertIn("motivo uno", lv["pause_note"])
        self.assertFalse(I.set_pause(self.nt, False, "test"))
        self.assertFalse(p.exists())
        I.set_pause(self.nt, False, "test")                              # borrar dos veces no falla
        with self.assertRaises(FileNotFoundError):
            I.set_pause(self.tmp / "no existe", True, "test")
        self.assertEqual(sorted(x.name for x in self.nt.iterdir()), [I.TELE_DIR])          # no dejó nada más en la carpeta

    def test_pause_never_touches_another_file(self):
        prop = self.nt / "nqmaster_prop_SIM-1.txt"; prop.write_text("25400.00;20261209;25100.00;250.00", encoding="utf-8")
        for name in ("nqmaster_prop_SIM-1.txt", "Config.xml", "../afuera.txt", "sub/pausa.txt", ""):
            for on in (True, False):
                with self.assertRaises(PermissionError, msg=f"{name!r} {on}"):
                    I.set_pause(self.nt, on, "test", pause_file=name)
        self.assertEqual(prop.read_text(encoding="utf-8"), "25400.00;20261209;25100.00;250.00")
        big = self.nt / "pausa.txt"; big.write_text("x" * (I.MAX_PAUSE_BYTES + 1), encoding="utf-8")
        with self.assertRaises(PermissionError):
            I.set_pause(self.nt, False, "test", pause_file="pausa.txt")                   # demasiado grande para ser una nota de pausa
        self.assertTrue(big.exists())
        (self.nt / "carpeta.txt").mkdir()
        with self.assertRaises(PermissionError):
            I.set_pause(self.nt, False, "test", pause_file="carpeta.txt")                 # una carpeta con ese nombre tampoco
        outside = self.tmp / "afuera.txt"
        os.symlink(outside, self.nt / "pause_trading.txt")                               # un enlace que no apunta a nada, hacia fuera de la carpeta
        with self.assertRaises(PermissionError):
            I.set_pause(self.nt, True, "test")
        self.assertFalse(outside.exists())                                               # pausar no escribió a través del enlace
        os.unlink(self.nt / "pause_trading.txt")
        real_open = open
        def racing(path, mode="r", *a, **k):                                             # otro proceso crea el archivo justo antes: no se pisa
            if "x" in mode:
                Path(path).write_text("nota ajena", encoding="utf-8")
            return real_open(path, mode, *a, **k)
        with mock.patch("builtins.open", side_effect=racing):
            self.assertTrue(I.set_pause(self.nt, True, "test", "mía"))
        self.assertEqual((self.nt / "pause_trading.txt").read_text(encoding="utf-8"), "nota ajena")


CSV_US = ('Trade number,Instrument,Account,Strategy,Market pos.,Qty,Entry price,Exit price,Entry time,Exit time,Entry name,Exit name,Profit,Cum. net profit,Commission\n'
          '1,MNQ 03-27,Sim101,NQMaster,Long,1,21500.25,21520.25,12/10/2026 10:05:00 AM,12/10/2026 10:40:00 AM,ORB60,Profit target,$38.10,$38.10,$1.90\n'
          '2,MNQ 03-27,Sim101,NQMaster,Short,2,21510.00,21525.00,12/10/2026 1:05:00 PM,12/10/2026 1:20:00 PM,VW13,Stop loss,($63.80),($25.70),$3.80\n'
          '3,MNQ 03-27,Sim101,NQMaster,Long,1,21500.00,21700.00,12/11/2026 7:05:00 PM,12/11/2026 7:20:00 PM,LATE15,Profit target,"$1,234.50","$1,208.80",$1.90\n')
CSV_AR = ('Trade number;Instrument;Account;Market pos.;Qty;Entry price;Exit price;Entry time;Exit time;Entry name;Exit name;Profit;Commission\n'
          '1;MNQ 03-27;Sim101;Long;1;21500,25;21520,25;13/12/2026 10:05:00;13/12/2026 10:40:00;ORB60;Profit target;$ 38,10;$ 1,90\n'
          '2;MNQ 03-27;Sim101;Short;2;21510,00;21525,00;14/12/2026 1:05:00 p. m.;14/12/2026 1:20:00 p. m.;VW13;Stop loss;($ 63,80);$ 3,80\n'
          '3;MNQ 03-27;Sim101;Long;1;21500,00;21700,00;14/12/2026 15:05:00;14/12/2026 15:20:00;LATE15;Profit target;$ 1.234,50;$ 1,90\n')


class ImportCsv(PanelCase):
    def test_us_format(self):
        r = I.import_csv(self.store, CSV_US, tz="America/New_York")
        self.assertEqual((r["rows"], r["new"], r["bad"], r["accounts"]), (3, 3, 0, ["Sim101"]))
        t = self.store.q("SELECT * FROM trades ORDER BY in_et")
        self.assertEqual([x["pnl"] for x in t], [38.1, -63.8, 1234.5])
        self.assertEqual([x["dir"] for x in t], [1, -1, 1])
        self.assertEqual([x["qty"] for x in t], [1, 2, 1])
        self.assertEqual((t[0]["in_et"], t[1]["in_et"]), ("2026-12-10 10:05:00", "2026-12-10 13:05:00"))      # mes/día: 10 de diciembre
        self.assertEqual(t[2]["day"], "2026-12-12")                     # cerró después de las 18:00 ET: cuenta para el día siguiente
        self.assertEqual(t[0]["in_px"], 21500.25)
        self.assertEqual((r["date_order"], r["date_ambiguous"]), ("mes/día", True))

    def test_argentine_format(self):
        r = I.import_csv(self.store, "\ufeff" + CSV_AR, account="Mi cuenta", tz="America/New_York")
        self.assertEqual((r["rows"], r["new"], r["bad"], r["accounts"]), (3, 3, 0, ["Mi cuenta"]))
        t = self.store.q("SELECT * FROM trades ORDER BY in_et")
        self.assertEqual([x["pnl"] for x in t], [38.1, -63.8, 1234.5])
        self.assertEqual([x["in_et"] for x in t], ["2026-12-13 10:05:00", "2026-12-14 13:05:00", "2026-12-14 15:05:00"])
        self.assertEqual((t[0]["in_px"], t[0]["comm"]), (21500.25, 1.9))
        self.assertEqual((r["date_order"], r["date_ambiguous"]), ("día/mes", False))

    def test_time_zone_conversion(self):
        I.import_csv(self.store, CSV_AR, tz="UTC")
        t = self.store.q("SELECT in_et FROM trades ORDER BY in_et")
        self.assertEqual(t[0]["in_et"], "2026-12-13 05:05:00")          # diciembre: Nueva York = UTC − 5

    def test_importing_twice_adds_nothing(self):
        I.import_csv(self.store, CSV_US, tz="America/New_York")
        r = I.import_csv(self.store, CSV_US, tz="America/New_York")
        self.assertEqual(r["new"], 0)
        self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM trades")[0]["n"], 3)

    def test_bad_files_are_rejected_with_a_reason(self):
        with self.assertRaisesRegex(ValueError, "Trade number"):
            I.import_csv(self.store, "a,b\n1,2\n")
        with self.assertRaisesRegex(ValueError, "faltan columnas.*Profit"):
            I.import_csv(self.store, "Trade number,Entry name,Entry time,Exit time,Qty\n1,X,a,b,1\n")
        with self.assertRaisesRegex(ValueError, "zona horaria"):
            I.import_csv(self.store, CSV_US, tz="Marte/Olimpo")

    def test_bad_rows_are_counted_not_fatal(self):
        rows = CSV_US.split("\n")
        rows[2] = rows[2].replace("12/10/2026 1:05:00 PM", "nunca")
        rows[3] = rows[3].replace("12/11/2026 7:20:00 PM", "12/11/2026 6:20:00 PM")         # sale antes de entrar
        r = I.import_csv(self.store, "\n".join(rows), tz="America/New_York")
        self.assertEqual((r["new"], r["bad"]), (1, 2))

    def test_date_order(self):
        self.assertEqual(I._date_order(["13/10/2026 01:00:00"], True), ("dmy", False))
        self.assertEqual(I._date_order(["10/13/2026 01:00:00"], False), ("mdy", False))
        self.assertEqual(I._date_order(["10/12/2026 01:00:00"], True), ("mdy", True))
        self.assertEqual(I._date_order(["10/12/2026 01:00:00"], False), ("dmy", True))
        self.assertEqual(I._date_order(["2026-12-10 01:00:00"], False), ("dmy", True))


# ---------------------------------------------------------------------------- contrato con NQMaster.cs
SAMPLE = {"eq": 25300.5, "un": -12.5, "start": 25000, "thr": 24400, "peak": 25400, "day0": 25100, "best": 250, "mode": "Eval", "preset": "Lucid25K",
          "profile": "Ultra", "pos": -1, "paused": True, "status": "ok", "target": 1250, "payout_at": 1000, "dd": 1000, "contracts": 2, "sim": True,
          "sig": "ORB60", "dir": -1, "qty": 2, "in_px": 21500.25, "out_px": 21480.25, "pnl": 76.2, "comm": 3.8, "in_et": "2026-12-09 10:05:00",
          "out_et": "2026-12-09 10:40:00", "exit": "Profit target", "instrument": "MNQ 03-27", "px": 21500.25, "name": "Stop loss",
          "spos": -1, "q_mom1030": 8, "q_cpi09": 8, "hist": False}
FLAGS = {"hist"}              # claves de un evento que el panel usa para decidir y no guarda como columna
ENVELOPE = {"t", "ev", "acct", "bar"}


def cs_templates():
    src = read("NQMaster.cs")
    return {ev: t.replace('\\"', '"') for ev, t in
            re.findall(r'Tele\("(\w+)", string\.Format\(CultureInfo\.InvariantCulture, "((?:[^"\\]|\\.)*)"', src)}


class Contract(PanelCase):
    """NQMaster.cs escribe, nqpanel lee: si uno cambia una clave y el otro no, falla acá y no en la PC de Federico."""

    def lines(self):
        out = {}
        for ev, body in cs_templates().items():
            keys = re.findall(r'"(\w+)":"?\{\d+\}"?', body)
            self.assertEqual(len(keys), len(re.findall(r"\{\d+\}", body)), ev)
            for k in keys:
                self.assertIn(k, SAMPLE, f"NQMaster.cs escribe la clave nueva '{k}' en el evento {ev}: enseñale al panel qué hacer con ella")
            txt = re.sub(r'"(\w+)":"?\{\d+\}"?', lambda m: f'"{m.group(1)}":{json.dumps(SAMPLE[m.group(1)])}', body)
            out[ev] = (keys, '{"t":"2026-12-09T15:40:01Z","ev":"%s","acct":"SIM-1","bar":"2026-12-09 10:40",%s}' % (ev, txt))
        return out

    def test_envelope(self):
        tele = read("NQMaster.cs"); a = tele.index("private void Tele(string ev, string body)")
        env = set(re.findall(r'\\"(\w+)\\":', tele[a:tele.index("private void TeleState()", a)]))
        self.assertEqual(env, ENVELOPE)

    def test_every_key_the_strategy_writes_lands_in_the_store(self):
        L = self.lines()
        self.assertEqual(set(L), {"start", "state", "fill", "exit", "trade"})
        self.write([L[ev][1] for ev in ("start", "state", "fill", "exit", "trade")])
        st = I.scan(self.store, self.nt)
        self.assertEqual((st["bad"], st["state"], st["trades"]), (0, 1, 1))
        s = self.store.q("SELECT * FROM state")[0]
        for k in L["state"][0]:
            self.assertEqual(s[k], SAMPLE[k] if not isinstance(SAMPLE[k], bool) else int(SAMPLE[k]), "state." + k)
        t = self.store.q("SELECT * FROM trades")[0]
        col = {"exit": "exit_name"}
        for k in set(L["trade"][0]) - FLAGS:
            self.assertEqual(t[col.get(k, k)], SAMPLE[k], "trade." + k)
        self.assertEqual(FLAGS - set(L["trade"][0]), set())
        a = self.store.q("SELECT * FROM accounts")[0]
        for k in L["start"][0]:
            self.assertEqual(a[k], SAMPLE[k] if not isinstance(SAMPLE[k], bool) else int(SAMPLE[k]), "start." + k)
        msg = {r["ev"]: r["message"] for r in self.store.q("SELECT ev, message FROM events")}
        self.assertIn("ORB60 entrada corta x2 @ 21500.25", msg["fill"])
        self.assertIn("ORB60 salida (Stop loss) x2 @ 21500.25", msg["exit"])

    def test_panel_reads_no_key_the_strategy_does_not_write(self):
        written = ENVELOPE | {"id", "msg"}
        for keys, _ in self.lines().values():
            written |= set(keys)
        src = (ROOT / "nqpanel" / "ingest.py").read_text(encoding="utf-8")
        body = src[src.index("def _tele_line("):src.index("# ---------------------------------------------------------------------------- log de texto")]
        used = set(re.findall(r'o\.get\("(\w+)"\)', body)) | set(re.findall(r'o\["(\w+)"\]', body))
        self.assertTrue(used, "no encontré lecturas en _tele_line")
        self.assertEqual(used - written, set())

    def test_demo_generator_writes_the_same_events(self):
        src = (ROOT / "nqpanel" / "demo.py").read_text(encoding="utf-8")
        tpl = {ev: set(k) for ev, (k, _) in self.lines().items()}
        for ev, keys in tpl.items():
            m = re.search(r'emit\(\w+, "%s", ' % ev, src)
            self.assertIsNotNone(m, ev)
            i, depth = m.end(), 1
            while depth:                                                # hasta el paréntesis que cierra la llamada
                depth += {"(": 1, ")": -1}.get(src[i], 0); i += 1
            self.assertEqual(set(re.findall(r"(\w+)=(?!=)", src[m.end():i - 1])), keys, "demo: evento " + ev)


# ---------------------------------------------------------------------------- horario
class Guard(PanelCase):
    def test_new_york_time_matches_the_us_rule(self):
        u = lambda s: datetime.strptime(s, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        f = lambda s: G.et_from_utc(u(s)).strftime("%Y-%m-%d %H:%M:%S")
        self.assertEqual(f("2026-03-08 06:59:59"), "2026-03-08 01:59:59")       # todavía invierno
        self.assertEqual(f("2026-03-08 07:00:00"), "2026-03-08 03:00:00")       # empieza el horario de verano
        self.assertEqual(f("2026-11-01 05:59:59"), "2026-11-01 01:59:59")
        self.assertEqual(f("2026-11-01 06:00:00"), "2026-11-01 01:00:00")       # vuelve el de invierno
        self.assertEqual(f("2027-03-14 07:00:00"), "2027-03-14 03:00:00")
        try:
            from zoneinfo import ZoneInfo
            ny = ZoneInfo("America/New_York")
        except Exception:
            self.skipTest("sin base de zonas horarias")
        for ms in range(I.parse_utc("2024-01-01T00:00:00Z"), I.parse_utc("2029-01-01T00:00:00Z"), 13 * 3600 * 1000 + 777_000):
            d = datetime.fromtimestamp(ms / 1000, timezone.utc)
            self.assertEqual(G.et_from_utc(d), d.astimezone(ny).replace(tzinfo=None))

    def test_inverse(self):
        for s in ("2026-12-09 10:05:00", "2026-07-01 09:30:00", "2026-03-08 03:00:00", "2026-11-01 00:30:00", "2026-11-01 02:00:00"):
            ms = G.utc_ms_from_et(s)
            self.assertEqual(G.et_from_utc(datetime.fromtimestamp(ms / 1000, timezone.utc)).strftime("%Y-%m-%d %H:%M:%S"), s)

    def test_money_format(self):
        self.assertEqual([G._usd(1234.4), G._usd(-650), G._usd(0), G._usd(-12.34, 1), G._usd(1234567.891, 2)], ["$1.234", "−$650", "$0", "−$12,3", "$1.234.567,89"])

    def test_market_hours(self):
        at = lambda et: G.market_open(G.utc_ms_from_et(et))
        self.assertFalse(at("2026-12-12 12:00:00"))          # sábado
        self.assertFalse(at("2026-12-13 17:59:00"))          # domingo antes de las 18
        self.assertTrue(at("2026-12-13 18:00:00"))
        self.assertTrue(at("2026-12-11 16:59:00"))           # viernes
        self.assertFalse(at("2026-12-11 17:00:00"))
        self.assertFalse(at("2026-12-09 17:30:00"))          # corte diario
        self.assertTrue(at("2026-12-09 18:00:00"))
        self.assertTrue(at("2026-12-09 03:00:00"))

    def codes(self, now=WED_10ET, **settings):
        ov = OV.build_overview(self.store, now)
        return {(a["code"], a["level"]) for a in ov["alerts"]}

    def test_alerts(self):
        self.assertIn(("sin_datos", "info"), self.codes())
        ok = dict(STATE, eq=25300, thr=24400, day0=25250)
        self.write([line("2026-12-09T14:59:00Z", "state", **ok)])
        I.scan(self.store, self.nt)
        self.assertEqual(self.codes(), set())
        self.assertIn(("sin_senal", "warn"), self.codes(now=WED_10ET + 30 * 60_000))                   # 31 min sin escribir, mercado abierto
        self.assertNotIn("sin_senal", {c for c, _ in self.codes(now=G.utc_ms_from_et("2026-12-12 12:00:00"))})     # sábado: silencio normal
        week = G.utc_ms_from_et("2026-12-16 10:00:00")
        self.assertEqual(self.codes(now=week), set())                    # plana y muda hace una semana: cuenta inactiva, sin avisos
        self.assertTrue(OV.build_overview(self.store, week)["accounts"][0]["inactive"])
        self.write([line("2026-12-09T14:59:30Z", "state", **dict(ok, pos=1))], mode="a"); I.scan(self.store, self.nt)
        self.assertIn(("sin_senal", "error"), self.codes(now=WED_10ET + 30 * 60_000))                  # con posición abierta es grave
        self.assertIn(("sin_senal", "error"), self.codes(now=week))      # con posición abierta nunca pasa a inactiva
        self.assertFalse(OV.build_overview(self.store, week)["accounts"][0]["inactive"])
        self.write([line("2026-12-09T14:59:40Z", "state", **dict(ok, eq=24600))], mode="a"); I.scan(self.store, self.nt)
        self.assertIn(("colchon", "warn"), self.codes())                                               # queda 20 % del drawdown
        self.assertIn(("dia", "warn"), self.codes())                                                   # −650 en el día, más del 40 % del drawdown
        self.write([line("2026-12-09T14:59:50Z", "state", **dict(ok, eq=24480))], mode="a"); I.scan(self.store, self.nt)
        self.assertIn(("colchon", "error"), self.codes())
        self.write([line("2026-12-09T14:59:55Z", "state", **dict(ok, eq=24400))], mode="a"); I.scan(self.store, self.nt)
        self.assertIn(("limite", "error"), self.codes())
        self.write([line("2026-12-09T14:59:58Z", "state", **dict(ok, eq=26250))], mode="a"); I.scan(self.store, self.nt)
        self.assertIn(("objetivo", "info"), self.codes())
        I.set_pause(self.nt, True, "test")
        self.assertIn(("pausa", "warn"), self.codes())

    def test_open_position_counts_against_the_cushion(self):
        # saldo cerrado 25.300 con −800 abiertos: el colchón real es 100, no 900, y el día va −750
        self.write([line("2026-12-09T14:59:30Z", "state", **dict(STATE, eq=25300, un=-800, thr=24400, day0=25250, pos=1, spos=1))])
        I.scan(self.store, self.nt)
        a = OV.build_overview(self.store, WED_10ET)["accounts"][0]
        self.assertEqual((a["eq"], a["un"], a["eq_live"], a["cushion"], a["day_pnl"]), (25300.0, -800.0, 24500.0, 100.0, -750.0))
        self.assertAlmostEqual(a["cushion_frac"], 0.10)
        codes = self.codes()
        self.assertIn(("colchon", "warn"), codes); self.assertIn(("dia", "warn"), codes)
        self.write([line("2026-12-09T14:59:40Z", "state", **dict(STATE, eq=25300, un=-950, thr=24400, day0=25250, pos=1, spos=1))], mode="a")
        I.scan(self.store, self.nt)
        self.assertIn(("limite", "error"), self.codes())                                               # −50: ya cruzó el límite con lo abierto
        self.assertEqual(OV.build_overview(self.store, WED_10ET)["accounts"][0]["profit"], 300.0)      # la meta se mide sobre lo cerrado

    def test_open_position_with_an_old_snapshot_is_flagged(self):
        self.write([line("2026-12-09T14:55:00Z", "state", **dict(STATE, pos=1, spos=1, un=40))])
        I.scan(self.store, self.nt)
        self.assertIn(("abierto_viejo", "warn"), self.codes())                                         # 5 minutos sin foto con una posición abierta
        self.assertTrue(OV.build_overview(self.store, WED_10ET)["accounts"][0]["open_stale"])
        self.assertNotIn("abierto_viejo", {c for c, _ in self.codes(now=I.parse_utc("2026-12-09T14:56:00Z"))})
        self.assertIn(("sin_senal", "error"), self.codes(now=WED_10ET + 30 * 60_000))                  # pasado el umbral manda el aviso mayor
        self.assertNotIn("abierto_viejo", {c for c, _ in self.codes(now=WED_10ET + 30 * 60_000)})

    def test_account_and_strategy_positions(self):
        add = lambda t, mode="a", **k: (self.write([line(t, "state", **dict(STATE, **k))], mode=mode), I.scan(self.store, self.nt))
        add("2026-12-09T14:58:30Z", mode="w", pos=0, spos=1)
        self.assertNotIn("posicion", {c for c, _ in self.codes()})                                     # una sola foto distinta: puede ser el instante entre el fill y la cuenta
        self.assertEqual(OV.build_overview(self.store, WED_10ET)["accounts"][0]["pos_mismatch_n"], 1)
        add("2026-12-09T14:59:30Z", pos=0, spos=1)
        self.assertIn(("posicion", "warn"), self.codes())                                              # dos seguidas: posición virtual del historial
        late = G.utc_ms_from_et("2026-12-09 10:30:00")                                                 # media hora sin escribir, con la cuenta plana
        self.assertIn(("sin_senal", "warn"), self.codes(now=late))                                     # aviso, no error: no hay nada abierto en la cuenta
        self.assertIn("posición virtual", [a for a in OV.build_overview(self.store, late)["alerts"] if a["code"] == "sin_senal"][0]["detail"])
        self.assertTrue(OV.build_overview(self.store, G.utc_ms_from_et("2026-12-16 10:00:00"))["accounts"][0]["inactive"])       # y días después es historia
        add("2026-12-09T14:59:40Z", pos=-1, spos=1)
        self.assertIn(("posicion", "error"), self.codes())
        self.assertIn(("sin_senal", "error"), self.codes(now=late))                                    # con una posición en la cuenta el silencio sí es grave
        self.assertFalse(OV.build_overview(self.store, G.utc_ms_from_et("2026-12-16 10:00:00"))["accounts"][0]["inactive"])
        add("2026-12-09T14:59:50Z", pos=1, spos=1)
        self.assertNotIn("posicion", {c for c, _ in self.codes()})
        add("2026-12-09T14:59:52Z", pos=1, spos=0)
        self.assertNotIn("posicion", {c for c, _ in self.codes()})                                     # la cuenta de fotos distintas arranca de nuevo
        self.write([line("2026-12-09T14:59:55Z", "state", **dict(STATE, pos=1))], mode="a"); I.scan(self.store, self.nt)     # telemetría vieja, sin spos
        self.assertNotIn("posicion", {c for c, _ in self.codes()})

    def test_silence_is_counted_from_the_reopen(self):
        self.write([line("2026-12-09T21:59:00Z", "state", **STATE)]); I.scan(self.store, self.nt)      # última foto 16:59 de Nueva York
        at = lambda et: {c for c, _ in self.codes(now=G.utc_ms_from_et(et))}
        self.assertNotIn("sin_senal", at("2026-12-09 17:30:00"))                                       # corte diario
        self.assertNotIn("sin_senal", at("2026-12-09 18:10:00"))                                       # reabrió hace 10 minutos: 71 de silencio no son una falla
        self.assertIn("sin_senal", at("2026-12-09 18:20:00"))                                          # 20 minutos abierta y sin escribir, sí
        self.assertEqual(G.open_for_s(G.utc_ms_from_et("2026-12-09 18:10:00")), 600.0)
        self.assertEqual(G.open_for_s(G.utc_ms_from_et("2026-12-10 03:00:00")), 9 * 3600.0)
        self.assertEqual(G.open_for_s(G.utc_ms_from_et("2026-12-14 09:30:00")), 15.5 * 3600.0)         # lunes: abrió el domingo a las 18
        self.assertIsNone(G.open_for_s(G.utc_ms_from_et("2026-12-12 12:00:00")))

    def test_pause_ack(self):
        m = 60_000
        live = {"paused": True, "pause_since": 1000 * m}
        acct = lambda name, ts, paused, age=30, **k: {"account": name, "state_ts": ts, "paused": paused, "age_s": age, **k}
        got = G.pause_ack(live, [acct("A", 1005 * m, True), acct("B", 1005 * m, False), acct("C", 1001 * m, False), acct("D", 990 * m, False, age=3600),
                                 acct("E", 1005 * m, False, inactive=True), {"account": "F", "state_ts": None, "age_s": None}], 900, 1006 * m)
        self.assertEqual(got, {"yes": ["A"], "no": ["B"], "unknown": ["C", "D"], "foreign": []})       # C: la foto es de antes de que pudiera verlo
        got = G.pause_ack({"paused": False}, [acct("A", 1005 * m, True), acct("B", 1005 * m, False), acct("D", 990 * m, True, age=3600)], 900, 1006 * m)
        self.assertEqual(got, {"yes": [], "no": [], "unknown": [], "foreign": ["A"]})
        # recién reanudado: la última foto todavía dice "en pausa" y es anterior a que la estrategia pudiera ver que el archivo ya no está
        resumed = {"paused": False, "pause_seen": 1005 * m}
        self.assertEqual(G.pause_ack(resumed, [acct("A", 1005 * m, True)], 900, 1006 * m)["foreign"], [])
        self.assertEqual(G.pause_ack(resumed, [acct("A", 1007 * m, True)], 900, 1008 * m)["foreign"], [])      # 2 minutos después: todavía dentro del margen
        self.assertEqual(G.pause_ack(resumed, [acct("A", 1008 * m, True)], 900, 1009 * m)["foreign"], ["A"])   # sigue diciéndolo pasado el margen: es otro archivo

    def test_pause_seen_is_bounded_and_never_breaks_the_view(self):
        import sqlite3
        self.write([line("2026-12-09T14:59:00Z", "state", **STATE)]); I.scan(self.store, self.nt)
        now, m = WED_10ET, 60_000
        # una marca del futuro (el reloj de la PC estuvo adelantado durante una pausa) se corrige aunque ya no haya pausa...
        self.store.set("pause_seen_ts", now + 180 * m)
        ov = OV.build_overview(self.store, now)
        self.assertEqual((ov["live"]["pause_seen"], self.store.get("pause_seen_ts")), (now, now))
        # ...y entonces una pausa ajena (la estrategia dice "en pausa" y el panel no ve su archivo) vuelve a verse
        self.write([line("2026-12-09T15:05:00Z", "state", **{**STATE, "paused": True})], mode="a"); I.scan(self.store, self.nt)
        ov = OV.build_overview(self.store, now + 6 * m)
        self.assertEqual(ov["live"]["pause_ack"]["foreign"], ["SIM-1"]); self.assertIn("pausa_ajena", {a["code"] for a in ov["alerts"]})
        # con la pausa del panel puesta: a lo sumo una escritura cada 20 s
        I.set_pause(self.nt, True, "test")
        t0 = now + 10 * m
        OV.build_overview(self.store, t0); self.assertEqual(self.store.get("pause_seen_ts"), t0)
        OV.build_overview(self.store, t0 + 15_000); self.assertEqual(self.store.get("pause_seen_ts"), t0)
        OV.build_overview(self.store, t0 + 21_000); self.assertEqual(self.store.get("pause_seen_ts"), t0 + 21_000)
        # una vista de prueba (record=False) no anota nada
        before = self.store.q("SELECT key, value, updated_at FROM settings ORDER BY key")
        ov = OV.build_overview(self.store, t0 + m, record=False)
        self.assertEqual((ov["live"]["pause_seen"], self.store.q("SELECT key, value, updated_at FROM settings ORDER BY key")), (t0 + m, before))
        # y si la base no deja escribir, la vista sale igual (r3: /api/state devolvía 500 justo con pausa puesta y la base ocupada)
        with mock.patch.object(self.store, "set", side_effect=sqlite3.OperationalError("database is locked")):
            ov = OV.build_overview(self.store, t0 + 2 * m)
        self.assertEqual((ov["live"]["paused"], ov["live"]["pause_seen"]), (True, t0 + 2 * m))

    def test_a_reader_that_stopped_is_an_error(self):
        wall = G.now_ms()
        h = {"on": True, "every_s": 3.0, "started": wall - 600_000, "last_try": wall - 1000, "last_ok": wall - 1000, "streak": 0, "error": ""}
        self.assertEqual((G.ingest_stuck(h, wall), G.ingest_stuck(None, wall), G.ingest_stuck({}, wall)), ("", "", ""))
        self.assertIn("no hubo otra", G.ingest_stuck({**h, "last_try": wall - 130_000}, wall))                  # colgado o terminado
        self.assertEqual(G.ingest_stuck({**h, "last_try": wall - 110_000}, wall), "")
        self.assertEqual(G.ingest_stuck({**h, "on": False, "last_try": wall - 130_000}, wall), "")             # apagado a propósito
        self.assertIn("no hubo otra", G.ingest_stuck({**h, "last_try": 0, "last_ok": 0, "started": wall - 130_000}, wall))      # encendido y sin una sola pasada
        self.assertEqual(G.ingest_stuck({**h, "every_s": 60.0, "last_try": wall - 500_000}, wall), "")         # con un intervalo largo el margen es 10 pasadas
        bad = {**h, "streak": 2, "last_ok": wall - 40_000, "error": "OperationalError: database is locked"}
        self.assertIn("database is locked", G.ingest_stuck(bad, wall))                                          # corre, pero no logra guardar
        self.assertEqual(G.ingest_stuck({**bad, "last_ok": wall - 10_000}, wall), "")                          # un tropiezo de segundos no es una parada
        self.assertEqual(G.ingest_stuck({**bad, "streak": 1}, wall), "")
        self.write([line("2026-12-09T14:59:00Z", "state", **STATE)]); I.scan(self.store, self.nt)
        self.store.beat("ingest", {"ok": False, "error": "viejo"})                                             # el último latido guardado dice otra cosa
        self.store.ingest_health = {**h, "last_try": G.now_ms() - 130_000}
        codes = self.codes()
        self.assertIn(("ingesta_parada", "error"), codes); self.assertNotIn("ingesta", {c for c, _ in codes})   # el aviso mayor reemplaza al menor
        self.store.ingest_health = None
        self.assertIn(("ingesta", "warn"), self.codes())

    def test_alert_folder_missing_and_cash(self):
        with mock.patch.dict(os.environ, {"NQPANEL_NT_DIR": str(self.tmp / "no existe")}):
            self.assertEqual(self.codes(), {("carpeta", "error")})
        self.store.set("bankroll_start", 50.0)
        self.store.x("INSERT INTO ledger (date, kind, amount, account, note, created_at) VALUES ('2026-12-01','eval',-10,'','',0)")
        self.assertIn(("caja", "warn"), self.codes())                   # quedan 40 y la eval cuesta más


# ---------------------------------------------------------------------------- cuentas
class Metrics(PanelCase):
    def test_clock_going_backwards_gives_no_negative_age(self):
        self.write([line("2026-12-09T15:00:30Z", "state", **STATE)]); I.scan(self.store, self.nt)
        a = OV.build_overview(self.store, WED_10ET)["accounts"][0]       # el panel cree que son las 15:00:00 y la foto dice 15:00:30
        self.assertEqual(a["age_s"], 0.0)
        self.write([line("2026-12-09T15:00:40Z", "state", **dict(STATE, pos=1, spos=1))], mode="a"); I.scan(self.store, self.nt)
        a = OV.build_overview(self.store, WED_10ET)["accounts"][0]       # con una posición abierta y la foto "del futuro" tampoco figura como vieja
        self.assertEqual((a["pos"], a["age_s"], a["open_stale"]), (1, 0.0, False))
        self.assertTrue(OV.build_overview(self.store, WED_10ET + 10 * 60_000)["accounts"][0]["open_stale"])      # y diez minutos después sí

    def test_kpis(self):
        k = M.kpis([100.0, -50.0, 30.0, -80.0, 60.0])
        self.assertEqual((k["n"], k["pnl"], k["wr"], k["max_dd"]), (5, 60.0, 0.6, 100.0))
        self.assertAlmostEqual(k["pf"], 190 / 130); self.assertAlmostEqual(k["avg_win"], 190 / 3); self.assertAlmostEqual(k["avg_loss"], -65.0)
        self.assertEqual(M.kpis([])["n"], 0)
        self.assertIsNone(M.kpis([10.0])["pf"])                         # sin pérdidas no hay profit factor: no se inventa

    def test_daily(self):
        d = M.daily([{"day": "2026-12-09", "pnl": 10.0}, {"day": "2026-12-10", "pnl": -4.0}, {"day": "2026-12-09", "pnl": 5.0}])
        self.assertEqual([(x["date"], x["pnl"], x["cum"], x["trades"], x["wins"]) for x in d], [("2026-12-09", 15.0, 15.0, 2, 2), ("2026-12-10", -4.0, 11.0, 1, 0)])

    def test_modules_against_reference(self):
        ref = {"modules": {"A": {"REAL": {"n": 400, "wr": 0.6, "avg": 10.0, "sd": 50.0, "pf": 1.4}}, "B": {"REAL": {"n": 5, "wr": 0.5, "avg": 1.0, "sd": 1.0, "pf": 1.0}}}}
        tr = lambda sig, pnl, n, acct="mnq", qty=1: [{"sig": sig, "pnl": pnl, "qty": qty, "account": acct}] * n
        rows = {r["sig"]: r for r in M.modules(tr("A", 10.0, 25) + tr("B", 1.0, 30) + tr("A", 5.0, 3, "x"), ref, {"mnq": 1.0})["rows"]}
        self.assertEqual(rows["B"]["status"], "sin referencia")         # la referencia con menos de 20 operaciones no se usa
        low = M.modules(tr("A", -20.0, 25), ref, {"mnq": 1.0})
        self.assertEqual((low["rows"][0]["status"], low["rows"][0]["z"]), ("muy por debajo", -3.0))
        self.assertEqual(low["total"]["status"], "pocas operaciones")   # menos de 60 en total: no concluye
        self.assertEqual(M.modules(tr("A", -6.0, 25), ref, {"mnq": 1.0})["rows"][0]["status"], "por debajo")
        self.assertEqual(M.modules(tr("A", 9.0, 25), ref, {"mnq": 1.0})["rows"][0]["status"], "en línea")
        self.assertEqual(M.modules(tr("A", -500.0, 10), ref, {"mnq": 1.0})["rows"][0]["status"], "pocas operaciones")
        nq = M.modules(tr("A", 200.0, 25, "nq", 2), ref, {"nq": 10.0})["rows"][0]        # 2 contratos NQ: 200 USD = 10 por contrato MNQ
        self.assertAlmostEqual(nq["avg"], 10.0); self.assertEqual((nq["usd"], nq["expected"], nq["z"]), (5000.0, 5000.0, 0.0))
        self.assertEqual(M.scale_of("NQ 03-27"), 10.0); self.assertEqual(M.scale_of("MNQ 03-27"), 1.0); self.assertEqual(M.scale_of(None), 1.0)

    def test_ledger(self):
        self.store.set("bankroll_start", 1000.0)
        for d, k, a in (("2026-12-01", "eval", -89.0), ("2026-12-20", "eval", -89.0), ("2027-01-15", "cobro", 800.0), ("2027-01-16", "activacion", -50.0)):
            self.store.x("INSERT INTO ledger (date, kind, amount, account, note, created_at) VALUES (?,?,?,'','',0)", (d, k, a))
        v = M.ledger_view(self.store)
        self.assertEqual((v["cash"], v["low"], v["spent"], v["paid"], v["net"], v["evals"], v["payouts"], v["first_fee"], v["first_payout"]),
                         (1572.0, 822.0, 228.0, 800.0, 572.0, 2, 1, "2026-12-01", "2027-01-15"))
        self.assertEqual(v["rows"][0]["cash"], 1572.0)                   # lo más nuevo primero, con el saldo corrido

    def test_account_view(self):
        self.day(); I.scan(self.store, self.nt)
        ov = OV.build_overview(self.store, WED_10ET + 41 * 60_000)
        a = ov["accounts"][0]
        self.assertAlmostEqual(a["profit"], 338.6); self.assertAlmostEqual(a["cushion"], 938.6); self.assertAlmostEqual(a["cushion_frac"], 0.9386)
        self.assertAlmostEqual(a["day_pnl"], 238.6)
        self.assertEqual((a["goal"]["kind"], a["goal"]["at"]), ("objetivo de la evaluación", 1250.0)); self.assertAlmostEqual(a["goal"]["frac"], 338.6 / 1250)
        self.assertEqual((a["trades"]["n"], a["trades"]["pnl"], a["days"], a["sim"]), (1, 38.1, 1, True))
        self.write([line("2026-12-09T15:50:00Z", "state", **dict(STATE, mode="Funded", eq=25700, payout_at=1000, target=0))], mode="a"); I.scan(self.store, self.nt)
        g = OV.build_overview(self.store, WED_10ET + 51 * 60_000)["accounts"][0]["goal"]
        self.assertEqual((g["kind"], g["at"], g["frac"]), ("ganancia para pedir el retiro", 1000.0, 0.7))

    def test_campaign_data_has_three_cases(self):
        seat = OV.seat_of(self.store)
        self.assertIsNotNone(seat, "falta nqpanel/data/campaign.json")
        edges = {k.split(" | ")[0] for k in seat["r"]}
        self.assertEqual(len(edges), 3, "la campaña se muestra siempre con tres casos de edge: " + str(sorted(seat["r"])))
        self.assertEqual({k.split(" | ")[1] for k in seat["r"]}, {"T1", "T2"})
        self.store.set("seat", "no existe")
        self.assertEqual(OV.seat_of(self.store)["id"], seat["id"])     # un ajuste roto vuelve a la configuración elegida

    def test_campaign_follows_todays_rules_and_the_preset(self):
        c = OV.CAMPAIGN
        self.assertIn(c["chosen"], c["candidates"]); self.assertIn(c["base"], c["candidates"])
        self.assertEqual([k for k, v in c["candidates"].items() if v["preset"]], [c["chosen"]])
        cond = [k for k, v in c["candidates"].items() if v.get("tag") == "condicional"]
        self.assertTrue(cond); self.assertNotIn(c["chosen"], cond)      # una cuenta con reglas sin confirmar no puede ser la elegida
        self.assertTrue(all(v["fee"] > 0 and len(v["price"]) == 4 for v in c["candidates"].values()))
        # la configuración elegida es la que arma el preset de la estrategia: mismo corte de ganancia, misma consistencia, mismo precio
        m = re.search(r"\(c\) \$(\d+) sin límite, (\d+) % \| eval 1c \| corte (\d+)$", c["chosen"])
        self.assertIsNotNone(m, c["chosen"])
        src = (Path(_ROOT) / "NQMaster.cs").read_text(encoding="utf-8-sig")
        blk = src[src.index("case NQMasterPropPreset.Lucid25K:\n"):]; blk = blk[:blk.index("break;")]
        self.assertIn(f"ConsistencyPct = {m.group(2)};", blk); self.assertIn(f"EvalProfitStop = {m.group(3)};", blk)
        self.assertRegex(src, r'case NQMasterPropPreset\.Lucid25K: p\.Firm = "Lucid Flex 25K";[^\n]*p\.Fee = ' + m.group(1) + ";")


# ---------------------------------------------------------------------------- ajustes
class DayPlan(PanelCase):
    """El plan del día describe lo validado: fechas, ventanas, historia y tamaño. No predice."""

    def at(self, iso):
        return I.parse_utc(iso)

    def normal_day(self, gap=(0, 0), **extra):                           # martes 8 de diciembre de 2026: ni FOMC ni CPI
        tr = {**TRADE, "in_et": "2026-12-08 10:35:00", "out_et": "2026-12-08 11:10:00"}
        beats = [line(f"2026-12-08T{m // 60:02d}:{m % 60:02d}:01Z", "state", **{**STATE, "contracts": 2, **extra, "eq": 25300.5 if m < 16 * 60 + 10 else 25338.6})
                 for m in range(7 * 60 + 30, 16 * 60 + 31, 5) if not (gap[0] <= m < gap[1])]                 # un latido cada 5 minutos, como la estrategia
        self.write([line("2026-12-08T07:30:00Z", "start", **START), *beats, line("2026-12-08T16:10:01Z", "trade", **tr)], name="SIM-1_20261208.jsonl")
        I.scan(self.store, self.nt)

    def test_trading_day(self):
        td = lambda iso: (lambda d, et, started: (d.isoformat(), started))(*DP.trading_day(self.at(iso)))
        self.assertEqual(td("2026-12-08T15:00:00Z"), ("2026-12-08", True))              # martes 10:00 de Nueva York
        self.assertEqual(td("2026-12-08T22:30:00Z"), ("2026-12-09", False))             # 17:30: la sesión cerró, vale el día siguiente
        self.assertEqual(td("2026-12-11T22:30:00Z"), ("2026-12-14", False))             # viernes después del cierre -> lunes
        self.assertEqual(td("2026-12-12T15:00:00Z"), ("2026-12-14", False))             # sábado
        self.assertEqual(td("2026-12-13T23:30:00Z"), ("2026-12-14", False))             # domingo 18:30: ya abrió, los setups son del lunes
        self.assertEqual(td("2026-07-01T20:30:00Z"), ("2026-07-01", True))              # verano: 16:30 de Nueva York
        self.assertEqual(td("2026-07-01T21:30:00Z"), ("2026-07-02", False))

    def test_data_matches_the_strategy_and_the_docs(self):
        from nqpanel import build_data as BD
        self.assertEqual(DP.PLAN["calendar"], BD.strategy_calendar(), "NQMaster.cs cambió su calendario: corré python3 -m nqpanel.build_data")
        cal = DP.PLAN["calendar"]
        self.assertGreater(len(cal["fomc"]), 20); self.assertGreater(len(cal["cpi"]), 30)
        self.assertTrue(all(d + " 08:30" in cal["news"] for d in cal["cpi"]))
        self.assertEqual(set(DP.PLAN["setups"]), set(DP.SETUPS)); self.assertEqual(set(DP.PLAN["setups"]), set(OV.REF["modules"]))
        for sig, (rule, src) in DP.SETUPS.items():
            self.assertGreater(len(rule), 40, sig)
            self.assertTrue((ROOT / src.removeprefix("encabezado de ")).is_file(), f"{sig}: no existe {src}")
        src = read("NQMaster.cs")
        for prof, off in DP.PROFILE_OFF.items():
            self.assertIn(prof, re.search(r"public enum NQMasterProfile \{([^}]*)\}", src).group(1))
            self.assertLessEqual(set(off), set(DP.SETUPS))
        for w in DP.PLAN["setups"].values():
            self.assertLessEqual(w["from"], w["mid"]); self.assertLessEqual(w["mid"], w["to"]); self.assertTrue("03:00" <= w["from"] and w["to"] <= "16:00")

    def test_grade(self):
        s = lambda n, pf: {"n": n, "pf": pf}
        self.assertEqual(DP.grade({"IS": s(200, 1.3), "C24": s(150, 1.2), "REAL": s(100, 1.15)})[0], "firme")
        self.assertEqual(DP.grade({"IS": s(200, 1.3), "C24": s(150, 1.05), "REAL": s(100, 1.4)})[0], "positiva")
        self.assertEqual(DP.grade({"IS": s(200, 1.3), "C24": s(150, 0.98), "REAL": s(100, 1.4)})[0], "floja")
        self.assertEqual(DP.grade({"IS": s(200, 2.0), "C24": s(29, 2.0), "REAL": s(100, 2.0)})[0], "pocas operaciones")
        self.assertEqual(DP.grade({"IS": s(200, 2.0), "REAL": s(100, 2.0)})[0], "pocas operaciones")
        self.assertEqual(DP.grade(None)[0], "pocas operaciones")

    def test_plan_of_a_normal_day(self):
        self.normal_day()
        p = DP.build(self.store, now=self.at("2026-12-08T16:30:00Z"))        # 11:30 de Nueva York
        self.assertEqual((p["date"], p["weekday"], p["started"], p["fomc"], p["cpi"], p["account"], p["contracts"], p["profile"]),
                         ("2026-12-08", "martes", True, False, False, "SIM-1", 2, "Ultra"))
        st = {r["sig"]: r for r in p["rows"]}
        self.assertEqual((st["ORB60"]["status"], st["ORB60"]["done"]), ("operó", {"n": 1, "pnl": 38.1}))
        self.assertEqual((st["LON"]["status"], st["MOM11"]["status"], st["VOLB"]["status"], st["LATE15"]["status"], st["CPI09"]["status"]),
                         ("sin señal", "sin señal", "en ventana", "pendiente", "no aplica"))
        self.assertEqual([r["mid"] for r in p["rows"]], sorted(r["mid"] for r in p["rows"]))
        self.assertEqual((p["traded"], p["unexpected"], p["armed"]), ({"n": 1, "pnl": 38.1}, [], 22))
        ref = OV.REF["modules"]["CRT11"]["REAL"]; w = DP.PLAN["setups"]["CRT11"]
        self.assertEqual((st["CRT11"]["qty"], st["CRT11"]["typ_loss"]), (w["lots"] * 2, round(ref["avg_loss"] * w["lots"] * 2, 0)))    # lotes del setup x contratos de la cuenta
        self.assertLess(st["CRT11"]["typ_loss"], 0); self.assertGreater(st["CRT11"]["typ_win"], 0)
        e = p["expect"]; d = DP.PLAN["daily"]["REAL"]
        self.assertEqual((e["full"], e["haircut"], e["zero"]), (round(d["avg"] * 2, 0), round(d["avg"] * 0.65 * 2, 0), 0.0))             # tres casos, siempre
        self.assertLess(e["p10"], 0); self.assertGreater(e["p90"], e["full"])
        self.assertEqual(p["flags"], [])

    def test_before_the_session_and_without_telemetry(self):
        self.normal_day()
        p = DP.build(self.store, now=self.at("2026-12-12T15:00:00Z"))        # sábado: plan del lunes
        self.assertEqual((p["date"], p["started"], p["traded"]["n"]), ("2026-12-14", False, 0))
        self.assertEqual({r["status"] for r in p["rows"]}, {"pendiente", "no aplica"})
        p = DP.build(self.store, now=self.at("2026-12-15T16:30:00Z"))        # una semana después, sin una sola foto ese día: no se afirma que no hubo señal
        self.assertEqual({r["sig"]: r["status"] for r in p["rows"]}["LON"], "no corría")
        self.assertNotIn("sin señal", {r["status"] for r in p["rows"]})
        self.assertIn("Sin señal reciente de la estrategia", [f["title"] for f in p["flags"]])
        empty = DP.build(Store(self.tmp / "vacia.sqlite"), now=self.at("2026-12-15T16:30:00Z"))
        self.assertEqual((empty["account"], empty["contracts"], empty["profile"]), (None, 1, "Ultra"))
        self.assertEqual({r["sig"]: r["status"] for r in empty["rows"]}["LON"], "sin datos")       # sin cuenta no se afirma nada

    def test_covered(self):
        m = 60_000
        beats = [0, 5 * m, 10 * m, 15 * m, 40 * m, 45 * m]
        self.assertTrue(DP.covered(beats, 2 * m, 14 * m, now=100 * m))
        self.assertTrue(DP.covered(beats, 5 * m, 5 * m, now=100 * m))                   # un setup de un solo minuto
        self.assertFalse(DP.covered(beats, 10 * m, 42 * m, now=100 * m))                # hueco de 25 minutos en el medio
        self.assertFalse(DP.covered(beats, 20 * m, 30 * m, now=100 * m))                # toda la ventana cae en el hueco... con una foto 5 min antes
        self.assertFalse(DP.covered(beats, 60 * m, 70 * m, now=100 * m))                # después de la última foto
        self.assertTrue(DP.covered(beats, 44 * m, 70 * m, now=50 * m))                  # ventana en curso: se mira hasta ahora
        self.assertFalse(DP.covered([], 0, m, now=2 * m)); self.assertFalse(DP.covered([30 * m], 0, 10 * m, now=100 * m))

    def test_strategy_off_during_a_window_is_not_a_missing_signal(self):
        self.normal_day(gap=(9 * 60 + 40, 14 * 60 + 40))                     # apagada de 04:40 a 09:40 de Nueva York
        p = DP.build(self.store, now=self.at("2026-12-08T16:30:00Z"))
        st = {r["sig"]: r["status"] for r in p["rows"]}
        self.assertEqual((st["SO04"], st["LF0430"], st["NF05"], st["LF06"], st["ON07"], st["MOM11"], st["ORB60"]),
                         ("sin señal", "sin señal", "no corría", "no corría", "no corría", "sin señal", "operó"))
        flag = [f for f in p["flags"] if f["title"].startswith("La estrategia no estuvo corriendo")]
        self.assertEqual(len(flag), 1); self.assertIn("NF05", flag[0]["detail"]); self.assertNotIn("MOM11", flag[0]["detail"])

    def test_an_entry_still_open_is_not_a_missing_signal(self):
        self.normal_day()
        more = lambda *ls: (self.write(list(ls), name="SIM-1_20261208.jsonl", mode="a"), I.scan(self.store, self.nt))
        row = lambda now: {r["sig"]: r for r in DP.build(self.store, now=self.at(now))["rows"]}["MOM11"]
        self.assertEqual(row("2026-12-08T16:30:00Z")["status"], "sin señal")
        more(line("2026-12-08T16:31:00Z", "fill", sig="MOM11", dir=1, qty=2, px=21500.25, hist=False))
        self.assertEqual(row("2026-12-08T16:31:30Z")["status"], "abierta")               # la entrada es más nueva que la última foto
        more(line("2026-12-08T16:32:00Z", "state", **{**STATE, "contracts": 2, "pos": 2, "spos": 2, "un": 15}))
        p = DP.build(self.store, now=self.at("2026-12-08T16:33:00Z"))
        self.assertEqual(({r["sig"]: r["status"] for r in p["rows"]}["MOM11"], p["armed"]), ("abierta", 22))
        self.assertEqual(p["traded"], {"n": 1, "pnl": 38.1})                             # abierta no es operada: todavía no tiene resultado
        more(line("2026-12-08T16:50:00Z", "trade", **{**TRADE, "sig": "MOM11", "qty": 2, "pnl": 76.2, "in_et": "2026-12-08 11:31:00", "out_et": "2026-12-08 11:50:00"}),
             line("2026-12-08T16:50:01Z", "state", **{**STATE, "contracts": 2}))
        self.assertEqual(row("2026-12-08T16:51:00Z")["status"], "operó")
        # una entrada virtual (la estrategia todavía esperaba quedar plana) no abre nada en la cuenta
        more(line("2026-12-08T16:52:00Z", "fill", sig="VOLB", dir=1, qty=2, px=21500.25, hist=True))
        self.assertNotEqual({r["sig"]: r["status"] for r in DP.build(self.store, now=self.at("2026-12-08T16:53:00Z"))["rows"]}["VOLB"], "abierta")

    def test_r4_setup_status_counts_quantity_per_setup(self):
        # r4: el estado de cada setup se decidía por su último evento y por si TODA la cuenta estaba plana
        self.normal_day()
        flat, held = {**STATE, "contracts": 2, "pos": 0, "spos": 0}, {**STATE, "contracts": 2, "pos": 2, "spos": 2}
        more = lambda *ls: (self.write(list(ls), name="SIM-1_20261208.jsonl", mode="a"), I.scan(self.store, self.nt))
        plan = lambda now: DP.build(self.store, now=self.at(now))
        st = lambda p: {r["sig"]: r["status"] for r in p["rows"]}
        # 1) entrada real; se reactiva con la posición abierta: vuelve del historial y cierra virtual. La entrada real no tuvo cierre anotado
        more(line("2026-12-08T16:31:00Z", "fill", sig="MOM11", dir=1, qty=2, px=21500.25, hist=False), line("2026-12-08T16:32:00Z", "state", **held),
             line("2026-12-08T16:40:00Z", "state", **{**held, "pos": 0}),
             line("2026-12-08T17:00:00Z", "trade", **{**TRADE, "sig": "MOM11", "qty": 2, "in_et": "2026-12-08 11:31:00", "out_et": "2026-12-08 12:00:00", "hist": True}),
             line("2026-12-08T17:00:01Z", "state", **flat))
        p = plan("2026-12-08T17:01:00Z")
        self.assertEqual(st(p)["MOM11"], "entró")                                         # antes: «virtual», y la entrada real desaparecía
        self.assertIn("Entradas de hoy sin cierre anotado: MOM11", [f["title"] for f in p["flags"]])
        # 2) salida parcial: entra con 2, el objetivo sale por 1 y queda 1 abierto: sigue abierta aunque ya tenga una operación
        more(line("2026-12-08T18:02:00Z", "fill", sig="VW13", dir=1, qty=2, px=21500.25, hist=False), line("2026-12-08T18:02:30Z", "state", **held),
             line("2026-12-08T18:10:00Z", "exit", sig="VW13", name="Profit target", qty=1, px=21520.25),
             line("2026-12-08T18:10:01Z", "trade", **{**TRADE, "sig": "VW13", "in_et": "2026-12-08 13:02:00", "out_et": "2026-12-08 13:10:00"}),
             line("2026-12-08T18:10:02Z", "state", **{**held, "pos": 1, "spos": 1}))
        self.assertEqual(st(plan("2026-12-08T18:11:00Z"))["VW13"], "abierta")                # antes: «operó» con un contrato abierto
        more(line("2026-12-08T18:20:00Z", "exit", sig="VW13", name="Stop loss", qty=1, px=21500.25),
             line("2026-12-08T18:20:01Z", "trade", **{**TRADE, "sig": "VW13", "pnl": -1.9, "in_et": "2026-12-08 13:02:00", "out_et": "2026-12-08 13:20:00"}),
             line("2026-12-08T18:20:02Z", "state", **flat))
        self.assertEqual(st(plan("2026-12-08T18:21:00Z"))["VW13"], "operó")
        more(line("2026-12-08T18:24:00Z", "fill", sig="VW13", dir=1, qty=1, px=21500.25, hist=False), line("2026-12-08T18:25:00Z", "state", **held),
             line("2026-12-08T18:28:00Z", "state", **flat))
        self.assertEqual(st(plan("2026-12-08T18:29:00Z"))["VW13"], "entró")                 # la segunda entrada sin cierre se ve aunque antes haya operado
        # 3) su propia salida lo cierra aunque otro módulo siga con posición; sin la línea de la operación, al minuto figura «entró»
        more(line("2026-12-08T18:30:00Z", "fill", sig="VOLB", dir=1, qty=1, px=21500.25, hist=False),
             line("2026-12-08T18:31:00Z", "fill", sig="CRT11", dir=1, qty=1, px=21500.25, hist=False), line("2026-12-08T18:31:30Z", "state", **held),
             line("2026-12-08T18:40:00Z", "exit", sig="VOLB", name="Profit target", qty=1, px=21520.25),
             line("2026-12-08T18:40:01Z", "state", **{**held, "pos": 1, "spos": 1}))
        s1 = st(plan("2026-12-08T18:40:30Z")); self.assertEqual((s1["VOLB"], s1["CRT11"]), ("abierta", "abierta"))      # la operación llega enseguida
        s2 = st(plan("2026-12-08T18:42:00Z")); self.assertEqual((s2["VOLB"], s2["CRT11"]), ("entró", "abierta"))

    def test_r5_reentry_same_second_order_and_overfill(self):
        # r5 (revisión adversarial): estados falsos que quedaban con la lógica por cantidades
        self.normal_day()
        flat, held = {**STATE, "contracts": 2, "pos": 0, "spos": 0}, {**STATE, "contracts": 2, "pos": 1, "spos": 1}
        more = lambda *ls: (self.write(list(ls), name="SIM-1_20261208.jsonl", mode="a"), I.scan(self.store, self.nt))
        plan = lambda now: DP.build(self.store, now=self.at(now))
        st = lambda p: {r["sig"]: r["status"] for r in p["rows"]}
        # D-b) sale por stop y vuelve a entrar ANTES de la línea de la operación de la primera vuelta: la segunda vuelta sigue abierta
        more(line("2026-12-08T16:31:00Z", "fill", sig="VOLB", dir=1, qty=1, px=21500.25, hist=False), line("2026-12-08T16:31:30Z", "state", **held),
             line("2026-12-08T16:40:10Z", "exit", sig="VOLB", name="Stop loss", qty=1, px=21480.25),
             line("2026-12-08T16:40:40Z", "fill", sig="VOLB", dir=1, qty=1, px=21490.25, hist=False),
             line("2026-12-08T16:41:00Z", "trade", **{**TRADE, "sig": "VOLB", "pnl": -41.9, "in_et": "2026-12-08 11:31:00", "out_et": "2026-12-08 11:40:10"}),
             line("2026-12-08T16:41:00Z", "state", **held))
        self.assertEqual(st(plan("2026-12-08T16:42:00Z"))["VOLB"], "abierta")               # antes: «operó» con la segunda vuelta abierta
        # D-c) en el mismo segundo la línea de la operación llega antes que la salida parcial (entra 2, sale 1): queda 1 abierto
        more(line("2026-12-08T18:02:00Z", "fill", sig="VW13", dir=1, qty=2, px=21500.25, hist=False), line("2026-12-08T18:02:30Z", "state", **{**held, "pos": 3, "spos": 3}),
             line("2026-12-08T18:10:00Z", "trade", **{**TRADE, "sig": "VW13", "in_et": "2026-12-08 13:02:00", "out_et": "2026-12-08 13:10:00"}),
             line("2026-12-08T18:10:00Z", "exit", sig="VW13", name="Profit target", qty=1, px=21520.25),
             line("2026-12-08T18:10:01Z", "state", **{**held, "pos": 2, "spos": 2}))
        self.assertEqual(st(plan("2026-12-08T18:11:00Z"))["VW13"], "abierta")
        # D-e) una salida sobrellenada abre una operación con el nombre de la salida: aviso propio, no «fuera del plan»
        more(line("2026-12-08T18:30:00Z", "exit", sig="VOLB", name="Profit target", qty=1, px=21520.25),
             line("2026-12-08T18:30:00Z", "exit", sig="VOLB", name="Stop loss", qty=1, px=21519.25),
             line("2026-12-08T18:31:00Z", "trade", **{**TRADE, "sig": "VOLB", "in_et": "2026-12-08 11:40:40", "out_et": "2026-12-08 13:30:00"}),
             line("2026-12-08T18:31:00Z", "trade", **{**TRADE, "sig": "Stop loss", "dir": -1, "in_px": 21519.25, "out_px": 21521.25, "pnl": -11.9,
                                                        "in_et": "2026-12-08 13:30:00", "out_et": "2026-12-08 13:31:00", "exit": "Buy to cover"}),
             line("2026-12-08T18:31:01Z", "state", **flat))
        titles = [f["title"] for f in plan("2026-12-08T18:32:00Z")["flags"]]
        self.assertIn("Operación abierta por una salida sobrellenada: Stop loss", titles)
        self.assertFalse([t for t in titles if t.startswith("Operaciones fuera del plan")], titles)
        # el texto de «sin cierre anotado» dice las dos causas (foto plana o más de un minuto desde la salida)
        self.assertIn("pasó más de un minuto desde la salida", (Path(_ROOT) / "nqpanel" / "dayplan.py").read_text(encoding="utf-8"))

    def test_an_entry_without_its_close_and_a_virtual_one(self):
        self.normal_day()
        flat, held = {**STATE, "contracts": 2, "pos": 0, "spos": 0}, {**STATE, "contracts": 2, "pos": 2, "spos": 2}
        more = lambda *ls: (self.write(list(ls), name="SIM-1_20261208.jsonl", mode="a"), I.scan(self.store, self.nt))
        plan = lambda now: DP.build(self.store, now=self.at(now))
        st = lambda p: {r["sig"]: r["status"] for r in p["rows"]}
        # entrada real de MOM11. Una foto de ese mismo instante todavía dice plano (la posición se actualiza después de la ejecución): no la cierra
        more(line("2026-12-08T16:31:00Z", "fill", sig="MOM11", dir=1, qty=2, px=21500.25, hist=False), line("2026-12-08T16:31:01Z", "state", **flat))
        self.assertEqual(st(plan("2026-12-08T16:31:30Z"))["MOM11"], "abierta")
        more(line("2026-12-08T16:32:00Z", "state", **held))
        self.assertEqual(st(plan("2026-12-08T16:33:00Z"))["MOM11"], "abierta")
        # la estrategia se apaga con la posición abierta: el cierre nunca llega a la telemetría y más tarde la cuenta figura plana
        more(line("2026-12-08T17:58:00Z", "state", **flat))
        p = plan("2026-12-08T17:59:00Z")
        self.assertEqual(st(p)["MOM11"], "entró")                                        # ni "sin señal" ni "abierta": entró y no se sabe cómo cerró
        self.assertEqual(p["armed"], sum(r["status"] not in ("no corría", "apagado", "apagado hoy", "no aplica", "no opera") for r in p["rows"]))     # cuenta como armado
        self.assertIn("Entradas de hoy sin cierre anotado: MOM11", [f["title"] for f in p["flags"]])
        # otro módulo abre: MOM11 no vuelve a figurar abierta (r3: la posición se miraba por cuenta, no por setup)
        more(line("2026-12-08T18:02:00Z", "fill", sig="VW13", dir=1, qty=2, px=21500.25, hist=False), line("2026-12-08T18:02:30Z", "state", **held))
        s = st(plan("2026-12-08T18:03:00Z")); self.assertEqual((s["MOM11"], s["VW13"]), ("entró", "abierta"))
        # una entrada virtual se ve como virtual, no como "sin señal"
        more(line("2026-12-08T18:10:00Z", "fill", sig="VOLB", dir=1, qty=2, px=21500.25, hist=True))
        p = plan("2026-12-08T18:11:00Z")
        self.assertEqual(st(p)["VOLB"], "virtual"); self.assertIn("Entradas virtuales de hoy: VOLB", [f["title"] for f in p["flags"]])
        # una entrada que solo está en el log de texto no abre nada: el log no trae el cierre de cada operación
        self.store.x("INSERT INTO events (ts, account, ev, level, message, data, src, pos) VALUES (?,?,?,?,?,?,?,?)",
                     (self.at("2026-12-08T18:10:30Z"), "SIM-1", "fill", "info", "LATE15 entrada larga x2 @ 21500.25", None, "l:SIM-1_20261208.txt", 0))
        self.assertNotIn(st(plan("2026-12-08T18:11:00Z"))["LATE15"], ("abierta", "entró"))
        # una entrada real de un setup que el plan no conoce es "fuera del plan" aunque todavía no haya cerrado
        self.assertEqual(p["unexpected"], [])
        more(line("2026-12-08T18:12:00Z", "fill", sig="RARO", dir=1, qty=1, px=21500.25, hist=False))
        self.assertEqual(plan("2026-12-08T18:13:00Z")["unexpected"], ["RARO"])

    def test_module_the_strategy_switched_off_today(self):
        self.normal_day(qty=2, q_mom1030=0, q_cpi09=0)                       # marcha segura: la estrategia informa tamaño 0 para los de winrate alto
        p = DP.build(self.store, now=self.at("2026-12-08T16:30:00Z"))
        st = {r["sig"]: r["status"] for r in p["rows"]}
        self.assertEqual((st["MOM1030"], st["CPI09"], st["MOM11"]), ("apagado hoy", "no aplica", "sin señal"))
        row = {r["sig"]: r for r in p["rows"]}["MOM1030"]                    # apagado no arriesga nada: ni contratos ni pérdida típica (y nunca "-0")
        self.assertEqual(json.dumps([row["qty"], row["typ_loss"], row["typ_win"]]), "[0.0, 0.0, 0.0]")
        self.assertEqual(p["armed"], 21)                                     # no cuenta como armado
        self.assertIn("Módulos que la estrategia tiene apagados hoy: MOM1030", [f["title"] for f in p["flags"]])

    def test_a_covered_window_stays_without_signal_when_the_strategy_goes_quiet(self):
        self.normal_day()
        p = DP.build(self.store, now=self.at("2026-12-08T17:30:00Z"))        # una hora después de la última foto
        st = {r["sig"]: r["status"] for r in p["rows"]}
        self.assertEqual((st["LON"], st["MOM11"], st["ORB60"]), ("sin señal", "sin señal", "operó"))      # esas ventanas quedaron cubiertas: lo visto no cambia
        self.assertNotIn("sin datos", set(st.values()))
        self.assertIn("Sin señal reciente de la estrategia", [f["title"] for f in p["flags"]])

    def test_sizes_come_from_what_the_strategy_reports(self):
        self.normal_day(qty=3, q_mom1030=8, q_cpi09=8)                       # final de la evaluación: 3 por entrada, 8 en los de winrate alto
        p = DP.build(self.store, now=self.at("2026-12-08T16:30:00Z"))
        st = {r["sig"]: r for r in p["rows"]}
        w = DP.PLAN["setups"]
        self.assertEqual((p["contracts"], p["size"]), (2, 3))
        self.assertEqual(st["CRT11"]["qty"], round(w["CRT11"]["lots"] * 3, 2)); self.assertEqual((st["MOM1030"]["qty"], st["CPI09"]["qty"]), (8.0, 8.0))
        d = DP.PLAN["daily"]["REAL"]
        self.assertEqual(p["expect"]["full"], round(d["avg"] * 3, 0))
        self.assertIn("Tamaño actual: 3 por entrada", [f["title"] for f in p["flags"]])
        self.assertEqual(DP.brief(p)["tamano_por_entrada"], 3)

    def test_fomc_cpi_pause_and_trades_outside_the_plan(self):
        self.day(); I.scan(self.store, self.nt)                              # el 9 de diciembre de 2026 es día de FOMC y la cuenta de prueba operó ORB60
        p = DP.build(self.store, now=self.at("2026-12-09T16:30:00Z"), accounts=[M.account_view(self.store, a, {}, self.at("2026-12-09T16:30:00Z"))
                                                                               for a in self.store.q("SELECT * FROM accounts")], paused=True)
        st = {r["sig"]: r["status"] for r in p["rows"]}
        self.assertEqual((p["fomc"], p["expect"], st["ORB60"], st["MOM11"], p["unexpected"], p["news"]), (True, None, "operó", "no opera", ["ORB60"], ["14:00"]))
        titles = [f["title"] for f in p["flags"]]
        self.assertEqual(titles[:3], ["Sin señal reciente de la estrategia", "Día de FOMC", "Noticias con hora: 14:00"])      # la última foto es de hace 50 minutos
        self.assertIn("Operaciones fuera del plan: ORB60", titles); self.assertIn("En pausa", titles)
        p = DP.build(self.store, now=self.at("2026-12-10T12:00:00Z"))        # jueves 10: CPI a las 08:30
        st = {r["sig"]: r for r in p["rows"]}
        # 07:00 de Nueva York sin una sola foto ese día: los seis setups de la madrugada figuran como «no corría» y no cuentan como armados
        self.assertEqual((p["cpi"], st["CPI09"]["status"], st["CPI09"]["day_freq"], p["armed"]), (True, "pendiente", 1.0, 17))
        self.assertEqual(sorted(k for k, r in st.items() if r["status"] == "no corría"), ["LF0430", "LF06", "LON", "NF05", "REV06", "SO04"])
        self.assertIn("Calendario vencido", [f["title"] for f in DP.build(self.store, now=self.at("2030-01-08T15:00:00Z"))["flags"]])

    def test_profiles_switch_setups_off(self):
        self.write([line("2026-12-08T07:30:00Z", "start", **{**START, "profile": "WR70Plus"}), line("2026-12-08T07:30:01Z", "state", **{**STATE, "profile": "WR70Plus"})], name="SIM-1_20261208.jsonl")
        I.scan(self.store, self.nt)
        p = DP.build(self.store, now=self.at("2026-12-08T08:00:00Z"))
        st = {r["sig"]: r["status"] for r in p["rows"]}
        self.assertEqual((p["profile"], st["LON"], st["ON07"], st["MOM13"], st["SO04"], st["MOM11"]), ("WR70Plus", "apagado", "apagado", "apagado", "apagado", "pendiente"))
        self.assertIn("Perfil WR70Plus", [f["title"] for f in p["flags"]])

    def test_brief_for_the_supervisor(self):
        self.normal_day()
        snap = SUP.snapshot(self.store, self.at("2026-12-08T16:30:00Z"))
        b = snap["plan_del_dia"]
        self.assertEqual((b["fecha"], b["contratos"], b["operado_hoy"]["n"], b["fuera_del_plan"]), ("2026-12-08", 2, 1, []))
        self.assertEqual(set(b["esperado_dia_usd"]) >= {"edge_completo", "edge_menos_35", "edge_cero"}, True)
        self.assertEqual(len(b["setups"]), 23); self.assertLess(len(json.dumps(snap, ensure_ascii=False)), 16000)
        self.assertIn("plan_del_dia", SUP.SYSTEM); self.assertIn("experimento 13", SUP.SYSTEM)


class Settings(PanelCase):
    def test_validation(self):
        ok = [("llm_backend", "api", "api"), ("llm_every_hours", "6", 6), ("llm_daily_budget_usd", 2, 2.0), ("llm_can_pause", True, True),
              ("pause_file", " pausa.txt ", "pausa.txt"), ("llm_model", "claude-opus-5-5", "claude-opus-5-5"), ("llm_model", "", ""), ("stale_minutes", 30.0, 30)]
        for k, v, want in ok:
            got = ST.validate(k, v)
            self.assertEqual((got, type(got)), (want, type(want)), k)
        bad = [("llm_backend", "openai"), ("llm_every_hours", 25), ("llm_every_hours", "x"), ("llm_daily_budget_usd", -1), ("llm_daily_budget_usd", float("nan")),
               ("llm_can_pause", "true"), ("llm_can_pause", 1), ("pause_file", "..\\otra\\x.txt"), ("pause_file", "/etc/passwd"), ("pause_file", "C:x.txt"),
               ("pause_file", ".oculto"), ("pause_file", ""), ("pause_file", "Config.xml"), ("pause_file", "pausa"),
               ("pause_file", "nqmaster_prop_Sim101.txt"), ("pause_file", "NQMaster_edge_Sim101.TXT"), ("pause_file", "p" * 90 + ".txt"), ("stale_minutes", 1), ("llm_model", "x; rm -rf /"), ("llm_model", 'a"b'), ("llm_model", "m" * 81),
               ("inventado", 1), ("supervisor_report", {})]
        for k, v in bad:
            with self.assertRaises(ST.SettingError, msg=f"{k}={v!r}"):
                ST.validate(k, v)

    def test_supervisor_cannot_change_any_setting(self):
        self.assertEqual(ST.LLM_WRITABLE, ())
        for k in ST.DEFAULTS:
            with self.assertRaises(ST.SettingError):
                ST.apply(self.store, k, ST.DEFAULTS[k], actor="llm")
        self.assertEqual(self.store.all_settings(), {})
        ST.apply(self.store, "llm_can_pause", True)
        self.assertTrue(ST.load(self.store)["llm_can_pause"])
        self.assertEqual(self.store.q("SELECT actor, action FROM decisions")[0], {"actor": "human", "action": "ajuste"})

    def test_defaults_are_the_safe_side(self):
        d = ST.DEFAULTS
        self.assertEqual((d["llm_backend"], d["llm_can_pause"], d["llm_every_hours"]), ("off", False, 0))


# ---------------------------------------------------------------------------- supervisor
GOOD = {"assessment": "Todo en orden.", "status": "ok", "reason": "sin avisos", "alerts": [], "checks": [], "questions": []}
FAKE_CLAUDE = r'''#!%s
import json, os, sys
rec = {"argv": sys.argv[1:], "stdin": sys.stdin.read(), "env": sorted(os.environ), "cwd": os.getcwd()}
open(os.environ["FAKE_CLAUDE_REC"], "w").write(json.dumps(rec))
mode = os.environ.get("FAKE_CLAUDE_MODE", "ok")
if mode == "fail": sys.stderr.write("no autenticado"); sys.exit(3)
if mode == "garbage": print("hola, no soy json"); sys.exit(0)
if mode == "is_error": print(json.dumps({"is_error": True, "subtype": "error_max_turns", "result": "x"})); sys.exit(0)
if mode == "no_struct": print(json.dumps({"is_error": False, "result": "texto libre"})); sys.exit(0)
if mode == "result_json": print(json.dumps({"is_error": False, "result": os.environ["FAKE_CLAUDE_OUT"]})); sys.exit(0)
print(json.dumps({"is_error": False, "structured_output": json.loads(os.environ["FAKE_CLAUDE_OUT"]), "total_cost_usd": 0.0123}))
'''


class Supervisor(PanelCase):
    def setUp(self):
        super().setUp()
        self.day(); I.scan(self.store, self.nt)
        self.pause = self.nt / "pause_trading.txt"

    def fake_claude(self, out=GOOD, mode="ok"):
        d = self.tmp / "bin"; d.mkdir(exist_ok=True)
        exe = d / "claude"
        exe.write_text(FAKE_CLAUDE % sys.executable, encoding="utf-8")
        exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
        self.rec = self.tmp / "claude_rec.json"
        env = mock.patch.dict(os.environ, {"PATH": str(d) + os.pathsep + os.environ.get("PATH", ""), "FAKE_CLAUDE_REC": str(self.rec),
                                           "FAKE_CLAUDE_OUT": json.dumps(out), "FAKE_CLAUDE_MODE": mode, "ANTHROPIC_API_KEY": "clave-de-prueba",
                                           "ANTHROPIC_AUTH_TOKEN": "otra", "NQPANEL_TOKEN": "token-del-panel"})
        env.start(); self.addCleanup(env.stop)

    # ---- lo que puede y no puede hacer
    def test_a_dry_run_writes_nothing(self):
        # r3: con la pausa puesta, armar el estado anotaba pause_seen_ts aunque la revisión fuera de prueba ("no llama, no escribe")
        I.set_pause(self.nt, True, "test")
        dump = lambda: [self.store.q(f"SELECT * FROM {t} ORDER BY 1") for t in ("settings", "decisions", "heartbeat", "events")]
        before = dump()
        out = SUP.run_once(self.store, WED_10ET + 3_600_000, dry=True)
        self.assertTrue(out); self.assertEqual(dump(), before)
        self.assertTrue(SUP.snapshot(self.store, WED_10ET + 3_600_000, record=False)); self.assertEqual(dump(), before)

    def test_clean_bounds_the_output(self):
        out = SUP._clean({"status": "comprar", "assessment": "x" * 5000, "reason": None, "alerts": [{"severity": "rojo", "title": "t" * 500, "detail": 1}, "basura"] + [{}] * 9,
                          "checks": list(range(20)), "questions": ["a", "b", "c", "d"]})
        self.assertEqual(out["status"], "atencion")
        self.assertEqual((len(out["assessment"]), out["reason"], len(out["alerts"]), len(out["checks"]), len(out["questions"])), (900, "", 4, 5, 3))
        self.assertEqual((out["alerts"][0]["severity"], len(out["alerts"][0]["title"]), out["alerts"][0]["detail"]), ("info", 120, "1"))
        self.assertEqual(SUP._clean({})["alerts"], [])

    def test_pause_needs_permission(self):
        res = SUP.apply(self.store, dict(GOOD, status="pausar", reason="colchón agotado"), {"backend": "t"})
        self.assertFalse(res["applied"]); self.assertFalse(self.pause.exists()); self.assertIn("permiso", res["note"])
        ST.apply(self.store, "llm_can_pause", True)
        res = SUP.apply(self.store, dict(GOOD, status="pausar", reason="colchón agotado"), {"backend": "t"})
        self.assertTrue(res["applied"])
        txt = self.pause.read_text(encoding="utf-8")
        self.assertIn("el supervisor (Claude)", txt); self.assertIn("colchón agotado", txt)
        res = SUP.apply(self.store, dict(GOOD, status="pausar", reason="otra vez"), {"backend": "t"})
        self.assertFalse(res["applied"]); self.assertEqual(res["note"], "ya estaba en pausa"); self.assertEqual(self.pause.read_text(encoding="utf-8"), txt)
        acts = [(d["action"], d["applied"]) for d in self.store.q("SELECT action, applied FROM decisions WHERE actor='llm' ORDER BY id")]
        self.assertEqual(acts, [("review", 0), ("pausar", 0), ("review", 1), ("pausar", 1), ("review", 0), ("pausar", 0)])

    def test_never_resumes(self):
        ST.apply(self.store, "llm_can_pause", True)
        I.set_pause(self.nt, True, "humano", "pausa manual")
        for status in ("ok", "atencion", "pausar"):
            SUP.apply(self.store, dict(GOOD, status=status), {"backend": "t"})
            self.assertTrue(self.pause.exists(), status)
        src = (ROOT / "nqpanel" / "supervisor.py").read_text(encoding="utf-8")
        calls = [l.strip() for l in src.splitlines() if "set_pause(" in l]
        self.assertEqual(len(calls), 1, calls)
        self.assertTrue(calls[0].startswith('set_pause(nt, True, "el supervisor (Claude)"'), calls[0])     # una sola llamada, y es para pausar
        for w in ("unlink", "os.remove", "rmtree", "ST.apply", "store.set(\"llm", "write_bytes", "requests", "urlopen", "socket"):
            self.assertNotIn(w, src, w + " en supervisor.py")

    def test_pause_with_missing_folder_is_reported_not_raised(self):
        ST.apply(self.store, "llm_can_pause", True)
        with mock.patch.dict(os.environ, {"NQPANEL_NT_DIR": str(self.tmp / "no existe")}):
            res = SUP.apply(self.store, dict(GOOD, status="pausar"), {"backend": "t"})
        self.assertFalse(res["applied"]); self.assertIn("no pude crear", res["note"])

    def test_alerts_go_to_the_log(self):
        SUP.apply(self.store, dict(GOOD, status="atencion", alerts=[{"severity": "critico", "title": "Colchón", "detail": "queda poco"}]), {"backend": "t"})
        e = self.store.q("SELECT level, message FROM events WHERE ev='supervisor'")
        self.assertEqual(e, [{"level": "error", "message": "Colchón: queda poco"}])
        self.assertEqual(self.store.get("supervisor_report")["out"]["status"], "atencion")

    # ---- el estado que se manda
    def test_snapshot(self):
        snap = SUP.snapshot(self.store, WED_10ET + 41 * 60_000)
        txt = json.dumps(snap, ensure_ascii=False)
        self.assertEqual(snap["cuentas"][0]["account"], "SIM-1"); self.assertAlmostEqual(snap["cuentas"][0]["colchon_con_lo_abierto"], 938.6)
        self.assertEqual(snap["permisos"], {"puede_pausar": False})
        self.assertIs(snap["demo"], False); self.assertIs(snap["cuentas"][0]["inactiva"], False)
        self.assertTrue(snap["mercado_abierto"]); self.assertEqual(snap["eventos"][0]["texto"], "Order rejected by broker")
        self.assertEqual(len({k.split(" | ")[0] for k in snap["campania"]["casos"]}), 3)
        for secret in ("token", "api_key", "ANTHROPIC", str(self.tmp)):
            self.assertNotIn(secret, txt)
        dry = SUP.run_once(self.store, dry=True)
        self.assertEqual(set(dry), {"prompt", "schema", "system"})
        self.assertIsNone(self.store.get("supervisor_last"))            # mirar lo que se mandaría no cuenta como revisión
        self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM decisions")[0]["n"], 0)

    def test_schema_is_closed(self):
        def walk(node):
            if isinstance(node, dict):
                if node.get("type") == "object":
                    self.assertIs(node.get("additionalProperties"), False)
                    self.assertEqual(sorted(node["required"]), sorted(node["properties"]))
                for v in node.values():
                    walk(v)
        walk(SUP.SCHEMA)
        self.assertEqual(SUP.SCHEMA["properties"]["status"]["enum"], ["ok", "atencion", "pausar"])

    # ---- no se cae
    def test_off_and_unknown_backend(self):
        self.assertEqual(SUP.run_once(self.store), {"skipped": "supervisor apagado"})
        res = SUP.run_once(self.store, backend="otro")
        self.assertIn("motor desconocido", res["error"])
        self.assertEqual(self.store.q("SELECT level FROM events WHERE ev='supervisor'")[0]["level"], "error")
        self.assertIsNotNone(self.store.get("supervisor_last"))         # un fallo no se reintenta en bucle

    def test_missing_claude_is_an_error_not_a_crash(self):
        with mock.patch.object(SUP.shutil, "which", return_value=None):
            res = SUP.run_once(self.store, backend="claude_code")
        self.assertIn("no encuentro el programa", res["error"])

    def test_cmd_wrapper_is_not_executed(self):
        with mock.patch.object(SUP.shutil, "which", return_value=r"C:\Users\x\AppData\Roaming\npm\claude.cmd"), mock.patch.object(SUP.subprocess, "run") as run:
            res = SUP.run_once(self.store, backend="claude_code")
            run.assert_not_called()
        self.assertIn("instalador nativo", res["error"])
        npm = self.tmp / "npm"; js = npm / "node_modules" / "@anthropic-ai" / "claude-code" / "cli.js"
        js.parent.mkdir(parents=True); js.write_text("//", encoding="utf-8")
        with mock.patch.object(SUP.shutil, "which", side_effect=lambda n: str(npm / "claude.cmd") if n == "claude" else "/usr/bin/node"):
            self.assertEqual(SUP._claude_cmd(), ["/usr/bin/node", str(js)])

    def test_api_budget(self):
        ST.apply(self.store, "llm_daily_budget_usd", 0.5)
        calls = []
        def fake(prompt, model=""):
            calls.append(model)
            return dict(GOOD), {"backend": "api", "cost_usd_est": 0.3}
        with mock.patch.object(SUP, "call_api", fake):
            now = WED_10ET
            self.assertEqual(SUP.run_once(self.store, now, backend="api")["out"]["status"], "ok")
            self.assertEqual(SUP.run_once(self.store, now + 1000, backend="api")["out"]["status"], "ok")      # 0,30 gastados: todavía entra
            self.assertEqual(SUP.run_once(self.store, now + 2000, backend="api"), {"skipped": "presupuesto diario agotado"})
            self.assertEqual(len(calls), 2)
            self.assertAlmostEqual(SUP._spent_today(self.store, now), 0.6)
            self.assertIn("out", SUP.run_once(self.store, now + SUP.DAY_MS, backend="api"))                   # al día siguiente vuelve

    def test_api_call_shape(self):
        seen = {}
        class Err(Exception):
            pass
        class Messages:
            def create(self, **kw):
                seen.update(kw)
                usage = types.SimpleNamespace(input_tokens=1000, output_tokens=500)
                return types.SimpleNamespace(stop_reason=seen.get("_stop", "end_turn"), model=kw["model"], usage=usage,
                                             content=[types.SimpleNamespace(type="thinking"), types.SimpleNamespace(type="text", text=json.dumps(GOOD))])
        fake = types.ModuleType("anthropic")
        fake.APIStatusError, fake.APIConnectionError = Err, Err
        fake.Anthropic = lambda: types.SimpleNamespace(beta=types.SimpleNamespace(messages=Messages()))
        with mock.patch.dict(sys.modules, {"anthropic": fake}):
            out, usage = SUP.call_api("estado")
            self.assertEqual(out, GOOD)
            self.assertNotIn("tools", seen); self.assertNotIn("mcp_servers", seen); self.assertNotIn("api_key", seen)
            self.assertEqual(seen["model"], SUP.API_DEFAULT_MODEL)
            self.assertEqual(seen["output_config"]["format"], {"type": "json_schema", "schema": SUP.SCHEMA})
            self.assertEqual(seen["messages"], [{"role": "user", "content": "estado"}])
            self.assertEqual(usage["cost_usd_est"], round((1000 * 4.0 + 500 * 20.0) / 1e6, 4))
            for stop, msg in (("refusal", "rechazó"), ("max_tokens", "cortada")):
                seen["_stop"] = stop
                with mock.patch.object(Messages, "create", lambda self, **kw: types.SimpleNamespace(stop_reason=stop, content=[], model="m", usage=None)):
                    with self.assertRaisesRegex(SUP.SupervisorError, msg):
                        SUP.call_api("estado")

    # ---- la llamada a Claude Code
    @unittest.skipIf(os.name == "nt", "el ejecutable falso es un script con #!")
    def test_claude_code_call_is_tool_less_and_keyless(self):
        self.fake_claude(dict(GOOD, status="atencion", reason="prueba"))
        res = SUP.run_once(self.store, backend="claude_code")
        self.assertEqual(res["out"]["status"], "atencion")
        rec = json.loads(self.rec.read_text())
        argv = rec["argv"]
        self.assertEqual(argv[argv.index("--tools") + 1], "")           # ninguna herramienta
        self.assertEqual(argv[argv.index("--disallowedTools") + 1], "mcp__*")
        for flag in ("-p", "--strict-mcp-config", "--no-session-persistence"):
            self.assertIn(flag, argv)
        self.assertEqual(json.loads(argv[argv.index("--json-schema") + 1]), SUP.SCHEMA)
        self.assertEqual(Path(argv[argv.index("--system-prompt-file") + 1]).read_text(encoding="utf-8"), SUP.SYSTEM)
        self.assertTrue(rec["stdin"].startswith("Estado actual de NQMaster (JSON):"))
        self.assertIn("Order rejected by broker", rec["stdin"])         # el texto del bróker viaja por la entrada estándar...
        self.assertFalse(any("Order rejected" in a or "SIM-1" in a for a in argv))       # ...y no por la línea de comandos
        for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "NQPANEL_TOKEN"):
            self.assertNotIn(k, rec["env"])
        cwd = Path(rec["cwd"]).resolve()
        self.assertNotIn(ROOT.resolve(), [cwd, *cwd.parents])           # corre fuera del repo: no carga su CLAUDE.md
        self.assertEqual([p.name for p in [cwd, *cwd.parents] if (p / "CLAUDE.md").exists()], [])
        self.assertNotIn("--model", argv)
        d = self.store.q("SELECT backend, usage FROM decisions WHERE action='review'")[0]
        self.assertEqual((d["backend"], json.loads(d["usage"])["cost_usd_reported"]), ("claude_code", 0.0123))
        ST.apply(self.store, "llm_model", "claude-sonnet-5-5")
        SUP.run_once(self.store, backend="claude_code")
        argv = json.loads(self.rec.read_text())["argv"]
        self.assertEqual(argv[argv.index("--model") + 1], "claude-sonnet-5-5")

    @unittest.skipIf(os.name == "nt", "el ejecutable falso es un script con #!")
    def test_claude_code_failures(self):
        for mode, msg in (("fail", "código 3"), ("garbage", "salida no JSON"), ("is_error", "devolvió error"), ("no_struct", "salida estructurada")):
            self.fake_claude(mode=mode)
            res = SUP.run_once(self.store, backend="claude_code")
            self.assertIn(msg, res.get("error", ""), mode)
        self.fake_claude(mode="result_json")                            # versiones que devuelven el JSON como texto en `result`
        self.assertEqual(SUP.run_once(self.store, backend="claude_code")["out"]["status"], "ok")
        self.fake_claude(dict(GOOD, status="pausar", reason="prueba"))  # pide pausar sin permiso: queda escrito, no se aplica
        res = SUP.run_once(self.store, backend="claude_code")
        self.assertFalse(res["applied"]); self.assertFalse(self.pause.exists())

    def test_timeout_is_reported(self):
        with mock.patch.object(SUP, "_claude_cmd", return_value=["claude"]), \
             mock.patch.object(SUP.subprocess, "run", side_effect=subprocess.TimeoutExpired("claude", 300)):
            self.assertIn("no respondió", SUP.run_once(self.store, backend="claude_code")["error"])


# ---------------------------------------------------------------------------- demo
class Demo(PanelCase):
    def test_demo_is_valid_telemetry_and_repeatable(self):
        now = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)
        with mock.patch.object(DEMO, "DEMO_DIR", self.tmp / "demo"):
            nt = DEMO.generate(days=12, seed=3, now=now)
            files = sorted((nt / I.TELE_DIR).glob("*.jsonl"))
            first = [f.read_text(encoding="utf-8") for f in files]
            for txt in first:
                for l in txt.splitlines():
                    o = json.loads(l)
                    self.assertLessEqual(I.parse_utc(o["t"]), int(now.timestamp() * 1000))       # nada con fecha futura
            st = I.scan(self.store, nt)
            self.assertEqual(st["bad"], 0); self.assertGreater(st["trades"], 10); self.assertGreater(st["state"], 20)
            DEMO.seed_store(self.store); DEMO.seed_store(self.store)
            self.assertTrue(self.store.get("demo")); self.assertEqual(self.store.q("SELECT COUNT(*) AS n FROM ledger")[0]["n"], 1)
            nt2 = DEMO.generate(days=12, seed=3, now=now)
            self.assertEqual([f.read_text(encoding="utf-8") for f in sorted((nt2 / I.TELE_DIR).glob("*.jsonl"))], first)
        accts = {a["account"]: a for a in self.store.q("SELECT account, sim, mode FROM accounts")}
        self.assertIn(DEMO.ACCT_EVAL, accts)
        self.assertTrue(all(k.startswith("DEMO") and a["sim"] == 1 for k, a in accts.items()), accts)      # nada de la demo parece una cuenta real
        for k, a in accts.items():                                      # cada cuenta cierra sola: su P&L cerrado explica su saldo
            st = self.store.q("SELECT eq, start FROM state WHERE account=? ORDER BY ts DESC LIMIT 1", (k,))[0]
            pnl = self.store.q("SELECT COALESCE(SUM(pnl), 0) AS p FROM trades WHERE account=?", (k,))[0]["p"]
            self.assertAlmostEqual(st["eq"] - st["start"], pnl, delta=0.02, msg=k)

    def test_demo_passes_the_eval_into_a_second_account(self):
        with mock.patch.object(DEMO, "DEMO_DIR", self.tmp / "demo"):
            nt = DEMO.generate()                                        # la demo por defecto, la que ve Federico
            I.scan(self.store, nt)
        modes = {a["account"]: a["mode"] for a in self.store.q("SELECT account, mode FROM accounts")}
        self.assertEqual(modes, {DEMO.ACCT_EVAL: "Eval", DEMO.ACCT_FUNDED: "Funded"})


# ---------------------------------------------------------------------------- verificador de la primera sesión
FULL = dict(STATE, spos=0, qty=1, q_mom1030=4, q_cpi09=4)


class Verify(PanelCase):
    """python -m nqpanel verificar: lee la telemetría de una sesión y dice qué está mal. No escribe nada."""

    def rows(self, acct="SIM-1"):
        """Una sesión limpia: activación 09:59:59 ET, una operación 10:05 → 10:40 con fotos cada minuto mientras está abierta."""
        out = [("2026-12-09T14:59:59Z", "start", dict(START)), ("2026-12-09T15:00:00Z", "state", dict(FULL)),
               ("2026-12-09T15:05:00Z", "fill", dict(sig="ORB60", dir=1, qty=1, px=21500.25, hist=False))]
        out += [("2026-12-09T15:%02d:01Z" % m, "state", dict(FULL, pos=1, spos=1, un=10.0)) for m in range(5, 40)]
        out += [("2026-12-09T15:40:00Z", "exit", dict(sig="ORB60", name="Profit target", qty=1, px=21520.25)),
                ("2026-12-09T15:40:01Z", "trade", dict(TRADE, hist=False)),
                ("2026-12-09T15:40:02Z", "state", dict(FULL, eq=25338.6)), ("2026-12-09T15:45:00Z", "state", dict(FULL, eq=25338.6))]
        return [(t, ev, acct, b) for t, ev, b in out]

    def put(self, rows, name="SIM-1_20261209.jsonl"):
        self.write([line(t, ev, acct, **b) for t, ev, acct, b in rows], name)

    def check(self, prefix, **kw):
        rep = V.verify(self.nt, **kw)
        got = [c for a in rep["accounts"] for c in a["checks"] if c["title"].startswith(prefix)]
        self.assertEqual(len(got), 1, [c["title"] for a in rep["accounts"] for c in a["checks"]])
        return got[0]

    def test_keys_are_the_ones_the_strategy_writes(self):
        tpl = cs_templates()
        for ev in ("start", "state", "fill", "exit", "trade"):
            self.assertEqual(tuple(re.findall(r'"(\w+)":"?\{\d+\}"?', tpl[ev])), V.KEYS[ev], ev)
        src = read("NQMaster.cs")
        self.assertIn('Tele("warn", "\\"id\\":" + Js(id) + ",\\"msg\\":" + Js(msg));', src); self.assertEqual(V.KEYS["warn"], ("id", "msg"))
        self.assertIn('Tele("log", "\\"msg\\":" + Js(m));', src); self.assertEqual(V.KEYS["log"], ("msg",))
        self.assertEqual(sorted(re.findall(r'Tele\("(\w+)"', src)), sorted(["exit", "fill", "log", "start", "state", "trade", "warn"]))
        env = src[src.index("private void Tele(string ev, string body)"):src.index("// account snapshot:")]
        self.assertEqual(tuple(re.findall(r'\\"(\w+)\\":', env)), V.ENVELOPE)
        for group in (V.NUMBERS, V.INTS, V.BOOLS):                       # ninguna clave con tipo que no exista en el evento
            for ev, keys in group.items():
                self.assertLessEqual(set(keys), set(V.KEYS[ev]), ev)
        self.assertLessEqual(V.NEW_KEYS, set(V.KEYS["state"]) | set(V.KEYS["fill"]) | set(V.KEYS["trade"]))

    def test_a_clean_session_passes_every_point(self):
        self.put(self.rows())
        rep = V.verify(self.nt)
        levels = {c["title"].split(":")[0]: c["level"] for c in rep["accounts"][0]["checks"]}
        self.assertEqual(levels.pop("Pausa"), "nd")                       # no se probó: lo dice, no lo inventa
        self.assertEqual(set(levels.values()), {"ok"}, levels)
        self.assertEqual(len(levels), 13); self.assertEqual((rep["fails"], rep["warns"]), (0, 0))
        c = self.check("Saldo")
        self.assertIn("+$38,10", c["detail"]); self.assertIn("En simulación", c["detail"])       # ahí el saldo sale de las mismas operaciones: lo dice
        self.assertEqual(self.check("Comisión")["title"], "Comisión: $1.90 por contrato (la investigación usa $1.90)")
        txt = V.render(rep)
        self.assertIn("Resultado: 0 falla(s), 0 aviso(s). Nada que corregir.", txt); self.assertIn("[PASA ] Hora de Nueva York", txt)
        rows = self.rows()
        rows[40:40] = [("2026-12-09T15:39:30Z", "state", "SIM-1", dict(FULL, pos=1, spos=1, paused=True))]
        self.put(rows)
        self.assertEqual(self.check("Pausa")["level"], "ok")

    def test_it_only_reads(self):
        self.put(self.rows()); self.put([l for l in self.rows()[:3]], "SIM-1_20261209 - copia.jsonl")
        snap = lambda: sorted((str(p), p.stat().st_size, p.stat().st_mtime_ns) for p in self.tmp.rglob("*"))
        before = snap()
        import contextlib, io
        from nqpanel import __main__ as CLI
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = CLI.main(["verificar", str(self.nt)])
        self.assertEqual(code, 0); self.assertEqual(snap(), before)
        self.assertIn("1 archivo(s) con otro nombre, sin leer: SIM-1_20261209 - copia.jsonl", out.getvalue())      # la copia no se cuenta dos veces
        self.assertIn("42 líneas", out.getvalue())
        src = (ROOT / "nqpanel" / "verify.py").read_text(encoding="utf-8")
        for w in (".unlink(", "os.remove(", ".write_text(", ".write_bytes(", "Store(", "sqlite", "set_pause", "mkdir", "rename", "replace("):
            self.assertNotIn(w, src.replace('.replace(",", "X").replace(".", ",").replace("X", ".")', ""), w)
        self.assertEqual(re.findall(r"(?<![\w.])open\(", src), [])        # ni siquiera abre archivos con open: lee con read_bytes

    def test_exit_codes(self):
        import contextlib, io
        from nqpanel import __main__ as CLI
        def run(*args):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                return CLI.main(["verificar", *args]), out.getvalue()
        code, txt = run(str(self.tmp / "no_existe"))
        self.assertEqual(code, 2); self.assertIn("todavía no escribió nada", txt)
        code, txt = run(str(self.nt))
        self.assertEqual(code, 2); self.assertIn("No hay archivos de telemetría", txt)
        self.put(self.rows())
        self.assertEqual(run(str(self.nt))[0], 0); self.assertEqual(run()[0], 0)                  # sin carpeta usa la configurada
        self.assertEqual(run(str(self.nt), "--dias", "x")[0], 2)
        self.assertEqual(run(str(self.nt), "--cuenta", "OTRA")[0], 2)
        rows = self.rows(); rows[-1][3]["qty"] = 0
        self.put(rows)
        code, txt = run(str(self.nt), "--cuenta", "SIM-1")
        self.assertEqual(code, 1); self.assertIn("[FALLA] Tamaños", txt); self.assertIn("Corregí las fallas antes de operar una cuenta.", txt)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(CLI.main(["verify", str(self.nt)]), 1)             # el nombre en inglés hace lo mismo

    def test_a_file_compiled_before_the_last_changes(self):
        rows = self.rows()
        for _, ev, _, b in rows:
            for k in ("hist", "spos", "qty", "q_mom1030", "q_cpi09"):
                if ev in ("state", "fill", "trade") and not (ev != "state" and k == "qty"):
                    b.pop(k, None)
        self.put(rows)
        c = self.check("Claves")
        self.assertEqual(c["level"], "fail"); self.assertIn("fill.hist (1)", c["title"]); self.assertIn("state.spos (38)", c["title"]); self.assertIn("es anterior", c["detail"])
        self.assertEqual(self.check("Posición")["level"], "nd"); self.assertEqual(self.check("Tamaños")["level"], "nd")
        rows = self.rows(); del rows[0][3]["dd"]
        self.put(rows)
        c = self.check("Claves")
        self.assertIn("start.dd (1)", c["title"]); self.assertIn("no son de la misma versión", c["detail"])
        rows = self.rows(); rows[1][3]["nueva"] = 1; rows.append(("2026-12-09T15:46:00Z", "raro", "SIM-1", {}))
        self.put(rows)
        rep = V.verify(self.nt)
        self.assertEqual(rep["fails"], 0)
        self.assertEqual([c["level"] for c in rep["accounts"][0]["checks"] if "no conoce" in c["title"] and "state.nueva" in c["title"] and "evento raro" in c["title"]], ["warn"])

    def test_unreadable_lines_and_wrong_types(self):
        good = [line(t, ev, acct, **b) for t, ev, acct, b in self.rows()]
        with open(self.tele(), "w", encoding="utf-8", newline="") as f:
            f.write("\n".join(good) + "\n" + '{"t":"2026-12-09T15:46:00Z","ev":"state","acct":"SIM-1","eq":253')      # a medio escribir: no es un error
        c = self.check("Líneas legibles")
        self.assertEqual((c["level"], c["title"]), ("ok", "Líneas legibles: 42 de 42")); self.assertIn("a medio escribir", c["detail"])
        with open(self.tele(), "w", encoding="utf-8", newline="") as f:
            f.write("\r\n".join(good[:5] + ["basura {", '["lista"]', '{"t":"ayer","ev":"state","acct":"SIM-1"}', '{"t":"2026-12-09T15:02:00Z","ev":"state"}'] + good[5:]) + "\r\n")
        c = self.check("Líneas legibles")
        self.assertEqual((c["level"], c["title"]), ("fail", "Líneas legibles: 42 de 46")); self.assertIn("línea 6", c["detail"])
        with open(self.tele(), "w", encoding="utf-8", newline="") as f:
            f.write("\n".join(good[:5] + [good[5][:40] + good[5]] + good[6:]) + "\n")       # una sola, cortada por un cierre brusco: aviso, no falla
        c = self.check("Líneas legibles")
        self.assertEqual((c["level"], c["title"]), ("warn", "Líneas legibles: 41 de 42")); self.assertIn("se cerró de golpe", c["detail"])
        rows = self.rows(); rows[1][3]["eq"] = float("nan"); rows[2][3]["qty"] = "1"; rows[3][3]["paused"] = 0; rows[3][3]["pos"] = True
        self.put(rows)
        c = self.check("Tipos")
        self.assertEqual(c["level"], "fail")
        for k in ("state.eq (1)", "fill.qty (1)", "state.paused (1)", "state.pos (1)"):
            self.assertIn(k, c["title"])
        rows = self.rows()
        for r in rows:
            if r[1] in ("state", "start"):
                r[3]["mode"] = "Off"
            if r[1] == "state":
                r[3].update(thr=None, peak=None, day0=None, best=None)
        self.put(rows)                                                    # sin modo prop esos cuatro no se calculan: vacíos no es un error
        self.assertEqual(self.check("Tipos")["level"], "ok")
        rows[1][3]["eq"] = None
        self.put(rows)
        self.assertIn("state.eq (1)", self.check("Tipos")["title"])

    def test_positions_of_the_account_and_of_the_strategy(self):
        rows = self.rows(); rows[10][3]["spos"] = 0                        # una sola foto distinta: la orden estaba en camino
        self.put(rows)
        self.assertEqual(self.check("Posición")["level"], "ok")
        rows = self.rows(); rows[10][3]["spos"] = 0; rows[11][3]["spos"] = 0
        self.put(rows)
        c = self.check("Posición")
        self.assertEqual(c["level"], "fail"); self.assertIn("la cuenta tiene +1 y la estrategia +0", c["detail"])
        rows = self.rows()
        for r in rows[3:38]:
            r[3]["pos"] = 0                                                # posición del historial: la estrategia la sigue, la cuenta no la tiene
        self.put(rows)
        c = self.check("Posición")
        self.assertEqual(c["level"], "warn"); self.assertIn("Wait until flat", c["detail"])

    def test_entries_and_closes(self):
        rows = self.rows(); rows[2][3]["hist"] = True                      # entrada virtual, cierre contado como real
        self.put(rows)
        c = self.check("Entradas")
        self.assertEqual(c["level"], "fail"); self.assertIn("ORB60", c["detail"])
        rows = self.rows(); del rows[2]
        self.put(rows)
        self.assertEqual(self.check("Entradas")["level"], "warn")
        rows = self.rows()[:38]                                           # todavía abierta
        self.put(rows)
        c = self.check("Entradas")
        self.assertEqual(c["level"], "ok"); self.assertIn("sin cerrar al final: ORB60 x1", c["title"])
        self.put([r for r in self.rows() if r[1] in ("start", "state")][:2])
        self.assertEqual(self.check("Entradas")["level"], "nd"); self.assertEqual(self.check("Saldo")["level"], "nd"); self.assertEqual(self.check("Hora")["level"], "nd")

    def test_balance_against_trades(self):
        def after(eq):
            rows = self.rows(); rows[-1][3]["eq"] = eq; rows[-2][3]["eq"] = eq
            self.put(rows)
            return self.check("Saldo")
        c = after(25300.5 + 38.1 - 1.9)
        self.assertEqual(c["level"], "fail"); self.assertIn("no trae descontada la comisión", c["title"])
        c = after(25300.5 + 38.1 + 1.9)
        self.assertEqual(c["level"], "fail"); self.assertIn("dos veces", c["title"])
        c = after(25300.5 + 538.1)
        self.assertEqual(c["level"], "warn"); self.assertIn("+$500,00", c["title"])
        def real_account(rows):
            for r in rows:
                if r[1] in ("state", "start"):
                    r[3]["sim"] = False
            return rows
        rows = real_account(self.rows())
        self.put(rows)
        c = self.check("Saldo")
        self.assertEqual(c["level"], "ok"); self.assertIn("efectivo de la cuenta", c["detail"]); self.assertIn("operaciones reales", c["detail"])
        rows = real_account(self.rows()); rows[-3][3]["hist"] = True; rows[2][3]["hist"] = True; rows[-1][3]["eq"] = rows[-2][3]["eq"] = 25300.5
        self.put(rows)                                                    # en una cuenta real una operación virtual no mueve el efectivo ni se compara
        self.assertEqual(self.check("Saldo")["level"], "nd")
        rows = self.rows(); rows[-3][3]["hist"] = True; rows[2][3]["hist"] = True
        self.put(rows)                                                    # en simulación sí: la estrategia arma su saldo con todas
        self.assertEqual(self.check("Saldo")["level"], "ok")
        rows = real_account(self.rows()); rows[-2][3]["eq"] = 25300.5      # la foto a un segundo del cierre todavía no tiene el efectivo al día: no se usa de extremo
        self.put(rows)
        self.assertEqual(self.check("Saldo")["level"], "ok")
        rows = real_account(self.rows()); del rows[-1]                    # y si es la única foto plana después del cierre, no hay con qué comparar
        self.put(rows)
        self.assertEqual(self.check("Saldo")["level"], "nd")

    def test_virtual_mark(self):
        rows = self.rows(); rows[-3][3]["in_et"] = "2026-12-09 09:55:00"   # entró antes de la activación y figura como real
        self.put(rows)
        c = self.check("Marca")
        self.assertEqual(c["level"], "fail"); self.assertIn("antes del arranque", c["detail"])
        rows = self.rows(); rows[-3][3]["hist"] = True; rows[2][3]["hist"] = True          # entró con la estrategia ya plana y figura como virtual
        self.put(rows)
        c = self.check("Marca")
        self.assertEqual(c["level"], "fail"); self.assertIn("no la está contando", c["detail"])
        rows = self.rows(); rows[1][3]["spos"] = -1; rows[-3][3]["hist"] = True; rows[2][3]["hist"] = True; rows[-3][3]["in_et"] = "2026-12-09 09:55:00"
        for r in rows[3:38]:
            r[3]["pos"] = 0
        self.put(rows)                                                    # la del historial, bien marcada
        self.assertEqual(self.check("Marca")["level"], "ok")
        # r3: la estrategia la marca real, pero en todas las fotos de ese rato la cuenta estaba plana (orden puesta antes de quedar plana por primera vez)
        rows = self.rows()
        for r in rows[3:38]:
            r[3]["pos"] = 0
        self.put(rows)
        c = self.check("Marca")
        self.assertEqual(c["level"], "fail"); self.assertIn("con la cuenta plana", c["title"]); self.assertIn("en las 35 fotos", c["detail"]); self.assertIn("Executions", c["detail"])
        rows[20][3]["pos"] = 1; self.put(rows)                            # con una sola foto que muestre la posición en la cuenta ya no es eso
        self.assertEqual(self.check("Marca")["level"], "ok")
        # r3: arrancó con Immediately submit: lo del historial sí va a la cuenta y el panel lo marca virtual
        rows = self.rows(); rows[1:1] = [("2026-12-09T14:59:59Z", "warn", "SIM-1", dict(id="nqm_startbeh", msg="NQMaster | WARNING: Start behavior is ImmediatelySubmit"))]
        self.put(rows)
        c = self.check("Marca")
        self.assertEqual(c["level"], "warn"); self.assertIn("Wait until flat", c["title"])
        # r5: con Immediately submit también cuenta la virtual que venía del historial (entrada antes de activar): es la que manda órdenes enseguida
        rows[-3] = (rows[-3][0], "trade", "SIM-1", dict(rows[-3][3], hist=True, in_et="2026-12-09 09:50:00"))
        rows = [r for r in rows if r[1] != "fill"]
        self.put(rows)
        c = self.check("Marca"); self.assertEqual(c["level"], "warn"); self.assertIn("1 operación(es) marcada(s) virtual(es) que pudieron ir a la cuenta", c["detail"])

    def test_new_york_clock(self):
        rows = self.rows(); rows[-3][3].update(in_et="2026-12-09 11:05:00", out_et="2026-12-09 11:40:00")
        self.put(rows)
        c = self.check("Hora")
        self.assertEqual(c["level"], "fail"); self.assertIn("-60 min", c["detail"]); self.assertIn("hora justa", c["detail"]); self.assertIn("No operes", c["detail"])
        rows = self.rows(); rows[-3][3].update(in_et="2026-12-09 10:10:00", out_et="2026-12-09 10:45:00")      # cinco minutos: no es la zona, es el reloj
        self.put(rows)
        c = self.check("Hora")
        self.assertEqual(c["level"], "warn"); self.assertIn("corrido unos 5 min", c["title"]); self.assertIn("Sincronizar ahora", c["detail"])
        rows = self.rows(); rows[-3][3]["hist"] = True; rows[2][3]["hist"] = True; rows[-3][3].update(in_et="2026-12-09 11:05:00", out_et="2026-12-09 11:40:00")
        self.put(rows)                                                    # una virtual también cierra en tiempo real: sirve para medir la hora
        self.assertEqual(self.check("Hora")["level"], "fail")
        pb = self.rows("Playback101"); pb[-3][3].update(in_et="2026-11-03 10:05:00", out_et="2026-11-03 10:40:00"); del pb[10:20]
        self.put(pb, "Playback101_20261209.jsonl")                        # una repetición de otro día: nada de reloj se compara
        lv = {c["title"].split(":")[0]: c["level"] for c in V.verify(self.nt, account="Playback101")["accounts"][0]["checks"]}
        self.assertEqual((lv["Hora de Nueva York"], lv["Cadencia de las fotos"], lv["Marca de lo virtual"], lv["Entradas y cierres"]), ("nd", "nd", "nd", "ok"))
        self.assertNotIn("fail", lv.values())

    def test_snapshot_gaps(self):
        rows = self.rows(); del rows[10:20]                                # diez minutos sin fotos con una posición abierta
        self.put(rows)
        c = self.check("Cadencia")
        self.assertEqual(c["level"], "warn"); self.assertIn("con una posición abierta", c["detail"]); self.assertIn("1 hueco(s)", c["title"])
        rows = self.rows()
        rows += [("2026-12-09T21:55:00Z", "state", "SIM-1", dict(FULL, eq=25338.6)), ("2026-12-09T23:02:00Z", "state", "SIM-1", dict(FULL, eq=25338.6))]
        rows[-3:-3] = [("2026-12-09T%02d:%02d:00Z" % (h, m), "state", "SIM-1", dict(FULL, eq=25338.6)) for h in range(15, 22) for m in range(0, 60, 5) if (h, m) > (15, 45) and (h, m) < (21, 55)]
        self.put(rows)                                                    # el corte diario de 17:00 a 18:00 de Nueva York no es un hueco
        self.assertEqual(self.check("Cadencia")["level"], "ok")

    def test_commission(self):
        rows = self.rows(); rows[-3][3].update(comm=0, pnl=40.0); rows[-1][3]["eq"] = rows[-2][3]["eq"] = 25340.5
        self.put(rows)
        c = self.check("Comisión")
        self.assertEqual(c["level"], "warn"); self.assertIn("no está cobrando comisión", c["title"]); self.assertIn("$1.90", c["detail"])
        rows = self.rows(); rows[-3][3].update(comm=4.5)
        self.put(rows)
        self.assertIn("más que los $1.90", self.check("Comisión")["title"])
        rows = self.rows(); rows[-3][3]["hist"] = True; rows[2][3]["hist"] = True
        self.put(rows)
        self.assertEqual(self.check("Comisión")["level"], "nd")

    def test_sizes_and_loss_limit(self):
        rows = self.rows(); rows[1][3]["q_mom1030"] = 0                    # módulo apagado hoy: vale
        self.put(rows)
        self.assertEqual(self.check("Tamaños")["level"], "ok")
        rows = self.rows(); rows[1][3].update(qty=2, q_cpi09=1)
        self.put(rows)
        self.assertEqual(self.check("Tamaños")["level"], "fail")
        rows = self.rows(); rows[-1][3]["thr"] = 24300
        self.put(rows)
        c = self.check("Límite")
        self.assertEqual(c["level"], "warn"); self.assertIn("24,300", c["detail"])
        rows = self.rows(); rows[-1][3]["eq"] = 24399.0
        self.put(rows)
        self.assertEqual(self.check("Límite")["level"], "warn")
        rows = self.rows()
        for r in rows:
            if r[1] in ("state", "start"):
                r[3]["mode"] = "Off"
        self.put(rows)
        self.assertEqual(self.check("Límite")["level"], "nd")

    def test_r4_false_alarms_and_false_passes(self):
        # r4 (revisión adversarial del 13-dic): casos reales que el verificador leía mal
        # 1) la receta de la guía: entra real, se reactiva con la posición abierta, la posición vuelve del historial y cierra virtual. La marca está bien
        rows = self.rows()[:3] + [("2026-12-09T15:%02d:01Z" % m, "state", "SIM-1", dict(FULL, pos=1, spos=1, un=10.0)) for m in range(5, 10)]
        rows += [("2026-12-09T15:12:00Z", "start", "SIM-1", dict(START))]
        rows += [("2026-12-09T15:%02d:01Z" % m, "state", "SIM-1", dict(FULL, pos=0, spos=1, un=10.0)) for m in range(12, 40)]
        rows += [("2026-12-09T15:40:01Z", "trade", "SIM-1", dict(TRADE, hist=True)), ("2026-12-09T15:40:02Z", "state", "SIM-1", dict(FULL, eq=25338.6)),
                 ("2026-12-09T15:45:00Z", "state", "SIM-1", dict(FULL, eq=25338.6))]
        self.put(rows)
        # r5: la marca está bien, pero el cierre real de esa entrada no figura en ninguna operación: aviso (r4 lo dejaba en PASA)
        c = self.check("Entradas"); self.assertEqual(c["level"], "warn"); self.assertIn("al reactivar", c["title"]); self.assertIn("Executions", c["detail"])
        self.assertEqual(self.check("Marca")["level"], "ok")
        self.assertEqual(self.check("Posición")["level"], "warn")                                 # lo que sí dice: siguió una posición virtual
        # 2) una ejecución que llega 40 min tarde (NinjaTrader desconectado) con otra que coincide: aviso, no «no operes»
        rows = self.rows()
        rows[-3] = ("2026-12-09T16:20:01Z", "trade", "SIM-1", rows[-3][3])
        rows += [("2026-12-09T16:50:00Z", "fill", "SIM-1", dict(sig="VW13", dir=1, qty=1, px=21510.0, hist=False)),
                 ("2026-12-09T17:00:01Z", "trade", "SIM-1", dict(TRADE, sig="VW13", in_et="2026-12-09 11:50:00", out_et="2026-12-09 12:00:00", hist=False))]
        rows.sort(key=lambda r: r[0]); self.put(rows)
        c = self.check("Hora")
        self.assertEqual(c["level"], "warn"); self.assertIn("1 de 2", c["title"]); self.assertIn("desconectado", c["detail"])
        rows[-1][3].update(in_et="2026-12-09 12:50:00", out_et="2026-12-09 13:00:00"); self.put(rows)
        self.assertEqual(self.check("Hora")["level"], "fail")                                     # las dos corridas: la zona horaria sí
        # 3) el aviso de Start behavior de una activación anterior no tapa la FALLA de hoy
        rows = self.rows(); rows[-3][3]["hist"] = True; rows[2][3]["hist"] = True
        rows[:0] = [("2026-12-08T14:59:58Z", "warn", "SIM-1", dict(id="nqm_startbeh", msg="NQMaster | WARNING: Start behavior is ImmediatelySubmit")),
                    ("2026-12-08T14:59:59Z", "start", "SIM-1", dict(START)), ("2026-12-08T15:00:00Z", "state", "SIM-1", dict(FULL))]
        self.put(rows)
        c = self.check("Marca"); self.assertEqual(c["level"], "fail"); self.assertIn("no la está contando", c["detail"])
        # 4) una comisión chica sin descontar en una sola operación ya no entra en la tolerancia (con $1 de tolerancia pasaba hasta una de $1)
        rows = self.rows(); rows[-3][3]["comm"] = 0.5; rows[-1][3]["eq"] = rows[-2][3]["eq"] = 25300.5 + 38.1 - 0.5
        self.put(rows)
        self.assertIn("no trae descontada la comisión", self.check("Saldo")["title"])
        # 5) el límite de pérdida que baja al reactivar (pico perdido): avisa, no «nunca bajó». Solo en una cuenta real (r5)
        real = lambda r: (r[0], r[1], r[2], dict(r[3], sim=False)) if r[1] in ("start", "state") else r
        rows = [real(r) for r in self.rows()] + [("2026-12-09T16:00:00Z", "start", "SIM-1", dict(START, sim=False)),
                                                  ("2026-12-09T16:00:01Z", "state", "SIM-1", dict(FULL, eq=25338.6, thr=24000, sim=False))]
        self.put(rows)
        c = self.check("Límite"); self.assertEqual(c["level"], "warn"); self.assertIn("al reactivar", c["title"]); self.assertIn("PropPeakOverride", c["detail"])
        # en Sim cada activación abre una cuenta simulada nueva (sin archivo prop): que arranque más abajo es lo esperado
        rows = self.rows() + [("2026-12-09T16:00:00Z", "start", "SIM-1", dict(START)),
                              ("2026-12-09T16:00:01Z", "state", "SIM-1", dict(FULL, eq=25338.6, thr=24000))]
        self.put(rows)
        self.assertEqual(self.check("Límite")["level"], "ok")
        # el saldo por debajo del límite no queda tapado por un «bajó al reactivar»: los dos, el saldo primero
        rows = [real(r) for r in self.rows()]
        rows[20] = (rows[20][0], "state", "SIM-1", dict(rows[20][3], eq=24300.0, un=0.0))
        rows += [("2026-12-09T16:00:00Z", "start", "SIM-1", dict(START, sim=False)),
                 ("2026-12-09T16:00:01Z", "state", "SIM-1", dict(FULL, eq=25338.6, thr=24000, sim=False))]
        self.put(rows)
        c = self.check("Límite"); self.assertEqual(c["level"], "warn"); self.assertIn("por debajo", c["title"]); self.assertIn("1 aviso(s) más", c["title"])
        self.assertIn("al reactivar", c["detail"])
        # 6) un archivo dañado (pos no entero) no tumba al verificador: lo informa
        rows = self.rows()
        for r in rows[5:10]:
            r[3]["pos"] = 1.5
        self.put(rows)
        self.assertEqual(self.check("Tipos")["level"], "fail")
        self.assertIn("1.5", self.check("Posición de la cuenta")["detail"])

    def test_r5_rules_no_test_was_holding(self):
        # r5: mutantes que sobrevivían. Hora de NY: dos de dos escritas 40 min tarde no son «NinjaTrader desconectado», es el reloj o la zona
        rows = self.rows()
        rows[-3] = ("2026-12-09T16:20:01Z", "trade", "SIM-1", rows[-3][3])
        rows += [("2026-12-09T16:50:00Z", "fill", "SIM-1", dict(sig="VW13", dir=1, qty=1, px=21510.0, hist=False)),
                 ("2026-12-09T17:00:01Z", "trade", "SIM-1", dict(TRADE, sig="VW13", in_et="2026-12-09 11:10:00", out_et="2026-12-09 11:20:00", hist=False))]
        rows.sort(key=lambda r: r[0]); self.put(rows)
        c = self.check("Hora"); self.assertEqual(c["level"], "fail"); self.assertIn("2 de 2", c["title"])
        # una escrita 40 min ANTES de su cierre no es un retraso de conexión: cuenta como zona aunque la otra coincida
        rows = self.rows() + [("2026-12-09T16:50:00Z", "fill", "SIM-1", dict(sig="VW13", dir=1, qty=1, px=21510.0, hist=False)),
                              ("2026-12-09T17:00:01Z", "trade", "SIM-1", dict(TRADE, sig="VW13", in_et="2026-12-09 12:30:00", out_et="2026-12-09 12:40:00", hist=False))]
        rows.sort(key=lambda r: r[0]); self.put(rows)
        c = self.check("Hora"); self.assertEqual(c["level"], "fail"); self.assertIn("1 de 2", c["title"])
        # límite de pérdida: una reactivación con otro saldo inicial es otra cuenta, no un pico perdido
        real = lambda r: (r[0], r[1], r[2], dict(r[3], sim=False)) if r[1] in ("start", "state") else r
        rows = [real(r) for r in self.rows()] + [("2026-12-09T16:00:00Z", "start", "SIM-1", dict(START, sim=False, start=20000)),
                                                  ("2026-12-09T16:00:01Z", "state", "SIM-1", dict(FULL, eq=20000.0, start=20000, thr=19000, sim=False))]
        self.put(rows)
        self.assertEqual(self.check("Límite")["level"], "ok")
        # chequeo 7: una operación real que entró 59 s antes de la activación según la ejecución, sin entrada escrita, es un cierre sin entrada
        # (el margen de 120 s es por el reloj de la PC); sin el margen pasaba como «venía de antes»
        rows = [r for r in self.rows() if r[1] != "fill"]
        rows[-3][3]["in_et"] = "2026-12-09 09:59:00"
        self.put(rows)
        c = self.check("Entradas"); self.assertEqual(c["level"], "warn"); self.assertIn("sin una entrada", c["title"])

    def test_r5_overfill_zero_qty_and_carried(self):
        # una salida sobrellenada abre una posición: la operación lleva el nombre de la salida y no tiene entrada escrita. Aviso propio, no «cierre sin entrada»
        rows = self.rows()
        rows[-2:-2] = [("2026-12-09T15:40:30Z", "trade", "SIM-1", dict(TRADE, sig="Profit target", dir=-1, in_et="2026-12-09 10:40:00",
                                                                        out_et="2026-12-09 10:40:30", pnl=-2.4, hist=False))]
        self.put(rows)
        c = self.check("Entradas"); self.assertEqual(c["level"], "warn"); self.assertIn("sobrellenada", c["title"]); self.assertNotIn("sin una entrada", c["title"])
        # la misma operación marcada virtual no avisa (en la fase virtual no hay cuenta que mirar)
        rows[-3][3]["hist"] = True; self.put(rows)
        self.assertEqual(self.check("Entradas")["level"], "ok")
        # una ejecución de 0 contratos: no tumba al verificador (KeyError antes) y «Tipos» la marca
        rows = self.rows(); rows[2][3]["qty"] = 0
        self.put(rows)
        self.assertEqual(self.check("Tipos")["level"], "fail"); self.assertIn("fill.qty", self.check("Tipos")["title"])
        self.assertIn("Entradas y cierres", self.check("Entradas")["title"])
        # lo real abierto al reactivar se anota aunque después no cierre nada (cuenta plana, estrategia plana)
        rows = self.rows()[:10] + [("2026-12-09T15:12:00Z", "start", "SIM-1", dict(START)), ("2026-12-09T15:12:01Z", "state", "SIM-1", dict(FULL))]
        self.put(rows)
        c = self.check("Entradas"); self.assertEqual(c["level"], "warn"); self.assertIn("1 entrada(s) real(es)", c["title"])

    def test_accounts_days_and_the_demo(self):
        self.put(self.rows()); self.put(self.rows("SIM-2"), "SIM-2_20261209.jsonl")
        old = [(t.replace("12-09", "12-08"), ev, a, b) for t, ev, a, b in self.rows()]
        old[-3][3].update(in_et="2026-12-08 10:05:00", out_et="2026-12-08 10:40:00"); old[1][3]["qty"] = 0
        self.put(old, "SIM-1_20261208.jsonl")
        rep = V.verify(self.nt, days=1)
        self.assertEqual([a["account"] for a in rep["accounts"]], ["SIM-1", "SIM-2"]); self.assertEqual(rep["fails"], 0)
        self.assertEqual(V.verify(self.nt, days=0)["fails"], 1)             # el día viejo solo se lee si lo pedís
        self.assertEqual([a["account"] for a in V.verify(self.nt, account="SIM-2")["accounts"]], ["SIM-2"])
        with mock.patch.object(DEMO, "DEMO_DIR", self.tmp / "demo"):
            nt = DEMO.generate()
        rep = V.verify(nt, days=0)
        self.assertEqual(rep["fails"], 0, V.render(rep))
        self.assertEqual({a["account"] for a in rep["accounts"]}, {DEMO.ACCT_EVAL, DEMO.ACCT_FUNDED})
        for a in rep["accounts"]:
            lv = {c["title"].split(":")[0]: c["level"] for c in a["checks"]}
            for k in ("Líneas legibles", "Claves de cada evento", "Tipos de los valores", "Saldo contra operaciones", "Marca de lo virtual", "Hora de Nueva York", "Comisión", "Tamaños"):
                self.assertEqual(lv[k], "ok", (a["account"], k))


# ---------------------------------------------------------------------------- archivos estáticos y alcance del paquete
class Migration(unittest.TestCase):
    """Una base creada por la versión anterior del panel se abre con la nueva sin perder nada."""

    OLD = """
    CREATE TABLE trades (id INTEGER PRIMARY KEY AUTOINCREMENT, account TEXT, sig TEXT, dir INTEGER, qty INTEGER, in_px REAL, out_px REAL, pnl REAL, comm REAL,
                         in_et TEXT, out_et TEXT, day TEXT, exit_name TEXT, source TEXT, UNIQUE (account, sig, in_et, out_et, qty, in_px, out_px));
    CREATE TABLE state (account TEXT, ts INTEGER, eq REAL, un REAL, start REAL, thr REAL, peak REAL, day0 REAL, best REAL, mode TEXT, preset TEXT, profile TEXT,
                        pos INTEGER, paused INTEGER, status TEXT, target REAL, payout_at REAL, dd REAL, contracts INTEGER, sim INTEGER, PRIMARY KEY (account, ts));
    CREATE INDEX ix_trades_day ON trades (day);
    INSERT INTO trades (account, sig, dir, qty, in_px, out_px, pnl, comm, in_et, out_et, day, exit_name, source) VALUES
        ('SIM-1','ORB60',1,1,21500.25,21520.25,38.1,1.9,'2026-12-09 10:05:00','2026-12-09 10:40:00','2026-12-09','Profit target','telemetry'),
        ('Sim101','VW13',-1,2,21510,21525,-63.8,3.8,'2026-12-10 13:05:00','2026-12-10 13:20:00','2026-12-10','Stop loss','csv');
    INSERT INTO state (account, ts, eq, un, pos, paused, contracts, sim) VALUES ('SIM-1', 1796799601000, 25300.5, 0, 0, 0, 1, 1);
    """

    def test_old_database_is_upgraded_in_place(self):
        import sqlite3
        tmp = Path(tempfile.mkdtemp(prefix="nqpanel_mig_")); self.addCleanup(shutil.rmtree, tmp, True)
        db = sqlite3.connect(str(tmp / "nqpanel.sqlite")); db.executescript(self.OLD); db.commit(); db.close()
        st = Store(tmp / "nqpanel.sqlite"); self.addCleanup(st.close)
        self.assertEqual([(t["sig"], t["pnl"], t["source"], t["src"], t["dup"]) for t in st.q("SELECT * FROM trades ORDER BY id")],
                         [("ORB60", 38.1, "telemetry", None, 0), ("VW13", -63.8, "csv", None, 0)])
        s = st.q("SELECT * FROM state")[0]
        self.assertEqual((s["eq"], s["spos"], s["qty"], s["q_mom1030"]), (25300.5, None, None, None))
        nt = tmp / "nt"; (nt / I.TELE_DIR).mkdir(parents=True)
        (nt / I.TELE_DIR / "SIM-1_20261211.jsonl").write_text("".join(line("2026-12-11T15:40:01Z", "trade", **dict(TRADE, in_et="2026-12-11 10:05:00", out_et="2026-12-11 10:40:00")) + "\n"
                                                                    for _ in range(2)), encoding="utf-8")
        self.assertEqual(I.scan(st, nt)["trades"], 2)                    # la restricción vieja por contenido ya no está: dos idénticas entran
        (nt / I.TELE_DIR / "SIM-1_20261209.jsonl").write_text(line("2026-12-09T15:40:01Z", "trade", **TRADE) + "\n", encoding="utf-8")
        self.assertEqual(I.scan(st, nt)["trades"], 0)                    # la que ya estaba de antes (sin línea de origen) no se duplica: se reemplaza
        self.assertEqual(st.q("SELECT COUNT(*) AS n FROM trades")[0]["n"], 4)
        st.close()
        st2 = Store(tmp / "nqpanel.sqlite"); self.addCleanup(st2.close)  # abrirla otra vez no cambia nada
        self.assertEqual(st2.q("SELECT COUNT(*) AS n FROM trades")[0]["n"], 4)
        self.assertEqual(st2.q("SELECT name FROM sqlite_master WHERE name='trades_old'"), [])

    def test_migration_cut_halfway_is_resumed(self):
        import sqlite3
        from nqpanel import store as S
        tmp = Path(tempfile.mkdtemp(prefix="nqpanel_mig_")); self.addCleanup(shutil.rmtree, tmp, True)
        # (a) el proceso murió entre el cambio de nombre y la copia: trades_old tiene todo y la tabla nueva está vacía
        db = sqlite3.connect(str(tmp / "a.sqlite")); db.executescript(self.OLD); db.execute("UPDATE trades SET id = id * 10 + 3")      # ids con huecos: 13 y 23
        db.execute("ALTER TABLE trades RENAME TO trades_old"); db.executescript(S.SCHEMA); db.commit(); db.close()
        st = Store(tmp / "a.sqlite"); self.addCleanup(st.close)
        self.assertEqual([(t["id"], t["sig"], t["pnl"], t["src"]) for t in st.q("SELECT * FROM trades ORDER BY id")], [(13, "ORB60", 38.1, None), (23, "VW13", -63.8, None)])     # cada una conserva su número
        self.assertEqual(st.q("SELECT name FROM sqlite_master WHERE name='trades_old'"), [])
        self.assertEqual(st.q("SELECT name FROM sqlite_master WHERE type='index' AND name='ix_trades_day'"), [{"name": "ix_trades_day"}])
        # (b) después del corte el panel siguió andando y cargó operaciones en la tabla nueva, con los mismos números de fila
        db = sqlite3.connect(str(tmp / "b.sqlite")); db.executescript(self.OLD); db.execute("ALTER TABLE trades RENAME TO trades_old"); db.executescript(S.SCHEMA)
        db.execute("INSERT INTO trades (id, account, sig, dir, qty, in_px, out_px, pnl, comm, in_et, out_et, day, exit_name, source, src, pos, dup) VALUES "
                   "(1,'SIM-1','MOM11',1,1,21600,21610,18.1,1.9,'2026-12-11 11:00:00','2026-12-11 11:30:00','2026-12-11','Exit on session close','telemetry','t:SIM-1_20261211.jsonl',0,0),"
                   "(2,'Sim101','VW13',-1,2,21510,21525,-63.8,3.8,'2026-12-10 13:05:00','2026-12-10 13:20:00','2026-12-10','Stop loss','telemetry','t:Sim101_20261210.jsonl',0,0)")
        db.commit(); db.close()
        st = Store(tmp / "b.sqlite"); self.addCleanup(st.close)
        got = sorted((t["sig"], t["pnl"], t["src"] is None) for t in st.q("SELECT * FROM trades"))
        self.assertEqual(got, [("MOM11", 18.1, False), ("ORB60", 38.1, True), ("VW13", -63.8, False)])      # la vieja que faltaba entra; la que ya estaba no se duplica
        self.assertEqual(st.q("SELECT name FROM sqlite_master WHERE name='trades_old'"), [])


class Static(unittest.TestCase):
    STATIC = ROOT / "nqpanel" / "static"

    def test_no_html_injection_sinks(self):
        for p in self.STATIC.glob("*.js"):
            src = p.read_text(encoding="utf-8")
            for w in (".innerHTML", ".outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function"):
                self.assertNotIn(w, src, f"{w} en {p.name}")

    def test_only_local_assets(self):
        html = (self.STATIC / "index.html").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'(?:src|href)="(?:https?:)?//[^"]*"', html), [])
        for p in list(self.STATIC.glob("*.js")) + list(self.STATIC.glob("*.css")):
            self.assertEqual(re.findall(r"""(?:fetch\(|import\s+[^;]*from\s+|url\()\s*['"]?https?://""", p.read_text(encoding="utf-8")), [], p.name)

    @unittest.skipUnless(shutil.which("node"), "sin node")
    def test_javascript_parses(self):
        for p in sorted(self.STATIC.glob("*.js")):
            r = subprocess.run(["node", "--check", str(p)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, p.name + ": " + r.stderr[:300])

    def test_windows_scripts(self):
        ps = (ROOT / "tools" / "instalar_panel.ps1").read_bytes()
        self.assertTrue(ps.startswith(b"\xef\xbb\xbf")); body = ps[3:].decode("ascii")            # ASCII puro: PowerShell 5.1 no adivina codificaciones
        self.assertEqual(re.findall(r'"[^"\n]*\$[A-Za-z_]\w*:[^"\n]*"', body), [])              # "$var:" dentro de comillas rompe el script
        self.assertEqual(body.count("{"), body.count("}")); self.assertEqual(body.count("("), body.count(")"))
        for rel in ("tools/abrir_panel.bat", "nqpanel/requirements.txt", "docs/guia/panel-local.md", "tools/instalar_en_pc.ps1"):
            self.assertTrue((ROOT / rel).is_file(), rel)
            self.assertIn(rel.replace("/", "\\").split("\\", 1)[1] if rel.startswith("nqpanel") else rel.replace("/", "\\"), body, rel)
        for flag in ("-m venv", "-m pip install", "-m nqpanel ingest", "-m nqpanel token", "config.json", "WScript.Shell"):
            self.assertIn(flag, body)
        bat = (ROOT / "tools" / "abrir_panel.bat").read_bytes()
        bat.decode("ascii")
        self.assertNotIn(b"\n", bat.replace(b"\r\n", b""))                                        # CRLF en todas las líneas: cmd.exe lo necesita para goto
        text = bat.decode("ascii")
        for label in re.findall(r"goto :(\w+)", text):
            self.assertIn("\r\n:" + label + "\r\n", text, label)
        for cmd in ("-m nqpanel %MODO%", "-m nqpanel demo --abrir", "-m nqpanel verificar %2", r"nqpanel\.venv\Scripts\python.exe"):
            self.assertIn(cmd, text)
        from nqpanel import __main__ as CLI
        for word in ("open", "run", "demo", "ingest", "token", "verificar"):
            self.assertIn(f'"{word}"', (ROOT / "nqpanel" / "__main__.py").read_text(encoding="utf-8"), word)
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(CLI.main(["help"]), 0); self.assertEqual(CLI.main(["inventado"]), 2)
        self.assertIn("comando desconocido: inventado", out.getvalue())

    def test_strategy_installer_only_names_files_that_exist(self):
        """instalar_en_pc.ps1 corre con ErrorActionPreference = Stop: un archivo que no está corta la instalación a la mitad."""
        raw = (ROOT / "tools" / "instalar_en_pc.ps1").read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf")); body = raw[3:].decode("ascii")
        self.assertNotIn("\r", body)
        self.assertEqual(re.findall(r'"[^"\n]*\$[A-Za-z_]\w*:[^"\n]*"', body), [])
        self.assertEqual(body.count("{"), body.count("}")); self.assertEqual(body.count("("), body.count(")"))
        cs = sorted(set(re.findall(r'"([A-Za-z0-9_]+\.cs)"', body)))
        self.assertIn("NQMaster.cs", cs); self.assertGreaterEqual(len(cs), 2)
        for name in cs:
            self.assertTrue((ROOT / name).is_file(), name + " no está en la raíz del repo")
            head = (ROOT / name).read_text(encoding="utf-8-sig")
            kind = "Strategies" if re.search(r"namespace NinjaTrader\.NinjaScript\.Strategies", head) else "Indicators"
            self.assertRegex(body, r'Nombre = "%s";\s+Carpeta = "%s"' % (re.escape(name), kind), name + " va en " + kind)
        self.assertRegex(body, r'Nombre = "NQMaster\.cs";\s+Carpeta = "Strategies"; Obligatorio = \$true')
        self.assertEqual(body.count("Obligatorio = $true"), 1)                                     # solo la estrategia corta la instalación
        docs = re.findall(r"\$Destino\\([A-Za-z0-9_.\\]+\.(?:md|ps1))", body)
        self.assertGreaterEqual(len(docs), 3)
        for rel in docs + ["requirements.txt", "tools\\restore_data.py"]:
            self.assertTrue((ROOT / rel.replace("\\", "/")).is_file(), rel)
            self.assertIn(rel, body)
        for cmd in ("Get-FileHash", "backup_nqmaster_", "git clone", "pull --ff-only", "se omite"):
            self.assertIn(cmd, body)

    def test_package_never_sends_orders_or_touches_the_strategy(self):
        """El panel escribe en la carpeta de NinjaTrader una sola cosa: el archivo de pausa (ingest.set_pause)."""
        writers = {}
        for p in sorted((ROOT / "nqpanel").glob("*.py")):
            src = p.read_text(encoding="utf-8")
            for w in ("NQMaster.cs", "AtmStrategy", "SubmitOrder", "EnterLong", "EnterShort"):
                if p.name not in ("graph.py", "build_data.py"):          # esos dos solo leen el repo: la documentación para el mapa y el calendario de la estrategia para el plan del día
                    self.assertNotIn(w, src.replace("NQMaster.cs desde", "").replace("que NQMaster.cs", "").replace("de NQMaster.cs", "")
                                     .replace("el NQMaster.cs", "").replace("con NQMaster.cs", ""), f"{w} en {p.name}")
            n = len(re.findall(r"\.unlink\(|os\.remove\(|\.write_text\(|\.write_bytes\(|open\([^)]*[\"'][wax]", src))
            if n:
                writers[p.name] = n
        self.assertEqual(set(writers), {"app.py", "build_data.py", "demo.py", "ingest.py", "supervisor.py"})
        ing = (ROOT / "nqpanel" / "ingest.py").read_text(encoding="utf-8")
        body = ing[ing.index("def set_pause("):ing.index("# ---------------------------------------------------------------------------- CSV")]
        wr = r"\.unlink\(|\.write_text\(|\.write_bytes\(|os\.remove\(|open\([^)]*[\"'][wax]"                 # "x" cuenta: crear el archivo de pausa es escribir
        self.assertEqual(len(re.findall(wr, ing)), len(re.findall(wr, body)))
        self.assertGreaterEqual(len(re.findall(wr, body)), 2)             # crear y borrar la pausa
        self.assertEqual(writers["supervisor.py"], 1)                    # su propio archivo de instrucciones, en la carpeta de estado del panel


if __name__ == "__main__":
    unittest.main()
