# -*- coding: utf-8 -*-
"L'ARBRE DE NOTES d'un virage :"
SUJETS = ("trajectoire", "freinage", "rapports", "vitesse", "proprete"); MOMENTS = ("entree", "corde", "sortie")

POIDS_PHASE = {"entree": {"trajectoire": 0.15, "freinage": 0.35, "rapports": 0.15, "vitesse": 0.25, "proprete": 0.10},
               "corde":  {"trajectoire": 0.30, "freinage": 0.10, "rapports": 0.10, "vitesse": 0.40, "proprete": 0.10},
               "sortie": {"trajectoire": 0.15, "freinage": 0.05, "rapports": 0.10, "vitesse": 0.45, "proprete": 0.25}}
POIDS = {s: sum(POIDS_PHASE[m][s] for m in POIDS_PHASE) / 3 for s in SUJETS}
def note_moment(arbre, moment):
    """La note d'un soleil : moyenne des branches mesurées, avec les poids de CETTE phase. arbre = {moment: {sujet: feuille}}."""
    x = [(POIDS_PHASE[moment].get(s, 0.0), f["note"]) for s, f in (arbre.get(moment) or {}).items() if f and f.get("note") is not None]; w = sum(p for p, _ in x)
    return round(sum(p * n for p, n in x) / w) if w else None
POIDS_SUJET = {"freinage": {"entree": 14, "corde": 5, "sortie": 1}}
NOMS_SUJETS = {"trajectoire": "Trajectoire", "freinage": "Freinage", "rapports": "Rapports", "vitesse": "Vitesse", "proprete": "Propreté"}

TOURS_PAR_KMH = {1: 107.3, 2: 87.0, 3: 73.8, 4: 62.1, 5: 53.4, 6: 46.2, 7: 40.1, 8: 34.8}
def bon_rapport(v, limite=12000): return next((g for g in sorted(TOURS_PAR_KMH) if v * TOURS_PAR_KMH[g] <= limite), 8)
def couleur(n):
    if n is None: return "gris"
    return "vert" if n >= 85 else "vert_pale" if n >= 70 else "orange" if n >= 50 else "rouge"

def _borne(x): return max(15.0, min(100.0, x))
def _feuille(note, code=None, valeur=None, unite=None):
    note = None if note is None else round(_borne(note))
    return {"note": note, "couleur": couleur(note), "code": code if (note is not None and note < 85) else None, "valeur": valeur, "unite": unite}

def _interp(ech, cle, npos):
    prec = None
    for e in ech:
        if e["npos"] >= npos:
            if prec is None or e["npos"] == prec["npos"]: return e[cle]
            t = (npos - prec["npos"]) / (e["npos"] - prec["npos"]); return prec[cle] + t * (e[cle] - prec[cle])
        prec = e
    return ech[-1][cle] if ech else None

def _ia(fiche, npos):
    """Vitesse de l'IA à cet endroit du virage (profil de la fiche idéale), ou None."""
    p = fiche.get("profil_ia") or []
    for a, b in zip(p, p[1:]):
        if a[0] <= npos <= b[0]: return a[1] + (npos - a[0]) / ((b[0] - a[0]) or 1e-9) * (b[1] - a[1])
    return p[0][1] if p and npos < p[0][0] else (p[-1][1] if p else None)

def appuis(ech):
    "Le début de chaque appui net sur le frein (plus de 30 %, après l'avoir relâché sous 10 %)."
    out = []; libre_ = True
    for i, e in enumerate(ech):
        if libre_ and e["frein"] > 0.30: out.append(i); libre_ = False
        elif e["frein"] < 0.10: libre_ = True
    return out
def poids_appuis(ech, ap):
    """La force de chaque appui : pédale x mètres, jusqu'au suivant."""
    return [sum(a["frein"] * (b["npos"] - a["npos"]) for a, b in zip(ech[i:j], ech[i + 1:j + 1])) for i, j in zip(ap, ap[1:] + [len(ech) - 1])]
def braquages(ech, sens, seuil):
    """Chaque endroit où le volant passe « seuil » dans ce sens et y reste (3 mesures)."""
    v = [e["volant"] * sens for e in ech]; return [i for i in range(len(v) - 2) if min(v[i:i + 3]) > seuil and (i == 0 or v[i - 1] <= seuil)]
def analyser(ech, fiche, longueur_m):
    """ech : mesures du virage dans l'ordre (dict npos, v, gaz, frein, volant, rapport, regime, pat). Rend l'arbre, ou None."""
    z0, z1 = fiche["zone"]; ech = [e for e in ech if z0 <= e["npos"] <= z1]
    if len(ech) < 12: return None
    L = float(longueur_m); m = lambda dn: dn * L
    E, C, S = fiche["entree"], fiche["corde"], fiche["sortie"]; H = fiche.get("habitudes_ia") or {}; tol = lambda cle: H.get(cle) or 0; B = {}

    pres = [i for i, e in enumerate(ech) if abs(m(e["npos"] - C["npos"])) <= 75.0] or range(len(ech))
    i_min = min(pres, key=lambda i: ech[i]["v"]); corde = ech[i_min]
    avant, apres = ech[:i_min + 1], ech[i_min:]
    double = E.get("npos_braquage_dernier")
    vol = [e for e in ech if abs(m(e["npos"] - corde["npos"])) <= 30.0] if double else ech
    if not double: vol = [e for e in ech if -40.0 <= m(e["npos"] - C["npos"]) <= fiche.get("volant_apres_m", 40.0)]
    pic = max(vol or ech, key=lambda e: abs(e["volant"])); vmax = abs(pic["volant"]) or 1e-6
    tourne = 0 if double else sum(e["volant"] for e in ech if -10.0 <= m(e["npos"] - C["npos"]) <= 20.0)
    sens = 1 if (tourne or pic["volant"]) > 0 else -1
    A = {mo: {} for mo in MOMENTS}

    ap = appuis(avant); i_un = ap[0] if ap else None
    pa = poids_appuis(avant, ap); i_fr = ap[H["appui_rang"]] if ap and len(ap) == H.get("appuis_n") else min((i for i, p in zip(ap, pa) if p >= 0.7 * max(pa)), key=lambda i: abs(avant[i]["npos"] - E["npos_freinage"])) if ap else None;
    B["appuis"] = [round(avant[i]["npos"], 5) for i in ap]; B["appui_fort"] = round(avant[ap[pa.index(max(pa))]]["npos"], 5) if ap else None
    pi_ = E.get("pedale_ia") or 1.0; gros_freinage = E["deceleration_max_g"] >= 1.5 or bool(E.get("fort")) and pi_ >= .75; mou = min(0.75, max(0.35, pi_ - .15))
    if i_fr is None:
        A["entree"]["freinage"] = _feuille(100 if not gros_freinage else 60, None if not gros_freinage else "frein_absent")
    else:
        v0_, v1_ = _interp(ech, "v", E["npos_freinage"]), _ia(fiche, E["npos_freinage"])
        if avant[i_fr]["npos"] > E["npos_freinage"] and avant[ap[0]]["npos"] < E["npos_freinage"] and v0_ and v1_ and v1_ - v0_ > 30: i_fr = ap[0]
        d = m(avant[i_fr]["npos"] - E["npos_freinage"])
        fmax = max(e["frein"] for e in avant)
        note = 100 - (max(0, -d - 8) * 1.5 if d < 0 else max(0, d - 12) * 1.2)
        code = "frein_tot" if d < -8 else "frein_tard" if d > 12 else None; val = abs(round(d))
        if gros_freinage and fmax < mou and note > 100 - (mou - fmax) * 80:
            note = min(note, 100 - (mou - fmax) * 80); code = "frein_mou"; val = round(fmax * 100)
        A["entree"]["freinage"] = _feuille(note, code, val, "pct" if code == "frein_mou" else "m")

    n_cmp = min(E["npos_freinage"], avant[i_un]["npos"] if i_un is not None else E["npos_freinage"]) - 0.003
    v_arr = _interp(ech, "v", n_cmp); v_ia = _ia(fiche, n_cmp)
    dv = (v_ia - v_arr) if (v_arr is not None and v_ia is not None) else 0.0
    A["entree"]["vitesse"] = _feuille(100 - max(0, dv - 5) * 2.0, "arrivee_lente", round(dv), "kmh")

    fin_gaz = i_un if i_un is not None else next((i for i, e in enumerate(ech) if e["npos"] >= E["npos_freinage"]), 0)
    der = max((i for i, e in enumerate(ech[:fin_gaz + 1]) if e["gaz"] > 0.90), default=None)
    pied = 0 if fin_gaz < 3 or der is None and max((e["gaz"] for e in ech[:fin_gaz]), default=0) > 0.30 else m(ech[fin_gaz]["npos"] - (ech[der]["npos"] if der is not None else ech[0]["npos"]))
    B["pied"] = round(pied, 1); pied = max(0, pied - tol("pied"))
    if pied > 25 and A["entree"]["vitesse"]["note"] < 85: A["entree"]["vitesse"].update(code="leve_tot", valeur=round(pied), unite="m")
    if double:
        i_bq = ech.index(pic)
        while i_bq > 0 and ech[i_bq]["volant"] * sens > 0.50 * vmax: i_bq -= 1
        if i_bq == 0: i_bq = None
    else:
        bq = braquages(ech, sens, 0.30 * vmax); i_bq = min(bq, key=lambda i: abs(ech[i]["npos"] - E["npos_braquage"])) if bq else None
    B["braque"] = None if i_bq is None else round(ech[i_bq]["npos"], 5)
    if i_bq is None: A["entree"]["trajectoire"] = _feuille(None)
    else:
        d = m(ech[i_bq]["npos"] - (double or E["npos_braquage"]))
        A["entree"]["trajectoire"] = _feuille(100 - max(0, abs(d) - 6) * 2.0, "braquage_tot" if d < 0 else "braquage_tard", abs(round(d)), "m")
    deb = i_bq if i_bq is not None else max(0, i_min - 10)
    retro = sum(1 for a, b in zip(ech[deb:i_min], ech[deb + 1:i_min + 1]) if 2 <= b["rapport"] < a["rapport"])
    B["retro"] = retro; A["entree"]["rapports"] = _feuille(100 - 25 * max(0, retro - max(fiche.get("retro_ia") or 0, tol("retro"))), "retro_en_virage", retro, "fois")
    def corrections(seg):
        """Coups de volant dans un sens puis dans l'autre."""
        n = 0; der_ = 0.0
        for a, b in zip(seg, seg[1:]):
            dd = b["volant"] - a["volant"]
            if abs(dd) > 0.012 * max(1.0, vmax / 0.3):
                if der_ and dd * der_ < 0: n += 1
                der_ = dd
        return n

    haut = bas = 0.0; reprises = 0
    for e in (avant[i_un:] if i_un is not None else []):
        if e["frein"] > haut: haut = e["frein"]; bas = haut
        elif e["frein"] < bas: bas = e["frein"]
        elif haut - bas > 0.20 and e["frein"] - bas > 0.20: reprises += 1; haut = bas = e["frein"]
    ce = corrections(avant[i_fr:deb + 1]) if i_fr is not None and deb > i_fr else 0; B["reprises"], B["corr_entree"] = reprises, ce; reprises = max(0, reprises - tol("reprises")); ce = max(0, ce - tol("corr_entree")); pen = {"frein_hesitant": 20 * reprises, "volant_corrige": 10 * max(0, ce - 1)}; code = max(pen, key=pen.get)
    A["entree"]["proprete"] = _feuille(100 - sum(pen.values()), code, reprises if code == "frein_hesitant" else ce, "fois")

    d = m(corde["npos"] - C["npos"])
    corr = corrections(ech[deb:min(len(ech), i_min + 12)]); B["corr_corde"] = corr; corr = max(0, corr - max(0, tol("corr_corde") - 2)); B["corde_m"] = round(d, 1); d = min((m(e["npos"] - C["npos"]) - tol("corde_m") for e in ech if e["v"] <= corde["v"] + 2.0 and abs(m(e["npos"] - corde["npos"])) <= 75.0), key=abs)
    A["corde"]["trajectoire"] = _feuille(100 - max(0, abs(d) - 8) * 1.5, "corde_tot" if d < 0 else "corde_tard", abs(round(d)), "m")
    i_lache = max((i for i, e in enumerate(avant) if e["frein"] > 0.10), default=None)
    i_gaz = next((i for i in range(max(0, i_min - 6), len(ech) - 2) if all(ech[j]["gaz"] > 0.20 for j in (i, i + 1, i + 2))), None)
    libre = 0.0
    if i_lache is not None and i_gaz is not None and i_gaz > i_lache:
        libre = sum(m(b_["npos"] - a_["npos"]) for a_, b_ in zip(ech[i_lache:i_gaz], ech[i_lache + 1:i_gaz + 1]) if a_["frein"] <= 0.10 and a_["gaz"] <= 0.20)

    B["libre"] = round(libre, 1); libre = max(0, libre - max(0, tol("libre") - 8)); long_ = 0.0
    double = 0; suite_ = 0.0; deb_ = 0
    k0 = next((i for i in range(i_un, len(ech)) if ech[i]["gaz"] < 0.30), 0) if i_un is not None else 0
    for a_, b_ in zip(ech[k0:], ech[k0 + 1:]):
        if a_["frein"] > 0.20 and a_["gaz"] > 0.30 and m(a_["npos"] - corde["npos"]) > -50: suite_ += m(b_["npos"] - a_["npos"]) / max(5.0, a_["v"] / 3.6); deb_ += 1
        else: suite_ = 0.0; deb_ = 0
        long_ = max(long_, suite_)
        if suite_ > max(0.35, tol("frein_gaz_s") + 0.15): double = max(double, 7, deb_)
    A["corde"]["freinage"] = _feuille(100 - max(0, libre - 12) * 2.0, "roue_libre", round(libre), "m")
    B["frein_gaz_s"] = round(long_, 2)
    pen = {"frein_et_gaz": 45 if double > 6 else 0, "volant_corrige": 10 * max(0, corr - 2)}; code = max(pen, key=pen.get)
    A["corde"]["proprete"] = _feuille(100 - sum(pen.values()), code, double if code == "frein_et_gaz" else corr, "mesures" if code == "frein_et_gaz" else "fois")
    dv = C["vitesse_kmh"] - corde["v"]; B["v_corde"] = round(corde["v"], 1); vite = 8 + max(0, tol("v_corde_max") - C["vitesse_kmh"])
    A["corde"]["vitesse"] = _feuille(100 - max(0, dv - 3) * 1.6 if dv >= -vite else 65, "corde_lente" if dv >= -vite else "corde_trop_vite", abs(round(dv)), "kmh")
    r_j = corde["rapport"] - 1; rc = bon_rapport(corde["v"]); B["rapport_ecart"] = r_j - rc if r_j >= 1 else 0; rc = max(1, rc + tol("rapport_ecart")); rc = r_j if r_j == fiche.get("rapport_corde") and abs(corde["v"] - C["vitesse_kmh"]) <= 12 else rc
    if r_j < 1: A["corde"]["rapports"] = _feuille(None)
    else:
        e_r = 0 if r_j == fiche.get("rapport_corde") or (r_j < rc and corde["regime"] <= 13000) else r_j - rc
        A["corde"]["rapports"] = _feuille({0: 100, 1: 88, 2: 65, -1: 75}.get(e_r, 45), "rapport_bas" if e_r < 0 else "rapport_haut", rc, "rapport")

    vol_s = _interp(ech, "volant", S["npos"]); ratio = abs(vol_s) / vmax if vol_s is not None else 0.0; B["volant_sortie"] = round(ratio, 2)
    A["sortie"]["trajectoire"] = _feuille(100 - max(0, ratio - max(0.35, tol("volant_sortie") + 0.10)) * 150, "volant_sortie", round(ratio * 100), "pct")
    i_rf = next((i for i in range(i_gaz + 3, len(ech)) if ech[i]["frein"] > 0.15 and ech[i]["npos"] <= S["npos"]), None) if i_gaz is not None else None
    refr = i_rf is not None and any(e["frein"] < 0.05 and e["gaz"] > 0.20 for e in ech[i_rf:])
    B["refreine"] = int(refr); refr = refr and not tol("refreine")
    A["sortie"]["freinage"] = _feuille(35 if refr else 100, "frein_sortie")
    v_s = _interp(ech, "v", S["npos"]); dv = S["vitesse_kmh"] - (v_s if v_s is not None else S["vitesse_kmh"])
    A["sortie"]["vitesse"] = _feuille(100 - max(0, dv - 4) * 1.4, "sortie_lente", round(dv), "kmh")
    tard = m(ech[i_gaz]["npos"] - S["npos_gaz"]) if i_gaz is not None else 0
    if A["sortie"]["vitesse"]["note"] < 85 and i_gaz is None: A["sortie"]["vitesse"].update(code="gaz_absent", valeur=None, unite=None)
    elif A["sortie"]["vitesse"]["note"] < 85 and tard > 20: A["sortie"]["vitesse"].update(code="gaz_tard", valeur=round(tard), unite="m")
    if i_gaz is None: A["sortie"]["proprete"] = _feuille(None)
    else:
        suite = ech[i_gaz:]; leves = 0; haut = suite[0]["gaz"]; bas_g = None; dur = 0.0
        for x, e in zip(suite, suite[1:]):
            if bas_g is None:
                haut = max(haut, e["gaz"])
                if haut - e["gaz"] > 0.20 and e["frein"] < 0.1: bas_g = e["gaz"]; dur = 0.0
            else:
                dur += m(e["npos"] - x["npos"]) / max(5.0, x["v"] / 3.6); bas_g = min(bas_g, e["gaz"])
                if e["gaz"] > haut - 0.10 or e["gaz"] > bas_g + 0.20: leves += dur >= 0.25; bas_g = None; haut = e["gaz"]
        if bas_g is not None and dur >= 0.25: leves += 1
        pat = max((e["pat"] for e in suite), default=0.0); cs = corrections(suite); B["leves"], B["corr_sortie"], B["patine"] = leves, cs, round(pat, 2); leves = max(0, leves - tol("leves")); cs = max(0, cs - max(0, tol("corr_sortie") - 2)); pen = {"gaz_hesitant": 15 * leves, "patinage": 30 if pat > 0.25 else 0, "volant_corrige": 10 * max(0, cs - 2)}; code = max(pen, key=pen.get)
        A["sortie"]["proprete"] = _feuille(100 - sum(pen.values()), code, {"gaz_hesitant": leves, "patinage": round(pat * 100), "volant_corrige": cs}[code], "pct" if code == "patinage" else "fois")
    limite = sum(1 for e in apres if e["regime"] >= 14900 and e["gaz"] > 0.9)
    court = sum(1 for a, b in zip(apres, apres[1:]) if b["rapport"] > a["rapport"] >= 2 and a["regime"] < 10500 and a["gaz"] > 0.9)
    r_fin = round(_interp(ech, "rapport", S["npos"]) or 1) - 1; v_f = _interp(ech, "v", S["npos"]) or 0; ideal = bon_rapport(v_f, 13300)
    if limite >= 6: A["sortie"]["rapports"] = _feuille(60, "limiteur", limite, "mesures")
    elif court: A["sortie"]["rapports"] = _feuille(70, "rapport_court", court, "fois")
    elif r_fin >= 1 and r_fin - ideal >= 2: A["sortie"]["rapports"] = _feuille(65, "rapport_haut", ideal, "rapport")
    else: A["sortie"]["rapports"] = _feuille(100)

    sujets = {}
    for s in SUJETS:
        ns = [A[mo][s]["note"] for mo in MOMENTS if A[mo][s]["note"] is not None for _ in range(POIDS_SUJET.get(s, {}).get(mo, 1))]
        sujets[s] = round(sum(ns) / len(ns)) if ns else None
    phases = {mo: note_moment(A, mo) for mo in MOMENTS}; vu = [n for n in phases.values() if n is not None]
    note = round(sum(vu) / len(vu)) if vu else 0
    defauts = sorted(((A[mo][s]["note"], mo, s) for mo in MOMENTS for s in SUJETS if A[mo][s]["code"]), key=lambda t: t[0])

    defauts.sort(key=lambda t: (A[t[1]][t[2]]["code"] == "arrivee_lente", t[0]))
    return {"brut": B, "nom": fiche["nom"], "numero": fiche.get("numero"), "numeros": fiche.get("numeros"), "dire": fiche.get("dire", fiche["nom"]), "note": note, "couleur": couleur(note),
            "sujets": sujets, "phases": phases, "arbre": A, "defauts": [{"moment": mo, "sujet": s, **A[mo][s]} for _, mo, s in defauts],
            "mesures": {"v_corde": round(corde["v"], 1), "rapport_corde": corde["rapport"] - 1}}
