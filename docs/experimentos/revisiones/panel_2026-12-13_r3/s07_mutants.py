# ARCHIVADO (revisión r3, 2026-12-13). Corre contra una foto del commit revisado, no contra el árbol de trabajo:
#   mkdir snap && git archive b0e1f9d | tar -x -C snap     (en esta carpeta)
# Las funciones que prueba s08 (TeleFlat / TeleVirtual por reloj) se reemplazaron el 13-dic; su sucesor es
# tests/test_telemetry.py::TelemetryMono.test_virtual_mark_on_timelines.
"""Revert each fix in a scratch COPY of the commit (snap/ -> mut/) and see whether the tests notice. Nothing in the repo is touched."""
import shutil, subprocess, sys, os
from pathlib import Path
HERE = Path(__file__).parent
SNAP, MUT = HERE / "snap", HERE / "mut"

M = [  # (name, file, old, new, tests to run)
 ("M01 sin filtro de nombre de archivo", "nqpanel/ingest.py", "if not TELE_NAME_RE.match(p.name):", "if False:", "tests.test_panel.Ingest"),
 ("M02 sin dedupe entre archivos", "nqpanel/ingest.py", "        if other > here:\n            return False", "        if False:\n            return False", "tests.test_panel.Ingest"),
 ("M03 except por línea = Exception (tele)", "nqpanel/ingest.py", "except DATA_ERRORS:        # una línea rara", "except Exception:        # una línea rara", "tests.test_panel.Ingest"),
 ("M04 except de archivo = OSError (tele)", "nqpanel/ingest.py", "except Exception as e:             # disco o base ocupados", "except OSError as e:             # disco o base ocupados", "tests.test_panel.Ingest"),
 ("M05 batch sin rollback", "nqpanel/store.py", "                if not self._defer:\n                    self._db.rollback()\n                raise", "                if not self._defer:\n                    self._db.commit()\n                raise", "tests.test_panel.Ingest"),
 ("M06 acct no-texto aceptada", "nqpanel/ingest.py", 'if not isinstance(o, dict) or not isinstance(o.get("acct") or "", str):', "if not isinstance(o, dict):", "tests.test_panel.Ingest"),
 ("M07 fill hist no pasa a virtual", "nqpanel/ingest.py", 'if o.get("hist") is True:              # entrada tomada', "if False:              # entrada tomada", "tests.test_panel"),
 ("M08 set_pause sin chequeo de enlace", "nqpanel/ingest.py", "if p.is_symlink():                    # un enlace", "if False:                    # un enlace", "tests.test_panel.Ingest"),
 ("M09 set_pause con open 'w'", "nqpanel/ingest.py", 'with open(p, "x", encoding="utf-8") as f:', 'with open(p, "w", encoding="utf-8") as f:', "tests.test_panel.Ingest"),
 ("M10 migración: gemelas no se miran", "nqpanel/store.py", 'missing = ("NOT EXISTS (SELECT 1 FROM trades t WHERE t.account IS o.account AND t.sig IS o.sig AND t.in_et IS o.in_et AND t.out_et IS o.out_et "\n                           "AND t.qty IS o.qty AND t.in_px IS o.in_px AND t.out_px IS o.out_px)")', 'missing = "1"', "tests.test_panel.Migration"),
 ("M11 stats.update(snap) quitado (tele)", "nqpanel/ingest.py", "                stats.update(snap)             # lo contado de este archivo se deshizo junto con el lote\n", "", "tests.test_panel"),
 ("M12 except de archivo = OSError (logs)", "nqpanel/ingest.py", "            except Exception as e:\n                stats.update(snap)", "            except OSError as e:\n                stats.update(snap)", "tests.test_panel"),
 ("M13 except por línea = Exception (logs)", "nqpanel/ingest.py", "                        except DATA_ERRORS:\n                            stats[\"bad\"] += 1", "                        except Exception:\n                            stats[\"bad\"] += 1", "tests.test_panel"),
 ("M14 DATA_ERRORS sin los de sqlite", "nqpanel/ingest.py", "               sqlite3.IntegrityError, sqlite3.DataError, sqlite3.InterfaceError, sqlite3.ProgrammingError)", "               )", "tests.test_panel"),
 ("M15 pause_seen: sin corregir reloj atrás", "nqpanel/overview.py", "not 0 <= now - seen <= 20_000", "now - seen > 20_000", "tests.test_panel tests.test_panel_api"),
 ("M16 pause_seen: sin tope de 20 s", "nqpanel/overview.py", "not 0 <= now - seen <= 20_000", "True", "tests.test_panel tests.test_panel_api"),
 ("M17 opened sin mirar posición/foto", "nqpanel/dayplan.py", 'if ev == "fill" and (held or ts >= a["state_ts"])', 'if ev == "fill"', "tests.test_panel.DayPlan"),
 ("M18 opened mira también logs de texto", "nqpanel/dayplan.py", "AND src LIKE 't:%' AND ev IN", "AND ev IN", "tests.test_panel.DayPlan"),
 ("M19 'abierta' fuera de armed", "nqpanel/dayplan.py", '("pendiente", "en ventana", "abierta", "operó"', '("pendiente", "en ventana", "operó"', "tests.test_panel.DayPlan"),
 ("M20 posicion sin pedir 2 fotos", "nqpanel/guard.py", ' and (a.get("pos_mismatch_n") or 0) >= 2:', ":", "tests.test_panel.Guard"),
 ("M21 sin_senal: held con spos", "nqpanel/guard.py", 'held = bool(a.get("pos"))  ', 'held = bool(a.get("pos") or a.get("spos"))  ', "tests.test_panel.Guard"),
 ("M22 inactive con spos", "nqpanel/metrics.py", '"inactive": bool(s) and not pos and (now', '"inactive": bool(s) and not pos and not spos and (now', "tests.test_panel"),
 ("M23 alerta archivo_pausa quitada", "nqpanel/guard.py", "if saved is not None and pause_name_error(saved):", "if False:", "tests.test_panel tests.test_panel_api"),
 ("M24 load() sin volver al de fábrica", "nqpanel/settings.py", 'if pause_name_error(s["pause_file"]):', "if False:", "tests.test_panel tests.test_panel_api"),
 ("M25 migración: ids no se conservan", "nqpanel/store.py", "WHERE o.id NOT IN (SELECT id FROM trades) AND {missing}", "WHERE 0", "tests.test_panel.Migration"),
 ("M26 TeleFlat sin el max con teleExitAt (C#)", "NQMaster.cs", "teleRealFrom = teleExitAt > n ? teleExitAt : n;", "teleRealFrom = n;", "tests.test_telemetry tests.test_cs_mono tests.test_cs_static"),
 ("M27 TeleVirtual invertido (C#)", "NQMaster.cs", "return entryTime <= teleLiveAt || entryTime < teleRealFrom;", "return entryTime <= teleLiveAt && entryTime < teleRealFrom;", "tests.test_telemetry"),
 ("M28 TeleFlat no se llama desde OnPositionUpdate, sí desde OnBarUpdate (C#, equivalente funcional distinto)", "NQMaster.cs", "TeleFlat(marketPosition);\t// panel telemetry: first flat moment in real time", "", "tests.test_telemetry"),
 ("M29 foreign: margen quitado", "nqpanel/guard.py", ' and a["state_ts"] >= (live.get("pause_seen") or 0) + PAUSE_ACK_S * 1000:', ":", "tests.test_panel tests.test_panel_api"),
 ("M30 'apagado hoy' quitado", "nqpanel/dayplan.py", "        elif gated:\n", "        elif False:\n", "tests.test_panel.DayPlan"),
 ("M31 fill de la demo sin hist", "nqpanel/demo.py", "px=pin, hist=False)", "px=pin)", "tests.test_panel"),
]
only = sys.argv[1:]
for name, f, old, new, tests in M:
    if only and not any(name.startswith(o) for o in only):
        continue
    shutil.rmtree(MUT, True)
    shutil.copytree(SNAP, MUT, ignore=shutil.ignore_patterns("__pycache__", "state", "state_demo"))
    p = MUT / f
    src = p.read_text(encoding="utf-8-sig")
    if src.count(old) < 1:
        print(f"{name}: PATRÓN NO ENCONTRADO"); continue
    p.write_text(src.replace(old, new, 1), encoding="utf-8")
    r = subprocess.run([sys.executable, "-W", "ignore", "-m", "unittest", *tests.split()], cwd=MUT, capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    tail = r.stderr.strip().splitlines()
    fails = [l.split(" ")[1] for l in tail if l.startswith(("FAIL:", "ERROR:"))]
    print(f"{name}: {'DETECTADO' if r.returncode else 'SOBREVIVE (ningún test lo nota)'} {tail[-1] if tail else ''} {fails[:4]}")
shutil.rmtree(MUT, True)
