# -*- coding: utf-8 -*-
'APRÈS LA SÉANCE :'
import glob, json, os, shutil, sys, time
import numpy as np, pandas as pd
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI); import motec, moteur as MO, lignes as LI, virages as VI, drs as DR
A = os.path.dirname(ICI); BRUT, BASE = os.path.join(ICI, "brut"), os.path.join(ICI, "base"); TAB = ("tours", "virages", "lignes", "rapports")
MIEUX = 1.08
SEUIL = {"frein_tot": 15, "corde_lente": 8, "roue_libre": .25, "gaz_tard": 25, "blocage": .10, "patinage": .25, "rapport_tard": 400}
DIRE = {"frein_tot": "Tu freines trop tôt", "corde_lente": "Tu passes la corde trop lentement", "roue_libre": "Tu restes en roue libre, ni frein ni gaz", "gaz_tard": "Tu es à fond trop tard", "blocage": "Tu bloques les roues avant au freinage", "patinage": "Tu fais patiner les roues arrière à la sortie", "rapport_tard": "Tu montes tes rapports trop tard"}
CONSEIL = {"frein_tot": "Repousse ton freinage de 10 mètres, puis encore 10.", "corde_lente": "Relâche le frein plus tôt et laisse la voiture rouler.", "roue_libre": "Garde un peu de frein, puis passe tout de suite aux gaz.", "gaz_tard": "Dès que tu redresses le volant, va au bout de la pédale.", "blocage": "Relâche un peu la pédale quand la voiture ralentit.", "patinage": "Ouvre les gaz plus doucement dans les virages lents.", "rapport_tard": "Monte vers 12 600 tours, bien avant la zone rouge."}
SUJET = {"frein_tot": "freinage", "corde_lente": "vitesse", "roue_libre": "gaz", "gaz_tard": "gaz", "blocage": "freinage", "patinage": "gaz", "rapport_tard": "rapports"}
def nom(f): return os.path.splitext(os.path.basename(f))[0].split("mech_1_")[-1].replace(" ", "_")
def quand(f): return time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(f)))
def _a_moi(f):
    try: sys.path.insert(0, os.path.join(os.path.dirname(ICI), "outils")); import joueur; return joueur.a_moi(os.path.getmtime(f))
    except Exception: return True
def ramasser():
    """Copie les nouveaux fichiers MoTeC de la SF-25 (le jeu garde les siens)."""
    for f in glob.glob(os.path.join(os.environ.get("USERPROFILE", ""), "Saved Games", "ACE", "MoTec", "Ferrari SF25", "**", "*.ld"), recursive=True):
        if not _a_moi(f): continue
        for x in (f, f + "x"):
            d = os.path.join(BRUT, os.path.basename(x))
            if os.path.exists(x) and os.path.getsize(f) > 2e6 and (not os.path.exists(d) or os.path.getsize(d) != os.path.getsize(x)): shutil.copy2(x, d)
def ranger(F, tout=False):
    S = [s for s in (motec.Seance(f) for f in F) if s.tours and s.circuit]

    double = [a for a in S if any(b is not a and b.circuit == a.circuit and len(b.tours) > len(a.tours) and {t["temps_s"] for t in a.tours} <= {t["temps_s"] for t in b.tours} and abs(os.path.getmtime(a.fichier) - os.path.getmtime(b.fichier)) < 3600 for b in S)]
    for a in double:
        for t in TAB:
            p = os.path.join(BASE, t, nom(a.fichier) + ".parquet")
            if os.path.exists(p): r = os.path.join(BASE, "_doubles", t); os.makedirs(r, exist_ok=True); os.replace(p, os.path.join(r, os.path.basename(p)))
    S = [s for s in S if s not in double]
    if not S: return None
    DR.mesurer(); C = MO.ajuster(S); R = MO.rapports(S); M = MO.montees(C, R); [os.makedirs(os.path.join(BASE, t), exist_ok=True) for t in TAB]
    json.dump({"carte": C, "rapports": R, "montees": M, "le": time.strftime("%Y-%m-%d %H:%M")}, open(os.path.join(ICI, "MOTEUR.json"), "w", encoding="utf-8"), indent=1)
    for s in S:
        n = nom(s.fichier); VI.MOUILLE[0] = VI.meteo.pluie(os.path.getmtime(s.fichier)); lieu = s.circuit + (VI.PLUIE if VI.MOUILLE[0] else "")
        O, P = LI.lignes(s, C, R, M); V, _ = VI.virages(s); m = min(t["temps_s"] for t in s.tours); bons = {t["tour"] for t in s.tours if t["temps_s"] < MIEUX * m}; f = lambda k, t: float(np.nanmean(s[k][t["debut"]:t["fin"]]))
        T = [{"tour": t["tour"], "temps_s": t["temps_s"], "bon": t["tour"] in bons, "carburant_l": round(float(s["FUEL"][t["debut"]]), 1), **{"pneu_%s_c" % r: round(f("TYRE_TAIR_" + r, t), 1) for r in ("LF", "RF", "LR", "RR")}, **{"pression_%s" % r: round(f("TYRE_PRESS_" + r, t), 2) for r in ("LF", "RF", "LR", "RR")}, "frein_av_max_c": round(float(s["BRAKE_TEMP_LF"][t["debut"]:t["fin"]].max())), "piste_c": round(f("ROAD_TEMP", t), 1), "rapports_gagnable_s": round(sum(o["gain_s"] or 0 for o in O if o["tour"] == t["tour"]), 3)} for t in s.tours]
        for t, L in zip(TAB, (T, V, O, P)):
            if L: d = pd.DataFrame(L); d.insert(0, "seance", n); d.insert(1, "le", quand(s.fichier)); d.insert(2, "circuit", lieu); d["bon"] = [x["tour"] in bons for x in L]; p = os.path.join(BASE, t, n + ".parquet"); d.to_parquet(p + ".part", index=False); os.replace(p + ".part", p)
    return S
def lire(t): F = sorted(glob.glob(os.path.join(BASE, t, "*.parquet"))); return pd.concat([pd.read_parquet(f) for f in F], ignore_index=True) if F else pd.DataFrame()
def fautes(V):
    """Une colonne vrai/faux par faute."""
    V = V.copy(); V["frein_tot"] = V.frein_m - V.frein_ia_m > SEUIL["frein_tot"]; V["corde_lente"] = V.v_corde_ia - V.v_corde > SEUIL["corde_lente"]; V["roue_libre"] = V.roue_libre_s > SEUIL["roue_libre"]; V["gaz_tard"] = V.gaz_m.fillna(200) - V.gaz_ia_m > SEUIL["gaz_tard"]; V["blocage"] = V.blocage_s > SEUIL["blocage"]; V["patinage"] = V.patinage_s > SEUIL["patinage"]; return V
COUT = {"frein_tot": "perdu_entree_s", "corde_lente": "perdu_corde_s", "roue_libre": "perdu_corde_s", "gaz_tard": "perdu_sortie_s", "blocage": "perdu_entree_s", "patinage": "perdu_sortie_s"}
PARTIE = {"perdu_entree_s": "avant la corde", "perdu_corde_s": "à la corde", "perdu_sortie_s": "à la sortie, vitesse de passage comprise"}
def recurrents(V, T):
    'Ce qui revient :'
    V = fautes(V[V.bon]); H = []; ordre = [x for x in T.groupby("seance")["le"].min().sort_values().index]
    def bilan(c):
        c = c.reindex([x for x in ordre if x in c.index]).fillna(0); r, a = c.iloc[-2:].mean(), c.iloc[:-2].mean() if len(c) >= 4 else None
        return round(float(c.iloc[-4:].mean()), 2), bool(a is not None and a >= .2 and r <= .15 and r < .4 * a)
    nt = V.groupby("seance").tour.nunique()
    for k, col in COUT.items():
        X = V[V[k]]
        if not len(X): continue
        parse = V.groupby("seance")[k].mean(); fam = V.groupby("famille")[k].mean().sort_values(ascending=False); lieu = V.groupby(["circuit", "virage"])[k].mean().sort_values(ascending=False); cout = (X[col].clip(lower=0).groupby(X.seance).sum() / nt).fillna(0)
        H.append({"faute": k, "dire": DIRE[k], "conseil": CONSEIL[k], "sujet": SUJET[k], "frequence": round(float(V[k].mean()), 2), "circuits": int((V.groupby("circuit")[k].mean() > .3).sum()), "cout_s": bilan(cout.reindex(nt.index).fillna(0))[0], "regle": bilan(cout.reindex(nt.index).fillna(0))[1], "familles": {a: round(float(b), 2) for a, b in fam.items()}, "pires_virages": ["%s (%s)" % (v, c) for (c, v), b in lieu.head(3).items() if b > .5], "par_seance": {a: round(float(b), 2) for a, b in parse.items()}, "cout_par_seance": {a: round(float(b), 2) for a, b in cout.reindex(nt.index).fillna(0).items()}})
    g = T[T.bon].groupby("seance").rapports_gagnable_s.median()
    if len(g): H.append({"faute": "rapport_tard", "dire": DIRE["rapport_tard"], "conseil": CONSEIL["rapport_tard"], "sujet": "rapports", "frequence": 1.0, "circuits": int(T.circuit.nunique()), "cout_s": bilan(g)[0], "regle": bilan(g)[1], "familles": {}, "pires_virages": [], "par_seance": {a: round(float(b), 2) for a, b in g.items()}, "cout_par_seance": {a: round(float(b), 2) for a, b in g.items()}})
    for h in H:
        if h["regle"]: h["conseil"] = "C'est réglé : garde ce geste."
    return sorted([h for h in H if h["frequence"] >= .25], key=lambda h: (h["regle"], -h["cout_s"]))
def rapport():
    VI.MOUILLE[0] = False; T, V, L, P = (lire(t) for t in TAB); d = T.sort_values("le").seance.iloc[-1]; t, v, l, p = (x[x.seance == d] for x in (T, V, L, P)); vb = v[v.bon]; M = {int(k): x for k, x in json.load(open(os.path.join(ICI, "MOTEUR.json"), encoding="utf-8"))["montees"].items()}
    pire = vb.groupby("virage").agg(perdu=("perdu_s", "median"), mieux=("perdu_s", "min"), entree=("perdu_entree_s", "median"), corde=("perdu_corde_s", "median"), sortie=("perdu_sortie_s", "median")).sort_values("perdu", ascending=False); ou = lambda r: max((("avant la corde", r.entree), ("à la corde", r.corde), ("à la sortie", r.sortie)), key=lambda x: x[1])[0]
    R = {"seance": d, "le": t["le"].iloc[0], "circuit": t.circuit.iloc[0], "circuit_nom": VI.fiche(t.circuit.iloc[0]).get("nom") or t.circuit.iloc[0].replace("_", " ").title(), "tours": len(t), "meilleur_s": round(float(t.temps_s.min()), 3), "ideal_s": round(float(t.temps_s.min() - (vb.loc[vb.tour == t.loc[t.temps_s.idxmin()].tour].set_index("virage").perdu_s - vb.groupby("virage").perdu_s.min()).clip(lower=0).sum()), 3),
         "pertes": [{"virage": n, "perdu_s": round(r.perdu, 2), "meilleur_passage_s": round(r.mieux, 2), "ou": ou(r)} for n, r in pire.iterrows()], "rapports": [{"de": int(g), "regime": int(x.regime.median()), "ideal": int(M.get(int(g), 0)), "fois": len(x)} for g, x in p.groupby("de")], "rapports_gagnable_s": round(float(t[t.bon].rapports_gagnable_s.median()), 2),
         "drs_ouvert_s": round(float(l.drs_s.sum()), 1), "drs_gagnable_s": round(float(l[l.bon].groupby("tour").gain_drs_s.sum().median()), 2) if "gain_drs_s" in l and l.gain_drs_s.notna().any() and next((u["permis_pied_au_plancher_s"] for u in reversed(DR.lire().get("usage") or []) if u["circuit"] == t.circuit.iloc[0] and u["seance"][:13] <= t["le"].iloc[0].replace("-", "").replace(":", "").replace(" ", "_")), 1) else None, "habitudes": recurrents(V, T), "seances": [{"seance": a, "le": b, "circuit": c} for a, b, c in T.groupby("seance").agg(le=("le", "min"), c=("circuit", "first")).sort_values("le").itertuples()], "seances_en_base": int(T.seance.nunique()), "tours_en_base": len(T), "ecrit_le": time.strftime("%Y-%m-%d %H:%M")}
    try:
        o = min(x["temps_ms"] for x in json.load(open(os.path.join(VI.dos(R["circuit"]), "MEILLEUR_TOUR.json"), encoding="utf-8")).values() if x.get("temps_ms")) / 1000
        if abs(o - R["meilleur_s"]) < 0.1: R["meilleur_s"] = o
    except Exception: pass
    q = os.path.join(ICI, "RAPPORT.json"); json.dump(R, open(q + ".part", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(q + ".part", q)
    k = lambda x: "%d:%06.3f" % (x // 60, x % 60); X = ["# Ta dernière séance : %s, %s" % (R["circuit"], R["le"]), "", "- **Meilleur tour : %s**. En mettant bout à bout tes meilleurs passages : %s." % (k(R["meilleur_s"]), k(R["ideal_s"])), "- %d tours lus (le fichier du jeu garde les 13 dernières minutes)." % R["tours"], "", "## Tes pertes face à l'IA à 100 %, virage par virage", "| Virage | Perdu | Ton meilleur passage | Où |", "|---|---|---|---|"] + ["| %s | %.2f s | %.2f s | %s |" % (a["virage"], a["perdu_s"], a["meilleur_passage_s"], a["ou"]) for a in R["pertes"]]
    X += ["", "## Tes rapports : %.2f s à prendre par tour" % R["rapports_gagnable_s"], "| Passage | Ton régime | Le bon |", "|---|---|---|"] + ["| %d vers %d | %d | %d |" % (a["de"], a["de"] + 1, a["regime"], a["ideal"]) for a in R["rapports"] if a["ideal"]] + ["", "## Ce qui revient (%d séances, %d tours)" % (R["seances_en_base"], R["tours_en_base"])]
    if R["drs_gagnable_s"]: X[4:4] = ["- **DRS : oublié. L'ouvrir : %.2f s par tour.**" % R["drs_gagnable_s"]]
    for h in [h for h in R["habitudes"] if h["regle"]]: X += ["- RÉGLÉ : « %s ». Encore %.2f s par tour." % (h["dire"], h["cout_s"])]
    for h in [h for h in R["habitudes"] if not h["regle"]][:4]: X += ["- **%s** : %d %% des passages, sur %d circuit%s, environ %.1f s par tour%s. %s" % (h["dire"], 100 * h["frequence"], h["circuits"], "s" if h["circuits"] > 1 else "", h["cout_s"], "" if h["faute"] == "rapport_tard" else " de perdu face à l'IA " + PARTIE[COUT[h["faute"]]], h["conseil"]) + (" Surtout : %s." % ", ".join(h["pires_virages"]) if h["pires_virages"] else "")]
    X += ["", "Les temps de plusieurs habitudes ne s'additionnent pas : elles touchent souvent les mêmes mètres."]; open(os.path.join(ICI, "RAPPORT.md"), "w", encoding="utf-8").write("\n".join(X) + "\n"); return R
if __name__ == "__main__":
    ramasser(); F = sorted(glob.glob(os.path.join(BRUT, "*.ld")), key=os.path.getmtime); S = ranger(F); rapport(); sys.stdout.reconfigure(encoding="utf-8"); print(open(os.path.join(ICI, "RAPPORT.md"), encoding="utf-8").read())
    try:
        import subprocess; subprocess.run([sys.executable, "-B", os.path.join(A, "coach", "programme.py"), "refaire"], capture_output=True, timeout=60, **({"creationflags": 0x08000000} if os.name == "nt" else {}))
    except Exception as e: print("programme :", repr(e))
    if S:
        try: import conseiller; conseiller.suivre(); conseiller.faire_conseil()
        except Exception as e: print("conseiller :", repr(e))
    if S: import exporter; exporter.tout(S)
