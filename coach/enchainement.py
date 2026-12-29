# -*- coding: utf-8 -*-
'LES ENCHAÎNEMENTS .'
import json, math, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(os.path.dirname(ICI), "circuits"); sys.path[:0] = [p for p in (ICI, os.path.join(os.path.dirname(ICI), "volet")) if p not in sys.path]
PAS = 5.0; PIC, CREUX, SEUIL, MAXI, SUIVI_M, PETIT = 22, .55, 85, 4, 130.0, .35
SUITE_TRAJ_S = 2.0
ORD = ("Première", "Deuxième", "Troisième", "Quatrième", "Cinquième"); NB = {2: "deux", 3: "trois", 4: "quatre", 5: "cinq"}
COURT = {"loin": "trop loin.", "pres": "trop près.", "dedans": "arrivé trop à l'intérieur.", "dehors": "arrivé trop à l'extérieur.", "tot": "tourné trop tôt.", "tard": "tourné trop tard."}; COURT_S = {"serree": "Sortie, trop serrée.", "large": "Sortie, trop large."}
METRES = (10, 15, 20, 25, 30, 40, 50); COTES = {1: "un mètre", 2: "deux mètres", 3: "trois mètres", 4: "quatre mètres", 5: "cinq mètres"}

F = {"loin": ("tu passes {c} trop loin.", "Va chercher l'intérieur.", "passe plus près de l'intérieur.", "trop loin"),
     "pres": ("tu coupes {c} de trop.", "Laisse un peu de place à l'intérieur.", "laisse un peu de place.", "trop près"),
     "dedans": ("tu arrives {c} trop à l'intérieur.", "Écarte-toi vers l'extérieur avant de tourner.", "arrive plus à l'extérieur.", "arrivé trop dedans"),
     "dehors": ("tu arrives {c} trop à l'extérieur.", "Resserre un peu avant de tourner.", "resserre un peu avant.", "arrivé trop dehors"),
     "tot": ("tu tournes {m} mètres trop tôt.", "Attends, le virage viendra à toi.", "tourne {m} mètres plus tard.", "tourné trop tôt"),
     "tard": ("tu tournes {m} mètres trop tard.", "Tourne plus franchement, plus tôt.", "tourne {m} mètres plus tôt.", "tourné trop tard")}
SORTIE = {"serree": ("En sortie, tu restes {c} trop à l'intérieur.", "Laisse filer la voiture jusqu'au bord.", "En sortie, utilise toute la piste.", "piste pas utilisée"),
          "large": ("En sortie, tu élargis {c} de trop.", "Accélère un peu plus tard.", "Garde la voiture plus serrée en sortie.", "sortie trop large")}
def cote(v): return COTES[max(1, min(5, int(abs(v) + .5)))]
def met(v): return min(METRES, key=lambda x: abs(x - abs(v)))
def dire(k, q, i):
    """La phrase k (0 : le fait, 1 : le conseil, 2 : avant) de la faute q, à la corde i (None : la sortie)."""
    t = (SORTIE if i is None else F)[q["code"]][k].format(c=cote(q["valeur"]), m=met(q["valeur"])); return t if i is None or k == 1 else "%s corde, %s" % (ORD[i], t)
def bref(q, i): return COURT_S[q["code"]] if i is None else "%s corde, %s" % (ORD[i], COURT[q["code"]])

def fabriquer(dossier):
    import a_l_ecran as AE
    d = json.load(open(os.path.join(dossier, "IDEAL_VIRAGES.json"), encoding="utf-8")); import tours_ia; T = tours_ia.modele(dossier); V = T["vitesse_kmh"]; n = len(V); L = d["longueur_m"]; pts = [p for v in d["virages"] for p in v["profil_ia"]]
    k = min(range(-n // 2, n // 2), key=lambda k: sum(abs(V[(round(p * n) + k) % n] - x) for p, x in pts)); W = [T["volant_deg"][(i + k) % n] for i in range(n)]; w = [sum(W[(i + j) % n] for j in (-2, -1, 0, 1, 2)) / 5 for i in range(n)]; pas = L / n; g = []
    for i in range(n):
        if abs(w[i]) < PIC or any(w[i] * w[(i + j) % n] > 0 and abs(w[(i + j) % n]) > abs(w[i]) for j in range(-4, 5)): continue
        if g and w[g[-1]] * w[i] > 0 and min(abs(x) if x * w[i] > 0 else 0 for x in w[g[-1]:i + 1]) >= CREUX * min(abs(w[g[-1]]), abs(w[i])): g[-1] = max(g[-1], i, key=lambda q: abs(w[q])); continue
        g.append(i)
    vk = lambda i: V[(i + k) % n]
    g = [q for j, q in enumerate(g) if not (j + 1 < len(g) and w[q] * w[g[j + 1]] > 0 and (g[j + 1] - q) * pas < SUIVI_M and vk(q) > max(vk(q - 8), vk(q + 8)))]
    try: fond = json.load(open(os.path.join(dossier, "CARTE.json"), encoding="utf-8")).get("a_fond") or []
    except Exception: fond = []
    md = lambda i: abs(sorted(W[(i + j) % n] for j in (-2, -1, 0, 1, 2))[2])
    def collee(p, q):
        """q : un petit coup de volant, du même côté que la grosse corde p et tout près ; ce n'est pas une corde (Austin 3910 et 4180 m ; Fuji 3189 m, où l'IA se corrige en accélérant)."""
        if p == q or w[p] * w[q] <= 0 or abs(p - q) * pas >= SUIVI_M: return False
        r = min(abs(w[q]), md(q)) / abs(w[p]); return r < PETIT or (q > p and r < .55 and V[(q + k) % n] > 1.25 * V[(p + k) % n])
    g = [q for q in g if not any(collee(p, q) for p in g)]
    S = AE.suites(d["virages"], L, SUITE_TRAJ_S); V_ = d["virages"]; nf = lambda f: f["entree"]["npos_freinage"] * L; nums = lambda f: f.get("numeros") or [f["numero"]]; out = []
    try: officiels = sorted({z for x in json.load(open(os.path.join(dossier, "NOMS_OFFICIELS.json"), encoding="utf-8"))["virages"].values() for z in x["numeros"]})
    except Exception: officiels = []
    def cordes_de(i0, i1):
        """Les cordes des virages i0 à i1 de la fiche, sans plafond."""
        de, fi = V_[i0], V_[i1]; sv = V_[(i1 + 1) % len(V_)]; a = nf(de); b = fi["sortie"]["npos"] * L; lim = nf(sv) - 25 if nf(sv) > b else L; A = []
        for q in g:
            m = q * pas
            if m < a - 15 or m > lim or (m > b + 15 and not (A and m - A[-1] * pas < SUIVI_M)): continue
            A.append(q)
        pr = V_[i0 - 1]["sortie"]["npos"] * L + 25 if i0 else 0; c1 = [q for q in A if q * pas <= de["sortie"]["npos"] * L + 15]
        for q in reversed([q for q in g if max(pr, (de.get("zone_origine") or de["zone"])[0] * L) <= q * pas < a - 15]):
            if len(c1) >= len(nums(de)) or len(A) >= MAXI: break
            c1.insert(0, q); A.insert(0, q)
        return A
    def bout(A, lim):
        """Où le volant est rouvert après la dernière corde, en mètres."""
        i = A[-1]; s = 1 if w[i] > 0 else -1
        while (i - A[-1]) * pas < 90 and w[i % n] * s > .35 * abs(w[A[-1]]): i += 1
        return min(i * pas, lim)
    ecart = lambda i, m: (nf(V_[i + 1]) - m) / max(15.0, (V_[i]["sortie"]["vitesse_kmh"] + V_[i + 1]["entree"].get("vitesse_arrivee_kmh", V_[i]["sortie"]["vitesse_kmh"])) / 7.2)
    def couper(i0, i1):
        """Plus de MAXI cordes : deux groupes, coupés là où l'on a le plus de temps."""
        if i1 == i0 or len(cordes_de(i0, i1)) <= MAXI: return [(i0, i1)]
        z = max(range(i0, i1), key=lambda i: ecart(i, V_[i]["sortie"]["npos"] * L)); return couper(i0, z) + couper(z + 1, i1)
    GR = []; i = 0
    while i < len(V_):
        z = i
        while z + 1 < len(V_) and V_[z + 1]["nom"] in S.get(V_[i]["nom"], []): z += 1
        while z + 1 < len(V_):
            A = cordes_de(i, z)
            if len(A) < 2 or ecart(z, bout(A, nf(V_[z + 1]) - 25)) >= SUITE_TRAJ_S or len(cordes_de(i, z + 1)) > MAXI: break
            z += 1
        GR += couper(i, z); i = z + 1
    for i0, i1 in GR:
        A = cordes_de(i0, i1)[:MAXI + 1]; noms = [f["nom"] for f in V_[i0:i1 + 1]]; de, fi = V_[i0], V_[i1]; sv = V_[(i1 + 1) % len(V_)]; par = {f["nom"]: f for f in V_}
        if len(A) < 2: continue
        b = fi["sortie"]["npos"] * L; lim = nf(sv) - 25 if nf(sv) > b else L; a = min(nf(de), A[0] * pas - 60)
        c = []
        for j, q in enumerate(A):
            s = 1 if w[q] > 0 else -1; i = q; bas = A[j - 1] if j else int((a - 60) / pas)
            while i > bas and w[i] * s > .35 * abs(w[q]): i -= 1
            c.append({"tourne": round(i * pas, 1), "corde": round(q * pas, 1), "sens": s})
        so = bout(A, lim); m0 = a - 60; N = int((min(so + 45, lim + 25) - m0) / PAS) + 1; I = [(round((m0 + z * PAS) / pas) + k) % n for z in range(N)]
        for x in c: x["tourne"] = round((x["tourne"] - m0) / PAS, 2); x["corde"] = round((x["corde"] - m0) / PAS, 2)
        nu = sorted({z for x in noms for z in (par[x].get("numeros") or [par[x]["numero"]])}); n0 = len(nu); nu = sorted(set(nu) | {z for v in fond for z in v["numeros"] if v.get("npos_debut") is not None and any(v["npos_debut"] <= q * pas / L <= v["npos_fin"] for q in A)}); court = noms[0] if len(noms) == 1 else "%s et %s" % (noms[0], noms[1][len(noms[0]) - 1:].strip() if noms[1][:len(noms[0]) - 1] == noms[0][:-1] else noms[1].replace("Seconda Curva di ", "").replace("Prima Curva di ", ""))
        if noms[0] == "Prima Curva di Lesmo": court = "Lesmo 1 et 2"
        if (len(noms) > 1 or len(nu) > n0) and all(x.startswith("Virage") for x in noms): court = "Virages %s %s %s" % (nu[0], "et" if len(nu) == 2 else "à", nu[-1])
        elif len(noms) > 2: court = "%s à %s" % (noms[0], noms[-1])
        try: of = {x["numero"]: x for x in json.load(open(os.path.join(dossier, "NOMS_OFFICIELS.json"), encoding="utf-8"))["virages"].values()}
        except Exception: of = {}
        sui = of.get(nu[-1] + 1)
        if len(c) > len(nu) and sui and sui["nom"] not in par and sui.get("sens") == ("droite" if c[-1]["sens"] > 0 else "gauche"): nu.append(nu[-1] + 1); court = "Virages %s %s %s" % (nu[0], "et" if len(nu) == 2 else "à", nu[-1]) if court.startswith("Virage") else court
        if len(court) > 34: import re; court = " et ".join(re.sub(r"^(Double Droite|Virage|Courbe|S) (de la |de l'|du |de |des )", "", x) for x in (noms[0], noms[-1]))
        out.append({"nom": court, "virages": noms, "numeros": nu, "m0": round(m0, 1), "n": N, "sortie": round((so - m0) / PAS, 2), "fin": round((so + 12) / L, 5), "cordes": c, "tourne_m": max(10, int((c[0]["corde"] - c[0]["tourne"]) * PAS / 10 + .5) * 10), "kmh": [round(V[(round((m0 + x["corde"] * PAS) / pas) + k) % n]) for x in c],
                    "x": [round(T["x"][z], 1) for z in I], "z": [round(T["z"][z], 1) for z in I], "volant": [round(sum(T["volant_deg"][(z + j) % n] for j in (-1, 0, 1)) / 3, 1) for z in I]})
    return {"longueur_m": L, "source": "TOUR_IA100.json, volant de l'IA à 100 %", "enchainements": out}
def lire(dossier):
    try: d = json.load(open(os.path.join(dossier, "ENCHAINEMENTS.json"), encoding="utf-8")); return [dict(g, L=d["longueur_m"]) for g in d["enchainements"]]
    except Exception: return []

def geo(G, c):
    """Vers où tourne ce virage, dans le repère de « lat » : l'intérieur est du côté +geo."""
    X, Z, k = G["x"], G["z"], int(round(c["corde"])); a, b = max(1, k - 4), min(len(X) - 2, k + 4); return 1 if (X[a] - X[a - 1]) * (Z[b + 1] - Z[b]) - (Z[a] - Z[a - 1]) * (X[b + 1] - X[b]) >= 0 else -1
def analyser(buf, G):
    """Son passage corde par corde. None s'il manque le début ou la fin. lat > 0 : à gauche de la ligne de l'IA, en mètres."""
    L, N, X, Z = G["L"], G["n"], G["x"], G["z"]; a = G["m0"] / L; P = [(((e["npos"] - a + .5) % 1.0 - .5) * L / PAS, e["x"], e["z"], e["volant"], e["v"]) for e in buf if e.get("x") is not None]; P = [p for p in P if -3 <= p[0] <= N + 2]
    if len(P) < 20 or P[0][0] > G["cordes"][0]["tourne"] or P[-1][0] < G["sortie"] - 1 or min(p[4] for p in P) < 35: return None
    lat = []; vo = []
    for i in range(N):
        i0, i1 = max(0, i - 1), min(N - 1, i + 1); tx, tz = X[i1] - X[i0], Z[i1] - Z[i0]; g = math.hypot(tx, tz) or 1; tx, tz = tx / g, tz / g; pr = [p for p in P if abs(p[0] - i) <= 3]; b = min(pr, key=lambda p: abs((p[1] - X[i]) * tx + (p[2] - Z[i]) * tz), default=None)
        if b is None or abs((b[1] - X[i]) * tx + (b[2] - Z[i]) * tz) > 4 or abs((b[2] - Z[i]) * tx - (b[1] - X[i]) * tz) > 20: lat.append(None)
        else: lat.append(round((b[2] - Z[i]) * tx - (b[1] - X[i]) * tz, 2))
        v = min(P, key=lambda p: abs(p[0] - i)); vo.append(v[3] if abs(v[0] - i) < 2 else None)
    ia = G["volant"]; sg = 1 if sum(p * q for p, q in zip(vo, ia) if p is not None) >= 0 else -1
    moy = lambda u, v: (lambda q: sum(q) / len(q) if q else None)([x for x in lat[max(0, int(round(u))):max(0, int(round(v)) + 1)] if x is not None])
    note = lambda e: round(max(15, 100 - max(0, abs(e) - .5) * 20)); out = []
    for j, c in enumerate(G["cordes"]):
        s = geo(G, c); L_ = []; e = moy(c["corde"] - 1, c["corde"] + 1)
        if e is not None: e *= -s; L_.append({"note": note(e), "code": "loin" if e > 0 else "pres", "valeur": round(e, 1), "unite": "cote", "ou": c["corde"]})
        q = moy(c["tourne"] - 3, c["tourne"])
        if q is not None and (j == 0 or c["tourne"] - G["cordes"][j - 1]["corde"] > 3): q *= -s; L_.append({"note": note(q) + 3, "code": "dehors" if q > 0 else "dedans", "valeur": round(q, 1), "unite": "cote", "ou": c["tourne"] - 1})
        lo = G["cordes"][j - 1]["corde"] if j else 0; hi = c["corde"] + 5; sv = 1 if ia[int(round(c["corde"]))] > 0 else -1
        def passe(v, k):
            """L'endroit où le volant dépasse 35 % de son maximum dans ce virage, en venant du sommet."""
            r = [(i, v[i] * k * sv) for i in range(int(lo), int(min(N - 1, hi)) + 1) if v[i] is not None]
            if len(r) < 5: return None
            z = max(range(len(r)), key=lambda y: r[y][1]); m = r[z][1]
            if m <= 0: return None
            while z > 0 and r[z][1] > .35 * m: z -= 1
            return None if z == 0 else r[z][0] + (.35 * m - r[z][1]) / ((r[z + 1][1] - r[z][1]) or 1)
        p0, p1 = passe(ia, 1), passe(vo, sg)
        if p0 is not None and p1 is not None and abs(p1 - p0) * PAS <= 50: t = (p1 - p0) * PAS; L_.append({"note": round(max(15, 100 - max(0, abs(t) - 8) * 1.6)), "code": "tot" if t < 0 else "tard", "valeur": round(t), "unite": "m", "ou": c["tourne"]})
        if not L_: out.append({"note": None, "faute": None}); continue
        pi = min(L_, key=lambda x: x["note"]); pi["note"] = min(100, pi["note"]); out.append({"note": round(sum(min(100, x["note"]) for x in L_) / len(L_)), "faute": pi if pi["note"] < SEUIL else None, "sens": s, "mesures": L_})
    e = moy(G["sortie"] - 1, G["sortie"] + 1); s = geo(G, G["cordes"][-1]); so = None
    if e is not None: e *= -s; so = {"note": note(e), "faute": {"note": note(e), "code": "large" if e > 0 else "serree", "valeur": round(e, 1), "unite": "cote", "ou": G["sortie"]} if note(e) < SEUIL else None}
    V = [x["note"] for x in out if x["note"] is not None] + ([so["note"]] if so else [])
    return {"nom": G["nom"], "cordes": out, "sortie": so, "note": round(sum(V) / len(V)) if V else None, "lat": lat} if V else None
def fautes(R):
    """[(note, rang de la corde ou None pour la sortie, faute)], la pire d'abord."""
    L = [(c["faute"]["note"], i, c["faute"]) for i, c in enumerate(R["cordes"]) if c["faute"]]
    if R["sortie"] and R["sortie"]["faute"]: L.append((R["sortie"]["faute"]["note"], None, R["sortie"]["faute"]))
    return sorted(L, key=lambda x: x[0])

def _dur(t): import specialite as S; return S.duree(t)
def apres(G, R, budget_s=12.0, dur=_dur, delta=None):
    import specialite as S
    budget_s = min(budget_s, 13.0); X = fautes(R); B = [(0, 0, "Trajectoire, %d." % R["note"])]
    for r, (_, i, q) in enumerate(X): o = 10 * (len(G["cordes"]) if i is None else i) + 10; B.append((1 + r if r == 0 else 2 + r, o, dire(0, q, i))); r < 2 and B.append((2 if r == 0 else 12 + r, o + 1, dire(1, q, i)))
    if not X: B.append((1, 98, "Rien à corriger."))
    elif len(X) < len(G["cordes"]): B.append((20, 98, "Le reste est bon."))
    g = max([z for z in S.GAINS if z <= (delta or 0)], default=None)
    if g: B.append((9, 99, "%d points de mieux." % g))
    if len(B) > 1 and dur(B[0][2] + " " + min(B[1:])[2]) > budget_s: B = B[1:]
    garde = []
    for p, o, t in sorted(B):
        if any(t == y for _, y in garde) or (o % 10 == 1 and o < 98 and not any(z == o - 1 for z, _ in garde)): continue
        if dur(" ".join(y for _, y in sorted(garde + [(o, t)]))) <= budget_s: garde.append((o, t))
        elif p <= 1: break
    if sum(0 < o < 98 and o % 10 == 0 for o, _ in garde) < len(X): garde = [q for q in garde if q[1] != "Le reste est bon."]
    if not any(o < 98 and o for o, _ in garde) and X:
        garde = []
        for _, i, q in X[:3]:
            if dur(" ".join(y for _, y in sorted(garde + [(9 if i is None else i, bref(q, i))]))) <= budget_s: garde.append((9 if i is None else i, bref(q, i)))
            else: break
    return " ".join(y for _, y in sorted(garde))
def court(G): return "%s cordes." % NB[len(G["cordes"])].capitalize()
def tete(G): return "Enchaînement à %s cordes." % NB[len(G["cordes"])]
def tourne(G): return "Tourne %d mètres avant la première corde." % G["tourne_m"]
def avant(G, dernier=None, budget_s=9.0, dur=_dur, essentiel=False):
    B = [(0, 0, tete(G)), (4, 1, tourne(G))]; X = fautes(dernier) if dernier else []
    for r, (_, i, q) in enumerate(X[:3]): B.append((1 + r * 2, 2 + (9 if i is None else i), dire(2, dict(q, valeur=min(50, abs(q["valeur"]))), i)))
    if dernier and not X: B.append((3, 20, "Refais pareil."))
    garde = []
    for p, o, t in sorted(B):
        if essentiel and p > 1: continue
        if dur(" ".join(y for _, y in sorted(garde + [(o, t)]))) <= budget_s: garde.append((o, t))
    if not any(o == 0 for o, _ in garde): return court(G) if dur(court(G)) <= budget_s else ""
    return " ".join(y for _, y in sorted(garde))
def phrases(L):
    """Tous les bouts à fabriquer d'avance pour ces enchaînements."""
    out = []
    for G in L:
        out += [tete(G), tourne(G), court(G)]
        for i in range(len(G["cordes"])):
            for c in F:
                out.append(bref({"code": c}, i))
                for v in (METRES if c in ("tot", "tard") else (1, 2, 3, 4, 5)): out += [dire(k, {"code": c, "valeur": v}, i) for k in (0, 1, 2)]
    for c in SORTIE:
        out.append(COURT_S[c])
        for v in (1, 2, 3, 4, 5): out += [dire(k, {"code": c, "valeur": v}, None) for k in (0, 1, 2)]
    vu = set(); return [x for x in out if not (x in vu or vu.add(x))]

def _gros(q): return ("%.1f m" % abs(q["valeur"])).replace(".", ",") if q["unite"] == "cote" else "%d m" % abs(q["valeur"])
def cases(G, R):
    """Une case par corde (la sortie en plus s'il n'y en a que deux) : titre, note, gros, petit, fautif."""
    out = []; n = len(G["cordes"]); so = R["sortie"]
    for i, c in enumerate(R["cordes"]):
        q = c["faute"]; t = "%s CORDE" % ("1RE" if i == 0 else "%dE" % (i + 1)); nt = c["note"]
        if i == n - 1 and n > 2 and so and so["faute"] and (not q or so["faute"]["note"] < q["note"]): q = so["faute"]; t = "SORTIE"; nt = so["note"]
        out.append({"titre": t, "note": q["note"] if q else nt, "gros": _gros(q) if q else "OK", "petit": (SORTIE if q["code"] in SORTIE else F)[q["code"]][3] if q else "bien placé", "faute": bool(q)})
    if n == 2: q = (so or {}).get("faute"); out.append({"titre": "SORTIE", "note": (so or {}).get("note"), "gros": _gros(q) if q else "OK", "petit": SORTIE[q["code"]][3] if q else "bien placé", "faute": bool(q)})
    return out
def _commun(G, R): return {"sujet": "trajectoire", "mot": "Trajectoire", "enchainement": {"cordes": [dict(c, cote=geo(G, c)) for c in G["cordes"]], "sortie": G["sortie"], "x": G["x"], "z": G["z"]}, "lat": R and R["lat"], "rates": [] if not R else [len(G["cordes"]) if i is None else i for _, i, _ in fautes(R)], "fleches": [] if not R else [[q["ou"], q["unite"]] for _, _, q in fautes(R)]}
def panneau_passe(G, R, avant_note=None):
    X = fautes(R); q = X[0] if X else None
    return dict(_commun(G, R), note=R["note"], delta=None if avant_note is None else R["note"] - avant_note, cases=cases(G, R), titre=None if not q else "SORTIE" if q[1] is None else "%s CORDE" % ("1RE" if q[1] == 0 else "%dE" % (q[1] + 1)), faire=dire(1, q[2], q[1]).rstrip(".") if q else "Rien à corriger", rouge=bool(q and q[0] < 50))
def panneau_arrive(G, R=None):
    X = fautes(R) if R else []; q = X[0] if X else None; t = tourne(G).rstrip(".") if not R else "Refais pareil" if not q else dire(2, dict(q[2], valeur=min(50, abs(q[2]["valeur"]))), q[1]).rstrip(".")
    c = [z for z in cases(G, R) if z["faute"]] if R else []; pire = min(c, key=lambda z: z["note"]) if c else None
    return dict(_commun(G, R), note=R["note"] if R else None, consigne=t, faute=({"moment": pire["titre"], "gros": pire["gros"], "petit": pire["petit"]} if pire else None), n=len(G["cordes"]))
if __name__ == "__main__":
    for c in sys.argv[1:]:
        r = fabriquer(os.path.join(C, c)); f = os.path.join(C, c, "ENCHAINEMENTS.json"); json.dump(r, open(f + ".part", "w", encoding="utf-8"), ensure_ascii=False); os.replace(f + ".part", f)
        for g in r["enchainements"]: print(c, "|", g["nom"], g["numeros"], "cordes", [round(g["m0"] + x["corde"] * PAS) for x in g["cordes"]], "tourne", [round(g["m0"] + x["tourne"] * PAS) for x in g["cordes"]], "sortie", round(g["m0"] + g["sortie"] * PAS), "km/h", g["kmh"], g["tourne_m"], "m")
