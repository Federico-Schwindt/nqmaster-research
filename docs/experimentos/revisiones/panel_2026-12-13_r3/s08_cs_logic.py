# ARCHIVADO (revisión r3, 2026-12-13). Corre contra una foto del commit revisado, no contra el árbol de trabajo:
#   mkdir snap && git archive b0e1f9d | tar -x -C snap     (en esta carpeta)
# Las funciones que prueba s08 (TeleFlat / TeleVirtual por reloj) se reemplazaron el 13-dic; su sucesor es
# tests/test_telemetry.py::TelemetryMono.test_virtual_mark_on_timelines.
"""Runs the REAL TeleFlat / TeleVirtual text of the commit (extracted from snap/NQMaster.cs) under mono with a stub of the few members they touch,
and feeds them timelines. The NinjaTrader inputs (which time stamp an execution carries, which orders are virtual) are assumptions, stated per case."""
import sys, os, subprocess, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "snap"))
from tests._util import cs_method
src = open(os.path.join(os.path.dirname(__file__), "snap", "NQMaster.cs"), encoding="utf-8-sig").read()
flat, virt = cs_method(src, "private void TeleFlat("), cs_method(src, "private bool TeleVirtual(")
code = r"""
using System;
enum State { Historical, Realtime }
enum MarketPosition { Flat, Long, Short }
class T {
  bool PanelTelemetry = true; State State = State.Realtime; DateTime clock;
  DateTime teleLiveAt = DateTime.MinValue, teleRealFrom = DateTime.MaxValue, teleExitAt = DateTime.MinValue;
  DateTime NowClock() { return clock; }
  %s
  %s
  static DateTime D(string s) { return DateTime.Parse("2026-12-09 " + s); }
  // go-live as the commit does it, for WaitUntilFlat with / without a position
  void GoLive(string t, bool waitUntilFlat, bool flatNow) { clock = D(t); teleLiveAt = NowClock(); teleRealFrom = !waitUntilFlat || flatNow ? teleLiveAt : DateTime.MaxValue; }
  void Exit(string pcClock, string execTime) { clock = D(pcClock); DateTime time = D(execTime); if (time > teleExitAt) teleExitAt = time; TeleFlat(MarketPosition.Flat); }
  string Fill() { return teleRealFrom == DateTime.MaxValue ? "hist:true" : "hist:false"; }
  string Trade(string entry) { return TeleVirtual(D(entry)) ? "hist:true" : "hist:false"; }
  static void Main() {
    T a = new T(); a.GoLive("09:40:00", true, false);
    Console.WriteLine("0 control: entrada virtual 09:50, cierre virtual 10:10, entrada real 10:30 -> virtual " + a.Trade("09:50:00") + " (fill " + a.Fill() + ")");
    a.Exit("10:10:00", "10:10:00"); Console.WriteLine("0 control: ...                                                            -> real    " + a.Trade("10:30:00") + " (fill " + a.Fill() + ")");

    T b = new T(); b.GoLive("09:40:00", true, false);
    // the virtual position is closed by a market exit at the 10:00:00 bar close; another module enters at that same bar close with a LIVE market order.
    // PC clock 2 s ahead of the broker/exchange clock that stamps the real execution.
    b.Exit("10:00:02.100", "10:00:02.100");
    Console.WriteLine("1 reloj de la PC 2 s adelantado: entrada REAL sellada 10:00:00.350 por el broker, primer plano a las 10:00:02.100 de la PC -> fill " + b.Fill() + ", trade " + b.Trade("10:00:00.350") + "   <-- real marcada virtual, y fill/trade se contradicen");

    T c = new T(); c.GoLive("09:40:00", true, false);
    // VOLB stop entry placed at 09:30 in history is still working when the virtual position closes at 10:10; it fills at 11:00.
    // The help guide: "places all trades virtually until the Strategy Position reaches or crosses a flat state. From this point on ... all future ORDERS live".
    c.Exit("10:10:00", "10:10:00");
    Console.WriteLine("2 orden de entrada puesta ANTES del primer plano y llenada después (11:00): fill " + c.Fill() + ", trade " + c.Trade("11:00:00") + "   <-- si NinjaTrader la deja virtual, el panel la cuenta como real");

    T d = new T(); d.GoLive("09:40:00", true, false);
    // executions stamped with the bar time (10:11:00) while the PC clock says 10:10:20; virtual entry and exit in the same bar
    d.Exit("10:10:20", "10:11:00");
    Console.WriteLine("3 entrada y salida virtuales con el mismo sello (10:11:00, barra): trade " + d.Trade("10:11:00") + "   <-- virtual contada como real");

    T e = new T(); e.GoLive("09:40:00", false, false);      // ImmediatelySubmit / ...SynchronizeAccount: the historical position is live from the start
    Console.WriteLine("4 ImmediatelySubmitSynchronizeAccount: posición del historial (entrada 09:10) que NinjaTrader abre en la cuenta al arrancar: trade " + e.Trade("09:10:00") + "   <-- real (la cuenta la tuvo) marcada 'no llegó a la cuenta'");
  }
}
""" % (flat, virt)
with tempfile.TemporaryDirectory() as td:
    cs, exe = os.path.join(td, "t.cs"), os.path.join(td, "t.exe")
    open(cs, "w", encoding="utf-8").write(code)
    r = subprocess.run(["mcs", "-langversion:5", "-out:" + exe, cs], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit(1)
    print(subprocess.run(["mono", exe], capture_output=True, text=True).stdout)
