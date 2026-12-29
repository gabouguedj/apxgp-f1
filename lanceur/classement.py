# -*- coding: utf-8 -*-
'QUI A FINI DERRIÈRE LUI :'
import glob, os, sys, time, unicodedata
A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RES = os.path.join(os.environ.get("USERPROFILE", ""), "Saved Games", "ACE", "Results")
def net(x): return " ".join(unicodedata.normalize("NFD", str(x)).encode("ascii", "ignore").decode().lower().split())
def lire(f):
    d0 = os.getcwd(); os.chdir(os.path.join(A, "outils")); sys.path.insert(0, os.getcwd())
    try: import decoder; m = decoder.decode(f, "SessionResults")
    finally: os.chdir(d0)
    return [(d.position, net("%s %s" % (d.driver_name, d.driver_surname))) for d in sorted(m.drivers, key=lambda d: d.position)]
def derriere(L, grille):
    N = {net("%s %s" % (g["prenom"], g["nom"])): g["cle"] for g in grille}; moi = [p for p, n in L if n not in N]
    if len(moi) != 1: return None
    return [N[n] for p, n in L if n in N and p > moi[0]]
def derriere_moi(etape, depuis):
    t = time.mktime(time.strptime(depuis, "%Y-%m-%d %H:%M:%S")); F = [f for f in glob.glob(os.path.join(RES, "*Race.sessionresults")) if os.path.getmtime(f) > t]
    return derriere(lire(max(F, key=os.path.getmtime)), etape.get("grille") or []) if F else None
if __name__ == "__main__":
    for f in sorted(glob.glob(os.path.join(RES, "*Race.sessionresults")), key=os.path.getmtime)[-3:]: print(os.path.basename(f), lire(f))
    G = [{"prenom": "Émile", "nom": "Test", "cle": "a"}, {"prenom": "Bo", "nom": "Deux", "cle": "b"}]; print(derriere([(1, "emile test"), (2, "yado g"), (3, "bo deux")], G), derriere([(1, "x"), (2, "y")], G))
