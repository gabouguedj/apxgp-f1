# -*- coding: utf-8 -*-
'LE CONSEILLER DE RÉGLAGES .'
import csv, glob, io, json, math, os, sys, time
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__))
def _racine():
    'Voir CLAUDE.md.'
    if os.environ.get("ATELIER_ESSAI"): return os.environ["ATELIER_ESSAI"]
    d = ICI
    while not os.path.exists(os.path.join(d, "analyseur", "motec.py")) and os.path.dirname(d) != d: d = os.path.dirname(d)
    return d
A = _racine(); AN = os.path.join(A, "analyseur")
sys.path[:0] = [ICI, AN, os.path.join(A, "lanceur")]
import motec, virages as VI, setups as S, juge_abA as J
HZ = motec.HZ; CONSEIL, ESSAI, HISTO = (os.path.join(AN, x) for x in ("CONSEIL_REGLAGE.json", "ESSAI_REGLAGE.json", "ESSAIS_REGLAGE.jsonl"))

E_AV, E_AR, ROT_AR, CONTRE = 15.0, -10.0, 5.0, -8.0
BLOQUE, PATINE = -.15, .12
SEUIL = {"avant_glisse": 15.0, "arriere_part": 5.0, "blocage_avant": 5.0, "blocage_arriere": 5.0, "patinage_une_roue": 8.0, "patinage": 8.0}
PSI_CIBLE, PSI_MARGE = 25.0, .6
TEMP = (75.0, 110.0)
IA_PLUS = 1.07
ARRET = {"F": 27.7, "R": 30.8}; FROLE_MM = 8.0; FROLE_PCT = 5.0
VOLANT_K = 2700.0
IA_LOIN = 1.20
BONS = 5; MIEUX = 1.08; N_TIRAGES = 400; ATM = 14.696
SOURCES = {"pit": "https://pitsetup.com/en/setups/ferrari-sf-25/monza (lu le 24/12/2026)", "sim": "https://simracingsetup.com/assetto-corsa/assetto-corsa-evo-car-setup-guide/ (lu le 24/12/2026)",
    "psi": "https://steamcommunity.com/app/3058630/discussions/0/595138831417651640 (lu le 24/12/2026 ; un joueur y cite Kunos, l'original n'a pas été vu)"}

def _lis(x, n=2): return np.convolve(np.r_[np.full(n, x[0]), x, np.full(n, x[-1])], np.ones(2 * n + 1) / (2 * n + 1), "valid")
def signaux(s):
    """Les courbes utiles. Le volant agit 3 mesures avant que la voiture tourne ; l'appui du fichier arrive 2 mesures trop tard (mesuré sur 3 séances)."""
    v = np.maximum(s.v, 5); r = _lis(s["ROTY"]); st = _lis(np.roll(s["STEERANGLE"], 3)); ay = _lis(np.roll(s["G_LAT"], -2)) * 9.81
    k = np.abs(r / v); a = k * v * v; K = VOLANT_K
    d = st * np.sign(r); E = d - K * k; rot = np.degrees((r - ay / v) * np.sign(r))
    SR = {x: s["WHEEL_SR_" + x] for x in ("LF", "RF", "LR", "RR")}; av = np.minimum(SR["LF"], SR["RF"]); ar = np.minimum(SR["LR"], SR["RR"]); p1, p2 = np.maximum(SR["LR"], SR["RR"]), np.minimum(SR["LR"], SR["RR"])
    F, G = s["BRAKE"], s["THROTTLE"]; roule = s.v > 12
    return {"K": K, "E": E, "appui": a, "avant_glisse": (E > E_AV) & (a > 6) & roule, "arriere_part": (((E < E_AR) & (rot > ROT_AR)) | (d < CONTRE)) & (a > 4) & roule,
        "blocage_avant": (av < BLOQUE) & (F > 20) & roule, "blocage_arriere": (ar < BLOQUE) & (F > 20) & roule, "patinage_une_roue": (p1 > PATINE) & (p2 <= PATINE / 2) & (G > 30), "patinage": (p2 > PATINE / 2) & (p1 > PATINE) & (G > 30), "freine": F > 20, "gaz": G > 30}
QUAND = {"avant_glisse": ("entree", "milieu", "sortie"), "arriere_part": ("entree", "milieu", "sortie"), "blocage_avant": ("entree",), "blocage_arriere": ("entree",), "patinage_une_roue": ("sortie",), "patinage": ("sortie",)}
def passages(s):
    """Une ligne par virage et par bon tour : la durée du passage et la part de temps de chaque signe, par phase."""
    I = VI.fiche(s.circuit); L = I["longueur_m"]; dec = VI.decalage(s, I); X = signaux(s); out = []
    m = min((t["temps_s"] for t in s.tours), default=0); ok = valides(s)
    for t in s.tours:
        if t["temps_s"] > MIEUX * m or ok.get(t["tour"]) is False: continue
        a, b = t["debut"], t["fin"]; n = s.npos[a:b]
        for i, f in enumerate(I["virages"]):
            z = lambda p: (p - dec) % 1.0; c = z(f["corde"]["npos"]); fr = z(f["entree"]["npos_freinage"]); sui = z(I["virages"][(i + 1) % len(I["virages"])]["entree"]["npos_freinage"])
            r = ((n - c + .5) % 1.0 - .5) * L; deb = -((c - fr) % 1.0) * L - 30; fin = min(160.0, max(40.0, ((sui - c) % 1.0) * L - 10)); Z = {"entree": (r >= deb) & (r < -25), "milieu": np.abs(r) <= 25, "sortie": (r > 25) & (r <= fin)}
            if min(q.sum() for q in Z.values()) < 5: continue
            o = {"seance": s.fichier, "tour": t["tour"], "virage": f["nom"], "famille": VI.famille(f, f["corde"]["vitesse_kmh"]), "duree_s": float(sum(q.sum() for q in Z.values())) / HZ, "v_corde": float(s.v[a:b][Z["milieu"]].min()) * 3.6, "v_corde_ia": f["corde"]["vitesse_kmh"]}
            for g, P in QUAND.items():
                for p in P:
                    q = Z[p] & (X["freine"][a:b] if g.startswith("blocage") else X["gaz"][a:b] if g.startswith("patinage") else True); o[g + "|" + p] = 100 * float(X[g][a:b][Z[p]].sum()) / max(1, q.sum()) if q.sum() >= 6 else None
            out.append(o)
    return out
_csv = {}
def _tours_csv(f):
    "[(chrono en s, valide)] d'un de nos enregistrements."
    if f in _csv: return _csv[f]
    V = []; avant = att = None
    for l in csv.DictReader(io.StringIO(open(f, encoding="utf-8", errors="replace").read().replace("\0", ""))):
        try: tr, d, v = int(l["tour"]), int(l["dernier_tour_ms"]), int(l["tour_valide"])
        except (KeyError, TypeError, ValueError): continue
        if avant and tr != avant[0]: att = avant[1]
        if att is not None and d > 0 and d != avant[2]: V.append((d / 1000, bool(att))); att = None
        avant = (tr, v, d)
    _csv[f] = V; return V
def valides(s):
    """{tour: vrai/faux}. Le jeu dit si un tour est valide dans NOTRE enregistrement (seances\\*.csv), pas dans MoTeC : on les rapproche par les chronos (0,1 s), dans l'enregistrement du même jour qui en partage le plus. Absent = on ne sait pas."""
    if not os.path.exists(s.fichier): return {}
    j = time.localtime(os.path.getmtime(s.fichier)); j = time.strftime("%Y%m%d", j); mieux = {}
    for f in glob.glob(os.path.join(A, "seances", j + "_*.csv")):
        R = {}
        for t in s.tours:
            x = min(_tours_csv(f), key=lambda y: abs(y[0] - t["temps_s"]), default=None)
            if x and abs(x[0] - t["temps_s"]) < .1: R[t["tour"]] = x[1]
        if len(R) > len(mieux): mieux = R
    return mieux
def empreinte(s):
    """Le réglage VRAIMENT chargé, d'après la voiture elle-même. Ce qui ne se voit pas est vide.
    Roues arrière liées : la valeur mini lue = la valeur du garage (45 dans nos 6 fichiers). Freins : la part avant au premier appui (0,5628 pour 55 % dans les 6 fichiers ; pente supposée 1 pour 1 [C]). Pression : ramenée à 70 °C, la température de départ du jeu."""
    b1, b2 = s["BRAKE_TORQUE_LF"] + s["BRAKE_TORQUE_RF"], s["BRAKE_TORQUE_LR"] + s["BRAKE_TORQUE_RR"]; q = (s["BRAKE"] > 30) & (s.v > 30)
    p = [float(np.median((s["TYRE_PRESS_" + r] + ATM) * 343.15 / (s["TYRE_TAIR_" + r] + 273.15) - ATM)) for r in ("LF", "RF", "LR", "RR")]
    return {"diff_precharge": round(float(s["LSD_LOCKING_TORQUE"].min()), 1), "frein_av": round(55 + 100 * (float(np.percentile(b1[q] / (b1[q] + b2[q]), 1)) - .5628), 1) if q.sum() > 100 else None, "pression": round(float(np.mean(p)) + .1, 2), "essence_debut": round(float(s["FUEL"][0]), 1)}
TOLERANCE = {"diff_precharge": 2.0, "frein_av": .3, "pression": .3}
def charge(e, v):
    """La séance roulait-elle avec les valeurs v ? vrai, faux, ou None : pas visible."""
    r = None; v = {**v, "pression": (v["pression_gauche"] + v.get("pression_droite", 22.0)) / 2}
    for k, t in TOLERANCE.items():
        if e.get(k) is None or v.get(k) is None: continue
        if abs(e[k] - v[k]) > t: return False
        r = True
    return r
VISIBLES = ("diff_precharge", "frein_av", "pressions")
def confirme(e, v):
    """Le réglage de départ : faux si la voiture dit autre chose ; vrai si tout ce qui le distingue de l'usine se voit ; None si une partie est invisible (ailerons, hauteurs, inclinaison des roues)."""
    r = charge(e, v); u = S.lire_leviers(open(S.BASE, "rb").read()); return False if r is False else None if any(abs(v.get(k, x) - x) > 1e-3 for k, x in u.items() if k not in VISIBLES and not k.startswith("pression") and k != "essence") else r
def pneus(s):
    """Pneus chauds : la deuxième moitié des bons tours."""
    m = min(t["temps_s"] for t in s.tours); T = [t for t in s.tours if t["temps_s"] <= MIEUX * m]; T = T[len(T) // 2:]; R = {}
    for r in ("LF", "RF", "LR", "RR"):
        p = [float(np.median(s["TYRE_PRESS_" + r][t["debut"]:t["fin"]])) for t in T]; c = [float(np.median(s["TYRE_TAIR_" + r][t["debut"]:t["fin"]])) for t in T]
        R[r] = {"psi": round(float(np.median(p)), 2), "bouge_psi": round(float(max(p) - min(p)), 2), "air_c": round(float(np.median(c)), 1), "depart_psi": round((PSI_CIBLE + ATM) * 343.15 / (float(np.median(c)) + 273.15) - ATM, 2)}
    return R
def droites(s, v=None):
    """Vitesse de pointe, DRS, et la distance au sol ESTIMÉE au-dessus de 250 km/h."""
    v = v or {"hauteur_av": 50.0, "hauteur_ar": 65.0}; q = (np.abs(s["G_LAT"]) < .3) & (s.v > 250 / 3.6) & (s.tour >= 0); R = {"pointe_kmh": round(float(np.percentile(s.v[s.tour >= 0], 99.9)) * 3.6, 1), "drs_ouvert": bool((s["DRS"] > 0).any())}
    for n, x, h in (("avant", "F", v["hauteur_av"]), ("arriere", "R", v["hauteur_ar"])):
        g = h - ((s["SUS_TRAVEL_L" + x] + s["SUS_TRAVEL_R" + x]) / 2 - ARRET[x])[q] if q.sum() > 300 else None; R["sol_%s_mm" % n] = None if g is None else round(float(np.percentile(g, 5)), 1); R["frole_%s_pct" % n] = None if g is None else round(100 * float((g < FROLE_MM).mean()), 1)
    return R
def plateau(L):
    """Contrôle du seuil de 15 degrés : l'appui (g) selon le volant en trop, par tranche de vitesse, sur plusieurs séances."""
    X = [(s.v, signaux(s)) for s in L]; v = np.concatenate([a for a, _ in X]); E = np.concatenate([b["E"] for _, b in X]); a = np.concatenate([b["appui"] for _, b in X]) / 9.81; B = [(0, 5), (5, 10), (10, 15), (15, 20), (20, 30), (30, 45)]
    return {"%d-%d km/h" % (x * 3.6, y * 3.6): [round(float(np.median(a[q])), 2) if (q := (v > x) & (v <= y) & (a > .4) & (E > e) & (E <= f)).sum() > 40 else None for e, f in B] for x, y in ((25, 32), (32, 40), (40, 50), (50, 60))}

def signes(P):
    """Un signe par (symptôme, phase, famille de virage), avec sa fourchette et la part de la voiture."""
    R = []; tir = np.random.default_rng(24122026); cle = sorted({(p["seance"], p["tour"]) for p in P}); num = {c: i for i, c in enumerate(cle)}; nt = len(cle)
    if nt < 3: return R
    poids = np.array([np.bincount(tir.integers(0, nt, nt), minlength=nt) for _ in range(N_TIRAGES)])
    for g, PH in QUAND.items():
        for ph in PH:
            for fam in sorted({p["famille"] for p in P}):
                vir = sorted({p["virage"] for p in P if p["famille"] == fam}); X = np.full((len(vir), nt), np.nan); D = np.full((len(vir), nt), np.nan); IA = {}
                for p in P:
                    if p["famille"] != fam or p.get(g + "|" + ph) is None: continue
                    i, j = vir.index(p["virage"]), num[(p["seance"], p["tour"])]; X[i, j] = p[g + "|" + ph]; D[i, j] = p["duree_s"]; IA.setdefault(p["virage"], []).append(p["v_corde_ia"] / max(p["v_corde"], 1))
                garde = (~np.isnan(X)).sum(1) >= 3
                if not garde.any(): continue
                X, D, vir = X[garde], D[garde], [w for w, k in zip(vir, garde) if k]
                def calcul(w):
                    """w : combien de fois chaque tour est tiré. Moyenne des virages ; et la même chose sur le tiers des passages les plus rapides."""
                    tout, bien = [], []
                    for x, d in zip(X, D):
                        o = [j for j in np.argsort(np.where(np.isnan(d), 1e9, d)) if not np.isnan(x[j]) and w[j]]
                        if not o: continue
                        n = np.repeat(o, w[o]); tout.append(x[n].mean()); bien.append(x[n[:max(1, math.ceil(len(n) / 3))]].mean())
                    m = float(np.mean(tout)) if tout else 0.0; return m, float(np.mean(bien)) / m if m > 0 and bien else None
                m, c = calcul(np.ones(nt, int)); T = [calcul(w) for w in poids]; ms = [x[0] for x in T]; cs = [min(1.5, x[1]) for x in T if x[1] is not None]
                if m < SEUIL[g] / 3: continue
                bas, haut = np.percentile(ms, [10, 90]); cb, ch = np.percentile(cs, [10, 90]) if len(cs) > N_TIRAGES / 2 else (0, 1.5); ia = {w: float(np.median(IA[w])) for w in vir}; pv = {w: float(np.nanmean(x)) for w, x in zip(vir, X)}; pire = sorted(pv, key=lambda w: -pv[w]); lourds = [w for w in pire if pv[w] >= SEUIL[g]] or pire[:1]
                ia_vite, ia_loin = (g == "avant_glisse" and np.median([ia[w] for w in lourds]) > x for x in (IA_PLUS, IA_LOIN))
                qui = "pilote" if ch < .5 or ia_loin else "voiture" if cb >= .5 and not ia_vite else "les deux" if cb >= .5 else "pas clair"
                R.append({"signe": g, "phase": ph, "famille": fam, "valeur_pct": round(m, 1), "fourchette_pct": [round(float(bas), 1), round(float(haut), 1)], "sur": bool(bas >= SEUIL[g]), "gravite": round(m / SEUIL[g], 2), "part_voiture": round(min(1.0, c), 2) if c is not None else None, "part_voiture_fourchette": [round(float(min(1, cb)), 2), round(float(min(1, ch)), 2)],
                    "qui": qui, "ia_plus_vite": bool(ia_vite), "ia_bien_plus_vite": bool(ia_loin), "corde_ia_sur_lui": round(float(np.median([ia[w] for w in lourds])), 2), "virages": lourds[:3], "par_virage_pct": {w: round(pv[w], 1) for w in pire}, "tours": nt})
    return sorted(R, key=lambda r: -r["gravite"])
def choisir_seances(circuit=None):
    """La dernière séance (ou la dernière sur ce circuit) ; s'il y a moins de 5 bons tours, on ajoute les précédentes du même circuit roulées avec la même voiture. Jamais sec et pluie ensemble."""
    F = sorted(glob.glob(os.path.join(AN, "brut", "*.ld")), key=os.path.getmtime, reverse=True); L = []; n = 0; e0 = None; ciel = None
    for f in F:
        c = motec.circuit(f)
        if not c or (circuit and c != circuit): continue
        s = motec.Seance(f)
        if not s.tours: continue
        e = empreinte(s); w = VI.meteo.pluie(os.path.getmtime(f))
        if e0 is None: e0, ciel, circuit = e, w, c
        elif w != ciel or charge(e, e0) is False: continue
        ok = valides(s); m = min(t["temps_s"] for t in s.tours); L.append(s); n += sum(t["temps_s"] <= MIEUX * m and ok.get(t["tour"]) is not False for t in s.tours)
        if n >= BONS or len(L) >= 3: break
    return circuit, L, bool(ciel)

LENT = ("gros freinage", "virage lent"); VITE = ("virage moyen", "virage rapide")
REMEDES = [
    ("avant_glisse", None, VITE, "aileron_av", 1, "publiée", "pit", "L'avant tient mieux, tu tournes moins le volant. Peut-être un peu moins vite tout droit."),
    ("avant_glisse", ("entree",), LENT, "diff_precharge", -15, "publiée", "pit", "La voiture tourne plus volontiers quand tu lâches le frein. L'arrière bouge un peu plus."),
    ("avant_glisse", ("milieu",), LENT, "hauteur_ar", 2.5, "publiée", "pit", "La voiture tourne mieux au milieu du virage. L'arrière est un peu moins calme."),
    ("avant_glisse", ("sortie",), LENT, "diff_sortie", -.05, "[C]", None, "La voiture élargit moins quand tu remets les gaz."),
    ("avant_glisse", None, None, "aileron_av", 1, "publiée", "pit", "L'avant tient mieux, tu tournes moins le volant."),
    ("arriere_part", ("entree",), None, "frein_av", 1, "publiée", "sim", "L'arrière reste en place quand tu freines."),
    ("arriere_part", ("entree",), LENT, "diff_precharge", 15, "publiée", "pit", "L'arrière est plus calme quand tu lèves le pied. La voiture tourne un peu moins."),
    ("arriere_part", ("sortie",), LENT, "diff_sortie", -.05, "[C]", None, "L'arrière part moins quand tu remets les gaz."),
    ("arriere_part", None, None, "aileron_ar", 1, "publiée", "pit", "L'arrière tient mieux. Un peu moins vite tout droit."),
    ("blocage_avant", None, None, "frein_av", -1, "publiée", "sim", "Les roues avant se bloquent moins au freinage."),
    ("blocage_arriere", None, None, "frein_av", 1, "publiée", "sim", "Les roues arrière se bloquent moins au freinage."),
    ("patinage_une_roue", None, None, "diff_precharge", 15, "publiée", "pit", "La roue intérieure patine moins à la sortie. La voiture tourne un peu moins."),
    ("patinage", None, None, "diff_sortie", -.05, "[C]", None, "Les roues arrière patinent moins quand tu remets les gaz."),
    ("patinage", None, None, "aileron_ar", 1, "publiée", "pit", "L'arrière colle plus à la route. Un peu moins vite tout droit.")]
DIRE = {"avant_glisse": "L'avant glisse : la voiture ne tourne pas assez", "arriere_part": "L'arrière part", "blocage_avant": "Les roues avant se bloquent", "blocage_arriere": "Les roues arrière se bloquent", "patinage_une_roue": "Une roue arrière patine", "patinage": "Les roues arrière patinent"}
GESTE = {"avant_glisse": "Freine un peu plus tôt, puis tourne moins le volant.", "arriere_part": "Relâche le frein et remets les gaz plus doucement.", "blocage_avant": "Relâche un peu la pédale quand la voiture ralentit.", "blocage_arriere": "Appuie moins fort au début du freinage.", "patinage_une_roue": "Remets les gaz plus doucement.", "patinage": "Remets les gaz plus doucement."}
QUAND_DIRE = {"entree": "au freinage", "milieu": "au milieu du virage", "sortie": "à la sortie"}
FAMILLE = {"gros freinage": "après les gros freinages", "virage lent": "dans les virages lents", "virage moyen": "dans les virages moyens", "virage rapide": "dans les virages rapides"}
def valeurs(circuit, id=None):
    """Toutes les valeurs du réglage : l'usine, plus ce que change le réglage choisi dans APXGP."""
    r = S.lister(circuit); i = id or r["choisi"]; s = next(x for x in S.tous(circuit) if x["id"] == i); return i, s, {**S.lire_leviers(open(S.BASE, "rb").read()), **{x["levier"]: x["apres_v"] for x in s["change"]}}
def deja(circuit):
    """Les changements déjà essayés sur ce circuit et pas gagnés : on ne les repropose pas, on passe au suivant."""
    try: return {(x["levier"], x["apres_v"]) for x in map(json.loads, open(HISTO, encoding="utf-8")) if x["circuit"] == circuit and x["reponse"] != "B"}
    except (OSError, ValueError): return set()
def changement(lev, pas, v, circuit):
    """Le levier, sa valeur d'avant et d'après, dans les bornes de setups.py. « pressions » = les quatre pneus ensemble : un seul changement pour lui, deux leviers dans le fichier."""
    L = ("pression_gauche", "pression_droite") if lev == "pressions" else (lev,)
    if any(k not in S.CHEMINS or v.get(k) is None for k in L): return None
    Y = {k: S.borne(k, v[k] + pas) for k in L}; k = L[-1]
    if all(abs(Y[x] - v[x]) < 1e-6 for x in L) or (lev, Y[k]) in deja(circuit): return None
    return {"levier": lev, "leviers": Y, "quoi": "Pression des quatre pneus" if lev == "pressions" else S.QUOI[lev][0], "avant": S.ecrit(k, v[k]), "apres": S.ecrit(k, Y[k]), "avant_v": v[k], "apres_v": Y[k]}
def un_changement(R, pn, dr, v, circuit, ia_max, e):
    """UN seul changement. Ordre [C] : les pneus d'abord (hors de leur plage, le reste ment), puis le signe sûr le plus grave que la voiture explique, puis la butée, puis la vitesse de pointe."""
    psi = float(np.median([x["psi"] for x in pn.values()])); manque = PSI_CIBLE - psi; bouge = max(x["bouge_psi"] for x in pn.values())
    if abs(manque) > PSI_MARGE + bouge / 2:
        pas = max(-1.0, min(1.0, round(float(np.median([x["depart_psi"] for x in pn.values()])) - e["pression"], 1))); c = changement("pressions", pas, v, circuit)
        if c: return {**c, "signe": "pression", "qui": "voiture", "probleme": "Tes pneus sont %s gonflés une fois chauds" % ("trop peu" if manque > 0 else "trop"), "pourquoi": "Chauds, ils sont à %s. La consigne pour cette voiture est %s." % (_n(psi), _n(PSI_CIBLE)), "voir": "Des pneus plus près de %s une fois chauds. La voiture répond plus vite au volant." % _n(PSI_CIBLE), "marque": "publiée (cible, relayée) + mesurée (calcul de la pression de départ)", "source": SOURCES["psi"], "temoin": {"quoi": "pression", "sens": 1 if manque > 0 else -1}}
    for r in R:
        if not r["sur"] or r["gravite"] < 1 or r["qui"] not in ("voiture", "les deux"): continue
        for g, ph, fa, lev, pas, marque, src, voir in REMEDES:
            if g != r["signe"] or (ph and r["phase"] not in ph) or (fa and r["famille"] not in fa): continue
            c = changement(lev, pas, v, circuit)
            if c: return {**c, "signe": g, "phase": r["phase"], "famille": r["famille"], "qui": r["qui"], "probleme": "%s %s" % (DIRE[g], FAMILLE[r["famille"]]), "pourquoi": _pourquoi(r), "voir": voir, "marque": marque, "source": SOURCES.get(src), "temoin": {"quoi": g + "|" + r["phase"], "famille": r["famille"], "sens": -1}}
    for x, lev, pas in (("arriere", "hauteur_ar", 2.5), ("avant", "hauteur_av", 1)):
        if (dr["frole_%s_pct" % x] or 0) > FROLE_PCT and (c := changement(lev, pas, v, circuit)): return {**c, "signe": "sol", "qui": "voiture", "probleme": "La voiture touche le sol à pleine vitesse", "pourquoi": "À plus de 250 km/h, %s frôle la piste %d %% du temps. C'est une estimation." % ("l'arrière" if x == "arriere" else "l'avant", dr["frole_%s_pct" % x]), "voir": "Moins de chocs en ligne droite.", "marque": "publiée (remède) + [C] (estimation)", "source": SOURCES["pit"], "temoin": {"quoi": "sol_" + x, "sens": 1}}
    if ia_max and ia_max - dr["pointe_kmh"] > 8 and dr["drs_ouvert"] and (c := changement("aileron_ar", -1, v, circuit)): return {**c, "signe": "pointe", "qui": "voiture", "probleme": "Tu manques de vitesse en ligne droite", "pourquoi": "Tu roules %d km/h moins vite que l'IA au bout de la ligne droite, DRS ouvert." % round(ia_max - dr["pointe_kmh"]), "voir": "Plus de vitesse tout droit. L'arrière tient un peu moins.", "marque": "publiée", "source": SOURCES["pit"], "temoin": {"quoi": "pointe", "sens": 1}}
    return None
def _geste(r): return "Passe un peu plus vite à chaque tour et tourne moins le volant : l'air plaque la voiture quand elle va vite." if r["ia_bien_plus_vite"] and r["signe"] == "avant_glisse" else GESTE[r["signe"]]
def _n(x): return ("%.1f" % x).replace(".", ",")
def _pourquoi(r):
    q = "même dans tes meilleurs passages" if (r["part_voiture"] or 0) >= .5 else "surtout dans tes moins bons passages"
    t = "%s, %d %% du temps, %s. Surtout : %s." % (QUAND_DIRE[r["phase"]].capitalize(), round(r["valeur_pct"]), q, ", ".join(r["virages"]))
    return t + (" L'IA y passe plus vite avec la même voiture : le réglage aide, ta conduite compte aussi." if r["ia_plus_vite"] else "")
def conseil(L, circuit, v, id_depart, mouille=False):
    """Pur calcul : des séances et les valeurs du réglage de départ -> le conseil."""
    P = [p for s in L for p in passages(s)]; nt = len({(p["seance"], p["tour"]) for p in P}); C = {"version": 1, "ecrit_le": time.strftime("%Y-%m-%d %H:%M"), "circuit": circuit, "circuit_nom": S.NOMS[circuit][0], "pluie": mouille, "seances": [os.path.basename(s.fichier) for s in L], "tours": nt, "depart": id_depart, "carte": None}
    if nt < BONS: return {**C, "etat": "attendre", "phrase": "Encore %d tour%s propre%s sur ce circuit, et je te propose un réglage." % (BONS - nt, "s" if BONS - nt > 1 else "", "s" if BONS - nt > 1 else "")}
    s = L[0]; e = empreinte(s); R = signes(P); pn = pneus(s); dr = droites(s, v); ia = S.charger("BIBLIOTHEQUE.json", {}).get("circuits", {}).get(circuit, {}).get("mesures", {}).get("vitesse_maxi")
    C.update(empreinte=e, depart_confirme=confirme(e, v), signes=R, pneus=pn, droites=dr, pointe_ia_kmh=ia); at = float(np.median([x["air_c"] for x in pn.values()])); C["pneus_temperature"] = "froids" if at < TEMP[0] else "chauds" if at > TEMP[1] else "bons"
    c = None if mouille else un_changement(R, pn, dr, v, circuit, ia, e); mien = next((r for r in R if r["sur"] and r["gravite"] >= 1 and r["qui"] == "pilote"), None)
    if mouille: return {**C, "etat": "attendre", "phrase": "Sous la pluie, je ne touche pas au réglage : je n'ai pas encore assez de mesures."}
    if c: return {**C, "etat": "propose", "carte": c, "phrase": c["probleme"] + ".", "a_toi": None if not mien else "%s %s, %s : ça, c'est toi. %s" % (DIRE[mien["signe"]].split(" :")[0], QUAND_DIRE[mien["phase"]], FAMILLE[mien["famille"]], _geste(mien))}
    if mien: return {**C, "etat": "conduite", "phrase": "%s, %s. %s : c'est d'abord ta conduite, pas la voiture. %s" % (DIRE[mien["signe"]], QUAND_DIRE[mien["phase"]], "L'IA y passe beaucoup plus vite avec la même voiture" if mien["ia_bien_plus_vite"] else "Pas dans tes meilleurs passages", _geste(mien))}
    return {**C, "etat": "rien", "phrase": "Rien de net à corriger sur la voiture. Garde ce réglage."}
def ecrire(p, d):
    with open(p + ".part", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(p + ".part", p)
def lire(p):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return None
def faire_conseil(circuit=None):
    c, L, w = choisir_seances(circuit)
    if not L: return {"ok": False, "texte": "Aucune séance à lire."}
    i, _, v = valeurs(c); d = conseil(L, c, v, i, w); ecrire(CONSEIL, d); return {"ok": True, **d}

ORDRE = ["A", "B", "A"]; NOM_PHASE = {"A": "réglage de départ", "B": "nouveau réglage"}
def essayer():
    """Le bouton « Essayer » : fabrique le réglage B (dans setups\\), retient A, et ouvre l'essai sur A."""
    C = lire(CONSEIL); X = lire(ESSAI)
    if X and X["etat"] == "en_cours": return etat()
    if not C or C.get("etat") != "propose": return {"ok": False, "texte": "Pas de réglage à essayer pour l'instant."}
    c = C["circuit"]; r = S.lister(c)
    if r.get("impose"): return {"ok": False, "texte": "L'aventure impose le réglage de cette course."}
    a, s, v = valeurs(c, C["depart"]); k = C["carte"]; base = S.lire_leviers(open(S.BASE, "rb").read()); b = S._perso(c, s, base, {**v, **k["leviers"]}, {"seance": C["seances"][0], "phrase": k["probleme"] + ".", "proposition": k})
    ecrire(ESSAI, {"etat": "en_cours", "circuit": c, "circuit_nom": C["circuit_nom"], "A": a, "B": b, "ordre": list(ORDRE), "phase": 0, "debut_phase": time.time(), "tours": [[] for _ in ORDRE], "carte": k, "valeurs_A": {**v}, "valeurs_B": {**v, **k["leviers"]}, "commence_le": time.strftime("%Y-%m-%d %H:%M"), "refus": None, "verdict": None}); S.choisir(c, a); return etat()
def reglage_de_la_phase(circuit):
    """Pour le lancement (entrainement.py) : l'identifiant du réglage à poser, si un essai est en cours sur ce circuit."""
    X = lire(ESSAI); return X[X["ordre"][X["phase"]]] if X and X["etat"] == "en_cours" and X["circuit"] == circuit else None
def reglage_garde(circuit):
    """Pour le lancement : le dernier réglage qui a GAGNÉ un essai sur ce circuit. Sans cela, le lancement remettrait « Conseillé » et le gain serait perdu."""
    try: L = [x for x in map(json.loads, open(HISTO, encoding="utf-8")) if x["circuit"] == circuit and x["reponse"] == "B"]
    except (OSError, ValueError): return None
    return L[-1]["garde"] if L and L[-1]["garde"] in [s["id"] for s in S.tous(circuit)] else None
def tours_en_morceaux(s):
    """[(numéro du tour, [temps de chaque morceau])] pour les tours valides. La somme des morceaux = le tour."""
    I = VI.fiche(s.circuit); dec = VI.decalage(s, I); ok = valides(s); m = min(t["temps_s"] for t in s.tours); out = []
    for t in s.tours:
        if ok.get(t["tour"]) is False or t["temps_s"] > MIEUX * m: continue
        a, b = t["debut"], t["fin"]; w = np.append(s.npos[a:b], 1.0); tw = np.append((np.arange(a, b) - a) / HZ, t["temps_s"]); z = lambda x: (x - dec) % 1.0
        out.append((t["tour"], [round(VI.duree(w, tw, z(p), z(q), t["temps_s"]), 4) for _, p, q in VI.morceaux(I)]))
    return out
def temoins(s, quoi, fam):
    """Le signe visé, tour par tour : il doit bouger dans le bon sens, sinon le réglage n'a pas fait ce qu'on croyait. Pression : l'écart à la consigne, pneus du tour."""
    if quoi == "pression": return {t["tour"]: round(abs(float(np.mean([np.median(s["TYRE_PRESS_" + r][t["debut"]:t["fin"]]) for r in ("LF", "RF", "LR", "RR")])) - PSI_CIBLE), 3) for t in s.tours}
    P = passages(s); T = sorted({p["tour"] for p in P}); f = lambda t: [p[quoi] for p in P if p["tour"] == t and p["famille"] == fam and p.get(quoi) is not None]; return {t: round(float(np.mean(f(t))), 2) for t in T if f(t)}
def suivre():
    """Après chaque séance : range les tours dans la phase en cours, passe à la suivante, ou rend le verdict."""
    X = lire(ESSAI)
    if not X or X["etat"] != "en_cours": return etat()
    vus = set(X.setdefault("lus", []))
    for f in sorted(glob.glob(os.path.join(AN, "brut", "*.ld")), key=os.path.getmtime):
        n = os.path.basename(f)
        if n in vus or os.path.getmtime(f) < X["debut_phase"] or motec.circuit(f) != X["circuit"] or X["phase"] >= len(X["ordre"]): continue
        s = motec.Seance(f); X["lus"].append(n)
        if not s.tours or VI.meteo.pluie(os.path.getmtime(f)): continue
        l = X["ordre"][X["phase"]]; bon = charge(empreinte(s), X["valeurs_" + l]); bon = None if bon and X["carte"]["levier"] not in VISIBLES else bon
        if bon is False: X["refus"] = "Ces tours ne comptent pas : le %s n'était pas chargé. Au garage, charge « ACE_CHOISI »." % NOM_PHASE[l]; continue
        X["refus"] = None; te = X["carte"]["temoin"]; W = temoins(s, te["quoi"], te.get("famille")) if "|" in te["quoi"] or te["quoi"] == "pression" else {}
        X["tours"][X["phase"]] += [{"morceaux": m, "temoin": W.get(t), "seance": n, "reglage_vu": bon} for t, m in tours_en_morceaux(s)]
        if len(X["tours"][X["phase"]]) >= J.TOURS:
            X["phase"] += 1; X["debut_phase"] = os.path.getmtime(f) + .001
            if X["phase"] < len(X["ordre"]): S.choisir(X["circuit"], X[X["ordre"][X["phase"]]])
            else: X = _verdict(X)
    ecrire(ESSAI, X); return etat()
def _verdict(X):
    """Les 5 PREMIERS tours valides de chaque passage : la même usure et les mêmes pneus des trois côtés [C]."""
    B = [(l, [t["morceaux"] for t in T[:J.TOURS]]) for l, T in zip(X["ordre"], X["tours"])]; r = J.juger(B); W = [(l, [t["temoin"] for t in T[:J.TOURS] if t["temoin"] is not None]) for l, T in zip(X["ordre"], X["tours"])]
    if all(len(t) >= J.TOURS for _, t in W): w = J.juger(W, utile=.1 if X["carte"]["temoin"]["quoi"] == "pression" else 2.0); r["temoin"] = {k: w[k] for k in ("reponse", "ecart_s", "medianes_s")}; r["temoin"]["dire"] = {"B": "Et le défaut a bien diminué." if r["reponse"] == "B" else "Le défaut, lui, a bien diminué.", "A": "Le défaut, lui, a augmenté.", "?": "Le défaut, lui, n'a pas bougé nettement."}[w["reponse"]]
    r["reglage_verifie"] = all(t["reglage_vu"] for T in X["tours"] for t in T[:J.TOURS]); X.update(etat="fini", verdict=r, fini_le=time.strftime("%Y-%m-%d %H:%M")); S.choisir(X["circuit"], X["B"] if r["reponse"] == "B" else X["A"])
    with open(HISTO, "a", encoding="utf-8") as f: f.write(json.dumps({"circuit": X["circuit"], "levier": X["carte"]["levier"], "avant_v": X["carte"]["avant_v"], "apres_v": X["carte"]["apres_v"], "reponse": r["reponse"], "ecart_s": r.get("ecart_s"), "passages": len(X["ordre"]), "garde": X["B"] if r["reponse"] == "B" else X["A"], "le": X["fini_le"]}, ensure_ascii=False) + "\n")
    return X
def continuer():
    """« Pas assez clair » : encore B, puis A. Une seule fois, avec un juge plus sévère."""
    X = lire(ESSAI)
    if not X or X["etat"] != "fini" or X["verdict"]["reponse"] != "?" or len(X["ordre"]) != 3: return {"ok": False, "texte": "Rien à prolonger."}
    X.update(etat="en_cours", ordre=X["ordre"] + ["B", "A"], phase=3, debut_phase=time.time()); X["tours"] += [[], []]; ecrire(ESSAI, X); S.choisir(X["circuit"], X["B"]); return etat()
def arreter():
    X = lire(ESSAI)
    if X and X["etat"] == "en_cours": S.choisir(X["circuit"], X["A"]); X["etat"] = "arrete"; ecrire(ESSAI, X)
    return etat()
def etat():
    """Ce que la carte d'APXGP affiche. Ne calcule rien : lit deux fichiers."""
    C, X = lire(CONSEIL), lire(ESSAI); r = {"ok": True, "conseil": None, "essai": None}
    if C: r["conseil"] = {k: C.get(k) for k in ("etat", "circuit", "circuit_nom", "tours", "phrase", "a_toi", "ecrit_le", "depart_confirme")}; r["conseil"]["carte"] = C.get("carte") and {k: C["carte"].get(k) for k in ("quoi", "avant", "apres", "probleme", "pourquoi", "voir", "qui")}
    if X and X["etat"] in ("en_cours", "fini"):
        p = X["phase"]; l = X["ordre"][p] if p < len(X["ordre"]) else None
        r["essai"] = {"etat": X["etat"], "circuit": X["circuit"], "circuit_nom": X["circuit_nom"], "quoi": X["carte"]["quoi"], "avant": X["carte"]["avant"], "apres": X["carte"]["apres"], "refus": X.get("refus"), "tours_par_passage": J.TOURS, "passages": [{"nom": NOM_PHASE[o], "lettre": o, "faits": min(J.TOURS, len(t))} for o, t in zip(X["ordre"], X["tours"])], "passage": p, "a_charger": l and NOM_PHASE[l],
            "verdict": X["verdict"] and l is None and {"reponse": X["verdict"]["reponse"], "phrase": X["verdict"]["phrase"], "temoin": (X["verdict"].get("temoin") or {}).get("dire"), "prolonger": X["verdict"]["reponse"] == "?" and len(X["ordre"]) == 3}}
        if C and X["etat"] == "fini" and C.get("ecrit_le", "") > X.get("fini_le", ""): r["essai"] = None
    return r
def main(a):
    F = {"conseil": lambda: faire_conseil(a[1] if len(a) > 1 else None), "etat": etat, "essayer": essayer, "suivre": suivre, "continuer": continuer, "arreter": arreter}
    if a[:1] == ["detail"] and len(a) == 2:
        s = motec.Seance(a[1]); i, _, v = valeurs(s.circuit); d = conseil([s], s.circuit, v, i, VI.meteo.pluie(os.path.getmtime(a[1]))); print(json.dumps(d, ensure_ascii=False, indent=1)); return 0
    if not a or a[0] not in F: print(__doc__); return 2
    r = F[a[0]](); print(json.dumps(r, ensure_ascii=False)); return 0 if r.get("ok") else 1
if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    sys.exit(main(sys.argv[1:]))
