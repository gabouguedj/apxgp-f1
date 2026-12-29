# -*- coding: utf-8 -*-
'Coach « à chaque virage » .'
import csv, json, os, sys
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "outils")); from dossier_circuit import dossier as _dossier; sys.path.append(os.path.dirname(os.path.abspath(__file__))); import echelle as EC

BIEN = ["{v}, bien.", "Bien, {v}.", "{v}, propre.", "Joli, {v}.", "{v} : parfait."]
SEUIL_FREIN_M, SEUIL_CORDE, SEUIL_GAZ_M, SEUIL_SORTIE, SEUIL_PAT = 12, 3, 15, 2, 0.25

def zones(dossier):
    carte = json.load(open(os.path.join(dossier, "CARTE.json"), encoding="utf-8"))
    vs, riv1 = [], None
    for v in carte["virages"]:
        nom = (v.get("nom") or "").replace(" [C]", "")
        if not nom: continue
        if nom == "Rivazza 1": riv1 = v; continue
        deb = (riv1["npos_debut_freinage"] if nom == "Rivazza 2" and riv1 else v["npos_debut_freinage"]) - EC.part(0.012, carte.get("longueur_m"))
        vs.append({"nom": "Rivazza" if nom == "Rivazza 2" else nom, "debut": deb, "sortie": v["npos_sortie"]})
    return vs, carte.get("longueur_m") or 4909.0

def analyser(rows, z):
    """rows : mesures du virage (npos, v, gaz, frein, pat) dans [debut, sortie]. Renvoie les mesures du virage."""
    if len(rows) < 5: return None
    fr = next((r["npos"] for r in rows if r["frein"] > 0.3), None)
    k = min(range(len(rows)), key=lambda i: rows[i]["v"])
    gz = next((r["npos"] for r in rows[k:] if r["gaz"] >= 0.95), None)
    g30 = next((r["npos"] for r in rows[k:] if r["gaz"] > 0.3), None)
    pat = max([r["pat"] for r in rows[k:] if r["gaz"] > 0.3] or [0.0])
    return {"frein": fr, "corde": round(rows[k]["v"], 1), "gaz": gz, "sortie": round(rows[-1]["v"], 1), "pat": round(pat, 3),
            "frein_max": round(max(r["frein"] for r in rows), 3),
            "dosage": None if gz is None or g30 is None else round(gz - g30, 5),
            "rapport": rows[k].get("rapport")}

CONSEIL_COURT = {"freinage trop tôt": "Freine plus tard.", "freinage trop tard": "Freine plus tôt.",
                 "appuie plus fort sur le frein": "Freine plus fort.", "trop lent à la corde": "Plus de vitesse à la corde.",
                 "gaz trop tard": "Gaz plus tôt.", "patinage, gaz plus doux": "Gaz plus doux.",
                 "remise des gaz hésitante": "Gaz franchement.", "sortie lente": "Sors plus vite."}

class CoachTour:
    def __init__(self, dossier_circuits, circuit, longueur_m=None):
        self.actif = False; self.k = 0; self.prec = None; self.cur = None; self.buf = []; self.notes = []

        base = circuit.lower().replace(" ", "_")
        cands = [x for x in (_dossier(circuit, longueur_m, dossier_circuits),) if x] or [] if longueur_m else [circuit.lower(), base] + sorted(n for n in (os.listdir(dossier_circuits) if os.path.isdir(dossier_circuits) else []) if n.startswith(base + "_"))
        d = None
        for n in cands:
            dd = os.path.join(dossier_circuits, n)
            if not os.path.exists(os.path.join(dd, "CARTE.json")): continue
            if longueur_m:
                try: lc = json.load(open(os.path.join(dd, "CARTE.json"), encoding="utf-8")).get("longueur_m")
                except Exception: lc = None
                if lc and abs(lc - longueur_m) > 0.08 * longueur_m: continue
            d = dd; break
        if d is None: return
        try:
            self.vs, self.L = zones(d)
            self.ref = json.load(open(os.path.join(d, "REFERENCE_VIRAGES.json"), encoding="utf-8"))["virages"]
        except Exception: return
        self.actif = bool(self.vs)

    def mesure(self, npos, vitesse, gaz, frein, patinage_arriere):
        """À chaque mesure. Renvoie (sujet, phrase, détail) à la sortie d'un virage, sinon None."""
        if not self.actif: return None
        r = {"npos": npos, "v": vitesse, "gaz": gaz, "frein": frein, "pat": patinage_arriere}
        z = next((z for z in self.vs if z["debut"] <= npos <= z["sortie"]), None)
        out = None
        if self.cur is not None and (z is None or z is not self.cur):
            zc = self.cur
            if self.prec and self.prec["npos"] <= zc["sortie"] < npos + (0 if npos > zc["debut"] else 1):
                m = analyser(self.buf + [r], zc)
                if m: out = self.phrase(zc["nom"], m)
            self.buf = []
        self.cur = z
        if z is not None: self.buf.append(r)
        self.prec = r
        return out

    def phrase(self, nom, m):
        'BARÈME (sur 100, base = ton meilleur tour) :'
        ref = self.ref.get(nom)
        if not ref: return None
        L = self.L; dfr = None if m["frein"] is None or ref["frein"] is None else (m["frein"] - ref["frein"]) * L
        dgz = None if m["gaz"] is None or ref["gaz"] is None else (m["gaz"] - ref["gaz"]) * L
        dco, dso = m["corde"] - ref["corde"], m["sortie"] - ref["sortie"]
        pertes = []
        if dfr is not None and dfr < -SEUIL_FREIN_M: pertes.append((min(25, 0.6 * abs(dfr)), "freinage trop tôt"))
        if dfr is not None and dfr > SEUIL_FREIN_M and dco < -SEUIL_CORDE: pertes.append((min(25, 0.6 * dfr), "freinage trop tard"))
        if ref.get("frein_max") and m.get("frein_max") is not None and m["frein_max"] < ref["frein_max"] - 0.12:
            pertes.append((min(15, 60 * (ref["frein_max"] - m["frein_max"])), "appuie plus fort sur le frein"))
        if dco < -SEUIL_CORDE: pertes.append((min(30, 2.5 * abs(dco)), "trop lent à la corde"))
        if m["gaz"] is None and ref.get("gaz") is not None and dso < -SEUIL_SORTIE: pertes.append((10, "gaz trop tard"))
        elif dgz is not None and dgz > SEUIL_GAZ_M: pertes.append((min(20, 0.5 * dgz), "gaz trop tard"))
        if m["pat"] > SEUIL_PAT: pertes.append((min(20, 40 * m["pat"]), "patinage, gaz plus doux"))
        if ref.get("dosage") and m.get("dosage") is not None and m["dosage"] > ref["dosage"] * 2 + EC.part(0.004, L):
            pertes.append((8, "remise des gaz hésitante"))
        if dso < -SEUIL_SORTIE: pertes.append((min(20, 2.5 * abs(dso)), "sortie lente"))
        note = int(round(max(20, min(100, 92 - 0.8 * sum(p for p, _ in pertes) + max(0, 2.0 * dso)))))
        det = {"virage": nom, "note": note, "frein_m": None if dfr is None else round(dfr), "corde": round(dco, 1),
               "gaz_m": None if dgz is None else round(dgz), "sortie": round(dso, 1), "pat": m["pat"],
               "frein_max": m.get("frein_max"), "dosage": m.get("dosage"), "pertes": [c for _, c in sorted(pertes, reverse=True)]}
        self.notes.append((nom, note))
        if not hasattr(self, "derniers"): self.derniers = {}
        self.derniers[nom] = det
        if pertes:
            cause = max(pertes)[1]
            conseil = CONSEIL_COURT.get(cause, cause[0].upper() + cause[1:] + ".")
            return ("trajectoires", f"{nom}, {note}{' !' if note >= 85 else '.'} {conseil}", det)
        if note >= 95: return ("trajectoires_bien", f"{nom}, {note} ! Record, c'est énorme !", det)
        self.k += 1
        return ("trajectoires_bien", f"{nom}, {note} ! " + ["Bravo.", "Propre.", "Magnifique.", "Joli."][self.k % 4], det)

def lire_csv(f):
    out = []
    for x in csv.DictReader(open(f, encoding="utf-8")):
        try: out.append({"npos": float(x["npos"]), "v": float(x["vitesse_kmh"]), "gaz": float(x["gaz"]), "frein": float(x["frein"]),
                         "pat": max(float(x["patinage_arg"]), float(x["patinage_ard"])), "rapport": int(float(x.get("rapport") or 0)), "dernier": int(x["dernier_tour_ms"]),
                         "valide": int(x["tour_valide"]), "t": float(x["t_s"])})
        except (KeyError, ValueError): pass
    return out

def reference(dossier, fichiers):
    """Meilleur tour valide (chrono publié par le jeu) des fichiers donnés → REFERENCE_VIRAGES.json."""
    vs, L = zones(dossier); best = None
    for f in fichiers:
        rows = lire_csv(f)
        cuts = [i for i in range(1, len(rows)) if rows[i - 1]["npos"] - rows[i]["npos"] > 0.5]
        for a, b in zip(cuts, cuts[1:]):
            seg = rows[a:b]
            if seg[0]["npos"] > 0.01 or seg[-1]["npos"] < 0.99: continue
            pub = next((r["dernier"] for r in rows[max(a, b - 10):b + 60] if r["dernier"] != rows[a]["dernier"] and r["dernier"] > 0), None)
            if pub and abs(pub / 1000 - (seg[-1]["t"] - seg[0]["t"])) < 1.5 and seg[-1]["valide"] and (best is None or pub < best[0]):
                best = (pub, seg, os.path.basename(f))
    if not best: return None
    out = {}
    for z in vs:
        m = analyser([r for r in best[1] if z["debut"] <= r["npos"] <= z["sortie"]], z)
        if m: out[z["nom"]] = m
    doc = {"source": best[2], "tour_ms": best[0], "longueur_m": L, "virages": out}
    json.dump(doc, open(os.path.join(dossier, "REFERENCE_VIRAGES.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return doc

if __name__ == "__main__":
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "circuits", "imola")
    if sys.argv[1:2] == ["reference"]:
        print(json.dumps(reference(base, sys.argv[2:]), ensure_ascii=False)[:1500]); sys.exit()
    c = CoachTour(os.path.dirname(base), "imola"); print("actif", c.actif)
    for f in sys.argv[1:]:
        n = 0
        for r in lire_csv(f):
            p = c.mesure(r["npos"], r["v"], r["gaz"], r["frein"], r["pat"])
            if p: n += 1; print(round(r["t"], 1), p[1], p[2])
        print(os.path.basename(f), n, "phrases")
