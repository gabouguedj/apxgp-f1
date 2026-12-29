# -*- coding: utf-8 -*-
"Carte des virages + référence par virage tirées du MEILLEUR TOUR DE L'IA ."
import json, math, os, sys, time
src, IA, JO, dossier = sys.argv[1:5]
L = [json.loads(l) for l in open(src, encoding="utf-8") if l.strip()]
M = [m for m in L if m.get("c")]

G = {}
for m in M:
    p = next((c for c in m["c"] if c[0] == JO), None)
    if p: G.setdefault((int(p[1] // 20), int(p[3] // 20)), []).append((p[1], p[3], m["np"]))
def npos_de(x, z, prec):
    best = None
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for (a, b, n) in G.get((int(x // 20) + dx, int(z // 20) + dz), ()):
                d = (a - x) ** 2 + (b - z) ** 2
                if prec is not None: d += (min(abs(n - prec), 1 - abs(n - prec)) * 3000) ** 2 * 0.05
                if best is None or d < best[0]: best = (d, n)
    return None if best is None else best[1]

T, prec = [], None
for m in (M if len({round(n, 2) for v in G.values() for (_, _, n) in v}) >= 50 else []):
    p = next((c for c in m["c"] if c[0] == IA), None)
    if not p: continue
    n = npos_de(p[1], p[3], prec)
    if n is None: continue
    T.append((m["t"], n, p[1], p[3])); prec = n

nps = {round(n, 2) for v in G.values() for (_, _, n) in v}
if len(nps) < 50:
    PJ = [(next(c for c in m["c"] if c[0] == JO), m["np"]) for m in M if any(c[0] == JO for c in m["c"])]
    (_, x0, _, z0), np0 = PJ[len(PJ) // 2]
    PA = [(m["t"], c[1], c[3]) for m in M for c in m["c"] if c[0] == IA]
    dist = [math.hypot(x - x0, z - z0) for (_, x, z) in PA]
    passages = [i for i in range(1, len(PA) - 1) if dist[i] < 40 and dist[i] <= dist[i - 1] and dist[i] <= dist[i + 1]
                and (not 'dernier' in dir() or True)]
    pas = []
    for i in passages:
        if not pas or PA[i][0] - PA[pas[-1]][0] > 30: pas.append(i)
    tours = [(PA[b][0] - PA[a][0], a, b) for a, b in zip(pas, pas[1:]) if PA[b][0] - PA[a][0] > 30]
    if tours:
        tours = [t for t in tours if t[0] >= 0.6 * max(u[0] for u in tours)]
        med = sorted(t[0] for t in tours)[len(tours) // 2]
        tours = [t for t in tours if t[0] <= 1.1 * med] or tours
    if not tours: print(json.dumps({"ok": False, "raison": "l'IA ne repasse pas à côté du joueur : pas de tour"})); sys.exit(1)
    duree, a, b = min(tours); lap = PA[a:b + 1]
    cum = [0.0]
    for i in range(1, len(lap)): cum.append(cum[-1] + math.dist(lap[i][1:], lap[i - 1][1:]))
    seg = [(lap[i][0], (np0 + cum[i] / cum[-1]) % 1.0, lap[i][1], lap[i][2]) for i in range(len(lap))]
    k0 = next(i for i in range(1, len(seg)) if seg[i][1] < seg[i - 1][1]) if any(seg[i][1] < seg[i - 1][1] for i in range(1, len(seg))) else 0
    seg = seg[k0:] + seg[:k0]
    print("calage sur le joueur arrêté : npos", round(np0, 4), "| tour IA", round(duree, 3), "s", file=sys.stderr)
else:

  cuts = [i for i in range(1, len(T)) if T[i - 1][1] > 0.9 and T[i][1] < 0.1]
  tours = [(T[b][0] - T[a][0], a, b) for a, b in zip(cuts, cuts[1:])]
  tours = [t for t in tours if 60 < t[0] < 200] or [t for t in tours if 200 <= t[0] < 900]
  if not tours: print(json.dumps({"ok": False, "raison": "aucun tour bouclé de l'IA"})); sys.exit(1)
  duree, a, b = min(tours); seg = T[a:b + 1]
longueur = sum(math.dist(seg[i][2:], seg[i + 1][2:]) for i in range(len(seg) - 1))

NB = 500 if longueur < 10000 else int(longueur // 10); cases = [[] for _ in range(NB)]
for i in range(1, len(seg)):
    dt = seg[i][0] - seg[i - 1][0]
    if dt <= 0: continue
    v = math.dist(seg[i][2:], seg[i - 1][2:]) / dt * 3.6
    cases[min(NB - 1, int(seg[i][1] * NB))].append(v)
V = [sum(c) / len(c) if c else None for c in cases]
for i in range(NB):
    if V[i] is None:
        j = next((k for k in range(1, NB) if V[(i + k) % NB] is not None), 1); V[i] = V[(i + j) % NB]
V = [sum(V[(i + k) % NB] for k in (-2, -1, 0, 1, 2)) / 5 for i in range(NB)]

virages, i = [], 0
mins = [i for i in range(NB) if V[i] <= min(V[(i + k) % NB] for k in range(-12, 13))]
for k in mins:
    av = max(range(k - 60, k + 1), key=lambda j: V[j % NB]); ap = max(range(k, k + 60), key=lambda j: V[j % NB])
    if V[av % NB] - V[k] < 25: continue
    if virages and (k - virages[-1]["k"]) % NB < 15: continue
    fr = next(j for j in range(av, k + 1) if V[j % NB] < V[av % NB] - 3)
    gz = next((j for j in range(k, ap + 1) if V[j % NB] > V[k] + 8), k)
    fin = next((j for j in range(k, ap + 1) if V[j % NB] > V[k] + 0.7 * (V[ap % NB] - V[k])), ap)
    reac = V[av % NB] / 3.6 * 0.1 / longueur
    if virages and virages[-1].get("fr_case") == fr:
        w = virages[-1]
        if V[k] < w["corde"]: w.update({"k": k, "corde": round(V[k], 1), "gaz": round((gz / NB) % 1.0, 5)})
        w.update({"npos_sortie": round((fin / NB) % 1.0, 5), "sortie": round(V[fin % NB], 1)}); continue
    virages.append({"fr_case": fr, **{"k": k, "nom": f"Virage {len(virages) + 1}", "npos_debut_freinage": round((fr / NB - reac) % 1.0, 5),
                    "npos_sortie": round((fin / NB) % 1.0, 5), "frein": round((fr / NB - reac) % 1.0, 5),
                    "corde": round(V[k], 1), "gaz": round((gz / NB) % 1.0, 5), "sortie": round(V[fin % NB], 1)}})
for n_, v in enumerate(virages, 1): v["nom"] = f"Virage {n_}"
os.makedirs(dossier, exist_ok=True)
if "--garder-carte" in sys.argv and os.path.exists(os.path.join(dossier, "CARTE.json")):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coach_tour
    zs, _ = coach_tour.zones(dossier); virages = []
    for z in zs:
        a, b = int(z["debut"] * NB), int(z["sortie"] * NB) + (NB if z["sortie"] < z["debut"] else 0)
        rng = list(range(a - 10, b + 1)); k = min(rng, key=lambda j: V[j % NB]); av = max(range(a - 10, k + 1), key=lambda j: V[j % NB])
        fr = next((j for j in range(av, k + 1) if V[j % NB] < V[av % NB] - 3), av)
        gz = next((j for j in range(k, b + 1) if V[j % NB] > V[k % NB] + 8), k)
        reac = V[av % NB] / 3.6 * 0.1 / longueur
        virages.append({"k": k, "nom": z["nom"], "frein": round((fr / NB - reac) % 1.0, 5), "corde": round(V[k % NB], 1),
                        "gaz": round((gz / NB) % 1.0, 5), "sortie": round(V[b % NB], 1)})
    ref = {"source": "IA100 " + os.path.basename(src), "tour_ms": int(duree * 1000), "longueur_m": round(longueur), "modele": "IA",
           "carte": "CARTE.json gardée (noms des virages)",
           "virages": {v["nom"]: {"frein": v["frein"], "corde": v["corde"], "gaz": v["gaz"], "sortie": v["sortie"], "pat": None,
                                  "frein_max": None, "dosage": None, "rapport": None} for v in virages}}
    ch = os.path.join(dossier, "REFERENCE_VIRAGES.json")
    if os.path.exists(ch): os.replace(ch, ch.replace(".json", time.strftime("_avant_%H%M%S.json")))
    json.dump(ref, open(ch, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"profil_kmh_500": [round(x, 1) for x in V], "trajectoire": [(round(s[1], 5), round(s[2], 1), round(s[3], 1)) for s in seg]},
              open(os.path.join(dossier, "TOUR_MODELE_IA.json"), "w", encoding="utf-8"))
    print(json.dumps({"ok": True, "tour_s": round(duree, 3), "longueur_m": round(longueur), "virages": len(virages),
                      "detail": [(v["nom"], v["frein"], v["corde"], v["sortie"]) for v in virages]}, ensure_ascii=False)); sys.exit(0)
carte = {"source": "IA 100 % (déduit de sa position) " + os.path.basename(src), "longueur_m": round(longueur),
         "virages": [{"nom": v["nom"], "npos_debut_freinage": v["npos_debut_freinage"], "npos_sortie": v["npos_sortie"],
                      "vitesse_corde_kmh": v["corde"]} for v in virages]}
ref = {"source": "IA100 " + os.path.basename(src), "tour_ms": int(duree * 1000), "longueur_m": round(longueur), "modele": "IA",
       "virages": {v["nom"]: {"frein": v["frein"], "corde": v["corde"], "gaz": v["gaz"], "sortie": v["sortie"], "pat": None,
                              "frein_max": None, "dosage": None, "rapport": None} for v in virages}}
for nom, d in (("CARTE.json", carte), ("REFERENCE_VIRAGES.json", ref)):
    ch = os.path.join(dossier, nom)
    if os.path.exists(ch): os.replace(ch, ch.replace(".json", time.strftime("_avant_%H%M%S.json")))
    json.dump(d, open(ch, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump({"profil_kmh_500": [round(x, 1) for x in V], "trajectoire": [(round(s[1], 5), round(s[2], 1), round(s[3], 1)) for s in seg]},
          open(os.path.join(dossier, "TOUR_MODELE_IA.json"), "w", encoding="utf-8"))
print(json.dumps({"ok": True, "tour_s": round(duree, 3), "longueur_m": round(longueur), "virages": len(virages),
                  "detail": [(v["nom"], round(v["frein"], 3), v["corde"], v["sortie"]) for v in virages]}, ensure_ascii=False))
