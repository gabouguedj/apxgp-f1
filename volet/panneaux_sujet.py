# -*- coding: utf-8 -*-
'LES DEUX GRANDS PANNEAUX DU COACHING SPÉCIALISÉ .'
WS, HS = 400, 266; TOI, IA = (255, 212, 0), (56, 182, 255)
MO = (("entree", "ENTRÉE"), ("corde", "CORDE"), ("sortie", "SORTIE")); ICONE = {"freinage": "freinage", "trajectoire": "trajectoire", "vitesse": "vitesse", "rapports": "rapports", "gaz": "proprete"}
TITRE = {"freinage": "PÉDALE DE FREIN", "trajectoire": "VOLANT", "vitesse": "VITESSE", "rapports": "RAPPORTS", "gaz": "PÉDALE DE GAZ"}
def _b():
    import bulle_virage as B; return B
def bornes(sujet, *L):
    v = [x for l in L for x in l or [] if x is not None]
    if sujet in ("freinage", "gaz"): return 0.0, 1.0
    if not v: return 0.0, 1.0
    if sujet == "trajectoire": return min(-0.15, min(v)), 1.0
    a, b = min(v), max(v); m = (b - a) * .08 or 1; return (a - .4, b + .4) if sujet == "rapports" else (a - m, b + m)
def courbe(o, x, y, w, h, sujet, ia, toi, mq, notes, B, legende=True, faute=None, allume=True, avant=False):
    """La courbe dans son cadre : fond teinté par phase, corde marquée, l'IA en bleu (surface), lui en jaune par-dessus."""
    o.boite(x, y, x + w, y + h, 16, B.VERRE); n = len(ia or toi or [0, 0]); gx, gw = x + 12, w - 24; gy, gh = y + 21, h - 40; X = lambda i: gx + gw * i / max(1, n - 1); a, b = bornes(sujet, ia, toi); Y = lambda v: gy + gh * (1 - (max(a, min(b, v)) - a) / ((b - a) or 1)); mq = mq or {}
    d, c, s = mq.get("tourne", n * .3), mq.get("corde", n * .5), mq.get("sortie", n * .8); lim = [0, max(d, c - 4) if d < c else c * .8, min(c + 3, s), n - 1]; lim = [0, min(d + (c - d) * .55, c - 1.5) if d < c else c - 1.5, c + 2, n - 1]
    for i, (mo, t) in enumerate(MO):
        x0, x1 = X(lim[i]), X(lim[i + 1]); q = notes.get(mo) if notes else None; k = B.coul(q) if q is not None else B.RAIL
        if faute == mo: o.boite(x0, gy - 2, x1, gy + gh + 4, 6, (150, 34, 48, 255) if allume else (60, 26, 38, 255), B.NOTES["rouge"] if allume else None, 1.8)
        if notes: o.rect(x0 + 1, gy + gh + 2, x1 - 1, gy + gh + 5, k if q is not None else B.NOTES["vert"])
        o.texte((x0 + x1) / 2, y + h - 3.5, t, "b", 10.5, B.GRIS, max(34, x1 - x0 + 8), "ms", role="phase")
    o.rect(X(c) - .7, gy - 3, X(c) + .7, gy + gh, (255, 255, 255, 110))
    def trace(v, c_, e, plein=None):
        seg = []; out = []
        for i, q in enumerate(v or []):
            if q is None:
                if len(seg) > 1: out.append(seg)
                seg = []; continue
            if sujet == "rapports" and seg: seg.append((X(i), seg[-1][1]))
            seg.append((X(i), Y(q)))
        if len(seg) > 1: out.append(seg)
        for q in out:
            if plein: o.poly(plein, *[z for p in [(q[0][0], gy + gh)] + q + [(q[-1][0], gy + gh)] for z in p])
        for q in out: o.trait(q, c_, e)
    trace(ia, IA, 2.2, IA[:3] + (70,)); trace(toi, TOI, 3.0)
    o.texte(x + 13, y + 15, TITRE[sujet], "b", 11.5, B.GRIS, 150)
    if avant and toi and any(v is not None for v in toi): o.rond(x + w - 122, y + 11, 4, TOI); o.texte(x + w - 115, y + 15, "TOI, AVANT", "b", 11, B.BLANC, 60); o.rond(x + w - 44, y + 11, 4, IA); o.texte(x + w - 37, y + 15, "L'IA", "b", 11.5, B.BLANC, 28)
    elif legende and toi: o.rond(x + w - 88, y + 11, 4, TOI); o.texte(x + w - 81, y + 15, "TOI", "b", 11.5, B.BLANC, 26); o.rond(x + w - 44, y + 11, 4, IA); o.texte(x + w - 37, y + 15, "L'IA", "b", 11.5, B.BLANC, 28)
    elif legende: o.rond(x + w - 88, y + 11, 4, IA); o.texte(x + w - 81, y + 15, "À REFAIRE", "b", 11.5, B.BLANC, 72)
    return X, Y
def gauche(m, parle=False, u=2.0, journal=False):
    if m["arbre"]["specialite"].get("enchainement"): import plan_enchainement as PE; o = PE.gauche(m, parle, u, _b(), icone, WS, HS); return (o.rendre(), o.J) if journal else o.rendre()
    B = _b(); S = m["arbre"]["specialite"]; o = B.Outil(u, WS, HS); B.etiquette(o, WS, True, m["virage"], B.num_(m), parle); n = S.get("note"); dl = S.get("delta"); y = 36
    o.boite(0, y, 86, y + 48, 20, B.coul(n)); o.texte(43, y + 38.5, "–" if n is None else str(n), "n", 38, B.NOIR, 74, "ms", 0.5, "note"); x = 91
    if dl: B.progres(o, 90, y, 38, 48, 14, dl); x = 133
    o.boite(x, y, WS, y + 48, 20, B.VERRE); icone(o, S["sujet"], x + 20, y + 24, 11, B.IVOIRE, B); p = S.get("pire"); xt = x + 40; pl = WS - xt - 12
    if p: q = S["phases"][p]; o.texte(xt, y + 17, S["mot"].upper() + " · " + dict(MO)[p], "b", 12.5, B.NOTES["rouge"] if (q["note"] or 0) < 50 else B.NOTES["orange"], pl, role="phase"); B.lignes(o, q["faire"], xt, y + 19, pl, 27, 17, 11)
    else: o.texte(xt, y + 17, S["mot"].upper(), "b", 12.5, B.NOTES["vert"], pl); o.texte(xt, y + 37, "Rien à corriger", "b", 18, B.BLANC, pl)
    N_ = {k: v["note"] for k, v in S["phases"].items()}; al = not m.get("_eteint"); rate = p if p and S["phases"][p]["note"] is not None else None; ROUGE = (206, 32, 50, 255)
    if S.get("plan") and S.get("ecarts") and S.get("marques"):
        LG = 246; q = S["phases"].get(p) if p else None; croquis_virage(o, 0, 89, LG, HS - 89, S["plan"], S["marques"], S["ecarts"], B, rate, al, N_); hc = (HS - 89 - 10) / 3.0
        for i, (mo, t) in enumerate(MO):
            f = S["phases"][mo]; y0 = 89 + i * (hc + 5); bon = f["note"] is None; c = B.NOTES["vert"] if bon else B.coul(f["note"]); r_ = mo == rate; o.boite(LG + 5, y0, WS, y0 + hc, 15, ROUGE if r_ else B.VERRE, None if r_ else c, 2.2); xm = (LG + 5 + WS) / 2; pl_ = WS - LG - 25
            o.texte(xm, y0 + 15.5, t, "b", 11.5, B.BLANC if r_ else c, pl_, "ms", role="phase"); o.texte(xm, y0 + 36, f["gros"], "n", 19, B.BLANC if not bon else c, pl_, "ms", 0.5); o.texte(xm, y0 + 50, f["petit"], "s", 12.5, B.BLANC if r_ else B.GRIS, pl_ + 6, "ms", 0.72)
        return (o.rendre(), o.J) if journal else o.rendre()
    courbe(o, 0, 89, WS, 108, S["sujet"], S.get("ia"), S.get("toi"), S.get("marques"), N_, B, faute=rate, allume=al)
    w = (WS - 10) / 3.0
    for i, (mo, t) in enumerate(MO):
        f = S["phases"][mo]; x0 = i * (w + 5); bon = f["note"] is None; c = B.NOTES["vert"] if bon else B.coul(f["note"]); r_ = mo == rate; o.boite(x0, 202, x0 + w, HS, 16, ROUGE if r_ else B.VERRE, None if r_ else c, 2.2); o.texte(x0 + w / 2, 217, t, "b", 11.5, B.BLANC if r_ else c, w - 16, "ms", role="phase")
        o.texte(x0 + w / 2, 242, f["gros"], "n", 21, B.BLANC if not bon else B.NOTES["vert"], w - 18, "ms", 0.5); o.texte(x0 + w / 2, 258, f["petit"], "s", 12.5, B.BLANC if r_ else B.GRIS, w - 14, "ms", 0.7)
    return (o.rendre(), o.J) if journal else o.rendre()
def icone(o, sujet, x, y, r, c, B):
    """Les gaz ont leur pédale ; les autres gardent l'icône des soleils."""
    if sujet != "gaz": B.soleil.icone(o, ICONE[sujet], x, y, r, c); return
    o.boite(x - r * .62, y - r, x + r * .62, y + r * .72, r * .3, c); [o.rect(x - r * .36, y - r * .62 + k * r * .42, x + r * .36, y - r * .46 + k * r * .42, B.FOND) for k in range(3)]; o.boite(x - r * .85, y + r * .82, x + r * .85, y + r * 1.06, r * .1, c)
PISTE, BORD = (58, 63, 80), (226, 230, 240)
def croquis_virage(o, x, y, w, h, P, mq, E, B, faute=None, allume=True, notes=None, probleme=None, reperes=None, taille=1.0):
    """Le virage vu de dessus, comme sur un plan. On arrive par le bas. La piste avec ses bords et ses vibreurs, la ligne de l'IA en bleu (extérieur, intérieur, extérieur), la sienne en jaune, écarts de côté grossis.
    faute : la phase ratée ; son morceau de piste est rouge (il clignote à droite : allume), avec le problème écrit à côté et une flèche vers la bonne place. La largeur de piste est un dessin [C] : le jeu ne donne pas les bords."""
    import math
    o.boite(x, y, x + w, y + h, 18, B.VERRE); t, c, s = mq["tourne"], mq["corde"], mq["sortie"]; i0 = int(max(0, min(t, c) - 6)); i1 = int(min(len(P) - 1, s + 4)); I = list(range(i0, i1 + 1)); a = math.atan2(P[i0 + 3][1] - P[i0][1], P[i0 + 3][0] - P[i0][0]); r = -math.pi / 2 - a; cr, sr = math.cos(r), math.sin(r)
    Q = [((P[i][0] - P[i0][0]) * cr - (P[i][1] - P[i0][1]) * sr, (P[i][0] - P[i0][0]) * sr + (P[i][1] - P[i0][1]) * cr) for i in I]; n = len(Q); kc = min(n - 2, max(1, int(round(c)) - i0)); kt = max(0, min(n - 1, int(round(min(t, c - 2))) - i0)); ks = min(n - 1, max(kc + 1, int(round(s)) - i0))
    def norm(T): return [(lambda p0, p1, g: ((p1[1] - p0[1]) / g, -(p1[0] - p0[0]) / g))(T[max(0, k - 2)], T[min(n - 1, k + 2)], math.hypot(T[min(n - 1, k + 2)][0] - T[max(0, k - 2)][0], T[min(n - 1, k + 2)][1] - T[max(0, k - 2)][1]) or 1) for k in range(n)]
    v0 = (Q[kc][0] - Q[max(0, kc - 5)][0], Q[kc][1] - Q[max(0, kc - 5)][1]); v1 = (Q[min(n - 1, kc + 5)][0] - Q[kc][0], Q[min(n - 1, kc + 5)][1] - Q[kc][1]); dehors = 1 if v0[0] * v1[1] - v0[1] * v1[0] > 0 else -1
    LP, MARGE, pas = 33.0, 5.5, 4.2; xs, ys = [q[0] for q in Q], [q[1] for q in Q]; mg = 30; e = min((w - 2 * mg - 14) / ((max(xs) - min(xs)) or 1), (h - 2 * mg + 8) / ((max(ys) - min(ys)) or 1)); e = min(e, 1.9) * taille
    def poser(ox, oy): return [(ox + (q[0] - min(xs)) * e, oy + (q[1] - min(ys)) * e) for q in Q]
    larg = (max(xs) - min(xs)) * e; haut = (max(ys) - min(ys)) * e; gauche_ = dehors < 0
    x_piste = x + mg + 6 if (Q[-1][0] >= Q[0][0]) else x + w - mg - 6 - larg; x_piste = x + (w - larg) / 2 if larg > w * .55 or not probleme else x_piste; T = poser(x_piste, y + (h - haut) / 2 - 1); u = norm(T); d2 = LP / 2 - MARGE
    def milieu(k):
        """De combien le milieu de la piste est à l'extérieur de la ligne de l'IA : elle frôle l'extérieur en entrant, l'intérieur à la corde, l'extérieur en sortant."""
        if k <= kt: z = -1.0
        elif k <= kc: z = -math.cos(math.pi * (k - kt) / max(1, kc - kt))
        elif k <= ks: z = math.cos(math.pi * (k - kc) / max(1, ks - kc))
        else: z = -1.0
        return z * d2
    M = [(T[k][0] + u[k][0] * milieu(k) * dehors, T[k][1] + u[k][1] * milieu(k) * dehors) for k in range(n)]
    for _ in range(5): M = [M[0]] + [((M[max(0, k - 2)][0] + M[k - 1][0] + M[k][0] + M[k + 1][0] + M[min(n - 1, k + 2)][0]) / 5, (M[max(0, k - 2)][1] + M[k - 1][1] + M[k][1] + M[k + 1][1] + M[min(n - 1, k + 2)][1]) / 5) for k in range(1, n - 1)] + [M[-1]]
    um = norm(M); cote = lambda k, z: (M[k][0] + um[k][0] * z * dehors, M[k][1] + um[k][1] * z * dehors)
    def bande(k0, k1, c_, e_):
        """Un morceau de piste entre deux coupes droites."""
        for k in range(k0, k1): a1, a2, b1, b2 = cote(k, e_ / 2), cote(k, -e_ / 2), cote(k + 1, e_ / 2), cote(k + 1, -e_ / 2); o.poly(c_, *a1, *b1, *b2, *a2)
        for z in (e_ / 2 - .4, -e_ / 2 + .4): o.trait([cote(k, z) for k in range(k0, k1 + 1)], c_, .9, False)
    R = []
    def libre(bx, by, bw, bh): return x + 7 <= bx and bx + bw <= x + w - 7 and y + 7 <= by and by + bh <= y + h - 7 and not any(bx - LP / 2 - 5 < p[0] < bx + bw + LP / 2 + 5 and by - LP / 2 - 5 < p[1] < by + bh + LP / 2 + 5 for p in M) and not any(bx < q[2] + 4 and bx + bw > q[0] - 4 and by < q[3] + 4 and by + bh > q[1] - 4 for q in R)
    def caser(bw, bh, px, py):
        best = None
        for by in range(int(y) + 7, int(y + h - bh) - 6, 5):
            for bx in range(int(x) + 7, int(x + w - bw) - 6, 5):
                if libre(bx, by, bw, bh): z = math.hypot(bx + bw / 2 - px, by + bh / 2 - py); best = (z, bx, by) if best is None or z < best[0] else best
        return best
    if faute and probleme and taille > .62 and not any(caser(bw, 58, x + w / 2, y + h / 2) for bw in (118, 104)): return croquis_virage(o, x, y, w, h, P, mq, E, B, faute, allume, notes, probleme, reperes, taille - .1)
    f1 = max(1, kt + int((kc - kt) * .6)); f2 = min(n - 2, kc + max(2, int((ks - kc) * .35))); lim = {"entree": (0, f1), "corde": (f1, f2), "sortie": (f2, n - 1)}
    bande(0, n - 1, BORD, LP + 3.6); bande(0, n - 1, PISTE, LP)
    if faute: a_, b_ = lim[faute]; bande(a_, b_, (232, 38, 58) if allume else (104, 44, 56), LP)
    def vibreur(k0, k1, z):
        for q, k in enumerate(range(max(0, k0), min(n - 1, k1))): o.trait([cote(k, z), cote(k + 1, z)], (232, 38, 58) if q % 2 else (255, 255, 255), 4.2, False)
    vibreur(kc - 3, kc + 3, -LP / 2 - 1); vibreur(ks - 3, ks + 2, LP / 2 + 1)
    o.trait(T, IA, 3.4); D = []
    for k, i in enumerate(I):
        q = (E or [])[i] if E and i < len(E) else None
        if q is None: D.append(None); continue
        z = max(-LP - 4, min(LP + 4, q * pas)) * dehors; D.append((T[k][0] + u[k][0] * z, T[k][1] + u[k][1] * z))
    seg = []
    for d in D + [None]:
        if d: seg.append(d); continue
        if len(seg) > 1: o.trait(seg, B.NOIR, 6.0); o.trait(seg, TOI, 3.4)
        seg = []
    ancre = None
    if faute:
        a_, b_ = lim[faute]; K = [k for k in range(max(4, a_ + 1), min(n - 2, b_)) if D[k]]; k = max(K, key=lambda k: abs(E[I[k]])) if K and max(abs(E[I[k]]) for k in K) > .8 else (a_ + b_) // 2; ancre = cote(k, 0)
        if K and abs(E[I[k]]) > .8:
            dx, dy = T[k][0] - D[k][0], T[k][1] - D[k][1]; g = math.hypot(dx, dy) or 1; dx, dy = dx / g, dy / g; lf = next((z for z in (22, 18, 14, 11) if x + 8 < D[k][0] - dx * z < x + w - 8 and y + 8 < D[k][1] - dy * z < y + h - 8), 0); fx, fy = D[k][0] - dx * lf, D[k][1] - dy * lf; bx, by = D[k][0] - dx * 2, D[k][1] - dy * 2; lf and o.trait([(fx, fy), (bx - dx * 6, by - dy * 6)], B.BLANC, 4.4); o.poly(B.BLANC, bx, by, bx - dx * 10 - dy * 7, by - dy * 10 + dx * 7, bx - dx * 10 + dy * 7, by - dy * 10 - dx * 7)
    f0 = M[0]; o.poly(B.BLANC, f0[0], f0[1] - 14, f0[0] - 5, f0[1] - 5, f0[0] + 5, f0[1] - 5)
    if faute and probleme:
        for bw, px1, px2 in ((118, 24, 14), (104, 21, 12.5), (88, 18, 11.5)):
            q = caser(bw, 58, *ancre)
            if q: break
        if q:
            _, bx, by = q; R.append((bx, by, bx + bw, by + 58)); o.boite(bx, by, bx + bw, by + 58, 12, (232, 38, 58) if allume else (104, 44, 56)); o.texte(bx + bw / 2, by + 16, dict(MO)[faute], "b", 12.5, B.BLANC, bw - 12, "ms", role="phase"); o.texte(bx + bw / 2, by + 36, probleme[0], "n", px1 * .82, B.BLANC, bw - 12, "ms", 0.5); o.texte(bx + bw / 2, by + 51, probleme[1], "b", px2, B.BLANC, bw - 10, "ms", 0.66)
    q = caser(58, 34 if any(D) else 18, x + 20, y + 20)
    if q: _, bx, by = q; R.append((bx, by, bx + 58, by + 34)); o.rond(bx + 6, by + 8, 4.5, IA); o.texte(bx + 15, by + 12.5, "L'IA", "b", 13, B.BLANC, 44); any(D) and (o.rond(bx + 6, by + 25, 4.5, TOI), o.texte(bx + 15, by + 29.5, "Toi", "b", 13, B.BLANC, 44))
    if reperes:
        for k, z, tx in ((kt, 1, reperes[0]), ):
            q = caser(o.larg(tx, "b", 12.5) + 6, 18, *cote(k, LP / 2 + 20))
            if q: _, bx, by = q; lw = o.larg(tx, "b", 12.5) + 6; R.append((bx, by, bx + lw, by + 18)); p_ = T[k]; ex, ey = max(bx, min(bx + lw, p_[0])), max(by, min(by + 18, p_[1])); o.trait([p_, (ex, ey)], B.GRIS, 1.6); o.rond(p_[0], p_[1], 4, B.BLANC, B.NOIR, 1.2); o.texte(bx + 3, by + 13.5, tx, "b", 12.5, B.BLANC, lw)
def droite(p, consigne=None, parle=False, u=2.0, journal=False):
    if p["specialite"].get("enchainement"): import plan_enchainement as PE; o = PE.droite(p, parle, u, _b(), icone, WS, HS); return (o.rendre(), o.J) if journal else o.rendre()
    B = _b(); S = p["specialite"]; o = B.Outil(u, WS, HS); B.etiquette(o, WS, False, p["virage"] or "", B.num_(p), parle); x = 130; w = (WS - x - 10) / 3.0
    fa = (S.get("faute") or {}).get("moment"); al = not p.get("_eteint"); grand = bool(S.get("plan") and S.get("marques"))
    for i, (g, t) in enumerate(S["cibles"] if not grand else []): x0 = x + i * (w + 5); o.boite(x0, 36, x0 + w, 80, 15, B.VERRE); o.texte(x0 + w / 2, 59, g, "n", 20, B.BLANC, w - 12, "ms", 0.55); o.texte(x0 + w / 2, 73, t, "s", 11.5, B.GRIS, w - 8, "ms", 0.68)
    if grand: croquis_virage(o, x, 36, WS - x, 165, S["plan"], S["marques"], S.get("ecarts"), B, fa, al, probleme=(S["faute"]["gros"], S["faute"]["petit"]) if fa else None, reperes=("Tourne ici, %d m avant" % S["tourne_m"],) if not fa else None)
    elif S.get("ia"): courbe(o, x, 85, WS - x, 116, S["sujet"], S["ia"], S.get("toi"), S.get("marques"), None, B, faute=fa, allume=al, avant=True)
    q = S.get("faute"); n = S.get("note"); o.boite(0, 164, 125, 201, 15, B.coul(n) if n is not None else B.VERRE)
    if n is not None: o.texte(30, 191.5, str(n), "n", 23, B.NOIR, 48, "ms", 0.5, "note"); o.texte(60, 180, "dernière", "b", 12, B.NOIR, 58); o.texte(60, 193, "fois", "b", 12, B.NOIR, 58)
    else: o.texte(62, 188, "1er passage", "b", 15, B.BLANC, 110, "ms")
    y = 206; o.boite(0, y, WS, HS, 18, B.VERRE, B.JAUNE, 2.2); icone(o, S["sujet"], 27, y + 30, 12, B.JAUNE, B); xt = 50
    if q and not grand: o.texte(xt, y + 17, "%s : %s %s" % (dict(MO)[q["moment"]], q["gros"], q["petit"]), "b", 12.5, B.NOTES["rouge"], WS - xt - 14, role="phase"); B.lignes(o, S["consigne"], xt, y + 19, WS - xt - 14, 38, 22, 13)
    else: B.lignes(o, S["consigne"], xt, y + 4, WS - xt - 14, 52, 22, 13)
    return (o.rendre(), o.J) if journal else o.rendre()
