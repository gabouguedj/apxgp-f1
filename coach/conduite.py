# -*- coding: utf-8 -*-
'LE MODE CONDUITE .'
import itertools, re
import suite_virages as SV, voix_pocket as V
from parlotte import ORDINAL, RANG, RAFALE, rappel_, reperes
from bilan_tour import lettres
from multi_sujets import SURETE as MS_SURETE
AVANCE_S = 2.5
PERDU_S = .15
SURETE_S = .38
TIC_S = .12
CHRONO_S = 2.6
MAXI_S = 8.5
SILENCE_TOURS = 2
REVENUE_TOURS = 4
CHER_S = .4
REPOS_PHRASE_S = 100.0
RAPPELER_TOURS = 5
OU = {"entree": "à l'entrée", "corde": "à la corde", "sortie": "en sortie"}; MO = ("entree", "corde", "sortie")
FAMILLE = {**{c: "relance" for c in ("sortie_lente", "plein_tard", "gaz_tard", "gaz_absent", "gaz_hesitant")}, "leve_tot": "tot", "frein_tot": "tot", "arrivee": "tot"}
IGNORES = ("arrivee_lente", "limiteur", "rapport_court", "corde_trop_vite")
GAZ = ["Accélère franchement en sortie.", "Remets les gaz dès la corde.", "En sortie, accélère plus tôt.", "Pied au plancher."]

FORMES = {
    "frein_tot": ["Freine plus tard.", "*", "Reste à fond jusqu'à {m} mètres de la corde."], "leve_tot": ["Reste à fond jusqu'à l'entrée.", "*", "Reste à fond jusqu'à {m} mètres de la corde.", "Garde ton élan jusqu'à l'entrée."],
    "arrivee": ["Arrive plus vite.", "Garde ton élan jusqu'à l'entrée."], "frein_tard": ["Freine plus tôt.", "*", "Freine {m} mètres avant la corde."],
    "frein_mou": ["Freine plus fort.", "*", "Appuie plus fort sur le frein à l'entrée."], "frein_absent": ["Pense à freiner à l'entrée.", "*"], "frein_hesitant": ["À l'entrée, freine en une seule fois.", "*"],
    "braquage_tot": ["À l'entrée, tourne plus tard.", "*"], "braquage_tard": ["À l'entrée, tourne plus tôt.", "*"], "retro_en_virage": ["Rapports avant de tourner.", "*"],
    "corde_tot": ["Reste large plus longtemps à l'entrée.", "*"], "corde_tard": ["Viens plus tôt à la corde.", "*"], "volant_corrige": ["Tourne plus franchement {ou}.", "*"],
    "roue_libre": ["Avant la corde, relâche le frein doucement.", "*"], "frein_et_gaz": ["À la corde, lâche le frein avant d'accélérer.", "*"],
    "corde_lente": ["Garde plus de vitesse à la corde.", "Vise {vc} à la corde.", "Relâche le frein plus tôt.", "*"],
    "rapport_haut": ["*"], "rapport_bas": ["*"],
    "gaz_absent": GAZ[:3] + ["*"], "gaz_tard": [GAZ[1], GAZ[2], "*"], "sortie_lente": [GAZ[2], GAZ[1], GAZ[0]], "plein_tard": [GAZ[0], GAZ[3], "*", GAZ[1]], "gaz_hesitant": ["En sortie, accélère en une seule fois.", "*"],
    "patinage": ["Accélère plus doucement en sortie.", "Attends que la voiture soit droite avant les gaz.", "Volant droit d'abord, gaz ensuite."], "volant_sortie": ["En sortie, redresse le volant.", "Ouvre le volant en sortie, prends toute la piste."], "frein_sortie": ["En sortie, ne refreine pas.", "Entre un peu moins vite."]}
ENTRE_DEUX = ("Pied au plancher.", "Accélère franchement en sortie.")
CONTRAIRES = [(r"Freine plus tard|Reste à fond", r"Freine plus tôt|Freine \d|frein trop tard"), (r"Accélère franchement|Pied au plancher|accélère plus tôt|Remets les gaz dès|gaz trop tard|à fond trop tard", r"plus doucement en sortie|voiture soit droite|gaz ensuite|ne refreine pas"), (r"Garde plus de vitesse|Vise \d|Relâche le frein plus tôt|trop lent à la corde", r"Entre un peu moins vite|Freine plus tôt")]
def contraires(x, y): return any(re.search(a, p) and re.search(b, q) for a, b in CONTRAIRES for p, q in ((x, y), (y, x)))
PRUDENCE = re.compile(r"plus doucement en sortie|voiture soit droite|gaz ensuite|Freine plus tôt|Entre un peu moins vite"); PRUDENCE_TOURS = 3
ENCH = {n: "Enchaînement de %s virages." % lettres(n) for n in range(2, SV.SERIE_MAX + 1)}
ANNONCE = "Mode conduite. Je te guide avant chaque virage."
_ok = set()
def _voix(x):
    if x not in _ok and V.trouver(V.ecrit(x)): _ok.add(x)
    return x in _ok
def _d(t): from parlotte import duree_rafale; return duree_rafale(t)
_b = {}
def _bout(x):
    """Secondes de ce bout, collé serré (la même règle que voix_pocket.duree_collee)."""
    if x not in _b: q = V.ecrit(x); V.duree_collee(q); _b[x] = V._dc[q][1] + .05 if q in V._dc else 0.0353 * len(x) + .6
    return _b[x]
def _entree(c, f, L):
    """Le rapport au moment de tourner, le même que sur le tableau de bord."""
    try:
        import os, sys; q = os.path.join(SV.RAC, "volet"); sys.path.append(q) if q not in sys.path else None
        import a_l_ecran as E; return E.rapport_ia(c, f) or E.reperes(f, L)["rapport_entree"]
    except Exception: return None
def herite(c, nom, a):
    """Secondes perdues entre la corde et la sortie seulement parce qu'il y arrive moins vite que l'IA, avec la même accélération qu'elle. Ce n'est pas la faute de sa sortie."""
    try:
        import courbes as CO; K = CO.lire(c.dossier)[nom]; v, w = K["v"], a["courbe_v"]; m = K["marques"]; i, j = int(m["corde"]), int(m["sortie"])
        a0, b0 = v[i], w[i]
        if not b0 or b0 >= a0 - 5: return 0.0
        return sum(5 * 3.6 * (1 / max(30.0, (max(900.0, v[k] ** 2 - a0 ** 2 + b0 ** 2)) ** .5) - 1 / v[k]) for k in range(i, min(j, len(v))))
    except Exception: return 0.0
def fautes(a, c=None, nom=None):
    """[(étape, code, secondes perdues)] du dernier passage, la plus chère d'abord ; une par étape."""
    m = (a or {}).get("temps")
    if not m or m["ecart"] < SV.REPROCHE_S: return []
    ca, P, out = m.get("cause") or {}, dict(m["par_phase"]), []; h = max(0.0, min(herite(c, nom, a), P.get("sortie") or 0.0)) if c is not None and any(d["code"] == "corde_lente" for d in a.get("defauts") or []) else 0.0
    P["corde"] = (P.get("corde") or 0.0) + h; P["sortie"] = (P.get("sortie") or 0.0) - h
    for mo in MO:
        c = ca["code"] if ca.get("moment") == mo else next((d["code"] for d in a.get("defauts") or [] if d["moment"] == mo and d["code"] in FORMES and d["code"] not in IGNORES and (d.get("note") if d.get("note") is not None else 50) < 80), None)
        if ca.get("moment") == mo and c == "arrivee_lente": c = "arrivee"
        p = max(P.get(mo) or 0.0, (ca.get("perdu_s") or 0.0) - (h if mo == "sortie" else 0.0) if ca.get("moment") == mo else 0.0)
        if c in FORMES and p >= PERDU_S: out.append((mo, c, p))
    return sorted(out, key=lambda x: -x[2])
class Conduite(SV.Suite):
    def __init__(s, c):
        super().__init__(c); s._coller(); s.sus = {}; s.ici = {}; s.doux = {}; s.dernieres = {}; s.vus_a = {}; s.pret = None; s.neufs = set()
        import threading; threading.Thread(target=lambda: [_bout(x) for x in phrases(c.fiches, c.L) if _voix(x)], daemon=True).start()
    def _place(s, k):
        """Secondes pour parler entre la série d'avant et celle-ci, pour l'IA à 100 %, comptées comme la régie."""
        import tours_ia as TI; f = s.c.fiches[s.S[k][0]]; a = s.c.fiches[s.S[k - 1][-1]]["sortie"]["npos"]; b = f["entree"]["npos_freinage"]
        if (b - a) % 1.0 > .5: return 0.0
        x = TI.temps(s.c.dossier, a, b); return ((b - a) % 1.0 * s.c.L / 60.0 if x is None else x) * MS_SURETE - SV.LATENCE_S - .1 - TIC_S
    def _coller(s):
        """Où couper le tour en séries pour que chaque corde soit annoncée : une série qu'on n'aurait pas le temps d'annoncer part avec celle d'avant (Lesmo à Monza : muette à chaque tour). Les coupures d'origine sont gardées dès qu'elles marchent."""
        fi = s.c.fiches; n = len(fi); av = {g[0] for g in s.S}; mot = lambda i, k: _bout("%s corde, %s." % (ORDINAL[k + 1], RANG[fi[i % n]["rapport_corde"]]))
        if n < 2: return
        S0 = s.S; s.S = [[i] for i in range(n)]; P = [s._place(i) - .1 for i in range(n)]; s.S = S0; memo = {}
        def cout(i, l):
            """Une série de l virages qui commence au virage i."""
            if (i, l) not in memo:
                T = P[i % n]; D = _d("%s à la corde." % ORDINAL[fi[i % n]["rapport_corde"]]); k = 0
                if l == 1: k = int(D <= T)
                else:
                    x = 0.0
                    while k < l and x + mot(i + k, k) <= T: x += mot(i + k, k); k += 1
                    k = max(k, int(D <= T))
                memo[i, l] = 100 * (l - k) + sum(2 for j in range(1, l) if (i + j) % n in av) + (0 if i % n in av else 8) + .5 * l * (l - 1)
            return memo[i, l]
        bon = None
        for dep in range(min(n, SV.SERIE_MAX)):
            C = [0.0] + [1e9] * n; Q = [0] * (n + 1)
            for e in range(1, n + 1):
                for l in range(1, min(SV.SERIE_MAX, e) + 1):
                    x = C[e - l] + cout(dep + e - l, l)
                    if x < C[e] - 1e-9: C[e] = x; Q[e] = l
            if bon is None or C[n] < bon[0] - 1e-9:
                G = []; e = n
                while e: G.insert(0, [(dep + q) % n for q in range(e - Q[e], e)]); e -= Q[e]
                bon = (C[n], G)
        s.S = sorted(bon[1], key=lambda g: g[0]); s.Z = [(fi[g[0]]["entree"]["npos_freinage"], fi[g[-1]]["sortie"]["npos"]) for g in s.S]
    def _temps(s, f, npos, v):
        """Le temps qu'il reste pour la voix, le même que celui de la régie : sinon elle coupe la fin, et la fin est parfois une corde."""
        ms = max(v, 60.0) / 3.6; x = s.c._avant_frein(f, npos, ms); d = (f["entree"]["npos_freinage"] - npos) % 1.0 * s.c.L / ms * .93
        return min(x - SV.MARGE_S - SURETE_S, min(d, MS_SURETE * x) - .1 - TIC_S) - SV.LATENCE_S

    def _conseils(s, nom, code):
        """Les conseils écrits pour CE virage qui corrigent cette faute."""
        try: import conseils as CS; T = CS._de(s.c); fi = next(f for f in s.c.fiches if f["nom"] == nom); return [x for x, _, C in T.table.get(nom) or [] if not re.match(r"(Freine|Vise) \d", x) and (code in C or T.famille.get(code) in C) and T._vrai(x, fi)]
        except Exception: return []
    def formes(s, f, mo, code):
        r = reperes(f, s.c.L) or {"m": 0, "vc": 0}; F = FORMES[code]; L = [rappel_(mo, code) if x == "*" and code in RAFALE else x.format(ou=OU[mo], m=r["m"], vc=r["vc"]) for x in F if x != "*" or code in RAFALE]
        L[2:2] = s._conseils(f["nom"], code); vu = set(); return [x for x in L if not (x in vu or vu.add(x)) and _voix(x)]
    def _suivre(s, f):
        """Le passage qui vient de se finir à ce virage : ce qui est corrigé sort de la liste."""
        a = s.c.derniers.get(f["nom"]); n = f["nom"]
        if a is None or s.vus_a.get(n) == id(a): return a
        s.vus_a[n] = id(a); ici = {FAMILLE.get(c, c) for _, c, _ in fautes(a, s.c, n)}
        for k in [k for k in s.sus if k[0] == n]:
            q = s.sus[k]; q["la"] = k[1] in ici
            if not q["la"]: q["corrige"] = True
        return a
    def remarque(s, f, t, dernier=True, serie=None):
        """[(étape, phrase, secondes, faute)] à dire à ce virage, la plus chère d'abord ; seulement du neuf."""
        a = s._suivre(f); n = f["nom"]; out = []
        if a is None:
            if n in s.neufs: return []
            r = reperes(f, s.c.L); L = (["Freine %d mètres avant la corde." % r["m"]] if r and f["entree"].get("fort", True) else []) + [x for x in (getattr(s.c, "conseils", {}).get(n) or {}).get("conseils", []) if not x.startswith(("Freine 1", "Freine 2", "Vise "))]
            return [("entree" if x.startswith("Freine ") else "corde", x, .2, None) for x in L if _voix(x)][:1]
        for mo, code, p in fautes(a, s.c, n):
            k = (n, FAMILLE.get(code, code)); q = s.sus.get(k); F = s.formes(f, mo, code)
            if q and q.get("corrige"): neuf = [x for x in F if x not in q["dits"]] or (F if s.c.tour - q["tour"] >= REVENUE_TOURS else [])
            elif q and s.c.tour - q["tour"] < SILENCE_TOURS: continue
            else:
                neuf = [x for x in F if not q or x not in q["dits"]]
                if not neuf and p >= CHER_S and s.c.tour - q["tour"] >= REVENUE_TOURS: neuf = [x for x in F if s.c.tour - s.ici.get((serie, x), -99) > REVENUE_TOURS]
            x = next((x for x in neuf if t - s.dernieres.get(x, -1e9) > REPOS_PHRASE_S and s.c.tour - s.ici.get((serie, x), -9) >= SILENCE_TOURS and x not in [z[1] for z in out] and (dernier or x not in ENTRE_DEUX) and not any(contraires(x, z[1]) for z in out) and not s._prudence(n, x)), None)
            if x: out.append((mo, x, p, k))
        return out
    def _prudence(s, n, x):
        """Vrai si, à ce virage, on vient de lui demander la douceur et que x dit le contraire."""
        p = s.doux.get(n); return bool(p) and s.c.tour - p[0] <= PRUDENCE_TOURS and not PRUDENCE.search(x) and contraires(x, p[1])
    def _retenir(s, k, x, t, serie=None):
        if k and PRUDENCE.search(x): s.doux[k[0]] = (s.c.tour, x)
        s.dernieres[x] = t; s.ici[serie, x] = s.c.tour
        if k:
            q = s.sus.setdefault(k, {"dits": set()}); q.pop("corrige", None); q["dits"] = {x} if x in q["dits"] else q["dits"] | {x}; q["tour"] = s.c.tour
    def presse(s, t):
        'Voir CLAUDE.md.'
        return s.k is not None and s.dans is None and not s.dit and s.T < CHRONO_S + 3.0

    def phrase(s, F, T, t):
        """(texte, [remarques dites]) : ce qui tient dans T secondes, le plus utile d'abord, dans l'ordre de la route."""
        M = []; n = len(F); R = sorted(((z, i) for i, f in enumerate(F) for z in s.remarque(f, t, i == n - 1, F[0]["nom"])), key=lambda q: -q[0][2])[:2 if n < 3 else 3]
        def aj(i, mo, rg, x, poids, quoi=None): M.append((i, MO.index(mo) if mo else -1, rg, x, poids, quoi))
        if n > 1: aj(-1, None, 0, ENCH[n], 1.0)
        for i, f in enumerate(F):
            gc, gs, ge = f["rapport_corde"], f.get("rapport_sortie"), _entree(s.c, f, s.c.L)
            if ge in ORDINAL and ge != gc and (n == 1 or i == 0): aj(i, "entree", 0, "%s à l'entrée." % ORDINAL[ge], 3.0)
            aj(i, "corde", 0, "%s à la corde." % ORDINAL[gc] if n == 1 else "%s corde, %s." % (ORDINAL[i + 1], RANG[gc]), None)
            if gs in ORDINAL and gs != gc and i == n - 1: aj(i, "sortie", 0, "%s en sortie." % ORDINAL[gs], 4.0)
        for r, ((mo, x, p, k), i) in enumerate(R): aj(i, "corde" if x == GAZ[1] or i and mo == "entree" else mo, 2 if x == GAZ[1] else 1, x, 5.0 if r == 0 else 2.5, (F[i]["nom"], k, x))
        M.sort(key=lambda m: m[:3]); M = [m for m in M if m[4] is None or _voix(m[3])]; libres = [j for j, m in enumerate(M) if m[4] is not None]; best = None
        for q in range(len(libres) + 1):
            for sans in itertools.combinations(libres, q):
                G = [m for j, m in enumerate(M) if j not in sans]; x = " ".join(m[3] for m in G); d = sum(_bout(m[3]) for m in G)
                if d <= min(T, MAXI_S):
                    v = (sum(m[4] or 0 for m in G), -d)
                    if best is None or v > best[0]: best = (v, x, [m[5] for m in G if m[5]])
        return (best[1], best[2]) if best else (None, [])
    def mesure(s, npos, v_kmh, t, bavard=False):
        c = s.c
        for j, (a, z) in enumerate(s.Z):
            if (npos - a) % 1.0 < (z - a) % 1.0 or (a - npos) % 1.0 < 1e-6:
                if s.dans != j: s.dans = j; s.t_in = t; s.pret = None
                return []
        if s.dans is not None: s.dans = None; s.k = None
        k = min(range(len(s.S)), key=lambda j: (s.Z[j][0] - npos) % 1.0); F = [c.fiches[i] for i in s.S[k]]
        if k != s.k: s.k = k; s.dit = False; s.t_sortie = t; s.T = 99.0; s.pret = None
        if v_kmh < 40: s.T = 99.0
        if s.dit or v_kmh < 40 or t < c.parle: return []
        if t < getattr(c, "occupe", 0.0): return []
        T = s._temps(F[0], npos, v_kmh); s.T = T
        if T <= .4 or T > MAXI_S + AVANCE_S: return []
        if F[0]["entree"]["npos_freinage"] < npos:
            if T - (1.0 - npos) * c.L / (max(v_kmh, 60.0) / 3.6) > CHRONO_S + 3.0: s.t_ligne = t; return []
        elif t - getattr(s, "t_ligne", -9.0) < 1.0 and T > CHRONO_S + 3.0: return []
        if all(f["nom"] in (getattr(c, "hors", None) or ()) for f in F): return []
        if s.pret is None: q = s.phrase(F, MAXI_S, t)[0] or ""; _faite(q); s.pret = _d(q)
        if T > s.pret + AVANCE_S: return []
        x, dits = s.phrase(F, T, t)
        _faite(x)
        if x is None:
            x = next((y for y in SV.annonces(F)[::-1] if _d(y) <= T), None) or next((y for y in [" ".join("%s corde, %s." % (ORDINAL[i + 1], RANG[f["rapport_corde"]]) for i, f in enumerate(F[:q])) for q in range(len(F) - 1, 1, -1)] + ["%s à la corde." % ORDINAL[F[0]["rapport_corde"]]] if _d(y) <= T), None)
            if x is None: return []
        _faite(x)
        s.dit = True; [s._retenir(q[1], q[2], t, F[0]["nom"]) for q in dits]; s.neufs |= {f["nom"] for f in F}
        c.parle = t + SV.LATENCE_S + _d(x) + .36; c.quoi[x] = ("avant", F[0]["nom"]); [c.annonces.add(f["nom"]) for f in F]
        return [("trajectoires", x, "annonce conduite %s à %.1f s du freinage | %s" % ("+".join(f["nom"] for f in F), T, [q[1] and q[1][1] for q in dits]))]

_dit = {}
def actif(coach): return coach is not None and getattr(coach, "actif", False) and coach.mode() == "conduite"
def bilan(texte):
    """Le chrono, « non valide », « le meilleur du jour ». Les secondes à gagner et la note restent à l'écran."""
    import regie; B = re.split(r"(?<=[.!]) ", texte or ""); return " ".join(b for i, b in enumerate(B) if i == 0 or regie.GARDE.search(b))
def filtrer(coach, genre, sujet, texte):
    """Vrai si cette phrase doit être tue en mode conduite."""
    if not actif(coach) or genre in ("securite", "reponse", "scenario", "avant", "recompense", "depart"): return False
    if sujet == "chronos" and genre == "bilan": return False
    if genre in ("apres", "compliment") or genre == "bilan" and sujet == "trajectoires" or "tout va bien" in texte: return True
    k = "pneus" if "pneu" in texte.lower() else texte; q = _dit.get(k)
    if q and q[0] is coach and 0 <= coach.tour - q[1] < RAPPELER_TOURS: return True
    _dit[k] = (coach, coach.tour); return False

_E = set(); _FAITES = set()
def _faite(x):
    """Cette phrase vient d'ici : ses bouts seront collés serré, quels que soient les conseils dedans."""
    if not x: return
    import voix_piper as VP; B = V.bouts(V.ecrit(VP.dicible(x)))
    if len(_FAITES) > 3000: _FAITES.clear()
    _FAITES.update(" ".join(B[:k]) for k in range(2, len(B) + 1))
def est(t):
    """Vrai si la phrase vient de ce mode : ses bouts sont collés serré (« très rapidement »)."""
    if not _E: _E.update([V.ecrit(x) for x in phrases()] + [V.ecrit(x) for f in FORMES.values() for x in f if "{" not in x and x != "*"])
    if t in _FAITES: return True
    B = V.bouts(t); return len(B) > 1 and any(re.search(r"à la corde\.$|^\w+ corde, \w+\.$", b) for b in B) and all(b in _E or re.match(r"(Freine|Vise|Reste à fond jusqu'à) .+ mètres|La dernière fois, |Vise |Rapport trop |Tourne plus franchement ", b) for b in B) and not all(re.match(r"\w+ corde, \w+\.$|\w+ (à la corde|en sortie)\.$", b) for b in B)
def phrases(fiches=None, L=None):
    """Les bouts à fabriquer d'avance. Avec les fiches d'un circuit : aussi ses vitesses et ses distances."""
    r = range(1, 9); out = list(ENCH.values()) + re.split(r"(?<=\.) ", ANNONCE) + ["%s %s." % (ORDINAL[g], o) for g in r for o in OU.values()] + ["%s corde, %s." % (ORDINAL[k], RANG[g]) for k in range(1, SV.SERIE_MAX + 1) for g in r]
    out += [x for F in FORMES.values() for x in F if "{" not in x and x != "*"] + [x.format(ou=o) for F in FORMES.values() for x in F if "{ou}" in x for o in OU.values()]
    out += [rappel_(mo, c) for c in FORMES if c in RAFALE for mo in MO]
    for f in fiches or []: q = reperes(f, L); out += [x.format(m=q["m"], vc=q["vc"]) for F in FORMES.values() for x in F if "{m}" in x or "{vc}" in x] if q else []
    vu = set(); return [x for x in out if not (x in vu or vu.add(x))]
if __name__ == "__main__":
    import json, os, sys
    for n in sys.argv[1:] or ["road_atlanta"]: I = json.load(open(os.path.join(SV.RAC, "circuits", n, "IDEAL_VIRAGES.json"), encoding="utf-8")); X = phrases(I["virages"], I["longueur_m"]); M = [x for x in X if not _voix(x)]; print(n, len(X), "bouts,", len(M), "sans voix :", M)
