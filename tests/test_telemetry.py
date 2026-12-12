"""Telemetría de NQMaster.cs para el panel local (2026-12-12): solo salida y JSON válido.

- estático: la región de telemetría no llama a ninguna orden ni lee o borra archivos; cada plantilla de evento es JSON válido cuando los
  huecos se llenan con valores JSON; los eventos son los que el panel (nqpanel/ingest.py) sabe leer;
- con mono: Js y Jn (las dos funciones que arman los valores) producen JSON que Python parsea igual que el texto original.
"""
import json, re, unittest

from tests._util import HAS_MONO, read, cs_method, mono_run

EVENTS = {"start", "state", "fill", "exit", "trade", "warn", "log"}
FORBIDDEN = ("EnterLong", "EnterShort", "ExitLong", "ExitShort", "SetStopLoss", "SetProfitTarget", "CancelOrder", "Flatten", "SubmitOrder",
             "File.Read", "File.Delete", "File.WriteAll", "File.Move", "File.Copy")


def region(src):
    a = src.index("// ---- panel telemetry"); b = src.index("private void NewsListCheck()", a)
    return src[a:b]


class TelemetryStatic(unittest.TestCase):
    def test_region_is_output_only(self):
        reg = region(read("NQMaster.cs"))
        for w in FORBIDDEN: self.assertNotIn(w, reg, w + " en la región de telemetría")
        for head in ("private void Tele(", "private void TeleState(", "private void TeleTrade("):
            body = cs_method(reg, head)
            first = body[body.index("{") + 1:].strip().split("\n")[0]
            self.assertTrue(first.startswith("if (!PanelTelemetry || State != State.Realtime"), head + " no empieza por la guarda: " + first)
            self.assertIn("catch { }", body, head + " no traga los errores de E/S")

    def test_event_names(self):
        src = read("NQMaster.cs")
        self.assertEqual(set(re.findall(r'\bTele\("(\w+)"', src)), EVENTS)

    def test_templates_are_json(self):
        src = read("NQMaster.cs")
        tpl = re.findall(r'Tele\("(\w+)", string\.Format\(CultureInfo\.InvariantCulture, "((?:[^"\\]|\\.)*)"', src)
        self.assertEqual({e for e, _ in tpl}, {"start", "state", "fill", "exit", "trade"})
        for ev, t in tpl:
            body = t.replace('\\"', '"')
            n = [int(x) for x in re.findall(r"\{(\d+)\}", body)]
            self.assertEqual(n, list(range(len(n))), ev + ": huecos fuera de orden")
            self.assertNotRegex(re.sub(r"\{\d+\}", "", body), r"[{}]", ev + ": llave literal en string.Format")
            obj = json.loads("{" + re.sub(r"\{\d+\}", "1", body) + "}")
            self.assertTrue(obj, ev)
        concat = re.findall(r'Tele\("(warn|log)", "((?:[^"\\]|\\.)*)" \+ Js\(', src)
        self.assertEqual({e for e, _ in concat}, {"warn", "log"})

    def test_review_fixes_of_2026_12_12(self):
        src = read("NQMaster.cs"); reg = region(src)
        tele, state, trade = cs_method(reg, "private void Tele("), cs_method(reg, "private void TeleState("), cs_method(reg, "private void TeleTrade(")
        # una sola escritura por línea, bajo un candado compartido por todas las instancias, a un nombre de archivo limpio
        self.assertIn("private static readonly object teleLock", reg)
        self.assertEqual(len(re.findall(r"File\.AppendAllText\(", reg)), 1)
        self.assertRegex(tele, r"lock \(teleLock\) \{ File\.AppendAllText\(Path\.Combine\(dir, TeleName\(acct\)")
        self.assertIn("Path.GetInvalidFileNameChars()", cs_method(reg, "private static string TeleName("))
        # la posición informada es la de la cuenta, con la de la estrategia aparte, y las dos entran en la clave de cambio
        self.assertIn("pos = SignedQty(PositionAccount)", state); self.assertIn("spos = SignedQty(Position)", state)
        key = re.search(r"string key = ([^;]+);", state).group(1)
        for part in ("pos", "spos", "q", "q10", "q9", "paused", "PropMode", "status"):
            self.assertRegex(key, r"(^|\+ )%s( \+|$)" % part, part)
        self.assertIn("Jn(Math.Round(eq))", key)                           # el saldo también: el efectivo de un cierre puede llegar una barra tarde
        self.assertLess(state.index("double eq = "), state.index("string key = "))
        self.assertIn("(pos != 0 || spos != 0 ? 55 : 300)", state)       # con posición abierta, una foto por barra
        # el P&L abierto es el mismo que usa el motor del stop diario
        self.assertIn("SimAccount ? (spos == 0 ? 0 : Position.GetUnrealizedProfitLoss(PerformanceUnit.Currency, Closes[0][0])) : Account.Get(AccountItem.UnrealizedProfitLoss, Currency.UsDollar)", state)
        # una operación que entró antes de pasar a tiempo real es virtual
        self.assertIn("teleLiveAt = DateTime.MinValue", reg)             # sin ese dato nada se marca como virtual
        live = src[src.index("else if (State == State.Realtime)"):src.index("else if (State == State.Terminated)")]
        self.assertLess(live.index("teleLiveAt = NowClock();"), live.index('Tele("start"'))
        self.assertEqual(src.count("teleLiveAt ="), 2)                   # la declaración y el paso a tiempo real, nada más

    def test_review_fixes_of_2026_12_12_c(self):
        src = read("NQMaster.cs"); reg = region(src)
        state, trade = cs_method(reg, "private void TeleState("), cs_method(reg, "private void TeleTrade(")
        hw, flat, virt = cs_method(reg, "private int TeleHwQty("), cs_method(reg, "private void TeleFlat("), cs_method(reg, "private bool TeleVirtual(")
        # (1) con WaitUntilFlat la estrategia sigue virtual hasta quedar plana una vez en tiempo real: lo que entra antes de eso es virtual
        self.assertIn("teleRealFrom = DateTime.MaxValue", reg)            # hasta saberlo, todo es virtual
        self.assertIn("return entryTime <= teleLiveAt || entryTime < teleRealFrom;", virt)
        self.assertIn('TeleVirtual(t.Entry.Time) ? "true" : "false"', trade)
        live = src[src.index("else if (State == State.Realtime)"):src.index("else if (State == State.Terminated)")]
        self.assertIn('teleRealFrom = !StartBehavior.ToString().StartsWith("WaitUntilFlat") || Position.MarketPosition == MarketPosition.Flat ? teleLiveAt : DateTime.MaxValue;', live)      # las dos variantes de "esperar a quedar plana"
        self.assertLess(live.index("teleRealFrom ="), live.index('Tele("start"'))
        self.assertTrue(flat.lstrip().split("{", 1)[1].lstrip().startswith("if (!PanelTelemetry || State != State.Realtime"))
        self.assertIn("mp != MarketPosition.Flat || teleRealFrom != DateTime.MaxValue) return;", flat)      # se fija una sola vez, al primer plano
        self.assertIn("catch { }", flat)
        self.assertIn("teleRealFrom = teleExitAt > n ? teleExitAt : n;", flat)                               # nunca antes del cierre que la dejó plana
        pos_upd = cs_method(src, "protected override void OnPositionUpdate(")
        self.assertIn("TeleFlat(marketPosition);", pos_upd)
        self.assertEqual(len(re.findall(r"teleRealFrom =(?!=)", src)), 3)                  # declaración, paso a tiempo real y primer plano
        self.assertIn('\\"hist\\":{4}", Js(m.Sig), m.Dir, quantity, Jn(m.EntryPx), teleRealFrom == DateTime.MaxValue ? "true" : "false"', src)      # la entrada lo dice
        self.assertIn("if (time > teleExitAt) teleExitAt = time;", src)
        # (2) el tamaño de los módulos de winrate alto sale de la misma cuenta que usa la entrada: 0 si el módulo está apagado, normal sin refuerzo
        self.assertIn('q10 = TeleHwQty("MOM1030", Mom1030Multiplier, q); q9 = TeleHwQty("CPI09", Cpi09Multiplier, q);', state)
        self.assertIn("if (m == null || !m.On) return 0;", hw); self.assertIn("return noBoost || h <= q ? q : h;", hw)
        entry = src[src.index('if (!noBoost && m.Sig == "CPI09"'):src.index("if (m.DoubleDist > 0 && !noBoost")]
        self.assertIn("HwQty(Cpi09Multiplier) > Qty()", entry); self.assertIn("HwQty(Mom1030Multiplier) > Qty()", entry)    # la regla que el panel replica
        # los ayudantes nuevos solo leen: ni órdenes ni archivos
        for body in (hw, flat, virt):
            self.assertIsNone(re.search(r"Enter(Long|Short)|Exit(Long|Short)|SubmitOrder|File\.", body))

    def test_default_on_and_not_a_strategy_parameter(self):
        src = read("NQMaster.cs")
        self.assertIn("PanelTelemetry = true;", src)
        line = [l for l in src.split("\n") if "public bool PanelTelemetry" in l][0]
        self.assertNotIn("NinjaScriptProperty", line)      # no cambia la firma de parámetros del Strategy Analyzer ni las plantillas guardadas


@unittest.skipUnless(HAS_MONO, "sin mono / mcs")
class TelemetryMono(unittest.TestCase):
    def test_js_jn_roundtrip(self):
        src = read("NQMaster.cs")
        js = cs_method(src, "private static string Js(").replace("private static", "static")
        jn = cs_method(src, "private static string Jn(").replace("private static", "static")
        texts = ['plain', 'con "comillas"', 'barra \\ invertida', 'acentos áéíóú ñ ·', 'C:\\Users\\x\\Documents', '', 'fin\\']
        nums = [0.0, 1.5, -2.25, 25000.0, 1e9, 0.004, -0.005, 12345.678]
        lit = lambda s: '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
        code = """using System; using System.Text; using System.Globalization; class T { %s %s
  static void Main() { System.Threading.Thread.CurrentThread.CurrentCulture = new CultureInfo("es-AR"); Console.OutputEncoding = new UTF8Encoding(false);
    string[] a = { %s }; foreach (string x in a) Console.WriteLine(Js(x));
    Console.WriteLine(Js(null)); Console.WriteLine(Js("tab\\tnl\\ncr\\r"));
    double[] d = { %s }; foreach (double x in d) Console.WriteLine(Jn(x));
    Console.WriteLine(Jn(double.NaN)); Console.WriteLine(Jn(double.PositiveInfinity)); } }""" % (
            js, jn, ", ".join(lit(t) for t in texts), ", ".join(repr(x) for x in nums))
        out = mono_run(code).rstrip("\n").split("\n")
        self.assertEqual([json.loads(l) for l in out[:len(texts)]], texts)
        self.assertIsNone(json.loads(out[len(texts)]))
        self.assertEqual(json.loads(out[len(texts) + 1]), "tab nl cr ")
        got = [json.loads(l) for l in out[len(texts) + 2:len(texts) + 2 + len(nums)]]
        for g, x in zip(got, nums): self.assertAlmostEqual(g, x, delta=0.005 + 1e-9)
        self.assertEqual(out[-2:], ["null", "null"])


if __name__ == "__main__":
    unittest.main()
