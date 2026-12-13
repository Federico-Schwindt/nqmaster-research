"""Interfaz de archivos de NinjaTrader 8 (ATI): arma las líneas OIF, las deja en `incoming` y lee lo que NinjaTrader escribe en `outgoing`.

Formato según la ayuda oficial de NT8 (Order Instruction Files, Commands and Valid Parameters, Information Update Files):
  PLACE;<ACCOUNT>;<INSTRUMENT>;<ACTION>;<QTY>;<ORDER TYPE>;[LIMIT PRICE];[STOP PRICE];<TIF>;[OCO ID];[ORDER ID];[STRATEGY];[STRATEGY ID]
  CANCEL;;;;;;;;;;<ORDER ID>;;[STRATEGY ID]
  CHANGE;;;;<QUANTITY>;;<LIMIT PRICE>;<STOP PRICE>;;;<ORDER ID>;;[STRATEGY ID]       (0 = no cambia)
  CLOSEPOSITION;<ACCOUNT>;<INSTRUMENT>;;;;;;;;;;
  FLATTENEVERYTHING;;;;;;;;;;;;
Los archivos se llaman oif*.txt, con nombre único, en Documents\\NinjaTrader 8\\incoming. NinjaTrader los procesa apenas aparecen.
En outgoing escribe <ORDER ID>.txt = "ESTADO;cantidad llena;precio medio", "<instrumento> <bolsa>_<cuenta>_Position.txt" =
"LONG|SHORT|FLAT;cantidad;precio medio" y <conexión>.txt = CONNECTED o DISCONNECTED. Requiere Tools > Options (Settings en versiones nuevas) > Automated trading interface > AT Interface.
"""
from __future__ import annotations

import os
import re
import secrets
import shutil
import time
from datetime import date, datetime, timedelta
from pathlib import Path

ACTIONS = ("BUY", "SELL")
TYPES = ("MARKET", "LIMIT", "STOPMARKET", "STOPLIMIT")
TIFS = ("DAY", "GTC")
FINAL = ("FILLED", "CANCELLED", "REJECTED")
INSTR_RE = re.compile(r"^(?P<root>[A-Z0-9]{1,5}) (?P<mm>\d{2})-(?P<yy>\d{2})(?: [A-Za-z]+)?$")
ACCOUNT_RE = re.compile(r"^[A-Za-z0-9 _.\-#]{1,64}$")
ID_RE = re.compile(r"^ntmcp-\d{8}-\d{6}-[0-9a-f]{6}(?:-(?:SL|TP))?$")
OWN_OIF = "oif_ntmcp_"
FAMILY = {"MNQ": "NQ", "NQ": "NQ", "MES": "ES", "ES": "ES", "MYM": "YM", "YM": "YM", "M2K": "RTY", "RTY": "RTY",
          "MGC": "GC", "GC": "GC", "MCL": "CL", "CL": "CL", "SIL": "SI", "SI": "SI", "M6E": "6E", "6E": "6E", "MBT": "BTC", "MET": "ETH"}
QUARTERLY = {"NQ", "ES", "YM", "RTY"}


# ---------------------------------------------------------------------------- nombres
def raiz(instrumento: str) -> str | None:
    m = INSTR_RE.match(instrumento or "")
    return m.group("root") if m else None


def familia(instrumento_o_raiz: str) -> str | None:
    r = raiz(instrumento_o_raiz) or instrumento_o_raiz
    return FAMILY.get(r)


def contrato_frente(r: str, hoy: date | None = None) -> str | None:
    """Contrato trimestral vigente de un futuro de índice (H, M, U, Z), con el cambio 8 días antes del vencimiento (tercer viernes)."""
    if FAMILY.get(r) not in QUARTERLY:
        return None
    hoy = hoy or date.today()
    y = hoy.year
    for _ in range(6):
        for m in (3, 6, 9, 12):
            d1 = date(y, m, 1)
            exp = d1 + timedelta(days=(4 - d1.weekday()) % 7 + 14)
            if hoy < exp - timedelta(days=8):
                return f"{r} {m:02d}-{y % 100:02d}"
        y += 1
    return None


def nuevo_id() -> str:
    return datetime.now().strftime("ntmcp-%Y%m%d-%H%M%S-") + secrets.token_hex(3)


def _px(x: float | None) -> str:
    if x is None or x == 0:
        return ""
    return f"{float(x):.6f}".rstrip("0").rstrip(".")      # punto decimal, nunca coma (lo pide la ayuda de NT8)


# ---------------------------------------------------------------------------- líneas OIF
def place(cuenta: str, instrumento: str, accion: str, qty: int, tipo: str, limite: float | None = None, stop: float | None = None,
          tif: str = "DAY", oco: str = "", oid: str = "") -> str:
    return ";".join(["PLACE", cuenta, instrumento, accion, str(int(qty)), tipo, _px(limite), _px(stop), tif, oco, oid, "", ""])


def cancel(oid: str) -> str:
    return f"CANCEL;;;;;;;;;;{oid};;"


def change(oid: str, qty: int = 0, limite: float = 0.0, stop: float = 0.0) -> str:
    return f"CHANGE;;;;{int(qty)};;{_px(limite) or 0};{_px(stop) or 0};;;{oid};;"


def close_position(cuenta: str, instrumento: str) -> str:
    return f"CLOSEPOSITION;{cuenta};{instrumento};;;;;;;;;;"


def flatten_everything() -> str:
    return "FLATTENEVERYTHING;;;;;;;;;;;;"


# ---------------------------------------------------------------------------- envío
def incoming(nt: Path) -> Path:
    return nt / "incoming"


def outgoing(nt: Path) -> Path:
    return nt / "outgoing"


def limpiar_viejos(nt: Path, segundos: float = 30.0) -> list[str]:
    """Borra archivos OIF propios que NinjaTrader no tomó: un archivo olvidado se ejecutaría al prender la ATI horas después."""
    out = []
    inc = incoming(nt)
    if not inc.is_dir():
        return out
    now = time.time()
    for p in inc.glob(OWN_OIF + "*.txt"):
        try:
            if now - p.stat().st_mtime > segundos:
                p.unlink()
                out.append(p.name)
        except OSError:
            continue
    return out


def enviar(nt: Path, lineas: list[str], espera_s: float = 5.0) -> dict:
    """Escribe las líneas en un archivo temporal de la carpeta de NinjaTrader y lo mueve a incoming como oif_ntmcp_*.txt.
    Espera a que NinjaTrader lo tome (lo borra al procesarlo). Si no lo toma a tiempo, lo saca para que no quede una orden vieja."""
    inc = incoming(nt)
    if not inc.is_dir():
        return {"ok": False, "error": f"No existe {inc}. Prendé la ATI en NinjaTrader (Tools > Options (Settings en versiones nuevas) > Automated trading interface > AT Interface)."}
    limpiar_viejos(nt)
    tmpdir = nt / "ntmcp_tmp"
    tmpdir.mkdir(exist_ok=True)
    name = f"{OWN_OIF}{datetime.now().strftime('%Y%m%d%H%M%S')}_{secrets.token_hex(3)}.txt"
    tmp = tmpdir / (name + ".part")
    with tmp.open("w", encoding="ascii", newline="\r\n") as f:
        f.write("\n".join(lineas) + "\n")
    dst = inc / name
    try:
        os.replace(tmp, dst)                      # mover, no copiar: la ayuda de NT8 avisa que copiar puede trabar el archivo
    except OSError:
        shutil.move(str(tmp), str(dst))
    t0 = time.time()
    while time.time() - t0 < espera_s:
        if not dst.exists():
            return {"ok": True, "archivo": name, "tomado_en_s": round(time.time() - t0, 2)}
        time.sleep(0.1)
    try:
        dst.unlink()
        sacado = True
    except OSError:
        sacado = False
    return {"ok": False, "archivo": name, "sacado": sacado,
            "error": "NinjaTrader no tomó el archivo a tiempo: ¿está abierto, con la ATI prendida y la cuenta conectada?"
                     + (" Lo saqué de incoming para que no se ejecute más tarde." if sacado else " No lo pude sacar: borralo a mano de incoming.")}


# ---------------------------------------------------------------------------- outgoing
def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8-sig", errors="replace").strip()
    except OSError:
        return ""


def estado_orden(nt: Path, oid: str) -> dict | None:
    p = outgoing(nt) / f"{oid}.txt"
    if not ID_RE.match(oid) or not p.is_file():
        return None
    a = [x.strip() for x in _read(p).split(";")]
    try:
        return {"id": oid, "estado": a[0].upper(), "llenas": int(float(a[1] or 0)), "precio_medio": float(a[2] or 0)}
    except (IndexError, ValueError):
        return {"id": oid, "estado": a[0].upper() if a else "?", "llenas": 0, "precio_medio": 0.0}


def esperar_estado(nt: Path, oid: str, espera_s: float, finales=FINAL) -> dict | None:
    t0 = time.time(); st = None
    while time.time() - t0 < espera_s:
        st = estado_orden(nt, oid)
        if st and st["estado"] in finales:
            return st
        time.sleep(0.2)
    return st


def posiciones(nt: Path) -> list[dict]:
    """Posiciones que NinjaTrader publica en outgoing (todas las cuentas conectadas, se origine donde se origine la orden)."""
    out = []
    og = outgoing(nt)
    if not og.is_dir():
        return out
    for p in og.iterdir():
        n = p.name
        if not n.lower().endswith("_position.txt"):
            continue
        stem = n[: -len("_position.txt")]
        instr, _, cuenta = stem.partition("_")
        a = [x.strip() for x in _read(p).split(";")]
        try:
            lado, qty, px = a[0].upper(), int(float(a[1] or 0)), float(a[2] or 0)
        except (IndexError, ValueError):
            continue
        signed = qty if lado == "LONG" else (-qty if lado == "SHORT" else 0)
        r = (instr.split(" ")[0] if instr else "")
        out.append({"cuenta": cuenta, "instrumento": instr, "raiz": r, "familia": FAMILY.get(r), "lado": lado, "cantidad": qty,
                    "neta": signed, "precio_medio": px, "actualizado": datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds")})
    return out


def conexiones(nt: Path) -> dict:
    out = {}
    og = outgoing(nt)
    if not og.is_dir():
        return out
    for p in og.glob("*.txt"):
        if p.name.lower().endswith("_position.txt") or p.name.startswith("ntmcp-"):
            continue
        v = _read(p).upper()
        if v in ("CONNECTED", "DISCONNECTED"):
            out[p.stem] = v
    return out
