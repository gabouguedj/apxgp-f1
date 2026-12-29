# -*- coding: utf-8 -*-
'CE QUI DÉFILE PENDANT LE CHARGEMENT .'
import json, os, random, re, sys, time
A = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def lire(p, d=None):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d
_memo = {}
def lignes(n):
    'Un fichier de sauvegarde, ligne par ligne ;'
    try:
        f = os.path.join(A, "sauvegarde", n); s = os.stat(f); cle = (f, s.st_mtime_ns, s.st_size)
        if cle in _memo: return _memo[cle]
        with open(f, "rb") as o:
            o.seek(max(0, s.st_size - LU_MAX)); L = o.read().decode("utf-8", "replace").splitlines()[1 if s.st_size > LU_MAX else 0:]
    except Exception: return []
    out = []
    for l in L:
        try: x = json.loads(l)
        except Exception: continue
        if isinstance(x, dict): out.append(x)
    _memo[cle] = out; return out
LU_MAX = 6000000
def note_passage(v):
    """LA NOTE D'UN PASSAGE (une ligne de VIRAGES.jsonl), ou None. SEUL endroit où elle est lue : à remplacer ici quand elle sera fixée par le chrono."""
    n = v.get("note"); return n if isinstance(n, (int, float)) and not isinstance(n, bool) else None
def chrono(ms): return ("%d:%06.3f" % (ms // 60000, ms % 60000 / 1000)).replace(".", ",") if ms else None
def virg(x, n=1): return ("%.*f" % (n, x)).replace(".", ",")
RANG = {1: "première", 2: "deuxième", 3: "troisième", 4: "quatrième", 5: "cinquième", 6: "sixième", 7: "septième", 8: "huitième"}
ASTUCES = [
 ("LE DRS", "Le DRS ne s'ouvre que dans ses zones, sur piste sèche. En course, il faut être à moins d'une seconde de la voiture de devant."),
 ("LA RÉPARTITION DE FREINAGE", "Vers l'avant pour un gros freinage en ligne droite, vers l'arrière pour un virage lent. Change-la volant droit, jamais en freinant."),
 ("LE BON ORDRE EN SORTIE", "Volant droit, plein gaz, puis le dépassement, puis le DRS. Les réglages viennent après."),
 ("LES SOLEILS", "Un soleil par moment du virage : entrée, corde, sortie. Plus ses rayons sont longs et verts, plus tu es près de l'IA."),
 ("PARLER À MARCO", "Commence toujours par son nom : « Marco, bilan », « Marco, prochain virage », « Marco, silence »."),
 ("FREINER FORT, PUIS RELÂCHER", "Appuie fort dès le début, puis relâche doucement jusqu'à la corde. C'est ce relâchement qui fait tourner la voiture."),
 ("LA SORTIE D'ABORD", "Une bonne sortie se paie sur toute la ligne droite. Mieux vaut entrer un peu moins vite et accélérer plus tôt."),
 ("ENREGISTRER TA COURSE", "Le bouton sous le rétroviseur filme la piste avec le son. Tu retrouves tes vidéos dans « Mes vidéos »."),
 ("LA BATTERIE", "Elle se recharge surtout au freinage. Une fois par tour, garde le dépassement pour la plus longue ligne droite.")]
def entiere(f):
    """Cette fiche de virage a-t-elle ses chiffres ? Un trou dans une fiche ne doit pas faire perdre les autres."""
    try: return all(nombre(x) is not None for x in (f["corde"]["npos"], f["corde"]["vitesse_kmh"], f["sortie"]["vitesse_kmh"])) and bool(f["nom"])
    except Exception: return False
_ici = {}
def est_ici(nom, c):
    """Ce nom de circuit, écrit par le jeu, est-il celui du dossier c ?"""
    if nom not in _ici:
        try:
            p = os.path.join(A, "outils"); sys.path.insert(0, p) if p not in sys.path else None
            from dossier_circuit import dossier; _ici[nom] = dossier(nom) or str(nom).lower()
        except Exception: _ici[nom] = str(nom).lower().replace(" ", "_")
    return _ici[nom] == c
def fiches(c, nom, virage=None, n_astuces=3, alea=None):
    R = alea or random.Random(); I = lire(os.path.join(A, "circuits", c, "IDEAL_VIRAGES.json"), {}) or {}; K = (lire(os.path.join(A, "circuits", c, "CONSEILS_VIRAGES.json"), {}) or {}).get("virages", {}); out = []; net = lambda x: x.replace(" [C]", "")
    ici = lambda n: est_ici(n, c)
    V = [v for v in lignes("VIRAGES.jsonl") if ici(v.get("circuit", ""))]; T = [t["temps_ms"] for t in lignes("TOURS.jsonl") if ici(t.get("circuit", "")) and t.get("valide") and t.get("complet", True) and t.get("temps_ms")]; F = {net(f["nom"]): f for f in I.get("virages", []) if entiere(f)}
    if I.get("longueur_m"):
        st = [("Longueur", virg(I["longueur_m"] / 1000) + " km"), ("Virages suivis", str(len(F)))]
        if I.get("tour_ia_ms"): st.append(("Tour de l'IA", chrono(I["tour_ia_ms"])))
        st.append(("Ton meilleur", chrono(min(T)) if T else "à faire"))
        out.append({"sur": "LE CIRCUIT", "titre": nom, "corps": "Tu as %d tour%s valide%s ici." % (len(T), "s" * (len(T) > 1), "s" * (len(T) > 1)) if T else "Première fois ici. Le tour est très long : roule tranquille, Marco annonce les virages." if I["longueur_m"] > 10000 else "Première fois ici. Prends deux tours pour voir où ça tourne.", "stats": st, "npos": None})
    def page(n, sur, corps=None):
        f = F[n]; st = [("L'IA à la corde", "%d km/h" % round(f["corde"]["vitesse_kmh"])), ("L'IA en sortie", "%d km/h" % round(f["sortie"]["vitesse_kmh"]))]; L = [note_passage(v) for v in V if net(v["virage"]) == n and note_passage(v) is not None][-5:]
        if L: st.append(("Ta note", "%d" % round(sum(L) / len(L))))
        co = (K.get(n) or {}).get("conseils") or []; return {"sur": sur, "titre": n, "corps": corps or (co[0] if co else ""), "stats": st, "npos": f["corde"]["npos"]}
    E = {}
    for v in V:
        e = (v.get("chrono") or {}).get("ecart")
        if e is not None: E.setdefault(net(v["virage"]), []).append(e)
    E = {n: sum(l[-5:]) / len(l[-5:]) for n, l in E.items() if n in F}; deja = set()
    if virage and net(virage) in F: deja.add(net(virage)); out.append(page(net(virage), "TON VIRAGE DU JOUR"))
    if E:
        n = max(E, key=E.get)
        if E[n] >= .1 and n not in deja: co = (K.get(n) or {}).get("conseils") or [""]; deja.add(n); out.append(page(n, "LÀ OÙ TU PERDS LE PLUS", ("Tu y laisses %s seconde%s sur l'IA. " % (virg(E[n]), "s" * (E[n] >= 2)) + co[0]).strip()))
    r = [n for n in F if n not in deja and (K.get(n) or {}).get("conseils")]; R.shuffle(r); r = sorted(r[:2], key=lambda n: F[n]["corde"]["npos"]); W = [page(n, "UN VIRAGE À CONNAÎTRE") for n in r]
    X = [{"sur": "LE SAVAIS-TU ?", "titre": t, "corps": x, "stats": [], "npos": None} for t, x in R.sample(ASTUCES, min(n_astuces, len(ASTUCES)))]
    while W or X: out += [W.pop(0)] if W else []; out += [X.pop(0)] if X else []
    return out
BLANC, GRIS, ROUGE, JAUNE = (255, 255, 255), (176, 186, 208), (200, 16, 46), (255, 212, 0); CASE = (26, 30, 42)
def dessiner_fiche(im, f, u, pol, couper):
    """Peint une page sur im (la zone du fond, déjà découpée). u = échelle ; pol(nom, taille) ; couper(d, texte, police, largeur)."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(im); E = lambda v: int(round(v * u)); P = lambda *a: [v * u for v in a]; L = im.size[0] / u
    d.rectangle(P(0, 8, 7, 40), fill=ROUGE); d.text((E(24), E(24)), f["sur"], font=pol("gras", 28), fill=JAUNE, anchor="lm"); t = 54
    while t > 26 and d.textlength(f["titre"].upper(), font=pol("titre", t)) > E(L - 10): t -= 2
    d.text((E(0), E(92)), f["titre"].upper(), font=pol("titre", t), fill=BLANC, anchor="lm"); y = 140
    if f["corps"]:
        for k in range(34, 23, -1):
            po = pol("demi", k); lg = couper(d, f["corps"], po, E(L - 10))
            if len(lg) * k * 1.34 <= (165 if f["stats"] else 280): break
        for x in lg: d.text((0, E(y + k * .67)), x, font=po, fill=(226, 231, 242), anchor="lm"); y += k * 1.34
        y += 18
    if f["stats"]:
        n = len(f["stats"]); g = 16; w = min(300, (L - g * (n - 1)) / n)
        for i, (a, b) in enumerate(f["stats"]):
            x = i * (w + g); d.rounded_rectangle(P(x, y, x + w, y + 104), radius=E(12), fill=CASE); k = 38
            while k > 20 and d.textlength(b, font=pol("gras", k)) > E(w - 30): k -= 1
            d.text((E(x + 18), E(y + 32)), a, font=pol("demi", 24), fill=GRIS, anchor="lm"); d.text((E(x + 18), E(y + 72)), b, font=pol("gras", k), fill=BLANC, anchor="lm")
    return im

DERNIERS = 20
SOUS = 80
ACCIDENT_S = 4.0
OU = {"entree": "à l'entrée", "corde": "à la corde", "sortie": "en sortie"}
VERT, PALE, ORANGE, ROUGE_VIF, NEUTRE = (46, 204, 113), (178, 224, 92), (255, 160, 40), (255, 92, 92), (120, 130, 155)
def couleur(n): return NEUTRE if n is None else VERT if n >= 85 else PALE if n >= 70 else ORANGE if n >= 50 else ROUGE_VIF
def sans_c(x): return str(x).replace(" [C]", "").strip()
def nombre(x): return x if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) < 1e6 else None
def _voisins():
    for d in ("coach", "volet", "outils"):
        p = os.path.join(A, d); sys.path.insert(0, p) if p not in sys.path else None
def dossier_reperes(c):
    """(dossier des repères, sous la pluie ?). Sous la pluie, on freine plus tôt : les repères du sec seraient faux."""
    sec = os.path.join(A, "circuits", c)
    try: _voisins(); import meteo; m = bool(meteo.pluie()); d = meteo.dossier(c, m); return d, m and os.path.normpath(d) != os.path.normpath(sec)
    except Exception: return sec, False
def rapports(f, L):
    """[entrée, corde, sortie] : les mêmes que la bulle en jeu (a_l_ecran.reperes). « Entrée » = le rapport au moment où l'on commence à tourner."""
    try: _voisins(); import a_l_ecran; r = a_l_ecran.reperes(f, L); out = [r["rapport_entree"], r["rapport_corde"], r["rapport_sortie"]]
    except Exception: p = f.get("ia_pedales") or {}; out = [None, f.get("rapport_corde") or p.get("rapport_corde"), f.get("rapport_sortie") or p.get("rapport_sortie")]
    return [int(x) if nombre(x) and 1 <= x <= 8 else None for x in out]
def passages(c, mouille=False):
    """{virage : ses passages, du plus vieux au plus récent}. Le sec et la pluie ne se mélangent pas. « _coupe » : il a coupé la piste (vu par chronos_virages.py)."""
    seance = lambda x: str(x.get("seance", "")).split("#")[0]; eau = {seance(t) for t in lignes("TOURS.jsonl") if t.get("meteo") == "pluie"}; S = {}; out = {}
    for v in lignes("VIRAGES.jsonl"):
        if v.get("virage") and est_ici(v.get("circuit", ""), c) and (seance(v) in eau) == mouille: v = dict(v, _coupe=False); S.setdefault(seance(v), []).append(v); out.setdefault(sans_c(v["virage"]), []).append(v)
    G = (lire(os.path.join(A, "sauvegarde", "CHRONOS_VIRAGES.json"), {}) or {}).get("seances") or {}
    for s, l in S.items():
        try:
            l = [v for v in l if (v.get("chrono") or {}).get("s")]; g = G.get(s + " " + c) or {}
            if len(g.get("p", [])) == len(l):
                for v, p in zip(l, g["p"]): v["_coupe"] = bool(p[1])
        except Exception: continue
    return out
def _secondes(v, k):
    if k == "ecart" and isinstance(v.get("temps"), dict): return nombre(v["temps"].get("ecart"))
    x = v.get("chrono"); return nombre(x.get(k)) if isinstance(x, dict) else None
def meilleur(P):
    """Son passage le plus rapide sans avoir coupé la piste, ou None."""
    return min((v for v in P if _secondes(v, "s") and not v["_coupe"]), key=lambda v: _secondes(v, "s"), default=None)
def _geste(code, d, f, L):
    """(la faute, le geste à faire) avec les mots de Marco (coach\\parlotte.py) et les chiffres exacts de la fiche : les mêmes que ceux écrits en gros sur la carte."""
    _voisins(); import parlotte as P
    b = P.B[code]; faute = b["k"][0].format(ou=OU.get(d.get("moment"), "")).rstrip(" ."); x = d.get("valeur")
    m = {"m": int(round(((f["corde"]["npos"] - f["entree"]["npos_freinage"]) % 1.0) * L)) if L else None, "vc": int(round(f["corde"]["vitesse_kmh"])), "ou": OU.get(d.get("moment")), "rang": P.RANG.get(x) if d.get("unite") == "rapport" else None}
    for t in ({"arrivee_lente": ["arrive plus vite : soigne la sortie du virage d'avant"]}.get(code, []) + b["a"] + b["o"]):
        if all(m.get(z) is not None for z in re.findall(r"{(\w+)}", t)): t = t.format(**m).rstrip("."); return faute, t[:1].upper() + t[1:]
    return faute, ""
def defauts(P, f, L):
    """Ses 3 défauts les plus fréquents ici : [{faute, geste, fois, sur, s}]. s = son écart moyen avec l'IA les fois où il fait cette faute (mesuré, sans les sorties de piste) ; ce n'est pas une part calculée."""
    P = [v for v in P if note_passage(v) is not None][-DERNIERS:]; X = {}; fam = {k: n for n, l in ((lire(os.path.join(A, "coach", "CONSEILS_FAUTES.json"), {}) or {}).get("familles") or {}).items() for k in l}
    for v in P:
        vus = set()
        for d in v.get("reproches") or []:
            try: k = fam.get(d["code"], d["code"]); n = nombre(d.get("note"))
            except Exception: continue
            if n is None or n >= SOUS or k in vus: continue
            vus.add(k); x = X.setdefault(k, {"c": {}, "fois": 0, "s": [], "perdu": 0}); x["fois"] += 1; x["perdu"] += 100 - n; x["c"].setdefault(d["code"], []).append(d); e = _secondes(v, "ecart")
            if e is not None and e < ACCIDENT_S: x["s"].append(e)
    out = []
    for x in sorted(X.values(), key=lambda x: (-x["fois"], -x["perdu"])):
        if x["fois"] < 2 and len(P) > 2: continue
        l = max(x["c"].values(), key=len)
        try: faute, geste = _geste(l[-1]["code"], l[-1], f, L)
        except Exception: continue
        out.append({"faute": faute, "geste": geste, "fois": x["fois"], "sur": len(P), "s": max(0.0, sum(x["s"]) / len(x["s"])) if x["s"] else None})
        if len(out) == 3: break
    return out
def tendance(N):
    """« en progrès », « stable » ou « en baisse » : ses 3 dernières notes contre les 3 d'avant ; None sous 6 notes."""
    if len(N) < 6: return None
    e = sum(N[-3:]) / 3 - sum(N[-6:-3]) / 3; return "en progrès" if e >= 3 else "en baisse" if e <= -3 else "stable"
def cartes(c):
    """{virage : sa carte}, dans l'ordre du tour. Tout est lu ici, une fois. Un virage dont la fiche est abîmée est sauté."""
    D, mouille = dossier_reperes(c); I = lire(os.path.join(D, "IDEAL_VIRAGES.json"), {}) or {}; L = nombre(I.get("longueur_m")) or 0; out = {}
    C_, T, K = (lire(os.path.join(D, n + ".json"), {}) or {} for n in ("COURBES_IA", "CHRONO_VIRAGES_IA", "CONSEILS_VIRAGES")); T, K = T.get("virages") or {}, K.get("virages") or {}; P = passages(c, mouille); M = lire(fichier_perso(c, mouille), {}) or {}
    for f in I.get("virages") or []:
        try:
            n = sans_c(f["nom"]); e, co, so = f["entree"], f["corde"], f["sortie"]; p = P.get(n, []); N = [note_passage(v) for v in p if note_passage(v) is not None]; b = meilleur(p); ia = nombre((T.get(f["nom"]) or {}).get("s")) or next((x for x in (_secondes(v, "ia") for v in reversed(p)) if x), None)
            cv = C_.get(f["nom"]) or {}; k = {"nom": n, "npos": float(co["npos"]), "numeros": f.get("numeros") or [f.get("numero")], "sens": f.get("sens"), "genre": sans_c(f.get("type") or ""), "mouille": mouille, "passages": len(p), "notes": N[-12:], "note": max(N) if N else None, "derniere": N[-1] if N else None, "tendance": tendance(N)}
            k["zone"] = [float(e["npos_freinage"]), float(so["npos"])]; k["frein_m"] = int(round(((co["npos"] - e["npos_freinage"]) % 1.0) * L)) if L else None; k["fort"] = bool(e.get("fort", True)); k["pedale"] = nombre(e.get("pedale_ia"))
            k["rapports"] = rapports(f, L); k["vitesses"] = [None if nombre(x) is None else int(round(x)) for x in (e.get("vitesse_arrivee_kmh"), co.get("vitesse_kmh"), so.get("vitesse_kmh"))]
            k["chrono"], k["ia"] = _secondes(b, "s") if b else None, ia; k["ecart"] = k["chrono"] - ia if k["chrono"] and ia else None
            tb = [v["temps"] for v in p if isinstance(v.get("temps"), dict) and not v["_coupe"] and nombre(v["temps"].get("toi")) and nombre(v["temps"].get("ia"))]
            if tb: x = min(tb, key=lambda q: q["toi"] - q["ia"]); k["chrono"], k["ia"], k["ecart"] = x["toi"], x["ia"], x["toi"] - x["ia"]
            k["defauts"] = defauts(p, f, L); k["conseil"] = next(iter((K.get(f["nom"]) or {}).get("conseils") or []), ""); v = [nombre(x) for x in cv.get("v") or []]; k["courbe"] = v if len(v) > 5 and None not in v else []; k["marques"] = {a: float(x) for a, x in (cv.get("marques") or {}).items() if nombre(x) is not None}
            k["cible"] = cible(p); poser_perso(k, M.get(n)); out[n] = k
        except Exception: continue
    return out
def pertes(k):
    """[avant le frein, du frein à la corde, de la corde à la sortie] : secondes perdues sur l'IA, comptées sur les deux courbes (5 m par point). None s'il manque un morceau."""
    m = [k["marques"].get(a) for a in ("frein", "corde", "sortie")]; V, T = k["courbe"], k["toi"]; out = []
    if None in m or not T: return None
    for a, b in zip([0] + m, m):
        i = range(int(round(a)), min(int(round(b)), len(V) - 1)); out.append(None if not len(i) or any(not T[z] or T[z] < 5 or V[z] < 5 for z in i) else sum(18 / T[z] - 18 / V[z] for z in i))
    return out if any(x is not None for x in out) else None
CANDIDATS = 4
def deux_freins(k):
    """L'IA freine, réaccélère d'au moins 10 km/h, puis refreine avant la corde : les mètres de la carte sont ceux du PREMIER freinage."""
    a, b = k["marques"].get("frein"), k["marques"].get("corde"); V = k["courbe"][int(a):int(b) + 1] if a is not None and b is not None else []; bas = 1e9; haut = 0
    for v in V:
        if v < bas and not haut: bas = v
        elif v > bas + 10: haut = max(haut, v)
        if haut and v < haut - 10: return True
    return False
def cible(P):
    """Les passages où chercher sa courbe : [[séance, chrono]], du plus rapide au moins rapide."""
    return [[str(v.get("seance", "")).split("#")[0], _secondes(v, "s")] for v in sorted((v for v in P if _secondes(v, "s") and not v["_coupe"]), key=lambda v: _secondes(v, "s"))[:CANDIDATS]]
def poser_perso(k, m):
    """Ajoute sa courbe à la carte, seulement si c'est bien celle de son meilleur passage d'aujourd'hui."""
    ok = isinstance(m, dict) and k["cible"] and m.get("cible") == k["cible"] and len(m.get("v") or []) == len(k["courbe"]) > 0; k["toi"] = m["v"] if ok else None; k["toi_v"] = (m.get("vitesses") if ok else None) or [None] * 3; k["toi_r"] = (m.get("rapports") if ok else None) or [None] * 3; k["toi_frein"] = m.get("frein_m") if ok else None
    try: k["pertes"] = pertes(k)
    except Exception: k["pertes"] = None
    return bool(ok)

def fichier_perso(c, mouille=False): return os.path.join(A, "volet", "courbes_perso", c + ("_pluie" if mouille else "") + ".json")
def courbes_perso(c, arret=lambda: False, doux=True):
    """Prépare les courbes qui manquent pour ce circuit et rend {virage : mesures}. Lent (des Mo à lire) : jamais avant l'ouverture de l'écran. doux = laisse respirer l'écran ; arret() vrai = on s'arrête là."""
    D, mouille = dossier_reperes(c); I = lire(os.path.join(D, "IDEAL_VIRAGES.json"), {}) or {}; L = I.get("longueur_m") or 0; F = {sans_c(f["nom"]): f for f in I.get("virages") or []}; M = lire(fichier_perso(c, mouille), {}) or {}; S = {}; bons = {}; neuf = False
    for n, p in passages(c, mouille).items():
        q = cible(p)
        if q and n in F and L and (M.get(n) or {}).get("cible") != q:
            bons[n] = (q, [])
            for s, x in q: S.setdefault(s, []).append((n, x))
    for s, l in sorted(S.items(), reverse=True):
        if arret(): return M
        T = _seance(os.path.join(A, "seances", s + ".csv"), arret, doux)
        for n, x in l:
            try: m = _passage(T, F[n], L, x)
            except Exception: m = None
            if m: bons[n][1].append(m)
    if arret(): return M
    for n, (q, l) in bons.items(): M[n] = {"cible": q, **min(l, key=lambda m: m["duree"], default={})}; neuf = True
    if neuf:
        try: f = fichier_perso(c, mouille); os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(M, open(f + ".part", "w", encoding="utf-8"), ensure_ascii=False); os.replace(f + ".part", f)
        except OSError: pass
    return M
def _seance(f, arret, doux):
    """[(secondes, position, km/h, frein, rapport)] d'un enregistrement."""
    out = []
    try:
        with open(f, encoding="utf-8", errors="replace") as o:
            E = o.readline().strip().split(","); i = [E.index(x) for x in ("t_s", "npos", "vitesse_kmh", "frein", "rapport")]; j = max(i) + 1
            for k, l in enumerate(o):
                if doux and k % 800 == 0:
                    if arret(): return []
                    time.sleep(.004)
                z = l.split(",", j)
                try: out.append((float(z[i[0]]), float(z[i[1]]), float(z[i[2]]), float(z[i[3]]), int(float(z[i[4]]))))
                except (ValueError, IndexError): continue
    except (OSError, ValueError): return []
    return out
def _passage(T, f, L, chrono):
    """Le passage dont le chrono est celui-là (à 0,03 s près), mesuré tous les 5 m aux mêmes endroits que l'IA (coach\\courbes.py)."""
    _voisins(); import courbes as CO, chrono_virage as CV
    a, N = CO.fenetre(f, L); q = CO.marques(f, L); b0, b1 = (((z - a + .5) % 1.0 - .5) * L for z in CV.bornes(f, L)); fin = N * CO.PAS + 10; run = []; bon = None
    def juge(run):
        """run : [(mètres depuis le début de la fenêtre, secondes, km/h, frein, rapport)]"""
        def quand(m):
            for x, y in zip(run, run[1:]):
                if x[0] <= m < y[0]: return x[1] + (y[1] - x[1]) * (m - x[0]) / (y[0] - x[0])
        t0, t1 = quand(b0), quand(b1); return t0 is not None and t1 is not None and abs(t1 - t0 - chrono) <= .03
    for t, n, v, fr, g in T:
        m = ((n - a + .5) % 1.0 - .5) * L
        if not -40 <= m <= fin or run and (t - run[-1][1] > 1 or m < run[-1][0] - 5):
            if len(run) > 10 and juge(run): bon = run; break
            run = []
        if -40 <= m <= fin and (not run or m > run[-1][0]): run.append((m, t, v, fr, g))
    if bon is None and len(run) > 10 and juge(run): bon = run
    if not bon: return None
    def a_(m, k):
        for x, y in zip(bon, bon[1:]):
            if x[0] <= m < y[0]: return x[k] + (y[k] - x[k]) * (m - x[0]) / (y[0] - x[0]) if k < 3 else x[k]
        return None
    def rapport(m): return next((x[4] - 1 for x in bon if x[0] >= m and x[4] >= 2), None)
    V = [a_(i * CO.PAS, 2) for i in range(N)]; rd = lambda x: None if x is None else int(round(x)); fr = next((x[0] for x in bon if x[3] > .1 and 0 <= x[0] < q["corde"] * CO.PAS), None); g = [rapport(q[z] * CO.PAS) for z in ("tourne", "corde", "sortie")]; t0, t1 = a_(q["frein"] * CO.PAS - 50, 1), a_(q["sortie"] * CO.PAS, 1)
    if t0 is None or t1 is None: return None
    return {"v": [None if x is None else round(x, 1) for x in V], "vitesses": [rd(a_(q[z] * CO.PAS, 2)) for z in ("frein", "corde", "sortie")], "rapports": g, "duree": round(t1 - t0, 3), "chrono": chrono, "frein_m": None if fr is None else rd(q["corde"] * CO.PAS - fr)}

JAUNE_, PANNEAU, TUILE, DOUX, TEXTE, BLEU = (255, 212, 0), (20, 24, 35), (33, 39, 55), (150, 162, 188), (226, 231, 242), (122, 196, 255)
LARGEUR, HAUT_MAXI = 660, 850
def _sens(d, x, y, r, sens, u, c):
    """Une flèche qui tourne du bon côté."""
    g = -1 if sens == "gauche" else 1; e = max(2, int(4.6 * u))
    P = [(x * u - g * r * .7 * u, (y + r * .9) * u), (x * u - g * r * .7 * u, (y + r * .1) * u), (x * u - g * r * .45 * u, (y - r * .35) * u), (x * u + g * r * .1 * u, (y - r * .45) * u)]
    d.line(P, fill=c, width=e, joint="curve"); a, b = P[-1]; h = r * .55 * u; d.polygon([(a, b - h), (a + g * h * 1.25, b), (a, b + h)], fill=c)
def dessiner_carte(k, u, pol, couper):
    """L'image de la carte d'un virage. u = échelle (1 à 1080 lignes, 2 en 4K) ; pol(nom, taille) ; couper(d, texte, police, largeur)."""
    from PIL import Image, ImageDraw
    essai = ImageDraw.Draw(Image.new("RGB", (8, 8))); H = _peindre(essai, k, u, (pol, couper, None))
    if H > HAUT_MAXI and k["passages"]: k = dict(k, conseil=""); H = _peindre(essai, k, u, (pol, couper, None))
    im = Image.new("RGB", (int(round(LARGEUR * u)), int(round(H * u))), PANNEAU); _peindre(ImageDraw.Draw(im), k, u, (pol, couper, im)); return im
def _peindre(d, k, u, o):
    """Peint la carte, ou la mesure seulement (image absente) : une seule recette, donc jamais un texte hors du cadre. Rend la hauteur."""
    pol, couper, im = o; E = lambda v: int(round(v * u)); B = lambda *a: [v * u for v in a]; W = LARGEUR; M = 24; vrai = im is not None
    def ecrire(x, y, t, nom, taille, c, a="lm", maxi=None, mini=16):
        """Un texte ; s'il est trop long, il rapetisse, puis il est raccourci proprement. Rend sa largeur."""
        t = str(t); f = pol(nom, taille)
        while maxi and taille > mini and d.textlength(t, font=f) > maxi * u: taille -= 1; f = pol(nom, taille)
        while maxi and len(t) > 2 and d.textlength(t, font=f) > maxi * u: t = t.rstrip("… ")[:-1].rstrip() + "…"
        if vrai: d.text((E(x), E(y)), t, font=f, fill=c, anchor=a)
        return d.textlength(t, font=f) / u
    boite = lambda x0, y0, x1, y1, c, r=10, **z: vrai and d.rounded_rectangle(B(x0, y0, x1, y1), radius=E(r), fill=c, **z)
    def titre(y, t, droite=None): boite(M, y - 11, M + 6, y + 11, ROUGE, 1); l = ecrire(M + 16, y, t, "gras", 23, JAUNE_); droite and ecrire(W - M, y, droite, "demi", 19, DOUX, "rm", W - 2 * M - l - 40)
    s2 = lambda x: virg(x, 2) + " s"; c = couleur(k["note"])

    boite(0, 0, W, 92, (28, 33, 48), 0); boite(M, 16, M + 60, 76, c, 14); vrai and _sens(d, M + 30, 46, 20, k["sens"], u, (10, 12, 18)); x = M + 76; droite = W - M
    if k["note"] is not None:
        boite(W - M - 74, 16, W - M, 76, c, 14); ecrire(W - M - 37, 47, "%d" % round(k["note"]), "gras", 42, (10, 12, 18), "mm", 66); droite = W - M - 88
        ecrire(droite, 33, "Ta meilleure note", "demi", 19, DOUX, "rm"); ecrire(droite, 60, "La dernière : %d" % round(k["derniere"]), "demi", 21, TEXTE, "rm"); droite -= 172
    N = [n for n in k["numeros"] if n]; num = "" if not N else "n° %s" % N[0] if len(N) == 1 else "n° %s %s %s" % (N[0], "et" if len(N) == 2 else "à", N[-1]); sous = k["genre"] or ("à " + k["sens"] if k["sens"] else "")
    sous = sous if re.fullmatch(r"(?i)virages? .*", k["nom"]) else " · ".join(z for z in (num, sous) if z)
    L = couper(d, sous, pol("demi", 18), (droite - x) * u); L = [L[0], " ".join(L[1:])] if len(L) > 1 else L
    long = d.textlength(k["nom"].upper(), font=pol("titre", 18)) > (droite - x) * u; ecrire(x, 34 if len(L) < 2 else 28, k["nom"].upper(), "gras" if long else "titre", 30, BLANC, maxi=droite - x)
    for i, t in enumerate(L): ecrire(x, 64 if len(L) < 2 else 55 + 20 * i, t, "demi", 20 if len(L) < 2 else 18, DOUX, maxi=droite - x)
    y = 92

    y += 14
    if k["passages"]:
        T = [("Ton chrono", s2(k["chrono"]) if k["chrono"] else "—", BLANC), ("L'IA", s2(k["ia"]) if k["ia"] else "—", BLANC)]; e = k["ecart"]
        T.append(("Écart", "—" if e is None else ("+" if e > .004 else "−" if e < -.004 else "") + s2(abs(e)), BLANC if e is None else VERT if e <= .1 else PALE if e <= .3 else ORANGE if e <= .8 else ROUGE_VIF)); w = 128
        for i, (a, b, z) in enumerate(T): x = M + i * (w + 8); boite(x, y, x + w, y + 66, TUILE); ecrire(x + 13, y + 19, a, "demi", 19, DOUX); ecrire(x + 13, y + 46, b, "gras", 27, z, maxi=w - 20)
        x = M + 3 * (w + 8); boite(x, y, W - M, y + 66, TUILE); n = k["notes"]; ecrire(x + 13, y + 19, "Tes %d dernières notes" % len(n) if len(n) > 1 else "Ta note", "demi", 19, DOUX, maxi=W - M - x - 20); len(n) == 1 and ecrire(x + 32, y + 47, "un seul passage", "demi", 21, TEXTE)
        lt = ecrire(W - M - 12, y + 49, {"en progrès": "en progrès", "stable": "stable", "en baisse": "en baisse"}[k["tendance"]], "demi", 19, {"en progrès": VERT, "stable": DOUX, "en baisse": ORANGE}[k["tendance"]], "rm") + 10 if k["tendance"] else 0; g = min(11.0, (W - M - x - 26 - lt) / max(1, len(n)))
        for i, v in enumerate(n): h = 4 + 24 * max(0, min(1, (v - 30) / 70)); boite(x + 13 + i * g, y + 60 - h, x + 13 + i * g + max(1, g - 3), y + 60, couleur(v), 1)
        y += 66
    else:
        boite(M, y, W - M, y + 54, TUILE); ecrire(M + 16, y + 27, "Pas encore roulé ici sous la pluie. Voilà ce qu'il faut faire." if k["mouille"] else "Tu n'es pas encore passé ici. Voilà ce qu'il faut faire.", "demi", 23, TEXTE, maxi=W - 2 * M - 32 - (110 if k["ia"] else 0))
        if k["ia"]: ecrire(W - M - 14, y + 27, "IA : " + s2(k["ia"]), "gras", 21, DOUX, "rm")
        y += 54

    y += 25; titre(y, "CE QU'IL FAUT FAIRE", "sous la pluie" if k["mouille"] else None); y += 21; m = k["frein_m"]; p = k["pedale"]
    t = None if m is None else ("Premier coup de frein à %d mètres de la corde" if deux_freins(k) else "Freine à %d mètres de la corde") % m if k["fort"] else "Lève à peine le pied, %d mètres avant la corde" % m if p is not None and p < .1 else "Petit coup de frein à %d mètres de la corde" % m
    if t: boite(M, y, W - M, y + 48, JAUNE_, 10); l = ecrire(M + 16, y + 25, t, "gras", 29, (10, 12, 18), maxi=W - 2 * M - 32 - (126 if k["toi_frein"] else 0)); k["toi_frein"] and ecrire(W - M - 14, y + 25, "toi : %d m" % k["toi_frein"], "gras", 22, (92, 74, 0), "rm"); y += 58
    w = (W - 2 * M - 20) / 3; Z = any(k["toi_v"]); h = 118 if not Z else 144
    for i, (a, b) in enumerate((("ENTRÉE", "arrive à"), ("CORDE", "passe à"), ("SORTIE", "sors à"))):
        x = M + i * (w + 10); boite(x, y, x + w, y + h, TUILE); g, v = k["rapports"][i], k["vitesses"][i]; r_ = k["toi_r"][i]; ecrire(x + 14, y + (18 if r_ else 22), a, "gras", 21, JAUNE_); ecrire(x + 14, y + (40 if r_ else 48), "rapport", "demi", 19, DOUX); r_ and ecrire(x + 14, y + 61, "toi : %d" % r_, "gras", 19, BLEU); ecrire(x + w - 16, y + 41, g if g else "—", "titre", 50, BLANC, "rm")
        vrai and d.line(B(x + 14, y + 74, x + w - 14, y + 74), fill=(56, 64, 86), width=max(1, E(1.5))); ecrire(x + 14, y + 97, b, "demi", 19, DOUX); ecrire(x + w - 14, y + 96, "%d km/h" % v if v is not None else "—", "gras", 27, BLANC, "rm", w - 100)
        if Z and k["toi_v"][i] is not None: ecrire(x + 14, y + 125, "toi", "gras", 19, BLEU); ecrire(x + w - 14, y + 125, "%d km/h" % k["toi_v"][i], "gras", 22, BLEU, "rm")
    y += h

    if k["passages"]:
        y += 25; D = k["defauts"]; titre(y, "TES DÉFAUTS ICI" if len(D) != 1 else "TON DÉFAUT ICI", "ton retard sur l'IA, ces fois-là" if any(q["s"] is not None for q in D) else None); y += 19
        for q in D:
            z = ROUGE_VIF if q["fois"] >= .7 * q["sur"] and q["sur"] > 2 else ORANGE if q["fois"] >= .4 * q["sur"] else PALE; boite(M, y, W - M, y + 60, TUILE); boite(M, y, M + 6, y + 60, z, 2)
            l = ecrire(W - M - 14, y + 19, "%d fois sur %d" % (q["fois"], q["sur"]) if q["sur"] > 1 else "à ton seul passage", "gras", 21, z, "rm"); q["s"] is not None and ecrire(W - M - 14, y + 43, s2(q["s"]), "demi", 20, TEXTE, "rm"); ecrire(M + 20, y + 19, q["faute"], "gras", 23, BLANC, maxi=W - 2 * M - 50 - l); ecrire(M + 20, y + 43, q["geste"], "demi", 20, TEXTE, maxi=W - 2 * M - 114); y += 66
        if D: y -= 6
        else: boite(M, y, W - M, y + 44, TUILE); ecrire(M + 16, y + 22, "Aucun défaut qui revient. Continue comme ça.", "demi", 22, VERT, maxi=W - 2 * M - 32); y += 44
    if k["conseil"] and len(k["defauts"]) < 3:
        f = pol("demi", 22); L = couper(d, "Marco : " + k["conseil"], f, (W - 2 * M - 32) * u); y += 10; h = 14 + 28 * len(L); boite(M, y, W - M, y + h, (250, 244, 228), 10)
        for i, t in enumerate(L): ecrire(M + 16, y + 21 + 28 * i, t, "demi", 22, (10, 12, 18), maxi=W - 2 * M - 30)
        y += h

    if k["courbe"]:
        y += 24; titre(y, "VITESSE ET TEMPS PERDU" if k["pertes"] else "LA VITESSE"); xl = W - M
        if k["toi"]: xl -= ecrire(xl, y, "toi, au mieux", "gras", 20, BLEU, "rm") + 8; boite(xl - 22, y - 2, xl, y + 2, BLEU, 0); xl -= 36
        xl -= ecrire(xl, y, "l'IA", "gras", 20, JAUNE_, "rm") + 8; boite(xl - 22, y - 2, xl, y + 2, JAUNE_, 0); y += 17; h = 112 if not k["pertes"] else 130; boite(M, y, W - M, y + h, TUILE); vrai and _courbes(im, k, M, y, W - 2 * M, h, u, pol); y += h
    return y + 16
def _courbes(im, k, x, y, w, h, u, pol):
    """Les deux lignes, dessinées en double puis réduites : elles sont lisses. Trois repères : frein, corde, sortie."""
    from PIL import Image, ImageDraw
    V, T, n = k["courbe"], k["toi"] or [], len(k["courbe"]); vus = V + [t for t in T if t is not None]; lo, hi = min(vus), max(vus); hi = max(hi, lo + 20); X = lambda i: 14 + i * (w - 28) / (n - 1); Y = lambda v: 14 + (hi - v) * (hc - 46) / (hi - lo); hc = h - (18 if k["pertes"] else 0); d = ImageDraw.Draw(im); K = 2
    for a, t in (("frein", "frein"), ("corde", "corde"), ("sortie", "sortie")):
        i = k["marques"].get(a)
        if i is not None and 0 <= i <= n - 1: px = (x + X(i)) * u; d.line([(px, (y + 8) * u), (px, (y + hc - 25) * u)], fill=(78, 88, 116), width=max(1, int(1.5 * u))); d.text((px, (y + hc - 13) * u), t, font=pol("demi", 17), fill=DOUX, anchor="mm")
    if k["pertes"]:
        m = [0] + [k["marques"][a] for a in ("frein", "corde", "sortie")]; R = k["pertes"]; pire = max(z for z in R if z is not None)
        for a, b, z in zip(m, m[1:], R):
            if z is None or X(b) - X(a) < 62: continue
            d.text(((x + (X(a) + X(b)) / 2) * u, (y + hc + 4) * u), ("+" if z > .004 else "−" if z < -.004 else "") + virg(abs(z), 2) + " s", font=pol("gras", 20), fill=ORANGE if z == pire and z > .02 else VERT if z < -.004 else TEXTE, anchor="mm")
    G = (int(w * u), int(h * u))
    for L, c, e in ((V, JAUNE_, 3.2), (T, BLEU, 3.2)):
        m = Image.new("L", (G[0] * K, G[1] * K), 0); q = ImageDraw.Draw(m); s = []
        for i, v in enumerate(list(L) + [None]):
            if v is None:
                if len(s) > 1: q.line(s, fill=255, width=int(e * u * K), joint="curve")
                s = []
            else: s.append((X(i) * u * K, Y(v) * u * K))
        im.paste(c, (int(x * u), int(y * u)), m.resize(G, Image.LANCZOS))
if __name__ == "__main__":
    if sys.argv[1:2] == ["cartes"]:
        for n, k in cartes(sys.argv[2]).items(): print(n, "|", {a: b for a, b in k.items() if a not in ("nom", "courbe", "toi", "marques")})
    elif sys.argv[1:2] == ["courbes"]:
        for c in sys.argv[2:] or sorted(os.listdir(os.path.join(A, "circuits"))):
            if os.path.isdir(os.path.join(A, "circuits", c)): t = time.time(); M = courbes_perso(c, doux=False); print("%-28s %d courbes sur %d, %.1f s" % (c, sum(bool(m.get("v")) for m in M.values()), len(M), time.time() - t))
    else:
        for f in fiches(*(sys.argv[1:3] or ["imola", "Imola"])): print(f["sur"], "|", f["titre"], "|", f["corps"], "|", f["stats"], f["npos"])
