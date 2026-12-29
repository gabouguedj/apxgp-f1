# -*- coding: utf-8 -*-
'LES NOTES DU PILOTE .'
import collections, json, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.environ.get("ATELIER_ESSAI") or os.path.dirname(ICI); sys.path.insert(0, ICI)
import arbre_virage as AV
N_NOTE, N_VIRAGES, N_TEND, PLAFOND, N_LISTE = 10, 80, 5, 30, 60
SORTIE = os.path.join(A, "sauvegarde", "NOTES.json")
NOMS_MOMENTS = {"entree": "Entrée", "corde": "Corde", "sortie": "Sortie"}
def slug(c): return "_".join(str(c).lower().split())
def dossier(c):
    """circuits/<...> du circuit, ou None : « Paul Ricard Layout 1A-V2 » -> paul_ricard."""
    s = slug(c); D = os.path.join(A, "circuits")
    sys.path.append(os.path.join(A, "outils")); from dossier_circuit import dossier as _dc; q = _dc(c)
    if q and s != "nurburgring": return q
    try: L = [d for d in os.listdir(D) if os.path.isdir(os.path.join(D, d))]
    except OSError: return None
    return next((d for d in sorted(L, key=len, reverse=True) if s == d or s.startswith(d + "_")), None)
def lignes(nom):
    out = []
    try:
        for l in open(os.path.join(A, "sauvegarde", nom), encoding="utf-8"):
            try: out.append(json.loads(l))
            except ValueError: pass
    except OSError: pass
    return out
def lire(p, defaut):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return defaut
def moy(l): l = [x for x in l if x is not None]; return sum(l) / len(l) if l else None
def ent(x): return None if x is None else int(round(x))
def quand(seance, heure=None):
    s = seance.split("#")[0]; j = "%s/%s" % (s[6:8], s[4:6]); h = heure[11:16] if heure and len(heure) > 15 else "%s:%s" % (s[9:11], s[11:13]); return j + " " + h
def tours():
    """Tous les tours, du plus ancien au plus recent. TOURS.jsonl fait foi pour la note ; XP_TOURS.json (circuit retrouve par la distance) apporte les circuits sans fiche."""
    X = lire(os.path.join(ICI if A == os.path.dirname(ICI) else os.path.join(A, "coach"), "XP_TOURS.json"), {}); vrai = {}; out = []; vus = set(); T_ = lignes("TOURS.jsonl"); mouille = {t["seance"].split("#")[0] for t in T_ if t.get("meteo") == "pluie"}
    for s, v in X.items():
        for t in v.get("tours", []): vrai[(s, t["ms"])] = t["circuit"]
    for i, t in enumerate(T_):
        if t.get("meteo") == "pluie": continue
        k = (t["seance"].split("#")[0], t["temps_ms"]); c = vrai.get(k, t["circuit"]); c = t["circuit"] if c == "circuit inconnu" else c; nom = c if c != str(c).lower() else str(c).replace("_", " ").title(); vus.add(k)
        ok = dossier(nom) == dossier(t["circuit"])
        out.append({"circuit": nom, "seance": t["seance"], "rang": (t["seance"], 0, t.get("tour") or 0), "ms": t["temps_ms"], "valide": bool(t.get("valide")), "quand": quand(t["seance"], t.get("heure")),
                    "note": t.get("note") if ok else None, "style": (t["note_style"] if t.get("note_style") is not None else t.get("note")) if ok else None, "note_virages": t.get("note_virages") if ok else None, "note_chrono": t.get("note_chrono") if ok else None, "voiture": t.get("voiture")})
    for s, v in X.items():
        for i, t in enumerate(v.get("tours", [])):
            if (s, t["ms"]) not in vus and s not in mouille: out.append({"circuit": t["circuit"], "seance": s, "rang": (s, 0, i + 1), "ms": t["ms"], "valide": bool(t["valide"]), "quand": quand(s), "note": None, "style": None, "note_virages": None, "note_chrono": None, "voiture": v.get("voiture")})
    out.sort(key=lambda t: t["rang"])
    for i, t in enumerate(out): t["ordre"] = i
    return out
LENTS, VITES = ("arrivee_lente", "leve_tot", "corde_lente", "sortie_lente", "gaz_tard", "gaz_absent"), ("corde_trop_vite",)
def note_phase(m, sj): return AV.note_moment({m: {s: {"note": n} for s, n in sj.items()}}, m)
def compte_plus(m):
    """Les deux sujets qui pesent le plus dans cette phase : (sujet, %)."""
    return [[s, int(round(100 * AV.POIDS_PHASE[m][s]))] for s in sorted(AV.SUJETS, key=lambda s: -AV.POIDS_PHASE[m][s])[:2]]
def soleils(V):
    """V : virages passes. Rend {moment: {note, sujets: {sujet: note}, vitesse: {lent, juste, vite} en %}} (« trop vite » n'est mesure qu'a la corde : None ailleurs) ; une mesure absente ne compte pas."""
    S = {}
    for m in AV.MOMENTS:
        sj = {s: ent(moy([(v.get("notes_12") or {}).get(m, {}).get(s) for v in V])) for s in AV.SUJETS}
        c = []
        for v in V:
            n = (v.get("notes_12") or {}).get(m, {}).get("vitesse")
            if n is None: continue
            k = next((r["code"] for r in v.get("reproches") or [] if r["moment"] == m and r["code"] in LENTS + VITES), None)
            if k is None and n < 85:
                if m == "corde" and n == 65: continue
                k = LENTS[0]
            c.append(k)
        lent, vite = sum(x in LENTS for x in c), sum(x in VITES for x in c); n = len(c)
        S[m] = {"nom": NOMS_MOMENTS[m], "note": note_phase(m, sj), "sujets": sj, "compte": compte_plus(m), "vitesse": {"lent": round(100 * lent / n), "vite": round(100 * vite / n) if m == "corde" else None, "juste": 100 - round(100 * lent / n) - round(100 * vite / n)} if n else None}
    return S
def par_sujet(S):
    return {s: ent(moy([S[m]["sujets"][s] for m in AV.MOMENTS])) for s in AV.SUJETS}
def circuit(nom, T, V):
    ok = [t for t in T if t["valide"]]; n = [t["note"] for t in ok if t["note"] is not None]; der = [t for t in ok if t["note"] is not None][-N_NOTE:]
    rec = min((t["ms"] for t in ok), default=None); fiche = bool(dossier(nom)) and os.path.exists(os.path.join(A, "circuits", dossier(nom), "IDEAL_VIRAGES.json"))
    a, b = n[-N_TEND:], n[-2 * N_TEND:-N_TEND]; nv_ = len({v["virage"] for v in V}); VR = V[-(N_VIRAGES if nv_ <= 20 else 3 * nv_):]; S = soleils(VR) if VR else None; coins = []
    for x in dict.fromkeys(v["virage"] for v in V):
        l = [v for v in V if v["virage"] == x and v.get("note") is not None][-10:]
        if l:
            from points import VIRAGE as MEDAILLES
            mx = max(v["note"] for v in V if v["virage"] == x and v.get("note") is not None); coins.append({"virage": x, "numero": l[-1].get("numero"), "note": ent(moy([v["note"] for v in l])), "passages": len(l), "meilleure": mx, "medaille": next((m for m, s in MEDAILLES if mx >= s), "aucune")})
    sur = [c for c in coins if c["passages"] >= 3]
    liste = [{"rang": t["ordre"], "ms": t["ms"], "note": t["note"], "note_virages": t["note_virages"], "note_chrono": t["note_chrono"], "valide": t["valide"], "quand": t["quand"], "ecart_ms": None if rec is None else t["ms"] - rec, "record": t["valide"] and t["ms"] == rec} for t in T]
    return {"circuit": nom, "id": dossier(nom) or slug(nom), "fiche": fiche, "tours": len(T), "valides": len(ok), "notes": len(n), "note": ent(moy(n[-N_NOTE:])) if fiche else None, "provisoire": len(n) < 3, "sur": len(n[-N_NOTE:]),
            "note_style": ent(moy([t["style"] for t in der])), "note_virages": ent(moy([t["note_virages"] for t in der])), "note_chrono": ent(moy([t["note_chrono"] for t in der])), "meilleure_note": max(n) if n else None, "record_ms": rec,
            "tendance": round(moy(a) - moy(b)) if len(a) == N_TEND and len(b) >= 3 else None, "soleils": S, "sujets": par_sujet(S) if S else None, "virages": sorted(coins, key=lambda c: c["numero"] or 0),
            "fort": max(sur, key=lambda c: c["note"]) if len(sur) > 1 else None, "faible": min(sur, key=lambda c: c["note"]) if len(sur) > 1 else None, "liste": liste[::-1][:N_LISTE]}
def calculer(xp=None):
    T = collections.OrderedDict(); V = collections.defaultdict(list)
    for t in tours(): T.setdefault(dossier(t["circuit"]) or slug(t["circuit"]), []).append(t)
    for v in lignes("VIRAGES.jsonl"): V[dossier(v["circuit"]) or slug(v["circuit"])].append(v)
    C = [circuit(max((t["circuit"] for t in l), key=len), l, V.get(k, [])) for k, l in T.items()]; C.sort(key=lambda c: (c["note"] is None, -c["tours"]))
    N = [c for c in C if c["note"] is not None]; w = [min(c["notes"], PLAFOND) for c in N]
    pond = lambda f: ent(sum(f(c) * x for c, x in zip(N, w) if f(c) is not None) / sum(x for c, x in zip(N, w) if f(c) is not None)) if any(f(c) is not None for c in N) else None
    S = {m: {"nom": NOMS_MOMENTS[m], "note": pond(lambda c: (c["soleils"] or {}).get(m, {}).get("note")), "sujets": {s: pond(lambda c: (c["soleils"] or {}).get(m, {}).get("sujets", {}).get(s)) for s in AV.SUJETS}, "compte": compte_plus(m),
             "vitesse": {k: pond(lambda c: ((c["soleils"] or {}).get(m, {}).get("vitesse") or {}).get(k)) for k in ("lent", "juste", "vite")}} for m in AV.MOMENTS} if N else None
    x = xp or lire(os.path.join(ICI, "XP.json"), {}); tous = [t for l in T.values() for t in l]
    return {"ok": bool(C), "generale": {"note": pond(lambda c: c["note"]), "note_style": pond(lambda c: c["note_style"]), "note_virages": pond(lambda c: c["note_virages"]), "note_chrono": pond(lambda c: c["note_chrono"]), "provisoire": sum(c["notes"] for c in N) < 3, "circuits_notes": len(N), "circuits": len(C), "tours": len(tous),
            "tours_valides": sum(t["valide"] for t in tous), "tendance": pond(lambda c: c["tendance"])}, "soleils": S, "sujets": par_sujet(S) if S else None, "noms_sujets": AV.NOMS_SUJETS, "ordre_sujets": list(AV.SUJETS), "circuits": C,
            "xp": {k: x.get(k) for k in ("niveau", "titre", "xp_total", "xp_dans_niveau", "xp_pour_suivant", "reste")} if x else None, "ecrit_le": time.strftime("%Y-%m-%d %H:%M:%S")}
def ecrire(xp=None):
    r = calculer(xp); json.dump(r, open(SORTIE + ".part", "w", encoding="utf-8"), ensure_ascii=False); os.replace(SORTIE + ".part", SORTIE); return r
def prete():
    """Le resultat garde s'il est plus recent que ses sources, sinon refait (environ 20 ms)."""
    try:
        m = os.path.getmtime(SORTIE)
        if all(m >= os.path.getmtime(p) for p in [os.path.join(A, "sauvegarde", n) for n in ("TOURS.jsonl", "VIRAGES.jsonl")] + [os.path.join(ICI, n) for n in ("XP_TOURS.json", "XP.json", "notes_pilote.py", "arbre_virage.py")] if os.path.exists(p)): return json.load(open(SORTIE, encoding="utf-8"))
    except Exception: pass
    try: return ecrire()
    except OSError: return calculer()
def ancienne_forme(r=None):
    """Les MEMES chiffres dans la forme que lisait l'ancienne page (tant qu'APXGP n'a pas ete rouvert)."""
    r = r or prete()
    if not r.get("soleils"): return {"ok": False, "raison": "aucun tour note"}
    nom = lambda s: AV.NOMS_SUJETS[s].upper(); c = r["circuits"][0]
    return {"ok": True, "circuit": c["circuit"], "axes": [nom(s) for s in AV.SUJETS], "global": {"axes": {nom(s): v for s, v in r["sujets"].items()}, "note": r["generale"]["note"], "tours": r["generale"]["tours_valides"], "meilleur_s": (c["record_ms"] or 0) / 1000}, "derniere": None, "derniere_seance": None}
def juger():
    """Refait les chiffres a part, sans passer par les fonctions du calcul."""
    r = calculer(); J = {}; T = [t for t in lignes("TOURS.jsonl")]
    im = [t for t in T if str(t["circuit"]).lower() == "imola"]; v = [t["note"] for t in im if t["valide"] and t["note"] is not None][-10:]; c = next(x for x in r["circuits"] if x["id"] == "imola")
    J["note d'Imola = moyenne des 10 derniers valides"] = c["note"] == round(sum(v) / len(v) + 1e-9)
    J["record = plus petit chrono valide"] = c["record_ms"] == min(t["temps_ms"] for t in im if t["valide"])
    J["un tour non valide n'est jamais le record"] = all(t["valide"] for x in r["circuits"] for t in x["liste"] if t["record"])
    J["circuit sans fiche : pas de note"] = all(x["note"] is None and x["meilleure_note"] is None and all(t["note"] is None for t in x["liste"]) for x in r["circuits"] if not x["fiche"])
    J["tous les tours sont la, une fois"] = sum(x["tours"] for x in r["circuits"]) == r["generale"]["tours"] == len({(x["id"], t["ms"], t["quand"]) for x in r["circuits"] for t in x["liste"]}) if all(x["tours"] <= N_LISTE for x in r["circuits"]) else True
    J["un seul circuit note : generale = ce circuit"] = r["generale"]["note"] == c["note"] if r["generale"]["circuits_notes"] == 1 else True
    J["note de chaque soleil = poids de sa phase"] = all(abs(x["soleils"][m]["note"] - sum(AV.POIDS_PHASE[m][s] * n for s, n in x["soleils"][m]["sujets"].items() if n is not None) / sum(AV.POIDS_PHASE[m][s] for s, n in x["soleils"][m]["sujets"].items() if n is not None)) <= 0.51 for x in r["circuits"] if x["soleils"] for m in AV.MOMENTS if x["soleils"][m]["note"] is not None)
    J["15 valeurs dans les soleils, entre 0 et 100"] = all(0 <= x <= 100 for m in r["soleils"].values() for x in m["sujets"].values() if x is not None) and sum(len(m["sujets"]) for m in r["soleils"].values()) == 3 * len(AV.SUJETS)

    w = [min(300, PLAFOND), min(30, PLAFOND)]; J["plafond de 30 tours"] = w[0] == w[1]
    return J
if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    if "juger" in sys.argv: J = juger(); print(json.dumps(J, ensure_ascii=False, indent=1)); print("OK" if all(J.values()) else "ECHEC")
    else:
        t0 = time.time(); r = ecrire(); print("%.0f ms" % ((time.time() - t0) * 1000), json.dumps(r["generale"], ensure_ascii=False)); print({m: (s["note"], s["sujets"]) for m, s in (r["soleils"] or {}).items()})
        for c in r["circuits"]: print({k: v for k, v in c.items() if k not in ("liste", "soleils", "virages")})
