# -*- coding: utf-8 -*-
'Fiche IDÉALE de chaque virage .'
import csv, json, math, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(ICI); sys.path.insert(0, ICI) if ICI not in sys.path else None
import echelle as EC

def lisser(v, k):
    n = len(v); out = []
    for i in range(n):
        a = max(0, i - k); b = min(n, i + k + 1); out.append(sum(v[a:b]) / (b - a))
    return out

def interp(xs, ys, x):
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if xs[m] <= x: lo = m
        else: hi = m
    t = (x - xs[lo]) / ((xs[hi] - xs[lo]) or 1e-9); return ys[lo] + t * (ys[hi] - ys[lo])

def base(nom): return nom.replace("[C]", "").strip()

def tour_reel(fichier):
    """Tour réel OpenF1 -> liste (fraction du tour, vitesse, gaz, frein, rapport, régime), la distance = somme vitesse x temps."""
    car = [r for r in csv.DictReader(open(fichier, encoding="utf-8"), delimiter=";") if r["source"] == "car" and r["vitesse_kmh"] not in ("", "None")]
    car.sort(key=lambda r: float(r["t_s"]))
    d = [0.0]
    for a, b in zip(car, car[1:]):
        d.append(d[-1] + (float(a["vitesse_kmh"]) + float(b["vitesse_kmh"])) / 2 / 3.6 * (float(b["t_s"]) - float(a["t_s"])))
    tot = d[-1] or 1.0
    return [(x / tot, float(r["vitesse_kmh"]), float(r["gaz_pct"] or 0), float(r["frein_0_100"] or 0), int(float(r["rapport"] or 0)), float(r["regime"] or 0))
            for x, r in zip(d, car)], tot, float(car[-1]["t_s"])

def construire(circuit, nom_openf1=None):
    dos = os.path.join(RACINE, "circuits", circuit)
    carte = json.load(open(os.path.join(dos, "CARTE.json"), encoding="utf-8"))
    modele = json.load(open(os.path.join(dos, "TOUR_MODELE_IA.json"), encoding="utf-8"))
    refv = json.load(open(os.path.join(dos, "REFERENCE_VIRAGES.json"), encoding="utf-8"))
    L = float(refv.get("longueur_m") or 0) or 5000.0
    noms_off = {}
    f_noms = os.path.join(dos, "NOMS_OFFICIELS.json")
    if os.path.exists(f_noms): noms_off = json.load(open(f_noms, encoding="utf-8"))["virages"]

    p = modele["profil_kmh_500"]; N = EC.points(2000, L); pt = lambda x: EC.part(x, L); ch = EC.chiffres(L)
    xs = [i / len(p) for i in range(len(p))] + [1.0]; ys = list(p) + [p[0]]
    v = lisser([interp(xs, ys, i / N) for i in range(N)], 3)
    ds = L / N
    acc = lisser([(v[(i + 1) % N] / 3.6) ** 2 / (2 * ds) - (v[i] / 3.6) ** 2 / (2 * ds) for i in range(N)], 4)

    tr = sorted(modele["trajectoire"]); tn = [t[0] for t in tr]; tx = [t[1] for t in tr]; tz = [t[2] for t in tr]
    X = lisser([interp(tn, tx, i / N) for i in range(N)], 6); Z = lisser([interp(tn, tz, i / N) for i in range(N)], 6)
    courb = []
    for i in range(N):
        a, b, c = (i - 8) % N, i, (i + 8) % N
        ax, az, bx, bz, cx, cz = X[a], Z[a], X[b], Z[b], X[c], Z[c]
        aire2 = (bx - ax) * (cz - az) - (bz - az) * (cx - ax)
        la = math.hypot(bx - ax, bz - az); lb = math.hypot(cx - bx, cz - bz); lc = math.hypot(cx - ax, cz - az)
        courb.append(2 * aire2 / (la * lb * lc) if la * lb * lc > 1e-6 else 0.0)
    courb = lisser(courb, 4)

    reels = {}
    if nom_openf1:
        for pil in ("LEC", "HAM"):
            f = os.path.join(RACINE, "references", "f1_reel", "%s_2025_Q_%s.csv" % (nom_openf1, pil))
            if os.path.exists(f):
                try: reels[pil] = tour_reel(f)
                except Exception as e: print("tour réel illisible", pil, e)
    idx = lambda n: int(round(n * N)) % N
    out = {"circuit": circuit, "longueur_m": L, "source_jeu": refv.get("source"), "tour_ia_ms": refv.get("tour_ms"),
           "source_reel": {k: {"tour_s": round(t[2], 3), "mesures": len(t[0])} for k, t in reels.items()},
           "methode": "IA du jeu = trajectoire et vitesses ; vraie SF-25 (OpenF1) = rapports [C : vraie voiture, pas le jeu]", "virages": []}
    V = carte["virages"]
    decal = {}
    for pil, (tour, tot, _) in reels.items():
        ecarts = []
        for cv in V:
            z = [i for i in range(idx(cv["npos_debut_freinage"]), idx(cv["npos_sortie"]))]
            if not z: continue
            ic = min(z, key=lambda i: v[i]) / N
            loc = [t for t in tour if ic - 0.06 <= t[0] <= ic + 0.06]
            if loc: ecarts.append(min(loc, key=lambda t: t[1])[0] - ic)
        ecarts.sort(); decal[pil] = ecarts[len(ecarts) // 2] if ecarts else 0.0
    out["decalage_reel_m"] = {k: round(d * L) for k, d in decal.items()}
    for k, cv in enumerate(V):
        nom = base(cv["nom"]); off = noms_off.get(nom, {})
        n0 = cv["npos_debut_freinage"] - pt(0.030); n1 = min(cv["npos_sortie"] + pt(0.012), 1 - 4 / L)
        if k > 0: n0 = max(n0, V[k - 1]["npos_sortie"] + pt(0.002))
        i0, i1 = idx(n0), idx(n1)
        zone = list(range(i0, i1))
        i_corde = min(zone[len(zone) // 4:], key=lambda i: v[i])

        i_fr = None; i = i_corde
        while i > i0:
            if acc[i] < -5.0: i_fr = i
            elif i_fr is not None and acc[i] > -1.0 and all(acc[j] > -2.0 for j in range(max(i0, i - 10), i)): break
            i -= 1
        if i_fr is None: i_fr = max(zone[:max(1, zone.index(i_corde))], key=lambda i: v[i])
        dec_max = min(acc[i_fr:i_corde + 1] or [0.0])

        i_gaz = next((i for i in range(i_corde, i1 - 8) if all(acc[j] > 2.0 for j in range(i, i + 8))), i_corde)

        fen = [i for i in zone if abs(i - i_corde) <= int(pt(0.030) * N)]
        i_geo = max(fen, key=lambda i: abs(courb[i])); cmax = abs(courb[i_geo]) or 1e-9; sens = 1 if courb[i_geo] > 0 else -1
        i_braq = i_geo
        while i_braq > i0 and abs(courb[i_braq]) > 0.30 * cmax and courb[i_braq] * sens > 0: i_braq -= 1
        i_fin = i_geo
        while i_fin < i1 - 1 and abs(courb[i_fin]) > 0.30 * cmax and courb[i_fin] * sens > 0: i_fin += 1
        i_sortie = idx(cv["npos_sortie"])

        double = not (i_fr < i_braq < i_corde); i_dern = None
        if double:
            loc = [i for i in range(i_corde - int(30 / ds), i_corde + int(8 / ds) + 1)]; s_av = 1 if sum(courb[i] for i in loc if i <= i_corde) > 0 else -1
            i_p = max(loc, key=lambda i: courb[i] * s_av); i_dern = i_p
            while i_dern > i0 and courb[i_dern] * s_av > 0.5 * courb[i_p] * s_av: i_dern -= 1
        fiche = {"nom": nom, "numero": off.get("numero", cv.get("numero")), "dire": off.get("dire", nom), "type": off.get("type"),
                 "zone": [round(n0, ch), round(n1, ch)],
                 "entree": {"npos_freinage": round(i_fr / N, ch), "vitesse_arrivee_kmh": round(v[i_fr], 1), "deceleration_max_g": round(-dec_max / 9.81, 2),
                            "npos_braquage": round(i_braq / N, ch), **({"npos_braquage_dernier": round(i_dern / N, ch)} if double else {})},
                 "corde": {"npos": round(i_corde / N, ch), "vitesse_kmh": round(v[i_corde], 1), "npos_corde_geometrique": round(i_geo / N, ch),
                           "rayon_mini_m": round(1 / cmax, 1)},
                 "sortie": {"npos_gaz": round(i_gaz / N, ch), "npos_fin_braquage": round(i_fin / N, ch), "npos": round(i_sortie / N, ch),
                            "vitesse_kmh": round(v[i_sortie], 1), "acceleration_g": round(max(acc[i_corde:i_sortie + 1] or [0.0]) / 9.81, 2)},
                 "profil_ia": [[round(i / N, ch), round(v[i], 1)] for i in range(i0, i1, 5)],
                 "reel": {}}
        for pil, (tour, tot, _) in reels.items():
            dec = decal.get(pil, 0.0)
            cible = i_corde / N + dec
            loc = [t for t in tour if n0 + dec - 0.004 <= t[0] <= n1 + dec + 0.004]
            pres = [t for t in loc if abs(t[0] - cible) <= 0.012] or loc
            if len(loc) < 4: continue
            mi = min(pres, key=lambda t: t[1]); j = loc.index(mi)
            avant = loc[:j + 1]; apres = loc[j:]
            fr_on = next((t for t in avant if t[3] >= 50), None)
            fr_off = next((t for t in reversed(avant) if t[3] >= 50), None)
            plein = next((t for t in apres if t[2] >= 98), None)
            repr_ = next((t for t in apres if t[2] >= 20), None)
            fin = min(apres, key=lambda t: abs(t[0] - (cv["npos_sortie"] + dec)))
            g = lambda t: t and round(t[0] - dec, 4)
            fiche["reel"][pil] = {"npos_corde": g(mi), "vitesse_corde_kmh": mi[1], "rapport_corde": mi[4],
                                  "rapport_arrivee": avant[0][4], "rapport_sortie": fin[4], "vitesse_sortie_kmh": fin[1],
                                  "npos_frein": g(fr_on), "npos_frein_relache": g(fr_off),
                                  "npos_reprise_gaz": g(repr_), "npos_plein_gaz": g(plein)}
        rr = [x["rapport_corde"] for x in fiche["reel"].values() if x.get("rapport_corde")]
        rs = [x["rapport_sortie"] for x in fiche["reel"].values() if x.get("rapport_sortie")]
        fiche["rapport_corde_vraie_f1"] = min(rr) if rr else None
        fiche["rapport_sortie_vraie_f1"] = min(rs) if rs else None
        import arbre_virage as _AV
        fiche["rapport_corde"] = _AV.bon_rapport(fiche["corde"]["vitesse_kmh"]); fiche["rapport_sortie"] = _AV.bon_rapport(fiche["sortie"]["vitesse_kmh"], 13300)
        out["virages"].append(fiche)
    json.dump(out, open(os.path.join(dos, "IDEAL_VIRAGES.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out

if __name__ == "__main__":
    o = construire(sys.argv[1] if len(sys.argv) > 1 else "imola", sys.argv[2] if len(sys.argv) > 2 else None)
    print("réel :", o["source_reel"], "| décalage (m) :", o.get("decalage_reel_m"))
    for f in o["virages"]:
        e, c, s = f["entree"], f["corde"], f["sortie"]
        print("V%-2s %-15s frein %.4f (%3.0f km/h, %.1f g) braquage %.4f | corde %.4f %5.1f km/h (géo %.4f, R %3.0f m) | gaz %.4f sortie %.4f %5.1f km/h | rapports réels corde %s sortie %s %s" % (
            f["numero"], f["nom"], e["npos_freinage"], e["vitesse_arrivee_kmh"], e["deceleration_max_g"], e["npos_braquage"], c["npos"], c["vitesse_kmh"],
            c["npos_corde_geometrique"], c["rayon_mini_m"], s["npos_gaz"], s["npos"], s["vitesse_kmh"], f["rapport_corde"], f["rapport_sortie"],
            {k: (x["vitesse_corde_kmh"], x["rapport_corde"]) for k, x in f["reel"].items()}))
