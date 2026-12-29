# -*- coding: utf-8 -*-
'LA RELANCE, VUE DE PRÈS .'
import json, os, re, sys
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI) if ICI not in sys.path else None
FOND, TIENT, TIENT_S, COUPURE_S = .90, .75, 1.0, .22
AVANT_M, LOIN_M = 20.0, 320.0
MARGE_M = 10.0
COUTE_S = .08
GLISSE, CONTRE, VITE_S = .12, .12, 1.5
CONSEIL = "Volant droit d'abord, gaz ensuite."
def _m(e, f, L): return ((e["npos"] - f["corde"]["npos"] + .5) % 1.0 - .5) * L
def passage(buf, f, L, avant=AVANT_M + 5):
    """Ses mesures depuis « avant » mètres avant la corde, d'un seul tenant : sans le début du tour quand le virage est le dernier avant la ligne."""
    i = len(buf); p = None
    while i > 0:
        m = _m(buf[i - 1], f, L)
        if p is not None and m > p + 5 or p is None and m < -avant: break
        if m < -avant: break
        p = m; i -= 1
    return buf[i:]
def fond(W, fin=LOIN_M, suivant=None):
    """W : [(m depuis la corde, secondes, gaz, frein)]. (où il est à fond et y reste, est-ce fini ?) ; (None, m où il refreine) s'il n'y arrive pas avant de freiner ; (None, None) : on ne sait pas encore."""
    deb = None; bas = None; frein = 0
    for m, t, g, b in W:
        if m < -AVANT_M: continue
        if m > fin: return None, fin
        frein = frein + 1 if b > .15 and m > 15 else 0
        if deb is not None:
            if g >= TIENT: bas = None
            elif bas is None: bas = t
            if bas is not None and t - bas > COUPURE_S: deb = bas = None
            elif t - deb[1] >= TIENT_S: return deb[0], None
        if deb is None and g >= FOND: deb = (m, t); bas = None
        if frein >= 3 and m > 40: return (deb[0], None) if deb is not None and t - deb[1] > .3 else (None, m)
    return None, None
def fabriquer(circuit):
    """{virage: {"m": à fond, "tol": tolérance, "tours"}} ; un virage où l'IA n'est pas à fond à au moins deux tours sur trois avant le suivant n'est pas jugé."""
    import tours_ia as TI, boite as BO; I, L, TT = TI.tours(circuit); out = {}; F = I["virages"]
    for i, f in enumerate(F):
        sv = F[(i + 1) % len(F)]; fin = min(LOIN_M, ((sv["corde"]["npos"] - f["corde"]["npos"]) % 1.0) * L - 20) if len(F) > 1 else LOIN_M; X = []
        for q in TT:
            for dt in (.045, .05, .055):
                W = sorted((_m({"npos": p}, f, L), t, g, b) for t, p, v, g, b, *_ in TI.passage(q["T"], L, 1, dt=dt) if -AVANT_M - 5 <= _m({"npos": p}, f, L) <= fin); W = [(m, j * dt, g, b) for j, (m, t, g, b) in enumerate(W)]; X.append(fond(W, fin)[0])
        v = sorted(x for x in X if x is not None)
        if len(v) * 3 < len(X) * 2: continue
        md = v[len(v) // 2]; out[f["nom"]] = {"m": round(md), "tol": round(max(abs(x - md) for x in v if x >= md) + MARGE_M) + 1, "fin": round(fin), "tours": len(TT)}
        buf = sorted(({"npos": p, "v": v_, "gaz": g_, "m": _m({"npos": p}, f, L)} for t, p, v_, g_, *_ in TI.passage(TT[0]["T"], L, 1, dt=.05)), key=lambda e: e["m"]); G_ = [e for e in buf if md + 5 < e["m"] <= LOIN_M]; bout = next((G_[i]["m"] for i in range(len(G_) - 5) if all(e["gaz"] < TIENT for e in G_[i:i + 6])), LOIN_M); out[f["nom"]]["bout"] = round(bout); out[f["nom"]]["perte_ia"] = round(max(0.0, perte([e for e in buf if e["m"] >= -25], f, L, max(md, -5), (BO.lire(os.path.join(TI.RAC, "circuits", circuit)).get(f["nom"]) or {}).get("pousse"), bout=bout)), 2)
    for f in F:
        n = f["nom"]; s = (f["sortie"]["npos"] - f["corde"]["npos"]) * L; T = TT[0]["T"]; k = len(T["frein"]); val = lambda c, x: T[c][int(round((f["corde"]["npos"] + x / L) * k)) % k]; vol = [val("volant_deg", x) for x in range(-60, 61, 5)]; mx = max(map(abs, vol)) or 1
        fr = 0
        for q in TT:
            j = lambda c, x: q["T"][c][int(round((f["corde"]["npos"] + x / L) * len(q["T"][c]))) % len(q["T"][c])]; X = range(-45, int(max(5, s)) + 1, 5); ga = next((x for x in X if j("gaz", x) > .2 and j("frein", x) < .1), None); fr += ga is not None and any(j("frein", x) > .15 for x in X if x > ga)
        out.setdefault(n, {}).update(chicane=bool(max(vol) > .35 * mx and min(vol) < -.35 * mx), freine=bool(fr * 2 > len(TT)))
    return out
_c = {}
def lire(dossier):
    if dossier not in _c:
        try: _c[dossier] = json.load(open(os.path.join(dossier, "PLEIN_GAZ_IA.json"), encoding="utf-8"))
        except Exception: _c[dossier] = {}
    return _c[dossier]
def perte(buf, f, L, m0, pousse, suite_s=0.0, bout=LOIN_M):
    """Secondes perdues à n'être pas à fond depuis m0 mètres après la corde : sa vitesse à lui, contre la même voiture pied au plancher (ce que l'IA gagne par mètre à chaque vitesse). suite_s : ce qui reste de ligne droite. bout : là où l'IA relève le pied, on ne compte plus (le virage d'après commence)."""
    P = {int(k): v for k, v in (pousse or {}).items()}
    if not P: return 0.0
    W = [(_m(e, f, L), e["v"]) for e in passage(buf, f, L) if m0 - 3 <= _m(e, f, L) <= bout]; s = 0.0; fin = None
    if len(W) < 2: return 0.0
    v = W[0][1]
    for (a, va), (b, vb) in zip(W, W[1:]):
        if b <= a: continue
        if vb < va - 4 and b > m0 + 40: break
        v += P.get(int(v // 10), P[min(P, key=lambda k: abs(k - v // 10))]) * (b - a); v = max(v, vb); s += (b - a) * 3.6 * (1 / max(vb, 30) - 1 / max(v, 30)); fin = (vb, v)
    else: s += (1 - fin[0] / max(fin[1], 30)) * min(suite_s, 2.5) if fin and bout >= LOIN_M else 0
    return s
def glisse(buf, f, L, depuis=-10.0):
    """Où l'arrière est parti après la corde (m), ou None : patinage sous les gaz, puis volant qui passe vite de l'autre côté."""
    buf = passage(buf, f, L, 80)
    for i, e in enumerate(buf):
        m = _m(e, f, L)
        if not depuis <= m <= 200 or e["pat"] < GLISSE or max(x["gaz"] for x in buf[max(0, i - 6):i + 1]) < .15: continue
        S = [x for x in buf[i:i + 60] if x["t"] - e["t"] <= VITE_S]; av = [x["volant"] for x in buf[max(0, i - 20):i + 1]]; s = 1 if sum(av) > 0 else -1
        if sum(x["pat"] >= GLISSE for x in S if x["t"] - e["t"] <= .5) < 3 or e["volant"] * s < -.05: continue
        if max(x * s for x in av[-14:]) >= CONTRE / 2 and min(x["volant"] * s for x in S) <= -CONTRE: return round(m)
    return None
def _poids(a):
    """Refait les notes après une correction : les mêmes règles qu'arbre_virage.py."""
    import arbre_virage as AV; A = a["arbre"]
    for s in AV.SUJETS:
        w = getattr(AV, "POIDS_SUJET", {}).get(s, {}); q = [(w.get(mo, 1), A[mo][s]["note"]) for mo in AV.MOMENTS if (A[mo].get(s) or {}).get("note") is not None]
        if q: a["sujets"][s] = round(sum(p * n for p, n in q) / sum(p for p, _ in q))
    a["phases"] = {mo: AV.note_moment(A, mo) for mo in AV.MOMENTS}; v = [n for n in a["phases"].values() if n is not None]; a["note"] = round(sum(v) / len(v)) if v else a["note"]; a["couleur"] = AV.couleur(a["note"])
def corriger(a, buf, f, L, dossier, pousse=None, suite_s=0.0):
    """Appelée par coach_arbre._noter après l'arbre et la note des gaz. Ajoute la vraie cause de la relance, retire les faux reproches des chicanes."""
    K = lire(dossier).get(f["nom"]) or {}; A = a["arbre"]; change = False; D = a["defauts"]; S = A["sortie"]
    def oublier(mo, s, note):
        A[mo][s].update(note=note, code=None, couleur="vert"); D[:] = [d for d in D if not (d["moment"] == mo and d["sujet"] == s)]
    if K.get("freine") and S["freinage"].get("code") == "frein_sortie": oublier("sortie", "freinage", 100); change = True
    if K.get("chicane") and A["corde"]["trajectoire"].get("code") in ("corde_tot", "corde_tard"): oublier("corde", "trajectoire", 85); change = True
    g = glisse(buf, f, L); a["glisse_m"] = g
    if g is not None:
        S["proprete"] = {"note": 15, "couleur": "rouge", "code": "patinage", "valeur": round(100 * max(e["pat"] for e in passage(buf, f, L, 10) if _m(e, f, L) <= 200)), "unite": "pct"}; v = S["vitesse"]; v["code"] = None if v.get("code") in ("gaz_absent", "gaz_tard", "sortie_lente") else v.get("code")
        D[:] = [{"moment": "sortie", "sujet": "proprete", **S["proprete"], "rang": 0}] + [d for d in D if d["moment"] != "sortie"]; change = True
        if a.get("gaz"): a["gaz"]["sortie"] = {"note": 30, "code": "patinage", "valeur": S["proprete"]["valeur"], "unite": "pct"}; a["sujets"]["gaz"] = round(sum(x["note"] for x in a["gaz"].values()) / 3)
    elif K.get("m") is not None:
        W = [(_m(e, f, L), e["t"], e["gaz"], e["frein"]) for e in passage(buf, f, L) if _m(e, f, L) <= K["fin"] + 15]; ou, stop = fond(W, K["fin"]); ici = W[-1][0] if W else 0
        lui = ou if ou is not None else min(stop if stop is not None else ici, K["fin"]); r = lui - K["m"]
        if r > K["tol"]:
            p = max(0.0, perte(buf, f, L, max(K["m"], -5), pousse, suite_s, K.get("bout", LOIN_M)) - (K.get("perte_ia") or 0)); a["plein"] = {"retard_m": round(r), "perdu_s": round(p, 2), "fini": ou is not None or stop is not None}; v = S["vitesse"]
            pat = max((e["pat"] for e in passage(buf, f, L, 10) if _m(e, f, L) <= lui), default=0)
            if p >= COUTE_S and v.get("note") is not None and v.get("code") in (None, "sortie_lente") and pat < 2 * GLISSE:
                v.update(code="plein_tard", valeur=round(r), unite="m"); D[:] = [d for d in D if not (d["moment"] == "sortie" and d["sujet"] == "vitesse")]
                ec = ((a.get("chrono") or {}).get("ecart") or 0.0); q = {"moment": "sortie", "sujet": "vitesse", **v, "note": min(v["note"], 79), "perdu_s": round(p, 2)}
                if p >= ec / 2: q["rang"] = 1
                D.append(q)
    if change: _poids(a)
    D.sort(key=lambda d: (d["code"] == "arrivee_lente", d.get("rang", d["note"])))
def a_dire(nom, perdu, dernier, dits, ordre):
    """Le dire ici ? Les trois virages les plus chers de son dernier tour, jamais deux virages de suite (sauf si celui-ci coûte plus). dits : [(rang du virage dans la séance, perdu)] ; ordre : le compteur de virages."""
    autres = sorted((x["perdu_s"] for n, m in (dernier or {}).items() if n != nom and isinstance(m, dict) for x in m.get("defauts", []) if x.get("code") == "plein_tard" and x.get("perdu_s")), reverse=True)
    if len(autres) >= 3 and perdu < autres[2]: return False
    return not dits or ordre - dits[-1][0] >= 2 or perdu > dits[-1][1]
def le_plus_cher(nom, dernier):
    """Avant le virage, on ne rappelle « à fond trop tard » que là où ça coûte le plus."""
    X = {n: max((x.get("perdu_s") or 0 for x in m.get("defauts", []) if x.get("code") == "plein_tard"), default=0) for n, m in (dernier or {}).items() if isinstance(m, dict)}; return bool(X) and X.get(nom, 0) > 0 and X[nom] >= max(X.values())
def sans_rappel(nom, m, dernier):
    """La mémoire de ce virage, sans « à fond trop tard » si ce n'est pas là que ça coûte le plus."""
    return m if not m or le_plus_cher(nom, dernier) else dict(m, defauts=[d for d in m.get("defauts", []) if d.get("code") != "plein_tard"])
def parler(c, i, a, libre, phrase):
    """c : le coach. La phrase d'après virage en mode normal : après une glisse, le conseil et rien d'autre ; sinon la phrase habituelle, « à fond trop tard » compris quand c'est son tour."""
    ordre = c.tour * len(c.fiches) + i; dits = c.__dict__.setdefault("_pleins", []); nom = a["nom"]
    from parlotte import duree_rafale
    if a.get("glisse_m") is not None and __import__("cases").permis("patinage") and duree_rafale(CONSEIL) <= libre: c.__dict__["_glisse_dite"] = ordre; c.__dict__.setdefault("_muets", {})[nom] = 0; return CONSEIL
    q = next((d for d in a["defauts"] if d["code"] == "plein_tard"), None)
    if q and not a_dire(nom, q["perdu_s"], c.p.dernier, dits, ordre): q["tu"] = True
    x = phrase()
    if x and "Sortie, ça patine." in x:
        y = x.replace("Sortie, ça patine.", CONSEIL); x = y if duree_rafale(y) <= libre else x
    if q and x and re.search(r"(?<!avant\. )Sortie, à fond trop tard", x): dits.append((ordre, q["perdu_s"]))
    return x
def arret(c, vitesse, t, modes):
    """À chaque mesure : il vient presque de s'arrêter. Si l'arrière était parti juste avant, le virage est corrigé et le conseil est dit, une fois."""
    if vitesse > 80: c.__dict__["_arrete"] = False
    if vitesse >= 40 or t < c.parle or c.__dict__.get("_arrete", True) or not c.buf: return []
    c.__dict__["_arrete"] = True; n = c.buf[-1]["npos"]; i = min(range(len(c.fiches)), key=lambda i: (n - c.fiches[i]["corde"]["npos"]) % 1.0); f = c.fiches[i]; B = [e for e in c.buf if t - e["t"] < 10]
    g = glisse(B, f, c.L)
    if g is None or max(e["v"] for e in B) < 70: return []
    a = c.derniers.get(f["nom"]); ordre = c.tour * len(c.fiches) + i; dit = c.__dict__.get("_glisse_dite") == ordre
    if a and c.provisoire.get(f["nom"]) == c.tour and a.get("glisse_m") is None: corriger(a, B, f, c.L, c.dossier)
    c.__dict__["_glisse_dite"] = ordre; j = "%s : l'arrière est parti %d m après la corde" % (f["nom"], g)
    if dit or c.mode() not in modes: return [(None, None, j + " | déjà dit" if dit else j)]
    c.quoi[CONSEIL] = ("apres", f["nom"]); c.parle = max(t, c.parle) + .35 + 2.2; return [("trajectoires", CONSEIL, j)]
if __name__ == "__main__":
    import tours_ia as TI
    for c in sys.argv[1:] or sorted(os.listdir(os.path.join(TI.RAC, "circuits"))):
        if not all(os.path.exists(os.path.join(TI.RAC, "circuits", c, x)) for x in ("TOUR_IA100.json", "IDEAL_VIRAGES.json")): continue
        r = fabriquer(c); g = os.path.join(TI.RAC, "circuits", c, "PLEIN_GAZ_IA.json"); json.dump(r, open(g + ".part", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(g + ".part", g); print(c, {k: (v.get("m"), v.get("tol"), "chicane" * v["chicane"], "freine" * v["freine"]) for k, v in r.items()})
