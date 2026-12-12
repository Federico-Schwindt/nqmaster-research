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
