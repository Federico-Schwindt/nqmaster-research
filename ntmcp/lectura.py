"""Lecturas de solo lectura de la carpeta de NinjaTrader 8 y del repo, para el servidor MCP (`ntmcp/server.py`).

Nada de este módulo escribe archivos, abre conexiones de red, lanza procesos ni toca órdenes o parámetros:
lo fija `tests/test_ntmcp.py`. Solo usa la biblioteca estándar.
"""
from __future__ import annotations

import json
import os
import re
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REFERENCE = REPO / "nqpanel" / "data" / "reference.json"
TELE_DIR = "nqmaster_telemetry"
PAUSE_FILE = "pause_trading.txt"
TELE_NAME_RE = re.compile(r"^(?P<acct>.+)_(?P<day>\d{8})\.jsonl$")
EXPORT_RE = re.compile(r"^export_[A-Za-z0-9 _.\-]+\.csv$")
MAX_LINES = 2_000_000
TEXT_DIRS = ("Conocimiento", "docs", "binance/research")
TEXT_FILES = ("RUNBOOK_OPERACION.md", "CLAUDE.md")

# Especificaciones CME (tick, dólares por punto, comisión ida y vuelta aproximada en dólares).
# Micros con la comisión de la investigación ($1,90); minis con una comisión típica de firma prop (aproximada).
SPECS = {
    "MNQ": (0.25, 2.0, 1.90), "NQ": (0.25, 20.0, 4.00),
    "MES": (0.25, 5.0, 1.90), "ES": (0.25, 50.0, 4.00),
    "MYM": (1.0, 0.5, 1.90), "YM": (1.0, 5.0, 4.00),
    "M2K": (0.1, 5.0, 1.90), "RTY": (0.1, 50.0, 4.00),
    "MGC": (0.1, 10.0, 1.90), "GC": (0.1, 100.0, 4.00),
    "MCL": (0.01, 100.0, 1.90), "CL": (0.01, 1000.0, 4.00),
    "SIL": (0.005, 1000.0, 1.90), "SI": (0.005, 5000.0, 4.00),
    "M6E": (0.0001, 12500.0, 1.90), "6E": (0.00005, 125000.0, 4.00),
    "MBT": (5.0, 0.1, 3.00), "MET": (0.5, 0.1, 3.00),
}


def nt_dir() -> Path:
    """La misma carpeta que usa el panel: NQPANEL_NT_DIR, la que anotó el instalador, o Documentos\\NinjaTrader 8."""
    try:
        from nqpanel.config import nt_dir as _panel_nt_dir
        return _panel_nt_dir()
    except Exception:                                   # el panel no está instalado: misma búsqueda, sin su archivo de config
        v = os.environ.get("NQPANEL_NT_DIR")
        if v:
            return Path(v)
        home = Path.home()
        for cand in (home / "Documents" / "NinjaTrader 8", home / "OneDrive" / "Documents" / "NinjaTrader 8",
                     home / "OneDrive" / "Documentos" / "NinjaTrader 8", home / "Documentos" / "NinjaTrader 8"):
            if cand.is_dir():
                return cand
        return home / "Documents" / "NinjaTrader 8"


def _read_text(p: Path, limit: int = 400) -> str:
    try:
        return p.read_text(encoding="utf-8-sig", errors="replace").strip()[:limit]
    except OSError:
        return ""


def _tele_files(nt: Path, days: int | None = None) -> list[tuple[str, str, Path]]:
    d = nt / TELE_DIR
    if not d.is_dir():
        return []
    cutoff = None
    if days is not None:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y%m%d")
    out = []
    for p in sorted(d.glob("*.jsonl")):
        m = TELE_NAME_RE.match(p.name)
        if not m:
            continue
        if cutoff and m["day"] < cutoff:
            continue
        out.append((m["acct"], m["day"], p))
    return out


def _events(p: Path):
    try:
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            for i, line in enumerate(f):
                if i >= MAX_LINES:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if isinstance(o, dict) and "ev" in o:
                    yield o
    except OSError:
        return


# ------------------------------------------------------------------ estado y operaciones

def estado(nt: Path | None = None) -> dict:
    """Carpeta de NinjaTrader, pausa manual, y la última foto de estado de cada cuenta según la telemetría."""
    nt = nt or nt_dir()
    out = {"carpeta_ninjatrader": str(nt), "existe": nt.is_dir(), "pausa_manual": False, "cuentas": {}, "archivos_telemetria": 0}
    if not nt.is_dir():
        out["aviso"] = "No encuentro la carpeta de NinjaTrader 8. Definí NQPANEL_NT_DIR con la ruta de Documentos\\NinjaTrader 8."
        return out
    pf = nt / PAUSE_FILE
    if pf.exists():
        out["pausa_manual"] = True
        out["nota_pausa"] = _read_text(pf)
    files = _tele_files(nt, days=10)
    out["archivos_telemetria"] = len(_tele_files(nt))
    now = time.time()
    for acct, _, p in files:
        for o in _events(p):
            if o.get("ev") not in ("state", "start"):
                continue
            a = out["cuentas"].setdefault(acct, {})
            if o["ev"] == "start":
                a["instrumento"] = o.get("instrument")
            else:
                a.update({k: o.get(k) for k in ("eq", "un", "start", "thr", "peak", "mode", "preset", "profile", "pos",
                                                 "paused", "status", "target", "dd", "contracts", "sim")})
                a["foto_utc"] = o.get("t")
    for acct, a in out["cuentas"].items():
        try:
            ts = datetime.strptime(str(a.get("foto_utc")), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
            a["segundos_desde_la_foto"] = int(now - ts)
        except ValueError:
            pass
        if a.get("eq") is not None and a.get("thr") is not None:
            a["colchon_hasta_el_limite"] = round(float(a["eq"]) - float(a["thr"]), 2)
    return out


def operaciones(nt: Path | None = None, cuenta: str | None = None, dias: int = 7, limite: int = 50) -> dict:
    """Operaciones cerradas que NQMaster registró (sin las virtuales del historial), de la más nueva a la más vieja."""
    nt = nt or nt_dir()
    dias = max(1, min(int(dias), 3650))
    limite = max(1, min(int(limite), 500))
    rows = []
    for acct, _, p in _tele_files(nt, days=dias):
        if cuenta and acct != cuenta:
            continue
        for o in _events(p):
            if o.get("ev") != "trade" or o.get("hist") is True:
                continue
            try:
                rows.append({"cuenta": acct, "modulo": str(o["sig"]), "sentido": "largo" if int(o["dir"]) > 0 else "corto",
                             "contratos": int(o["qty"]), "entrada": float(o["in_px"]), "salida": float(o["out_px"]),
                             "pnl_usd": float(o["pnl"]), "comision_usd": float(o.get("comm") or 0.0),
                             "entrada_et": str(o["in_et"]), "salida_et": str(o["out_et"]), "tipo_salida": str(o.get("exit") or "")})
            except (KeyError, TypeError, ValueError):
                continue
    rows.sort(key=lambda r: r["salida_et"], reverse=True)
    total = sum(r["pnl_usd"] for r in rows)
    return {"cantidad": len(rows), "pnl_total_usd": round(total, 2), "operaciones": rows[:limite]}


def _reference() -> dict:
    try:
        return json.loads(REFERENCE.read_text(encoding="utf-8")).get("modules", {})
    except (OSError, ValueError):
        return {}


def resumen_por_modulo(nt: Path | None = None, dias: int = 30) -> dict:
    """Por módulo: lo operado en los últimos días contra la referencia de la investigación (MNQ real 2024-26, por contrato)."""
    trades = _all_trades(nt, dias)
    by = defaultdict(list)
    for r in trades:
        by[r["modulo"]].append(r["pnl_usd"] / max(r["contratos"], 1))
    ref = _reference()
    out = {}
    for mod, pnl in sorted(by.items()):
        wins = [x for x in pnl if x > 0]
        loss = -sum(x for x in pnl if x <= 0)
        real = (ref.get(mod) or {}).get("REAL") or {}
        out[mod] = {"operaciones": len(pnl), "winrate": round(len(wins) / len(pnl), 3), "promedio_usd_por_contrato": round(sum(pnl) / len(pnl), 2),
                    "pf": round(sum(wins) / loss, 2) if loss > 0 else None,
                    "referencia_real_2024_26": {k: real.get(k) for k in ("n", "wr", "avg", "pf", "per_year")} if real else None}
    return {"dias": dias, "unidad": "USD por operación y por contrato", "modulos": out, "muestras_chicas": "Con menos de 30 operaciones la diferencia contra la referencia es ruido.",
            "operaciones_leidas": len(trades)}


def _all_trades(nt: Path | None, dias: int) -> list[dict]:
    nt = nt or nt_dir()
    rows = []
    for acct, _, p in _tele_files(nt, days=max(1, min(int(dias), 3650))):
        for o in _events(p):
            if o.get("ev") != "trade" or o.get("hist") is True:
                continue
            try:
                rows.append({"modulo": str(o["sig"]), "contratos": int(o["qty"]), "pnl_usd": float(o["pnl"])})
            except (KeyError, TypeError, ValueError):
                continue
    return rows


def bitacora(nt: Path | None = None, cuenta: str | None = None, solo_avisos: bool = False, limite: int = 50) -> dict:
    """Últimos eventos de la telemetría (arranques, entradas, salidas, avisos), del más nuevo al más viejo."""
    nt = nt or nt_dir()
    limite = max(1, min(int(limite), 500))
    rows = []
    for acct, _, p in _tele_files(nt, days=7):
        if cuenta and acct != cuenta:
            continue
        for o in _events(p):
            ev = o.get("ev")
            if ev == "state":
                continue
            if solo_avisos and ev != "warn":
                continue
            rows.append({"utc": o.get("t"), "cuenta": acct, "evento": ev,
                         "detalle": str(o.get("msg") or {k: v for k, v in o.items() if k not in ("t", "ev", "acct")})[:300]})
    rows.sort(key=lambda r: str(r["utc"]), reverse=True)
    return {"cantidad": len(rows), "eventos": rows[:limite]}


# ------------------------------------------------------------------ barras exportadas (BarExporterUTC)

def exportaciones(nt: Path | None = None) -> dict:
    """Archivos export_*.csv que dejó el indicador BarExporterUTC en la carpeta de NinjaTrader."""
    nt = nt or nt_dir()
    out = []
    if nt.is_dir():
        for p in sorted(nt.glob("export_*.csv")):
            if not EXPORT_RE.match(p.name):
                continue
            first = last = ""
            n = 0
            try:
                with p.open("r", encoding="utf-8-sig", errors="replace") as f:
                    for line in f:
                        if not line.strip():
                            continue
                        if not first:
                            first = line[:15]
                        last = line[:15]
                        n += 1
            except OSError:
                continue
            out.append({"archivo": p.name, "barras": n, "primera_utc": first, "ultima_utc": last,
                        "megabytes": round(p.stat().st_size / 1e6, 1)})
    return {"carpeta": str(nt), "archivos": out,
            "como_exportar": "Gráfico de 1 minuto del contrato (Merge back adjusted, horario CME ETH, muchos días), agregar el "
                             "indicador BarExporterUTC y esperar a que cargue: deja Documentos\\NinjaTrader 8\\export_<instrumento>_<período>.csv."}


def _root(name: str) -> str | None:
    m = re.match(r"^export_([A-Z0-9]+)", name)
    if not m:
        return None
    s = m.group(1)
    for k in sorted(SPECS, key=len, reverse=True):
        if s.startswith(k):
            return k
    return None


def resumen_barras(archivo: str, nt: Path | None = None) -> dict:
    """Por año: barras, días, rango diario medio y cuánto pesa el costo de una operación contra ese rango.

    Es el primer filtro de un activo nuevo: en la investigación, el euro, el petróleo y la plata fallaron porque el costo
    (1 tick por lado + comisión) era una fracción grande del rango del día. En el Nasdaq ronda 0,4-0,5 % del ATR diario.
    El día se toma en UTC (aproximado: la sesión CME cruza la medianoche UTC en la parte tranquila de la noche).
    """
    nt = nt or nt_dir()
    if not EXPORT_RE.match(archivo or "") or os.path.basename(archivo) != archivo:
        return {"error": "Nombre inválido: tiene que ser un export_*.csv de la carpeta de NinjaTrader, sin rutas."}
    p = nt / archivo
    if not p.is_file():
        return {"error": f"No existe {archivo} en {nt}."}
    days: dict[str, list[float]] = {}
    closes: dict[str, list[float]] = defaultdict(list)
    try:
        with p.open("r", encoding="utf-8-sig", errors="replace") as f:
            for i, line in enumerate(f):
                if i >= MAX_LINES * 3:
                    break
                a = line.strip().split(";")
                if len(a) < 6:
                    continue
                try:
                    hi, lo, c = float(a[2]), float(a[3]), float(a[4])
                except ValueError:
                    continue
                d = a[0][:8]
                r = days.get(d)
                if r is None:
                    days[d] = [hi, lo, 1]
                else:
                    if hi > r[0]:
                        r[0] = hi
                    if lo < r[1]:
                        r[1] = lo
                    r[2] += 1
                if i % 60 == 0:
                    closes[d[:4]].append(c)
    except OSError as e:
        return {"error": str(e)}
    root = _root(archivo)
    spec = SPECS.get(root) if root else None
    years = defaultdict(lambda: {"dias": 0, "barras": 0, "rango_sum": 0.0})
    for d, (hi, lo, n) in days.items():
        if n < 60:                                      # días con muy pocas barras (feriados, bordes): no cuentan para el rango
            continue
        y = years[d[:4]]
        y["dias"] += 1
        y["barras"] += n
        y["rango_sum"] += hi - lo
    rows = {}
    for y, v in sorted(years.items()):
        rng = v["rango_sum"] / v["dias"] if v["dias"] else None
        row = {"dias": v["dias"], "barras": v["barras"], "rango_diario_medio_puntos": round(rng, 4) if rng else None,
               "precio_tipico": round(sorted(closes[y])[len(closes[y]) // 2], 4) if closes[y] else None}
        if spec and rng:
            tick, pv, comm = spec
            cost_pts = 2 * tick + comm / pv
            row["costo_ida_vuelta_puntos"] = round(cost_pts, 4)
            row["costo_sobre_rango_diario_pct"] = round(100 * cost_pts / rng, 3)
            row["rango_diario_medio_usd_por_contrato"] = round(rng * pv, 2)
        rows[y] = row
    return {"archivo": archivo, "raiz": root, "especificacion": {"tick": spec[0], "usd_por_punto": spec[1], "comision_ida_vuelta": spec[2]} if spec else None,
            "por_anio": rows,
            "referencia": "NQ/MNQ: el costo ronda 0,4-0,5 % del rango diario. Arriba de ~1,5 % los módulos de NQMaster no dejaron nada en otros mercados "
                          "(Conocimiento/Descartado/Otros mercados (euro, plata, S&P).md)."}


# ------------------------------------------------------------------ conocimiento del repo

def buscar_conocimiento(texto: str, maximo: int = 30) -> dict:
    """Busca un texto (sin distinguir mayúsculas) en el vault, los docs y los resultados de HELIX: sirve para saber si una idea ya se probó."""
    q = (texto or "").strip().lower()
    if len(q) < 3:
        return {"error": "Pasá al menos 3 caracteres."}
    maximo = max(1, min(int(maximo), 200))
    hits = []
    paths = [REPO / f for f in TEXT_FILES]
    for d in TEXT_DIRS:
        base = REPO / d
        if base.is_dir():
            paths += sorted(base.rglob("*.md"))
    for p in paths:
        try:
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for i, line in enumerate(lines, 1):
            if q in line.lower():
                hits.append({"archivo": str(p.relative_to(REPO)).replace("\\", "/"), "linea": i, "texto": line.strip()[:300]})
                if len(hits) >= maximo:
                    return {"consulta": texto, "resultados": hits, "cortado": True}
    return {"consulta": texto, "resultados": hits, "cortado": False}


# ---------------------------------------------------------------------------- posiciones, plan del día y reglas de las firmas
POS_DIR = "nqmaster_positions"
DAYPLAN = REPO / "nqpanel" / "data" / "dayplan.json"
PROP_RULES = REPO / ".claude" / "skills" / "prop-rules" / "SKILL.md"


def posiciones(nt: Path | None = None) -> dict:
    """Posiciones de todas las cuentas: las que publica la ATI en outgoing, los archivos de posición cruzada de NQMaster y la
    última posición que reportó la telemetría de cada cuenta."""
    from . import ati                          # solo sus lectores de outgoing
    nt = nt or nt_dir()
    out = {"ati_prendida": ati.incoming(nt).is_dir(), "ati": ati.posiciones(nt), "conexiones": ati.conexiones(nt), "nqmaster": [], "telemetria": {}}
    pd_ = nt / POS_DIR
    if pd_.is_dir():
        now = time.time()
        for p in sorted(pd_.glob("*_NQ.txt")):
            grupo, _, cuenta = p.name[: -len("_NQ.txt")].partition("_")
            a = _read_text(p, 100).split(";")
            try:
                age = int(now - p.stat().st_mtime)
            except OSError:
                continue
            out["nqmaster"].append({"grupo": grupo, "cuenta": cuenta, "pos": a[0] if a else "?", "entrada_larga": len(a) >= 4 and a[1] == "1",
                                    "entrada_corta": len(a) >= 4 and a[2] == "1", "segundos": age, "vigente": age < 180})
    for acct, a in estado(nt)["cuentas"].items():
        out["telemetria"][acct] = {"pos": a.get("pos"), "instrumento": a.get("instrumento"), "segundos_desde_la_foto": a.get("segundos_desde_la_foto")}
    if not out["ati_prendida"]:
        out["aviso"] = "No existe la carpeta incoming: la ATI de NinjaTrader parece apagada (Tools > Options (Settings en versiones nuevas) > Automated trading interface > AT Interface)."
    return out


def _et_now(utc: datetime | None = None) -> datetime:
    """Hora de Nueva York con la regla de EE. UU. (como UsEtFromUtc de NQMaster): sin depender de tzdata, que Windows no trae."""
    utc = utc or datetime.now(timezone.utc)
    y = utc.year
    mar = datetime(y, 3, 1, tzinfo=timezone.utc); nov = datetime(y, 11, 1, tzinfo=timezone.utc)
    start = mar + timedelta(days=(6 - mar.weekday()) % 7 + 7, hours=7)       # 2.º domingo de marzo, 07:00 UTC
    end = nov + timedelta(days=(6 - nov.weekday()) % 7, hours=6)             # 1.er domingo de noviembre, 06:00 UTC
    return (utc + timedelta(hours=-4 if start <= utc < end else -5)).replace(tzinfo=None)


def plan_del_dia(fecha: str | None = None) -> dict:
    """Setups de NQMaster con su ventana horaria y frecuencia, noticias del día (calendario de NQMaster) y las próximas FOMC y CPI."""
    try:
        d = json.loads(DAYPLAN.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"error": f"No pude leer {DAYPLAN} (se arma con python -m nqpanel.build_data)."}
    hoy = fecha or _et_now().strftime("%Y-%m-%d")
    cal = d.get("calendar", {})
    out = {"fecha_et": hoy, "fomc_hoy": hoy in cal.get("fomc", []), "cpi_hoy": hoy in cal.get("cpi", []),
           "noticias_hoy": [x for x in cal.get("news", []) if x.startswith(hoy)],
           "proxima_fomc": next((x for x in cal.get("fomc", []) if x >= hoy), None),
           "proximo_cpi": next((x for x in cal.get("cpi", []) if x >= hoy), None),
           "setups": {k: {"desde": v.get("from"), "hasta": v.get("to"), "minutos_tipicos": v.get("hold_min"), "proporcion_largos": v.get("long"),
                          "lotes": v.get("lots"), "frecuencia_dias": v.get("day_freq")} for k, v in d.get("setups", {}).items()},
           "resultado_diario_por_contrato": d.get("daily"), "nota": d.get("note"), "fuente": d.get("source")}
    if out["fomc_hoy"]:
        out["aviso"] = "Hoy hay FOMC: NQMaster no opera los días FOMC."
    return out


def reglas_prop(firma: str = "todas") -> dict:
    """Reglas de Lucid Flex 150K y MFFU Rapid EOD 50K tal como las usa el runbook (.claude/skills/prop-rules/SKILL.md)."""
    try:
        txt = PROP_RULES.read_text(encoding="utf-8")
    except OSError:
        return {"error": f"No pude leer {PROP_RULES}."}
    secs, cur = {}, "intro"
    for ln in txt.splitlines():
        if ln.startswith("## "):
            cur = ln[3:].strip()
        secs.setdefault(cur, []).append(ln)
    f = (firma or "todas").lower()
    sel = {k: "\n".join(v) for k, v in secs.items() if f in ("todas", "all") or f in k.lower() or k.lower().startswith("reglas comunes")}
    return {"firma": firma, "secciones": sel, "nota": "Confirmá en la web de la firma antes de comprar: las reglas cambian (ver la sección de relevamiento)."}
