# -*- coding: utf-8 -*-
"LE PLAN D'UN ENCHAÎNEMENT ."
import math
TOI, IA = (255, 212, 0), (56, 182, 255); PISTE, BORD, ROUGE, SOMBRE = (58, 63, 80), (226, 230, 240), (232, 38, 58), (104, 44, 56)
def plan(o, x, y, w, h, S, B, allume=True, probleme=None):
    G = S["enchainement"]; X, Z = G["x"], G["z"]; C = G["cordes"]; so = G["sortie"]; nc = len(C); o.boite(x, y, x + w, y + h, 18, B.VERRE); i0 = int(max(0, C[0]["tourne"] - 8)); i1 = int(min(len(X) - 1, so + 5)); I = range(i0, i1 + 1); n = len(I); rates = S.get("rates") or []; lat = S.get("lat")
    LP = 21.0 if nc <= 2 else 19.0; d = LP / 2 - 3.6; pas = 2.9; mg = LP / 2 + 15; best = None; a0 = math.atan2(Z[i0 + 3] - Z[i0], X[i0 + 3] - X[i0]); W_, H_ = w - 2 * mg, h - 2 * mg + 6
    if probleme: W_ -= 18
    for g in range(-90, 91, 15):
        r = -math.pi / 2 - a0 + math.radians(g); cr, sr = math.cos(r), math.sin(r); Q = [((X[i] - X[i0]) * cr - (Z[i] - Z[i0]) * sr, (X[i] - X[i0]) * sr + (Z[i] - Z[i0]) * cr) for i in I]; xs, ys = [q[0] for q in Q], [q[1] for q in Q]; e = min(W_ / ((max(xs) - min(xs)) or 1), H_ / ((max(ys) - min(ys)) or 1)); z = min(200 / ((max(xs) - min(xs)) or 1), 125 / ((max(ys) - min(ys)) or 1)) * (1 - .30 * abs(g) / 90)
        if best is None or z > best[0] + 1e-9: best = (z, e, Q, min(xs), min(ys), max(xs), max(ys))
    _, e, Q, xa, ya, xb, yb = best; e = min(e, 1.6)
    def rayon(k):
        a, b, c = Q[max(0, k - 3)], Q[k], Q[min(n - 1, k + 3)]; u1, v1, u2, v2 = b[0] - a[0], b[1] - a[1], c[0] - b[0], c[1] - b[1]; t = abs(math.atan2(u1 * v2 - v1 * u2, u1 * u2 + v1 * v2)); return e * (math.hypot(u1, v1) + math.hypot(u2, v2)) / 2 / max(t, .01)
    LP = max(12.0, min(LP, 1.15 * min(rayon(int(max(3, min(n - 4, round(c["corde"] - i0 + q))))) for c in C for q in (-2, -1, 0, 1, 2)))); d = LP / 2 - 3.6
    larg, haut = (xb - xa) * e, (yb - ya) * e
    def dessin(x_):
        T = [(x_ + (q[0] - xa) * e, y + (h - haut) / 2 + (q[1] - ya) * e) for q in Q]; return T
    def norm(T):
        out = []
        for k in range(n): p0, p1 = T[max(0, k - 2)], T[min(n - 1, k + 2)]; g = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1; out.append((-(p1[1] - p0[1]) / g, (p1[0] - p0[0]) / g))
        return out
    s_ = [c["cote"] for c in C]; K = [(0, -s_[0]), (max(1, C[0]["tourne"] - i0), -s_[0])]
    for j, c in enumerate(C):
        K.append((c["corde"] - i0, s_[j]))
        if j + 1 < nc and s_[j] == s_[j + 1]: ec = C[j + 1]["corde"] - c["corde"]; K.append(((c["corde"] + C[j + 1]["corde"]) / 2 - i0, -s_[j] * min(1, max(0, ec - 10) / 15)))
        elif j + 1 < nc and C[j + 1]["tourne"] - c["corde"] > 14: K.append((C[j + 1]["tourne"] - i0, -s_[j + 1]))
    K += [(so - i0, -s_[-1]), (n - 1, -s_[-1])]
    def lieu(k):
        for (k0, v0), (k1, v1) in zip(K, K[1:]):
            if k0 <= k <= k1 and k1 > k0: return (v0 + (v1 - v0) * (1 - math.cos(math.pi * (k - k0) / (k1 - k0))) / 2) * d
        return K[-1][1] * d
    def bati(x_):
        T = dessin(x_); u = norm(T); M = [(T[k][0] - u[k][0] * lieu(k), T[k][1] - u[k][1] * lieu(k)) for k in range(n)]
        for _ in range(3): M = [M[0]] + [((M[k - 1][0] + M[k][0] + M[k + 1][0]) / 3, (M[k - 1][1] + M[k][1] + M[k + 1][1]) / 3) for k in range(1, n - 1)] + [M[-1]]
        return T, u, M
    R = []; bw_, bh_ = 104, 54
    def libre(M, bx, by, bw, bh, j=3): return x + 6 <= bx and bx + bw <= x + w - 6 and y + 6 <= by and by + bh <= y + h - 6 and not any(bx - LP / 2 - j < p[0] < bx + bw + LP / 2 + j and by - LP / 2 - j < p[1] < by + bh + LP / 2 + j for p in M) and not any(bx < q[2] + 3 and bx + bw > q[0] - 3 and by < q[3] + 3 and by + bh > q[1] - 3 for q in R)
    def caser(M, bw, bh, px, py, j=3):
        best = None
        for by in range(int(y) + 6, int(y + h - bh) - 5, 4):
            for bx in range(int(x) + 6, int(x + w - bw) - 5, 4):
                if libre(M, bx, by, bw, bh, j): z = math.hypot(bx + bw / 2 - px, by + bh / 2 - py); best = (z, bx, by) if best is None or z < best[0] else best
        return best
    choix = [x + (w - larg) / 2] if not probleme else [x + w - mg - larg, x + mg, x + (w - larg) / 2]; pb = None
    for x_ in choix:
        T, u, M = bati(x_)
        if not probleme: break
        R[:] = [(lambda q: (q[0] - 10, q[1] - 10, q[0] + 10, q[1] + 10))((M[k][0] + u[k][0] * s_[j] * (LP / 2 + 13), M[k][1] + u[k][1] * s_[j] * (LP / 2 + 13))) for j, c in enumerate(C) for k in (int(max(0, min(n - 1, round(c["corde"] - i0)))),)]
        for bw, bh in ((104, 54), (92, 50), (80, 46)):
            pb = caser(M, bw, bh, x + w / 2, y + h / 2)
            if pb: pb = (pb[1], pb[2], bw, bh); break
        if pb: break
    R[:] = []; um = norm(M); cote = lambda k, z: (M[k][0] + um[k][0] * z, M[k][1] + um[k][1] * z)
    def bande(k0, k1, c_, e_):
        for k in range(k0, k1): a1, a2, b1, b2 = cote(k, e_ / 2), cote(k, -e_ / 2), cote(k + 1, e_ / 2), cote(k + 1, -e_ / 2); o.poly(c_, *a1, *b1, *b2, *a2)
        for z in (e_ / 2 - .4, -e_ / 2 + .4): o.trait([cote(k, z) for k in range(k0, k1 + 1)], c_, .9, False)
    ent = lambda v: int(max(0, min(n - 1, round(v - i0)))); bo = [max(1, ent(C[0]["tourne"] - 4))] + [ent(max((C[j]["corde"] + C[j + 1]["corde"]) / 2, min(C[j + 1]["tourne"] - 3, C[j + 1]["corde"] - 4))) for j in range(nc - 1)] + [ent(C[-1]["corde"] + max(2, (so - C[-1]["corde"]) * .45)), n - 1]
    bande(0, n - 1, BORD, LP + 3.2); bande(0, n - 1, PISTE, LP)
    for r in rates: bande(bo[r], max(bo[r] + 1, bo[r + 1]), ROUGE if allume else SOMBRE, LP)
    for j, c in enumerate(C):
        k = ent(c["corde"])
        for q, i in enumerate(range(max(0, k - 2), min(n - 1, k + 2))): o.trait([cote(i, s_[j] * (LP / 2 + 1)), cote(i + 1, s_[j] * (LP / 2 + 1))], ROUGE if q % 2 else (255, 255, 255), 3.4, False)
    o.trait(T, IA, 2.8); D = [None if not lat or i >= len(lat) or lat[i] is None else (lambda z: (T[k][0] + u[k][0] * z, T[k][1] + u[k][1] * z))(max(-LP, min(LP, lat[i] * pas))) for k, i in enumerate(I)]; seg = []
    for p in D + [None]:
        if p: seg.append(p); continue
        if len(seg) > 1: o.trait(seg, B.NOIR, 5.0); o.trait(seg, TOI, 2.8)
        seg = []
    for ou, un in (S.get("fleches") or [])[:3]:
        k = ent(ou)
        if un != "cote" or not D[k]: continue
        dx, dy = T[k][0] - D[k][0], T[k][1] - D[k][1]; g = math.hypot(dx, dy)
        if g < 1.6: continue
        dx, dy = dx / g, dy / g; bx, by = D[k][0] - dx * 2.2, D[k][1] - dy * 2.2; lf = next((z for z in (16, 13, 10) if x + 6 < bx - dx * z < x + w - 6 and y + 6 < by - dy * z < y + h - 6), 0); lf and o.trait([(bx - dx * lf, by - dy * lf), (bx - dx * 6, by - dy * 6)], B.BLANC, 3.6); o.poly(B.BLANC, bx, by, bx - dx * 8 - dy * 5.4, by - dy * 8 + dx * 5.4, bx - dx * 8 + dy * 5.4, by - dy * 8 - dx * 5.4); R.append((min(bx, bx - dx * 16) - 3, min(by, by - dy * 16) - 3, max(bx, bx - dx * 16) + 3, max(by, by - dy * 16) + 3))
    p0, p1 = M[0], M[3]; g = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1; dx, dy = (p1[0] - p0[0]) / g, (p1[1] - p0[1]) / g; qx, qy = p0[0] + dx * 18, p0[1] + dy * 18; o.poly(B.BLANC, qx, qy, qx - dx * 15 - dy * 5, qy - dy * 15 + dx * 5, qx - dx * 11, qy - dy * 11, qx - dx * 15 + dy * 5, qy - dy * 15 - dx * 5)
    if pb:
        bx, by, bw, bh = pb; R.append((bx, by, bx + bw, by + bh)); f = bw / 104; o.boite(bx, by, bx + bw, by + bh, 12, ROUGE if allume else SOMBRE); o.texte(bx + bw / 2, by + 15.5 * f, probleme[0], "b", 12.5 * f + .5, B.BLANC, bw - 10, "ms", role="phase"); o.texte(bx + bw / 2, by + 34 * f, probleme[1], "n", 19 * f, B.BLANC, bw - 10, "ms", 0.5); o.texte(bx + bw / 2, by + 48 * f, probleme[2], "b", 12.5, B.BLANC, bw - 8, "ms", 0.66)
    for j, c in enumerate(C):
        k = ent(c["corde"]); r = 9.0; L_ = [(sg * (LP / 2 + dist), dk) for sg in (s_[j], -s_[j]) for dist in (13, 17, 22, 28) for dk in (0, -2, 2, -4, 4)]
        def ok(px, py, k_): return x + r + 3 < px < x + w - r - 3 and y + r + 3 < py < y + h - r - 3 and not any(math.hypot(p[0] - px, p[1] - py) < LP / 2 + r + .5 for p in M) and not any(q[0] - r < px < q[2] + r and q[1] - r < py < q[3] + r for q in R)
        px, py = next((p for p in (cote(max(0, min(n - 1, k + dk)), z) for z, dk in L_) if ok(p[0], p[1], k)), cote(k, s_[j] * (LP / 2 + 12))); mal = j in rates; cf = (ROUGE if allume else SOMBRE) if mal else B.NOTES["vert"] if lat else B.BLANC
        R.append((px - r, py - r, px + r, py + r)); o.rond(px, py, r, cf); o.texte(px, py + 5.0, str(j + 1), "n", 13.5, B.BLANC if mal else B.NOIR, 16, "ms")
    q = caser(M, 50, 32 if lat else 16, x + 20, y + 20, 1)
    if q: _, bx, by = q; o.rond(bx + 5, by + 7, 4.2, IA); o.texte(bx + 13, by + 11.5, "L'IA", "b", 12.5, B.BLANC, 38); lat and (o.rond(bx + 5, by + 23, 4.2, TOI), o.texte(bx + 13, by + 27.5, "Toi", "b", 12.5, B.BLANC, 38))
def numeros(S, nom=""): v = [] if nom.startswith("Virage") else S.get("numeros") or []; return "" if not v else "virages %d et %d" % (v[0], v[1]) if len(v) == 2 else "virages %d à %d" % (v[0], v[-1]) if len(v) > 2 else "virage %d" % v[0]
def gauche(m, parle, u, B, icone, WS, HS):
    S = m["arbre"]["specialite"]; o = B.Outil(u, WS, HS); B.etiquette(o, WS, True, m["virage"], numeros(S, m["virage"]), parle); al = not m.get("_eteint"); n = S["note"]; y = 36
    o.boite(0, y, 86, y + 48, 20, B.coul(n)); o.texte(43, y + 38.5, str(n), "n", 38, B.NOIR, 74, "ms", 0.5, "note"); dl = S.get("delta")
    if dl: B.progres(o, 90, y, 38, 48, 14, dl)
    x = 133; o.boite(x, y, WS, y + 48, 20, B.VERRE); icone(o, "trajectoire", x + 20, y + 24, 11, B.IVOIRE, B); xt = x + 40; pl = WS - xt - 12
    if S.get("titre"): o.texte(xt, y + 17, "TRAJECTOIRE · " + S["titre"], "b", 12.5, B.NOTES["rouge"] if S.get("rouge") else B.NOTES["orange"], pl, role="phase"); B.lignes(o, S["faire"], xt, y + 19, pl, 27, 17, 11)
    else: o.texte(xt, y + 17, "TRAJECTOIRE", "b", 12.5, B.NOTES["vert"], pl); o.texte(xt, y + 37, "Rien à corriger", "b", 18, B.BLANC, pl)
    LG = 246; plan(o, 0, 89, LG, HS - 89, S, B, al); K = S["cases"]; hc = (HS - 89 - 5 * (len(K) - 1)) / len(K); f = min(1, hc / 55.7); X_ = [(k["note"], i) for i, k in enumerate(K) if k["faute"]]; pi = min(X_)[1] if X_ else None
    for i, k in enumerate(K):
        y0 = 89 + i * (hc + 5); r = k["faute"] and i == pi; c = B.NOTES["vert"] if not k["faute"] else B.BLANC if r else B.coul(k["note"]); o.boite(LG + 5, y0, WS, y0 + hc, 15, (206, 32, 50, 255) if r else B.VERRE, None if r else c, 2.2); xm = (LG + 5 + WS) / 2; pl_ = WS - LG - 25
        if hc < 45:
            o.texte(LG + 15, y0 + hc / 2 - 1.5, k["titre"], "b", 11.5, c, pl_ * .55, "ls", role="phase"); o.texte(WS - 10, y0 + hc / 2 - .5, k["gros"], "n", 14, B.BLANC if r else c, pl_ * .45, "rs"); o.texte(xm, y0 + hc / 2 + 12, k["petit"], "s", 12, B.BLANC if r else B.GRIS, pl_ + 6, "ms", 0.72); continue
        if hc < 46:
            o.texte(LG + 15, y0 + hc * .44, k["titre"], "b", 11.5, c, 60, "ls", role="phase"); o.texte(WS - 10, y0 + hc * .46, k["gros"], "n", 15, B.BLANC if r else c, 66, "rs", 0.5); o.texte(xm, y0 + hc * .86, k["petit"], "s", 12, B.BLANC if r else B.GRIS, pl_ + 6, "ms", 0.72); continue
        if hc < 50: o.texte(LG + 15, y0 + hc * .46, k["titre"], "b", 11, c, 66, "ls", role="phase"); o.texte(WS - 11, y0 + hc * .46, k["gros"], "n", 15, B.BLANC if k["faute"] else c, 62, "rs", 0.5); o.texte(xm, y0 + hc * .86, k["petit"], "s", 12, B.BLANC if r else B.GRIS, pl_ + 6, "ms", 0.72); continue
        o.texte(xm, y0 + 15.5 * f, k["titre"], "b", 11.5, c, pl_, "ms", role="phase"); o.texte(xm, y0 + 36 * f, k["gros"], "n", 19 * f, B.BLANC if k["faute"] else c, pl_, "ms", 0.5); o.texte(xm, y0 + 50 * f, k["petit"], "s", 12.5, B.BLANC if r else B.GRIS, pl_ + 6, "ms", 0.72)
    return o
def droite(p, parle, u, B, icone, WS, HS):
    S = p["specialite"]; o = B.Outil(u, WS, HS); B.etiquette(o, WS, False, S["titre_panneau"], numeros(S, S["titre_panneau"]), parle); al = not p.get("_eteint"); q = S.get("faute"); n = S.get("note")
    plan(o, 130, 36, WS - 130, 165, S, B, al, (q["moment"], q["gros"], q["petit"]) if q else None); o.boite(0, 164, 125, 201, 15, B.coul(n) if n is not None else B.VERRE)
    if n is not None: o.texte(30, 191.5, str(n), "n", 23, B.NOIR, 48, "ms", 0.5, "note"); o.texte(60, 180, "dernière", "b", 12, B.NOIR, 58); o.texte(60, 193, "fois", "b", 12, B.NOIR, 58)
    else: o.texte(62, 188, "1er passage", "b", 15, B.BLANC, 110, "ms")
    y = 206; o.boite(0, y, WS, HS, 18, B.VERRE, B.JAUNE, 2.2); icone(o, "trajectoire", 27, y + 30, 12, B.JAUNE, B); o.texte(50, y + 17, "ENCHAÎNEMENT À %d CORDES" % S["n"], "b", 12.5, B.JAUNE, WS - 64, role="phase"); B.lignes(o, S["consigne"], 50, y + 18, WS - 64, 37, 22, 13)
    return o
