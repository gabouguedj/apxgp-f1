# -*- coding: utf-8 -*-
'LE COACHING SPÉCIALISÉ .'
import json, os, time
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI)
SUJETS = {"freinage": ("freinage", "Freinage"), "trajectoire": ("trace", "Trajectoire"), "vitesse": ("vitesse", "Vitesse"), "rapports": ("rapports", "Rapports"), "gaz": ("gaz", "Gaz")}
METRES, KMH, PCT = (10, 15, 20, 25, 30, 40, 50, 60, 80, 100), (5, 10, 15, 20, 25, 30, 40, 50), (30, 40, 50, 60, 70)
def pres(v, L): return min(L, key=lambda x: abs(x - (v or 0)))

F = {"freinage": {
  "entree": [("frein_tot", "Tu freines {m} mètres trop tôt.", "Attends plus longtemps, puis appuie d'un coup.", "Attends {m} mètres de plus."), ("frein_tard", "Tu freines {m} mètres trop tard.", "Avance ton repère.", "Freine {m} mètres plus tôt."),
             ("frein_mou", "Tu n'appuies qu'à {p} pour cent.", "Écrase la pédale dès le début.", "Appuie à fond dès le début."), ("frein_absent", "Tu n'as pas freiné.", "Pose la voiture sur les freins avant de tourner.", "N'oublie pas de freiner."),
             ("frein_hesitant", "Tu relâches le frein, puis tu réappuies.", "Un seul appui, fort, puis tu relâches doucement.", "Un seul appui, sans relâcher.")],
  "corde": [("roue_libre", "{m} mètres sans frein ni gaz.", "Garde un peu de frein jusqu'à la corde.", "Garde un peu de frein jusqu'à la corde."), ("frein_et_gaz", "Frein et gaz en même temps.", "Lâche le frein avant d'accélérer.", "Lâche le frein avant d'accélérer."),
            ("corde_trop_vite", "Tu arrives trop vite.", "Freine plus fort au début.", "Freine plus fort au début.")],
  "sortie": [("frein_sortie", "Tu refreines.", "Finis ton freinage avant la corde.", "Finis de freiner avant la corde.")],
  "bien": {"entree": "Bon freinage.", "corde": "Frein bien relâché.", "sortie": "Plus de frein, c'est bon."}, "base": "Appuie fort d'un coup, puis relâche en tournant.", "doux": "Freinage léger, juste pour poser la voiture."},
 "trajectoire": {
  "entree": [("place_dedans", "Tu es {c} trop à l'intérieur.", "Écarte-toi vers l'extérieur avant de tourner.", "Mets-toi plus à l'extérieur avant de tourner."), ("place_dehors", "Tu es {c} trop à l'extérieur.", "Resserre un peu avant de tourner.", "Resserre un peu avant de tourner."),
             ("braquage_tot", "Tu tournes {m} mètres trop tôt.", "Attends, le virage viendra à toi.", "Attends {m} mètres de plus avant de tourner."), ("braquage_tard", "Tu tournes {m} mètres trop tard.", "Tourne plus franchement, plus tôt.", "Tourne {m} mètres plus tôt."), ("volant_corrige", "Ton volant hésite.", "Un seul coup de volant, et tu le gardes.", "Un seul coup de volant.")],
  "corde": [("corde_loin", "Tu passes {c} trop loin de l'intérieur.", "Va chercher l'intérieur.", "Passe plus près de l'intérieur."), ("corde_coupee", "Tu coupes {c} de trop.", "Laisse un peu de place à l'intérieur.", "Laisse un peu de place à l'intérieur."),
            ("corde_tot", "Tu touches l'intérieur {m} mètres trop tôt.", "Vise plus loin dans le virage.", "Touche l'intérieur {m} mètres plus loin."), ("corde_tard", "Tu touches l'intérieur {m} mètres trop tard.", "Va chercher l'intérieur plus tôt.", "Touche l'intérieur {m} mètres plus tôt."), ("volant_corrige", "Tu corriges au volant.", "Garde la même courbe jusqu'au bout.", "Garde la même courbe jusqu'au bout.")],
  "sortie": [("sortie_serree", "Tu restes {c} trop à l'intérieur.", "Laisse filer la voiture jusqu'au bord.", "En sortie, utilise toute la piste."), ("sortie_large", "Tu élargis {c} de trop.", "Accélère un peu plus tard.", "Garde la voiture plus serrée en sortie."),
             ("volant_sortie", "Ton volant est encore tourné.", "Ouvre le volant et laisse filer vers l'extérieur.", "Ouvre le volant en sortie."), ("volant_corrige", "Tu corriges au volant.", "Ouvre le volant doucement, en une fois.", "Ouvre le volant doucement.")],
  "bien": {"entree": "Bien placé.", "corde": "Bien placé.", "sortie": "Belle ouverture."}, "base": "Va chercher l'intérieur, puis laisse filer vers l'extérieur.", "doux": "Va chercher l'intérieur, puis laisse filer vers l'extérieur."},
 "vitesse": {
  "entree": [("leve_tot", "Tu lèves le pied {m} mètres trop tôt.", "Reste à fond jusqu'au freinage.", "Reste à fond jusqu'au freinage."), ("arrivee_lente", "Tu arrives {k} kilomètres-heure trop lent.", "Ça se joue à la sortie du virage d'avant.", "Reste à fond jusqu'au freinage.")],
  "corde": [("corde_lente", "Tu passes {k} kilomètres-heure trop lent.", "Relâche le frein plus tôt, elle tiendra.", "Passe {k} kilomètres-heure plus vite à la corde."), ("corde_trop_vite", "Tu passes {k} kilomètres-heure trop vite.", "Freine un peu plus, tu ressortiras mieux.", "Passe {k} kilomètres-heure moins vite à la corde.")],
  "sortie": [("relance_molle", "Tu relances mal, {k} kilomètres-heure perdus.", "Va à fond plus tôt, et passe tes rapports à temps.", "Relance plus fort en sortie."), ("gaz_tard", "Tu accélères {m} mètres trop tard.", "Remets les gaz dès la corde.", "Accélère {m} mètres plus tôt."), ("gaz_absent", "Tu ne remets pas les gaz.", "Remets les gaz dès la corde.", "Remets les gaz dès la corde."), ("sortie_lente", "Tu ressors {k} kilomètres-heure trop lent.", "Ouvre le volant pour pouvoir accélérer.", "Ressors {k} kilomètres-heure plus vite.")],
  "bien": {"entree": "Bonne vitesse.", "corde": "Bonne vitesse.", "sortie": "Bonne vitesse."}, "base": "Garde de la vitesse au milieu, sans forcer.", "doux": "Garde de la vitesse au milieu, sans forcer."},
 "rapports": {
  "entree": [("retro_tot", "Tu commences à rétrograder {b} mètres trop tôt.", "Freine d'abord, puis descends tes rapports.", "Rétrograde {b} mètres plus tard."), ("retro_tard", "Tu commences à rétrograder {b} mètres trop tard.", "Descends tes rapports dès que tu freines.", "Rétrograde {b} mètres plus tôt."),
             ("retro_en_virage", "Tu rétrogrades trop tard.", "Descends tes rapports pendant le freinage.", "Rétrograde plus tôt, pendant le freinage.")],
  "corde": [("rapport_bas", "Ton rapport est trop bas.", "Garde un rapport de plus.", "Garde un rapport de plus."), ("rapport_haut", "Ton rapport est trop haut.", "Descends un rapport de plus.", "Descends un rapport de plus.")],
  "sortie": [("monte_tard", "Tu passes la {g} {b} mètres trop tard.", "N'attends pas, la voiture tiendra.", "Passe la {g} plus tôt."), ("monte_tot", "Tu passes la {g} {b} mètres trop tôt.", "Laisse monter le moteur.", "Passe la {g} plus tard."), ("relance_haut", "Le moteur dort, ton rapport est trop haut.", "Reste un rapport plus bas pour accélérer.", "Ressors un rapport plus bas."),
             ("limiteur", "Le moteur tape au maximum.", "Monte le rapport plus tôt.", "Monte le rapport plus tôt en sortie."), ("rapport_court", "Tu montes le rapport trop tôt.", "Laisse monter le moteur.", "Laisse monter le moteur en sortie."), ("rapport_haut", "Ton rapport est trop haut.", "Reste un rapport plus bas pour accélérer.", "Ressors un rapport plus bas.")],
  "bien": {"entree": "Rapports descendus à temps.", "corde": "Le bon rapport.", "sortie": "Bien monté."}, "base": "Descends tes rapports pendant le freinage.", "doux": "Descends tes rapports pendant le freinage."},
 "gaz": {
  "entree": [("leve_tot", "Tu lèves le pied {m} mètres trop tôt.", "Reste à fond jusqu'au freinage.", "Reste à fond jusqu'au freinage.")],
  "corde": [("roue_libre", "{m} mètres sans frein ni gaz.", "Enchaîne : tu lâches le frein, tu remets les gaz.", "Pas de trou entre le frein et les gaz."), ("frein_et_gaz", "Frein et gaz en même temps.", "Lâche le frein avant d'accélérer.", "Lâche le frein avant d'accélérer.")],
  "sortie": [("gaz_absent", "Tu ne remets pas les gaz.", "Remets les gaz dès la corde.", "Remets les gaz dès la corde."), ("gaz_tard", "Tu accélères {m} mètres trop tard.", "Remets les gaz dès la corde.", "Accélère {m} mètres plus tôt."), ("gaz_hesitant", "Tu accélères, tu relâches, tu reprends.", "Une seule montée, sans relâcher.", "Une seule montée, sans relâcher."), ("patinage", "L'arrière patine.", "Accélère plus doucement au début.", "Accélère plus doucement au début."), ("plein_tard", "Tu es à fond {m} mètres trop tard.", "Ouvre le volant, et va jusqu'à fond plus tôt.", "Sois à fond {m} mètres plus tôt.")],
  "bien": {"entree": "À fond jusqu'au freinage.", "corde": "Bon enchaînement.", "sortie": "Belle remise des gaz."}, "base": "Accélère tôt, mais en douceur, puis à fond.", "doux": "Accélère tôt, mais en douceur, puis à fond."}}
OU = {"entree": "À l'entrée, ", "corde": "À la corde, ", "sortie": "En sortie, "}; SEUIL = 85
def _min(x): return x[0].lower() + x[1:] if not x[:1].isdigit() else x
COTES = {1: "un mètre", 2: "deux mètres", 3: "trois mètres", 4: "quatre mètres", 5: "cinq mètres"}
BOITE_M = (5, 10, 15, 20, 25, 30, 40, 50); VITESSES_F = {2: "deuxième", 3: "troisième", 4: "quatrième", 5: "cinquième", 6: "sixième", 7: "septième"}
def _remplir(x, d): return x.format(b=pres(d.get("valeur"), BOITE_M), g=VITESSES_F.get(d.get("rapport"), "troisième"), c=COTES[max(1, min(5, int(abs(d.get("valeur") or 0) + .5)))], m=pres(d.get("valeur"), METRES), k=pres(d.get("valeur"), KMH), p=pres(d.get("valeur"), PCT))
def fautes(arbre, sujet):
    """Pour chaque phase : (note, code, valeur) de la pire faute du sujet, ou None si tout va bien."""
    out = {}
    vu = bool(arbre.get("place")) and sujet == "trajectoire"
    for mo in ("entree", "corde", "sortie"):
        codes = {c[0]: c for c in F[sujet][mo] if not (vu and c[0] in ("corde_tot", "corde_tard")) and not (c[0] == "volant_corrige" and (arbre["sujets"].get("trace") or 0) >= 95)}; L = [d for d in ([arbre["gaz"][mo]] if sujet == "gaz" and arbre.get("gaz") else list(arbre["arbre"][mo].values()) + ([arbre["place"][mo]] if sujet == "trajectoire" and (arbre.get("place") or {}).get(mo) else []) + [z for q in ({"rapports": "boite", "vitesse": "relance"}.get(sujet),) for z in ((arbre.get(q) or {}).get(mo),) if z]) if d.get("code") in codes and d.get("note") is not None and d["note"] < SEUIL and not (d["code"].startswith(("braquage", "corde_t", "frein_t")) and d.get("unite") == "m" and abs(d.get("valeur") or 0) > (150 if d["code"] == "frein_tot" else 60))]
        out[mo] = min(L, key=lambda d: (d["code"] == "arrivee_lente", d.get("unite") != "cote", d["note"])) if L else None
    return out
def _trouver(sujet, mo, code): return next(c for c in F[sujet][mo] if c[0] == code)
_D = {}; _E = {}
def duree(t):
    """La vraie durée quand les sons sont prêts (somme des bouts), sinon une estimation."""
    if t in _D: return _D[t]
    e = _E.get(t)
    if e and time.time() - e[1] < 60: return e[0]
    s = 0.0; sur = True
    try:
        import wave, voix_pocket as V, voix_piper as VP
        for b in V.bouts(V.ecrit(VP.dicible(t))):
            f = V.trouver(b)
            if not f: sur = False; s += .058 * len(b) + .35; continue
            with wave.open(f) as w: s += w.getnframes() / w.getframerate() + V.BLANC
    except Exception: s = .058 * len(t) + .35 * max(1, t.count(".")); sur = False
    if sur: _D[t] = s
    else: _E[t] = (s, time.time())
    return s
GAINS = (3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, 25, 30, 40, 50)
def _gain(arbre, sujet):
    d = ((arbre.get("specialite") or {}).get("delta")) or 0; return max([g for g in GAINS if g <= d], default=None)
RAPIDE = {"retro_tot": "rétrogradé trop tôt", "retro_tard": "rétrogradé trop tard", "monte_tard": "{g} trop tard", "monte_tot": "{g} trop tôt", "relance_haut": "rapport trop haut", "relance_molle": "relance trop molle", "plein_tard": "à fond trop tard", "place_dedans": "trop à l'intérieur", "place_dehors": "trop à l'extérieur",
          "corde_loin": "trop loin", "corde_coupee": "trop près", "sortie_serree": "trop serrée", "sortie_large": "trop large"}
AVANT_LUI = "Le virage d'avant."
NOM_PHASE = {"entree": "Entrée", "corde": "Corde", "sortie": "Sortie"}
def eclair(mo, d):
    """La forme éclair, quand le virage suivant arrive tout de suite : « Corde, trop lent. »"""
    import parlotte as P; x = RAPIDE.get(d["code"]) or P.RAFALE.get(d["code"]); return "%s, %s." % (NOM_PHASE[mo], _remplir(x, d)) if x else None
def apres(arbre, sujet, budget_s=12.0, dur=duree):
    budget_s = min(budget_s, 11.0)
    k, mot = SUJETS[sujet]; n = arbre["sujets"].get(k); n = arbre["note"] if n is None else n; X = fautes(arbre, sujet); B = []
    B.append((0, 0, "%s, %d." % (mot, n)))
    rang = sorted([m for m in X if X[m]], key=lambda m: X[m]["note"])
    for i, mo in enumerate(("entree", "corde", "sortie")):
        if X[mo]:
            _, fait, faire, _ = _trouver(sujet, mo, X[mo]["code"]); r = rang.index(mo)
            B.append((1 + 2 * r, 10 * i + 1, OU[mo] + _min(_remplir(fait, X[mo])))); B.append((2 if r == 0 else 6 + r, 10 * i + 2, _remplir(faire, X[mo])))
    if not rang: B.append((1, 98, "Rien à corriger."))
    elif len(rang) < 3: B.append((10, 98, "Le reste est bon."))
    g = _gain(arbre, sujet)
    if g: B.append((5 if rang else 2, 99, "%d points de mieux." % g))
    if dur(B[0][2]) > budget_s or (rang and dur(B[0][2] + " " + next(t for p, _, t in B if p == 1)) > budget_s): B = B[1:]
    garde = []
    for p, o, t in sorted(B):
        if any(t == y for _, y in garde): continue
        if o % 10 == 2 and not any(z == o - 1 for z, _ in garde): continue
        if dur(" ".join(y for _, y in sorted(garde + [(o, t)]))) <= budget_s: garde.append((o, t))
        elif p <= 1: break
    if sum(o in (1, 11, 21) for o, _ in garde) < len(rang): garde = [q for q in garde if q[1] != "Le reste est bon."]
    if rang and not any(0 < o < 98 for o, _ in garde):
        g2 = []
        for mo in rang:
            t = eclair(mo, X[mo]); o = ("entree", "corde", "sortie").index(mo)
            if t and dur(" ".join(y for _, y in sorted(g2 + [(o, t)]))) <= budget_s: g2.append((o, t))
            else: break
        garde = g2 or garde
    return " ".join(y for _, y in sorted(garde))
def repere(fiche, sujet, longueur_m):
    """La première phrase AVANT le virage : le repère du sujet, tiré du tour de l'IA du jeu."""
    c, e, s = fiche["corde"], fiche["entree"], fiche["sortie"]; d = lambda a, b: max(10, int((((b - a) % 1.0) * longueur_m) / 10 + .5) * 10)
    if sujet == "freinage" and c.get("npos_premiere"): return "Virage suivant, freine %d mètres avant la première corde." % d(e["npos_freinage"], c["npos_premiere"])
    if sujet == "freinage": return "Virage suivant, freine %d mètres avant la corde." % d(e["npos_freinage"], c["npos"])
    if sujet == "trajectoire": return "Virage suivant, tourne %d mètres avant la corde." % d(e.get("npos_braquage_dernier") or e["npos_braquage"], c["npos"])
    if sujet == "vitesse": return "Virage suivant, %d à la corde." % (int(c["vitesse_kmh"] / 5 + .5) * 5)
    if sujet == "gaz":
        g = ((s["npos_gaz"] - c["npos"]) % 1.0) * longueur_m; return "Virage suivant, remets les gaz dès la corde." if g < 12 or g > 400 else "Virage suivant, remets les gaz %d mètres après la corde." % (int(g / 10 + .5) * 10)
    import parlotte as P; return P.Parlotte.rapport_mini(None, fiche)
def court(t): t = t.replace("Virage suivant, ", ""); return t[:1].upper() + t[1:]
def _mini(fiche):
    import parlotte as P; g = fiche.get("rapport_corde"); return "%s %s." % (P.ORDINAL[g], "à l'entrée" if fiche.get("rapport_ou") == "entree" else "à la corde") if g else ""
def _sortir(fiche):
    import parlotte as P; g = fiche.get("rapport_sortie"); return "Ressors en %s." % P.ORDINAL[g].lower() if g else ""
ATTENTION = {"entree": "Attention, ton entrée était mauvaise.", "corde": "Attention, tu as raté la corde.", "sortie": "Attention, ta sortie était mauvaise."}
def morceaux_avant(fiche, sujet, longueur_m, dernier=None):
    """[(priorité, ordre, phrase)] : le repère, une ou deux corrections de la dernière fois, le rapport."""
    B = [(0, 0, repere(fiche, sujet, longueur_m))]
    if sujet == "vitesse": B.append((3, 1, "%d en sortie." % (int(fiche["sortie"]["vitesse_kmh"] / 5 + .5) * 5)))
    X = fautes(dernier, sujet) if dernier else {}; L = sorted((x["note"], i, mo) for i, (mo, x) in enumerate(X.items()) if x and x["code"] != "arrivee_lente")
    if L and (sujet == "trajectoire" or L[0][2] != "corde"): B.append((4, 1.5, ATTENTION[L[0][2]]))
    for r, (_, i, mo) in enumerate(L[:2]): B.append((1 + 3 * r, 2 + i, _remplir(_trouver(sujet, mo, X[mo]["code"])[3], dict(X[mo], valeur=min(X[mo].get("valeur") or 0, 50)))))
    if not L: B.append((5 if dernier else 2, 2, "Refais pareil." if dernier else F[sujet]["base" if fiche["entree"].get("fort", fiche["entree"].get("deceleration_max_g", 2) >= 1.5) else "doux"]))
    B.append((2 if sujet == "freinage" and L else 6, 8, _sortir(fiche) if sujet == "rapports" else _mini(fiche))); return [b for b in B if b[2]]
def avant(fiche, sujet, longueur_m, dernier=None, budget_s=9.0, dur=duree, essentiel=False):
    garde = []; L = sorted(morceaux_avant(fiche, sujet, longueur_m, dernier))
    if dur(" ".join(t for p, _, t in L if p <= 1)) > budget_s: L[0] = (0, 0, court(L[0][2]))
    for p, o, t in L:
        if essentiel and p > 1 or any(t == y for _, y in garde): continue
        if dur(" ".join(y for _, y in sorted(garde + [(o, t)]))) <= budget_s: garde.append((o, t))
        elif p == 0: return ""
    return " ".join(y for _, y in sorted(garde))

TUILE = {"retro_tot": ("{v} m", "rétrogradé trop tôt"), "retro_tard": ("{v} m", "rétrogradé trop tard"), "monte_tard": ("{v} m", "{r} passée trop tard"), "monte_tot": ("{v} m", "{r} passée trop tôt"), "relance_haut": ("TROP HAUT", "pour relancer"), "relance_molle": ("−{v}", "km/h à la relance"), "frein_tot": ("{v} m", "trop tôt"), "frein_tard": ("{v} m", "trop tard"), "frein_mou": ("{v} %", "d'appui seulement"), "frein_absent": ("0 %", "pas freiné"), "frein_hesitant": ("{v} ×", "frein repris"), "roue_libre": ("{v} m", "sans frein ni gaz"), "frein_et_gaz": ("LES 2", "frein et gaz"),
 "corde_trop_vite": ("+{v}", "km/h, trop vite"), "frein_sortie": ("REFREINÉ", "après la corde"), "braquage_tot": ("{v} m", "tourné trop tôt"), "braquage_tard": ("{v} m", "tourné trop tard"), "volant_corrige": ("{v} ×", "volant corrigé"), "corde_tot": ("{v} m", "touchée trop tôt"), "corde_tard": ("{v} m", "touchée trop tard"),
 "volant_sortie": ("{v} %", "encore tourné"), "leve_tot": ("{v} m", "pied levé trop tôt"), "arrivee_lente": ("−{v}", "km/h, trop lent"), "corde_lente": ("−{v}", "km/h, trop lent"), "gaz_tard": ("{v} m", "gaz trop tard"), "gaz_absent": ("0 %", "pas de gaz"), "sortie_lente": ("−{v}", "km/h, trop lent"),
 "retro_en_virage": ("{v} ×", "rétrogradé trop tard"), "rapport_bas": ("TROP BAS", "un rapport de plus"), "rapport_haut": ("TROP HAUT", "un rapport de moins"), "limiteur": ("AU MAXI", "monte plus tôt"), "rapport_court": ("TROP TÔT", "laisse monter"), "gaz_hesitant": ("{v} ×", "gaz relâchés"), "patinage": ("{v} %", "de patinage"), "place_dedans": ("{v} m", "trop à l'intérieur"), "place_dehors": ("{v} m", "trop à l'extérieur"), "corde_loin": ("{v} m", "trop loin de l'intérieur"), "corde_coupee": ("{v} m", "coupé en trop"), "sortie_serree": ("{v} m", "de piste pas utilisée"), "sortie_large": ("{v} m", "trop large"), "plein_tard": ("{v} m", "à fond trop tard")}
def _val(d): v = d.get("valeur"); return ("%.1f" % abs(v)).replace(".", ",") if d.get("unite") == "cote" else v
def rang_(r): return "%d%s" % (r, "re" if r == 1 else "e")
def panneau_passe(arbre, sujet, toi, ia, marques, avant_note=None):
    """Tout ce que dessine le panneau de gauche : la note du sujet, les trois phases avec leur mesure et quoi faire, sa courbe et celle de l'IA."""
    k = SUJETS[sujet][0]; n = arbre["sujets"].get(k); X = fautes(arbre, sujet); ph = {}
    for mo in ("entree", "corde", "sortie"):
        d = X[mo]
        if d: g, pe = TUILE[d["code"]]; c = _trouver(sujet, mo, d["code"]); ph[mo] = {"note": d["note"], "gros": g.format(v=_val(d)), "petit": pe.format(r=rang_(d.get("rapport") or 0)), "fait": _remplir(c[1], d).rstrip("."), "faire": _remplir(c[2], d).rstrip(".")}
        else: ph[mo] = {"note": None, "gros": "OK", "petit": F[sujet]["bien"][mo].rstrip(".").lower(), "fait": None, "faire": None}
    L = [m for m in ph if ph[m]["faire"]]; pire = min(L, key=lambda m: ph[m]["note"]) if L else None
    return {"sujet": sujet, "mot": SUJETS[sujet][1], "note": n, "delta": None if avant_note is None or n is None else n - avant_note, "phases": ph, "pire": pire, "toi": toi, "ia": ia, "marques": marques, "ecarts": arbre.get("ecarts") if sujet == "trajectoire" else None}
def panneau_arrive(fiche, sujet, longueur_m, dernier=None, courbes=None):
    """Tout ce que dessine le panneau de droite : les trois repères du sujet, la courbe de l'IA à refaire, la faute de la dernière fois et la consigne."""
    c, e, s = fiche["corde"], fiche["entree"], fiche["sortie"]; m = lambda a, b: int(round(((b - a) % 1.0) * longueur_m)); K = courbes or {}; r = lambda x: rang_(x) if x else "–"; vc, vs = round(c["vitesse_kmh"]), round(s["vitesse_kmh"]); g = m(c["npos"], s["npos_gaz"])
    ou = "à l'entrée" if fiche.get("rapport_ou") == "entree" else "à la corde"; e_ = (K.get("rapport") or [None]); it = (K.get("marques") or {}).get("tourne"); re = K["rapport"][min(len(e_) - 1, int(it))] if it is not None and K.get("rapport") else None
    if fiche.get("rapport_ou") == "entree": re = fiche.get("rapport_corde")
    if re and fiche.get("rapport_corde") and fiche.get("rapport_ou") == "entree": re = min(re, fiche["rapport_corde"])
    cib = {"freinage": [("%d m" % m(e["npos_freinage"], c.get("npos_premiere") or c["npos"]), "avant la 1re corde" if c.get("npos_premiere") else "avant la corde"), ("%d" % vc, "km/h à la corde"), (r(fiche.get("rapport_corde")), ou)],
           "trajectoire": [("%d m" % m(e.get("npos_braquage_dernier") or e["npos_braquage"], c["npos"]), "tourne avant corde"), ("%d" % vc, "km/h à la corde"), ("%d m" % m(c["npos"], s["npos"]), "corde à sortie")],
           "vitesse": [("%d" % round(e["vitesse_arrivee_kmh"]), "km/h à l'arrivée"), ("%d" % vc, "km/h à la corde"), ("%d" % vs, "km/h en sortie")],
           "rapports": [(r(re), "quand tu tournes"), (r(fiche.get("rapport_corde")), ou), (r(fiche.get("rapport_sortie")), "en sortie")],
           "gaz": [("DÈS" if g < 12 or g > 400 else "%d m" % g, "la corde" if g < 12 or g > 400 else "après la corde"), ("%d" % vs, "km/h en sortie"), (r(fiche.get("rapport_sortie")), "en sortie")]}[sujet]
    X = fautes(dernier, sujet) if dernier else {}; L = [(a_, c_) for a_, _, c_ in sorted((x["note"], i, mo) for i, (mo, x) in enumerate(X.items()) if x and x["code"] != "arrivee_lente")]; q = None
    if L: mo = L[0][1]; d = X[mo]; g_, pe = TUILE[d["code"]]; q = {"moment": mo, "gros": g_.format(v=_val(d)), "petit": pe.format(r=rang_(d.get("rapport") or 0))}; t = _remplir(_trouver(sujet, mo, d["code"])[3], dict(d, valeur=min(d.get("valeur") or 0, 50)))
    else: t = "Refais pareil" if dernier else F[sujet]["base" if e.get("fort", e.get("deceleration_max_g", 2) >= 1.5) else "doux"]
    import courbes as CO
    return {"sujet": sujet, "mot": SUJETS[sujet][1], "cibles": cib, "consigne": t.rstrip("."), "faute": q, "note": (dernier or {}).get("sujets", {}).get(SUJETS[sujet][0]), "ia": K.get(CO.CANAL[sujet]), "marques": K.get("marques"), "plan": [[a, b] for a, b in zip(K["x"], K["z"])] if sujet == "trajectoire" and K.get("x") else None, "ecarts": (dernier or {}).get("ecarts") if sujet == "trajectoire" else None, "toi": ((dernier or {}).get("specialite") or {}).get("toi"), "tourne_m": m(e.get("npos_braquage_dernier") or e["npos_braquage"], c["npos"])}
def phrases(fiches, longueur_m):
    """Tous les bouts, à fabriquer d'avance."""
    out = []
    for s in F:
        out += ["%s, %d." % (SUJETS[s][1], n) for n in range(15, 101)]
        for mo in OU:
            for c, fait, faire, prochain in F[s][mo]:
                if "{b}" in fait: out += [OU[mo] + _min(_remplir(fait, {"valeur": v, "rapport": g})) for v in BOITE_M for g in ((3, 4, 5) if "{g}" in fait else (3,))] + [faire] + [_remplir(prochain, {"valeur": v, "rapport": g}) for v in (BOITE_M if "{b}" in prochain else (5,)) for g in ((2, 3, 4, 5, 6) if "{g}" in prochain else (3,))] + ([OU[mo] + _min(_remplir(fait, {"valeur": v, "rapport": g})) for v in BOITE_M for g in (2, 6)] if "{g}" in fait else []); continue
                for v in sorted(set(METRES) | set(KMH) | set(PCT)) if "{c}" not in fait and "{" in fait + prochain else (1, 2, 3, 4, 5) if "{c}" in fait else (10,): out += [OU[mo] + _min(_remplir(fait, {"valeur": v})), _remplir(faire, {"valeur": v}), _remplir(prochain, {"valeur": v})]
            out.append(OU[mo] + _min(F[s]["bien"][mo]))
        out += [eclair(mo, {"code": c[0], "rapport": g}) for mo in OU for c in F[s][mo] if c[0] in RAPIDE for g in ((2, 3, 4, 5, 6) if "{g}" in RAPIDE[c[0]] else (3,))]
        out += [F[s]["base"], F[s]["doux"]]
        for f in fiches: out += [repere(f, s, longueur_m), court(repere(f, s, longueur_m)), _mini(f), _sortir(f), "%d en sortie." % (int(f["sortie"]["vitesse_kmh"] / 5 + .5) * 5)]
    out += ["%s." % f.get("dire", f["nom"]) for f in fiches]
    vu = set(); return [x for x in out + list(ATTENTION.values()) + ["%d points de mieux." % g for g in GAINS] + ["Refais pareil.", "Parfait.", "Rien à corriger.", "Le reste est bon.", AVANT_LUI] if x and not (x in vu or vu.add(x))]
def lignes_droites(reglages_d=None):
    'Voir CLAUDE.md.'
    if os.environ.get("ACE_SUJET_ESSAI") is not None: return os.environ["ACE_SUJET_ESSAI"] == "lignes"
    try: mode = json.load(open(os.path.join(RAC, "MODE_ACTIF"), encoding="utf-8")); dep = time.mktime(time.strptime(mode["depuis"], "%Y-%m-%d %H:%M:%S"))
    except Exception: return False
    r = reglages_d
    if r is None:
        try: import reglages; r = json.load(open(reglages.FICHIER, encoding="utf-8"))
        except Exception: r = {}
    if (r.get("mode_coach_t") or 0) >= dep: return r.get("mode_coach") == "lignes"
    try: x = json.load(open(os.path.join(RAC, "lanceur", "entrainement_en_cours.json"), encoding="utf-8")); return str(mode.get("seance", "")) == x["seance"] and x["demande"]["genre"] in ("lignes", "lecon")
    except Exception: return False
def choisi(reglages_d=None):
    """Le sujet unique en cours, ou None : l'exercice « Un sujet » de la page Entraînement, ou « Marco, que le freinage » dit pendant cette partie. Le dernier choix gagne."""
    if os.environ.get("ACE_SUJET_ESSAI") is not None: return os.environ["ACE_SUJET_ESSAI"]
    try: mode = json.load(open(os.path.join(RAC, "MODE_ACTIF"), encoding="utf-8"))
    except Exception: mode = {}
    try: dep = time.mktime(time.strptime(mode["depuis"], "%Y-%m-%d %H:%M:%S"))
    except Exception: dep = 0
    r = reglages_d or {}; v = str(r.get("mode_coach") or ""); tv = r.get("mode_coach_t") or 0
    if tv and tv >= dep: import multi_sujets as MS; return MS.valide(v[6:]) if v.startswith("sujet:") else ""
    try:
        x = json.load(open(os.path.join(RAC, "lanceur", "entrainement_en_cours.json"), encoding="utf-8")); q = x["demande"]
        if str(mode.get("seance", "")) == x["seance"] and q["genre"] == "sujet": import multi_sujets as MS; return MS.valide(q["sujet"])
    except Exception: pass
    return ""
