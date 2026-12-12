"""Descarga del archivo público de Binance (data.binance.vision).

Fuente oficial y gratuita: velas y funding de futuros USDⓈ-M y spot, incluidos
los símbolos ya delistados (sin sesgo de supervivencia). Los .zip se leen en
memoria, nunca se extraen al disco, y se guarda un .npz por símbolo.

    python -m helix.data.archive --market um --kind klines --interval 1h
    python -m helix.data.archive --market um --kind funding
    python -m helix.data.archive --market spot --kind klines --interval 1h --symbols BTCUSDT,ETHUSDT
"""
from __future__ import annotations

import argparse
import io
import re
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from ..config import DATA_DIR

BUCKET = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
BASE = "https://data.binance.vision"
PREFIX = {"um": "data/futures/um", "spot": "data/spot"}
_local = threading.local()


def _session() -> requests.Session:
    s = getattr(_local, "s", None)
    if s is None:
        s = requests.Session()
        _local.s = s
    return s


def _get(url: str, tries: int = 5, timeout: int = 60) -> bytes | None:
    """GET con reintentos. Devuelve None en 404."""
    err = None
    for k in range(tries):
        try:
            r = _session().get(url, timeout=timeout)
            if r.status_code == 404:
                return None
            if r.status_code == 200:
                return r.content
            err = f"HTTP {r.status_code}"
        except requests.RequestException as e:  # red: reintenta
            err = repr(e)
        time.sleep(1.5 * (k + 1))
    raise RuntimeError(f"{url}: {err}")


def _list(prefix: str, delimiter: str = "") -> tuple[list[str], list[str]]:
    """Lista el bucket (paginado). Devuelve (claves, prefijos comunes)."""
    keys, prefixes, marker = [], [], ""
    while True:
        url = f"{BUCKET}?prefix={prefix}" + (f"&delimiter={delimiter}" if delimiter else "")
        if marker:
            url += f"&marker={marker}"
        x = (_get(url) or b"").decode()
        keys += re.findall(r"<Key>([^<]+)</Key>", x)
        prefixes += re.findall(r"<Prefix>([^<]+)</Prefix>", x)[1:] if delimiter else []
        if "<IsTruncated>true</IsTruncated>" not in x:
            break
        nm = re.findall(r"<NextMarker>([^<]+)</NextMarker>", x)
        marker = nm[0] if nm else (keys[-1] if keys else "")
        if not marker:
            break
    return keys, prefixes


def list_symbols(market: str, kind: str = "klines") -> list[str]:
    base = f"{PREFIX[market]}/monthly/{'klines' if kind == 'klines' else 'fundingRate'}/"
    _, prefixes = _list(base, "/")
    out = sorted({p[len(base):].strip("/") for p in prefixes})
    return [s for s in out if s]


def _read_zip_csv(blob: bytes) -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        name = z.namelist()[0]
        raw = z.read(name)
    df = pd.read_csv(io.BytesIO(raw), header=None, low_memory=False)
    if isinstance(df.iloc[0, 0], str) and not str(df.iloc[0, 0]).lstrip("-").isdigit():
        df = df.iloc[1:]
    return df


def _klines(symbol: str, market: str, interval: str, out: Path, since: str) -> tuple[str, int]:
    prefix = f"{PREFIX[market]}/monthly/klines/{symbol}/{interval}/"
    keys, _ = _list(prefix)
    zips = sorted(k for k in keys if k.endswith(".zip"))
    zips = [k for k in zips if k[-11:-4] >= since]
    parts = []
    for k in zips:
        blob = _get(f"{BASE}/{k}")
        if not blob:
            continue
        df = _read_zip_csv(blob).iloc[:, [0, 1, 2, 3, 4, 5, 7, 8, 10]].astype("float64")
        parts.append(df.to_numpy())
    if not parts:
        return symbol, 0
    a = np.concatenate(parts)
    t = a[:, 0].astype("int64")
    t = np.where(t > 10**14, t // 1000, t)             # spot pasó a microsegundos en 2025
    order = np.argsort(t, kind="stable")
    t, a = t[order], a[order]
    keep = np.concatenate([[True], np.diff(t) > 0])
    t, a = t[keep], a[keep]
    np.savez_compressed(out / f"{symbol}.npz", t=t, o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4],
                        v=a[:, 5], qv=a[:, 6], n=a[:, 7], tbq=a[:, 8])
    return symbol, len(t)


def _funding(symbol: str, out: Path, since: str) -> tuple[str, int]:
    prefix = f"{PREFIX['um']}/monthly/fundingRate/{symbol}/"
    keys, _ = _list(prefix)
    zips = sorted(k for k in keys if k.endswith(".zip"))
    zips = [k for k in zips if k[-11:-4] >= since]
    parts = []
    for k in zips:
        blob = _get(f"{BASE}/{k}")
        if not blob:
            continue
        parts.append(_read_zip_csv(blob).iloc[:, [0, 1, 2]].astype("float64").to_numpy())
    if not parts:
        return symbol, 0
    a = np.concatenate(parts)
    order = np.argsort(a[:, 0], kind="stable")
    a = a[order]
    np.savez_compressed(out / f"{symbol}.npz", t=a[:, 0].astype("int64"), hours=a[:, 1], rate=a[:, 2])
    return symbol, len(a)


def run(market: str, kind: str, interval: str, symbols: list[str] | None, workers: int,
        since: str = "2019-09", pattern: str = r"^[A-Z0-9]+USDT$", skip_existing: bool = True) -> dict:
    name = f"{market}_{interval}" if kind == "klines" else f"{market}_funding"
    out = DATA_DIR / name
    out.mkdir(parents=True, exist_ok=True)
    syms = symbols or [s for s in list_symbols(market, kind) if re.match(pattern, s)]
    if skip_existing:
        syms = [s for s in syms if not (out / f"{s}.npz").exists()]
    print(f"{name}: {len(syms)} símbolos a bajar -> {out}", flush=True)
    done, rows, fails = 0, 0, []
    t0 = time.time()
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(_klines, s, market, interval, out, since) if kind == "klines"
                else ex.submit(_funding, s, out, since): s for s in syms}
        for f in as_completed(futs):
            s = futs[f]
            try:
                _, n = f.result()
                rows += n
            except Exception as e:  # se registra y sigue; se reintenta al volver a correr
                fails.append((s, repr(e)[:200]))
            done += 1
            if done % 25 == 0 or done == len(syms):
                print(f"  {done}/{len(syms)}  filas {rows:,}  fallos {len(fails)}  {time.time() - t0:.0f}s", flush=True)
    for s, e in fails:
        print("FALLO", s, e, flush=True)
    return {"symbols": len(syms), "rows": rows, "fails": fails}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--market", choices=["um", "spot"], default="um")
    ap.add_argument("--kind", choices=["klines", "funding"], default="klines")
    ap.add_argument("--interval", default="1h")
    ap.add_argument("--symbols", default="")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--since", default="2019-09")
    ap.add_argument("--refresh", action="store_true", help="vuelve a bajar lo que ya está")
    a = ap.parse_args(argv)
    syms = [s.strip().upper() for s in a.symbols.split(",") if s.strip()] or None
    r = run(a.market, a.kind, a.interval, syms, a.workers, a.since, skip_existing=not a.refresh)
    return 1 if r["fails"] else 0


if __name__ == "__main__":
    sys.exit(main())
