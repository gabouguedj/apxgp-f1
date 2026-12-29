# -*- coding: utf-8 -*-
"LES MODES D'ENTRAÎNEMENT À 2 OU 3 SUJETS ."
import specialite as SP
ORDRE = ("freinage", "trajectoire", "vitesse", "rapports", "gaz"); MAXI = 3
MAX_APRES = {2: 9.0, 3: 7.0}; MAX_AVANT = {2: 6.5, 3: 5.0}
ATTENTE_S = 5.0
SERRE_S = 5.5
SURETE = 0.92
MOT_S = 2.0
GAIN_MINI = 5

def liste(s):
    """« gaz+freinage » -> ["freinage", "gaz"] ; un sujet seul -> ["gaz"] ; rien, un inconnu, un doublon ou plus de trois -> []."""
    L = [x for x in str(s or "").split("+") if x]
    return [x for x in ORDRE if x in L] if L and len(L) <= MAXI and len(set(L)) == len(L) and all(x in ORDRE for x in L) else []
def valide(s): return "+".join(liste(s))
def plusieurs(s): return len(liste(s)) >= 2
def attend_la_suite(s): return any(x in ("rapports", "vitesse") for x in liste(s))

FAMILLE = {"gaz_tard": "relance", "plein_tard": "relance", "gaz_absent": "relance", "relance_molle": "relance", "sortie_lente": "relance", "leve_tot": "lever", "arrivee_lente": "lever"}
def etat(arbre, sujets):
    """Un dictionnaire par sujet mesuré, le plus raté d'abord : {sujet, mot, note, bon, faute : (phase, feuille) ou None}."""
    out = []; pris = set()
    for s in sujets:
        cle, mot = SP.SUJETS[s]; n = (arbre.get("sujets") or {}).get(cle)
        if n is None: continue
        X = [(d["code"] == "arrivee_lente", d["note"], mo, d) for mo, d in SP.fautes(arbre, s).items() if d]
        out.append({"sujet": s, "mot": mot, "note": n, "bon": n >= SP.SEUIL and not X, "L": sorted(X, key=lambda x: x[:2])})
    out.sort(key=lambda e: (e["note"], e["L"][0][1] if e["L"] else 100))
    for e in out:
        e["faute"] = next(((mo, d) for _, _, mo, d in e.pop("L") if (mo, FAMILLE.get(d["code"], d["code"])) not in pris), None)
        if e["faute"]: pris.add((e["faute"][0], FAMILLE.get(e["faute"][1]["code"], e["faute"][1]["code"])))
    return out

def _dire(e, forme):
    """Ce qu'on dit d'un sujet. complet : note, faute mesurée, geste ; fait : sans le geste ; eclair : note et trois mots ; mot : les trois mots ; note ; rien."""
    note = "%s, %d." % (e["mot"], e["note"])
    if forme == "rien": return ""
    if forme == "note" or not e["faute"]: return note
    mo, d = e["faute"]; _, fait, faire, _ = SP._trouver(e["sujet"], mo, d["code"]); long_ = SP.OU[mo] + SP._min(SP._remplir(fait, d)); court = SP.eclair(mo, d) or long_
    return {"complet": " ".join((note, long_, SP._remplir(faire, d))), "fait": note + " " + long_, "eclair": note + " " + court, "mot": court}[forme]

ECHELLE = {1: [("complet",), ("fait",), ("eclair",), ("mot",)],
           2: [("complet", "fait"), ("complet", "eclair"), ("complet", "mot"), ("fait", "mot"), ("eclair", "eclair"), ("eclair", "mot"), ("mot", "mot"), ("eclair", "rien"), ("mot", "rien")],
           3: [("complet", "mot", "mot"), ("fait", "mot", "mot"), ("eclair", "mot", "mot"), ("mot", "mot", "mot"), ("eclair", "mot", "rien"), ("mot", "mot", "rien"), ("eclair", "rien", "rien"), ("mot", "rien", "rien")]}
PHASE = {"entree": 0, "corde": 1, "sortie": 2}
def _formes(E, n):
    """Les phrases possibles pour ce virage, de la plus riche à la plus courte, sous forme de listes de bouts."""
    if not any(e["faute"] for e in E):
        N = [_dire(e, "note") for e in E]; fin = ["Rien à corriger."] if all(e["bon"] for e in E) else []
        return ([N + fin, N] if fin else [N]) + [N[:1] + fin, N[:1]]
    W, R = E[0], E[1:]; out = []
    for f in ECHELLE[len(E)]:
        q = []
        for e, x in zip(R, f[1:]):
            if x == "rien": continue
            if not e["faute"]:
                if n == 2 and x != "mot": q.append((9, _dire(e, "note")))
            else: q.append((PHASE[e["faute"][0]], _dire(e, x)))
        out.append([_dire(W, f[0])] + [t for _, t in sorted(q)])
    return out
def apres(arbre, sujets, budget_s=12.0, dur=SP.duree, avant_notes=None, retard=None, bref=False):
    """La phrase dite après le virage, la plus riche qui tient dans budget_s secondes ; "" si rien ne tient.
    avant_notes : {sujet : note du passage d'avant} ; retard : le reproche du virage d'avant, pas encore dit : il passe avant les détails de celui-ci.
    bref : la plus courte au lieu de la plus riche."""
    E = etat(arbre, sujets); n = len(sujets); colle = lambda L: " ".join(x for x in L if x)
    if not E: return retard if retard and dur(retard) <= budget_s else ""
    F = _formes(E, n)[::-1 if bref else 1]; choix = None; extra = None
    for r in ([retard] if retard else []) + [None]:
        b = min(budget_s, MAX_APRES.get(n, 9.0) + (dur(r) if r else 0)); choix = next((f for f in F if dur(colle(f + [r])) <= b), None); extra = r
        if choix: break
    if not choix: return ""
    if bref: return colle(choix + [extra])
    if n == 3 and len(E) > 1 and E[0]["faute"] and all(e["bon"] for e in E[1:]) and dur(colle(choix + ["Le reste est bon.", extra])) <= b: choix = choix + ["Le reste est bon."]
    G = [(e["note"] - (avant_notes or {}).get(e["sujet"], 999), "%s, %d." % (e["mot"], e["note"])) for e in E]; G = [(g, t) for g, t in G if g >= GAIN_MINI and any(x.startswith(t) for x in choix)]
    if G:
        g, t = max(G); p = "%d points de mieux." % max(z for z in SP.GAINS if z <= g); c2 = [x.replace(t, t + " " + p, 1) if x.startswith(t) else x for x in choix]
        if dur(colle(c2 + [extra])) <= b: choix = c2
    return colle(choix + [extra])
def rattrapage(arbre, sujets):
    """Pas eu le temps d'en parler : la phrase à coller après le virage suivant, ou None si tout allait bien."""
    E = etat(arbre, sujets)
    return None if not E or E[0]["bon"] else SP.AVANT_LUI + " " + _dire(E[0], "mot")

HORS_SUJET = {"frein_tot", "frein_tard", "frein_mou", "frein_hesitant", "gaz_hesitant"}
def _correction(e, fiche, L, seule):
    """La correction d'un sujet. seule : elle ne suit pas son propre repère, il faut donc qu'elle se comprenne sans lui."""
    mo, d = e["faute"]; t = SP._remplir(SP._trouver(e["sujet"], mo, d["code"])[3], dict(d, valeur=min(d.get("valeur") or 0, 50))); r = SP.court(SP.repere(fiche, e["sujet"], L))
    if not seule or d["code"] not in HORS_SUJET: return t
    return r if d["code"] in ("frein_tot", "frein_tard") else r + " " + t
def ordre_avant(dernier, sujets):
    """Les sujets à rappeler, le plus raté la dernière fois d'abord ; au premier passage, dans l'ordre choisi. [(sujet, état ou None)]"""
    E = [e for e in etat(dernier, sujets) if not (e["faute"] and e["faute"][1]["code"] == "arrivee_lente")] if dernier else []; F = [e for e in E if e["faute"]]
    return [(e["sujet"], e) for e in F] + [(s, None) for s in sujets if s not in [e["sujet"] for e in F]]
def tout_bon(dernier, sujets): E = etat(dernier, sujets) if dernier else []; return bool(E) and all(e["bon"] for e in E)
def avant(fiche, sujets, L, dernier=None, budget_s=9.0, dur=SP.duree, essentiel=False):
    """La phrase dite avant le virage. essentiel : le repère et la correction du plus raté, ce qui passe avant le détail du virage passé."""
    n = len(sujets); O = ordre_avant(dernier, sujets); s1, e1 = O[0]; r = SP.repere(fiche, s1, L); B = []
    if e1: B.append(_correction(e1, fiche, L, False))
    elif tout_bon(dernier, sujets): B.append("Refais pareil.")
    if not essentiel:
        budget_s = min(budget_s, MAX_AVANT.get(n, 6.5))
        if not dernier: B.append(SP.court(SP.repere(fiche, O[1][0], L)))
        elif n == 2 and O[1][1]: B.append(_correction(O[1][1], fiche, L, True))
    for k in range(len(B), -1, -1):
        for tete in (r, SP.court(r)):
            t = " ".join(x for x in [tete] + B[:k] if x)
            if t and dur(t) <= budget_s: return t
    return ""
def court(fiche, sujets, L, dernier=None): return SP.court(SP.repere(fiche, ordre_avant(dernier, sujets)[0][0], L))

def panneau_passe(arbre, sujets, courbes, avant_notes=None):
    """courbes : {sujet : {toi, ia, marques, plan}}. Une case par sujet, toujours à la même place ; « pire » : celle dont Marco parle en premier."""
    E = etat(arbre, sujets); W = E[0] if E else None; f = W and W["faute"]; C = []
    for s in sujets:
        k = courbes.get(s) or {}; q = SP.panneau_passe(arbre, s, k.get("toi"), k.get("ia"), k.get("marques"), (avant_notes or {}).get(s)); e = next((x for x in E if x["sujet"] == s), None)
        q["dit"] = e["faute"][0] if e and e["faute"] else q["pire"]; q["plan"] = k.get("plan"); C.append(q)
    V = [e["note"] for e in E]
    return {"multi": C, "sujet": "+".join(sujets), "note": round(sum(V) / len(V)) if V else None, "pire": W["sujet"] if W and not W["bon"] else None, "phase": f[0] if f else None,
            "faire": SP._remplir(SP._trouver(W["sujet"], f[0], f[1]["code"])[2], f[1]).rstrip(".") if f else "Rien à corriger" if E and all(e["bon"] for e in E) else None}
def panneau_arrive(fiche, sujets, L, dernier=None, courbes=None):
    C = []; O = ordre_avant(dernier, sujets); K = courbes or {}
    for s in sujets: q = SP.panneau_arrive(fiche, s, L, dernier, (K.get(s) or {}).get("brut")); q.update({k: v for k, v in (K.get(s) or {}).items() if k in ("ia", "marques")}); C.append(q); q["toi"] = next((z["toi"] for z in ((dernier or {}).get("specialite") or {}).get("multi") or [] if z["sujet"] == s), None); mo = q["faute"] and q["faute"]["moment"]; q["mots"] = (SP.eclair(mo, SP.fautes(dernier, s)[mo]) or q["consigne"]).replace(", ", " : ", 1).rstrip(".") if mo else None
    D = {q["sujet"]: q for q in C}; F = [(s, e) for s, e in O if e]
    dit = [(s, _correction(e, fiche, L, False).rstrip(".")) for s, e in (F[:2] if len(sujets) == 2 else F[:1])] or ([(O[0][0], "Refais pareil")] if tout_bon(dernier, sujets) else [(s, SP.court(SP.repere(fiche, s, L)).rstrip(".")) for s, _ in O[:2]])
    return {"multi": C, "sujet": "+".join(sujets), "note": [q["note"] for q in C], "pire": F[0][0] if F else None, "consignes": [(s, t.replace("kilomètres-heure", "km/h")) for s, t in dit], "consigne": " / ".join(t for _, t in dit), "faute": D[F[0][0]]["faute"] if F else None,
            "corde_kmh": round(fiche["corde"]["vitesse_kmh"]), "rapport": fiche.get("rapport_corde"), "rapport_ou": fiche.get("rapport_ou")}

def notes(arbre): return {s: (arbre or {}).get("sujets", {}).get(k) for s, (k, _) in SP.SUJETS.items() if (arbre or {}).get("sujets", {}).get(k) is not None}
def _courbes(coach, fi, sujets, buf=None):
    import courbes as CO, boite as BO
    brut = CO.lire(coach.dossier).get(fi["nom"]) or {}; kb = BO.lire(coach.dossier).get(fi["nom"]); out = {}
    for s in sujets:
        d = {"brut": brut, "toi": CO.joueur(buf, fi, coach.L, s) if buf else None, "ia": brut.get(CO.CANAL[s]), "marques": brut.get("marques")}
        if kb and s in ("rapports", "vitesse"):
            c = "r" if s == "rapports" else "v"; d.update(ia=kb["rapport" if c == "r" else "v"], marques=kb["marques"], toi=BO.courbe(buf, fi, coach.L, kb, c) if buf else None)
        if s == "trajectoire" and brut.get("x"): d["plan"] = [[a, b] for a, b in zip(brut["x"], brut["z"])]
        out[s] = d
    return out
def _place_apres(coach, i):
    """Secondes de parole entre la sortie du virage i et le freinage du suivant, d'après la fiche du circuit (vitesses de l'IA)."""
    f, sv = coach.fiches[i % len(coach.fiches)], coach.fiches[(i + 1) % len(coach.fiches)]; return coach._avant_frein(sv, f["sortie"]["npos"], f["sortie"]["vitesse_kmh"] / 3.6) - 0.85
def _colle(coach, i): return _place_apres(coach, i) * SURETE - 0.1 < 2 * MOT_S + 1.25
def annoncer(coach, fi, budget_s, essentiel):
    """L'annonce du virage fi. Trois virages collés (First Corner, S Curves et Gyaku à Suzuka) : elle attend la sortie du virage d'avant, pour que son reproche ait sa place."""
    i = coach.fiches.index(fi); pr = coach.fiches[i - 1]
    if not essentiel and budget_s <= 6.5 and pr["nom"] not in coach.dits and ((pr["sortie"]["npos"] + 0.006 - (coach.prec or 0.0)) % 1.0) < 0.1 and _colle(coach, i - 1) and _colle(coach, i): coach.retenue = fi["nom"]; return ""
    return avant(fi, liste(coach.sujet), coach.L, coach.p.dernier_complet.get(fi["nom"]), budget_s=budget_s, essentiel=essentiel)
def parler(coach, i, npos, ms, t, arbre, libre):
    """La phrase du virage i, à sa sortie. libre : les secondes restantes une fois l'annonce du virage suivant comptée. Rend None s'il n'y a rien à dire maintenant.
    Anticiper passe d'abord : un reproche qui ne tient pas attend le virage suivant. L'annonce ne cède sa place (à la forme la plus courte) que si le reproche serait perdu :
    il a déjà attendu un virage, ou le virage suivant est lui aussi trop collé. Le panneau de droite, lui, montre toujours le repère."""
    S = liste(coach.sujet); fi = coach.fiches[i]; av = notes(coach.p.dernier_complet.get(fi["nom"])); r = coach._rate; coach._rate = None; sv = coach.fiches[(i + 1) % len(coach.fiches)]["nom"]
    retard = r[2] if r and r[0] == coach.fiches[i - 1]["nom"] and r[1] in (coach.tour, coach.tour - (i == 0)) else None
    if getattr(coach, "retenue", None) == sv: coach.annonces.discard(sv); libre = coach._budget(i, npos, ms, "sujet") - max(0.0, coach.parle - t)
    coach.retenue = None
    vrai = lambda x: x * SURETE - 0.15 - (0.3 if coach.parle > t else 0.0)
    if sv in coach.annonces: libre = vrai(libre)
    txt = apres(arbre, S, libre, avant_notes=av, retard=retard) if libre > 0 else ""; q = rattrapage(arbre, S)
    if sv not in coach.annonces and (retard and retard not in txt or q and not txt and _place_apres(coach, i + 1) * SURETE - 0.1 < SP.duree(q) + MOT_S):
        coach.annonces.add(sv); tout = vrai(coach._budget(i, npos, ms, "sujet") - max(0.0, coach.parle - t)); coach.annonces.discard(sv)
        t2 = apres(arbre, S, tout, avant_notes=av, retard=retard, bref=True)
        if t2 and (not txt or retard in t2): txt = t2
    if q and not txt: coach._rate = (fi["nom"], coach.tour, q)
    return txt or None
def temps_libre(coach, npos, vitesse_kmh, af):
    """Pour la régie : les secondes avant le prochain freinage. Elle divisait par la vitesse du moment ; en sortie de virage lent la voiture accélère, et la phrase finissait 0,1 à 0,3 s après le freinage."""
    if not af: return af
    f = min(coach.fiches, key=lambda f: (f["entree"]["npos_freinage"] - npos) % 1.0)
    return min(af, SURETE * coach._avant_frein(f, npos, max(vitesse_kmh, 60.0) / 3.6))
def passe(coach, fi, arbre): S = liste(coach.sujet); return panneau_passe(arbre, S, _courbes(coach, fi, S, coach.buf), notes(coach.p.dernier_complet.get(fi["nom"])))
def arrive(coach, fi): S = liste(coach.sujet); return panneau_arrive(fi, S, coach.L, coach.p.dernier_complet.get(fi["nom"]), _courbes(coach, fi, S))

NOMS = {"freinage": "le freinage", "trajectoire": "la trajectoire", "vitesse": "la vitesse", "rapports": "les rapports", "gaz": "les gaz"}
def noms(sujets): L = [NOMS[s] for s in sujets]; return L[0] if len(L) == 1 else ", ".join(L[:-1]) + " et " + L[-1]
def changer(actuel, ordre, sujet):
    """« Marco, ajoute les gaz », « Marco, enlève les gaz » : (nouveau choix, ce que répond Marco)."""
    L = liste(actuel)
    if ordre == "ajoute":
        if sujet in L: return "+".join(L), "On travaille %s." % NOMS[sujet]
        if len(L) >= MAXI: return "+".join(L), "Trois sujets, pas plus."
        return valide("+".join(L + [sujet])), "J'ajoute %s." % NOMS[sujet] if L else "On travaille %s." % NOMS[sujet]
    R = [x for x in L if x != sujet]
    if sujet not in L or not R: return "+".join(L), "Il me faut au moins un sujet." if L == [sujet] else "On ne travaillait pas %s." % NOMS[sujet]
    return "+".join(R), "J'enlève %s." % NOMS[sujet]
def phrases_neuves(): return ["J'ajoute %s." % x for x in NOMS.values()] + ["J'enlève %s." % x for x in NOMS.values()] + ["On ne travaillait pas %s." % x for x in NOMS.values()] + ["Trois sujets, pas plus.", "Il me faut au moins un sujet."]
if __name__ == "__main__":
    import json, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "multi_sujets_phrases.json")
    json.dump({"_": "Phrases neuves des modes à 2 ou 3 sujets, à fabriquer (voix marco). Tout le reste réutilise les bouts de specialite.phrases().", "phrases": phrases_neuves()}, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(len(phrases_neuves()), "phrases dans", f)
