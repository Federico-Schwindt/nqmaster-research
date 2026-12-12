"""Funciones puras de NQMaster.cs compiladas con mcs y corridas con mono, contra una referencia independiente (frente 5F, 2026-11-04).
- UsEtFromUtc (control de reloj): la regla fija de horario de verano de EE.UU. contra la base de zonas horarias (America/New_York),
  cada 15 minutos 2010-2035: mismos cambios de offset.
- EdgeParse / KeyDate (monitor de borde): archivos validos, fecha 0, campos ilegibles, fechas imposibles, NaN y negativos."""
import datetime as dt, unittest
from zoneinfo import ZoneInfo
from tests._util import HAS_MONO, read, cs_method, mono_run


@unittest.skipUnless(HAS_MONO, "sin mono / mcs")
class CsMono(unittest.TestCase):
    def test_us_dst_rule(self):
        fn = cs_method(read("NQMaster.cs"), "private static DateTime UsEtFromUtc(").replace("private static", "static")
        code = """using System; class T { %s
  static void Main() { DateTime t = new DateTime(2010, 1, 1, 0, 0, 0, DateTimeKind.Utc), end = new DateTime(2036, 1, 1, 0, 0, 0, DateTimeKind.Utc); double prev = 99;
    for (; t < end; t = t.AddMinutes(15)) { double off = (UsEtFromUtc(t) - t).TotalHours; if (off != prev) { Console.WriteLine(t.ToString("yyyy-MM-dd HH:mm") + " " + off); prev = off; } } } }""" % fn
        got = mono_run(code).split("\n")
        ny, t, prev, ref = ZoneInfo("America/New_York"), dt.datetime(2010, 1, 1, tzinfo=dt.timezone.utc), None, []
        while t < dt.datetime(2036, 1, 1, tzinfo=dt.timezone.utc):
            off = t.astimezone(ny).utcoffset().total_seconds() / 3600
            if off != prev: ref.append("%s %s" % (t.strftime("%Y-%m-%d %H:%M"), int(off))); prev = off
            t += dt.timedelta(minutes=15)
        got = [g.strip() for g in got if g.strip()]
        self.assertEqual(len(ref), 1 + 2 * 26)          # the initial offset + 52 changes
        self.assertEqual(got, ref)

    def test_edge_parse(self):
        src = read("NQMaster.cs")
        fn = cs_method(src, "private static bool EdgeParse(").replace("private static", "static")
        kd = cs_method(src, "private static DateTime KeyDate(").replace("private static", "static")
        cases = [("Ultra;20261028;3.5;20;0;0;;0;2026-10-05;0.0899;26.93", True), ("Ultra;0;0;0;0;0;;0;2026-10-05", True),
                 ("Ultra;20261028;x;20;0;0;;0;2026-10-05", False), ("Ultra;20261328;3.5;20;0;0;;0;2026-10-05", False),
                 ("Ultra;20260231;3.5;20;0;0;;0;2026-10-05", False), ("Ultra;19991231;3.5;20;0;0;;0;2026-10-05", False),
                 ("Ultra;20261028;NaN;20;0;0;;0;2026-10-05", False), ("Ultra;20261028;-1;20;0;0;;0;2026-10-05", False),
                 ("Ultra;20261028;3.5;-2;0;0;;0;2026-10-05", False), ("Ultra;20261028;3.5;20;0;-1;;0;2026-10-05", False), ("Ultra;20261028;3.5", False),
                 ("Ultra;20261028;3.5;20;1;250;REV06 MOM13;1;2026-10-05;0.0899;26.93", True)]
        code = """using System; using System.Collections.Generic; using System.Globalization; class T { %s %s
  static void Main() { string[] c = { %s };
    foreach (string x in c) { int d, days, fb; double sv; bool al, wn; List<string> off;
      bool ok = EdgeParse(x.Split(';'), out d, out sv, out days, out al, out fb, out wn, out off);
      Console.WriteLine(ok + "|" + (ok ? d + "|" + days + "|" + al + "|" + fb + "|" + string.Join(",", off.ToArray()) : "")); }
    Console.WriteLine(KeyDate(20261028).ToString("yyyy-MM-dd")); } }""" % (fn, kd, ", ".join('"%s"' % c for c, _ in cases))
        out = [l.strip() for l in mono_run(code).split("\n") if l.strip()]
        self.assertEqual([o.split("|")[0] == "True" for o in out[:-1]], [e for _, e in cases])
        self.assertEqual(out[-2], "True|20261028|20|True|250|REV06,MOM13")
        self.assertEqual(out[-1], "2026-10-28")

    def test_declared_lucid_consistency(self):
        """El cuerpo real de ApplyPreset(): un preset pisa lo cargado a mano; la consistencia declarada de la cuenta Lucid no."""
        src = read("NQMaster.cs")
        enums = "\n".join(l.strip() for l in src.split("\n") if l.strip().startswith(("public enum NQMasterPropMode", "public enum NQMasterPropPreset")))
        self.assertEqual(enums.count("public enum"), 2)
        code = """using System;
%s
class T {
  string payoutHint = ""; bool presetQuiet = true;
  public NQMasterPropPreset PropPreset; public NQMasterPropMode PropMode;
  public bool EvalMode, AdaptiveSize, FundedHighFull, NewsBlackout;
  public double EvalCushionFull, EvalDailyStop, FundedCushionSafe, FundedCushionFull, DailyLossLimit, FundedStepUpCushion, FundedLadderStep, DailyLossPerContract, LucidConsistencyPct;
  public string HedgeGroup = "";
  public double StartBalance, PropTrailingDD, ConsistencyPct, EvalTarget, EvalProfitStop, EvalRiskCapCushion, RiskCapPerContract, FundedRiskCapCushion, FundedPayoutAt, FundedProfitStop;
  public int MaxOpenContracts, EvalHighWrMultiplier, Contracts = 1, FundedStepUpContracts = 2, FundedLadderMax = 4, Mom1030Multiplier = 4;
  void PresetPrint(string m) { if (!presetQuiet) Console.WriteLine(m); }
  string PayoutGeneric() { return "generic"; }
  int HwQty(int m) { return m; }
  %s
  %s
  static void Run(NQMasterPropPreset p, NQMasterPropMode m, double declared, double cons, double stop) {
    T t = new T(); t.PropPreset = p; t.PropMode = m; t.LucidConsistencyPct = declared; t.ConsistencyPct = cons; t.EvalProfitStop = stop;
    t.ApplyPreset(); t.ApplyPreset();
    Console.WriteLine(p + " " + m + " " + declared + " -> " + t.ConsistencyPct.ToString(System.Globalization.CultureInfo.InvariantCulture) + " " + t.EvalProfitStop.ToString(System.Globalization.CultureInfo.InvariantCulture) + " " + t.EvalTarget);
  }
  static void Main() {
    NQMasterPropMode E = NQMasterPropMode.Eval, F = NQMasterPropMode.Funded;
    Run(NQMasterPropPreset.Lucid25K, E, 0, 50, 560); Run(NQMasterPropPreset.Lucid25K, E, 50, 0, 0); Run(NQMasterPropPreset.Lucid25K, E, 40, 0, 0);
    Run(NQMasterPropPreset.Lucid50K, E, 0, 40, 1000); Run(NQMasterPropPreset.Lucid50K, E, 40, 0, 0); Run(NQMasterPropPreset.Lucid50K, E, 50, 0, 0);
    Run(NQMasterPropPreset.Lucid150K, E, 0, 40, 3000); Run(NQMasterPropPreset.Lucid150K, E, 40, 0, 0); Run(NQMasterPropPreset.Lucid150K, E, 50, 0, 0);
    Run(NQMasterPropPreset.Mffu50K, E, 40, 0, 0); Run(NQMasterPropPreset.LucidPro25K, E, 40, 0, 0); Run(NQMasterPropPreset.FundedNext25K, E, 40, 0, 0);
    Run(NQMasterPropPreset.Manual, E, 40, 35, 777); Run(NQMasterPropPreset.Lucid150K, F, 40, 0, 123); Run(NQMasterPropPreset.Lucid150K, NQMasterPropMode.Off, 40, 35, 777);
  }
}""" % (enums, cs_method(src, "private bool LucidFlexPreset()"), cs_method(src, "private void ApplyPreset()"))
        got = [l.strip() for l in mono_run(code).split("\n") if l.strip()]
        self.assertEqual(got, [
            "Lucid25K Eval 0 -> 40 450 1250",           # sin declarar: el preset pisa el 50 / 560 cargado a mano
            "Lucid25K Eval 50 -> 50 562.5 1250",        # adicional de 50 % declarado: el corte medido en el experimento 18 (562,5)
            "Lucid25K Eval 40 -> 40 450 1250",          # declarar lo que el preset ya trae no cambia nada
            "Lucid50K Eval 0 -> 50 1350 3000",
            "Lucid50K Eval 40 -> 40 1080 3000",         # la cuenta que Lucid vende por defecto
            "Lucid50K Eval 50 -> 50 1350 3000",
            "Lucid150K Eval 0 -> 50 4050 9000",
            "Lucid150K Eval 40 -> 40 3240 9000",
            "Lucid150K Eval 50 -> 50 4050 9000",
            "Mffu50K Eval 40 -> 30 800 3000",           # no es una Lucid Flex: no se toca
            "LucidPro25K Eval 40 -> 0 0 1250",
            "FundedNext25K Eval 40 -> 0 0 1500",
            "Manual Eval 40 -> 35 777 0",               # Manual: nada se pisa
            "Lucid150K Funded 40 -> 40 123 0",          # en la fondeada no hay corte de eval que mover
            "Lucid150K Off 40 -> 35 777 0"])
        # el aviso al salir en vivo existe y se calla declarando la cuenta
        self.assertIn('LucidConsistencyPct <= 0 && (PropPreset == NQMasterPropPreset.Lucid50K || PropPreset == NQMasterPropPreset.Lucid150K))', src)
        self.assertIn('Warn("nqm_cons"', src)
        self.assertIn("LucidConsistencyPct = 0;", src)


if __name__ == "__main__":
    unittest.main()
