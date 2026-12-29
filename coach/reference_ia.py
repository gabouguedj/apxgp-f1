# -*- coding: utf-8 -*-
'Référence IA :'
try:
    sys_ = __import__("sys"); sys_.stdout.reconfigure(encoding="utf-8")
except Exception: pass
import json, math, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(ICI, "REFERENCE_IA100.json")
NB = 100

def lire(chemin):
    entete, mesures = {}, []
    for l in open(chemin, encoding="utf-8"):
        o = json.loads(l)
        if o.get("entete"): entete = o
        else: mesures.append(o)
    return entete, mesures

def traces(mesures):
    """{id: [(t, x, z)]} ; on garde x et z (le plan du sol), y est la hauteur."""
    tr = {}
    for m in mesures:
        for cid, x, y, z in m["c"]:
            tr.setdefault(cid, []).append((m["t"], x, z))
    return tr

def fil_du_joueur(mesures):
    pid = mesures[0]["pid"] if mesures else None
    cases = [[0.0, 0.0, 0] for _ in range(400)]
    for m in mesures:
        for cid, x, y, z in m["c"]:
            if cid == m["pid"] and 0 <= m["np"] < 1:
                c = cases[int(m["np"] * 400)]; c[0] += x; c[1] += z; c[2] += 1
    pleines = sum(1 for c in cases if c[2])
    if pleines < 360: return None
    pts = [(i / 400, c[0] / c[2], c[1] / c[2]) for i, c in enumerate(cases) if c[2]]
    return pts

def fil_d_une_voiture(tr, longueur):

    def parcours(t): return sum(math.hypot(b[1] - a[1], b[2] - a[2]) for a, b in zip(t, t[1:]))
    for cid in sorted(tr, key=lambda k: parcours(tr[k]), reverse=True):
        t = tr[cid]; d, chemin = 0.0, [(0.0, t[0][1], t[0][2])]
        depart = next((i for i in range(1, len(t)) if math.hypot(t[i][1] - t[i - 1][1], t[i][2] - t[i - 1][2]) > 1.0), 0)
        t = t[depart:]; chemin = [(0.0, t[0][1], t[0][2])] if t else []
        for (t0, x0, z0), (t1, x1, z1) in zip(t, t[1:]):
            d += math.hypot(x1 - x0, z1 - z0); chemin.append((d, x1, z1))
            if d > 0.8 * (longueur or 1000) and math.hypot(x1 - t[0][1], z1 - t[0][2]) < 20:
                return [(dd / d, x, z) for dd, x, z in chemin]
    return None

def densifier(pts, pas=2.0):
    out = []
    for (p0, x0, z0), (p1, x1, z1) in zip(pts, pts[1:] + [(pts[0][0] + 1, pts[0][1], pts[0][2])]):
        n = max(1, int(math.hypot(x1 - x0, z1 - z0) / pas))
        for k in range(n):
            f = k / n; out.append(((p0 + f * (p1 - p0)) % 1.0, x0 + f * (x1 - x0), z0 + f * (z1 - z0)))
    return out

class Fil:
    def __init__(self, pts, cellule=30.0):
        self.pts, self.c, self.grille = pts, cellule, {}
        for i, (p, x, z) in enumerate(pts):
            self.grille.setdefault((int(x // cellule), int(z // cellule)), []).append(i)
    def avancement(self, x, z, p_avant=None):
        cx, cz = int(x // self.c), int(z // self.c); cand = []
        for r in (1, 2, 4, 8):
            for i in range(cx - r, cx + r + 1):
                for j in range(cz - r, cz + r + 1): cand += self.grille.get((i, j), [])
            if cand: break
        if not cand: return None, None
        def score(i):
            p, px, pz = self.pts[i]; d = math.hypot(px - x, pz - z)
            if p_avant is not None:
                dp = min(abs(p - p_avant), 1 - abs(p - p_avant)); d += 0 if dp < 0.03 else 200 * dp
            return d
        i = min(set(cand), key=score); return self.pts[i][0], math.hypot(self.pts[i][1] - x, self.pts[i][2] - z)

def analyser_voiture(t, fil, longueur):
    av, p_avant = [], None
    for (tt, x, z) in t:
        p, ecart = fil.avancement(x, z, p_avant)
        if p is None or ecart > 40: p_avant = None; continue
        av.append((tt, p, x, z)); p_avant = p

    v = [0.0]
    for (t0, p0, x0, z0), (t1, p1, x1, z1) in zip(av, av[1:]):
        v.append(math.hypot(x1 - x0, z1 - z0) / (t1 - t0) * 3.6 if t1 > t0 else v[-1])
    v = [sum(v[max(0, i - 2):i + 3]) / len(v[max(0, i - 2):i + 3]) for i in range(len(v))]

    P, tours, prec = [], 0, None
    for (tt, p, x, z) in av:
        if prec is not None:
            if prec > 0.85 and p < 0.15: tours += 1
            elif prec < 0.15 and p > 0.85: tours -= 1
        P.append(tours + p); prec = p
    def instant(cible):
        for k in range(1, len(P)):
            if P[k - 1] < cible <= P[k] and P[k] - P[k - 1] < 0.2:
                f = (cible - P[k - 1]) / (P[k] - P[k - 1]); return av[k - 1][0] + f * (av[k][0] - av[k - 1][0])
        return None
    res = []
    for n in range(1, tours + 1):
        b = [instant(n - 1 + q) for q in (0.0001, 1 / 3, 2 / 3)] + [instant(n)]
        if None in b: continue
        if n == 1 and P and P[0] > 0.05: continue
        prof = [[0.0, 0] for _ in range(NB)]
        for k, (tt, p, x, z) in enumerate(av):
            if b[0] <= tt <= b[3]: c = prof[min(NB - 1, int(p * NB))]; c[0] += v[k]; c[1] += 1
        res.append({"tour": n, "temps_s": round(b[3] - b[0], 3),
                    "secteurs_s": [round(b[1] - b[0], 3), round(b[2] - b[1], 3), round(b[3] - b[2], 3)],
                    "vmax_kmh": round(max((v[k] for k, a in enumerate(av) if b[0] <= a[0] <= b[3]), default=0), 1),
                    "profil_kmh": [round(c[0] / c[1], 1) if c[1] else None for c in prof]})
    if res:
        med = sorted(r["temps_s"] for r in res)[len(res) // 2]
        for r in res: r["valide"] = 0.9 * med <= r["temps_s"] <= 1.25 * med
    return res

def analyser(chemin, etiquette="IA100"):
    entete, mesures = lire(chemin)
    if not mesures: return {"ok": False, "raison": "enregistrement vide"}
    tr = traces(mesures); longueur = entete.get("longueur_m")
    pts = fil_du_joueur(mesures); origine = "joueur (npos)"
    if not pts: pts = fil_d_une_voiture(tr, longueur); origine = "voiture la plus suivie"
    if not pts: return {"ok": False, "raison": "aucun tour bouclé : impossible de tracer le fil du circuit"}
    fil = Fil(densifier(pts)); pid = mesures[0]["pid"]
    voitures = {}
    for cid, t in tr.items():
        tours = analyser_voiture(t, fil, longueur)
        valides = [r for r in tours if r.get("valide")]
        voitures[cid] = {"joueur": cid == pid, "tours": [{k: v for k, v in r.items() if k != "profil_kmh"} for r in tours],
                         "meilleur": min(valides, key=lambda r: r["temps_s"]) if valides else None}
    ia = {k: v for k, v in voitures.items() if not v["joueur"] and v["meilleur"]}
    best = min(ia.items(), key=lambda kv: kv[1]["meilleur"]["temps_s"]) if ia else None
    circuit = entete.get("circuit", "inconnu")
    entree = {"etiquette": etiquette, "analyse": time.strftime("%Y-%m-%dT%H:%M:%S"), "fichier": os.path.basename(chemin),
              "fil": origine, "longueur_m": longueur, "nb_voitures": len(voitures),
              "nb_tours_ia_valides": sum(sum(1 for r in v["tours"] if r.get("valide")) for k, v in voitures.items() if not v["joueur"]),
              "meilleur_ia": {"id": best[0], **best[1]["meilleur"]} if best else None,
              "joueur": voitures.get(pid, {}).get("meilleur"),
              "voitures": {k: {"joueur": v["joueur"], "tours": v["tours"]} for k, v in voitures.items()}}
    j, b = entree["joueur"], entree["meilleur_ia"]
    if j and b:
        entree["ecart_kmh_par_case"] = [None if (a is None or c is None) else round(a - c, 1)
                                         for a, c in zip(j["profil_kmh"], b["profil_kmh"])]
        entree["ecart_secteurs_s"] = [round(x - y, 3) for x, y in zip(j["secteurs_s"], b["secteurs_s"])]
    return {"ok": True, "circuit": circuit, "entree": entree}

def main():
    if len(sys.argv) < 2: print(__doc__); return
    sortie = sys.argv[sys.argv.index("--sortie") + 1] if "--sortie" in sys.argv else SORTIE
    etiq = sys.argv[sys.argv.index("--etiquette") + 1] if "--etiquette" in sys.argv else "IA100"
    r = analyser(sys.argv[1], etiq)
    if r["ok"]:
        tout = json.load(open(sortie, encoding="utf-8")) if os.path.exists(sortie) else {}
        tout[r["circuit"]] = r["entree"]
        tmp = sortie + ".tmp"; json.dump(tout, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, sortie)
        e = r["entree"]; m = e["meilleur_ia"]
        print(json.dumps({"ok": True, "circuit": r["circuit"], "voitures": e["nb_voitures"], "tours_ia_valides": e["nb_tours_ia_valides"],
                          "meilleur_ia_s": m and m["temps_s"], "joueur_s": e["joueur"] and e["joueur"]["temps_s"],
                          "ecart_secteurs_s": e.get("ecart_secteurs_s"), "sortie": sortie}, ensure_ascii=False))
    else: print(json.dumps(r, ensure_ascii=False))

if __name__ == "__main__":
    main()
