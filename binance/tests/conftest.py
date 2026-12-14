"""Datos sintéticos para los tests: no dependen de la descarga de Binance ni tocan el estado real."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["HELIX_NO_DOTENV"] = "1"                     # los tests nunca leen binance/.env (ahí viven las claves reales)
os.environ.setdefault("HELIX_STATE_DIR", tempfile.mkdtemp(prefix="helix_test_state_"))

HOUR = 3_600_000
T_START = int(np.datetime64("2023-01-01", "ms").astype("int64"))
DAYS = 520
SYMS = ["BTCUSDT", "ETHUSDT"] + [f"AA{i:02d}USDT" for i in range(12)]
DELISTED, DELIST_DAY = "AA11USDT", 300


def make_data(root: Path, seed: int, cut_day: int | None = None, base: dict | None = None) -> dict:
    """Escribe velas 1 h y funding. Con `cut_day` y `base`, copia `base` hasta ese día y cambia el futuro."""
    rng = np.random.default_rng(seed)
    (root / "um_1h").mkdir(parents=True, exist_ok=True)
    (root / "um_funding").mkdir(parents=True, exist_ok=True)
    T = DAYS * 24
    t = T_START + HOUR * np.arange(T, dtype="int64")
    out = {}
    for k, s in enumerate(SYMS):
        vol = 0.006 + 0.002 * (k % 5)
        r = rng.normal(0.00002 * (k % 3 - 1), vol, T)
        c = 100.0 * (1 + k) * np.exp(np.cumsum(r))
        if base is not None and cut_day is not None:
            n = cut_day * 24
            c[:n] = base[s]["c"][:n]
            c[n:] = c[n - 1] * np.exp(np.cumsum(r[n:]))
        o = np.concatenate([[c[0]], c[:-1]])
        h, l = np.maximum(o, c) * (1 + 0.001), np.minimum(o, c) * (1 - 0.001)
        qv = (1e6 * (len(SYMS) - k)) * (1 + 0.3 * rng.random(T))
        if base is not None and cut_day is not None:
            qv[:cut_day * 24] = base[s]["qv"][:cut_day * 24]
        n_ok = DELIST_DAY * 24 if s == DELISTED else T
        np.savez_compressed(root / "um_1h" / f"{s}.npz", t=t[:n_ok], o=o[:n_ok], h=h[:n_ok], l=l[:n_ok], c=c[:n_ok],
                            v=qv[:n_ok] / c[:n_ok], qv=qv[:n_ok], n=np.ones(n_ok), tbq=qv[:n_ok] / 2)
        ft = t[::8]
        rate = rng.normal(0.0001, 0.0003, len(ft))
        if base is not None and cut_day is not None:
            m = cut_day * 3
            rate[:m] = base[s]["rate"][:m]
        fk = ft < t[n_ok - 1]
        np.savez_compressed(root / "um_funding" / f"{s}.npz", t=ft[fk], hours=np.full(fk.sum(), 8.0), rate=rate[fk])
        out[s] = {"c": c, "qv": qv, "rate": rate}
    return out


@pytest.fixture(scope="session")
def data_dirs(tmp_path_factory):
    a = tmp_path_factory.mktemp("data_a")
    b = tmp_path_factory.mktemp("data_b")
    base = make_data(a, seed=1)
    make_data(b, seed=2, cut_day=400, base=base)        # idéntico hasta el día 400, otro futuro después
    return a, b


END = str(np.datetime64(T_START + DAYS * 24 * HOUR, "ms"))[:10]


@pytest.fixture(scope="session")
def panels(data_dirs):
    from helix.research.steps import build_steps
    a, b = data_dirs
    return build_steps(end=END, data_dir=a, cache=False), build_steps(end=END, data_dir=b, cache=False)


@pytest.fixture()
def store(tmp_path):
    from helix.store import Store
    s = Store(tmp_path / "t.sqlite")
    yield s
    s.close()
