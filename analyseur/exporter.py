# -*- coding: utf-8 -*-
"LA PAGE « ANALYSE » D'APXGP :"
import csv, glob, json, os, sys, time
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); sys.path[:0] = [ICI, os.path.join(A, "coach")]
import motec, moteur as MO, lignes as LI, virages as VI, drs as DR, tours_ia as TI, meteo
HZ = motec.HZ; PAGES = os.path.join(ICI, "pages"); MIEUX = 1.08
AVANT_M, APRES_M, LIGNE_MIN_M, CERCLE_M = 60, 50, 150, 60
RIEN_MS = 30

def nom(f): return os.path.splitext(os.path.basename(f))[0].split("mech_1_")[-1].replace(" ", "_")
def quand(f): return time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(f)))

def ia(c):
    """Le tour de l'IA à 100 %, case par case. Son temps total est son vrai chrono : la ligne qu'elle suit est 0,5 à 2,5 % plus courte que la longueur officielle du circuit, on ramène donc la somme des cases à ce chrono."""
    I = VI.fiche(c); T = TI._caler(TI.modele(VI.dos(c)), I)[0]; v = np.maximum(np.array(T["vitesse_kmh"], float), 5); inv = 1 / v; dt = (inv + np.roll(inv, -1)) / 2; dt *= I["tour_ia_ms"] / dt.sum()
    x, z = (np.array(T[k], float) if k in T else None for k in ("x", "z"))
    return I, {"cum": np.concatenate([[0], np.cumsum(dt)]), "v": v, "f": np.array(T["frein"], float), "g": np.array(T["gaz"], float), "r": np.array(T["rapport_affiche"], float).round().astype(int), "x": x, "z": z}

def morceaux(I, R):
    """Les virages ET les lignes droites, à la suite, sans trou : [{nom, genre, n, a, b, corde, frein}] en numéros de cases (b peut dépasser le tour)."""
    n = len(R["v"]); m = I["longueur_m"] / n; F = I["virages"]; D = [int(round(((f["entree"]["npos_freinage"] - AVANT_M / I["longueur_m"]) % 1.0) * n)) % n for f in F]; out = []
    for i, f in enumerate(F):
        a = D[i]; suite = a + (D[(i + 1) % len(F)] - a) % n if len(F) > 1 else a + n; co = a + (int(round(f["corde"]["npos"] * n)) - a) % n; fr = a + (int(round(f["entree"]["npos_freinage"] * n)) - a) % n
        gz = next((j for j in range(co - 6, suite) if R["g"][j % n] > .9), suite); fin = min(suite, max(co + int(APRES_M / m), gz + int(30 / m)))
        if (suite - fin) * m < LIGNE_MIN_M: fin = suite
        out.append({"nom": f["nom"], "genre": "virage", "n": f.get("numero"), "a": a, "b": fin, "corde": co, "frein": fr})
        if fin < suite: out.append({"nom": "Ligne des stands" if fin <= n < suite else "Ligne après " + f["nom"], "genre": "ligne", "n": None, "a": fin, "b": suite, "apres": f["nom"]})
    return out

def lire_csv(f):
    """Les tours entiers d'un enregistrement : [(t, npos déroulé, vitesse m/s, x, z)]."""
    R = []
    for r in csv.DictReader(open(f, encoding="utf-8", errors="replace")):
        try: R.append((float(r["t_s"]), float(r["npos"]), float(r["vitesse_kmh"]) / 3.6, float(r.get("x") or "nan"), float(r.get("z") or "nan")))
        except (ValueError, KeyError, TypeError): pass
    if len(R) < 500: return []
    M = np.array(R); p = np.where(np.diff(M[:, 1]) < -.5)[0]; return [M[max(0, a - 40):b + 42].copy() for a, b in zip(p, p[1:]) if M[b, 0] - M[a, 0] > 20]
def enregistrements(f):
    """Nos enregistrements qui tournaient pendant cette séance (le nom porte l'heure du départ, le fichier l'heure de la fin)."""
    t = os.path.getmtime(f); out = []
    for c in glob.glob(os.path.join(A, "seances", "2026*.csv")) + glob.glob(os.path.join(A, "seances", "202[7-9]*.csv")):
        try: d = time.mktime(time.strptime(os.path.basename(c)[:15], "%Y%m%d_%H%M%S"))
        except ValueError: continue
        if d - 120 <= t and os.path.getmtime(c) >= t - 900 and t - d < 4 * 3600: out += lire_csv(c)
    return out
def vraie_place(tt, v, T, C):
    """Cale un de nos tours sur le tour MoTeC par la vitesse. Rend (npos déroulé aux instants tt, x, z) ou None si aucun ne colle à 1 km/h près."""
    best = (9e9, None, None)
    for M in C:
        p = np.where(np.diff(M[:, 1]) < -.5)[0]
        if len(p) < 2 or abs(M[p[-1], 0] - M[p[0], 0] - T) > .3: continue
        t0 = M[p[0] + 1, 0]
        for o in np.arange(-.6, .6, .02):
            q = M[:, 0] - t0 + o; k = (q > .1) & (q < tt[-1] - .1); e = float(np.abs(np.interp(q[k], tt, v) - M[k, 2]).mean()) if k.sum() > 200 else 9e9
            if e < best[0]: best = (e, M, t0 - o)
    e, M, t0 = best
    if M is None or e > 1 / 3.6: return None
    w = np.unwrap(M[:, 1], period=1.0); p = np.where(np.diff(M[:, 1]) < -.5)[0]; w = np.maximum.accumulate(w - np.floor(w[p[0] + 1])); q = M[:, 0] - t0
    return np.interp(tt, q, w), np.interp(tt, q, M[:, 3]), np.interp(tt, q, M[:, 4])

def grille(w, tw, T, n, voies):
    """w : sa place déroulée (à peu près de 0 à 1) aux instants tw (0 à T). Rend les cases : temps cumulé (la somme fait T, toujours) et chaque voie au début de la case."""
    w = np.maximum.accumulate(np.asarray(w, float)) + np.arange(len(w)) * 1e-10; w = np.concatenate([w[:1] if tw[0] <= 0 else [w[0]], w[1:]]); tour = w[-1] - w[0]
    if abs(tour - 1) > .02: raise ValueError("ce n'est pas un tour entier")
    w = w[0] + (w - w[0]) / tour; x = np.arange(n + 1) / n; k = np.floor(x - w[0]); t = np.interp(x - k, w, tw) + k * T; X = {"cum": (t - t[0]) * 1000}; X["cum"][-1] = T * 1000; ti = t[:-1] % T
    for c, y in voies.items(): X[c] = y[np.minimum(np.searchsorted(tw, ti), len(tw) - 1)] if c == "r" else np.interp(ti, tw, y)
    return X
def cote(X, R):
    """De combien de mètres il est à côté de la ligne de l'IA, au même endroit (> 0 : à sa droite)."""
    if R["x"] is None or not np.isfinite(X["x"]).all(): return None
    dx, dz = np.roll(R["x"], -1) - np.roll(R["x"], 1), np.roll(R["z"], -1) - np.roll(R["z"], 1); g = np.maximum(np.hypot(dx, dz), .01); return ((X["x"] - R["x"]) * dz - (X["z"] - R["z"]) * dx) / g
def officiel(c, T, f):
    """Le chrono affiché par le jeu et « valide ou non », retrouvés dans sauvegarde\\TOURS.jsonl (même circuit, même jour, moins de 0,1 s d'écart)."""
    t = os.path.getmtime(f); best = (.1, None); sys.path.append(os.path.join(A, "outils")) if os.path.join(A, "outils") not in sys.path else None
    try:
        from dossier_circuit import dossier
        for l in open(os.path.join(A, "sauvegarde", "TOURS.jsonl"), encoding="utf-8"):
            q = json.loads(l); d = t - time.mktime(time.strptime(q["heure"], "%Y-%m-%d %H:%M:%S"))
            if -300 < d < 4 * 3600 and (dossier(q["circuit"]) or str(q["circuit"]).lower().replace(" ", "_")) == c and abs(q["temps_ms"] / 1000 - T) < best[0]: best = (abs(q["temps_ms"] / 1000 - T), q)
    except (OSError, ValueError, KeyError): pass
    return (best[1]["temps_ms"], bool(best[1]["valide"]), best[1].get("tour")) if best[1] else (round(T * 1000), None, None)

def vrai_record(c):
    """Son record sur ce circuit, courbes ou pas (circuits\\<c>\\MEILLEUR_TOUR.json) ; None s'il n'y en a pas."""
    try: return min(x["temps_ms"] for x in json.load(open(os.path.join(VI.dos(c), "MEILLEUR_TOUR.json"), encoding="utf-8")).values() if x.get("temps_ms"))
    except (OSError, ValueError, AttributeError, TypeError): return None

CONTRE = {"ia": "l'IA", "record": "ton meilleur tour", "ideal": "ton meilleur passage"}
def phrase(code, r, a=None, b=None):
    q = CONTRE[r]; return {
        "frein_tot": "Freine plus tard, par petits pas : tu freines %s m avant %s." % (a, q),
        "frein_seul": "Essaie sans freiner ici : tu freines, pas %s." % q,
        "frein_tard": "Freine un peu plus tôt : tu freines %s m après %s, et tu le paies ensuite." % (a, q),
        "frein_mou": "Appuie plus fort sur le frein : tu mets %s %%, %s %s %%." % (a, q, b),
        "frein_long": "Relâche le frein plus tôt : tu le gardes %s m de plus que %s." % (a, q),
        "leve_tot": "Garde le pied au plancher plus longtemps : tu lèves %s m avant %s." % (a, q),
        "corde_lente": "Laisse rouler au milieu du virage : tu passes à %s km/h, %s à %s." % (a, q, b),
        "roue_libre": "Passe du frein aux gaz sans attendre : tu roules %s s sans toucher une pédale." % a,
        "gaz_tard": "Remets les gaz plus tôt : tu es à fond %s m après %s." % (a, q),
        "gaz_mou": "Appuie plus sur les gaz en sortie : tu en mets %s %% en moyenne, %s %s %%." % (a, q, b),
        "gaz_hache": "Remets les gaz une seule fois, en douceur : tu relâches en pleine sortie.",
        "patinage": "Ouvre les gaz plus doucement : tes roues arrière patinent %s s." % a,
        "sortie_lente": "Soigne le milieu du virage : tu en sors à %s km/h, %s à %s." % (a, q, b),
        "ligne_lente": "Soigne le virage d'avant : tu arrives sur la ligne à %s km/h, %s à %s." % (a, q, b),
        "rapport_tard": "Monte tes rapports plus tôt : tu attends %s tours, vise %s." % (a, b),
        "drs": "Ouvre le DRS ici : il est permis et tu le laisses fermé.",
        "leve": "Garde le pied au plancher : tu lèves %s s en pleine ligne droite." % a,
        "hors": "Ce passage est raté : tu descends à %s km/h, %s passe à %s." % (a, q, b),
        "lent": "Va chercher de la vitesse ici : tu as %s km/h de moins que %s." % (a, q),
        "rien": "Rien à reprendre ici : tu fais jeu égal avec %s." % q,
        "gagne": "Garde ça : ici, tu vas plus vite que %s." % q}[code]
def fr(x, d=1): return ("%.*f" % (d, x)).replace(".", ",")
def mille(x): x = int(round(x / 100.0) * 100); return "%d %03d" % (x // 1000, x % 1000)
def debut(y, seuil, dessus=True):
    """Le premier endroit où la pédale passe le seuil, et y reste 3 cases (15 m) ; None sinon."""
    h = y > seuil if dessus else y < seuil; j = np.where(h[:-2] & h[1:-1] & h[2:])[0]; return int(j[0]) if len(j) else None

def entree(y, fin, seuil, dessus=True, trou=3):
    """Le début du dernier coup de pédale avant « fin » : on remonte depuis la corde (deux petits trous de 10 m tolérés) ; None s'il n'y en a pas, ou s'il est à plus de 300 m (il appartient au virage d'avant)."""
    h = y[:fin] > seuil if dessus else y[:fin] < seuil; j = np.where(h)[0]
    if not len(j): return None
    e = len(j)
    while e:
        k = e - 1
        while k > 0 and j[k] - j[k - 1] <= trou: k -= 1
        if e - k > 2 or fin - j[k] <= 3: return int(j[k]) if j[k] > 0 and fin - j[k] <= 60 else None
        e = k
    return None
def juger(M, G, R, r, n, m, infos):
    """La faute la plus chère d'un morceau, et où. G : lui, R : la référence, r : son nom, m : mètres par case, infos : ce que lignes.py sait de cette ligne droite.
    Rend {p: ms perdues, k: [début, fin] du cercle, c: la faute, d: la phrase, m: [chez lui, chez la référence, courbe]} ; les endroits sont en cases depuis la ligne."""
    ds = lambda X: X["cum"][(M["b"] - 1) % n + 1] - X["cum"][M["a"] % n] + (X["cum"][-1] if M["b"] > n and M["a"] < n else 0); p = ds(G) - ds(R); K = np.arange(M["a"], M["b"]) % n; av = 24; L = np.arange(M["a"] - av, M["b"] + 4) % n; i0 = M["a"] - av
    pc = (np.diff(G["cum"]) - np.diff(R["cum"]))[K]; W = max(4, min(int(CERCLE_M / m), len(K) // 2)); som = np.convolve(pc, np.ones(W), "valid"); o = {"p": int(round(p))}
    def rendre(code, lieu, a=None, b=None, mes=None):
        lieu = max(M["a"], min(M["b"] - W, int(lieu))); o.update(k=[lieu % n, (lieu + W) % n], c=code, d=phrase(code, r, a, b))
        if mes: o["m"] = [int(mes[0]) % n, int(mes[1]) % n, mes[2]]
        return o
    if p <= RIEN_MS: return dict(o, c="gagne" if p < -RIEN_MS else "rien", d=phrase("gagne" if p < -RIEN_MS else "rien", r))
    pire = M["a"] + int(som.argmax()); g = {c: G[c][L] for c in "vfg"}; q = {c: R[c][L] for c in "vfg"}; dv = q["v"] - g["v"]
    bas = int(g["v"][av:-4].argmin()) + av
    if g["v"][bas] < .55 * q["v"][av:-4].min() or p > 3500: return rendre("hors", i0 + bas - W // 2, round(g["v"][bas]), round(q["v"][max(av, bas - 6):bas + 7].min()))
    if M["genre"] == "virage":
        c = M["corde"] - i0; e = int(30 / m); d1, d2 = max(av, c - e), min(len(L) - 4, c + e); Z = [pc[:d1 - av].sum(), pc[d1 - av:d2 - av].sum(), pc[d2 - av:].sum()]; ou = int(np.argmax(Z))
        zone = [(av, d1), (d1, d2), (d2, len(L) - 4)][ou]; som2 = [(som[j - av], j) for j in range(zone[0], max(zone[0] + 1, zone[1] - W + 1)) if 0 <= j - av < len(som)]; centre = i0 + (max(som2)[1] if som2 else zone[0])
        fg, fq = entree(g["f"], c + 3, .1), entree(q["f"], c + 3, .1)
        if fg is not None and fq is not None and (fq - fg) * m > 60:
            f2 = entree(g["f"], c + 3, .1, trou=1); fg = f2 if f2 is not None and f2 < fq else fg
        lg, lq = entree(g["g"], c + 3, .5, False), entree(q["g"], c + 3, .5, False)
        bg, bq = int(g["v"][max(av, c - 2 * e):c + e].argmin()) + max(av, c - 2 * e), int(q["v"][max(av, c - 2 * e):c + e].argmin()) + max(av, c - 2 * e); vg, vq = g["v"][bg], q["v"][bq]
        pg, pq = debut(g["g"][min(bg, bq):], .9), debut(q["g"][min(bg, bq):], .9); pg = None if pg is None else pg + min(bg, bq); pq = None if pq is None else pq + min(bg, bq)
        def corde(): return rendre("corde_lente", i0 + bg - W // 2, round(vg), round(vq), (i0 + bg, i0 + bq, "v")) if vq - vg >= 4 else None
        if ou == 0:
            if fg is not None and fq is None and q["f"][av - 12:c + 3].max() < .1: return rendre("frein_seul", i0 + fg - 2, mes=(i0 + fg, i0 + fg, "f"))
            if fg is not None and (fq - fg) * m >= 8: return rendre("frein_tot", max(M["a"], i0 + fg), round((fq - fg) * m), mes=(i0 + fg, i0 + fq, "f"))
            if fg is None and fq is None and lg is not None and lq is not None and (lq - lg) * m >= 8: return rendre("leve_tot", i0 + lg, round((lq - lg) * m), mes=(i0 + lg, i0 + lq, "g"))
            if fg is not None and fq is not None and q["f"][:c].max() - g["f"][:c].max() >= .15: return rendre("frein_mou", centre, round(100 * g["f"][:c].max()), round(100 * q["f"][:c].max()), (i0 + int(g["f"][:c].argmax()), i0 + int(q["f"][:c].argmax()), "f"))
            if lg is not None and lq is not None and (lq - lg) * m >= 15: return rendre("leve_tot", i0 + lg, round((lq - lg) * m), mes=(i0 + lg, i0 + lq, "g"))
        if ou <= 1:
            libre = ((g["f"] < .05) & (g["g"] < .05))[d1 - e if d1 - e > 0 else 0:d2]; dt = np.diff(G["cum"])[L][d1 - e if d1 - e > 0 else 0:d2]; s = float(dt[libre[:len(dt)]].sum()) / 1000
            if corde(): return o
            if s > .25: return rendre("roue_libre", centre, fr(s))
            fin = lambda y: (lambda j: int(j[-1]) if len(j) else None)(np.where(y[:c + e] > .1)[0]); xg, xq = fin(g["f"]), fin(q["f"])
            if xg is not None and xq is not None and (xg - xq) * m >= 15: return rendre("frein_long", i0 + xq, round((xg - xq) * m), mes=(i0 + xg, i0 + xq, "f"))
        pat = float(np.diff(G["cum"])[L][c:][G["pat"][L][c:] > .5].sum()) / 1000 if "pat" in G else 0
        if ou == 2 and pat > .25: return rendre("patinage", i0 + c + int(np.argmax(G["pat"][L][c:] > .5)), fr(pat))
        if ou >= 1 and pg is not None and pq is not None:
            creux = np.where(g["g"][pg:len(L) - 4] < .6)[0]
            if (pg - pq) * m >= 10: return rendre("gaz_tard", i0 + pq, round((pg - pq) * m), mes=(i0 + pg, i0 + pq, "g"))
            if len(creux) and q["g"][pg:len(L) - 4].min() > .8: return rendre("gaz_hache", i0 + pg + int(creux[0]) - W // 2, mes=(i0 + pg + int(creux[0]), i0 + pg + int(creux[0]), "g"))
        elif ou >= 1 and pg is None and pq is not None:
            pg = debut(G["g"][np.arange(i0 + pq, i0 + pq + int(300 / m)) % n], .9)
            if pg is not None and pg * m >= 10: return rendre("gaz_tard", i0 + pq, round(pg * m), mes=(i0 + pq + pg, i0 + pq, "g"))
        if ou == 2:
            z = slice(min(bg, bq) + 1, len(L) - 4); mg, mq = float(g["g"][z].mean()), float(q["g"][z].mean())
            if mq - mg >= .10: return rendre("gaz_mou", centre, round(100 * mg), round(100 * mq))
        if ou == 2 and vq - vg >= 4: s = min(len(L) - 5, d2); return rendre("sortie_lente", centre, round(g["v"][s]), round(q["v"][s]), (i0 + s, i0 + s, "v"))
        if fg is not None and fq is not None and (fg - fq) * m >= 8: return rendre("frein_tard", i0 + fq, round((fg - fq) * m), mes=(i0 + fg, i0 + fq, "f"))
        j = pire - i0 + W // 2; return rendre("lent", pire, max(1, round(dv[max(0, j - 3):j + 4].mean())))

    fin = len(L) - 4; P = np.zeros(len(L)); P[av:fin] = pc[:fin - av]; f1 = debut(g["f"][av:fin], .1); f1 = fin if f1 is None else f1 + av; f2 = debut(q["f"][av:fin], .1); f2 = fin if f2 is None else f2 + av
    leve = (g["g"] < .8) & (q["g"] > .9); leve[:av] = leve[f1:] = False; j = np.where(leve)[0]; H = [(P[j[0]:].sum() if len(j) > 1 else 0, "leve")]; H.append((P[f1:f2].sum() if f1 < f2 else 0, "frein_tot")); i = infos or {}
    if r == "ia": H += [(1000 * (i.get("rapports") or 0), "rapport_tard"), (1000 * (i.get("drs") or 0), "drs")]
    reste = p - sum(max(0, h[0]) for h in H); H.append((reste if dv[av] >= 4 else 0, "ligne_lente")); prix, code = max(H, key=lambda h: h[0])
    if prix < RIEN_MS: j = pire - i0 + W // 2; x = dv[max(0, j - 3):j + 4].mean(); return rendre("lent", pire, max(1, round(x)))
    if code == "leve": j = np.where(leve)[0]; return rendre("leve", i0 + j[0], fr(float(np.diff(G["cum"])[L][leve].sum()) / 1000), mes=(i0 + j[0], i0 + j[0], "g"))
    if code == "frein_tot": q_ = debut(R["f"][np.arange(M["b"], M["b"] + 40) % n], .1); q_ = f2 if f2 < fin else fin + (q_ or 0); return rendre(code, i0 + f1, round((q_ - f1) * m), mes=(i0 + f1, i0 + q_, "f"))
    if code == "rapport_tard" and not i.get("montees"): return rendre("ligne_lente" if dv[av] >= 4 else "lent", pire, *((round(g["v"][av]), round(q["v"][av])) if dv[av] >= 4 else (max(1, round(dv[av:fin].mean())),)))
    if code == "rapport_tard": k = max(i["montees"], key=lambda x: x[2] - x[3]); return rendre(code, k[0] - W // 2, mille(np.median([x[2] for x in i["montees"]])), mille(np.median([x[3] for x in i["montees"]])), (k[0], k[0], "r"))
    if code == "drs": return rendre(code, max(pire, M["a"]))
    return rendre("ligne_lente", M["a"], round(g["v"][av]), round(q["v"][av]), (M["a"], M["a"], "v"))

def et_si(s, C, R, ideal, decale, n, MX):
    """{tour: {rapports, drs, deux, montees, lignes: {numéro du morceau: {rapports, drs, montees}}}} en secondes ; une mesure impossible est absente. La ligne des stands compte dans le tour qui finit ; ses montées de rapport, dans le tour où elles ont lieu. decale(tour, npos MoTeC) -> sa vraie place."""
    O, pas = LI.lignes(s, C, R, ideal); E = {}; D = DR.lire(); G = np.round(s["GEAR"]).astype(int)
    vide = lambda: {"rapports": None, "drs": None, "deux": None, "montees": [], "lignes": {}}; ou = lambda k: next((j for j, M in enumerate(MX) if (k - M["a"]) % n < M["b"] - M["a"]), None)
    for o in O:
        d = int(round(o["temps_s"] * HZ)); i = np.where(s.tour == o["tour"])[0]; a = int(i[np.abs(s.npos[i] - o["npos"]).argmin()]); b = min(a + d, s.n - 1); deux = None
        if o["gain_s"] is not None and o.get("gain_drs_s") is not None and G[a] in R:
            x = s.dist[a:b + 1] - s.dist[a]; kw = np.maximum(0, s["MGUK_POWER"][a:b + 1]) / 1000; L = next(t for t in s.tours if t["tour"] == o["tour"])["longueur_m"]; t, _ = LI.rejouer(C, R, s.circuit, s.v[a], G[a], s.npos[a], x[-1], L, ideal, lambda y: float(np.interp(y, x, kw)), D["zones"].get(s.circuit), D["force"]); deux = max(0.0, o["rejoue_s"] - t)
        e = E.setdefault(o["tour"], vide()); g1, g2 = (None if q is None else max(0.0, q) for q in (o["gain_s"], o.get("gain_drs_s"))); deux = deux if deux is not None else g1 if g2 is None else g2
        for c, q in (("rapports", g1), ("drs", g2), ("deux", deux)):
            if q is not None: e[c] = round((e[c] or 0) + q, 3)
        milieu = decale(s.tour[(a + b) // 2], s.npos[(a + b) // 2]) % 1.0 * n; j = ou(milieu)
        if j is None: continue
        l = e["lignes"].setdefault(j, {"rapports": None, "drs": None, "montees": []})
        for c, q in (("rapports", g1), ("drs", g2)):
            if q is not None: l[c] = round((l[c] or 0) + q, 3)
    for q in pas:
        if q["tour"] < 0 or not q["ideal"]: continue
        k = int(np.ceil(decale(q["tour"], q["npos"]) % 1.0 * n)) % n; x = [k, q["de"], q["regime"], q["ideal"]]; e = E.setdefault(q["tour"], vide()); e["montees"].append(x); j = ou(k)
        if j is not None: e["lignes"].setdefault(j, {"rapports": None, "drs": None, "montees": []})["montees"].append(x)
    return E

def paquet(X):
    """Les cases en nombres entiers : temps en ms (la somme tombe juste : on arrondit le cumul), vitesse en km/h, pédales en %, rapport en un seul mot."""
    c = np.round(X["cum"]).astype(int); o = {"dt": np.diff(c).tolist(), "v": np.round(X["v"]).astype(int).tolist(), "f": np.round(100 * np.clip(X["f"], 0, 1)).astype(int).tolist(), "g": np.round(100 * np.clip(X["g"], 0, 1)).astype(int).tolist(), "r": "".join(str(min(9, max(0, int(q)))) for q in X["r"])}
    if X.get("cote") is not None: o["c"] = np.round(10 * np.clip(X["cote"], -30, 30)).astype(int).tolist()
    return o
def entier(X): return dict(X, cum=np.round(X["cum"]))
def tours(s, I, RI):
    """Tous les tours d'une séance, posés sur la grille."""
    n = len(RI["v"]); C = enregistrements(s.fichier); dec = None; out = []; gz = s["THROTTLE"] / 100; pat = ((np.maximum(s["WHEEL_SR_LR"], s["WHEEL_SR_RR"]) > .12) & (gz > .3)).astype(float)
    for t in s.tours:
        a, b = t["debut"], t["fin"]; T = t["temps_s"]; tt = (np.arange(a, b) - a) / HZ; P = vraie_place(tt, s.v[a:b], T, C)
        if P is None:
            if dec is None: dec = VI.decalage(s, I)
            w, x, z = s.npos[a:b] + dec, np.full(b - a, np.nan), np.full(b - a, np.nan)
        else: w, x, z = P
        pos = (lambda w_, q_: lambda q: float(np.interp(q, q_, w_)))(w.copy(), s.npos[a:b].copy()); f = w[0] + 1 + (w[1] - w[0]) * .5; ms, ok, num = officiel(s.circuit, T, s.fichier)
        try: X = grille(np.append(w, max(f, w[-1])), np.append(tt, T), T, n, {k: np.append(y, y[-1]) for k, y in (("v", s.v[a:b] * 3.6), ("f", s["BRAKE"][a:b] / 100), ("g", gz[a:b]), ("r", np.round(s["GEAR"][a:b])), ("pat", pat[a:b]), ("x", x), ("z", z))})
        except ValueError: continue
        X["cum"] *= ms / X["cum"][-1]; X["cote"] = cote(X, RI); out.append({"tour": t["tour"], "num": num or t["tour"] + 1, "ms": ms, "valide": ok, "vraie_place": P is not None, "X": entier(X), "pos": pos})
    m = min((t["ms"] for t in out), default=0)
    for t in out: t["bon"] = t["ms"] < MIEUX * m
    return out
def coller(MX, B, n):
    """Le tour idéal : pour chaque virage et la ligne droite qui suit, le meilleur de ses vrais tours. B : [(repère, tour)]."""
    X = {c: np.zeros(n, B[0][1]["X"][c].dtype) for c in "vfgr"}; dt = np.zeros(n); qui = {}; blocs = []
    for j, M in enumerate(MX): blocs.append([j]) if M["genre"] == "virage" else blocs[-1].append(j)
    for bl in blocs:
        K = np.arange(MX[bl[0]]["a"], MX[bl[-1]]["b"]) % n; q = min(range(len(B)), key=lambda i: np.diff(B[i][1]["X"]["cum"])[K].sum()); dt[K] = np.diff(B[q][1]["X"]["cum"])[K]
        for c in "vfgr": X[c][K] = B[q][1]["X"][c][K]
        for j in bl: qui[j] = q
    return dict(X, cum=np.concatenate([[0], np.cumsum(dt)])), qui
def ecrire(f, o): json.dump(o, open(f + ".part", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); os.replace(f + ".part", f)

def tout(S=None):
    """Refait toutes les pages. S : les séances déjà lues par analyser.py ; sinon on lit les fichiers."""
    S = S or [s for s in (motec.Seance(f) for f in sorted(glob.glob(os.path.join(ICI, "brut", "*.ld")), key=os.path.getmtime)) if s.tours and s.circuit]
    if not S: return None
    P = {s.fichier: motec.passages(s.fichier) for s in S}; double = lambda s: any(o is not s and o.circuit == s.circuit and P[s.fichier] and len(P[o.fichier]) > len(P[s.fichier]) and P[o.fichier][:len(P[s.fichier])] == P[s.fichier] for o in S); D = [s for s in S if not double(s)]
    os.makedirs(PAGES, exist_ok=True); C = MO.ajuster(S); R = MO.rapports(S); ideal = MO.montees(C, R); lieux = {}; index = []
    for s in sorted(D, key=lambda s: os.path.getmtime(s.fichier)):
        VI.MOUILLE[0] = bool(meteo.pluie(os.path.getmtime(s.fichier))); cle = (s.circuit, VI.MOUILLE[0])
        if cle not in lieux:
            try: I, RI = ia(s.circuit); RI = entier(RI); lieux[cle] = {"I": I, "RI": RI, "MX": morceaux(I, RI), "seances": []}
            except (OSError, KeyError, ValueError): print("pas de repères de l'IA pour", s.circuit); continue
        Q = lieux[cle]; TT = tours(s, Q["I"], Q["RI"])
        if TT: Q["seances"].append((s, TT))
    for (c, pluie), Q in lieux.items():
        if not Q["seances"]: continue
        I, RI, MX = Q["I"], Q["RI"], Q["MX"]; n = len(RI["v"]); m = I["longueur_m"] / n; nm = I.get("nom") or c.replace("_", " ").title(); B = [((nom(s.fichier), quand(s.fichier)), t) for s, TT in Q["seances"] for t in TT if t["bon"] and t["valide"] is not False] or [((nom(s.fichier), quand(s.fichier)), t) for s, TT in Q["seances"] for t in TT]
        rec = min(B, key=lambda b: b[1]["ms"]); refs = {"ia": RI, "record": rec[1]["X"]}; qui = None
        if len(B) > 1: refs["ideal"], qui = coller(MX, B, n)
        VI.MOUILLE[0] = pluie; rv = vrai_record(c)
        for s, TT in Q["seances"]:
            ici = {t["tour"]: t for t in TT}; E = et_si(s, C, R, ideal, lambda t, x: ici[int(t)]["pos"](x) if int(t) in ici else float(x), n, MX); out = []
            for t in TT:
                e = E.get(t["tour"], {}); q = {"n": t["num"], "ms": t["ms"], "valide": t["valide"], "bon": bool(t["bon"]), "place": t["vraie_place"], "record": t is rec[1], **paquet(t["X"]), "si": {k: e.get(k) for k in ("rapports", "drs", "deux")}, "montees": e.get("montees", []), "contre": {}}
                for r, X in refs.items():
                    if r == "record" and t is rec[1]: continue
                    q["contre"][r] = [juger(M, t["X"], X, r, n, m, e.get("lignes", {}).get(j)) for j, M in enumerate(MX)]
                    for j, l in e.get("lignes", {}).items(): q["contre"][r][j]["si"] = [l["rapports"], l["drs"]]
                out.append(q)
            d = nom(s.fichier); o = {"id": d, "le": quand(s.fichier), "circuit": c, "nom": nm, "pluie": pluie, "vrai_record_ms": rv, "longueur_m": I["longueur_m"], "n": n, "pas_m": round(m, 3), "morceaux": [{k: M.get(k) for k in ("nom", "genre", "n", "a", "b", "corde", "frein", "apres")} for M in MX], "drs": DR.lire().get("zones", {}).get(c) or [],
                 "refs": {"ia": dict(paquet(RI), ms=I["tour_ia_ms"]), "record": dict(paquet(rec[1]["X"]), ms=rec[1]["ms"], le=rec[0][1], seance=rec[0][0]), "ideal": dict(paquet(refs["ideal"]), ms=int(refs["ideal"]["cum"][-1]), qui=[[B[qui[j]][0][1], B[qui[j]][1]["ms"]] for j in range(len(MX))]) if qui else None}, "tours": out}
            if RI["x"] is not None: o["x"], o["z"] = np.round(RI["x"], 1).tolist(), np.round(RI["z"], 1).tolist()
            f = os.path.join(PAGES, d + ".json"); ecrire(f, o); b = min(TT, key=lambda t: (t["valide"] is False, t["ms"])); index.append({"id": d, "le": o["le"], "circuit": c, "nom": nm, "pluie": pluie, "tours": len(TT), "meilleur_ms": b["ms"], "ia_ms": I["tour_ia_ms"], "ko": round(os.path.getsize(f) / 1024)})
    index.sort(key=lambda x: x["le"]); x = {"ok": True, "ecrit_le": time.strftime("%Y-%m-%d %H:%M"), "seances": index, "habitudes": habitudes(index)}; ecrire(os.path.join(PAGES, "INDEX.json"), x); return x
def habitudes(index):
    """Ce qui revient, tel qu'analyser.py l'a trouvé (RAPPORT.json), avec les séances remises dans l'ordre des dates."""
    try: H = json.load(open(os.path.join(ICI, "RAPPORT.json"), encoding="utf-8"))["habitudes"]
    except (OSError, ValueError, KeyError): return []
    return [{"faute": h["faute"], "dire": h["dire"], "conseil": h["conseil"], "sujet": h["sujet"], "cout_s": h["cout_s"], "regle": h.get("regle", False), "partie": {"frein_tot": "avant la corde", "blocage": "avant la corde", "corde_lente": "à la corde", "roue_libre": "à la corde", "gaz_tard": "à la sortie, vitesse de passage comprise", "patinage": "à la sortie, vitesse de passage comprise"}.get(h["faute"], ""), "frequence": h["frequence"], "circuits": h["circuits"], "ou": h["pires_virages"], "unite": "s" if h["faute"] == "rapport_tard" else "%", "points": [[x["le"], x["nom"], h["par_seance"][x["id"]]] for x in index if x["id"] in h["par_seance"]]} for h in H]
if __name__ == "__main__":
    t = time.time(); r = tout(); print("aucune séance" if not r else "%d séances en %.1f s : %s" % (len(r["seances"]), time.time() - t, [(x["id"], x["tours"], x["ko"]) for x in r["seances"]]))
