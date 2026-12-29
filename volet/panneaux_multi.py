# -*- coding: utf-8 -*-
'LES DEUX PANNEAUX DES MODES À 2 OU 3 SUJETS .'
import math
import panneaux_sujet as PS
WS, HS, TOI, IA, MO = PS.WS, PS.HS, PS.TOI, PS.IA, PS.MO; ROUGE, SOMBRE = (206, 32, 50, 255), (96, 28, 42, 255); PH = dict(MO); LETTRE = {"entree": "E", "corde": "C", "sortie": "S"}
CIBLE = {"freinage": 0, "trajectoire": 0, "vitesse": 1, "rapports": 1, "gaz": 0}
COURT = {"tourne avant corde": "avant la corde"}; VERBE = {"freinage": "freine", "trajectoire": "tourne", "vitesse": "", "rapports": "", "gaz": "gaz"}
def teinte(n, B): return B.NOTES["rouge"] if (n or 0) < 50 else B.NOTES["orange"]

def _limites(mq, n):
    """Les trois morceaux du virage (entrée, corde, sortie), comme dans panneaux_sujet.courbe."""
    d, c = mq.get("tourne", n * .3), mq.get("corde", n * .5); return [0, min(d + (c - d) * .55, c - 1.5) if d < c else c - 1.5, c + 2, n - 1]
def petite_courbe(o, x, y, w, h, S, B, faute=None, allume=True, notes=None):
    """La courbe sans texte : l'IA en bleu, lui en jaune, le morceau raté sur fond rouge, un trait blanc à la corde."""
    ia, toi, mq = S.get("ia"), S.get("toi"), S.get("marques") or {}; n = len(ia or toi or [0, 0])
    if n < 4: return
    a, b = PS.bornes(S["sujet"], ia, toi); X = lambda i: x + w * i / (n - 1); Y = lambda v: y + h * (1 - (max(a, min(b, v)) - a) / ((b - a) or 1)); L = _limites(mq, n)
    for (mo, _), i0, i1 in zip(MO, L, L[1:]):
        x0, x1 = X(max(0, i0)), X(min(n - 1, i1))
        if x1 - x0 < 2: continue
        if faute == mo: o.boite(x0, y - 4, x1, y + h + 3, 5, (120, 14, 30, 255) if allume else (54, 26, 36, 255), B.BLANC if allume else None, 1.2)
        if notes is not None: o.rect(x0 + 1, y + h + 5, x1 - 1, y + h + 9, B.coul(notes.get(mo)) if notes.get(mo) is not None else B.NOTES["vert"])
    if mq.get("corde") is not None: o.rect(X(mq["corde"]) - .7, y - 2, X(mq["corde"]) + .7, y + h, (255, 255, 255, 120))
    def trace(v, c, e, plein=None):
        seg = []; out = []
        for i, q in enumerate(list(v or []) + [None]):
            if q is not None:
                if S["sujet"] == "rapports" and seg: seg.append((X(i), seg[-1][1]))
                seg.append((X(i), Y(q))); continue
            if len(seg) > 1: out.append(seg)
            seg = []
        for q in out: plein and o.poly(plein, *[z for p in [(q[0][0], y + h)] + q + [(q[-1][0], y + h)] for z in p]); o.trait(q, c, e)
    trace(ia, IA, 2.0, IA[:3] + (70,)); trace(toi, TOI, 2.8)
def petit_plan(o, x, y, w, h, S, B, faute=None, allume=True, sur_rouge=False):
    """Le virage vu de dessus, en petit ; on arrive par la gauche. La piste, la ligne de l'IA en bleu, la sienne en jaune (écarts de côté grossis), le morceau raté en rouge. La largeur de piste est un dessin [C]."""
    P, mq, E = S["plan"], S["marques"], S.get("ecarts"); t, c, s = mq["tourne"], mq["corde"], mq["sortie"]; i0, i1 = int(max(0, min(t, c) - 5)), int(min(len(P) - 1, s + 3)); I = list(range(i0, i1 + 1)); n = len(I)
    if n < 6: return
    a = math.atan2(P[i0 + 3][1] - P[i0][1], P[i0 + 3][0] - P[i0][0]); best = None; LP = 15.0; mg = LP / 2 + 3
    for g in range(-60, 61, 10):
        r = -a + math.radians(g); cr, sr = math.cos(r), math.sin(r); Q = [((P[i][0] - P[i0][0]) * cr - (P[i][1] - P[i0][1]) * sr, (P[i][0] - P[i0][0]) * sr + (P[i][1] - P[i0][1]) * cr) for i in I]; xs, ys = [q[0] for q in Q], [q[1] for q in Q]
        e = min((w - 2 * mg) / ((max(xs) - min(xs)) or 1), (h - 2 * mg) / ((max(ys) - min(ys)) or 1)); z = e * (1 - .2 * abs(g) / 60)
        if best is None or z > best[0]: best = (z, min(e, 1.4), Q, min(xs), max(xs), min(ys), max(ys))
    _, e, Q, xa, xb, ya, yb = best; T = [(x + w / 2 + (q[0] - (xa + xb) / 2) * e, y + h / 2 + (q[1] - (ya + yb) / 2) * e) for q in Q]; u = []
    for k in range(n): p0, p1 = T[max(0, k - 2)], T[min(n - 1, k + 2)]; g = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1; u.append(((p1[1] - p0[1]) / g, -(p1[0] - p0[0]) / g))
    kc = min(n - 2, max(1, int(round(c)) - i0)); v0 = (T[kc][0] - T[max(0, kc - 4)][0], T[kc][1] - T[max(0, kc - 4)][1]); v1 = (T[min(n - 1, kc + 4)][0] - T[kc][0], T[min(n - 1, kc + 4)][1] - T[kc][1]); dehors = 1 if v0[0] * v1[1] - v0[1] * v1[0] > 0 else -1
    def bande(k0, k1, c_, l):
        """Un morceau de piste, d'un seul tenant : ses deux bords sont lisses."""
        A_ = [(T[k][0] + u[k][0] * l / 2, T[k][1] + u[k][1] * l / 2) for k in range(k0, k1 + 1)]; Z_ = [(T[k][0] - u[k][0] * l / 2, T[k][1] - u[k][1] * l / 2) for k in range(k1, k0 - 1, -1)]
        if k1 > k0: o.poly(c_, *[v for p in A_ + Z_ for v in p])
    kt = max(0, min(n - 1, int(round(min(t, c - 2))) - i0)); ks = min(n - 1, max(kc + 1, int(round(s)) - i0)); lim = {"entree": (0, max(1, kt + int((kc - kt) * .6))), "corde": (max(1, kt + int((kc - kt) * .6)), min(n - 2, kc + max(2, int((ks - kc) * .35)))), "sortie": (min(n - 2, kc + max(2, int((ks - kc) * .35))), n - 1)}
    bande(0, n - 1, PS.BORD, LP + 2.4); bande(0, n - 1, PS.PISTE, LP)
    if faute in lim: bande(*lim[faute], ((104, 8, 24) if sur_rouge else (232, 38, 58)) if allume else (74, 40, 54), LP)
    o.trait(T, IA, 2.2); seg = []
    for k, i in enumerate(I + [None]):
        q = E[i] if i is not None and E and i < len(E) else None
        if q is not None: z = max(-LP * .8, min(LP * .8, q * 2.6)) * dehors; seg.append((T[k][0] + u[k][0] * z, T[k][1] + u[k][1] * z)); continue
        if len(seg) > 1: o.trait(seg, B.NOIR, 4.4); o.trait(seg, TOI, 2.6)
        seg = []
def dessin(o, x, y, w, h, S, B, faute, allume, notes=None, sur_rouge=False):
    if S["sujet"] == "trajectoire" and S.get("plan") and S.get("marques"): petit_plan(o, x, y - 4, w, h + 13, S, B, faute, allume, sur_rouge)
    else: petite_courbe(o, x, y, w, h, S, B, faute, allume, notes)
def cote_a_cote(o, x, y, gros, petit, pg, pp, place, cg, cp, avant=""):
    """Le chiffre en gros et ce qu'il compte juste après, sur la même ligne ; les deux rapetissent ensemble s'il le faut."""
    if len(gros) > 6: pg *= .74
    l0 = o.larg(avant, "b", pp) + 6 if avant else 0; l = l0 + o.larg(gros, "n", pg) + 7 + o.larg(petit, "b", pp); k = min(1.0, place / l); avant and o.texte(x, y, avant, "b", pp * k, cp, l0 * k + 1, mini=.9); x += l0 * k; place -= l0 * k; l = o.texte(x, y, gros, "n", pg * k, cg, place, mini=.5); o.texte(x + l + 7 * k, y, petit, "b", pp * k, cp, max(10, place - l - 6 * k), mini=.8)
def ecart(o, x, y, w, h, dl, B):
    """Les points gagnés ou perdus depuis le tour d'avant, en largeur (sous la note)."""
    c, e = (B.MIEUX, B.NOIR) if dl > 0 else (B.MOINS_BIEN, B.BLANC); o.boite(x, y, x + w, y + h, h * .4, c); t = str(abs(dl)); l = o.larg(t, "b", 19); x0 = x + (w - 16 - 6 - l) / 2; y0, y1 = y + h * .27, y + h * .73; o.poly(e, *((x0, y1, x0 + 16, y1, x0 + 8, y0) if dl > 0 else (x0, y0, x0 + 16, y0, x0 + 8, y1))); o.texte(x0 + 22, y + h / 2 + 7, t, "b", 19, e, w, role="progres")

def rangee_passe(o, S, y, h, n, pire, allume, B):
    r_ = S["sujet"] == pire; nt = S["note"]; dl = S["delta"]; mo = S.get("dit"); q = S["phases"].get(mo) if mo else None; bon = not q or not q["faire"]; bl = 72 if n == 2 else 62
    if n == 2:
        hn = h - 33 if dl else h; o.boite(0, y, bl, y + hn, 18, B.coul(nt)); o.texte(bl / 2, y + hn / 2 + 12, "–" if nt is None else str(nt), "n", 33, B.NOIR, bl - 10, "ms", .5, "note")
        if dl: ecart(o, 0, y + hn + 4, bl, 29, dl, B)
        x = bl + 5
    else:
        o.boite(0, y, bl, y + h, 17, B.coul(nt)); o.texte(bl / 2, y + h / 2 + 10, "–" if nt is None else str(nt), "n", 27, B.NOIR, bl - 8, "ms", .5, "note"); x = bl + 5
        if dl: B.progres(o, x, y, 30, h, 12, dl); x += 35
    c = B.NOTES["vert"] if bon and (nt is None or nt >= 85) else B.BLANC if r_ else teinte(q["note"] if q else nt, B) if not bon else B.GRIS; o.boite(x, y, WS, y + h, 18, ROUGE if r_ else B.VERRE); xt = x + 34; t = S["mot"].upper() + ("" if bon else " · " + PH[mo]); PS.icone(o, S["sujet"], x + 18, y + (18 if n == 2 else 16.5), 9, B.IVOIRE, B)
    gros, petit = (q["gros"], q["petit"]) if not bon else ("OK", "rien à corriger") if nt is None or nt >= 85 else ("À REVOIR", "faute pas identifiée")
    if n == 2:
        lg = 158; pl = WS - lg - 14 - xt; o.texte(xt, y + 22.5, t, "b", 13, c, pl, mini=.8, role="phase"); o.texte(x + 14, y + 53, gros, "n", 26, B.BLANC if not bon else c, WS - lg - 24 - x, mini=.5); o.texte(x + 14, y + 74, petit, "b", 15.5, B.BLANC, WS - lg - 24 - x, mini=.72)
        dessin(o, WS - lg - 6, y + 14, lg - 6, h - 32, S, B, mo if not bon else None, allume, {k: v["note"] for k, v in S["phases"].items()}, r_)
    else:
        xp = WS - 82; pl = xp - 8 - xt; o.texte(xt, y + 21.5, t, "b", 13, c, pl, mini=.8, role="phase"); cote_a_cote(o, x + 13, y + 46.5, gros, petit, 21, 16, xp - 6 - x - 13, B.BLANC if not bon else c, B.BLANC)
        for i, (k, _) in enumerate(MO): v = S["phases"][k]["note"]; z = xp + i * 25; o.boite(z, y + 17, z + 22, y + h - 17, 7, B.NOTES["vert"] if v is None else B.coul(v)); o.texte(z + 11, y + h / 2 + 5, LETTRE[k], "b", 14, B.NOIR, 20, "ms")
def gauche(m, parle=False, u=2.0, journal=False):
    B = PS._b(); D = m["arbre"]["specialite"]; C = D["multi"]; n = len(C); o = B.Outil(u, WS, HS); B.etiquette(o, WS, True, m["virage"], B.num_(m), parle); h = (181 - 5 * (n - 1)) / n
    for i, S in enumerate(C): rangee_passe(o, S, 36 + i * (h + 5), h, n, D["pire"], not m.get("_eteint"), B)
    y = 222; bon = not D["pire"]; o.boite(0, y, WS, HS, 17, B.VERRE, B.NOTES["vert"] if bon else B.JAUNE, 2.2); s = D["pire"] or C[0]["sujet"]; PS.icone(o, s, 24, y + 22, 10, B.NOTES["vert"] if bon else B.JAUNE, B); B.lignes(o, D["faire"] or "Regarde la courbe", 46, y + 3, WS - 60, 38, 21, 13)
    return (o.rendre(), o.J) if journal else o.rendre()

def rangee_arrive(o, S, y, h, n, pire, allume, B):
    """Le repère de ce sujet en gros, puis sa faute de la dernière fois, avec les mots de la voix ; sur fond rouge (il clignote) pour le sujet le plus raté."""
    x = 130; g, t = S["cibles"][CIBLE[S["sujet"]]]; t = COURT.get(t, t); f = S.get("faute"); tf = S.get("mots"); nt = S.get("note"); rouge = (ROUGE if allume else SOMBRE) if S["sujet"] == pire else None; o.boite(x, y, WS, y + h, 16, B.VERRE)
    if g == "DÈS" and n == 3: g, t = "GAZ", "dès la corde"
    ct = B.BLANC if rouge else B.NOTES["orange"]
    def note(x0, y0, w, h_, px):
        if nt is not None: o.boite(x0, y0, x0 + w, y0 + h_, min(9, h_ / 2), B.coul(nt)); o.texte(x0 + w / 2, y0 + h_ / 2 + px * .36, str(nt), "b", px, B.NOIR, w - 4, "ms", role="note")
    if n == 2:
        lg = 104; xd = WS - lg - 7; PS.icone(o, S["sujet"], x + 17, y + 15.5, 8, B.IVOIRE, B); note(xd - 40, y + 6, 33, 19, 15); o.texte(x + 31, y + 20.5, S["mot"].upper(), "b", 13.5, B.IVOIRE, xd - x - 77 if nt is not None else xd - x - 37, mini=.8); cote_a_cote(o, x + 10, y + (46 if f else 55), g, t, 21, 13, xd - x - 18, B.BLANC, B.GRIS)
        if f: rouge and o.boite(x + 5, y + 53, xd - 6, y + h - 5, 9, rouge); o.texte(x + 11, y + 69.5, tf, "b", 14.5, ct, xd - x - 22, mini=.74)
        dessin(o, xd, y + 13, lg - 5, h - 26, S, B, f["moment"] if f else None, allume)
    else:
        PS.icone(o, S["sujet"], x + 19, y + h / 2, 10, B.IVOIRE, B); note(WS - 45, y + 9, 36, h - 18, 18); xe = WS - (52 if nt is not None else 10); xt = x + 40; cote_a_cote(o, xt, y + (22.5 if f else h / 2 + 7), g, t, 18.5, 14.5, xe - xt, B.BLANC, B.IVOIRE, VERBE[S["sujet"]] if g != "GAZ" else "")
        if f: rouge and o.boite(xt - 6, y + 27.5, xe - 2, y + h - 4, 9, rouge); o.texte(xt, y + 42.5, tf, "b", 15, ct, xe - xt - 8, mini=.74)
def droite(p, consigne=None, parle=False, u=2.0, journal=False):
    B = PS._b(); D = p["specialite"]; C = D["multi"]; n = len(C); o = B.Outil(u, WS, HS); B.etiquette(o, WS, False, p["virage"] or "", B.num_(p), parle); h = (165 - 5 * (n - 1)) / n; al = not p.get("_eteint")
    for i, S in enumerate(C): rangee_arrive(o, S, 36 + i * (h + 5), h, n, D["pire"], al, B)
    r = D.get("rapport"); kmh = any(S["sujet"] == "rapports" for S in C) or not r; o.boite(0, 164, 125, 201, 15, B.VERRE)
    cote_a_cote(o, 12, 190, str(D["corde_kmh"]) if kmh else _rang(r), "km/h, corde" if kmh else "à l'entrée" if D.get("rapport_ou") == "entree" else "à la corde", 21, 13.5, 104, B.BLANC, B.GRIS)
    y = 206; o.boite(0, y, WS, HS, 18, B.VERRE, B.JAUNE, 2.2); L = D["consignes"]
    if len(L) == 1: PS.icone(o, L[0][0], 27, y + 30, 12, B.JAUNE, B); B.lignes(o, L[0][1], 50, y + 4, WS - 64, 52, 23, 13)
    else: [(PS.icone(o, s, 24, y + 17 + i * 26, 8.5, B.JAUNE if not i else B.IVOIRE, B), o.texte(42, y + 23 + i * 26, t, "b", 17.5, B.BLANC, WS - 56, mini=.72)) for i, (s, t) in enumerate(L)]
    return (o.rendre(), o.J) if journal else o.rendre()
def _rang(r): return "%d%s" % (r, "re" if r == 1 else "e")

def _un_choix(x):
    """Rejoue un choix de sujets ; rend les textes en défaut et deux images : un virage, et un premier passage."""
    import os, sys, tempfile; seance, circuit, choix, rang = x; A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(A, "coach"), os.path.join(A, "volet")]
    import juger_multi as J; J.charger(); import coach_arbre as CA, a_l_ecran as E; from PIL import Image
    B = PS._b(); M = J.seance(seance) if seance != "ia" else J.tours_ia(circuit, df=25, dg=35, cote=2.0); T = tempfile.mkdtemp(); c = CA.CoachArbre(os.path.join(A, "circuits"), circuit); c.p.fichier = os.path.join(T, "m"); c.p.dernier = {}; c.sortie = os.path.join(T, "d"); c.sujet = choix; c.mode = lambda: "sujet"
    der = {}; mal = []; n_ = 0; premier = {f["nom"]: E.avec_suite(c, f, 143, 280) for f in c.fiches}; P = [(f["nom"], None, premier[f["nom"]]) for f in c.fiches]
    for t, k, a, xz in M:
        n = len(c.finis); c.mesure(*a, t=t, xz=xz)
        if len(c.finis) > n: d = c.finis[-1]; f = next(z for z in c.fiches if z["nom"] == d["nom"]); der[d["nom"]] = (E.message("apres", arbre=d), E.avec_suite(c, f, 143, 280)); P.append((d["nom"],) + der[d["nom"]])
    for nom, g, d in P:
        for cote, J_ in ([("gauche", gauche(g, False, 1.0, True)[1])] if g else []) + [("droite", droite(d, None, False, 1.0, True)[1])]:
            n_ += 1; mal += ["%s | %s | %s : « %s » %.1f px, %.0f pour %.0f" % (choix, nom, cote, z["texte"], z["px"], z["l"], z["place"]) for z in J_["textes"] if z["texte"].endswith("…") or z["px"] < 10.4 or z["l"] > z["place"] + .6]
    L = list(der)
    def image(g, d): im = Image.new("RGB", (1680, 572), (70, 95, 120)); a = gauche(g, True, 2.0); b = B.poser_cadran(droite(d, None, False, 2.0), B.dessiner_cadran(143, True, 2.0), 2.0); im.paste(a, (20, 20), a); im.paste(b, (860, 20), b); return im
    return choix, n_, mal, image(*der[L[rang % len(L)]]), image(der[L[(rang + 3) % len(L)]][0], premier[L[(rang + 1) % len(L)]])
def apercu(seance, circuit, dossier):
    import os, sys; A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(A, "coach")]; import juger_multi as J; from multiprocessing import Pool
    os.makedirs(dossier, exist_ok=True); n = 0; mal = []
    with Pool(4) as Q:
        for choix, k, m, im, im2 in Q.imap(_un_choix, [(seance, circuit, c, i) for i, c in enumerate(J.CHOIX)]):
            n += k; mal += m; im.save(os.path.join(dossier, "%d_%s.png" % (choix.count("+") + 1, choix.replace("+", "_")))); choix in ("freinage+gaz", "freinage+vitesse+gaz") and im2.save(os.path.join(dossier, "premier_passage_%d.png" % (choix.count("+") + 1)))
    for x in sorted(set(mal))[:40]: print("  ", x)
    print("%d aperçus dans %s | %d panneaux contrôlés (tous les choix, tous les virages) : %d texte(s) coupé(s), trop petit(s) ou trop large(s)" % (len(J.CHOIX), dossier, n, len(mal))); return mal
if __name__ == "__main__":
    import sys; sys.exit(1 if apercu(*sys.argv[1:4]) else 0)
