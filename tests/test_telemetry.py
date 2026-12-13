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
        # una operación que entró antes de pasar a tiempo real es virtual: hasta que el paso a tiempo real lo decida, todo lo es
        self.assertIn("private bool teleVirt = true;", reg)
        live = src[src.index("else if (State == State.Realtime)"):src.index("else if (State == State.Terminated)")]
        self.assertLess(live.index("teleVirt ="), live.index('Tele("start"'))

    def test_review_fixes_of_2026_12_12_c(self):
        src = read("NQMaster.cs"); reg = region(src)
        state, trade = cs_method(reg, "private void TeleState("), cs_method(reg, "private void TeleTrade(")
        hw, flat, virt = cs_method(reg, "private int TeleHwQty("), cs_method(reg, "private void TeleFlat("), cs_method(reg, "private bool TeleVirtual(")
        entry = cs_method(reg, "private void TeleEntry(")
        # (1) con WaitUntilFlat la estrategia sigue virtual hasta quedar plana una vez en tiempo real: lo que entra antes de eso es virtual.
        # Desde la revisión r3 no se comparan relojes: cada entrada en tiempo real guarda la fase en la que se llenó (la lógica se ejecuta en TelemetryMono)
        self.assertIn('TeleVirtual(t.Entry) ? "true" : "false"', trade)
        live = src[src.index("else if (State == State.Realtime)"):src.index("else if (State == State.Terminated)")]
        self.assertIn('bool waitFlat = StartBehavior.ToString().StartsWith("WaitUntilFlat");', live)        # las dos variantes de "esperar a quedar plana"
        self.assertIn("teleVirt = waitFlat && Position.MarketPosition != MarketPosition.Flat;", live)
        self.assertLess(live.index("teleVirt ="), live.index('Tele("start"'))
        self.assertIn('if (!waitFlat)\n\t\t\t\t\tWarn("nqm_startbeh"', live)                                   # otro Start behavior: aviso, la marca de virtual no vale
        for body in (flat, entry):
            self.assertTrue(body.lstrip().split("{", 1)[1].lstrip().startswith("if (!PanelTelemetry || State != State.Realtime"))
        self.assertIn("catch { }", entry)
        pos_upd = cs_method(src, "protected override void OnPositionUpdate(")
        self.assertIn("TeleFlat(marketPosition);", pos_upd)
        exe = cs_method(src, "protected override void OnExecutionUpdate(")
        self.assertLess(exe.index("TeleEntry(execution);"), exe.index("bool first = !m.InTrade;"))            # antes de cualquier return de la rama de entrada
        self.assertEqual(len(re.findall(r"\bteleVirt = ", src)), 3)                                           # declaración, paso a tiempo real y primer plano: nada más la cambia
        self.assertIn('\\"hist\\":{4}", Js(m.Sig), m.Dir, quantity, Jn(m.EntryPx), teleVirt ? "true" : "false"', src)      # la entrada lo dice
        for old in ("teleLiveAt", "teleRealFrom", "teleExitAt"): self.assertNotIn(old, src)                   # la versión que comparaba relojes
        # revisión r4: la fase virtual termina también si la posición cruza el plano en una sola ejecución (NinjaTrader: "reaches or crosses")
        self.assertIn("teleStartMp = Position.MarketPosition;", live)
        self.assertLess(live.index("teleVirt ="), live.index("teleStartMp ="))
        self.assertLess(live.index("teleStartMp ="), live.index('Tele("start"'))
        self.assertEqual(len(re.findall(r"\bteleStartMp = ", src)), 2)                                       # declaración y paso a tiempo real: nada más la cambia
        self.assertIn("if (mp != teleStartMp) teleVirt = false;", flat)
        # y también se recuerda la fase de las ejecuciones de salida: un sobrellenado abre posición y esa salida es la entrada de su operación
        self.assertEqual(exe.count("TeleEntry(execution);"), 2)
        before_exit = exe[:exe.index("Mod exitMod = BySig(")].rstrip().split("\n")[-1].strip()
        self.assertTrue(before_exit.startswith("TeleEntry(execution);"), before_exit)
        # (2) el tamaño de los módulos de winrate alto sale de la misma cuenta que usa la entrada: 0 si el módulo está apagado, normal sin refuerzo
        self.assertIn('q10 = TeleHwQty("MOM1030", Mom1030Multiplier, q); q9 = TeleHwQty("CPI09", Cpi09Multiplier, q);', state)
        self.assertIn("if (m == null || !m.On) return 0;", hw); self.assertIn("return noBoost || h <= q ? q : h;", hw)
        ent = src[src.index('if (!noBoost && m.Sig == "CPI09"'):src.index("if (m.DoubleDist > 0 && !noBoost")]
        self.assertIn("HwQty(Cpi09Multiplier) > Qty()", ent); self.assertIn("HwQty(Mom1030Multiplier) > Qty()", ent)    # la regla que el panel replica
        # los ayudantes nuevos solo leen: ni órdenes ni archivos
        for body in (hw, flat, virt, entry):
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

    def test_virtual_mark_on_timelines(self):
        """TeleFlat / TeleEntry / TeleVirtual reales (texto de NQMaster.cs) sobre líneas de tiempo: la marca no depende de ningún reloj."""
        reg = region(read("NQMaster.cs"))
        parts = [cs_method(reg, h) for h in ("private void TeleFlat(", "private void TeleEntry(", "private static string TeleKey(", "private bool TeleVirtual(")]
        code = """using System; using System.Collections.Generic; using System.Globalization;
enum State { Historical, Realtime }
enum MarketPosition { Flat, Long, Short }
class Execution { public string Name; public DateTime Time; public Execution(string n, string t) { Name = n; Time = DateTime.Parse("2026-12-09 " + t, CultureInfo.InvariantCulture); } }
class T {
  bool PanelTelemetry = true; State State = State.Realtime; bool teleVirt = true; MarketPosition teleStartMp = MarketPosition.Flat;
  readonly Dictionary<string, bool> teleEntryHist = new Dictionary<string, bool>();
  %s
  void GoLive(bool waitFlat, bool flatNow) { GoLive(waitFlat, flatNow ? MarketPosition.Flat : MarketPosition.Long); }
  void GoLive(bool waitFlat, MarketPosition mp) { teleVirt = waitFlat && mp != MarketPosition.Flat; teleStartMp = mp; }
  string Fill(Execution e) { TeleEntry(e); return teleVirt ? "v" : "r"; }
  string Trade(Execution e) { return TeleVirtual(e) ? "v" : "r"; }
  static void Main() {
    // 0. posición del historial abierta al activar: virtual; después del primer plano, lo que entra es real
    T a = new T(); a.GoLive(true, false);
    Execution h = new Execution("VW13", "09:10:00");                       // entró en el historial: nunca pasó por TeleEntry en tiempo real
    Execution v = new Execution("MOM11", "09:50:00"); string fv = a.Fill(v);   // entra mientras sigue virtual
    a.TeleFlat(MarketPosition.Long); a.TeleFlat(MarketPosition.Flat);
    Execution r = new Execution("ORB", "10:30:00"); string fr = a.Fill(r);
    Console.WriteLine("0 " + a.Trade(h) + a.Trade(v) + fv + a.Trade(r) + fr);
    // 1. reloj de la PC adelantado: la entrada real trae una hora ANTERIOR al primer plano según la PC. Antes salía virtual
    T b = new T(); b.GoLive(true, false); b.TeleFlat(MarketPosition.Flat);
    Execution e1 = new Execution("ORB", "10:00:00.350"); Console.WriteLine("1 " + b.Fill(e1) + b.Trade(e1));
    // 2. entrada y salida virtuales con el mismo sello de barra, posterior al reloj de la PC. Antes salía real
    T c = new T(); c.GoLive(true, false);
    Execution e2 = new Execution("MOM11", "10:11:00"); string f2 = c.Fill(e2); c.TeleFlat(MarketPosition.Flat);
    Console.WriteLine("2 " + f2 + c.Trade(e2));
    // 3. activada plana (o con otro Start behavior): todo lo que entra en tiempo real es real; lo del historial sigue virtual
    T d = new T(); d.GoLive(true, true); Execution e3 = new Execution("LON", "03:10:00"); Console.WriteLine("3 " + d.Fill(e3) + d.Trade(e3) + d.Trade(new Execution("LON", "02:00:00")));
    T d2 = new T(); d2.GoLive(false, false); Execution e4 = new Execution("LON", "03:10:00"); Console.WriteLine("3b " + d2.Fill(e4) + d2.Trade(e4) + d2.Trade(new Execution("VW13", "02:00:00")));
    // 4. dos entradas del mismo módulo, una en cada fase: cada operación lee la suya aunque se cierren en otro orden
    T f = new T(); f.GoLive(true, false);
    Execution x1 = new Execution("VOLB", "09:45:00"); f.Fill(x1); f.TeleFlat(MarketPosition.Flat);
    Execution x2 = new Execution("VOLB", "10:20:00"); f.Fill(x2);
    Console.WriteLine("4 " + f.Trade(x2) + f.Trade(x1));
    // 5. llenado parcial: cada parte es una ejecución con su registro. Una operación del historial del mismo módulo, procesada después
    //    de una entrada real suya, sigue siendo virtual (no hereda la marca de la señal)
    T g = new T(); g.GoLive(true, true); Execution p1 = new Execution("ICT", "10:00:00"), p2 = new Execution("ICT", "10:00:01"); g.Fill(p1); g.Fill(p2);
    Console.WriteLine("5 " + g.Trade(p1) + g.Trade(p2) + g.Trade(new Execution("ICT", "08:00:00")));
    // 6. en el historial o con la telemetría apagada no guarda nada
    T k = new T(); k.State = State.Historical; k.TeleEntry(new Execution("ORB", "09:31:00")); k.TeleFlat(MarketPosition.Flat);
    Console.WriteLine("6 " + k.teleEntryHist.Count + (k.teleVirt ? "v" : "r"));
    T n = new T(); n.TeleEntry(null); Console.WriteLine("7 " + n.teleEntryHist.Count);
    // 8. revisión r4: una salida sobrellenada da vuelta la posición en una sola ejecución y NinjaTrader nunca informa Flat ("reaches or crosses
    //    a flat state"). Esa salida se llenó virtual (su operación es virtual); lo que entra después es real. Antes seguía todo virtual
    T q = new T(); q.GoLive(true, false); Execution y1 = new Execution("CRT11", "11:00:00"); string g1 = q.Fill(y1); q.TeleFlat(MarketPosition.Long);
    Execution y2 = new Execution("Stop loss", "11:05:00"); string g2 = q.Fill(y2); q.TeleFlat(MarketPosition.Short);
    Execution y3 = new Execution("ORB", "11:30:00"); string g3 = q.Fill(y3);
    Console.WriteLine("8 " + g1 + g2 + g3 + q.Trade(y2) + q.Trade(y3));
    T s2 = new T(); s2.GoLive(true, MarketPosition.Short); s2.TeleFlat(MarketPosition.Short); string s2a = s2.teleVirt ? "v" : "r"; s2.TeleFlat(MarketPosition.Long);
    Console.WriteLine("8b " + s2a + (s2.teleVirt ? "v" : "r"));
    // 9. en tiempo real, una salida sobrellenada es la entrada de la operación que abre: esa operación es real (antes salía virtual y el panel no la contaba)
    T w = new T(); w.GoLive(true, true); Execution o1 = new Execution("Profit target", "12:00:00"); string fo = w.Fill(o1); Console.WriteLine("9 " + fo + w.Trade(o1));
    // 10. revisión r5: una ejecución posterior con el mismo nombre y la misma hora (otra parte de la misma orden, ya en tiempo real) no pasa a real
    //     una operación virtual: la primera ejecución de la clave decide
    T z = new T(); z.GoLive(true, false); Execution z1 = new Execution("Stop loss", "11:05:00"); z.Fill(z1); string za = z.Trade(z1);
    z.TeleFlat(MarketPosition.Flat); z.Fill(new Execution("Stop loss", "11:05:00")); Console.WriteLine("10 " + za + z.Trade(z1));
  } }""" % "\n  ".join(parts)
        out = mono_run(code).split()
        self.assertEqual(out, ["0", "vvvrr", "1", "rr", "2", "vv", "3", "rrv", "3b", "rrv", "4", "rv", "5", "rrv", "6", "0v", "7", "0",
                               "8", "vvrvr", "8b", "vr", "9", "rr", "10", "vv"])


if __name__ == "__main__":
    unittest.main()
