"""Herramientas que lanzan procesos del repo: los tests, el verificador de la sesión en Sim y la paridad contra el Strategy Analyzer.

Cada una corre un comando fijo (lista de argumentos, sin shell) con un tiempo límite. No hay forma de pasar un comando arbitrario.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SETS = ("ultra_d4_mnq", "ultra_d4", "ultra6", "ultra_q", "ultra_final", "ultralean_final", "wr70plus_final")
MAX_OUT = 6000


def _run(argv: list[str], cwd: Path, timeout: int, env_extra: dict | None = None) -> dict:
    env = dict(os.environ)
    env.update(env_extra or {})
    env["PYTHONPATH"] = str(REPO) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    t0 = time.time()
    try:
        r = subprocess.run(argv, cwd=str(cwd), capture_output=True, text=True, timeout=timeout, env=env, shell=False,
                           encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"Pasó el tiempo límite de {timeout} s."}
    except OSError as e:
        return {"ok": False, "error": str(e)}
    out = (r.stdout or "") + (("\n" + r.stderr) if r.stderr else "")
    return {"ok": r.returncode == 0, "codigo_salida": r.returncode, "segundos": round(time.time() - t0, 1),
            "salida": out[-MAX_OUT:], "cortada": len(out) > MAX_OUT}


def correr_tests() -> dict:
    """Tests del repo (sin el SHA-256 de los datos). Sin mono / mcs se saltean los de C#: eso no alcanza para pedir F5."""
    res = _run([sys.executable, "-W", "ignore", "-m", "unittest", "discover", "-s", "tests", "-t", "."], REPO, 900, {"NQ_TESTS_RAPIDO": "1"})
    tail = res.get("salida", "").strip().splitlines()[-3:]
    res["resumen"] = " | ".join(x for x in tail if x.strip())
    return res


def verificar_sesion(cuenta: str = "", dias: int = 3) -> dict:
    """python -m nqpanel verificar: revisa punto por punto la telemetría de la primera sesión en Sim. No cambia nada."""
    argv = [sys.executable, "-m", "nqpanel", "verificar", "--dias", str(max(0, int(dias)))]
    if cuenta:
        argv += ["--cuenta", cuenta]
    return _run(argv, REPO, 300)


def chequear_paridad(csv: str, conjunto: str = "ultra_d4_mnq") -> dict:
    """Paridad NinjaTrader contra la investigación: research/mine/parity_check.py sobre un export de operaciones del Strategy Analyzer."""
    p = Path(csv).expanduser()
    if p.suffix.lower() != ".csv" or not p.is_file():
        return {"ok": False, "error": f"No encuentro el CSV {p} (export de la pestaña Trades del Strategy Analyzer)."}
    if conjunto not in SETS:
        return {"ok": False, "error": f"Conjunto desconocido: {conjunto}. Válidos: {', '.join(SETS)}."}
    if not (REPO / "research" / "data").is_dir():
        return {"ok": False, "error": "Faltan los datos de investigación (research/data). En la PC: python tools/restore_data.py, o correr la paridad en la nube."}
    return _run([sys.executable, "parity_check.py", str(p.resolve()), "--set", conjunto], REPO / "research" / "mine", 1800)
