# -*- coding: utf-8 -*-
'Voir CLAUDE.md.'
import csv, json, os, sys, statistics, time

NOMS = {
    "imola": ["Tamburello", "Villeneuve", "Tosa", "Piratella", "Acque Minerali", "Variante Alta", "Rivazza 1", "Rivazza 2"],
}
F = ["t_s", "npos", "vitesse_kmh", "gaz", "frein", "volant", "patinage_arg", "patinage_ard"]

def lire(chemin):
    rows = []
    for x in csv.DictReader(open(chemin, encoding="utf-8")):
        d = {k: float(x[k]) for k in F}; d["dernier"] = int(x["dernier_tour_ms"]); d["valide"] = int(x["tour_valide"])
        d["source"] = os.path.basename(chemin); rows.append(d)
    return rows

def tours_complets(rows):
    """Coupe aux passages de la ligne (npos qui retombe) ; garde les tours que le jeu a chronométrés."""
    coupes = [i for i in range(1, len(rows)) if rows[i - 1]["npos"] - rows[i]["npos"] > 0.5]
    tours = []
    for a, b in zip(coupes, coupes[1:]):
        seg = rows[a:b]
        if seg[0]["npos"] > 0.01 or seg[-1]["npos"] < 0.99: continue
        duree = seg[-1]["t_s"] - seg[0]["t_s"]
        avant = rows[a]["dernier"]
        publie = next((r["dernier"] for r in rows[max(a, b - 10):b + 60] if r["dernier"] != avant and r["dernier"] > 0), None)
        if publie and abs(publie / 1000 - duree) < 1.5:
            tours.append({"lignes": seg, "temps_ms": publie, "valide": seg[-1]["valide"], "source": seg[0]["source"]})
    return tours

def virages_du_tour(seg):
    """Zones de freinage d'un tour. Un freinage compte s'il suit 1 s sans frein fort (> 30 %) ; un deuxième freinage
    avant la remise des gaz à fond fait un deuxième virage seulement si la voiture a ré-accéléré d'au moins
    15 km/h entre les deux (ex. Rivazza 1 puis 2) ; sinon c'est le même freinage (pied qui module)."""
    out, i, n = [], 20, len(seg)
    while i < n:
        if seg[i]["frein"] > 0.3 and max(r["frein"] for r in seg[i - 20:i]) <= 0.3:
            deb = i
            while deb > 0 and seg[deb - 1]["frein"] > 0.02: deb -= 1
            j, vmin, kmin, regaz = i, 1e9, i, False
            while j < n:
                r = seg[j]
                if r["vitesse_kmh"] < vmin: vmin, kmin, regaz = r["vitesse_kmh"], j, False
                if r["gaz"] > 0.3 and r["vitesse_kmh"] > vmin + 15: regaz = True
                if r["gaz"] >= 0.95 and abs(r["volant"]) < 0.08 and r["frein"] < 0.02: break
                if regaz and r["frein"] > 0.3:
                    j = max(range(kmin, j), key=lambda m: seg[m]["vitesse_kmh"]); break
                j += 1
            if j >= n: break
            if seg[deb]["vitesse_kmh"] - vmin >= 20:
                out.append({"frein": seg[deb], "corde": seg[kmin], "sortie": seg[j], "i": (deb, kmin, j)})
            i = j
            continue
        i += 1
    return out

def carte(circuit, tours):
    tous = [v for t in tours for v in virages_du_tour(t["lignes"])]
    tous.sort(key=lambda v: v["corde"]["npos"])
    groupes = []
    for v in tous:

        if groupes and v["corde"]["npos"] - groupes[-1][-1]["corde"]["npos"] < 0.008: groupes[-1].append(v)
        else: groupes.append([v])
    groupes = [g for g in groupes if len(g) >= max(1, len(tours) // 2)]
    noms = NOMS.get(circuit.lower(), [])
    nommer = len(noms) == len(groupes)
    vir = []
    for n, g in enumerate(groupes, 1):
        m = lambda cle, champ: round(statistics.median(v[cle][champ] for v in g), 4)
        vir.append({"numero": n, "nom": (noms[n - 1] + " [C]") if nommer else None,
                    "npos_debut_freinage": m("frein", "npos"), "npos_corde": m("corde", "npos"), "npos_sortie": m("sortie", "npos"),
                    "vitesse_corde_kmh": round(statistics.median(v["corde"]["vitesse_kmh"] for v in g), 1), "vu_sur_tours": len(g)})
    return {"circuit": circuit, "date": time.strftime("%Y-%m-%d %H:%M"), "tours_utilises": len(tours),
            "noms": "devinés d'après l'ordre des zones de freinage [C]" if nommer else
                    f"non nommés : {len(groupes)} zones trouvées, {len(noms)} noms connus", "virages": vir}

def t_a(seg, npos):
    """Instant où le tour passe à la position npos (interpolé)."""
    for a, b in zip(seg, seg[1:]):
        if a["npos"] <= npos <= b["npos"] and b["npos"] > a["npos"]:
            return a["t_s"] + (b["t_s"] - a["t_s"]) * (npos - a["npos"]) / (b["npos"] - a["npos"])
    return None

def reference(carte_c, tours, ancienne=None):
    """Pour chaque virage, le MEILLEUR passage : le plus court de (freinage − 0,005) à (sortie + 0,005)."""
    ref = {"circuit": carte_c["circuit"], "date": time.strftime("%Y-%m-%d %H:%M"), "virages": []}
    for v in carte_c["virages"]:
        a, b = v["npos_debut_freinage"] - 0.005, v["npos_sortie"] + 0.005
        best = None
        for t in tours:
            seg = t["lignes"]; ta, tb = t_a(seg, a), t_a(seg, b)
            if ta is None or tb is None: continue
            zone = [r for r in seg if a <= r["npos"] <= b]
            if not zone: continue
            corde = min(zone, key=lambda r: r["vitesse_kmh"])
            apres = [r for r in zone if r["npos"] >= corde["npos"]]
            gaz = next((r for r in apres if r["gaz"] >= 0.95), apres[-1])
            p = {"temps_zone_s": round(tb - ta, 3), "vitesse_entree_kmh": round(zone[0]["vitesse_kmh"], 1),
                 "vitesse_mini_kmh": round(corde["vitesse_kmh"], 1), "vitesse_sortie_kmh": round(zone[-1]["vitesse_kmh"], 1),
                 "frein_max": round(max(r["frein"] for r in zone), 2), "npos_gaz_a_fond": round(gaz["npos"], 4),
                 "patinage_arriere_max": round(max(max(r["patinage_arg"], r["patinage_ard"]) for r in apres), 3),
                 "tour_ms": t["temps_ms"], "tour_valide": t["valide"], "source": t["source"]}
            if best is None or p["temps_zone_s"] < best["temps_zone_s"]: best = p
        if ancienne:
            old = next((o for o in ancienne.get("virages", []) if o.get("numero") == v["numero"]), None)
            if old and old.get("meilleur") and (best is None or old["meilleur"]["temps_zone_s"] < best["temps_zone_s"]):
                best = old["meilleur"]
        ref["virages"].append({"numero": v["numero"], "nom": v["nom"], "zone_npos": [round(a, 4), round(b, 4)], "meilleur": best})
    return ref

if __name__ == "__main__":
    circuit, fichiers = sys.argv[1], sys.argv[2:]
    dossier = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "circuits", circuit.lower())
    os.makedirs(dossier, exist_ok=True)
    tours = [t for f in fichiers for t in tours_complets(lire(f))]
    print("tours complets :", [(t["source"], t["temps_ms"], t["valide"]) for t in tours])
    c = carte(circuit, tours)
    json.dump(c, open(os.path.join(dossier, "CARTE.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rp = os.path.join(dossier, "REFERENCE_YADO.json")
    anc = json.load(open(rp, encoding="utf-8")) if os.path.exists(rp) else None
    r = reference(c, tours, anc)
    r["ia_100"] = ("plus tard : séance d'essai avec une IA à 100 % sur la SF-25, l'enregistreur suit la voiture du joueur "
                   "seulement ; il faudrait que le jeu laisse l'IA conduire la voiture du joueur (drapeau ai_player_car, non "
                   "essayé) ou un replay du tour de l'IA, puis ce même programme sur ce CSV → REFERENCE_IA100.json")
    json.dump(r, open(rp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for v in c["virages"]: print(v)
