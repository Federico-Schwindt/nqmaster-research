import sys; sys.path.insert(0, "/home/user/nqmaster-research/research/mine")
import objective as O, numpy as np
P = O.P; days, M, FU, PER = O.setup()
FL, FC, fp = FU.tiers(0.0, "MFFU50K", (1, 2000, 0, 4100, 0)); print("fp real", fp); print("FF", P.FIRMS["MFFU50K"].get("FF")); print("eval dll", P.FIRMS["MFFU50K"].get("dll"), P.FIRMS["MFFU50K"].get("hard"))
