"""Mapa de conocimiento de NQMaster: qué módulos hay, en qué perfil y firma se usan, qué experimentos los tocan y qué se descartó.

Se arma con los documentos del repo (`docs/experimentos`, `Conocimiento/Descartado`, `Conocimiento/Modulos`) y los datos de referencia.
`python3 -m nqpanel.build_data` lo guarda en `nqpanel/data/graph.json`; el panel carga ese archivo al arrancar.
"""
from __future__ import annotations

import re
from pathlib import Path

from .config import REPO

PROFILES = {
    "Ultra": "Perfil de campaña: todos los módulos validados. Es el que usan las simulaciones de cuentas.",
    "WR70Plus": "Perfil de winrate alto: apaga LON, ON07, MOM13 y MOM1030; VW13 a 2 lotes y VOLB solo a favor de tendencia con 0,5R.",
    "Durable": "Perfil conservador: solo los módulos más estables.",
    "Custom": "Perfil manual: cada módulo se enciende o apaga a mano.",
}
WR70_OFF = {"LON", "ON07", "MOM13", "MOM1030"}
PRESETS = {
    "Lucid25K": ("Lucid Flex 25K", "Drawdown 1.000, objetivo 1.250, consistencia 40 %, corte del día de la eval en 450. Fondeada: tope de riesgo $150 bajo colchón de $500, retiro a 1.000 de ganancia."),
    "Lucid50K": ("Lucid Flex 50K", "Drawdown 2.000, objetivo 3.000, consistencia 50 %. Fondeada: tope $300 bajo colchón de $1.000, retiro a 4.000."),
    "Lucid150K": ("Lucid Flex 150K", "Drawdown 4.500, objetivo 9.000. Eval a 6 contratos, fondeada a 3, retiro a 6.000. Consistencia 50 % con el adicional; "
                                     "la cuenta de 40 % se declara en LucidConsistencyPct y no está medida."),
    "LucidPro25K": ("Lucid Pro 25K", "Sin consistencia en la eval. Eval a 2 contratos, fondeada a 1."),
    "LucidPro50K": ("Lucid Pro 50K", "Sin consistencia en la eval. Eval a 4 contratos, fondeada a 1, retiro a 4.100."),
    "Mffu50K": ("MFFU Rapid EOD 50K", "Drawdown 2.000, objetivo 3.000, consistencia 30 %. Sin operar ±2 min de noticias Tier-1 en la fondeada."),
    "Mffu50KLadder": ("MFFU Rapid EOD 50K (escalera)", "La fondeada sube de 1 a 4 contratos por escalones de colchón."),
    "FundedNext25K": ("FundedNext Rapid Pro 25K", "Reglas aproximadas; sin texto de retiro propio."),
}
RULES = [
    ("regla:validacion", "Validación en tres períodos", "Una idea entra solo si funciona en IS, C24 y REAL sin re-optimizar."),
    ("regla:tres_casos", "Tres casos", "Toda cifra de cuentas se da con edge completo, −35 % y edge cero. No se prometen ingresos."),
    ("regla:barra_a_barra", "Simulación barra por barra", "Máquina de estados; un fill con lookahead dio un edge falso más de una vez."),
    ("regla:costos", "Costos", "$1,90 de comisión por contrato y 1 tick por lado. Estrés: +4 ticks."),
    ("regla:pre_registro", "Regla antes de calcular", "El criterio de un experimento se escribe y se commitea antes de correrlo."),
    ("regla:pausa", "Archivo de pausa", "Si existe pause_trading.txt en la carpeta de NinjaTrader, NQMaster no abre operaciones nuevas."),
]


def _first_para(text: str, limit: int = 420) -> str:
    for block in re.split(r"\n\s*\n", text):
        b = " ".join(l.strip() for l in block.strip().splitlines() if not l.startswith(("#", "|", "---", "```")))
        # fuera las marcas de Markdown; un guion bajo entre letras o números es parte de un nombre de archivo y se queda
        b = re.sub(r"[*`>\[\]]|(?<![A-Za-z0-9])_|_(?![A-Za-z0-9])", "", b).strip()
        if len(b) > 40:
            return b[:limit] + ("…" if len(b) > limit else "")
    return ""


def _title(text: str, fallback: str) -> str:
    m = re.search(r"^#\s+(.+)$", text, re.M)
    return (m.group(1).strip() if m else fallback)[:110]


def _mentions(text: str, names) -> list[str]:
    return [n for n in names if re.search(rf"(?<![A-Za-z0-9_]){re.escape(n)}(?![A-Za-z0-9_])", text)]


def build(reference: dict | None = None, campaign: dict | None = None, repo: Path = REPO) -> dict:
    nodes: dict[str, dict] = {}
    edges: dict[tuple, dict] = {}

    def node(id, kind, label, weight=1.0, data=None):
        nodes[id] = {"id": id, "kind": kind, "label": label, "weight": float(weight), "data": data}

    def edge(a, b, kind, w=1.0):
        if a in nodes and b in nodes and a != b:
            edges[(a, b, kind)] = {"src": a, "dst": b, "kind": kind, "weight": float(w)}

    node("sistema:NQMaster", "system", "NQMaster", 3.0, {"qué es": "Estrategia de NinjaTrader 8 para NQ / MNQ. Archivo único: NQMaster.cs.",
                                                        "operación": "RUNBOOK_OPERACION.md", "estado": "docs/ESTADO.md"})
    for pid, why in PROFILES.items():
        node(f"perfil:{pid}", "profile", pid, 2.0, {"detalle": why})
        edge("sistema:NQMaster", f"perfil:{pid}", "tiene perfil")
    mods = sorted((reference or {}).get("modules", {}))
    for m in mods:
        d = reference["modules"][m]
        best = d.get("REAL") or d.get("C24") or d.get("IS") or {}
        node(f"modulo:{m}", "module", m, 1.0 + min(2.0, (best.get("per_year") or 0) / 120.0),
             {k: {"operaciones": v["n"], "winrate": f"{v['wr'] * 100:.1f} %", "USD por operación": v["avg"], "profit factor": v["pf"]} for k, v in d.items()})
        edge("perfil:Ultra", f"modulo:{m}", "opera")
        edge("perfil:Custom", f"modulo:{m}", "puede operar", 0.4)
        if m not in WR70_OFF:
            edge("perfil:WR70Plus", f"modulo:{m}", "opera")
    for k, s in ((reference or {}).get("sets") or {}).items():
        node(f"datos:{k}", "data", f"{k} · {s['label']}", 1.6, {"desde": s["from"], "hasta": s["to"], "días hábiles": s["days"],
                                                               "total": (reference.get("total") or {}).get(k)})
        edge("sistema:NQMaster", f"datos:{k}", "se valida en")
    for pid, (firm, why) in PRESETS.items():
        node(f"preset:{pid}", "preset", f"{pid} · {firm}", 1.6, {"firma": firm, "reglas en NQMaster.cs": why, "guía": "docs/guia/reglas-prop.md"})
        edge("sistema:NQMaster", f"preset:{pid}", "tiene preset")
    for rid, label, why in RULES:
        node(rid, "rule", label, 1.4, {"regla": why})
        edge("sistema:NQMaster", rid, "se rige por")

    names = mods + list(PROFILES)
    firm_words = {"Lucid25K": ("Lucid Flex 25K", "Lucid25K"), "Lucid50K": ("Lucid Flex 50K", "Lucid50K"), "Lucid150K": ("Lucid Flex 150K", "Lucid150K", "150K"),
                  "LucidPro25K": ("Lucid Pro 25K", "LucidPro25K"), "LucidPro50K": ("Lucid Pro 50K", "LucidPro50K"), "Mffu50K": ("MFFU", "Mffu50K"),
                  "Mffu50KLadder": ("escalera", "Mffu50KLadder"), "FundedNext25K": ("FundedNext",)}

    def link_text(nid: str, text: str, kind_mod: str, kind_other: str) -> None:
        for m in _mentions(text, mods):
            edge(nid, f"modulo:{m}", kind_mod)
        for p in _mentions(text, list(PROFILES)):
            edge(nid, f"perfil:{p}", kind_other)
        for pid, words in firm_words.items():
            if any(w in text for w in words):
                edge(nid, f"preset:{pid}", kind_other)

    exp_dir = repo / "docs" / "experimentos"
    if exp_dir.is_dir():
        for p in sorted(exp_dir.glob("*.md")):
            text = p.read_text(encoding="utf-8", errors="replace")
            nid = f"experimento:{p.stem}"
            node(nid, "experiment", _title(text, p.stem), 1.5, {"archivo": f"docs/experimentos/{p.name}", "resumen": _first_para(text)})
            edge("regla:pre_registro", nid, "rige")
            link_text(nid, text, "mide", "trata de")
    desc = repo / "Conocimiento" / "Descartado"
    if desc.is_dir():
        for p in sorted(desc.glob("*.md")):
            text = p.read_text(encoding="utf-8", errors="replace")
            nid = f"descartado:{p.stem}"
            node(nid, "discarded", p.stem[:90], 1.2, {"archivo": f"Conocimiento/Descartado/{p.name}", "resumen": _first_para(text)})
            edge("regla:validacion", nid, "rechazó")
            link_text(nid, text, "se probó sobre", "trata de")
    mod_dir = repo / "Conocimiento" / "Modulos"
    if mod_dir.is_dir():
        for p in sorted(mod_dir.glob("*.md")):
            text = p.read_text(encoding="utf-8", errors="replace")
            hit = [m for m in mods if re.search(rf"(?<![A-Za-z0-9_]){re.escape(m)}(?![A-Za-z0-9_])", p.stem)]
            for m in hit:
                nodes[f"modulo:{m}"]["data"]["nota"] = f"Conocimiento/Modulos/{p.name}"
                nodes[f"modulo:{m}"]["data"]["descripción"] = _first_para(text, 300)
    if campaign and campaign.get("chosen"):
        ch = campaign["chosen"]
        c = campaign["candidates"].get(ch, {})
        node("decision:plaza", "decision", "Plaza elegida: " + ch.split(" | ")[0], 2.0,
             {"configuración": ch, "confirmada en T2": campaign.get("confirmed"), "edge −35 %, T1": (c.get("r") or {}).get("menos_35 | T1"),
              "fuente": campaign.get("source")})
        edge(campaign.get("experiment_node") or "experimento:12_cobro_rapido", "decision:plaza", "decidió")
        edge("decision:plaza", "preset:Lucid25K" if "Flex 25K" in ch else "sistema:NQMaster", "usa")
        edge("regla:tres_casos", "decision:plaza", "rige")
    return {"nodes": list(nodes.values()), "edges": list(edges.values())}
