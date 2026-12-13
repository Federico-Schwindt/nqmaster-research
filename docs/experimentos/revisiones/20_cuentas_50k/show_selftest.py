import json, sys
R = "/tmp/claude-0/s/213661026531/scratchpad/review_exp20"
for m in sys.argv[1:]:
    try: S = json.load(open(f"{R}/selftest_{m}.out"))
    except Exception as e: print(m, "sin salida todavía", e); continue
    print(m, "todos_ok", S["todos_ok"], "criticos_ok", S["criticos_ok"], "| fallan:", [k for k in "RKAEFOMLT" if not S[k]["ok"]])
    keep = ("difs", "max_dif", "comparaciones", "celdas", "compras", "con_objetivo_crecido", "max_dif_monto", "por_cuenta", "aprobadas", "quebradas")
    for k in "RKAEFOMLT": print("    ", k, S[k]["ok"], {q: w for q, w in S[k].items() if q in keep})
