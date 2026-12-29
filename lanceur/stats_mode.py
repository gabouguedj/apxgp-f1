# -*- coding: utf-8 -*-
"""Statistiques du « mode Marco », pour la page du mode dans APXGP. Lecture seule. Écrit UN objet JSON sur la sortie.
APXGP l'appelle par sous-processus (il tourne avec un autre Python) : python stats_mode.py"""
import os as _apx_os; _APX_ = _apx_os.path.abspath(_apx_os.path.join(_apx_os.path.dirname(_apx_os.path.abspath(__file__)), ".."))
import glob, json, os, re, sys, time
A = os.environ.get("ATELIER_ESSAI", (_APX_))
def ms(t): return f"{t // 60000}:{t % 60000 // 1000:02d}.{t % 1000:03d}"
out = {"ok": True}
try: chap = json.load(open(os.path.join(A, "lanceur", "chapitre_en_cours.json"), encoding="utf-8"))
except Exception: chap = {"numero": 1, "titre": "Imola au crépuscule", "seance": "ACE_crepuscule",
                          "objectif": "Sortir de la Rivazza sans patiner",
                          "accroche": "Salut Yado, c'est Marco. Choisis un circuit, et on roule."}
out["chapitre"] = chap
tours, meilleur, n_tours = [], None, 0
for r in sorted(glob.glob(os.path.join(A, "seances", "RESUME_*.md"))):
    txt = open(r, encoding="utf-8", errors="replace").read()
    for m in re.finditer(r"tours bouclés : (\d+)", txt): n_tours += int(m.group(1))
    for m in re.finditer(r"(\d+):(\d\d)\.(\d{3})", txt): tours.append(int(m.group(1)) * 60000 + int(m.group(2)) * 1000 + int(m.group(3)))
    dernier = txt
if tours: meilleur = min(tours)
csvs = sorted(glob.glob(os.path.join(A, "seances", "*.csv")))
out["stats"] = {
    "meilleur_tour": ms(meilleur) if meilleur else "—",
    "circuit_meilleur": "Imola · SF-25",
    "seances": len(csvs),
    "tours": n_tours,
    "derniere_seance": time.strftime("%d/%m %H:%M", time.localtime(os.path.getmtime(csvs[-1]))) if csvs else "—",
}
try:
    ref = json.load(open(os.path.join(A, "circuits", "imola", "REFERENCE_YADO.json"), encoding="utf-8"))
    out["virages"] = [{"nom": v["nom"].replace(" [C]", ""), "mini": v["meilleur"]["vitesse_mini_kmh"],
                       "sortie": v["meilleur"]["vitesse_sortie_kmh"]} for v in ref["virages"]]
except Exception: out["virages"] = []
pf = re.findall(r"à (\d+) % du tour : .*?soit (\d+) km/h perdus", dernier if tours else "")
noms = {(0.80, 0.90): "Rivazza", (0.30, 0.40): "Tosa", (0.64, 0.74): "Variante Alta"}
def nom(p):
    p = int(p) / 100
    return next((n for (a, b), n in noms.items() if a <= p <= b), f"{int(p * 100)} % du tour")
out["points_faibles"] = [{"ou": nom(p), "perte_kmh": int(k)} for p, k in pf[:3]]
try:
    sys.path.insert(0, os.path.join(A, "lanceur")); import medailles
    out["carnet"] = medailles.etat()
except Exception as e: out["carnet"] = {"chapitres": [], "nouvelle": None, "erreur": str(e)}
try:
    p, q = os.path.join(A, "coach", "XP.json"), os.path.join(A, "histoire", "etat_histoire.json")
    if os.path.getmtime(q) > os.path.getmtime(p) and not os.path.exists(os.path.join(A, "MODE_ACTIF")):
        import contextlib, io; sys.path.insert(0, os.path.join(A, "coach")); import points
        with contextlib.redirect_stdout(io.StringIO()): points.principal(ecrire=True)
except Exception: pass
try:
    sys.path.insert(0, os.path.join(A, "coach")); import notes_pilote as NP
    N = NP.prete(); out["notes"] = N; out["competences"] = NP.ancienne_forme(N)
    c = next((c for c in N["circuits"] if c["id"] == "imola"), N["circuits"][0])
    if c["record_ms"]: out["stats"]["meilleur_tour"] = ms(c["record_ms"]); out["stats"]["circuit_meilleur"] = c["circuit"] + " · SF-25"
    out["stats"]["tours"] = N["generale"]["tours"]
    import entrainement as EN
    for q in N["circuits"]: q["circuit"] = EN.NOMS.get(q["id"], q["circuit"])
except Exception as e: out["notes"] = {"ok": False, "raison": repr(e)}; out["competences"] = {"ok": False, "raison": repr(e)}
try:
    J = json.load(open(os.path.join(A, "sauvegarde", "SEANCES.json"), encoding="utf-8")); u = J[-1]; import entrainement as EN
    out["stats"].update(seances=len(J), derniere_seance=u["date"][:5] + u["date"][10:], dernier_circuit=EN.NOMS.get(EN.id_circuit(u["circuit"].split(" + ")[-1]), u["circuit"]))
except Exception: pass
try:
    import chronos_virages; out["chronos"] = chronos_virages.etat()
except Exception as e: out["chronos"] = {"ok": False, "raison": repr(e)}
try:
    import duels; out["duels"] = duels.etat()
except Exception as e: out["duels"] = {"ok": False, "raison": repr(e)}
try:
    X = json.load(open(os.path.join(A, "coach", "XP.json"), encoding="utf-8")); out["points"] = {k: X.get(k) for k in ("pour_cent", "prochains", "records")}
except Exception: out["points"] = None
try:
    out["analyse"] = json.load(open(os.path.join(A, "analyseur", "RAPPORT.json"), encoding="utf-8"))
except Exception: out["analyse"] = None
try:
    sys.path.insert(0, os.path.join(A, "analyseur")); import conseiller; out["reglage"] = conseiller.etat()
except Exception: out["reglage"] = None
try:
    u = json.load(open(os.path.join(A, "lanceur", "resultat_seance.json"), encoding="utf-8")); out["resultat"] = {k: u.get(k) for k in ("titre", "detail", "atteint", "medaille")} if u.get("exercice") and u.get("detail") and time.time() - (u.get("epoch") or 0) < 7200 else None
except Exception: out["resultat"] = None
def _prenom(t):
    'Voir CLAUDE.md.'
    if "Yado" not in t: return t
    try: import json, os; q = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "joueurs", "JOUEUR.json"), encoding="utf-8"))["actif"]
    except Exception: return t
    return t if q == "yado" else t.replace("Yado", q.capitalize())
print(_prenom(json.dumps(out, ensure_ascii=False)))
