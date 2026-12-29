# -*- coding: utf-8 -*-
"Résumé d'une séance enregistrée :"
import os, sys
import numpy as np, pandas as pd

def _ms(ms): s = ms / 1000; return f"{int(s // 60)}:{s % 60:06.3f}"

def resumer(chemin, circuit=None):
    """J-77 : les tours viennent du découpage de carte_virages (de la ligne à la ligne, chronométrés par le jeu) :
    l'ancien découpage par la colonne « tour » oubliait le 1er tour de chaque séance."""
    import carte_virages as C, json
    rows = C.lire(chemin)
    if not rows: return "séance vide"
    tours = C.tours_complets(rows)
    out = [f"# Résumé de la séance {os.path.basename(chemin)}", ""]
    out.append(f"- Mesures : {len(rows)} ; tours bouclés : {len(tours)}.")
    if not tours:
        out.append("- Pas assez de tours complets pour comparer.")
    else:
        b = min(range(len(tours)), key=lambda k: tours[k]["temps_ms"])
        out.append(f"- Meilleur tour : n° {b + 1} en {_ms(tours[b]['temps_ms'])}" + ("" if tours[b]["valide"] else " (tour non valide)") + ".")
        out.append("- Tours : " + ", ".join(f"{k + 1}: {_ms(t['temps_ms'])}" + ("" if t["valide"] else " (non valide)") for k, t in enumerate(tours)))
        k_ = 5 if "urburgring" in str(circuit) and tours[b]["temps_ms"] > 200000 else 1; grille = np.linspace(0, 1, 1000 * k_ + 1)
        def profil(t):
            g = sorted(t["lignes"], key=lambda r: r["npos"])
            return np.interp(grille, [r["npos"] for r in g], [r["vitesse_kmh"] for r in g])
        noms = []; import sys; sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "outils"))
        if circuit:
            try: noms = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "circuits", __import__("variantes").variante(circuit) or ("nurburgring_24h" if k_ > 1 else circuit.lower()), "CARTE.json"), encoding="utf-8"))["virages"]
            except Exception: noms = []
        def nom(pos):
            v = next((v for v in noms if v.get("nom") and v["npos_debut_freinage"] - 0.01 / k_ <= pos <= v["npos_sortie"] + 0.02 / k_), None)
            return v["nom"].replace(" [C]", "") if v else f"à {pos * 100:.0f} % du tour"
        pb = profil(tours[b]); autres = [profil(t) for k, t in enumerate(tours) if k != b]
        if autres:
            moy = np.mean(autres, axis=0)
            lisse = pd.Series(pb).rolling(15, center=True, min_periods=1).mean().values
            creux = [i for i in range(20, 1000 * k_ - 20) if lisse[i] == lisse[i - 20:i + 21].min() and lisse[i] < np.percentile(lisse, 60)]
            res = sorted(((pb[min(i + 10, 1000 * k_)] - moy[min(i + 10, 1000 * k_)], i / 1000 / k_, pb[min(i + 10, 1000 * k_)], moy[min(i + 10, 1000 * k_)]) for i in creux), reverse=True)
            out.append("- Les 3 virages où tu perds le plus (vitesse en sortie, meilleur tour contre moyenne des autres) :")
            for ecart, pos, vb, vm in res[:3]:
                out.append(f"  - {nom(pos)} : {vb:.0f} km/h au meilleur tour contre {vm:.0f} km/h en moyenne, soit {ecart:.0f} km/h perdus.")
    txt = "\n".join(out)
    fic = os.path.join(os.path.dirname(chemin), "RESUME_" + os.path.basename(chemin)[:8] + ".md")
    with open(fic, "a", encoding="utf-8") as f: f.write(txt + "\n\n")
    return txt

if __name__ == "__main__":
    print(resumer(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
