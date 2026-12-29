# -*- coding: utf-8 -*-
"LES VIRAGES QUI ARRIVENT D'ABORD ."
import json, os
import note_chrono as NC
from parlotte import ORDINAL, RANG, RAFALE, duree_rafale as duree
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI)
PLACE_S = 2.9
SERIE_MAX = 5
LATENCE_S, MARGE_S, SILENCE_S = .35, .15, .25
REPROCHE_S = .20
TOT_S = 9.0
RAPPEL_APRES_S = 5.0
RAPPEL_AVANT_S = 1.2
NUM = {1: "Premier", 2: "Deuxième", 3: "Troisième", 4: "Quatrième", 5: "Cinquième"}; MODES = ("phases", "decouverte")
def actif(c, mode):
    "Entraînement d'abord :"
    return mode in MODES and permis(c)
def permis(c, aventure=False):
    'aventure=True :'
    if os.environ.get("ACE_ANCIENNES_ANNONCES"): return False
    if getattr(c, "_sv_ok", None) is None:
        try: hist = str(json.load(open(os.path.join(RAC, "MODE_ACTIF"), encoding="utf-8")).get("seance", "")).startswith("HIST_")
        except Exception: hist = False
        c._sv_ok = bool(NC.lire(c.dossier)) and all(f.get("rapport_corde") for f in c.fiches); c._sv_hist = hist
    return c._sv_ok and (aventure or not getattr(c, "_sv_hist", False))
def series(fiches, L, temps):
    """Les virages groupés : [[i, j…], …], dans l'ordre du tour. temps(a, b) : secondes de l'IA."""
    n = len(fiches)
    def trou(i):
        a, b = fiches[i]["sortie"]["npos"], fiches[(i + 1) % n]["entree"]["npos_freinage"]
        if (b - a) % 1.0 > .5: return 0.0
        x = temps(a, b); return x if x is not None else ((b - a) % 1.0) * L / 60.0
    G = [trou(i) for i in range(n)]; S = [[0]]
    for i in range(1, n):
        if G[i - 1] < PLACE_S: S[-1].append(i)
        else: S.append([i])
    def couper(s):
        if len(s) <= SERIE_MAX: return [s]
        k = max(range(1, len(s)), key=lambda k: (G[s[k - 1]], -abs(k - len(s) / 2))); return couper(s[:k]) + couper(s[k:])
    return [q for s in S for q in couper(s)]
def _sortie(f): g, r = f.get("rapport_sortie"), f["rapport_corde"]; return "%s en sortie." % ORDINAL[g] if g in ORDINAL and g != r else ""
def annonces(F):
    """Les façons de dire les rapports de cette série, de la plus complète à la plus courte."""
    if len(F) == 1:
        c = "%s à la corde." % ORDINAL[F[0]["rapport_corde"]]; l = "Virage suivant, " + c[0].lower() + c[1:]; s = _sortie(F[0])
        return ([l + " " + s] if s else []) + [l, c]
    x = " ".join("%s corde, %s." % (ORDINAL[k + 1], RANG[f["rapport_corde"]]) for k, f in enumerate(F)); s = _sortie(F[-1])
    return ([x + " " + s] if s else []) + [x]
def reproches(R):
    """R : [(place dans la série, nombre de virages, cause)] -> le texte."""
    if not R: return ""
    if R[0][1] == 1: return "Le virage d'avant. " + R[0][2]["dit"]
    return " ".join("%s virage. %s" % (NUM[k + 1], x["dit"]) for k, n, x in R)
class Suite:
    def __init__(s, c):
        import tours_ia as TI
        s.c = c; s.S = series(c.fiches, c.L, lambda a, b: TI.temps(c.dossier, a, b)); s.k = None; s.dit = s.redit = False; s.t_dit = 0.0; s.fini = None; s.dans = None; s.vus = {}; s.t_in = 0.0; s.t_sortie = 0.0
        s.Z = [(c.fiches[g[0]]["entree"]["npos_freinage"], c.fiches[g[-1]]["sortie"]["npos"]) for g in s.S]
    T = 99.0
    def presse(s, t):
        """Vrai quand les rapports du virage qui arrive restent à dire et que c'est le moment : la régie fait attendre tout le reste."""
        return s.k is not None and s.dans is None and not s.dit and (t - s.t_sortie < 1.0 or s.T < TOT_S + 5.0)
    def _causes(s, j):
        """Ce qu'il y a à reprocher dans la série j, au passage qui vient de finir."""
        out = []; g = s.S[j]
        for k, i in enumerate(g):
            a = s.c.derniers.get(s.c.fiches[i]["nom"]); q = a and a.get("temps"); x = q and q.get("cause")
            if x and s.vus.get(i, -1.0) >= s.t_in and q["ecart"] >= REPROCHE_S: out.append((k, len(g), x, q["ecart"]))
        return out
    def note(s, i, t):
        """coach_arbre vient de noter le virage i."""
        s.vus[i] = t
    def mesure(s, npos, v_kmh, t, bavard):
        """bavard : découverte (pas de reproche ; le côté et le freinage en plus). Rend [(sujet, phrase, journal)]."""
        c = s.c
        for j, (a, z) in enumerate(s.Z):
            if (npos - a) % 1.0 < (z - a) % 1.0 or (a - npos) % 1.0 < 1e-6:
                if s.dans != j: s.dans = j; s.t_in = t
                return []
        if s.dans is not None: s.fini, s.dans = s.dans, None; s.k = None
        k = min(range(len(s.S)), key=lambda j: (s.Z[j][0] - npos) % 1.0); F = [c.fiches[i] for i in s.S[k]]
        if k != s.k: s.k = k; s.dit = s.redit = False; s.t_sortie = t; s.T = 99.0
        if v_kmh < 40: s.T = 99.0
        if v_kmh < 40 or t < c.parle: return []
        ms = max(v_kmh, 60.0) / 3.6; T = c._avant_frein(F[0], npos, ms) - MARGE_S - LATENCE_S; s.T = T
        if T <= 0.4: return []
        A = annonces(F)
        if not s.dit:
            if s.fini is not None and t - s.t_sortie < .6 and s.vus.get(s.S[s.fini][-1], -1.0) < s.t_in: return []
            R = [] if bavard or s.fini != (k - 1) % len(s.S) else s._causes(s.fini)
            if hasattr(c, "hors") and c.hors: R = [r for r in R if c.fiches[s.S[s.fini][r[0]]]["nom"] not in c.hors]
            if all(f["nom"] in getattr(c, "hors", ()) for f in F) and not R: return []
            txt = next((x for x in A if duree(x) <= T), None)
            if txt is None: return []
            if not R and T > duree(txt) + TOT_S: return []
            plus = ""
            if bavard:
                r = __import__("parlotte").reperes(F[0], c.L); su = __import__("decouverte_qualif").lire_su(os.path.basename(c.dossier)).get(F[0]["nom"].replace(" [C]", ""), 0)
                for x in (["Freine %d mètres avant la corde." % r["m"]] if r and su < 3 else []):
                    if duree(txt + " " + x) <= T: plus = x
            garde = sorted(R, key=lambda r: -r[3])
            while garde:
                L = [r[:3] for r in sorted(garde, key=lambda r: r[0])]; x = reproches(L)
                if duree(txt + " " + x) <= T: plus = x; break
                if len(L) == 1:
                    if duree(txt + " " + L[0][2]["dit"]) <= T and L[0][1] == 1: plus = L[0][2]["dit"]
                    break
                garde.pop()
            s.dit = True; s.fini = None; txt = (txt + " " + plus).strip(); d = duree(txt); s.t_dit = t + LATENCE_S + d
            j = "suite %s à %.1f s du freinage | reproches %s" % ("+".join(f["nom"] for f in F), T, [(r[0] + 1, r[2]["code"], r[3]) for r in R])
        else:
            if s.redit or t - s.t_dit < RAPPEL_APRES_S: return []
            txt = A[-1]; d = duree(txt)
            if d > T or T > d + RAPPEL_AVANT_S + .6: return []
            s.redit = True; j = "suite %s redite à %.1f s du freinage" % ("+".join(f["nom"] for f in F), T)
        c.parle = t + LATENCE_S + d + SILENCE_S; c.quoi[txt] = ("avant", F[0]["nom"])
        for f in F: c.annonces.add(f["nom"])
        return [("trajectoires", txt, "annonce " + j)]
def est(t):
    """Vrai si la phrase vient d'ici : sa durée est celle des sons."""
    import re
    if not hasattr(est, "T"): est.T = set(phrases())
    B = re.split(r"(?<=[.!]) ", t or ""); return B[0] in est.T and all(b in est.T or b.startswith("Freine ") for b in B)
def pour_sujet(c, fi, base, budget_s, court=False):
    """Coaching d'un seul sujet : les rapports passent d'abord là aussi (toute la série au premier virage), puis le repère du sujet s'il reste la place."""
    if getattr(c, "_sv_sujet", None) is None: c._sv_sujet = Suite(c)
    k = c.fiches.index(fi); g = next(g for g in c._sv_sujet.S if k in g); F = [c.fiches[i] for i in g[g.index(k):]]; A = annonces(F if g[0] == k else F[:1])
    if court: return A[-1]
    base = (base or "").replace("Virage suivant, ", ""); base = base[:1].upper() + base[1:]
    import re; deja = {"%s à la corde." % o for o in ORDINAL.values()} | {"%s à l'entrée." % o for o in ORDINAL.values()}; base = " ".join(b for b in re.split(r"(?<=[.!]) ", base) if b not in deja)
    return next((x for x in [(a + " " + base).strip() for a in A if base] + A if duree(x) <= budget_s), A[-1])
def phrases():
    """Tous les bouts à fabriquer d'avance (la plupart existent déjà)."""
    r = range(1, 9); out = ["Virage suivant, %s à la corde." % RANG[g] for g in r] + ["%s à la corde." % ORDINAL[g] for g in r] + ["%s en sortie." % ORDINAL[g] for g in r]
    out += ["%s corde, %s." % (ORDINAL[k], RANG[g]) for k in range(1, SERIE_MAX + 1) for g in r] + ["%s virage." % NUM[k] for k in NUM] + ["Le virage d'avant."] + list(NC.MOTS.values())
    return out + ["%s, %s." % (m, x) for m in ("Entrée", "Corde", "Sortie") for x in sorted(set(RAFALE.values()))]
