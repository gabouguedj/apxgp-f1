# -*- coding: utf-8 -*-
'LES TRACÉS .'
import json, math, os, sys, threading, time
from PIL import Image
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI); COACH = os.path.join(RAC, "coach"); [sys.path.insert(0, x) for x in (COACH, ICI) if x not in sys.path]
import bulle_virage as B, a_l_ecran as E, styles_panneaux as ST, soleil
JEU = "AssettoCorsaEVO.exe"; REGLAGES = os.path.join(ICI, "traces_reglages.json"); LIGNE = os.path.join(ICI, "ligne_droite.json"); MEMOIRE = os.path.join(ICI, "traces_memoire")

R = {"actif": True, "gauche": True, "droite": True, "ligne": True, "bord": 14, "haut": None, "reste_s": 16.0, "ligne_reste_s": 9.0}
WT_, HT, WLD, HLD = 384, 284, 384, 158
def haut_de(sh, u0, t): return int(R["haut"] * u0) if R["haut"] is not None else int(B.R["haut"] * sh) + int((B.HL * t + 6) * u0)
LENT = ((5, (52, 226, 124)), (12, (255, 226, 60)), (25, (255, 150, 40)), (999, (255, 48, 66))); VITE = (190, 90, 255); PISTE, BORD, HERBE = (52, 57, 72), (150, 158, 180), (17, 20, 27); IA, TRAJ = (120, 214, 255), (255, 60, 78); ENCRE = (10, 12, 18)
AUTRES = ("freinage", "rapports", "gaz", "proprete"); PASF = 3.5; LP = 40.0
def js(p, d=None):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d
def coul_v(e): return VITE if e < -6 else next(c for m, c in LENT if e < m)
class Circuit:
    """La ligne de l'IA tous les 5 m, recalée sur la ligne de départ, et les repères de chaque virage."""
    def __init__(s, c):
        D = os.path.join(RAC, "circuits", c); T = js(os.path.join(D, "TOUR_IA100.json")); q = T["telemetrie"]; s.nom = c; s.L = T["longueur_m"]; s.d = js(os.path.join(D, "CALAGE_LIGNE.json"))["decalage_m"]; s.X, s.Z, s.V, s.G = q["x"], q["z"], q["vitesse_kmh"], q["rapport_affiche"]; s.n = len(s.X)
        import courbes as CO; I = js(os.path.join(D, "IDEAL_VIRAGES.json")); s.F = {f["nom"]: f for f in I["virages"]}; s.K = CO.lire(D); s.LI = (js(os.path.join(D, "LIGNES_IA.json"), {}) or {}).get("lignes") or []; s.a = {n: CO.fenetre(f, I["longueur_m"])[0] for n, f in s.F.items()}
        import place_piste as PP; s.sens = {n: PP.sens(k) for n, k in s.K.items()}
    def i(s, p): return int(round(((p * s.L - s.d) % s.L) / s.L * s.n))

def phrase_m(x): return ("%.1f" % x).replace(".", ",").replace(",0", "") + " m"
def fautes(C, nom, a):
    """[{n : 1 à 3, quoi, k : rang tous les 5 m, texte, court, c : couleur, poids}]"""
    K = C.K[nom]; mq = K["marques"]; e = a.get("ecarts") or []; v = a.get("courbe_v") or []; out = []; D = a.get("defauts") or []; P = {"entree": mq["tourne"], "corde": mq["corde"], "sortie": mq["sortie"]}; N = {"entree": "Entrée", "corde": "Corde", "sortie": "Sortie"}
    import place_piste as PP
    M = {mo: x for mo, x in (PP.mesures(e, mq) if e else {}).items() if x is not None}; pi = max(M, key=lambda m: abs(M[m])) if M else None
    T = {("entree", 1): ("%s trop large", "élargis moins"), ("entree", -1): ("élargis de %s", ""), ("corde", 1): ("passe %s plus près", ""), ("corde", -1): ("%s trop coupée", ""), ("sortie", -1): ("%s de piste oubliés", ""), ("sortie", 1): ("%s trop large", "")}
    if pi and abs(M[pi]) >= .9: t = "%s : %s" % (N[pi], T[pi, 1 if M[pi] > 0 else -1][0] % phrase_m(abs(M[pi]))); out.append({"n": 1, "quoi": "trajectoire", "k": P[pi], "texte": t, "c": TRAJ, "poids": abs(M[pi]) * 12})
    else:
        d = next((d for d in D if d.get("sujet") == "trajectoire"), None)
        if d: out.append({"n": 1, "quoi": "trajectoire", "k": P[d["moment"]], "texte": "%s : %s" % (N[d["moment"]], mot(d)), "c": TRAJ, "poids": 100 - (d.get("note") or 60)})
    if v:
        L = [(K["v"][i] - v[i], i) for i in range(int(mq["frein"]), min(len(v), int(mq["sortie"]) + 1)) if v[i] is not None]
        if L:
            x, i = max(L); w, j = min(L); f1 = (mq["tourne"] + mq["corde"]) / 2; f2 = (mq["corde"] + mq["sortie"]) / 2; ph = lambda i: "entree" if i < f1 else "corde" if i < f2 else "sortie"
            if x >= 8: out.append({"n": 2, "quoi": "vitesse", "k": i, "texte": "%s : %d km/h trop lent" % (N[ph(i)], round(x)), "c": coul_v(x), "poids": x * 1.6})
            elif w < -8: out.append({"n": 2, "quoi": "vitesse", "k": j, "texte": "%s : %d km/h trop vite" % (N[ph(j)], round(-w)), "c": VITE, "poids": -w})
    d = next((d for d in sorted(D, key=lambda d: d.get("note") or 60) if d.get("sujet") in AUTRES and (d.get("note") or 60) < 85), None)
    if d: out.append({"n": 3, "quoi": d["sujet"], "k": mq["frein"] if d["moment"] == "entree" and d["sujet"] == "freinage" else P[d["moment"]], "texte": "%s : %s" % (N[d["moment"]], mot(d)), "c": (255, 212, 0), "poids": 100 - (d.get("note") or 60)})
    return out
def mot(d):
    try: import parlotte as PA; t = PA.RAFALE.get(d["code"]) or d["code"].replace("_", " ")
    except Exception: t = d.get("code", "").replace("_", " ")
    v = d.get("valeur"); return t + (" de %d m" % round(abs(v)) if d.get("unite") == "m" and v and d["code"] in ("frein_tot", "frein_tard", "leve_tot", "gaz_tard", "corde_tot", "corde_tard", "braquage_tot", "braquage_tard") else "")
def conseils(C, nom):
    """Jamais passé ici : ce que fait l'IA."""
    K = C.K[nom]; mq = K["marques"]; k = lambda m: min(len(K["v"]) - 1, int(round(mq[m]))); r = lambda g: "%d%s" % (g, "re" if g == 1 else "e"); return [{"n": 1, "quoi": "freinage", "k": mq["frein"], "texte": "Freine à %d m de la corde" % round((mq["corde"] - mq["frein"]) * 5), "c": (255, 150, 40), "poids": 1}, {"n": 2, "quoi": "vitesse", "k": mq["corde"], "texte": "Corde : %s, %d km/h" % (r(K["rapport"][k("corde")]), round(K["v"][k("corde")])), "c": IA, "poids": 1}, {"n": 3, "quoi": "rapports", "k": mq["sortie"], "texte": "Sortie : %s, %d km/h" % (r(K["rapport"][k("sortie")]), round(K["v"][k("sortie")])), "c": (52, 226, 124), "poids": 1}]
def nomc(n, C):
    """Le nom court d'un virage : « V12 », « Druids », « Paddock » pour « Paddock Hill Bend », « Mercedes 2 », « Hôtel » pour « Virage de l'Hôtel » ; « V7 » quand le premier mot ne dit rien."""
    k = B.court(n)
    for d in ("Virage de l'", "Virage du ", "Virage de la ", "Virage des ", "Virage de "):
        if k.startswith(d): k = k[len(d):]; break
    q = k.split(" "); f = C.F.get(n) or {}
    if len(k) <= 9 or (k[0] == "V" and k[1:2].isdigit()): return k
    if len(q[0]) >= 4 and q[0] not in ("Variante", "Virage", "Virages", "Double", "Grande", "Curva", "Courbe", "Curve"): return q[0][:11] + (" " + q[-1] if q[-1].isdigit() else "")
    return "V%s" % f["numero"] if f.get("numero") else k

COURT = {"Sorti trop lentement du virage d'avant.": "Sortie d'avant trop lente"}

def plan(C, V, u, cote="gauche", journal=False):
    """V : [{nom, a : l'analyse de son passage ou None, etat : « passé », « prévu » }], un virage ou une suite. cote : gauche (passé) ou droite (à venir)."""
    o = B.Outil(u, WT_, HT); w, h = WT_, HT; avant = cote == "droite"; N = [x["nom"] for x in V]; seul = len(V) == 1; K_ = [nomc(n, C) for n in N]; titre = N[0] if seul else "Virages " + " + ".join(k[1:] for k in K_) if all(k[0] == "V" and k[1:2].isdigit() for k in K_) else " + ".join(K_)
    o.boite(0, 0, w, h, 20, HERBE + (240,), B.BLEU if avant else B.IVOIRE, 2.0); o.boite(8, 8, w - 8, 34, 9, (B.BLEU if avant else B.IVOIRE) + (255,)); no = [x["a"].get("note") for x in V if x.get("a") and x["a"].get("note") is not None]; pl = w - 32
    if no and (seul or not avant): nn = round(sum(no) / len(no)); o.boite(w - 58, 10, w - 10, 32, 8, B.coul(nn) + (255,)); o.texte(w - 34, 28, str(nn), "b", 21, ENCRE, 44, "ms", role="note"); pl -= 58
    if not seul and o.larg(titre.upper(), "b", 13) > pl and all(C.F[n].get("numero") for n in N if n in C.F): titre = "Virages " + " + ".join(str(C.F[n]["numero"]) for n in N if n in C.F)
    sous = o.larg(titre.upper(), "b", 20) + 100 <= pl; lt = o.texte(18, 28, titre.upper(), "b", 20, ENCRE, pl, "ls", .6, "nom")
    if sous: o.texte(18 + lt + 9, 27, ("ton dernier passage" if no else "ce que fait l'IA") if avant else "ta trajectoire", "s", 13, (40, 46, 60), pl - lt - 10, "ls", .7)
    nf = (len(fautes(C, N[0], V[0]["a"])) if V[0].get("a") else 3 if avant else 1) if seul and N[0] in C.K else len(V); hb = 26 * max(1, nf) + 6; bx, by, bw, bh = 8, 38, w - 16, h - 38 - hb - 4
    if any(n not in C.K for n in N): return (o.rendre(), o.J) if journal else o.rendre()
    p0 = C.F[N[0]]["entree"]["npos_freinage"] - 8 / C.L; p1 = C.F[N[-1]]["sortie"]["npos"] + 14 / C.L; n = int(((p1 - p0) % 1.0) * C.L / 5) + 1; i0 = C.i(p0); I = [(i0 + k) % C.n for k in range(n)]; T0 = [(C.X[i], C.Z[i]) for i in I]
    a = math.atan2(T0[3][1] - T0[0][1], T0[3][0] - T0[0][0]); best = None
    for r in [-math.pi / 2 - a + q * math.pi / 12 for q in range(-5, 6)]:
        c_, s_ = math.cos(r), math.sin(r); Q = [((x - T0[0][0]) * c_ - (z - T0[0][1]) * s_, (x - T0[0][0]) * s_ + (z - T0[0][1]) * c_) for x, z in T0]; xs, ys = [q[0] for q in Q], [q[1] for q in Q]; e = min((bw - 70) / max(1, max(xs) - min(xs)), (bh - 50) / max(1, max(ys) - min(ys))); z = e * (1 - .075 * abs((r + math.pi / 2 + a) / (math.pi / 12)))
        if best is None or z > best[0]: best = (z, e, Q, min(xs), max(xs), min(ys), max(ys))
    _, e, Q, x0, x1, y0, y1 = best; e = min(e, 2.6); ox, oy = bx + (bw - (x1 - x0) * e) / 2 - x0 * e, by + (bh - (y1 - y0) * e) / 2 - y0 * e; T = [(ox + q[0] * e, oy + q[1] * e) for q in Q]; lp = LP if n < 60 else max(20.0, LP * 60 / n); pas = PASF * lp / LP
    def norm(T):
        S = []
        for k in range(n): A_, B_ = T[max(0, k - 2)], T[min(n - 1, k + 2)]; g = math.hypot(B_[0] - A_[0], B_[1] - A_[1]) or 1; S.append(((B_[1] - A_[1]) / g, -(B_[0] - A_[0]) / g))
        return S
    U = norm(T); rg = lambda p: ((p - p0 + .4) % 1.0 - .4) * C.L / 5; tours = []
    for nom in N:
        f = C.F[nom]; mq = C.K[nom]["marques"]; b0 = rg(C.a[nom]); kt, kc, ks = (b0 + mq[m] for m in ("tourne", "corde", "sortie")); kt = min(kt, kc - 2); ks = max(ks, kc + 2); A_, M_, B_ = T[max(0, int(kc) - 5)], T[max(0, min(n - 1, int(kc)))], T[min(n - 1, int(kc) + 5)]; dehors = 1 if (M_[0] - A_[0]) * (B_[1] - M_[1]) - (M_[1] - A_[1]) * (B_[0] - M_[0]) > 0 else -1; tours.append((b0, kt, kc, ks, dehors))
    d2 = lp / 2 - lp * .16; C_ = []
    for k in range(n):
        q = next((t for t in tours if k <= t[3]), tours[-1]); b0, kt, kc, ks, dh = q; j = tours.index(q); z = -1.0
        if k <= kt:
            z = -1.0 * dh
            if j and tours[j - 1][4] != dh: ka = tours[j - 1][3]; w_ = max(0, min(1, (k - ka) / max(1, kt - ka))); z = -tours[j - 1][4] * (1 - w_) - dh * w_
        elif k <= kc: z = -math.cos(math.pi * (k - kt) / max(1, kc - kt)) * dh
        elif k <= ks: z = math.cos(math.pi * (k - kc) / max(1, ks - kc)) * dh
        else: z = -1.0 * dh
        C_.append(z * d2)
    M = [(T[k][0] + U[k][0] * C_[k], T[k][1] + U[k][1] * C_[k]) for k in range(n)]
    for _ in range(4): M = [M[0]] + [tuple(sum(M[max(0, min(n - 1, k + q))][z] for q in (-2, -1, 0, 1, 2)) / 5 for z in (0, 1)) for k in range(1, n - 1)] + [M[-1]]
    UM = norm(M); bd = lambda k, z: (M[k][0] + UM[k][0] * z, M[k][1] + UM[k][1] * z)
    def ruban(c, l, ka=0, kb=n - 1):
        for k in range(ka, kb): o.poly(c, *bd(k, l / 2), *bd(k + 1, l / 2), *bd(k + 1, -l / 2), *bd(k, -l / 2))
        o.trait([bd(k, l / 2 - .5) for k in range(ka, kb + 1)], c, 1.2, False); o.trait([bd(k, -l / 2 + .5) for k in range(ka, kb + 1)], c, 1.2, False)
    o.brut = not ST.T.get("papier")
    ruban(BORD, lp + 5); ruban(PISTE, lp)
    for b0, kt, kc, ks, dh in tours:
        for kk, z in ((kc, -dh), (ks, dh)):
            for q, k in enumerate(range(max(0, int(kk) - 3), min(n - 1, int(kk) + 3))): o.trait([bd(k, z * (lp / 2 + 1)), bd(k + 1, z * (lp / 2 + 1))], (232, 38, 58) if q % 2 else (255, 255, 255), 5.0, False)

    J = []
    for x, (b0, kt, kc, ks, dh) in zip(V, tours):
        a_ = x.get("a") or {}; ec, vt, K = a_.get("ecarts") or [], a_.get("courbe_v") or [], C.K[x["nom"]]; S = []
        for i, q in enumerate(ec):
            k = b0 + i
            if q is None or not 0 <= k < n - 1 or (S and k <= S[-1][0]): continue
            ka = int(k); g = k - ka; z = max(-lp * .62, min(lp * .62, q * pas)) * dh; X_ = T[ka][0] + (T[ka + 1][0] - T[ka][0]) * g; Y_ = T[ka][1] + (T[ka + 1][1] - T[ka][1]) * g; vi = (K["v"][i] - vt[i]) if i < len(vt) and vt[i] is not None else None; S.append((k, X_ + U[ka][0] * z, Y_ + U[ka][1] * z, X_, Y_, vi, abs(q)))
        for p, q in zip(S, S[1:]):
            if max(p[6], q[6]) >= .9: o.poly((150, 30, 48), p[1], p[2], q[1], q[2], q[3], q[4], p[3], p[4])
        J.append(S)
    o.trait(T, (24, 60, 84), 7.0); o.trait(T, IA, 3.4)
    for S in J:
        if len(S) > 1: o.trait([(p[1], p[2]) for p in S], ENCRE, 9.0); [o.trait([(p[1], p[2]), (q[1], q[2])], coul_v(q[5]) if q[5] is not None else (255, 226, 60), 5.4) for p, q in zip(S, S[1:])]
    A0, A1 = T[0], T[min(n - 1, 2)]; g = math.hypot(A1[0] - A0[0], A1[1] - A0[1]) or 1; dx, dy = (A1[0] - A0[0]) / g, (A1[1] - A0[1]) / g; D0, D1 = T[-1], T[-3]; g = math.hypot(D0[0] - D1[0], D0[1] - D1[1]) or 1; fx, fy = (D0[0] - D1[0]) / g, (D0[1] - D1[1]) / g; o.poly(IA, D0[0] + fx * 12, D0[1] + fy * 12, D0[0] - fy * 8, D0[1] + fx * 8, D0[0] + fy * 8, D0[1] - fx * 8)
    o.brut = False

    L = []; yb = h - hb + 2; pris = []
    for x, t in zip(V, tours):
        F = fautes(C, x["nom"], x["a"]) if x.get("a") else conseils(C, x["nom"]) if avant else []
        F = sorted(F, key=lambda f: f["n"]) if seul else sorted(F, key=lambda f: -f["poids"])[:1]; L.append((x, t, F))
    def pastille(k, txt, c):
        k = max(0, min(n - 1, int(round(k)))); r_ = 11.5; best = None
        for dist in (lp / 2 + 17, lp / 2 + 28, lp / 2 + 42):
            for z in (1, -1):
                for av in (0, 3, -3, 6, -6):
                    kk = max(0, min(n - 1, k + av)); X_, Y_ = bd(kk, z * dist); X_ = max(bx + r_, min(bx + bw - r_, X_)); Y_ = max(by + r_, min(by + bh - r_, Y_)); c_ = dist * .3 + abs(av) * 2 + 300 * sum(math.hypot(X_ - a, Y_ - b) < 26 for a, b in pris) + 200 * (min(math.hypot(X_ - m[0], Y_ - m[1]) for m in M) < lp / 2 + r_)
                    if best is None or c_ < best[0]: best = (c_, X_, Y_)
        _, X_, Y_ = best; pris.append((X_, Y_)); o.trait([T[k], (X_, Y_)], c, 2.4); c = ST.coul(c); o.brut = True; o.rond(*T[k], 5, (255, 255, 255), ENCRE, 1.6); o.rond(X_, Y_, r_, c, ENCRE, 2.0); o.brut = False; o.q.append((X_ * o.k, (Y_ + 6.6) * o.k, txt, "b", int(18 * o.k), ENCRE, "ms"))
    for r_, (x, t, F) in enumerate(L):
        rangs = [(f, i_ + 1) for i_, f in enumerate(F)] if seul else [(F[0] if F else None, r_ + 1)]
        if seul and not rangs: rangs = [(None, 0)]
        for q, (f, num) in enumerate(rangs):
            y = yb + 26 * (q if seul else r_); c = f["c"] if f else B.NOTES["vert"] if x.get("a") else B.GRIS
            if f: pastille(t[0] + f["k"], str(num), c)
            o.boite(8, y, w - 8, y + 23, 8, (30, 34, 45, 255)); o.boite(8, y, 34, y + 23, 8, c + (255,)); o.texte(21, y + 18, str(num) if f else "OK" if x.get("a") else "·", "b", 18 if f else 13, ENCRE, 24, "ms")
            txt = f["texte"] if f else "Propre, continue" if x.get("a") else "à venir"; txt = txt if seul else "%s, %s" % (nomc(x["nom"], C), txt[:1].lower() + txt[1:])
            o.texte(42, y + 17.5, txt, "b", 18, B.BLANC if f or x.get("a") else B.GRIS, w - 56, "ls", .62, "reproche")
    return (o.rendre(), o.J) if journal else o.rendre()

def ligne(C, x, P, u, bilan=None, avant=None, journal=False, npos=None):
    """x : la ligne (LIGNES_IA.json) ; P : ses mesures [(part de 0 à 1, km/h, rapport, drs permis, drs ouvert)] ; bilan : une fois finie ; avant : le bilan du passage d'avant."""
    o = B.Outil(u, WLD, HLD); w, h = WLD, HLD; n = bilan.get("note") if bilan else None; f = (bilan or {}).get("causes") or []; mal = bool(bilan and f and (bilan.get("ecart_s") or 0) >= .1); o.boite(0, 0, w, h, 20, HERBE + (240,), (B.coul(n) if n is not None else B.GRIS) if bilan else B.JAUNE, 2.0)
    q = [z.strip().replace("Virage ", "V") for z in x["nom"].split("→")]; t = " > ".join(q) if len(" > ".join(q)) < 26 else "%s m" % x["metres"]; o.boite(8, 8, w - 8, 33, 9, B.JAUNE + (255,)); o.texte(18, 27.5, "LIGNE DROITE", "b", 19, ENCRE, 140); l = o.larg("LIGNE DROITE", "b", 19); o.texte(28 + l, 27, "%s, %d m" % (t, x["metres"]) if ">" in t else t, "s", 14, (60, 50, 0), w - l - (100 if bilan else 46), "ls", .7)
    if n is not None: o.boite(w - 58, 10, w - 10, 31, 8, B.coul(n) + (255,)); o.texte(w - 34, 27.5, str(n), "b", 21, ENCRE, 44, "ms", role="note")
    gx, gy, gw, gh = 12, 40, w - 24, 72; m = int(x["metres"] / 5); I = [C.i(x["a"] + k * 5 / C.L) % C.n for k in range(m + 1)]; vi = [C.V[i] for i in I]; hi = max(vi + [p[1] for p in P]) + 8; lo = min(vi + [p[1] for p in P]) - 14; Xx = lambda z: gx + gw * max(0, min(1, z)); Yy = lambda v: gy + gh - 6 - (gh - 14) * (v - lo) / max(1, hi - lo)
    o.boite(gx - 4, gy - 3, gx + gw + 4, gy + gh, 8, (24, 28, 38, 255)); S = [(Xx(k / m), Yy(v)) for k, v in enumerate(vi)]
    for a, b in zip(S, S[1:]): o.rect(a[0], min(a[1], b[1]), b[0] + .4, gy + gh - 6, (28, 62, 84, 255))
    o.brut = not ST.T.get("papier")
    for z in (.25, .5, .75): o.trait([(Xx(z), gy), (Xx(z), gy + gh - 7)], (52, 60, 78), 1.0, False)
    o.trait(S, IA, 2.6); ia = lambda z: vi[max(0, min(m, int(round(z * m))))]
    if len(P) > 1:
        Q = [(Xx(p[0]), Yy(p[1])) for p in P]; o.trait(Q, ENCRE, 7.5); [o.trait([a, b], coul_v(ia(p[0]) - p[1]), 4.6) for a, b, p in zip(Q, Q[1:], P[1:])]
        for a, b in zip(P, P[1:]):
            if b[3] or b[4]: o.rect(Xx(a[0]), gy + gh - 6, Xx(b[0]) + .5, gy + gh - 1, ((52, 226, 124) if b[4] else (112, 120, 140)) + (255,))
        if not bilan: o.rond(*Q[-1], 6.5, (255, 255, 255), ENCRE, 2.0)
    o.brut = False; der = -99
    for a, b in zip(P, P[1:]):
        if b[2] > a[2] >= 1 and Xx(b[0]) - der > 24: der = Xx(b[0]); y = max(gy + 12, Yy(b[1]) - 13); y = y if y > gy + 13 else Yy(b[1]) + 15; vd = next((r["verdict"] for r in (bilan or {}).get("rapports") or [] if r["vers"] == b[2]), None); c = (255, 150, 40) if vd else (52, 226, 124) if bilan else (232, 236, 246); o.rond(der, y, 9.5, c, ENCRE, 1.4); o.q.append((der * o.k, (y + 5.2) * o.k, str(b[2]), "b", int(15 * o.k), ENCRE, "ms"))
    y = 118
    if bilan:
        t = (COURT.get(f[0]["dit"], f[0]["dit"]).rstrip(".") if f else "Rien à corriger") if mal else "Propre, continue"; e = bilan.get("ecart_s"); o.boite(8, y, w - 8, h - 8, 10, (B.ALERTE if mal and (n or 0) < 70 else (58, 14, 24) if mal else (10, 58, 34)) + (255,), B.NOTES["rouge"] if mal else B.NOTES["vert"], 1.6)
        le = 0
        if e is not None: s_ = ("+" if e > 0 else "−") + ("%.2f" % abs(e)).replace(".", ",") + " s"; le = o.larg(s_, "b", 21) + 14; o.texte(w - 18, y + 22.5, s_, "b", 21, B.BLANC, le, "rs", role="ecart")
        o.texte(18, y + 22, t, "b", 20, B.BLANC, w - 44 - le, "ls", .62, "reproche")
    else:
        p = P[-1] if P else None; r = next((c.get("rappel") or c["dit"] for c in (avant or {}).get("causes") or []), None); d = round(ia(p[0]) - p[1]) if p else 0; c = coul_v(d) if p else B.GRIS; o.boite(8, y, w - 8, h - 8, 10, (30, 34, 45, 255)); o.boite(8, y, 104, h - 8, 10, c + (255,)); o.texte(56, y + 23, "–" if not p else "%s%d km/h" % ("−" if d > 0 else "+", abs(d)) if abs(d) > 2 else "PARFAIT", "b", 19, ENCRE, 88, "ms", .7, "direct"); o.texte(114, y + 22, r.rstrip(".") if r else "Pied au plancher", "b", 19, B.JAUNE if r else B.BLANC, w - 134, "ls", .6, "rappel")
    return (o.rendre(), o.J) if journal else o.rendre()

class Cerveau:
    def __init__(s, memoire=MEMOIRE, circuit=None): s.C = None; s.dos = memoire; s.vu = 0; s.der = {}; s.g = None; s.d = None; s.lg = None; s.P = []; s.bil = {}; s.t_g = s.t_l = -99.0; s.suite = []; s.fixe = circuit; s.cle_d = None; s.pan = set(); s.vl = 0.0
    def circuit(s, c):
        if not c or (s.C and s.C.nom == c) or c in s.pan: return
        try: s.C = Circuit(c); s.der = js(os.path.join(s.dos, c + ".json"), {}) or {}; s.g = s.d = s.lg = s.cle_d = None; s.P = []; s.bil = {}
        except Exception as x: s.pan.add(c); s.C = None; journal("circuit %s : %r" % (c, x))
    def recevoir(s, m, t):
        """Un message de a_l_ecran.json."""
        if m["id"] <= s.vu and not (m["id"] == s.vu): return
        s.vu = max(s.vu, m["id"]); a = m.get("arbre")
        if m.get("genre") != "apres" or not s.C or m.get("virage") not in s.C.K or not a or not a.get("ecarts"): return
        n = m["virage"]; r = {k: a.get(k) for k in ("ecarts", "courbe_v", "defauts", "note")}
        if s.der.get(n) == r: return
        s.der[n] = r; su = m.get("suite") or [n]; su = [x for x in su if x in s.C.K][:3] or [n]; su = su if n in su else [n]; j = su.index(n); s.g = [{"nom": x, "a": s.der.get(x) if i <= j else None} for i, x in enumerate(su)]; s.t_g = t; s.cle_d = None
        try: os.makedirs(s.dos, exist_ok=True); p = os.path.join(s.dos, s.C.nom + ".json"); json.dump(s.der, open(p + ".part", "w", encoding="utf-8")); os.replace(p + ".part", p)
        except OSError: pass
    def prochain(s, p):
        """Le virage qui arrive, et ceux de sa suite."""
        if not s.C or not p or p.get("specialite"): s.d = None; s.cle_d = None; return
        N = [x for x in [p.get("virage")] + [z["virage"] for z in p.get("suite") or []] if x in s.C.K][:3]; c = tuple(N)
        if c != s.cle_d: s.cle_d = c; s.d = [{"nom": x, "a": s.der.get(x)} for x in N] or None
    def route(s, t, npos, v, g, permis, ouvert):
        """La ligne droite, en direct."""
        if not s.C: return
        for x in s.C.LI:
            z = (npos - x["a"]) % 1.0 / (x["b"] - x["a"])
            if z < 1:
                if s.lg is not x: s.lg = x; s.P = []; s.bil.pop("fini", None)
                if v < 40: return
                if s.P and z < s.P[-1][0] - .02: s.P = []
                if not s.P or z - s.P[-1][0] > .004: s.P.append((z, v, g, permis, ouvert)); s.t_l = t
                return
    def bilan(s, b, t):
        if s.lg and b.get("ligne") == s.lg["id"]: s.bil[b["ligne"]] = b; s.bil["fini"] = b; s.t_l = t
    def vue(s, t):
        """(tracé de gauche, tracé de droite, ligne) : None = rien."""
        L = None
        if s.lg and s.P: f = s.bil.get("fini"); L = (s.lg, s.P, f, s.bil.get(s.lg["id"]) if not f else None) if t - s.t_l < (R["ligne_reste_s"] if f else 1.5) else None
        return s.g if s.g and t - s.t_g < R["reste_s"] else None, s.d, L
def journal(x):
    try: open(os.path.join(ICI, "traces.log"), "a", encoding="utf-8").write(time.strftime("%d/%m %H:%M:%S ") + x + "\n")
    except Exception: pass
def main(mode="vrai", arg=None):
    import ctypes as C, subprocess
    from ctypes import wintypes as WT
    U, K, G = C.WinDLL("user32", use_last_error=True), C.WinDLL("kernel32", use_last_error=True), C.WinDLL("gdi32"); P = C.c_void_p; LR = C.c_ssize_t; PROC = C.WINFUNCTYPE(LR, P, C.c_uint, C.c_size_t, LR); faux = mode != "vrai"
    class WC_(C.Structure): _fields_ = [("cb", C.c_uint), ("style", C.c_uint), ("proc", PROC), ("a", C.c_int), ("b", C.c_int), ("inst", P), ("ico", P), ("cur", P), ("br", P), ("menu", WT.LPCWSTR), ("nom", WT.LPCWSTR), ("ico2", P)]
    class BH(C.Structure): _fields_ = [("sz", WT.DWORD), ("w", C.c_long), ("h", C.c_long), ("pl", WT.WORD), ("bits", WT.WORD), ("comp", WT.DWORD), ("si", WT.DWORD), ("x", C.c_long), ("y", C.c_long), ("u", WT.DWORD), ("i", WT.DWORD)]
    class BF(C.Structure): _fields_ = [("op", C.c_ubyte), ("fl", C.c_ubyte), ("a", C.c_ubyte), ("af", C.c_ubyte)]
    for f, r, a in ((K.CreateMutexW, P, [P, WT.BOOL, WT.LPCWSTR]), (K.GetModuleHandleW, P, [WT.LPCWSTR]), (K.OpenProcess, P, [WT.DWORD, WT.BOOL, WT.DWORD]), (K.CloseHandle, WT.BOOL, [P]), (K.QueryFullProcessImageNameW, WT.BOOL, [P, WT.DWORD, WT.LPWSTR, C.POINTER(WT.DWORD)]), (U.RegisterClassExW, WT.ATOM, [P]), (U.CreateWindowExW, P, [WT.DWORD, WT.LPCWSTR, WT.LPCWSTR, WT.DWORD, C.c_int, C.c_int, C.c_int, C.c_int, P, P, P, P]),
                    (U.DefWindowProcW, LR, [P, C.c_uint, C.c_size_t, LR]), (U.GetDC, P, [P]), (G.CreateCompatibleDC, P, [P]), (G.CreateDIBSection, P, [P, P, C.c_uint, P, P, WT.DWORD]), (G.SelectObject, P, [P, P]), (G.DeleteObject, WT.BOOL, [P]), (U.UpdateLayeredWindow, WT.BOOL, [P, P, P, P, P, P, WT.DWORD, P, WT.DWORD]), (U.ShowWindow, WT.BOOL, [P, C.c_int]), (U.SetWindowPos, WT.BOOL, [P, P, C.c_int, C.c_int, C.c_int, C.c_int, C.c_uint]),
                    (U.PeekMessageW, WT.BOOL, [P, P, C.c_uint, C.c_uint, C.c_uint]), (U.DispatchMessageW, LR, [P]), (U.GetWindowRect, WT.BOOL, [P, P]), (U.GetWindowLongPtrW, LR, [P, C.c_int]), (U.GetForegroundWindow, P, []), (U.GetWindowThreadProcessId, WT.DWORD, [P, C.POINTER(WT.DWORD)]), (U.CreateDesktopW, P, [WT.LPCWSTR, P, P, WT.DWORD, WT.DWORD, P]), (U.SetThreadDesktop, WT.BOOL, [P])): f.restype, f.argtypes = r, a
    if mode == "essai":
        h = U.CreateDesktopW("ACE_traces_%d" % os.getpid(), None, None, 0, 0x10000000, None)
        if not h or not U.SetThreadDesktop(h): raise SystemExit("bureau invisible impossible : essai abandonné, rien affiché")
    elif not faux:
        verrou = K.CreateMutexW(None, False, "Atelier_ACE_traces")
        if not verrou or C.get_last_error() == 183: return
    try: C.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    S = {"jeu": time.time(), "fin": False, "m1": 0, "m2": 0, "m3": 0, "tv": 0.0, "voir": faux, "etat": 0.0, "err": 0.0}
    def guetter():
        while not S["fin"]:
            try:
                if __import__("jeu_vivant").ouvert(): S["jeu"] = time.time()
            except Exception: pass
            if time.time() - S["jeu"] > 180: S["fin"] = True; return
            time.sleep(12)
    if not faux: threading.Thread(target=guetter, daemon=True).start()
    sw, sh = U.GetSystemMetrics(0), U.GetSystemMetrics(1); u0 = sh / 1080.0; inst = K.GetModuleHandleW(None); proc = PROC(lambda h, m, w, l: 3 if m == 0x21 else U.DefWindowProcW(h, m, w, l)); cl = WC_(C.sizeof(WC_), 0, proc, 0, 0, inst, None, None, None, None, "ACE_traces", None); U.RegisterClassExW(C.byref(cl)); ecran = U.GetDC(None); mem = G.CreateCompatibleDC(ecran)
    class Fen:
        """Une fenêtre transparente, qui apparaît et s'efface en fondu."""
        def __init__(s): s.h = U.CreateWindowExW(0x80000 | 0x20 | 0x08000000 | 0x80 | 0x8, "ACE_traces", "", 0x80000000, 0, 0, 1, 1, None, None, inst, None); s.vis = False; s.der = None; s.ne = 0.0; s.im = None
        def poser(s, im, x, y, t):
            if not s.vis: s.ne = t
            a = min(1.0, .15 + (t - s.ne) / .22); cle = (id(im), x, y, int(a * 20))
            if cle == s.der: return
            w, h = im.size; bh = BH(C.sizeof(BH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0); bits = P(); bmp = G.CreateDIBSection(mem, C.byref(bh), 0, C.byref(bits), None, 0); d = im.tobytes("raw", "BGRa"); C.memmove(bits, d, len(d)); old = G.SelectObject(mem, bmp)
            U.UpdateLayeredWindow(s.h, ecran, C.byref(WT.POINT(x, y)), C.byref(WT.SIZE(w, h)), mem, C.byref(WT.POINT(0, 0)), 0, C.byref(BF(0, 0, int(a * 255), 1)), 2); G.SelectObject(mem, old); G.DeleteObject(bmp); s.der = cle; s.im = im
            if not s.vis: ST.dessus(U, s.h, True); s.vis = True
        def cacher(s):
            if s.vis: U.ShowWindow(s.h, 0); s.vis = False; s.der = None
    pr = {"h": None, "r": False}
    def premier():
        h = U.GetForegroundWindow()
        if h != pr["h"]:
            pr.update(h=h, r=False); pid = WT.DWORD(); h and U.GetWindowThreadProcessId(h, C.byref(pid)); q = K.OpenProcess(0x1000, False, pid.value) if pid.value else None
            if q: b = C.create_unicode_buffer(1024); n = WT.DWORD(1024); pr["r"] = bool(K.QueryFullProcessImageNameW(q, 0, b, C.byref(n))) and b.value.lower().endswith("\\" + JEU.lower()); K.CloseHandle(q)
        return pr["r"]
    def lire(ch, cle):
        try:
            mt = os.stat(ch).st_mtime_ns
            if mt == S[cle]: return None
            with open(ch, encoding="utf-8") as fi: j = json.load(fi)
            S[cle] = mt; return j
        except (OSError, ValueError): return None
    fg, fd, fl = Fen(), Fen(), Fen(); X = Cerveau(*((os.path.join(os.environ.get("TEMP", ICI), "ace_traces_essai"), "road_atlanta") if faux else ())); cache = {}; travail = {}; ST.relire(); msg = (C.c_byte * 64)(); t0 = time.time(); D = []; c0 = time.process_time(); joue = faux_tour(X) if faux else None; vus = set(); lt = 0.0; prec = {}
    def image(cle, place, f, attendre=False):
        """L'image, dessinée à part pour ne jamais retarder les autres ; rend None tant qu'elle n'est pas prête."""
        if cle in cache: return cache[cle]
        def g():
            q = time.perf_counter()
            with VERROU:
                av = ST.avec(place)
                try: im = f().convert("RGBa")
                finally: ST.avec(av)
            cache[cle] = im; travail.pop(cle, None); D.append(time.perf_counter() - q); [cache.pop(k, None) for k in list(cache)[:-24]]
        if attendre: g(); return cache[cle]
        if cle not in travail: travail[cle] = threading.Thread(target=g, daemon=True); travail[cle].start()
    if not faux:
        from lecteur_telemetrie import lire_bloc; from structures_acevo import Physique, Graphiques
        try: X.vu = json.load(open(B.FICHIER, encoding="utf-8"))["id"]; S["m3"] = os.stat(LIGNE).st_mtime_ns
        except Exception: pass
    while not S["fin"]:
        t = time.time()
        if faux and t - t0 > (14 if mode == "essai" else float(arg or 20)): break
        try:
            if t - S["tv"] > .3:
                S["tv"] = t; R.update({k: v for k, v in (js(REGLAGES, {}) or {}).items() if k in R}); S["voir"] = faux or bool(R["actif"] and os.path.exists(B.MODE_ACTIF) and premier() and not B.chargement()); S["volet"] = None if faux else ST.volet_ouvert(U)
                if ST.relire(): cache.clear(); [setattr(f, "der", None) for f in (fg, fd, fl)]
                for f in (fg, fd, fl): f.vis and ST.dessus(U, f.h)
            if faux: X.circuit("road_atlanta"); joue(t - t0, t)
            elif S["voir"]:
                if t - S["etat"] > 3: S["etat"] = t; X.circuit((js(os.path.join(ICI, "panneau_etat.json"), {}) or {}).get("dossier"))
                j = lire(B.FICHIER, "m1"); [X.recevoir(m, t) for m in ((j.get("suite") or [j]) if j else []) if t - m["t"] < 20]
                p = lire(B.PROCHAIN, "m2"); p and X.prochain(p); X.tp = t if p else getattr(X, "tp", 0.0); b = lire(LIGNE, "m3"); b and X.bilan(b, t)
                ph, gr = lire_bloc("Local\\acevo_pmf_physics", Physique), lire_bloc("Local\\acevo_pmf_graphics", Graphiques)
                if ph and gr: X.route(t, gr.npos, ph.speed_kmh, ph.gear - 1 if ph.gear > 1 else (X.P[-1][2] if X.P else 1), bool(gr.is_drs_available), bool(gr.electronics.is_drs_open) or ph.drs > 0)
                if t - X.tp > 3: X.d = None; X.cle_d = None
            g, d, l = X.vue(t) if S["voir"] and X.C else (None, None, None); ug, ud = u0 * ST.taille("gauche"), u0 * ST.taille("droite"); C_ = X.C; ug, ud = (u0 * B.taille_trace(ST.taille(k)) for k in ("gauche", "droite")); xg = int(R["bord"] * u0); yg = haut_de(sh, u0, ST.taille("gauche")); yd = haut_de(sh, u0, ST.taille("droite")); d = None if d and B.aide_ouverte(t) else d
            for f, v, place, cote, uu in ((fg, g if R["gauche"] else None, "gauche", "gauche", ug), (fd, d if R["droite"] else None, "droite", "droite", ud)):
                if not v: f.cacher(); prec.pop(cote, None); continue
                cle = (cote, tuple(z["nom"] for z in v), tuple(id(z["a"]) for z in v), uu); im = image(cle, place, lambda v=v, uu=uu, cote=cote: plan(C_, v, uu, cote)) or prec.get(cote)
                if im: prec[cote] = im; f.poser(im, xg if cote == "gauche" else sw - xg - im.width, yg if cote == "gauche" else yd, t); vus.add((cote, cle[1]))
            if l and R["ligne"]:
                x, P_, f_, av = l; cle = ("ligne", x["id"], id(f_) if f_ else len(P_), ug)
                if f_ or t - lt > .09 or not prec.get("l"):
                    im = image(cle, "gauche", lambda: ligne(C_, x, list(P_), ug, f_, av), attendre=not f_)
                    if im: prec["l"] = im; lt = t
                if prec.get("l"): fl.poser(prec["l"], xg, min(yg + int((HT + 8) * ug), sh - prec["l"].height - int(6 * u0)), t); vus.add(("ligne", bool(f_)))
            else: fl.cacher(); prec.pop("l", None)
        except Exception as x:
            if mode == "essai": raise
            if t - S["err"] > 5: S["err"] = t; journal(repr(x))
        while U.PeekMessageW(msg, None, 0, 0, 1): U.DispatchMessageW(msg)
        time.sleep(.03 if S["voir"] else .2)
    if faux:
        r = []
        for f in (fg, fd, fl): q = (C.c_long * 4)(); U.GetWindowRect(f.h, C.byref(q)); st = U.GetWindowLongPtrW(f.h, -20); r.append({"place": list(q), "styles_ok": all(st & b for b in (0x80000, 0x20, 0x08000000, 0x80, 0x8))})
        D.sort(); print(json.dumps({"ecran": [sw, sh], "fenetres": r, "vus": sorted(map(str, vus)), "dessin_ms": {"mediane": round(1000 * D[len(D) // 2], 1), "maxi": round(1000 * D[-1], 1), "n": len(D)}, "processeur_pct_d_un_coeur": round(100 * (time.process_time() - c0) / (time.time() - t0), 1)}, ensure_ascii=False, indent=1))
VERROU = threading.Lock()
def faux_tour(X):
    """Un passage fabriqué, pour les essais : le virage 3 passé, la ligne droite, les virages 6 et 7."""
    st = {"i": 0}
    def a(n, dec): K = X.C.K[n]; k = len(K["v"]); return {"nom": n, "note": 62, "ecarts": [round(2.4 * math.sin(i / 7), 2) for i in range(k)], "courbe_v": [v - dec * abs(math.sin(i / 11)) for i, v in enumerate(K["v"])], "defauts": [{"moment": "entree", "sujet": "freinage", "note": 55, "code": "frein_tot", "valeur": 34, "unite": "m"}]}
    def f(dt, t):
        E_ = [(1.0, "Virage 3", None), (8.0, "Virage 6", ["Virage 6", "Virage 7"]), (10.5, "Virage 7", ["Virage 6", "Virage 7"])]
        if st["i"] < 3 and dt > E_[st["i"]][0]: _, n, su = E_[st["i"]]; st["i"] += 1; X.recevoir({"id": st["i"], "t": t, "genre": "apres", "virage": n, "arbre": a(n, 40), "suite": su}, t)
        X.prochain({"virage": "Virage 5", "suite": []} if dt < 7 else {"virage": "Virage 6", "suite": [{"virage": "Virage 7"}]}); x = X.C.LI[0]
        if 2 < dt < 6.5: z = (dt - 2) / 4.5; X.route(t, (x["a"] + z * (x["b"] - x["a"])) % 1, 165 + 110 * z ** .6, 4 + int(z * 3.5), z > .5, z > .6)
        if dt > 6.5 and "fini" not in X.bil and X.lg: X.bilan({"ligne": x["id"], "note": 74, "ecart_s": .41, "causes": [{"dit": "Sorti trop lentement du virage d'avant.", "rappel": None}], "rapports": []}, t)
    return f
if __name__ == "__main__":
    A_ = sys.argv[1:]; main("essai", A_[1] if len(A_) > 1 else None) if A_[:1] == ["--essai"] else main("montrer", A_[1] if len(A_) > 1 else 20) if A_[:1] == ["--montrer"] else main()
