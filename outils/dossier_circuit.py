# -*- coding: utf-8 -*-
'NOM DONNÉ PAR LE JEU -> DOSSIER DU CIRCUIT .'
import functools, os, sys
RAC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.dirname(os.path.abspath(__file__))); import variantes as VA
TABLE = [("Imola", 4909, "imola"), ("Monza", 5793, "monza"), ("Circuit de Spa Francorchamps", 7004, "spa"), ("Circuit Of The Americas", 5515, "austin"), ("Suzuka", 5807, "suzuka"), ("Red Bull Ring", 4318, "red_bull_ring"),
         ("Paul Ricard", 5770, "paul_ricard"), ("Nurburgring", 5148, "nurburgring_gp"), ("Nurburgring", 20832, "nurburgring_nordschleife"), ("Nurburgring", 25947, "nurburgring_24h"), ("Laguna Seca", 3602, "laguna_seca"), ("Watkins Glen International", 5435, "watkins_glen"),
         ("Mount Panorama", 6213, "mount_panorama"), ("Fuji Speedway", 4549, "fuji"), ("Brands Hatch", 3916, "brands_hatch"), ("Sebring International Raceway", 5954, "sebring"), ("Road Atlanta", 4088, "road_atlanta"),
         ("Donington Park", 4020, "donington"), ("Kyalami", 4522, "kyalami"), ("Oulton Park", 4333, "oulton_park")]
@functools.lru_cache(maxsize=None)
def _s(x): return "".join(c for c in str(x).lower() if c.isalnum())
def dossier(nom, longueur_m=None, racine=None, tolerance=0.003):
    """Le nom du dossier dans circuits\\, seulement s'il existe ; None sinon."""
    try:
        n = _s(nom).strip(); R = racine or os.path.join(RAC, "circuits"); L = float(longueur_m or 0); v = variante(nom, longueur_m)
        if v: return v if os.path.isdir(os.path.join(R, v)) else None
        if n in VA._NOMS: return None
        C = [(abs(l - L), d) for j, l, d in TABLE if n and (n == _s(j) or n == _s(d) or n.startswith(_s(j)) or _s(d) == n) and (not L or abs(l - L) <= tolerance * l)]
        C = [d for _, d in (sorted(C) if L else sorted(C, key=lambda x: _s(x[1]) != n)) if os.path.isdir(os.path.join(R, d))]
        return C[0] if C else None
    except Exception: return None
def variante(nom, longueur_m=None): return VA.variante(nom, longueur_m, [q for q in TABLE if q[2] != "nurburgring_nordschleife"])
def longueur(d): return next((l for _, l, c in TABLE if c == d), 0) or VA.VARIANTES.get(d, {}).get("longueur_m", 0)
def nom_trace(nom, longueur_m):
    """Le nom gardé dans ses statistiques. Le jeu appelle « Nurburgring » le petit et le grand : le grand devient « Nurburgring 24h », sinon ses tours et ses virages iraient sur la fiche du petit."""
    v = variante(nom, longueur_m)
    if v: return VA.VARIANTES[v]["garde"]
    return "Nurburgring 24h" if dossier(nom, longueur_m) == "nurburgring_24h" else nom
if __name__ == "__main__":
    for j, l, d in TABLE: print("%-32s %6d m -> %-26s %s" % (j, l, d, "ok" if dossier(j, l) == d else "dossier absent"))
