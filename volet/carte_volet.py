# -*- coding: utf-8 -*-
'LA CARTE DU CIRCUIT DANS LE VOLET DE GAUCHE .'
import functools, json, math, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI)
for _d in (ICI, os.path.join(A, "coach"), os.path.join(A, "outils")): _d in sys.path or sys.path.insert(0, _d)
from PIL import Image, ImageDraw
import fiches_chargement as F
FOND, BLOC, RAIL, BLANC, GRIS, JAUNE, ROUGE, BLEU = (14, 16, 22), (27, 31, 42), (60, 67, 86), (255, 255, 255), (160, 172, 200), (255, 212, 0), (230, 30, 55), (96, 180, 255)
W1, W2, MARGE = 640, 700, 18
ETATS = {"vert": (46, 204, 113), "jaune": (255, 212, 0), "orange": (255, 150, 40), "rouge": (240, 50, 70), "gris": (110, 118, 140)}
def _js(p, d=None):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except Exception: return d
def s2(x, signe=False): return "—" if x is None else (("+" if signe and x >= 0 else "") + "%.2f" % x).replace(".", ",").replace("-", "−")
@functools.lru_cache(maxsize=None)
def _police(n, t):
    from PIL import ImageFont
    for p in (os.path.join(ICI, "polices", {"titre": "Unbounded-Black.ttf", "gras": "Saira-Bold.ttf", "demi": "Saira-SemiBold.ttf"}[n]), os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "segoeuib.ttf")):
        if os.path.exists(p): return ImageFont.truetype(p, max(6, t))
    return ImageFont.load_default()
def tient(d, t, n, taille, larg, u, mini=11):
    while taille > mini and d.textlength(t, font=_police(n, int(round(taille * u)))) > larg * u: taille -= 1
    f = _police(n, int(round(taille * u)))
    while t and d.textlength(t, font=f) > larg * u: t = t[:-2].rstrip() + "…" if len(t) > 3 else ""
    return t, f

def lire(c):
    """Tout ce que la carte montre pour ce circuit."""
    D = os.path.join(A, "circuits", c); K = F.cartes(c); T = (_js(os.path.join(D, "TOUR_MODELE_IA.json"), {}) or {}).get("trajectoire") or []; pas = 1 if len(T) < 2000 else 3
    P = [(p[0], p[1], p[2]) for p in T[::pas]]; L = {}
    for x in (_js(os.path.join(D, "LIGNES_IA.json"), {}) or {}).get("lignes") or []: L[x["id"]] = {"id": x["id"], "nom": x["nom"], "a": x["a"], "b": x["b"], "metres": x["metres"], "ia_s": x["ia_s"], "v_max_ia": x["v_max"], "passages": []}
    for v in F.lignes("NOTES_LIGNES.jsonl"):
        if v.get("ligne") in L and v.get("note") is not None and F.est_ici(v.get("circuit"), c): L[v["ligne"]]["passages"].append(v)
    tours = [t for t in F.lignes("TOURS.jsonl") if F.est_ici(t.get("circuit"), c)]; ok = [t for t in tours if t.get("valide") and t.get("temps_ms") and t.get("meteo") != "pluie"]
    for x in L.values():
        q = x["passages"][-20:]; x["note"] = max((v["note"] for v in q), default=None); x["ecart"] = _milieu([v["ecart_s"] for v in q[-6:]]); C = {}
        for v in q:
            for k in v.get("causes") or []: z = C.setdefault((k["code"], k.get("de")), {"dit": k["dit"], "rappel": k.get("rappel"), "fois": 0, "s": 0.0}); z["fois"] += 1; z["s"] += k["perdu_s"]
        x["causes"] = sorted(C.values(), key=lambda z: -z["s"])[:3]; x["sur"] = len(q)
    for k in K.values():
        P_ = [v for v in F.passages(c).get(k["nom"], []) if isinstance(v.get("temps"), dict)] if k["passages"] else []; k["ecart_"] = _milieu([v["temps"]["ecart"] for v in P_[-6:]])
    j = _js(os.path.join(D, "NOTE_CHRONO.json"), {}) or {}; b = min(ok, key=lambda t: t["temps_ms"]) if ok else None
    return {"c": c, "pts": P, "virages": K, "lignes": L, "meilleur": b and b["temps_ms"], "ia": j.get("tour_ia_s"), "note": max((t["note"] for t in ok if t.get("note") is not None), default=None), "tours": len(ok), "dernier": tours[-1] if tours else None, "voiture": _js(os.path.join(ICI, "checkup.json"))}
def _milieu(L): L = sorted(x for x in L if x is not None); return L[len(L) // 2] if L else None
def coute(R):
    """[(secondes perdues, clé, nom, quoi)] : ce qui handicape le plus, virages et lignes droites mélangés, au milieu de ses 6 derniers passages."""
    Q = []
    for n, k in R["virages"].items():
        if k.get("ecart_") and k["ecart_"] > .05: Q.append((k["ecart_"], "v:" + n, n, k["defauts"][0]["faute"] if k["defauts"] else ""))
    for i, x in R["lignes"].items():
        if x["ecart"] and x["ecart"] > .05: Q.append((x["ecart"], "l:%s" % i, x["nom"].replace("→", "à"), x["causes"][0]["dit"].rstrip(".") if x["causes"] else ""))
    return sorted(Q, key=lambda q: -q[0])

def dessiner(R, H, u):
    """(image de la colonne, zones [(clé, x0, y0, x1, y1)], points {clé: (x, y)})"""
    E = lambda v: int(round(v * u)); im = Image.new("RGB", (E(W1), H), FOND); d = ImageDraw.Draw(im); Z = []; pt = {}; M = MARGE; droit = W1 - M
    txt = lambda x, y, t, n, s, c, a="lm", larg=None: (lambda q: d.text((E(x), E(y)), q[0], font=q[1], fill=c, anchor=a))(tient(d, t, n, s, larg or W1 - 2 * M, u))
    noms = {}
    try: import panneau_menu as PM; noms = PM.noms_circuits()
    except Exception: pass
    txt(M, 40, (noms.get(R["c"]) or R["c"].replace("_", " ")).upper(), "titre", 30, BLANC, larg=W1 - 2 * M - (96 if R["note"] is not None else 0))
    if R["note"] is not None: d.rounded_rectangle([E(v) for v in (droit - 78, 16, droit, 64)], E(12), fill=F.couleur(R["note"])); txt(droit - 39, 40, str(R["note"]), "titre", 28, (10, 12, 18), "mm", 70)
    x = M
    for t, v, c in (("Ton meilleur", F.chrono(R["meilleur"]) or "à faire", BLANC), ("Tour de l'IA", F.chrono(R["ia"] * 1000) if R["ia"] else "—", BLEU), ("Écart", s2(R["meilleur"] / 1000 - R["ia"], True) + " s" if R["meilleur"] and R["ia"] else "—", (255, 120, 120))):
        w = (W1 - 2 * M - 16) / 3; d.rounded_rectangle([E(q) for q in (x, 76, x + w, 134)], E(10), fill=BLOC); txt(x + 12, 92, t, "demi", 15, GRIS, larg=w - 20); txt(x + 12, 117, v, "gras", 23, c, larg=w - 20); x += w + 8
    y0, y1 = 146, 640; P = R["pts"]
    if P:
        X, Y = [p[1] for p in P], [p[2] for p in P]; lx, ly = max(X) - min(X) or 1, max(Y) - min(Y) or 1; cx0, cx1, cy0, cy1 = M + 34, droit - 34, y0 + 30, y1 - 26; k = min((cx1 - cx0) / lx, (cy1 - cy0) / ly); ox, oy = (cx0 + cx1 - lx * k) / 2, (cy0 + cy1 - ly * k) / 2
        Q = [(p[0], (ox + (p[1] - min(X)) * k), (oy + (p[2] - min(Y)) * k)) for p in P]; n = len(Q); K = 2; gros = Image.new("RGB", (im.size[0] * K, E(y1) * K), FOND); g = ImageDraw.Draw(gros)
        def bande(a, b, l, c):
            i, j = int(a % 1.0 * n), int(b % 1.0 * n); S = [Q[(i + z) % n] for z in range((j - i) % n + 1)] if a != b else Q + Q[:1]; S = [(q[1] * u * K, q[2] * u * K) for q in S]; r = l * u * K / 2
            if len(S) > 1: g.line(S, fill=c, width=int(l * u * K), joint="curve")
            for q in S[::2] + S[-1:]: g.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=c)
        bande(0, 0, 20, RAIL); bande(0, 0, 13, (36, 41, 56))
        for i, l in R["lignes"].items(): bande(l["a"], l["b"], 10, tuple(int(v * .82) for v in F.couleur(l["note"])) if l["note"] is not None else (92, 100, 124))
        for nom, c in R["virages"].items(): bande(c["zone"][0], c["zone"][1], 13, F.couleur(c["note"]) if c["note"] is not None else (130, 140, 165))
        im.paste(gros.resize((im.size[0], E(y1)), Image.LANCZOS).crop((0, E(y0), im.size[0], E(y1))), (0, E(y0))); d = ImageDraw.Draw(im); place = lambda p: Q[int(p % 1.0 * n) % n]
        nv = len(R["virages"]); r = 19 if nv <= 12 else 15 if nv <= 18 else 12; pris = []; cx, cy = (cx0 + cx1) / 2, (cy0 + cy1) / 2
        def sortir(p, r_, loin):
            """À côté de la piste, du côté libre : ni sur le tracé, ni sur un autre rond."""
            _, x, y = place(p); a, b = place(p - .004), place(p + .004); tx, ty = b[1] - a[1], b[2] - a[2]; h = math.hypot(tx, ty) or 1; best = None
            for dist in (loin, loin + 8, loin + 18, loin + 30, loin + 44, loin + 60):
                for s in (1, -1):
                    for av in (0, .5, -.5, 1.1, -1.1):
                        qx, qy = x + (-ty / h * s + tx / h * av) * dist, y + (tx / h * s + ty / h * av) * dist
                        if not (M + r_ <= qx <= droit - r_ and y0 + r_ <= qy <= y1 - r_): continue
                        c = dist * .5 + 400 * sum(math.hypot(qx - a_, qy - b_) < r_ + c_ + 3 for a_, b_, c_ in pris) + 8 * sum(math.hypot(qx - q[1], qy - q[2]) < r_ + 7 for q in Q[::max(1, n // 300)]) - .01 * math.hypot(qx - cx, qy - cy)
                        if best is None or c < best[0]: best = (c, qx, qy)
            q = best or (999, x, y)
            if q[0] < 400 or r_ == r: pris.append((q[1], q[2], r_))
            return x, y, q[1], q[2], q[0] >= 400
        for nom, c in sorted(R["virages"].items(), key=lambda z: (z[1]["note"] is None, z[1]["note"] or 0)):
            x, y, qx, qy, _ = sortir(c["npos"], r, r + 15); co = F.couleur(c["note"]) if c["note"] is not None else (130, 140, 165); d.line([(E(x), E(y)), (E(qx), E(qy))], fill=co, width=max(2, E(2.5)))
            d.ellipse([E(v) for v in (qx - r - 2, qy - r - 2, qx + r + 2, qy + r + 2)], fill=FOND); d.ellipse([E(v) for v in (qx - r, qy - r, qx + r, qy + r)], fill=co); d.text((E(qx), E(qy)), "–" if c["note"] is None else str(round(c["note"])), font=_police("gras", E(r * 1.05)), fill=(10, 12, 18), anchor="mm"); pt["v:" + nom] = (qx, qy, r); Z.append(("v:" + nom, qx - r - 6, qy - r - 6, qx + r + 6, qy + r + 6))
        for i, l in R["lignes"].items():
            m = l["a"] + ((l["b"] - l["a"]) % 1.0) / 2; hh = 11 if nv <= 18 else 9; x, y, qx, qy, serre = sortir(m, (21 if nv <= 18 else 17), hh + 18)
            if serre: pt["l:%s" % i] = (x, y, 14); Z.append(("l:%s" % i, x - 14, y - 14, x + 14, y + 14)); continue
            _ = 0; co = F.couleur(l["note"]) if l["note"] is not None else (92, 100, 124); w = 21 if nv <= 18 else 17
            d.rounded_rectangle([E(v) for v in (qx - w, qy - hh, qx + w, qy + hh)], E(5), fill=FOND, outline=co, width=max(1, E(2))); d.text((E(qx), E(qy)), "–" if l["note"] is None else str(l["note"]), font=_police("gras", E(hh * 1.45)), fill=co if l["note"] is not None else GRIS, anchor="mm"); pt["l:%s" % i] = (qx, qy, w); Z.append(("l:%s" % i, qx - w - 5, qy - hh - 6, qx + w + 5, qy + hh + 6))
    txt(M, 654, "Ronds : virages.  Cadres : lignes droites.  Passe la souris dessus.", "demi", 16, GRIS)
    y = 676; d.rectangle([E(v) for v in (M, y, M + 6, y + 22)], fill=ROUGE); txt(M + 16, y + 11, "CE QUI TE COÛTE LE PLUS", "gras", 21, JAUNE); y += 32; C = coute(R)
    for s, cle, nom, quoi in C[:4]:
        d.rounded_rectangle([E(v) for v in (M, y, droit, y + 38)], E(8), fill=BLOC); txt(M + 12, y + 19, nom, "gras", 19, BLANC, larg=250); txt(M + 270, y + 19, quoi, "demi", 17, GRIS, larg=235); txt(droit - 12, y + 19, "%s s" % s2(s, True), "gras", 20, (255, 120, 120), "rm", 90); Z.append((cle + "|", M, y, droit, y + 38)); y += 43
    if not C: txt(M + 12, y + 16, "Fais quelques tours : ça se remplit tout seul.", "demi", 19, GRIS); y += 40
    y = 890; d.rectangle([E(v) for v in (M, y, M + 6, y + 22)], fill=ROUGE); txt(M + 16, y + 11, "TA VOITURE", "gras", 21, JAUNE); V = R["voiture"]; frais = V and time.time() - V.get("t", 0) < 3 * 3600
    if frais: txt(droit, y + 11, {"vert": "Tout va bien", "jaune": "À surveiller", "orange": "À réparer au prochain arrêt", "rouge": "Rentre au stand", "gris": ""}[V["etat"]], "gras", 19, ETATS[V["etat"]], "rm", 330)
    _voiture(im, V if frais else None, M, y + 30, droit - M, 146, u); Z.append(("voiture", M, y, droit, y + 178)); pt["voiture"] = None
    return im, Z, pt
def _voiture(im, V, x, y, w, h, u):
    """La voiture vue de dessus, couchée : chaque pièce dans sa couleur ; à droite, pneus, freins, moteur, essence."""
    d = ImageDraw.Draw(im); E = lambda v: int(round(v * u)); d.rounded_rectangle([E(v) for v in (x, y, x + w, y + h)], E(12), fill=BLOC); Q = {p["cle"]: p for p in (V or {}).get("pieces") or []}; co = lambda k: ETATS[Q[k]["etat"]] if k in Q else ETATS["gris"]
    cy = y + h / 2; x0 = x + 18; B = lambda a, b, c, e, k, r=4: d.rounded_rectangle([E(v) for v in (x0 + a, cy + b, x0 + c, cy + e)], E(r), fill=co(k))
    B(0, -40, 16, 40, "arriere"); B(16, -10, 60, 10, "arriere"); B(60, -26, 140, -12, "gauche"); B(60, 12, 140, 26, "droite"); d.rounded_rectangle([E(v) for v in (x0 + 60, cy - 10, x0 + 170, cy + 10)], E(8), fill=(74, 82, 104)); B(170, -6, 214, 6, "avant"); B(214, -42, 230, 42, "avant")
    for a, k, s, i in ((26, "susp_arg", -1, 2), (26, "susp_ard", 1, 3), (166, "susp_avg", -1, 0), (166, "susp_avd", 1, 1)):
        d.line([(E(x0 + a + 18), E(cy + s * 8)), (E(x0 + a + 18), E(cy + s * 44))], fill=co(k), width=max(3, E(5))); T = Q.get("pneus"); t = T and T.get("coins"); c = ETATS["gris"] if not t else BLEU if t[i] < 65 else ETATS["vert"] if t[i] < 108 else ETATS["orange"] if t[i] < 118 else ETATS["rouge"]
        b = cy + s * 53; d.rounded_rectangle([E(v) for v in (x0 + a, b - 11, x0 + a + 36, b + 11)], E(5), fill=c); t and d.text((E(x0 + a + 18), E(b)), "%d°" % t[i], font=_police("gras", E(15)), fill=(10, 12, 18), anchor="mm")
    X = x0 + 258; larg = x + w - X - 14
    if not Q:
        for i, l in enumerate(("Elle est contrôlée à la fin", "de chaque tour.")): d.text((E(X), E(cy - 12 + 24 * i)), l, font=_police("demi", E(18)), fill=GRIS, anchor="lm")
        return
    for i, k in enumerate(("pneus", "freins", "moteur", "essence")):
        p = Q[k]; yy = y + 22 + i * 34; d.ellipse([E(v) for v in (X, yy - 7, X + 14, yy + 7)], fill=ETATS[p["etat"]]); t, f = tient(d, p["nom"].split(" ", 1)[-1].replace("l'", "").capitalize(), "gras", 18, 80, u); d.text((E(X + 22), E(yy)), t, font=f, fill=BLANC, anchor="lm"); t, f = tient(d, p["valeur"], "demi", 16, larg - 106, u); d.text((E(X + 106), E(yy)), t, font=f, fill=GRIS, anchor="lm")

def agrandir(R, cle, u, H):
    """L'image de la carte de cet élément (largeur W2), ou None."""
    from bulle_choix import couper
    pol = lambda n, t: _police(n, int(round(t * u))); cle = cle.rstrip("|")
    if cle.startswith("v:") and cle[2:] in R["virages"]: return F.dessiner_carte(R["virages"][cle[2:]], u, pol, couper)
    if cle.startswith("l:"):
        x = next((v for i, v in R["lignes"].items() if "l:%s" % i == cle), None)
        if x: return _carte_ligne(x, u)
    if cle == "voiture": return _carte_voiture(R["voiture"], u)
    return None
def _cadre(u, h): E = lambda v: int(round(v * u)); im = Image.new("RGB", (E(660), E(h)), BLOC); return im, ImageDraw.Draw(im), E
def _texte(d, E, u, x, y, t, n, s, c, a="lm", larg=600): t, f = tient(d, t, n, s, larg, u); d.text((E(x), E(y)), t, font=f, fill=c, anchor=a)
def _carte_ligne(x, u):
    P = x["passages"]; C = x["causes"]; im, d, E = _cadre(u, 300 + 76 * max(1, len(C)) + (170 if P else 0)); T = lambda *a, **k: _texte(d, E, u, *a, **k); d.rectangle((0, 0, im.size[0], E(96)), fill=(33, 39, 55))
    T(24, 34, "LIGNE DROITE", "gras", 18, JAUNE); T(24, 64, x["nom"].replace("→", "à"), "titre", 25, BLANC, larg=470); T(24, 86, "%d mètres" % x["metres"], "demi", 15, GRIS)
    if x["note"] is not None: d.rounded_rectangle([E(v) for v in (560, 18, 640, 78)], E(14), fill=F.couleur(x["note"])); T(600, 48, str(x["note"]), "titre", 34, (10, 12, 18), "mm", 74)
    b = min(P, key=lambda v: v["toi_s"]) if P else None; y = 112
    for i, (t, v, c) in enumerate((("Ton meilleur", s2(b["toi_s"]) + " s" if b else "—", BLANC), ("L'IA", s2(x["ia_s"]) + " s", BLEU), ("D'habitude", s2(x["ecart"], True) + " s" if x["ecart"] is not None else "—", (255, 120, 120)), ("Vitesse au bout", "%d / %d" % (max(v["v_max"] for v in P), x["v_max_ia"]) if P else "%d" % x["v_max_ia"], BLANC))):
        a = 24 + i * 154; d.rounded_rectangle([E(v) for v in (a, y, a + 146, y + 62)], E(10), fill=(38, 44, 60)); T(a + 12, y + 18, t, "demi", 15, GRIS, larg=126); T(a + 12, y + 43, v, "gras", 22, c, larg=126)
    y = 196; d.rectangle([E(v) for v in (24, y, 30, y + 22)], fill=ROUGE); T(40, y + 11, "À TRAVAILLER ICI", "gras", 21, JAUNE); y += 34
    for z in C:
        d.rounded_rectangle([E(v) for v in (24, y, 636, y + 68)], E(10), fill=(38, 44, 60)); d.rectangle([E(v) for v in (24, y, 30, y + 68)], fill=(255, 92, 92)); T(44, y + 21, z["dit"].rstrip("."), "gras", 20, BLANC, larg=430); T(44, y + 48, z["rappel"] or "Soigne la sortie du virage d'avant.", "demi", 17, GRIS, larg=430)
        T(622, y + 21, "%d fois sur %d" % (z["fois"], x["sur"]), "gras", 17, (255, 150, 110), "rm", 150); T(622, y + 48, "%s s" % s2(z["s"] / max(1, z["fois"])), "demi", 17, BLANC, "rm", 150); y += 76
    if not C: T(44, y + 20, "Rien à corriger ici." if P else "Pas encore de passage : roule, ça se remplit.", "demi", 19, GRIS); y += 60
    if P:
        y += 8; d.rectangle([E(v) for v in (24, y, 30, y + 22)], fill=ROUGE); T(40, y + 11, "TES DERNIERS PASSAGES", "gras", 21, JAUNE); y += 34; N = [v["note"] for v in P[-14:]]
        for i, v in enumerate(N): a = 28 + i * 43; h = 14 + v * .72; d.rounded_rectangle([E(q) for q in (a, y + 92 - h, a + 34, y + 92)], E(5), fill=F.couleur(v)); T(a + 17, y + 106, str(v), "gras", 15, GRIS, "mm", 40)
    return im
def _carte_voiture(V, u):
    if not V: im, d, E = _cadre(u, 120); _texte(d, E, u, 24, 60, "Le contrôle se fait à la fin de chaque tour.", "demi", 22, BLANC); return im
    P = V["pieces"]; im, d, E = _cadre(u, 116 + 54 * len(P) + 40); T = lambda *a, **k: _texte(d, E, u, *a, **k); d.rectangle((0, 0, im.size[0], E(96)), fill=(33, 39, 55)); T(24, 34, "CONTRÔLE DE LA VOITURE", "gras", 18, JAUNE); T(24, 66, {"vert": "Tout va bien", "jaune": "À surveiller", "orange": "À réparer au prochain arrêt", "rouge": "Rentre au stand", "gris": "—"}[V["etat"]], "titre", 26, ETATS[V["etat"]]); y = 108
    for p in P:
        d.rounded_rectangle([E(v) for v in (24, y, 636, y + 48)], E(9), fill=(38, 44, 60)); d.ellipse([E(v) for v in (38, y + 15, 56, y + 33)], fill=ETATS[p["etat"]]); T(70, y + 24, p["nom"].capitalize(), "gras", 18, BLANC, larg=230); T(622, y + 24, p["dit"] or p["valeur"], "demi", 16, GRIS if p["etat"] in ("vert", "gris") else BLANC, "rm", 320); y += 54
    T(24, y + 16, "Le jeu ne donne pas l'usure des pneus : on compte les tours et les glissades.", "demi", 15, GRIS); return im
def styles(u, H, onglet="tout", ouvert=False, vif=None):
    """Le choix du style des trois panneaux : (image, zones en pixels). Quatre onglets (les trois ensemble, ou un seul), huit images."""
    import styles_panneaux as ST
    E = lambda v: int(round(v * u)); L = 684; im = Image.new("RGB", (E(L), min(H - E(40), E(1034))), BLOC); d = ImageDraw.Draw(im); Z = []; T = lambda *a, **k: _texte(d, E, u, *a, **k); ST.relire(); T(20, 30, "LE STYLE DE TES PANNEAUX", "gras", 24, JAUNE); d.rounded_rectangle((E(L - 212), E(12), E(L - 62), E(48)), E(8), fill=(232, 30, 58) if ouvert else (44, 50, 68)); T(L - 146, 30, "TAILLE", "gras", 19, BLANC, a="mm"); a_, b_ = (36, 25) if ouvert else (25, 36); d.polygon((E(L - 100), E(a_), E(L - 80), E(a_), E(L - 90), E(b_)), fill=BLANC); Z.append(("taille", E(L - 212), E(12), E(L - 62), E(48)))
    d.rounded_rectangle((E(L - 52), E(12), E(L - 14), E(48)), E(8), fill=(44, 50, 68)); T(L - 33, 30, "✕" if False else "X", "gras", 20, BLANC, a="mm"); Z.append(("fermer", E(L - 52), E(12), E(L - 14), E(48))); w = (L - 40 - 24) / 4
    for i, (k, t) in enumerate((("tout", "LES TROIS"), ("gauche", "À GAUCHE"), ("centre", "AU CENTRE"), ("droite", "À DROITE"))): x = 20 + i * (w + 8); on = k == onglet; d.rounded_rectangle((E(x), E(56), E(x + w), E(94)), E(8), fill=(232, 30, 58) if on else (44, 50, 68)); T(x + w / 2, 75, t, "gras", 17, BLANC, a="mm"); Z.append(("o:" + k, E(x), E(56), E(x + w), E(94)))
    w = (L - 40 - 12) / 2; h = 196; y0 = 106
    if ouvert:
        for i, p in enumerate(ST.PLACES):
            y = 122 + 48 * i; a, b = ST.BORNES[p]; v = (vif or {}).get(p, ST.taille(p)); x0, x1 = 170, L - 110; x = x0 + (x1 - x0) * (v - a) / (b - a); xn = x0 + (x1 - x0) * (1 - a) / (b - a)
            T(20, y, {"gauche": "À GAUCHE", "centre": "AU CENTRE", "droite": "À DROITE"}[p], "gras", 19, BLANC); d.rounded_rectangle((E(x0), E(y - 5), E(x1), E(y + 5)), E(5), fill=(70, 77, 95)); d.rounded_rectangle((E(x0), E(y - 5), E(x), E(y + 5)), E(5), fill=JAUNE); d.rectangle((E(xn - 1.5), E(y - 13), E(xn + 1.5), E(y + 13)), fill=GRIS); d.ellipse((E(x - 14), E(y - 14), E(x + 14), E(y + 14)), fill=BLANC); T(L - 20, y, "%d %%" % round(v * 100), "gras", 22, BLANC, a="rm"); Z.append(("t:" + p, E(x0), E(y - 22), E(x1), E(y + 22)))
        T(20, 256, "Tire un rond : le panneau suit. Le petit trait gris, c'est la taille normale.", "demi", 15, GRIS); d.rounded_rectangle((E(L - 146), E(242), E(L - 14), E(270)), E(8), fill=(44, 50, 68)); T(L - 80, 256, "REMETTRE", "gras", 15, BLANC, a="mm"); Z.append(("normal", E(L - 146), E(242), E(L - 14), E(270))); y0 = 286; h = 151
    for i, k in enumerate(ST.ORDRE):
        x = 20 + (i % 2) * (w + 12); y = y0 + (i // 2) * (h + 34); act = all(ST.choix.get(p, "classique") == k for p in (ST.PLACES if onglet == "tout" else (onglet,)))
        d.rounded_rectangle((E(x - 4), E(y - 4), E(x + w + 4), E(y + h + 28)), E(8), fill=JAUNE if act else (44, 50, 68))
        try: g = Image.open(os.path.join(ST.ICI, "styles_apercus", k + ".png")).convert("RGB"); z = min(E(w) / g.width, E(h) / g.height); g = g.resize((int(g.width * z), int(g.height * z)), Image.LANCZOS); d.rectangle((E(x), E(y), E(x + w), E(y + h)), fill=(58, 72, 52)); im.paste(g, (E(x + w / 2) - g.width // 2, E(y + h / 2) - g.height // 2))
        except Exception: d.rectangle((E(x), E(y), E(x + w), E(y + h)), fill=(30, 34, 46))
        T(x + w / 2, y + h + 13, ST.S[k]["nom"].upper() + ("  (choisi)" if act else ""), "gras", 17, (10, 12, 18) if act else BLANC, a="mm"); Z.append(("s:" + k, E(x - 4), E(y - 4), E(x + w + 4), E(y + h + 28)))
    return im, Z
def zone(Z, x, y, u):
    """L'élément sous la souris (pixels de la colonne), ou None."""
    x, y = x / u, y / u; return next((k for k, a, b, c, e in Z if a <= x <= c and b <= y <= e), None)
if __name__ == "__main__":
    c, sortie = sys.argv[1:3]; t = time.time(); R = lire(c); t1 = time.time(); u = 1.0 if "--1080" in sys.argv else 2.0; H = int(1080 * u); im, Z, _ = dessiner(R, H, u); t2 = time.time(); cle = next((a for a in sys.argv[3:] if not a.startswith("--")), None) or (coute(R) or [(0, "voiture")])[0][1]; g = agrandir(R, cle, u, H); t3 = time.time()
    f = Image.new("RGB", (im.size[0] + int(W2 * u), H), (70, 90, 60)); f.paste(im, (0, 0)); g and f.paste(g, (im.size[0] + int(20 * u), int(20 * u))); f.save(sortie); print("lire %.2f s, dessiner %.2f s, agrandir %.2f s" % (t1 - t, t2 - t1, t3 - t2), [(round(s, 2), k) for s, k, _, _ in coute(R)][:6])
