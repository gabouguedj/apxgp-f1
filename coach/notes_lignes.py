# -*- coding: utf-8 -*-
'CHAQUE LIGNE DROITE A SA NOTE .'
import json, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); sys.path.insert(0, ICI) if ICI not in sys.path else None
NOTE_LENTE, FIN_M, MINI_S, RATIO = 50.0, 150.0, 3.0, 1.21
AIR = .36
ERS_WKG = 140.0
MOTEUR_WKG = 900.0
CHARGE = .30
DIRE_S, RAPPEL_S = .04, .05
COURBE_G = 1.5
ANNONCE_S = 5.0
CH = {1: "une", 2: "deux", 3: "trois", 4: "quatre", 5: "cinq", 6: "six", 7: "sept", 8: "huit"}
RAPPEL = "Rappelle-toi."
TEXTE = {"sortie": ("Sorti trop lentement du virage d'avant.", None), "gaz": ("À fond trop tard.", None), "leve": ("Pied levé en pleine ligne.", "Reste à fond."), "courbe": ("Pied levé dans la courbe.", None),
         "drs_oublie": ("DRS oublié.", "Ouvre le DRS."), "drs_tard": ("DRS ouvert trop tard.", "Ouvre le DRS tout de suite."), "ers": ("ERS pas utilisé.", "Appuie sur Dépassement.")}
def _passe(g, tard): p = "De %s en %s, " % (CH[g], CH[g + 1]); return (p + ("trop tard." if tard else "trop tôt."), p + ("plus tôt." if tard else "plus tard."))
def toutes(): return ["Ligne droite.", "Rien à corriger.", RAPPEL] + [x for q in TEXTE.values() for x in q if x] + [x for g in range(2, 8) for tard in (0, 1) for x in _passe(g, tard)]
def _js(*q):
    try: return json.load(open(os.path.join(A, *q), encoding="utf-8"))
    except Exception: return {}
def note_de(t, ia, lente): return max(0, min(100, int(round(100.0 - (100.0 - NOTE_LENTE) * (t - ia) / max(.05, lente - ia)))))
def _cumul(V, L):
    C = [0.0]
    for v in V: C.append(C[-1] + L / len(V) / max(8.0, v / 3.6))
    return C
def _entre(C, a, b):
    n = len(C) - 1
    def f(p): k = p // 1; x = (p - k) * n; i = min(n - 1, int(x)); return k * C[-1] + C[i] + (C[i + 1] - C[i]) * (x - i)
    return f(b) - f(a)
def _appui(T, L, p, m=25.0):
    """L'appui de côté que demande la ligne de l'IA à cet endroit, à sa vitesse, en g."""
    n = len(T["x"]); w = max(2, int(round(m / (L / n)))); i = int(p % 1.0 * n); (x0, z0), (x1, z1), (x2, z2) = [(T["x"][k % n], T["z"][k % n]) for k in (i - w, i, i + w)]
    import math; ax, az, bx, bz = x1 - x0, z1 - z0, x2 - x1, z2 - z1; return abs(math.atan2(ax * bz - az * bx, ax * bx + az * bz)) / (w * L / n) * (T["vitesse_kmh"][i] / 3.6) ** 2 / 9.81
def fabriquer(c, racine=None):
    """Les lignes droites d'un circuit, avec le temps de l'IA la meilleure et de la plus lente. None sans tour de l'IA."""
    import tours_ia as TI; D = os.path.join(racine or os.path.join(A, "circuits"), c); I, L, TT = TI.tours(c, tous=False); T = TT[0]["T"]; C1 = _cumul(T["vitesse_kmh"], L); C0 = None; n = len(T["gaz"])
    try: q = json.load(open(os.path.join(D, "niveaux", "TOUR_IA_001.json"), encoding="utf-8")); C0 = _cumul(TI._caler(q["telemetrie"], I)[0]["vitesse_kmh"], L)
    except Exception: pass
    F = I["virages"]; out = []; val = lambda k, p: T[k][int(p % 1.0 * n) % n]
    for i, f in enumerate(F):
        g = F[(i + 1) % len(F)]; a = f["sortie"]["npos"]; fr = g["entree"].get("npos_premier") or g["entree"]["npos_freinage"]; b = a + (fr - a) % 1.0 - FIN_M / L
        if (fr - a) % 1.0 > .9 or b <= a: continue
        t = _entre(C1, a, b)
        if t < MINI_S: continue
        le = _entre(C0, a, b) if C0 else None; est = le is None or le < 1.03 * t; k = [val("gaz", a + (b - a) * j / 60) for j in range(61)]
        out.append({"id": len(out) + 1, "apres": f["nom"], "avant": g["nom"], "nom": "%s → %s" % (f["nom"], g["nom"]), "a": round(a, 6), "b": round(b, 6), "metres": round((b - a) * L), "ia_s": round(t, 3), "lente_s": round(t * RATIO if est else le, 3), "estime": est, "v_a": round(val("vitesse_kmh", a)), "v_max": round(max(val("vitesse_kmh", a + (b - a) * j / 60) for j in range(61))), "ia_a_fond_pct": round(100 * sum(x > .9 for x in k) / 61), "ia_gaz": [round(min(val("gaz", a + (b - a) * (j + e) / N) for e in (0, .5)), 2) for N in (max(10, int((b - a) * L / 25)),) for j in range(N)]}); out[-1]["courbe"] = "".join("1" if _appui(T, L, a + (b - a) * (j + .5) / len(out[-1]["ia_gaz"])) > COURBE_G else "0" for j in range(len(out[-1]["ia_gaz"])))
    return {"le": time.strftime("%Y-%m-%d %H:%M"), "circuit": c, "longueur_m": L, "lignes": out}
class Suivi:
    def __init__(s, dossier, L=None):
        s.X = []; s.L = float(L or 0); s.l = None; s.p = None; s.der = {}; s.regimes = []; s.att = None; s.danger = []
        try: J = json.load(open(os.path.join(dossier, "LIGNES_IA.json"), encoding="utf-8")); s.X = J["lignes"]; s.L = s.L or J["longueur_m"]
        except Exception: pass
        try: s.danger = [(q["npos_frein"] - 120 / s.L, q["npos_fin"]) for q in json.load(open(os.path.join(dossier, "COURBES_DRS.json"), encoding="utf-8"))["courbes"] if q["sorties"] or q["drs_possible"] != "non"]
        except Exception: pass
        s.ideal = {int(k): v for k, v in (_js("analyseur", "MOTEUR.json").get("montees") or {}).items()}; s.force = _js("analyseur", "DRS.json").get("force") or .000166
    def mesure(s, t, npos, v, gaz, frein, rapport, regime, permis, ouvert, pousse=None, charge=None):
        """Rend le bilan de la ligne droite qui vient de finir, ou None. rapport : 1 = première (0 et moins : point mort)."""
        p = s.p; rapport = rapport if rapport >= 1 else (p[3] if p else 0); s.p = (t, npos, v, rapport); s.regimes = (s.regimes + [regime])[-4:]
        if not s.X or p is None: return None
        d = (npos - p[1] + .5) % 1.0 - .5; dt = t - p[0]
        if d * s.L > 60 or d < -5 / s.L or not 0 < dt < 1.0: s.l = None; s.att = None; return None
        l = s.l; out = None
        if l:
            x = (npos - l["x"]["a"] + .02) % 1.0 - .02; b = l["x"]["b"] - l["x"]["a"]
            if x >= b:
                q = 1 - (x - b) / d if d > 0 else 1; s.l = None; out = s._bilan(l, p[0] + dt * max(0, min(1, q)) - l["t"], charge)
            else: s._ajouter(l, t, dt, npos, v, gaz, frein, rapport, regime, permis, ouvert, pousse, charge, p)
        if s.l is None and d > 0:
            for y in s.X:
                z = (npos - y["a"] + .5) % 1.0 - .5
                if 0 <= z < d:
                    tt = p[0] + dt * (1 - z / d); s.l = {"x": y, "t": tt, "v0": v, "vmax": v, "vmin": v, "m": dict.fromkeys(("sortie", "gaz", "leve", "courbe", "drs", "ers"), 0.0), "s": dict.fromkeys(("sortie", "gaz", "leve", "courbe", "drs", "ers"), 0.0), "pas": [], "permis": 0.0, "ouvert": 0.0, "attente": 0.0, "fond": None, "leve_dt": 0.0, "pousse": [0.0, 0.0], "charge0": charge}
                    s.l["m"]["sortie"] = max(0.0, (y["v_a"] - v) / 3.6); s.att = (t, y["id"]); break
        return out
    def _ajouter(s, l, t, dt, npos, v, gaz, frein, rapport, regime, permis, ouvert, pousse, charge, p):
        dt = min(dt, .2); ms = max(v / 3.6, 12); m = l["m"]; l["vmax"] = max(l["vmax"], v); l["vmin"] = min(l["vmin"], v)
        ici = any((npos - a) % 1.0 < (b - a) % 1.0 for a, b in s.danger)
        G = l["x"].get("ia_gaz") or [1.0]; w = (npos - l["x"]["a"]) % 1.0 / (l["x"]["b"] - l["x"]["a"]); kk = max(0, min(len(G) - 1, int(w * len(G)))); moins = max(0.0, min(G[max(0, kk - 1):kk + 2]) - gaz); vire = "1" in (l["x"].get("courbe") or "0")[max(0, kk - 5):kk + 3]
        if gaz > .95: l["fond"] = l["fond"] or t - l["t"]; l["leve_dt"] = 0.0
        else:
            l["leve_dt"] += dt
            if (l["leve_dt"] > .15 or l["fond"] is None) and not ici: m["gaz" if l["fond"] is None else "courbe" if vire else "leve"] += MOTEUR_WKG * moins / ms * dt
        if rapport > p[3] >= 2: l["pas"].append((p[3], max(s.regimes[:-1])))
        if permis or ouvert: l["permis"] += dt
        if ouvert: l["ouvert"] += dt
        elif permis and gaz > .95 and v > 100 and not ici:
            if not l["ouvert"]: l["attente"] += dt
            if l["attente"] > .2: m["drs"] += s.force * ms * ms * dt
        if pousse is not None and gaz > .95 and 150 < v < 270: l["pousse"][0] += pousse * dt; l["pousse"][1] += dt; m["ers"] += ERS_WKG * max(0.0, 1 - pousse) / ms * dt if (charge or 0) >= CHARGE else 0
        for k in m: m[k] -= m[k] * AIR * dt; l["s"][k] += m[k] / ms * dt
    def _bilan(s, l, dur, charge):
        x = l["x"]; S = l["s"]; F = []; P = []
        import lignes_direct as LD
        if l["vmin"] < .45 * x["v_a"] or dur > 2.2 * x["ia_s"]: s.der.pop(x["id"], None); return {"ligne": x["id"], "nom": x["nom"], "note": None, "pourquoi": "incident ou arrêt dans la ligne", "toi_s": round(dur, 2), "ia_s": round(x["ia_s"], 2), "causes": []}
        for g, r in l["pas"]:
            e = r - s.ideal.get(g, 12600); c = LD.K_RAPPORT * max(0, abs(e) - 200) ** 2; k = "tard" if r > LD.TARD else "tot" if r < LD.TOT else None; P.append({"de": g, "vers": g + 1, "regime": round(r), "ideal": round(s.ideal.get(g, 12600)), "verdict": k, "perdu_s": round(c, 3)})
        R = [q for q in P if q["verdict"] and 2 <= q["de"] <= 7]
        for k in ("tard", "tot"):
            Q = [q for q in R if q["verdict"] == k]
            if Q: q = max(Q, key=lambda q: q["perdu_s"]); a, b = _passe(q["de"], k == "tard"); F.append({"code": "rapport_" + k, "de": q["de"], "perdu_s": sum(z["perdu_s"] for z in Q), "dit": a, "rappel": b})
        E = {"sortie": S["sortie"], "gaz": S["gaz"], "leve": S["leve"], "courbe": S["courbe"], "drs_oublie" if not l["ouvert"] else "drs_tard": S["drs"] if l["permis"] > 1 and (not l["ouvert"] or l["attente"] > LD.DRS_TARD_S) else 0, "ers": S["ers"] if (charge or 0) >= CHARGE else 0}
        F += [{"code": k, "perdu_s": w, "dit": TEXTE[k][0], "rappel": TEXTE[k][1]} for k, w in E.items()]; F = [dict(q, perdu_s=round(q["perdu_s"], 2)) for q in sorted(F, key=lambda q: -q["perdu_s"]) if q["perdu_s"] >= DIRE_S]
        ec = dur - x["ia_s"]; tot = sum(q["perdu_s"] for q in F)
        if tot > ec > 0: F = [dict(q, perdu_s=round(q["perdu_s"] * ec / tot, 2)) for q in F]; F = [q for q in F if q["perdu_s"] >= DIRE_S]
        pm = l["pousse"]; r = {"ligne": x["id"], "nom": x["nom"], "apres": x["apres"], "avant": x["avant"], "note": note_de(dur, x["ia_s"], x["lente_s"]), "estime": x["estime"], "explique_s": round(tot, 2), "toi_s": round(dur, 2), "ia_s": round(x["ia_s"], 2), "ecart_s": round(ec, 2), "v_sortie": round(l["v0"]), "v_sortie_ia": x["v_a"], "v_max": round(l["vmax"]), "v_max_ia": x["v_max"], "rapports": P,
             "drs": {"permis_s": round(l["permis"], 1), "ouvert_s": round(l["ouvert"], 1), "retard_s": round(l["attente"], 1)}, "ers": {"poussee_pct": round(100 * pm[0] / pm[1]) if pm[1] > .5 else None, "batterie_debut_pct": None if l["charge0"] is None else round(100 * l["charge0"]), "batterie_fin_pct": None if charge is None else round(100 * charge)}, "causes": F}
        s.der[x["id"]] = r; return r
    def rappel(s, t, avant_frein=None, duree=None, en_virage=False):
        """Au début d'une ligne déjà notée : « Rappelle-toi. De quatre en cinq, plus tôt. », ou None. Une seule fois par passage, dans les 4 premières secondes."""
        if s.att is None or en_virage: return None
        t0, i = s.att
        if t - t0 > 4: s.att = None; return None
        q = s.der.get(i); f = next((c for c in q["causes"] if c.get("rappel") and c["perdu_s"] >= RAPPEL_S), None) if q and (q["note"] or 0) and q["ecart_s"] >= RAPPEL_S else None
        if f is None: s.att = None; return None
        T = "%s %s" % (RAPPEL, f["rappel"]); d = (duree or (lambda x: .05 * len(x) + .5 * x.count(".") + .5))(T)
        if avant_frein is not None and d + ANNONCE_S > avant_frein: return None
        s.att = None; return T
def phrase(b):
    """« Ligne droite. 62. De quatre en cinq, trop tard. » : la note, puis la plus chère des causes."""
    return None if not b or b.get("note") is None else " ".join(["Ligne droite.", "%d." % b["note"], b["causes"][0]["dit"] if b["causes"] and b["ecart_s"] > 0 else "Rien à corriger."])
def publier(b, chemin=None):
    """Pour la vignette : volet\\ligne_droite.json, la dernière ligne finie."""
    f = chemin or os.path.join(A, "volet", "ligne_droite.json")
    try:
        with open(f + ".part", "w", encoding="utf-8") as h: json.dump(dict(b, t=time.time()), h, ensure_ascii=False)
        os.replace(f + ".part", f); return True
    except OSError: return False
if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    a = sys.argv[1:]; V = None
    if "--vers" in a: i = a.index("--vers"); V = a[i + 1]; del a[i:i + 2]
    if a[:1] == ["textes"]: print("\n".join(toutes()))
    elif a[:1] == ["fabriquer"]:
        for c in a[1:] or sorted(os.listdir(os.path.join(A, "circuits"))):
            if not all(os.path.exists(os.path.join(A, "circuits", c, x)) for x in ("TOUR_IA100.json", "IDEAL_VIRAGES.json")): continue
            try: r = fabriquer(c)
            except Exception as e: print(c, "impossible :", repr(e)); continue
            D = os.path.join(V, c) if V else os.path.join(A, "circuits", c); os.makedirs(D, exist_ok=True); f = os.path.join(D, "LIGNES_IA.json"); json.dump(r, open(f + ".part", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(f + ".part", f)
            print("%s : %d lignes droites, %s" % (c, len(r["lignes"]), ", ".join("%s %.1f s%s" % (q["nom"], q["ia_s"], "*" if q["estime"] else "") for q in r["lignes"])))
