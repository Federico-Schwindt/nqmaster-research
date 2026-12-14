"""Herramientas que operan: órdenes por la ATI de NinjaTrader, pausa de NQMaster y cierre de emergencia.

Reglas que valen para todas:
  - Primero se llama sin `confirmar` y devuelve la vista previa (líneas OIF exactas, chequeos y avisos). Solo con `confirmar=True`
    se escribe el archivo. Claude tiene que mostrar la vista previa y esperar el OK del usuario antes de confirmar.
  - Cada envío queda en ~/.ntmcp/auditoria.jsonl.
  - Las órdenes nuevas pasan por los topes de ~/.ntmcp/config.json (ajustes.py): cuentas permitidas (por defecto solo Sim*),
    instrumentos, contratos por orden, posición por cuenta y órdenes por día.
  - Nunca abre una orden de NQ/MNQ en una cuenta donde NQMaster está corriendo: la guarda de sincronía de NQMaster vería la
    diferencia de posición en 2 barras, cerraría todo y se detendría.
  - No abre una posición opuesta a la de otra cuenta (Lucid y MFFU prohíben esas coberturas), mirando las posiciones de la ATI
    y los archivos de posición cruzada que escribe NQMaster.
  - Cerrar una posición y aplanar todo reducen riesgo: valen en cualquier cuenta, también con NQMaster corriendo.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from . import ajustes as A
from . import ati
from . import lectura as L

NQ_POS_DIR = "nqmaster_positions"
LADOS = {"BUY": "BUY", "COMPRA": "BUY", "COMPRAR": "BUY", "LARGO": "BUY", "LONG": "BUY",
         "SELL": "SELL", "VENTA": "SELL", "VENDER": "SELL", "CORTO": "SELL", "SHORT": "SELL"}
VIVOS = ("INITIALIZED", "SUBMITTED", "ACCEPTED", "WORKING", "PARTFILLED", "TRIGGERPENDING", "CHANGEPENDING", "CHANGESUBMITTED", "CANCELPENDING")
CONFIRMAR = "Vista previa: no se envió nada. Mostrásela al usuario y, solo si la aprueba, volvé a llamar con confirmar=true."
CONFIRMAR_COD = ("Vista previa: no se envió nada. Mostrásela al usuario y, solo si la aprueba, volvé a llamar con los mismos datos, "
                 "confirmar=true y codigo igual al de esta vista previa.")
SIN_CODIGO = ("Falta el código de la vista previa o no coincide: los datos cambiaron desde que el usuario la vio. "
              "Pedí la vista previa de nuevo con estos datos y mostrásela antes de confirmar.")


def _codigo(*campos) -> str:
    """Huella de los datos de una orden: confirmar exige la de una vista previa con exactamente los mismos datos."""
    return hashlib.sha256(json.dumps(campos, default=str, ensure_ascii=False).encode("utf-8")).hexdigest()[:10]


def _nt(nt: Path | None) -> Path:
    return nt or L.nt_dir()


def _tick(r: str | None) -> float:
    return L.SPECS.get(r or "", (0.25,))[0]


def _round(px: float, tick: float) -> float:
    return round(round(px / tick) * tick, 6)


def _instr_corto(instr: str) -> str:
    return " ".join(instr.split()[:2])


# ---------------------------------------------------------------------------- contexto de cuentas
def _tele_name(cuenta: str) -> str:
    """Nombre de archivo de telemetría de una cuenta, como TeleName de NQMaster (caracteres inválidos de Windows -> _)."""
    return "".join("_" if c in '<>:"/\\|?*' or ord(c) < 32 else c for c in cuenta) or "acct"


def nqmaster_activo(nt: Path, cuenta: str) -> dict | None:
    """NQMaster corre en la cuenta si su última foto de telemetría tiene menos de 10 minutos (la escribe al menos cada 5)
    o si su archivo de posición cruzada tiene menos de 3 (lo escribe cada minuto)."""
    cuentas = L.estado(nt)["cuentas"]
    a = cuentas.get(cuenta) or cuentas.get(_tele_name(cuenta))
    if a and a.get("segundos_desde_la_foto") is not None and a["segundos_desde_la_foto"] < 600:
        return {"por": "telemetría", "segundos": a["segundos_desde_la_foto"], "instrumento": a.get("instrumento")}
    pd_ = nt / NQ_POS_DIR
    if pd_.is_dir():
        for p in pd_.iterdir():
            if p.name.endswith(f"_{cuenta}_NQ.txt"):
                try:
                    age = time.time() - p.stat().st_mtime
                except OSError:
                    continue
                if age < 180:
                    return {"por": "posición cruzada", "segundos": int(age)}
    return None


def _cruzadas(nt: Path) -> list[dict]:
    """Archivos <grupo>_<cuenta>_NQ.txt = "pos;L;S;ticksUTC" de NQMaster (recientes: menos de 3 minutos)."""
    out = []
    pd_ = nt / NQ_POS_DIR
    if not pd_.is_dir():
        return out
    now = time.time()
    for p in pd_.glob("*_NQ.txt"):
        stem = p.name[: -len("_NQ.txt")]
        grupo, _, cuenta = stem.partition("_")
        try:
            a = p.read_text(encoding="utf-8-sig").strip().split(";")
            if len(a) >= 4:
                pos, lg, sh, ticks = int(a[0]), int(a[1]) == 1, int(a[2]) == 1, int(a[3])
            elif len(a) == 2:                       # archivo de un NQMaster viejo: dirección;ticks
                pos = int(a[0]); lg, sh, ticks = pos == 1, pos == -1, int(a[1])
            else:
                continue
        except (OSError, ValueError):
            continue
        t = (ticks - 621355968000000000) / 1e7      # ticks de .NET (desde el año 1, UTC) a segundos Unix
        if now - t > 180:
            continue
        out.append({"grupo": grupo, "cuenta": cuenta, "pos": pos, "largo": lg, "corto": sh})
    return out


def _neta(nt: Path, cuenta: str, fam: str) -> int:
    return sum(p["neta"] for p in ati.posiciones(nt) if p["cuenta"] == cuenta and p["familia"] == fam)


def _opuestas(nt: Path, cuenta: str, fam: str, d: int) -> list[str]:
    out = []
    for p in ati.posiciones(nt):
        if p["cuenta"] != cuenta and p["familia"] == fam and p["neta"] * d < 0:
            out.append(f"{p['cuenta']}: {p['lado']} {p['cantidad']} {p['instrumento']} (ATI)")
    if fam == "NQ":
        for c in _cruzadas(nt):
            if c["cuenta"] == cuenta:
                continue
            if (d == 1 and (c["pos"] == -1 or c["corto"])) or (d == -1 and (c["pos"] == 1 or c["largo"])):
                out.append(f"{c['cuenta']}: NQMaster con posición u orden de entrada {'corta' if d == 1 else 'larga'} (grupo {c['grupo'] or '-'})")
    return out


# ---------------------------------------------------------------------------- orden nueva
def _resolver_instrumento(nt: Path, cuenta: str, instrumento: str | None) -> str | None:
    if instrumento:
        return instrumento.strip()
    cuentas = L.estado(nt)["cuentas"]
    a = cuentas.get(cuenta) or cuentas.get(_tele_name(cuenta)) or {}
    if a.get("instrumento"):
        return _instr_corto(str(a["instrumento"]))
    return ati.contrato_frente("MNQ")


def verificar_orden(cfg: dict, nt: Path, cuenta: str, instrumento: str | None, accion: str | None, qty: int, tipo: str,
                    limite: float | None, stop: float | None, tif: str, stop_puntos: float | None, objetivo_puntos: float | None) -> tuple[list, list]:
    err, avi = [], []
    if not cfg["ordenes_habilitadas"]:
        err.append(f"Las órdenes nuevas están apagadas (ordenes_habilitadas = false en {cfg['_archivo']}).")
    if not cuenta or not ati.ACCOUNT_RE.match(cuenta):
        err.append("Falta la cuenta o tiene caracteres raros (usá el nombre de la cuenta de NinjaTrader, Account.Name).")
    elif not A.cuenta_permitida(cfg, cuenta):
        err.append(f"La cuenta {cuenta} no está en cuentas_permitidas {cfg['cuentas_permitidas']} ({cfg['_archivo']}). "
                   "Para habilitar una cuenta real, Federico agrega su nombre en ese archivo.")
    r = ati.raiz(instrumento or "")
    if not r:
        err.append(f"Instrumento inválido: {instrumento!r}. Formato de NinjaTrader: 'MNQ 03-27'.")
    elif r not in cfg["instrumentos_permitidos"]:
        err.append(f"{r} no está en instrumentos_permitidos {cfg['instrumentos_permitidos']}.")
    if accion not in ati.ACTIONS:
        err.append("Lado inválido: usá compra/largo/BUY o venta/corto/SELL.")
    if tipo not in ati.TYPES:
        err.append(f"Tipo inválido: {tipo}. Válidos: {', '.join(ati.TYPES)}.")
    if tif not in ati.TIFS:
        err.append(f"TIF inválido: {tif}. Válidos: DAY, GTC.")
    if not isinstance(qty, int) or isinstance(qty, bool) or qty < 1 or qty > cfg["max_contratos_por_orden"]:
        err.append(f"Cantidad inválida: {qty}. Entre 1 y max_contratos_por_orden = {cfg['max_contratos_por_orden']}.")
    need_l, need_s = tipo in ("LIMIT", "STOPLIMIT"), tipo in ("STOPMARKET", "STOPLIMIT")
    if need_l and not (limite and limite > 0):
        err.append(f"{tipo} necesita precio_limite.")
    if need_s and not (stop and stop > 0):
        err.append(f"{tipo} necesita precio_stop.")
    if (limite and not need_l) or (stop and not need_s):
        err.append(f"{tipo} no lleva {'precio_limite' if limite and not need_l else 'precio_stop'}.")
    if (stop_puntos or objetivo_puntos) and tipo != "MARKET":
        err.append("stop_puntos y objetivo_puntos solo van con órdenes MARKET; para una entrada LIMIT o STOP, usá proteger_posicion cuando se llene.")
    for nm, v in (("stop_puntos", stop_puntos), ("objetivo_puntos", objetivo_puntos)):
        if v is not None and not v > 0:
            err.append(f"{nm} tiene que ser mayor que 0.")
    if A.ordenes_de_hoy() >= cfg["max_ordenes_por_dia"]:
        err.append(f"Ya se enviaron {cfg['max_ordenes_por_dia']} órdenes hoy (max_ordenes_por_dia).")
    if not ati.incoming(nt).is_dir():
        err.append(f"No existe {ati.incoming(nt)}: prendé la ATI en NinjaTrader (Tools > Options (Settings en versiones nuevas) > Automated trading interface > AT Interface).")
    if not ati.outgoing(nt).is_dir():
        avi.append("No existe la carpeta outgoing: no puedo ver posiciones ni el estado de la orden; los chequeos de posición y cobertura quedan incompletos.")
    if err or not r or accion not in ati.ACTIONS:
        return err, avi
    fam = ati.familia(r)
    act = nqmaster_activo(nt, cuenta)
    if act and fam == "NQ":
        err.append(f"NQMaster está corriendo en {cuenta} ({act['por']}, hace {act['segundos']} s). Una orden de NQ/MNQ desde acá descuadra su posición: "
                   "en 2 barras cerraría todo y se detendría. Operá en otra cuenta o sacá NQMaster de esa cuenta antes.")
    elif act and not cfg["permitir_otros_instrumentos_con_nqmaster"]:
        err.append(f"NQMaster está corriendo en {cuenta}. Otros instrumentos en esa cuenta están bloqueados (permitir_otros_instrumentos_con_nqmaster = false): "
                   "suman al tope de contratos abiertos de NQMaster y a los límites de la firma.")
    d = 1 if accion == "BUY" else -1
    neta = _neta(nt, cuenta, fam)
    nueva = neta + d * qty
    reduce = neta * d < 0 and qty <= abs(neta)
    if not reduce and abs(nueva) > cfg["max_posicion_por_cuenta"]:
        err.append(f"Quedarían {abs(nueva)} contratos de la familia {fam} en {cuenta} (tope max_posicion_por_cuenta = {cfg['max_posicion_por_cuenta']}).")
    if not reduce and cfg["bloquear_coberturas"]:
        opp = _opuestas(nt, cuenta, fam, d)
        if opp:
            err.append("Abriría una posición opuesta a la de otra cuenta (Lucid y MFFU prohíben las coberturas entre cuentas propias): " + "; ".join(opp))
    if tipo != "MARKET" and not (stop_puntos or objetivo_puntos):
        avi.append("La orden queda trabajando sin stop de protección hasta que la protejas.")
    if tipo == "MARKET" and not stop_puntos:
        avi.append("Entrada a mercado sin stop_puntos: la posición queda sin stop.")
    return err, avi


def colocar_orden(cuenta: str, lado: str, cantidad: int = 1, tipo: str = "MARKET", instrumento: str | None = None,
                  precio_limite: float | None = None, precio_stop: float | None = None, tif: str = "DAY",
                  stop_puntos: float | None = None, objetivo_puntos: float | None = None, confirmar: bool = False, codigo: str = "",
                  nt: Path | None = None) -> dict:
    nt = _nt(nt); cfg = A.cargar()
    accion = LADOS.get(str(lado or "").strip().upper())
    tipo = str(tipo or "").strip().upper(); tif = str(tif or "").strip().upper()
    instr = _resolver_instrumento(nt, cuenta, instrumento)
    r = ati.raiz(instr or ""); tick = _tick(r)
    lim = _round(precio_limite, tick) if precio_limite else None
    stp = _round(precio_stop, tick) if precio_stop else None
    err, avi = verificar_orden(cfg, nt, cuenta, instr, accion, cantidad, tipo, lim, stp, tif, stop_puntos, objetivo_puntos)
    if precio_limite and lim != precio_limite or precio_stop and stp != precio_stop:
        avi.append(f"Precios redondeados al tick de {tick}.")
    cod = _codigo("orden", cuenta, instr, accion, cantidad, tipo, lim, stp, tif, stop_puntos, objetivo_puntos)
    if confirmar and codigo != cod:
        err.append(SIN_CODIGO)
    oid = ati.nuevo_id()
    linea = ati.place(cuenta, instr or "?", accion or "?", cantidad if isinstance(cantidad, int) else 0, tipo, lim, stp, tif, "", oid)
    plan = {"cuenta": cuenta, "instrumento": instr, "lado": accion, "cantidad": cantidad, "tipo": tipo, "precio_limite": lim, "precio_stop": stp,
            "tif": tif, "id": oid, "lineas_oif": [linea],
            "proteccion": {"stop_puntos": stop_puntos, "objetivo_puntos": objetivo_puntos,
                           "nota": "Se pone apenas la entrada figure llena, con el precio de llenado, como par OCO."} if (stop_puntos or objetivo_puntos) else None}
    if err:
        if confirmar:
            A.auditar({"tipo": "orden", "enviada": False, "rechazo": err, "plan": plan})
        return {"ok": False, "rechazada": err, "avisos": avi, "plan": plan}
    if not confirmar:
        return {"ok": True, "vista_previa": True, "codigo": cod, "plan": plan, "avisos": avi, "siguiente_paso": CONFIRMAR_COD}
    res = ati.enviar(nt, [linea], cfg["espera_consumo_s"])
    A.auditar({"tipo": "orden", "enviada": res["ok"], "ids": [oid], "lineas": [linea], "resultado": res, "avisos": avi})
    if not res["ok"]:
        return {"ok": False, "error": res["error"], "plan": plan}
    finales = ati.FINAL if tipo == "MARKET" else ati.FINAL + ("ACCEPTED", "WORKING")
    st = ati.esperar_estado(nt, oid, cfg["espera_estado_s"], finales)
    out = {"ok": True, "id": oid, "estado": st or "sin estado en outgoing todavía (mirá la pestaña Orders)", "avisos": avi}
    if st and st["estado"] == "REJECTED":
        out["ok"] = False; out["error"] = "NinjaTrader rechazó la orden: mirá el log de NinjaTrader (Control Center > Log)."
        return out
    if stop_puntos or objetivo_puntos:
        if st and st["estado"] == "FILLED" and st["llenas"] > 0 and st["precio_medio"] > 0:
            d = 1 if accion == "BUY" else -1
            sl = _round(st["precio_medio"] - d * stop_puntos, tick) if stop_puntos else None
            tp = _round(st["precio_medio"] + d * objetivo_puntos, tick) if objetivo_puntos else None
            out["proteccion"] = _poner_proteccion(nt, cfg, cuenta, instr, d, st["llenas"], sl, tp, oid)
        else:
            out["aviso_proteccion"] = ("La entrada no figura llena todavía: no puse stop ni objetivo para no dejar órdenes de salida sin posición. "
                                       "Usá proteger_posicion apenas se llene.")
    return out


def _poner_proteccion(nt: Path, cfg: dict, cuenta: str, instr: str, d: int, qty: int, sl: float | None, tp: float | None, base: str) -> dict:
    act = "SELL" if d == 1 else "BUY"
    oco = f"{base}-OCO" if sl and tp else ""
    lines, ids = [], []
    if sl:
        ids.append(f"{base}-SL"); lines.append(ati.place(cuenta, instr, act, qty, "STOPMARKET", None, sl, "GTC", oco, ids[-1]))
    if tp:
        ids.append(f"{base}-TP"); lines.append(ati.place(cuenta, instr, act, qty, "LIMIT", tp, None, "GTC", oco, ids[-1]))
    res = ati.enviar(nt, lines, cfg["espera_consumo_s"])
    A.auditar({"tipo": "proteccion", "enviada": res["ok"], "ids": ids, "lineas": lines, "resultado": res})
    if not res["ok"]:
        return {"ok": False, "error": res["error"] + " LA POSICIÓN QUEDÓ SIN STOP: protegela a mano o cerrala.", "lineas_oif": lines}
    sts = {i: ati.esperar_estado(nt, i, min(3.0, cfg["espera_estado_s"]), ati.FINAL + ("ACCEPTED", "WORKING")) for i in ids}
    bad = [i for i, s in sts.items() if s and s["estado"] == "REJECTED"]
    out = {"ok": not bad, "stop": sl, "objetivo": tp, "ids": ids, "estados": sts, "lineas_oif": lines}
    if bad:
        out["error"] = f"NinjaTrader rechazó {', '.join(bad)}: la posición puede estar sin protección. Revisá la pestaña Orders."
    return out


def _posicion_de(nt: Path, cuenta: str, instrumento: str | None) -> dict | None:
    cand = [p for p in ati.posiciones(nt) if p["cuenta"] == cuenta and p["neta"] != 0
            and (not instrumento or _instr_corto(p["instrumento"]) == _instr_corto(instrumento))]
    return cand[0] if len(cand) == 1 else None


def proteger_posicion(cuenta: str, instrumento: str | None = None, stop_puntos: float | None = None, objetivo_puntos: float | None = None,
                      stop_precio: float | None = None, objetivo_precio: float | None = None, confirmar: bool = False, codigo: str = "",
                      nt: Path | None = None) -> dict:
    """Pone un stop y/o un objetivo (par OCO) a una posición abierta que no maneja NQMaster."""
    nt = _nt(nt); cfg = A.cargar(); err = []
    if not cfg["ordenes_habilitadas"]:
        err.append("Las órdenes nuevas están apagadas (ordenes_habilitadas = false).")
    if not A.cuenta_permitida(cfg, cuenta):
        err.append(f"La cuenta {cuenta} no está en cuentas_permitidas.")
    p = _posicion_de(nt, cuenta, instrumento)
    if not p:
        return {"ok": False, "rechazada": err + [f"No encuentro una única posición abierta de {cuenta}{' en ' + instrumento if instrumento else ''} en outgoing."]}
    fam = p["familia"]; r = p["raiz"]; tick = _tick(r); d = 1 if p["neta"] > 0 else -1
    if fam == "NQ" and nqmaster_activo(nt, cuenta):
        err.append("NQMaster está corriendo en esa cuenta y ya maneja los stops de sus posiciones: una salida extra puede dar vuelta la posición.")
    sl = _round(stop_precio, tick) if stop_precio else (_round(p["precio_medio"] - d * stop_puntos, tick) if stop_puntos else None)
    tp = _round(objetivo_precio, tick) if objetivo_precio else (_round(p["precio_medio"] + d * objetivo_puntos, tick) if objetivo_puntos else None)
    if not sl and not tp:
        err.append("Indicá stop (puntos o precio) y/o objetivo.")
    avi = []
    previas = [i for i in sorted(A.mis_ids()) if i.endswith(("-SL", "-TP"))
               for st in [ati.estado_orden(nt, i)] if st and st["estado"] in VIVOS]
    if previas:
        avi.append(f"Ya hay salidas de este servidor vivas ({', '.join(previas)}): si son de esta posición, cancelalas o modificalas "
                   "en vez de sumar otro par, o la salida doble puede dar vuelta la posición.")
    if sl and (sl - p["precio_medio"]) * d > 0:
        avi.append("El stop queda del lado de la ganancia respecto del precio medio (stop que asegura ganancia).")
    if tp and (tp - p["precio_medio"]) * d < 0:
        err.append("El objetivo queda del lado de la pérdida respecto del precio medio.")
    instr = _instr_corto(p["instrumento"])
    base = ati.nuevo_id()
    act = "SELL" if d == 1 else "BUY"
    lines = ([ati.place(cuenta, instr, act, p["cantidad"], "STOPMARKET", None, sl, "GTC", f"{base}-OCO" if sl and tp else "", f"{base}-SL")] if sl else []) + \
            ([ati.place(cuenta, instr, act, p["cantidad"], "LIMIT", tp, None, "GTC", f"{base}-OCO" if sl and tp else "", f"{base}-TP")] if tp else [])
    plan = {"posicion": p, "stop": sl, "objetivo": tp, "lineas_oif": lines}
    cod = _codigo("proteger", cuenta, instr, p["neta"], sl, tp)
    if confirmar and codigo != cod:
        err.append(SIN_CODIGO)
    if err:
        return {"ok": False, "rechazada": err, "avisos": avi, "plan": plan}
    if not confirmar:
        return {"ok": True, "vista_previa": True, "codigo": cod, "plan": plan, "avisos": avi, "siguiente_paso": CONFIRMAR_COD}
    return _poner_proteccion(nt, cfg, cuenta, instr, d, p["cantidad"], sl, tp, base)


# ---------------------------------------------------------------------------- órdenes propias
def _es_mia(oid: str) -> bool:
    return bool(ati.ID_RE.match(oid or "")) and oid in A.mis_ids()


def modificar_orden(id_orden: str, cantidad: int = 0, precio_limite: float = 0.0, precio_stop: float = 0.0, confirmar: bool = False,
                    nt: Path | None = None) -> dict:
    """Cambia cantidad o precios de una orden que puso este servidor (0 = no cambia)."""
    nt = _nt(nt); cfg = A.cargar(); err = []
    if not _es_mia(id_orden):
        err.append("Solo se pueden modificar órdenes que puso este servidor (id ntmcp-…); las de NQMaster las maneja NQMaster.")
    if cantidad and (cantidad < 1 or cantidad > cfg["max_contratos_por_orden"]):
        err.append(f"Cantidad entre 1 y {cfg['max_contratos_por_orden']}.")
    if not (cantidad or precio_limite or precio_stop):
        err.append("No hay nada que cambiar.")
    st = ati.estado_orden(nt, id_orden) if ati.ID_RE.match(id_orden or "") else None
    if st and st["estado"] in ati.FINAL:
        err.append(f"La orden ya está {st['estado']}.")
    linea = ati.change(id_orden, cantidad, precio_limite, precio_stop)
    if err:
        return {"ok": False, "rechazada": err, "lineas_oif": [linea]}
    if not confirmar:
        return {"ok": True, "vista_previa": True, "estado_actual": st, "lineas_oif": [linea], "siguiente_paso": CONFIRMAR}
    res = ati.enviar(nt, [linea], cfg["espera_consumo_s"])
    A.auditar({"tipo": "modificar", "enviada": res["ok"], "ids": [id_orden], "lineas": [linea], "resultado": res})
    return {"ok": res["ok"], "error": res.get("error"), "estado": ati.estado_orden(nt, id_orden)}


def cancelar_orden(id_orden: str, confirmar: bool = False, nt: Path | None = None) -> dict:
    nt = _nt(nt); cfg = A.cargar()
    if not _es_mia(id_orden):
        return {"ok": False, "rechazada": ["Solo se pueden cancelar órdenes que puso este servidor (id ntmcp-…)."]}
    linea = ati.cancel(id_orden)
    avi = ["Es un stop de protección: la posición queda sin stop."] if id_orden.endswith("-SL") else []
    if not confirmar:
        return {"ok": True, "vista_previa": True, "estado_actual": ati.estado_orden(nt, id_orden), "lineas_oif": [linea], "avisos": avi,
                "siguiente_paso": CONFIRMAR}
    res = ati.enviar(nt, [linea], cfg["espera_consumo_s"])
    A.auditar({"tipo": "cancelar", "enviada": res["ok"], "ids": [id_orden], "lineas": [linea], "resultado": res})
    st = ati.esperar_estado(nt, id_orden, min(3.0, cfg["espera_estado_s"])) if res["ok"] else None
    return {"ok": res["ok"], "error": res.get("error"), "estado": st}


def cancelar_mis_ordenes(confirmar: bool = False, nt: Path | None = None) -> dict:
    """Cancela las órdenes de este servidor que siguen vivas según outgoing. No toca las órdenes de NQMaster."""
    nt = _nt(nt); cfg = A.cargar()
    vivas = [(i, s) for i in sorted(A.mis_ids()) for s in [ati.estado_orden(nt, i)] if s and s["estado"] in VIVOS]
    lines = [ati.cancel(i) for i, _ in vivas]
    if not lines:
        return {"ok": True, "nada_que_cancelar": True}
    if not confirmar:
        return {"ok": True, "vista_previa": True, "ordenes": [s for _, s in vivas], "lineas_oif": lines, "siguiente_paso": CONFIRMAR}
    res = ati.enviar(nt, lines, cfg["espera_consumo_s"])
    A.auditar({"tipo": "cancelar", "enviada": res["ok"], "ids": [i for i, _ in vivas], "lineas": lines, "resultado": res})
    return {"ok": res["ok"], "error": res.get("error"), "canceladas": [i for i, _ in vivas]}


# ---------------------------------------------------------------------------- emergencia (reducen riesgo: cualquier cuenta)
def cerrar_posicion(cuenta: str, instrumento: str | None = None, confirmar: bool = False, nt: Path | None = None) -> dict:
    """CLOSEPOSITION: cancela las órdenes de ese instrumento en la cuenta y cierra la posición."""
    nt = _nt(nt); cfg = A.cargar()
    if not cuenta or not ati.ACCOUNT_RE.match(cuenta):
        return {"ok": False, "rechazada": ["Cuenta inválida."]}
    if instrumento:
        if not ati.raiz(instrumento):
            return {"ok": False, "rechazada": [f"Instrumento inválido: {instrumento!r} (formato 'MNQ 03-27')."]}
        objetivos = [_instr_corto(instrumento)]
    else:
        objetivos = sorted({_instr_corto(p["instrumento"]) for p in ati.posiciones(nt) if p["cuenta"] == cuenta and p["neta"] != 0})
    if not objetivos:
        return {"ok": False, "rechazada": [f"No veo posiciones abiertas de {cuenta} en outgoing; pasá el instrumento si igual querés cerrarlo."]}
    lines = [ati.close_position(cuenta, i) for i in objetivos]
    avi = []
    act = nqmaster_activo(nt, cuenta)
    if act:
        avi.append("NQMaster corre en esta cuenta: va a ver la diferencia de posición, cerrar ese instrumento y detenerse. Después hay que volver a habilitarlo. "
                   "Si no querés que abra nada nuevo al volver, pausalo antes (pausar_nqmaster).")
    if not confirmar:
        return {"ok": True, "vista_previa": True, "lineas_oif": lines, "avisos": avi, "siguiente_paso": CONFIRMAR}
    res = ati.enviar(nt, lines, cfg["espera_consumo_s"])
    A.auditar({"tipo": "cerrar", "enviada": res["ok"], "lineas": lines, "resultado": res})
    return {"ok": res["ok"], "error": res.get("error"), "lineas_oif": lines, "avisos": avi}


def aplanar_todo(confirmar: bool = False, motivo: str = "", nt: Path | None = None) -> dict:
    """Botón de pánico: pone la pausa de NQMaster y manda FLATTENEVERYTHING (cancela todas las órdenes y cierra todas las posiciones
    de todas las cuentas conectadas)."""
    nt = _nt(nt); cfg = A.cargar()
    lines = [ati.flatten_everything()]
    abiertas = [p for p in ati.posiciones(nt) if p["neta"] != 0]
    if not confirmar:
        return {"ok": True, "vista_previa": True, "posiciones_abiertas": abiertas, "lineas_oif": lines,
                "efecto": "Pausa NQMaster (no abre nada nuevo) y cierra todo en TODAS las cuentas conectadas, también las de NQMaster, que se detiene.",
                "siguiente_paso": CONFIRMAR}
    pausa = pausar_nqmaster(motivo or "aplanar_todo", nt=nt)
    res = ati.enviar(nt, lines, cfg["espera_consumo_s"])
    A.auditar({"tipo": "aplanar", "enviada": res["ok"], "lineas": lines, "resultado": res, "motivo": motivo})
    return {"ok": res["ok"], "error": res.get("error"), "pausa": pausa, "posiciones_que_habia": abiertas}


# ---------------------------------------------------------------------------- pausa de NQMaster (el mismo archivo que usa el panel)
def pausar_nqmaster(motivo: str = "", nt: Path | None = None) -> dict:
    from nqpanel.ingest import set_pause
    nt = _nt(nt)
    try:
        on = set_pause(nt, True, "ntmcp (Claude)", motivo)
    except (OSError, PermissionError) as e:
        return {"ok": False, "error": str(e)}
    A.auditar({"tipo": "pausa", "enviada": True, "motivo": motivo})
    return {"ok": True, "pausa": on, "efecto": "NQMaster no abre operaciones nuevas mientras exista pause_trading.txt; las abiertas siguen con su stop y objetivo."}


def reanudar_nqmaster(confirmar: bool = False, nt: Path | None = None) -> dict:
    from nqpanel.ingest import set_pause
    nt = _nt(nt)
    if not (nt / L.PAUSE_FILE).exists():
        return {"ok": True, "pausa": False, "nota": "No había pausa."}
    if not confirmar:
        return {"ok": True, "vista_previa": True, "efecto": "Borra pause_trading.txt: NQMaster vuelve a abrir operaciones.", "siguiente_paso": CONFIRMAR}
    try:
        on = set_pause(nt, False, "ntmcp (Claude)")
    except (OSError, PermissionError) as e:
        return {"ok": False, "error": str(e)}
    A.auditar({"tipo": "reanudar", "enviada": True})
    return {"ok": True, "pausa": on}
