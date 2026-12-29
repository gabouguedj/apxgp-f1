# -*- coding: utf-8 -*-
"LE JUGE DE L'ESSAI A, B, PUIS A ."
import itertools, json, sys
import numpy as np
TOURS = 5
PREUVE = {3: 0.08, 5: 0.03}
UTILE_S = 0.05
LARGE = 1.5
INTERVALLE = 0.80

def tours_propres(blocs):
    """[(lettre, [un temps par tour])]. Morceaux : chaque morceau trop lent est ramené à la limite commune, puis on additionne."""
    if not blocs or np.ndim(blocs[0][1][0]) == 0: return [(l, np.asarray(t, float)) for l, t in blocs]
    M = np.vstack([np.asarray(t, float) for _, t in blocs]); m = np.median(M, 0); e = 1.4826 * np.median(np.abs(M - m), 0)
    M = np.minimum(M, m + LARGE * np.maximum(e, 0.02)); out, i = [], 0
    for l, t in blocs: out.append((l, M[i:i + len(t)].sum(1))); i += len(t)
    return out
_memo = {}
def _rangs(n, m):
    """Combien de façons donnent chaque compte de victoires, sans égalité (n tours contre m)."""
    if (n, m) not in _memo:
        N = np.zeros(n * m + 1); 
        for c in itertools.combinations(range(n + m), n): N[sum(c) - n * (n - 1) // 2] += 1
        _memo[(n, m)] = N / N.sum()
    return _memo[(n, m)]
def _part_hasard(paires):
    """paires = [(b, a), ...] : chance d'avoir au moins autant de victoires de b (b plus petit) si le réglage ne fait rien. Une égalité compte une demi-victoire, arrondie en défaveur."""
    U = 0.0; loi = np.array([1.0])
    for b, a in paires: U += float((b[:, None] < a[None, :]).sum() + .5 * (b[:, None] == a[None, :]).sum()); loi = np.convolve(loi, _rangs(len(b), len(a)))
    k = int(np.floor(U)); return float(loi[k:].sum())
def _ecart(paires):
    """b - a : la médiane de toutes les différences, et la fourchette (INTERVALLE) qui va avec le test des rangs."""
    D = [np.sort((b[:, None] - a[None, :]).ravel()) for b, a in paires]; med = float(np.mean([np.median(d) for d in D])); lo = []; hi = []
    for (b, a), d in zip(paires, D):
        c = np.cumsum(_rangs(len(b), len(a))); k = int(np.searchsorted(c, (1 - INTERVALLE) / 2)); lo.append(d[min(k, len(d) - 1)]); hi.append(d[max(len(d) - 1 - k, 0)])
    return med, float(np.mean(lo)), float(np.mean(hi))
def _voisins(P):
    """Chaque B avec le A d'avant, et avec le A d'après."""
    av = [(P[i][1], P[i - 1][1]) for i in range(1, len(P)) if P[i][0] == "B"]; ap = [(P[i][1], P[i + 1][1]) for i in range(len(P) - 1) if P[i][0] == "B"]; return av, ap
def dispersion(P):
    """L'écart habituel entre SES tours, dans un même passage (s)."""
    r = np.concatenate([t - np.median(t) for _, t in P]); return float(1.4826 * np.median(np.abs(r)) * np.sqrt(len(r) / max(1, len(r) - len(P))))
def juger(blocs, utile=UTILE_S, preuve=None):
    """Réponse : « A », « B » ou « ? ». ecart_s = B - A (négatif : B plus rapide)."""
    L = [l for l, _ in blocs]
    if L not in (["A", "B", "A"], ["A", "B", "A", "B", "A"]): return {"reponse": "?", "raison": "ordre", "phrase": "L'essai se fait dans l'ordre : départ, essai, puis départ de nouveau."}
    manque = [TOURS - len(t) for _, t in blocs]
    if max(manque) > 0: return {"reponse": "?", "raison": "tours", "manque": [max(0, x) for x in manque], "phrase": "Pas encore assez de tours valides pour le dire."}
    P = tours_propres(blocs); av, ap = _voisins(P); al = preuve or PREUVE[len(P)]
    inv = lambda X: [(a, b) for b, a in X]
    pB = max(_part_hasard(av), _part_hasard(ap)); pA = max(_part_hasard(inv(av)), _part_hasard(inv(ap)))
    e1, l1, h1 = _ecart(av); e2, l2, h2 = _ecart(ap); e = (e1 + e2) / 2; bas, haut = min(l1, l2), max(h1, h2); s = dispersion(P); der = float(np.median(P[-1][1]) - np.median(P[0][1]))
    r = "B" if pB <= al and e <= -utile else "A" if pA <= al and e >= utile else "?"
    R = {"reponse": r, "raison": "clair" if r != "?" else "trop petit" if min(pA, pB) <= al else "trop serré", "ecart_s": round(e, 3), "fourchette_s": [round(bas, 3), round(haut, 3)], "contre_le_premier_s": round(e1, 3), "contre_le_dernier_s": round(e2, 3),
         "hasard_B": round(pB, 4), "hasard_A": round(pA, 4), "medianes_s": [round(float(np.median(t)), 3) for _, t in P], "dispersion_s": round(s, 3), "derive_s": round(der, 3), "plus_petit_visible_s": round(visible(s, len(P)), 2)}
    f = lambda x: ("%.1f" % abs(x)).replace(".", ","); d = "%s dixième%s" % (("%d" % round(abs(e) * 10)), "s" if round(abs(e) * 10) > 1 else "") if 0.05 <= abs(e) < 0.95 else f(e) + " seconde" + ("s" if abs(e) >= 2 else "")
    R["phrase"] = "Le nouveau réglage est plus rapide : environ %s par tour." % d if r == "B" else "Le nouveau réglage est plus lent : environ %s par tour." % d if r == "A" else \
        "La différence est trop petite pour compter." if R["raison"] == "trop petit" else "Tes tours varient de %s seconde, et l'écart entre les deux réglages est plus petit que ça." % f(max(s, .1)) if abs(e) < s else "Tes chronos ont trop bougé pendant l'essai."
    if abs(der) > max(.3, s) and r == "?": R["phrase"] += " Tu as " + ("progressé" if der < 0 else "ralenti") + " pendant l'essai, le retour au départ le montre."
    return R
def visible(s, passages=3):
    """Le plus petit gain qu'un essai voit 4 fois sur 5, d'après sa dispersion : mesuré par juger_conseiller.py (facteurs arrondis)."""
    return s * {3: 2.0, 5: 1.6}[passages]
if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    if len(sys.argv) != 2: print(__doc__); sys.exit(2)
    print(json.dumps(juger([(l, t) for l, t in json.load(open(sys.argv[1], encoding="utf-8"))["blocs"]]), ensure_ascii=False, indent=1))
