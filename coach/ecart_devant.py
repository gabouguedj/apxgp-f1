# -*- coding: utf-8 -*-
"L'ÉCART AVEC LA VOITURE DE DEVANT ."
import math
from collections import deque
JOUEUR = "7317433090201781333"
PAS_S, GARDE_S, PRES_M, SAUT_M, HAUT_M = 0.2, 45.0, 14.0, 60.0, 6.0
MAXI_S = 30
class Suivi:
    def __init__(s): s.H = deque(); s.t = 0.0; s.vu = None; s.der = -9.0
    def vider(s): s.H.clear(); s.der = -9.0
    def mesure(s, t, voitures, moi):
        """voitures : [(identifiant, x, y, z)] ; moi : l'identifiant de sa voiture."""
        dt = t - s.vu if s.vu is not None else 0.0; s.vu = t
        if 0 < dt < 1.0: s.t += dt
        if s.t - s.der < PAS_S: return
        P = {q: (x, y, z) for q, x, y, z in voitures}
        if moi not in P: return
        if s.H and (s.H[-1][2] != moi or math.dist(s.H[-1][1][moi], P[moi]) > SAUT_M): s.vider()
        s.der = s.t; s.H.append((s.t, P, moi))
        while s.H and s.t - s.H[0][0] > GARDE_S: s.H.popleft()
    def lire(s, t, g):
        """La même chose, à partir du bloc « affichage » du jeu."""
        if s.vu is not None and 0 <= t - s.vu < PAS_S / 2: return
        L = []; moi = None
        for i in range(min(60, len(g.car_ids))):
            a, b = g.car_ids[i][0], g.car_ids[i][1]
            if a == 0 and b == 0: continue
            x, y, z = g.car_coordinates[i]; q = "%d-%d" % (a, b); L.append((q, x, y, z))
            if str(a) == JOUEUR: moi = q
        if moi: s.mesure(t, L, moi)
    def ecart(s):
        """(secondes, identifiant) ; (None, None) si personne n'est passé ici depuis trente secondes ; None s'il manque des mesures."""
        if len(s.H) < 5: return None
        t1, P1, moi = s.H[-1]; ici = P1[moi]; k = next((h for h in reversed(s.H) if math.dist(h[1].get(moi, ici), ici) > 8), None)
        if k is None: return None
        d0 = (ici[0] - k[1][moi][0], ici[2] - k[1][moi][2]); n0 = math.hypot(*d0) or 1.0; d0 = (d0[0] / n0, d0[1] / n0); best = (None, None)
        for q, p1 in P1.items():
            if q == moi: continue
            av = (p1[0] - ici[0]) * d0[0] + (p1[2] - ici[2]) * d0[1]
            if math.dist(p1, ici) < 60 and av <= 0: continue
            t = s._passage(q, ici, d0)
            if t is not None and t1 - t > 0.02 and (best[0] is None or t1 - t < best[0]): best = (t1 - t, q)
        return best if best[0] is not None or t1 - s.H[0][0] >= MAXI_S else None
    def _passage(s, q, ici, d0):
        """L'instant le plus récent où la voiture q a franchi la ligne qui passe par « ici », dans le même sens que lui."""
        ap = None
        for t, P, _ in reversed(s.H):
            p = P.get(q)
            if p is None: ap = None; continue
            a = (p[0] - ici[0]) * d0[0] + (p[2] - ici[2]) * d0[1]
            if ap is not None and a <= 0 < ap[1] and ap[1] - a < SAUT_M:
                k = -a / (ap[1] - a); x, y, z = (p[i] + k * (ap[2][i] - p[i]) for i in range(3))
                if math.hypot(x - ici[0], z - ici[2]) <= PRES_M and abs(y - ici[1]) <= HAUT_M: return t + k * (ap[0] - t)
            ap = (t, a, p)
        return None
def phrase(e, place=None):
    """Ce que dit Marco. place : (place, partants) d'après nom_circuit.ma_place, ou None s'il est seul."""
    if place is None: return "Tu es seul en piste."
    if place[0] == 1: return "Tu es premier, personne devant."
    if e is None: return "Roule un peu, je n'ai pas encore l'écart."
    if e[0] is None or e[0] >= MAXI_S: return "Plus de trente secondes devant."
    d = int(round(e[0] * 10))
    if d < 10: return "Devant, %s." % ("un dixième" if d <= 1 else "%d dixièmes" % d)
    s, r = divmod(d, 10)
    if s >= 10: return "Devant, %d secondes." % int(round(d / 10))
    return "Devant, %s.%s" % ("une seconde" if s == 1 else "%d secondes" % s, " %d." % r if r else "")
def phrases():
    """Tous les bouts à fabriquer d'avance ; les chiffres seuls (« 4. ») existent déjà."""
    return ["Devant, un dixième."] + ["Devant, %d dixièmes." % n for n in range(2, 10)] + ["Devant, une seconde."] + ["Devant, %d secondes." % n for n in range(2, MAXI_S + 1)] + ["Plus de trente secondes devant.", "Tu es premier, personne devant.", "Roule un peu, je n'ai pas encore l'écart.", "Tu es seul en piste."]
