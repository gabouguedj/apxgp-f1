# -*- coding: utf-8 -*-
'LA NOTE DU TOUR .'
import json, os
import note_chrono as NC
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI)
RATIO = 1.157
PROPRETE = {"patinage": 1, "large": 1, "bloque": 1, "derapage": 2, "sortie": 5, "tete": 6}; CASSE = {"jaune": 3, "orange": 6, "rouge": 10}; MAXI, NON_VALIDE = 20, 10
NOMS = {"patinage": "ça a patiné", "large": "sorti un peu large", "bloque": "roues avant bloquées", "derapage": "glissade", "sortie": "sortie de piste", "tete": "tête-à-queue"}
def reference(dossier):
    """(tour de l'IA la meilleure, de la plus lente) en secondes, ou None."""
    try: j = json.load(open(os.path.join(dossier, "NOTE_CHRONO.json"), encoding="utf-8")); r = j["tour_ia_s"]; return r, j.get("tour_lent_s") or r * RATIO
    except Exception: return None
def aventure():
    try: return str(json.load(open(os.path.join(RAC, "MODE_ACTIF"), encoding="utf-8")).get("seance", "")).startswith("HIST_")
    except Exception: return False
def fautes(faits):
    """[(points, quoi, où)] : ce qui n'a pas été propre dans ce tour. faits : [(fichier, fiche)] de dehors.py."""
    F = []
    for nf, x in faits:
        if x.get("genre") == "incident" and x.get("quoi") in PROPRETE and x.get("tu") != "il roulait à peine : départ, ou il repart": F.append((PROPRETE[x["quoi"]], NOMS[x["quoi"]], x.get("virage"), x["quoi"]))
        elif x.get("genre") == "casse": F.append((CASSE.get(x.get("couleur"), 3), "voiture abîmée : %s" % x.get("nom", ""), None, "casse"))
    return F
def noter(dossier, temps_ms, virages, faits=(), valide=True):
    """virages : {nom: arbre} de ce tour. Rend {"note", "note_chrono", "proprete", "fautes", "causes", "virages", "lignes"} ou None sans référence."""
    r = reference(dossier)
    if not r or not temps_ms: return None
    t = temps_ms / 1000.0; ch = max(0.0, min(100.0, 100.0 - 50.0 * (t - r[0]) / (r[1] - r[0]))); C = []
    V = {n.replace(" [C]", ""): a["temps"] for n, a in virages.items() if a.get("temps")}; LG = {x["ligne"]: x for nf, x in faits if nf == "NOTES_LIGNES.jsonl" and x.get("note") is not None}
    P = [(n, max(0.0, m["ecart"]), m.get("cause"), "virage") for n, m in V.items()] + [(x["nom"], max(0.0, x["ecart_s"]), (x["causes"] or [None])[0], "ligne") for x in LG.values()]
    perdu, tot = 100.0 - ch, sum(p for _, p, _, _ in P); ecart = max(0.0, t - r[0]); reste = max(0.0, ecart - tot); base = tot + reste
    for n, p, c, k in P:
        if p > 0 and base: C.append({"virage": n, "genre": k, "moment": (c or {}).get("moment"), "sujet": "chrono", "code": (c or {}).get("code") or "chrono", "quoi": "%s : %.1f s de trop%s" % (n, p, ", " + c["dit"].rstrip(".").lower() if c and c.get("dit") else ""), "note": None, "perdu_s": round(p, 2), "points": perdu * p / base})
    if reste > .05 and base: C.append({"virage": None, "genre": "reste", "moment": None, "sujet": "chrono", "code": "chrono", "quoi": "le reste du tour : %.1f s" % reste, "note": None, "perdu_s": round(reste, 2), "points": perdu * reste / base})
    elif not base and perdu > 0: C.append({"virage": None, "genre": "reste", "moment": None, "sujet": "chrono", "code": "chrono", "quoi": "chrono", "note": None, "points": perdu})
    F = fautes(faits); brut = sum(f[0] for f in F); k = min(1.0, MAXI / brut) if brut else 1.0; note = ch
    for pts, quoi, ou, code in F: C.append({"virage": ou, "genre": "proprete", "moment": None, "sujet": "proprete", "code": code, "quoi": quoi + (" (%s)" % ou if ou else ""), "note": None, "points": pts * k}); note -= pts * k
    if not valide: C.append({"virage": None, "genre": "penalite", "moment": None, "sujet": "penalite", "code": "non_valide", "quoi": "tour refusé par le jeu", "note": None, "points": NON_VALIDE}); note -= NON_VALIDE
    n = max(0, min(100, int(round(note)))); C.sort(key=lambda c: -c["points"])
    for c in C: c["points"] = round(c["points"], 2)
    e = round((100 - n) - sum(c["points"] for c in C), 2)
    if e: C.append({"virage": None, "genre": "arrondi", "moment": None, "sujet": "arrondi", "code": "arrondi", "quoi": "arrondi, note jamais sous zéro", "note": None, "points": e})
    return {"note": n, "note_chrono": round(ch), "proprete": round(min(MAXI, brut), 1), "fautes": [{"points": round(f[0] * k, 1), "quoi": f[1], "ou": f[2]} for f in F], "causes": C, "virages": {a: m["note"] for a, m in V.items()}, "lignes": {str(x["ligne"]): x["note"] for x in LG.values()}}
