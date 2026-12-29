# -*- coding: utf-8 -*-
'LE LEST :'
import json, os, statistics as st
ICI = os.path.dirname(os.path.abspath(__file__)); MES = os.path.join(ICI, "MESURES_NIVEAUX.json"); _c = {}

PLANS = {"_lourd": {"0.90": 0, "0.80": 50, "0.70": 100, "0.60": 200, "0.50": 300, "0.30": 400, "0.20": 600}, "_lest": {"0.90": 0, "0.80": 50, "0.60": 100, "0.40": 200}}
MAXI_KG = 600
def _temps(L): L = [x[0] for x in L]; L = [t for t in L if t < 1.06 * min(L)] if L else []; return st.median(L) if len(L) >= 3 else None
def courbe():
    """[(kilos, rapport de temps)] croissant ; la course faite avec l'IA la plus faible passe avant l'autre."""
    try: k = os.stat(MES).st_mtime_ns
    except OSError: return [(0, 1.0)]
    if _c.get("k") != k:
        M = json.load(open(MES, encoding="utf-8")); P = [(0, 1.0)]
        for suf, plan in PLANS.items():
            F = (M.get("imola" + suf) or {}).get("forces", {}); t0 = _temps(F.get("0.90", {}).get("tours", []))
            if not t0: continue
            for e, kg in plan.items():
                t = _temps(F.get(e, {}).get("tours", []))
                if kg and kg <= MAXI_KG and t and t / t0 > P[-1][1] and kg > P[-1][0]: P.append((kg, t / t0))
            if len(P) >= 3: break
        _c.update(k=k, P=P)
    return _c["P"]
def effet(kg):
    """Combien de fois plus lente avec ce lest (1.0 sans lest)."""
    P = courbe()
    for (a, x), (b, y) in zip(P, P[1:]):
        if kg <= b: return x + (y - x) * (kg - a) / (b - a)
    return P[-1][1]
def pour(rapport):
    """Les kilos qui rendent l'IA « rapport » fois plus lente ; au plus le lest maximal."""
    P = courbe()
    if rapport <= 1: return 0
    for (a, x), (b, y) in zip(P, P[1:]):
        if rapport <= y: return int(round(a + (b - a) * (rapport - x) / (y - x)))
    return P[-1][0]
if __name__ == "__main__": print(courbe(), [(r, pour(r), round(effet(pour(r)), 4)) for r in (1.0, 1.01, 1.03, 1.06, 1.1, 1.2)])
