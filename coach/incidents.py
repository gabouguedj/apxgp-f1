# -*- coding: utf-8 -*-
'DÉRAPAGE, PATINAGE, SORTIE, CASSE .'
import json, math, os
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI)
GLISSE, CALME = 1.8, 1.0
BLOQUE, BLOQUE_N = 4.0, 6
PATINE = .15
FINI_S = .8
LOIN_M = 7.0
DEHORS_M = 14.0
VITE_KMH = 15
CHAUD_C = 5
JAUNE, ORANGE, ROUGE = .05, .30, .70
ANNONCE_S = 5.0
VIE_S = 25.0
CAUSE = {"drs": ("DRS ouvert dans la courbe.", "Petit coup de frein avant, et il se ferme."),
         "reprise": ("Gaz remis d'un coup dans la courbe.", "Remets-les doucement."),
         "gaz": ("Trop de gaz, volant braqué.", "Volant droit d'abord, gaz ensuite."),
         "gaz_droit": ("Gaz trop brusques.", "Enfonce la pédale plus doucement."),
         "frein": ("Tu freines encore en tournant.", "Relâche le frein avant de braquer."),
         "lever": ("Pied levé d'un coup dans la courbe.", "Lève avant, jamais dedans."),
         "vite_frein": ("Tu arrivais trop vite.", "Freine plus fort."), "vite_tot": ("Tu arrivais trop vite.", "Freine plus tôt."),
         "bord": ("Deux roues ont mordu le bord.", "Reviens doucement, sans coup de volant."),
         "bloque": ("Frein trop fort.", "Relâche un peu, elles repartent."),
         "loin": ("Tu étais trop loin de la bonne ligne.", "Reviens dessus avant d'accélérer.")}
QUOI = {"tete": "Tête-à-queue.", "derapage": "Dérapage.", "patinage": "Ça patine.", "sortie": "Sortie de piste.", "large": "Trop large.", "bloque": "Roues avant bloquées."}
DEGRES = (5, 10, 15, 20, 30, 40, 50)
def _deg(n): return "Tes pneus ont pris %d degrés." % n
DE_TROP = (20, 30, 40, 50, 60, 70, 80, 90, 100)
def _trop(n): return "%d kilomètres-heure de trop." % n
STAND = "Rentre au stand."
def registre():
    try: return json.load(open(os.path.join(ICI, "REGISTRE_CASSE.json"), encoding="utf-8"))
    except Exception: return {"pieces": []}
def toutes():
    """Toutes les phrases possibles, en bouts fixes : la liste à donner à la fabrique des voix."""
    L = list(QUOI.values()) + [x for c in CAUSE.values() for x in c] + [_deg(n) for n in DEGRES] + [_trop(n) for n in DE_TROP] + [STAND]
    for p in registre()["pieces"]: L += [p[k] for k in ("dit_jaune", "dit_orange", "consequence_dite") if p.get(k)]
    return list(dict.fromkeys(L))
def _rond(x, L): return min(L, key=lambda n: abs(n - x)) if x >= L[0] * .75 else None
class Ligne:
    """La ligne et la vitesse de l'IA à 100 % (circuits\\<c>\\TOUR_MODELE_IA.json, calées sur la ligne de départ)."""
    def __init__(s, dossier, L):
        s.L = float(L or 0); s.V = s.T = None
        try: J = json.load(open(os.path.join(dossier, "TOUR_MODELE_IA.json"), encoding="utf-8")); s.V = J["profil_kmh_500"]; s.T = [(q[1], q[2]) for q in J["trajectoire"]]
        except Exception: pass
    def vitesse(s, npos): return s.V[int(npos % 1.0 * len(s.V)) % len(s.V)] if s.V else None
    def ecart(s, npos, x, z):
        """Mètres entre lui et la ligne de l'IA, de côté ; None si on ne sait pas."""
        if not s.T or x in (None, "") or z in (None, ""): return None
        n = len(s.T); i = int(npos % 1.0 * n); b = 1e9
        for k in range(i - 6, i + 7): a = s.T[k % n]; b = min(b, math.hypot(a[0] - x, a[1] - z))
        return b if b < 200 else None
class Suivi:
    def __init__(s, dossier=None, L=0, virages=None, garder=None):
        s.ia = Ligne(dossier, L); s.L = float(L or 0); s.garder = garder or (lambda x: None); s.h = []; s.e = None; s.file = []; s.rouge = False; s.d = None; s.dv = None; s.der = {}; s.t_p = None; s.val = 1
        s.vir = [(f["entree"]["npos_freinage"], (f["sortie"]["npos"] + 60.0 / max(s.L, 1000)) % 1.0, f["nom"]) for f in (virages or [])]
    def _virage(s, npos): return next((n for a, b, n in s.vir if (npos - a) % 1.0 < (b - a) % 1.0), None)

    def mesure(s, t, npos, v, gaz, frein, volant, rapport, drs, pat, glisse, pneus=None, valide=1, voie=False, x=None, z=None):
        """pat : (arrière gauche, arrière droite) ; glisse : (AvG, AvD, ArG, ArD) ; pneus : 4 températures. Rend la fiche d'un incident fini, ou None."""
        r = None; p = s.h[-1] if s.h else None
        if p and (abs((npos - p["n"] + .5) % 1.0 - .5) * s.L > 60 or t - p["t"] > 1.5):
            if s.e: r = s._finir(t)
            s.h = []
        m = {"t": t, "n": npos, "v": v, "g": gaz, "f": frein, "vol": volant, "drs": bool(drs), "pat": max(pat), "ar": max(glisse[2], glisse[3]), "av": max(glisse[0], glisse[1]), "T": max(pneus) if pneus else None, "ec": None, "bord": False}
        if x not in (None, ""): m["ec"] = s.ia.ecart(npos, x, z)
        g_, d_ = min(glisse[0], glisse[2]), min(glisse[1], glisse[3]); m["bord"] = max(g_, d_) >= .5 and min(g_, d_) < .4 * max(g_, d_) and (m["ec"] or 0) >= 4
        s.h.append(m)
        while s.h and t - s.h[0]["t"] > 4.0: s.h.pop(0)
        perdu = s.val and not valide; s.val = valide
        if voie: s.e = None if s.e is None else s.e; return r
        e = s.e
        if e is None:
            if v < 40: return r
            q = s.h[-3:]; part = len(q) == 3 and all(a["ar"] >= GLISSE for a in q[1:]); patine = len(q) == 3 and all(a["pat"] >= PATINE and a["ar"] >= CALME for a in q) and gaz > .25
            loin = len(q) == 3 and all((a["ec"] or 0) >= LOIN_M for a in q) and v > 60 and (perdu or (s.ia.vitesse(npos) or 0) > 0 and len(s.h) > 20 and s.h[-20]["ec"] is not None and s.h[-20]["ec"] < LOIN_M - 2)
            k6 = s.h[-BLOQUE_N:]; bloque = not (part or patine) and len(k6) == BLOQUE_N and v > 50 and all(a["av"] >= BLOQUE and a["f"] > .2 and a["ar"] < GLISSE for a in k6)
            if not (part or patine or loin or bloque): return r
            i = len(s.h) - 1
            while i > 0 and (s.h[i]["ar"] >= CALME if part or patine else s.h[i]["av"] >= 2 if bloque else (s.h[i]["ec"] or 0) >= 4.0) and t - s.h[i]["t"] < 1.5: i -= 1
            s.e = {"quoi": "derapage" if part else "patinage" if patine else "bloque" if bloque else "sortie", "i": s.h[i], "avant": [dict(a) for a in s.h[:i + 1]], "pendant": [dict(a) for a in s.h[i + 1:]], "ar": m["ar"], "vmin": v, "ec": m["ec"] or 0, "T": m["T"], "calme": None, "invalide": bool(perdu)}
            return r
        e["ar"] = max(e["ar"], m["ar"]); e["vmin"] = min(e["vmin"], v); e["ec"] = max(e["ec"], m["ec"] or 0); e["invalide"] |= bool(perdu)
        if m["T"] is not None: e["T"] = max(e["T"] or 0, m["T"])
        if len(e["pendant"]) < 40: e["pendant"].append(dict(m))
        if m["ar"] >= GLISSE and e["quoi"] == "patinage": e["quoi"] = "derapage"
        if m["ar"] < CALME and m["pat"] < PATINE and m["av"] < 2.5 and (m["ec"] is None or m["ec"] < LOIN_M or v < 40): e["calme"] = e["calme"] or t
        else: e["calme"] = None
        if v < 25 or e["calme"] and t - e["calme"] >= FINI_S or t - e["i"]["t"] > 12: return s._finir(t) or r
        return r
    def _finir(s, t):
        e, s.e = s.e, None; i = e["i"]; k, trop = s._cause(e); q = e["quoi"]
        if q in ("derapage", "sortie") and (e["ar"] > 15 or e["vmin"] < 25): q = "tete"
        if q != "tete" and (e["ec"] >= DEHORS_M and q != "bloque" or i["v"] > 150 and e["ar"] > 5 and e["vmin"] < .4 * i["v"]): q = "sortie"
        elif q == "sortie" and not e["invalide"]: q = "large"
        T0 = i["T"]; chaud = None if T0 is None or not e["T"] else e["T"] - T0; nom = s._virage(i["n"])
        r = {"quoi": q, "cause": k, "npos": round(i["n"], 5), "m": round(i["n"] * s.L) if s.L else None, "virage": nom, "v": round(i["v"]), "v_ia": s.ia.vitesse(i["n"]), "trop_kmh": trop, "gaz": round(i["g"], 2), "frein": round(i["f"], 2), "volant": round(i["vol"], 3), "drs": i["drs"], "glisse": round(e["ar"], 1), "ecart_m": round(e["ec"], 1) if e["ec"] else None, "v_apres": round(e["vmin"]), "chaud_c": None if chaud is None else round(chaud, 1), "pneus_c": e["T"] and round(e["T"]), "tour_perdu": e["invalide"]}
        r["dit"] = s._phrase(r); r["tu"] = None if r["dit"] else "cause inconnue"
        if q == "patinage" and nom and r["dit"]: r["dit"] = None; r["tu"] = "le coach du virage le dit déjà"
        if s.t_p is not None and i["t"] - s.t_p < 10 and i["v"] < 100 or i["v"] < 60 and (r["v_ia"] or 0) > 120: r["dit"] = None; r["tu"] = "il roulait à peine : départ, ou il repart"
        s.t_p = t if q in ("tete", "sortie") else s.t_p; s.garder({"genre": "incident", **r})
        if r["dit"]: s._attendre(t, "incident", r["dit"], (k, round(i["n"] * s.L / 150)))
        return r
    def _cause(s, e):
        """(cause, km/h de trop). L'ordre compte : la plus sûre d'abord. Regarde la seconde d'avant et les 3 dixièmes d'après le début."""
        i = e["i"]; H = [a for a in e["avant"] if i["t"] - a["t"] <= 1.0]; D = H + [a for a in e["pendant"] if a["t"] - i["t"] <= .35]; vol = max(abs(a["vol"]) for a in D); C = vol > .035
        trop = max((a["v"] - (s.ia.vitesse(a["n"]) or 999) for a in D), default=0); trop = round(trop) if trop > -900 else None
        if any(a["drs"] for a in D) and C: return "drs", trop
        if e["quoi"] == "bloque": return "bloque", trop
        P = [a for a in e["avant"] if i["t"] - a["t"] <= 2.0] + D; gmin = min(a["g"] for a in P); vite = i["v"] > 150
        if e["quoi"] == "sortie" and trop is not None and trop >= VITE_KMH: return s._trop(e, trop)
        K = [i] + e["pendant"][:4]
        if max(a["f"] for a in K) > .15 and C and min(a["g"] for a in K) < .3 and max(a["g"] for a in K[1:] or K) < .5: return ("frein", trop) if trop is None or trop < 2 * VITE_KMH else s._trop(e, trop)
        if vite and sum(a["bord"] for a in P) >= 2: return "bord", trop
        if (i["ec"] or 0) >= LOIN_M - 1.5 and vite and gmin > .8: return "loin", trop
        if max(a["g"] for a in D[-7:]) > .15 and max(a["pat"] for a in e["avant"][-3:] + e["pendant"][:8]) >= .08:
            if max(abs(a["vol"]) for a in [i] + e["avant"][-4:] + e["pendant"][:6]) <= .035: return "gaz_droit", trop
            return ("reprise" if vite and gmin < .5 and max(a["g"] for a in D) > .9 else "gaz"), trop
        if C and H and H[0]["g"] > .8 and min(a["g"] for a in D) < .2 and max(a["f"] for a in D) < .1: return "lever", trop
        if trop is not None and trop >= VITE_KMH: return s._trop(e, trop)
        if (i["ec"] or 0) >= LOIN_M - 1: return "loin", trop
        return "inconnue", trop
    def _trop(s, e, trop): return "vite_frein" if .1 < max(a["f"] for a in e["avant"]) < .75 else "vite_tot", trop
    def _phrase(s, r):
        if r["cause"] not in CAUSE: return None
        c, conseil = CAUSE[r["cause"]]; L = [QUOI[r["quoi"]], c]; n = _rond(r["trop_kmh"] or 0, DE_TROP) if r["cause"].startswith("vite") else None
        if n: L[1:] = [c, _trop(n)]
        L.append(conseil); d = _rond(r["chaud_c"] or 0, DEGRES)
        if d and d >= 10 or d and r["quoi"] == "patinage": L.append(_deg(d))
        return " ".join(L)

    def casse(s, t, degats):
        """degats : les 9 parts du jeu, dans l'ordre de REGISTRE_CASSE.json (avant, arrière, gauche, droite, total, suspensions AvG, AvD, ArG, ArD), 0 à 1. Attend une seconde que le choc soit fini."""
        d = [float(x) for x in degats]
        if s.d is None or sum(d) < sum(s.d) - .01: s.d = d; s.dv = None; s.rouge = s.rouge and max(d) >= ROUGE; return None
        if max(b - a for a, b in zip(s.d, d)) > .002 and s.dv is None: s.dv = [t, s.d, d]
        if s.dv is None: return None
        if d != s.dv[2]: s.dv[0] = t; s.dv[2] = d
        if t - s.dv[0] < 1.0: return None
        a = s.dv[1]; s.dv = None; s.d = d; P = [(b - a_, b, p) for a_, b, p in zip(a, d, registre()["pieces"]) if p.get("consequence_dite") and b - a_ >= JAUNE]
        if not P: return None
        plus, part, p = max(P, key=lambda q: q[0]); c = "rouge" if max(b for _, b, _ in P) >= ROUGE else "orange" if part >= ORANGE else "jaune"
        r = {"quoi": "casse", "piece": p["cle"], "nom": p["nom"], "part": round(part, 2), "couleur": c, "toutes": {q["cle"]: round(b, 2) for _, b, q in P}, "consequence": p["consequence"]}
        r["dit"] = STAND if c == "rouge" else "%s %s" % (p["dit_" + c], p["consequence_dite"])
        if s.rouge: r["dit"] = None
        s.rouge |= c == "rouge"; s.garder({"genre": "casse", **r})
        if r["dit"]: s._attendre(t, "casse", r["dit"], ("casse", p["cle"], c))
        return r

    def _attendre(s, t, genre, texte, cle):
        if t - s.der.get(cle, -99) < 20: return
        s.der[cle] = t; s.file = [q for q in s.file if q["genre"] != genre] + [{"t": t, "genre": genre, "texte": texte}]; s.file.sort(key=lambda q: q["genre"] != "casse")
    def a_dire(s, t, avant_frein=None, en_virage=False, duree=None):
        """(texte, genre) à donner à la régie maintenant, ou None. L'annonce du virage qui arrive garde sa place : il faut le temps de la phrase ET celui de l'annonce avant le freinage."""
        s.file = [q for q in s.file if t - q["t"] < VIE_S]
        if not s.file or en_virage or s.e is not None: return None
        q = s.file[0]; T = q["texte"]; d = duree or (lambda x: .05 * len(x) + .5 * x.count(".") + .5)
        if avant_frein is not None and d(T) + ANNONCE_S > avant_frein:
            B = T.replace(". ", ".|").split("|"); T = next((x for x in (" ".join(B[:-1]) if B[-1].startswith("Tes pneus") else "", " ".join(B[1:3]) if len(B) > 2 else "") if x and d(x) + ANNONCE_S <= avant_frein), None)
            if T is None: return None
        s.file.remove(q); return T, q["genre"]
def degats(g):
    d = g.car_damage; return [d.damage_front, d.damage_rear, d.damage_left, d.damage_right, d.damage_center, d.damage_suspension_lf, d.damage_suspension_rf, d.damage_suspension_lr, d.damage_suspension_rr]
def tic(s, t, g, p, xz=("", "")):
    """L'appel de l'enregistreur : une mesure du jeu, rien d'autre à préparer."""
    r = s.mesure(t, g.npos, p.speed_kmh, p.gas, p.brake, p.steer_angle, p.gear - 1, bool(g.electronics.is_drs_open) or p.drs > 0, (p.slip_ratio[2], p.slip_ratio[3]), p.wheel_slip, p.tyre_core_temperature, int(g.is_valid_lap), bool(g.is_in_pit_lane) or bool(g.is_in_pit_box), *xz)
    c = s.casse(t, degats(g)); return [q for q in (r, c) if q]
if __name__ == "__main__":
    import sys
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    print("\n".join(toutes()))
