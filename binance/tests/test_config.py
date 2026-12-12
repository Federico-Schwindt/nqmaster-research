"""Carga del .env y envolvente de seguimiento."""
from __future__ import annotations

import os

import numpy as np

from helix import config
from helix.research import report


def test_dotenv_loads_without_overriding(tmp_path, monkeypatch):
    f = tmp_path / ".env"
    f.write_text('# comentario\nHELIX_T_A=uno\nHELIX_T_B="dos"\n\nlinea sin igual\nHELIX_T_C = tres \n')
    monkeypatch.setenv("HELIX_T_A", "ya-definida")
    monkeypatch.delenv("HELIX_T_B", raising=False)
    monkeypatch.delenv("HELIX_T_C", raising=False)
    config.load_dotenv(f)
    try:
        assert os.environ["HELIX_T_A"] == "ya-definida"          # el entorno manda sobre el archivo
        assert os.environ["HELIX_T_B"] == "dos" and os.environ["HELIX_T_C"] == "tres"
    finally:
        os.environ.pop("HELIX_T_B", None)
        os.environ.pop("HELIX_T_C", None)


def test_tests_never_read_the_real_dotenv(tmp_path, monkeypatch):
    assert os.environ.get("HELIX_NO_DOTENV") == "1"
    fake = tmp_path / ".env"
    fake.write_text("HELIX_T_SECRET=no-debe-cargarse\n")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    config.load_dotenv()                                         # sin ruta: respeta HELIX_NO_DOTENV
    assert "HELIX_T_SECRET" not in os.environ


def test_envelope_separates_edge_from_no_edge_only_slowly():
    rng = np.random.default_rng(5)
    T = 900
    edge = rng.normal(0.0008, 0.012, T)                          # Sharpe bruto ~1,3
    parts = np.vstack([edge, np.zeros(T), np.full(T, 0.0003)])
    ev = report.envelope(parts, horizons=(30, 365), n=800, seed=3)
    h30, h365 = ev["horizons"]["30"], ev["horizons"]["365"]
    for h in (h30, h365):
        for case in ("completo", "cero"):
            c = h[case]
            assert c["p5"] <= c["p50"] <= c["p95"] and 0.0 <= c["prob_neg"] <= 1.0 and c["dd_p5"] <= c["dd_p50"] <= 0.0
        assert h["completo"]["p50"] > h["cero"]["p50"]           # el edge mueve la mediana
    assert abs(h365["cero"]["p50"] - (-0.0003 * 365)) < 0.06     # sin edge la mediana es el costo acumulado
    # a 30 días casi no se distinguen; a un año, bastante más
    assert h30["cero_supera_mediana_completo"] > h365["cero_supera_mediana_completo"]
    assert h30["cero_supera_mediana_completo"] > 0.25
    net = edge - 0.0003
    sharpe = net.mean() / net.std(ddof=1) * np.sqrt(365)
    assert abs(ev["years_to_t2"] - (2 / sharpe) ** 2) < 1e-6
