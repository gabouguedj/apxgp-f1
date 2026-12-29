# -*- coding: utf-8 -*-
"LES VARIANTES D'UN CIRCUIT ."
import os
RAC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _v(famille, base, jeu, trace, m, garde, affiche, version): return {"famille": famille, "base": base, "jeu": jeu, "trace": trace, "longueur_m": float(m), "garde": garde, "affiche": affiche, "version": version}
N, P, W = "Nurburgring", "Paul Ricard", "Watkins Glen International"

VARIANTES = {
    "nurburgring_sprint": _v("nurburgring_gp", "nurburgring_gp", N, "Sprint", 3629, "Nurburgring Sprint", "Nürburgring Sprint", "Sprint"),
    "nordschleife": _v("nurburgring_gp", "nurburgring_24h", N, "Nordschleife", 20832, "Nordschleife", "Nordschleife", "Nordschleife"),
    "suzuka_est": _v("suzuka", "suzuka", "Suzuka", "East", 2243, "Suzuka Est", "Suzuka, côté est", "Côté est"),
    "suzuka_ouest": _v("suzuka", "suzuka", "Suzuka", "West", 3466, "Suzuka Ouest", "Suzuka, côté ouest", "Côté ouest"),
    "paul_ricard_1c": _v("paul_ricard", "paul_ricard", P, "Layout 1C-V2", 5842, "Paul Ricard 1C", "Paul Ricard, avec chicane", "Avec chicane"),
    "paul_ricard_3a": _v("paul_ricard", "paul_ricard", P, "Layout 3A", 3793, "Paul Ricard 3A", "Paul Ricard court", "Court"),
    "paul_ricard_3c": _v("paul_ricard", "paul_ricard_1c", P, "Layout 3C", 3841, "Paul Ricard 3C", "Paul Ricard court, avec chicane", "Court, chicane"),
    "watkins_glen_boucle": _v("watkins_glen", "watkins_glen", W, "GP Inner Loop", 5552, "Watkins Glen Boucle", "Watkins Glen, avec chicane", "Avec chicane"),
    "watkins_glen_court": _v("watkins_glen", "watkins_glen", W, "Short", 3907, "Watkins Glen Court", "Watkins Glen court", "Court"),
    "watkins_glen_court_boucle": _v("watkins_glen", "watkins_glen_boucle", W, "Short Inner Loop", 3943, "Watkins Glen Court Boucle", "Watkins Glen court, avec chicane", "Court, chicane"),
    "fuji_court": _v("fuji", "fuji", "Fuji Speedway", "GP Short", 4526, "Fuji Court", "Fuji, sans Dunlop", "Sans Dunlop"),
    "brands_hatch_indy": _v("brands_hatch", "brands_hatch", "Brands Hatch", "Indy", 1944, "Brands Hatch Indy", "Brands Hatch Indy", "Indy"),
    "austin_national": _v("austin", "austin", "Circuit Of The Americas", "National", 3702, "Austin National", "Austin National", "National"),
    "donington_national": _v("donington", "donington", "Donington Park", "National", 3149, "Donington National", "Donington National", "National"),
    "oulton_fosters": _v("oulton_park", "oulton_park", "Oulton Park", "Fosters", 2662, "Oulton Fosters", "Oulton Park Fosters", "Fosters"),
    "red_bull_ring_national": _v("red_bull_ring", "red_bull_ring", "Red Bull Ring", "National", 2336, "Red Bull Ring National", "Red Bull Ring National", "National"),
}

COURT = {"suzuka_est": "Est", "suzuka_ouest": "Ouest", "paul_ricard": "Complet", "paul_ricard_1c": "+ chicane", "paul_ricard_3c": "+ chicane", "watkins_glen_boucle": "+ chicane", "watkins_glen_court_boucle": "+ chicane"}

VERSION = {"nurburgring_gp": "Grand Prix", "nurburgring_24h": "24 Heures", "suzuka": "Grand Prix", "paul_ricard": "Sans chicane", "watkins_glen": "Grand Prix", "fuji": "Grand Prix", "brands_hatch": "Grand Prix", "austin": "Grand Prix", "donington": "Grand Prix", "oulton_park": "International", "red_bull_ring": "Grand Prix"}
FAMILLE = {"nurburgring_24h": "nurburgring_gp", **{c: v["famille"] for c, v in VARIANTES.items()}}
ORDRE = ("nurburgring_gp", "nurburgring_sprint", "nordschleife", "nurburgring_24h")
TOL = 0.003
def _s(x): return "".join(c for c in str(x).lower() if c.isalnum())
_NOMS = {}
for _c, _x in VARIANTES.items():
    for _n in (_c, _x["garde"], _x["affiche"], _x["jeu"] + _x["trace"]): _NOMS[_s(_n)] = _c
def variante(nom, longueur_m=None, table=()):
    """La clé de la variante, ou None si ce n'en est pas une. Avec la longueur : le tracé le PLUS PROCHE parmi tous ceux de ce circuit (table : ceux d'avant), à 0,3 % près."""
    n = _s(nom).strip(); L = float(longueur_m or 0); q = _NOMS.get(n)
    if q: return q if not L or abs(VARIANTES[q]["longueur_m"] - L) <= TOL * VARIANTES[q]["longueur_m"] else None
    if not n or not L: return None
    C = [(abs(x["longueur_m"] - L), c) for c, x in VARIANTES.items() if n == _s(x["jeu"]) and abs(x["longueur_m"] - L) <= TOL * x["longueur_m"]]
    if not C: return None
    d, c = min(C); return None if any(_s(j) == n and abs(l - L) < d for j, l, _ in table) else c
def pretes(racine=None):
    """Les variantes que le coach connaît déjà (leur fiche est faite)."""
    R = racine or os.path.join(RAC, "circuits"); return [c for c in VARIANTES if os.path.exists(os.path.join(R, c, "IDEAL_VIRAGES.json"))]
def mesurees(racine=None): R = racine or os.path.join(RAC, "circuits"); return [c for c in VARIANTES if os.path.exists(os.path.join(R, c, "TOUR_IA100.json"))]
def famille(c): return FAMILLE.get(c, c)
def rang(c): return (ORDRE.index(c) if c in ORDRE else 0 if c not in VARIANTES else 1 + list(VARIANTES).index(c))
if __name__ == "__main__":
    for c, x in VARIANTES.items(): print("%-26s %-28s %-17s %6d m  %-34s %s" % (c, x["jeu"], x["trace"], x["longueur_m"], x["affiche"], "prête" if c in pretes() else "mesurée" if c in mesurees() else ""))
