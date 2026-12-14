"""C#: TeleFlat / TeleEntry / TeleKey / TeleVirtual tal como están en NQMaster.cs (texto extraído), compilados con mcs y corridos con mono.
Orden de eventos como en NinjaTrader: OnExecutionUpdate (TeleEntry) y después OnPositionUpdate (TeleFlat)."""
import os, sys
WT = os.environ.get("R5_WT", "/tmp/claude-0/s/213661026531/scratchpad/rev5/wt")
sys.path.insert(0, WT); os.chdir(WT)
from tests._util import read, cs_method, mono_run
from tests.test_telemetry import region
reg = region(read("NQMaster.cs"))
heads = ["private void TeleFlat(", "private void TeleEntry(", "private static string TeleKey(", "private bool TeleVirtual("]
parts = [cs_method(reg, h) for h in heads if h in reg]
code = """using System; using System.Collections.Generic; using System.Globalization;
enum State { Historical, Realtime }
enum MarketPosition { Flat, Long, Short }
class Execution { public string Name; public DateTime Time; public Execution(string n, string t) { Name = n; Time = DateTime.Parse("2026-12-09 " + t, CultureInfo.InvariantCulture); } }
class T {
  bool PanelTelemetry = true; State State = State.Realtime; bool teleVirt = true; MarketPosition teleStartMp = MarketPosition.Flat;
  readonly Dictionary<string, bool> teleEntryHist = new Dictionary<string, bool>();
  %s
  void GoLive(bool waitFlat, MarketPosition mp) { teleVirt = waitFlat && mp != MarketPosition.Flat; teleStartMp = mp; }
  // una ejecución: OnExecutionUpdate (TeleEntry en la rama de entrada y, desde la r4, también en la de salida) y después OnPositionUpdate
  void Exec(Execution e, MarketPosition after) { TeleEntry(e); TeleFlat(after); }
  string Mark(Execution e) { return TeleVirtual(e) ? "virtual" : "real"; }
  static void Main() {
    // C1: largo 1 virtual del historial; una salida sobrellenada de 2 cruza el plano en UNA ejecución -> corto 1. La operación corta tiene esa salida como entrada
    T a = new T(); a.GoLive(true, MarketPosition.Long);
    Execution x = new Execution("Stop loss", "11:05:00"); a.Exec(x, MarketPosition.Short);
    Console.WriteLine("C1 cruce en una ejecucion: operacion corta = " + a.Mark(x));
    // C2: la misma orden, informada como dos ejecuciones parciales en el mismo instante (1 cierra el largo, 1 abre el corto)
    T b = new T(); b.GoLive(true, MarketPosition.Long);
    Execution x1 = new Execution("Stop loss", "11:05:00"), x2 = new Execution("Stop loss", "11:05:00.000");
    b.Exec(x1, MarketPosition.Flat); b.Exec(x2, MarketPosition.Short);
    Console.WriteLine("C2 cruce en dos parciales (misma hora): operacion corta = " + b.Mark(x2) + " | clave compartida: " + (b.teleEntryHist.Count == 1));
    T c = new T(); c.GoLive(true, MarketPosition.Long);
    Execution y1 = new Execution("Stop loss", "11:05:00.100"), y2 = new Execution("Stop loss", "11:05:00.250");
    c.Exec(y1, MarketPosition.Flat); c.Exec(y2, MarketPosition.Short);
    Console.WriteLine("C2b cruce en dos parciales (horas distintas): operacion corta = " + c.Mark(y2));
    // C3: pisada de clave. La salida que cruza (virtual, entrada de una operacion) y despues otra ejecucion de igual nombre y hora ya en fase real
    T d = new T(); d.GoLive(true, MarketPosition.Long);
    Execution z1 = new Execution("Stop loss", "11:05:00"); d.Exec(z1, MarketPosition.Short);
    string before = d.Mark(z1);
    Execution z2 = new Execution("Stop loss", "11:05:00"); d.Exec(z2, MarketPosition.Short);
    Console.WriteLine("C3 la operacion de z1: antes de z2 = " + before + ", despues de z2 (mismo nombre y hora) = " + d.Mark(z1));
    // C4: Immediately submit con posicion del historial: nada cambia con la r4 (sigue real desde el arranque)
    T f = new T(); f.GoLive(false, MarketPosition.Long); Execution w = new Execution("ORB60", "12:00:00"); f.Exec(w, MarketPosition.Long);
    Console.WriteLine("C4 Immediately submit: entrada en tiempo real = " + f.Mark(w));
    // C5: Wait until flat, arranca largo; la posicion crece por una entrada virtual y despues baja sin llegar a plano: sigue virtual
    T g = new T(); g.GoLive(true, MarketPosition.Long);
    Execution v1 = new Execution("VOLB", "10:00:00"); g.Exec(v1, MarketPosition.Long);
    Execution v2 = new Execution("Profit target", "10:10:00"); g.Exec(v2, MarketPosition.Long);
    Execution v3 = new Execution("ORB60", "10:20:00"); g.Exec(v3, MarketPosition.Long);
    Console.WriteLine("C5 crece y achica del mismo lado: " + g.Mark(v1) + " " + g.Mark(v3));
  } }""" % "\n  ".join(parts)
print(mono_run(code))
