# -*- coding: utf-8 -*-
"UN DUEL CONTRE L'IA À CHAQUE PALIER ."
import json, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); L = os.path.join(A, "lanceur")
for d in (L, ICI):
    if d not in sys.path: sys.path.insert(0, d)
import points as P
import entrainement as EN
NIV = P.lire(os.path.join(ICI, "NIVEAUX_IA.json"), None); GARDE = os.path.join(A, "sauvegarde", "DUELS.json"); COURS = os.path.join(L, "duel_en_cours.json")
PAL = [n for n, _ in P.PALIERS]

RIVAUX = dict(zip(PAL, [("Rookie", "ROOK"), ("Pilote d'essai", "ESSA"), ("Pilote de réserve", "RESE"), ("Titulaire", "TITU"), ("Régulier des points", "POIN"), ("Habitué du podium", "PODI"), ("Vainqueur de Grand Prix", "VAIN"), ("Prétendant au titre", "PRET"), ("Champion du monde", "CHAM"), ("Légende", "LEGE")]))
LE = dict(zip(PAL, ("le ", "le ", "le ", "le ", "le ", "l'", "le ", "le ", "le ", "la ")))
NATIONS = ("FRA", "ITA", "ESP", "DEU", "GBR", "NLD", "BRA", "JPN", "FIN", "MCO")
def ia_ms(c): return P.lire(os.path.join(A, "circuits", c, "REFERENCE_CHRONO.json"), {}).get("ia_100_s", 85.0) * 1000
def courbe(c, niv=None):
    """Les forces mesurées pour ce circuit, [(force, temps relatif)] ; vide s'il y en a moins de 3 : on ne devine pas une courbe sur un point."""
    t = (niv or NIV)["temps_par_force"]; t = t[c] if len(t.get(c) or {}) >= 3 else t.get("tous") or {}
    return sorted((float(f), float(r)) for f, r in t.items() if r) if len(t) >= 3 else []
def forces(c, niv=None):
    """{palier: force}. Mesurée : celle qui roule au rythme de la note. Sinon la table [C]. Toujours croissante d'au moins 1 % : deux paliers n'ont jamais le même adversaire."""
    niv = niv or NIV; K = courbe(c, niv); out = []
    for n in PAL:
        if not K: f = niv["paliers"][str(n)]["force"]
        else:
            r = niv["rythme_vise"][str(n)] + (niv["marge_course"] if n < 100 else 0); f = K[0][0] if r >= K[0][1] else K[-1][0]
            for (f0, r0), (f1, r1) in zip(K, K[1:]):
                if min(r0, r1) <= r <= max(r0, r1) and r0 != r1: f = f0 + (f1 - f0) * (r - r0) / (r1 - r0)
        out.append(max(niv["force_mini"], min(1.0, f)))
    for i in range(1, len(out)): out[i] = max(out[i], out[i - 1] + .01)
    for i in range(len(out)): out[-1 - i] = min(out[-1 - i], 1.0 - .01 * i)
    return dict(zip(PAL, [round(f, 3) for f in out]))
def lest_de(c, n, f, niv):
    """Les kilos à ajouter à la voiture de l'adversaire quand même l'IA la plus faible roule plus vite que la note du palier (coach\\lest.py) ; 0 sans mesure."""
    K = courbe(c, niv)
    if not K: return 0
    r = niv["rythme_vise"][str(n)] + (niv["marge_course"] if n < 100 else 0); x = next((r0 + (r1 - r0) * (f - f0) / (f1 - f0) for (f0, r0), (f1, r1) in zip(K, K[1:]) if f0 <= f <= f1), K[0][1])
    import lest; return lest.pour(r / x) if r / x > 1.003 else 0
def duel(c, n, niv=None):
    """La définition complète du duel de ce circuit à ce palier."""
    niv = niv or NIV; q = niv["paliers"][str(n)]; tour = ia_ms(c) / 1000 * niv["rythme_vise"][str(n)]; nb = max(2, min(q["tours"], int(niv["duree_max_s"] / tour))); nom, court = RIVAUX[n]; f = forces(c, niv)[n]
    return {"lest": lest_de(c, n, f, niv), "id": "%s_%d" % (c, n), "seance": "DUEL_%s_%d" % (c, n), "circuit": c, "circuit_nom": EN.NOMS[c], "palier": n, "titre": "Duel %d, %s" % (n, EN.NOMS[c]), "adversaire": nom, "court": court, "force": f, "force_mesuree": bool(courbe(c, niv)), "tours": nb, "depart": q["depart"], "agressivite": q["agressivite"],
            "minutes": max(1.0, round((nb - .55) * tour / 60 * 2) / 2), "heure": niv["heure"], "ciel": niv["ciel"], "tour_vise_s": round(tour, 3), "objectif": "Finir devant %s%s" % (LE[n], nom),
            "accroche": "Duel à %s, %d tours, contre %s%s. %s" % (EN.NOMS[c], nb, LE[n], nom, "Tu pars devant : garde ta place." if q["depart"] == 1 else "Tu pars derrière : il faut le passer.")}
def tous(niv=None): return [duel(c, n, niv) for c in P.CIRCUITS for n in PAL]
def lire_id(i):
    c, _, n = str(i).rpartition("_"); return (c, int(n)) if c in P.CIRCUITS and n.isdigit() and int(n) in PAL else None

def ouverts(r=None):
    """Les identifiants des duels ouverts : exactement les paliers payés par points.py, un duel par palier."""
    r = r or P.calculer(); return ["%s_%d" % (c, n) for c in P.CIRCUITS for n in PAL if n == PAL[0] or str(n) in r["paliers"].get(c, {})]
def etat(r=None, garde=None):
    """Pour l'écran : les duels ouverts, gagnés ou non, et celui à proposer sur chaque circuit (le plus haut pas encore gagné)."""
    G = P.lire(GARDE, {}) if garde is None else garde; D = [dict(duel(*lire_id(i)), gagne=bool(G.get(i, {}).get("gagne")), essais=G.get(i, {}).get("essais", 0)) for i in ouverts(r)]; H = {}
    for d in D:
        if not d["gagne"]: H[d["circuit"]] = d["id"]
    return {"ok": True, "duels": D, "ouverts": len(D), "gagnes": sum(d["gagne"] for d in D), "total": len(P.CIRCUITS) * len(PAL), "a_proposer": list(H.values())}

def fiche(d, niv=None):
    """La forme que lit histoire\\fabrique_course.py : une course, une seule IA, ses 14 réglages."""
    sys.path[:0] = [x for x in (os.path.join(A, "histoire"), L) if x not in sys.path]; import fabrique_course as F
    niv = niv or NIV; mo = EN.modele(d["circuit"]); s = F.PC.ses(F.lire(mo))["scene"]
    g = {"cle": "duel_%d" % d["palier"], "prenom": "Duel", "nom": d["adversaire"], "court": d["court"], "nation": NATIONS[PAL.index(d["palier"])], "force": round(d["force"] * 100), "lest": d.get("lest", 0), "ai": dict(niv["reglages_ia"], **{k: d["force"] for k in niv.get("baissent", [])}, strength=d["force"], aggressivness_category=d["agressivite"], trait_seed=20261200 + PAL.index(d["palier"]))}
    return {"seance": d["seance"], "genre_seance": "course", "circuit": d["circuit"], "modele": mo, "nom_circuit": s["track_content_data"]["name"], "trace": s["track_layout_name"], "minutes": d["minutes"], "heure": d["heure"], "ciel": d["ciel"], "place": d["depart"], "grille": [g]}
def fabriquer(d, sortie):
    """Écrit et relit la séance dans <sortie>\\seances et <sortie>\\fiches_course ; rend la fiche (pret, ecarts)."""
    f = fiche(d); import fabrique_course as F; return F.ecrire(f, sortie), f
def preparer(i):
    k = lire_id(i)
    if not k: return {"ok": False, "message": "Je ne connais pas ce duel."}
    if i not in ouverts(): return {"ok": False, "message": "Ce duel n'est pas encore ouvert : il faut une note de %d à %s." % (k[1], EN.NOMS[k[0]])}
    d = duel(*k); r, f = fabriquer(d, L)
    if not r["pret"]: return {"ok": False, "message": "La séance du duel n'est pas conforme, je ne la lance pas.", "ecarts": r["ecarts"]}
    P.deposer(COURS, dict(d, numero=0, grille=[{k: g[k] for k in ("cle", "prenom", "nom")} for g in f["grille"]], prepare=time.time()), indent=1); return {"ok": True, "seance": d["seance"], "message": d["titre"], "objectif": d["objectif"], "accroche": d["accroche"]}

def verdict(d, place, devant, faits):
    """True gagné, False perdu, None pas mesuré. place : (la mienne, partants) ou None ; devant : l'adversaire est derrière moi d'après le fichier du jeu (True, False, None) ; faits : tours bouclés."""
    if not faits: return None
    if faits < d["tours"] - 1: return False
    return devant if devant is not None else None if not place else place[0] == 1
def noter(i, gagne, garde):
    """Un essai de plus ; une victoire ne s'efface pas."""
    x = garde.setdefault(i, {"essais": 0, "gagne": False}); x["essais"] += 1
    if gagne and not x["gagne"]: x.update(gagne=True, quand=time.strftime("%Y-%m-%d %H:%M"))
    return x
def question(place=None, depuis=None):
    """La question de fin (forme de etape_suivante.question_fin), ou None tant que le jeu n'a pas écrit ses résultats (20 s au plus). Jugé une seule fois par partie (depuis = l'heure de MODE_ACTIF)."""
    d = P.lire(COURS, None)
    if not d: return None
    if d.get("jugee") == depuis and d.get("question"): return d["question"]
    if d.get("vu_pour") != depuis: d.update(vu_pour=depuis, vu=time.time(), question=None); P.deposer(COURS, d, indent=1); return None
    attente = time.time() - d["vu"]; der = None
    if attente < 4: return None
    try: import classement; x = classement.derriere_moi({"grille": d["grille"]}, depuis); der = None if x is None else bool(x)
    except Exception: der = None
    if der is None:
        try: import place_duel; der = place_duel.devant(d["circuit"], d["tours"])
        except Exception: der = None
    if der is None and not place and attente < 20: return None
    n = sum(1 for t in P.lignes("TOURS.jsonl") if str(t.get("heure")) >= depuis and P.identifiant(t["circuit"], t.get("temps_ms")) == d["circuit"]); g = verdict(d, place, der, n); G = P.lire(GARDE, {})
    if g is not None: noter(d["id"], g, G); P.deposer(GARDE, G, indent=1)
    de = "%s battu. Ce duel est gagné pour de bon." % d["adversaire"] if g else "Résultat pas mesuré : ce duel ne compte pas." if g is None else "Il fallait finir devant, en %d tours." % d["tours"]
    q = {"id": "fin_seance", "titre": "Duel terminé", "resultat": {"atteint": g, "titre": "DUEL GAGNÉ" if g else "DUEL PAS MESURÉ" if g is None else "DUEL PERDU", "detail": de}, "question": d["titre"] + ". On fait quoi maintenant ?", "choix": [{"cle": "rejouer", "texte": "Refaire ce duel"}, {"cle": "quitter", "texte": "Quitter le jeu"}], "etat": "a_poser", "action": True}
    d.update(jugee=depuis, question=q); P.deposer(COURS, d, indent=1); return q
def main():
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    a = sys.argv[1:] or ["liste"]
    try: r = etat() if a[0] == "liste" else preparer(a[1]) if a[0] == "preparer" else dict(duel(*lire_id(a[1])), ok=True) if a[0] == "montrer" and lire_id(a[1]) else {"ok": False, "message": "commande inconnue"}
    except Exception as e: r = {"ok": False, "message": "Le duel ne répond pas.", "detail": repr(e)}
    print(json.dumps(r, ensure_ascii=False)); return 0 if r.get("ok") else 2
if __name__ == "__main__": sys.exit(main())
