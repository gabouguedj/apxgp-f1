# -*- coding: utf-8 -*-
'LA SAUVEGARDE DE YADO .'
import collections, json, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.dirname(ICI)
class Sauvegarde:
    def __init__(self, dossier=None):
        self.d = dossier or os.path.join(RAC, "sauvegarde"); os.makedirs(self.d, exist_ok=True)
    longueur = None
    def _ajouter(self, nom, x):
        if self.longueur and x.get("circuit"):
            try: q = os.path.join(RAC, "outils"); q in sys.path or sys.path.append(q); from dossier_circuit import nom_trace; x = dict(x, circuit=nom_trace(x["circuit"], self.longueur))
            except Exception: pass
        with open(os.path.join(self.d, nom), "ab+") as b:
            if b.tell() and (b.seek(-1, 2), b.read(1))[1] != b"\n": b.write(b"\n")
        with open(os.path.join(self.d, nom), "a", encoding="utf-8") as f: f.write(json.dumps(x, ensure_ascii=False) + "\n"); f.flush(); os.fsync(f.fileno())
    def lire(self, nom):
        out = []
        try:
            for l in open(os.path.join(self.d, nom), encoding="utf-8"):
                try: out.append(json.loads(l))
                except ValueError: pass
        except OSError: pass
        return out
    def virage(self, a, seance, circuit, voiture, tour, heure=None):
        cr = {"sujets": a.get("sujets"), "notes_12": {m: {s: c.get("note") for s, c in x.items()} for m, x in (a.get("arbre") or {}).items()}}
        self._ajouter("VIRAGES.jsonl", {"heure": heure or time.strftime("%Y-%m-%d %H:%M:%S"), "seance": seance, "circuit": circuit, "voiture": voiture, "tour": tour, "virage": a.get("nom"), "numero": a.get("numero"), "note": a.get("note"), "couleur": a.get("couleur"), "chrono": a.get("chrono"), **({"temps": a["temps"], "note_style": a.get("note_style")} if a.get("temps") else {}),
                                        "reproches": [{k: d.get(k) for k in ("code", "moment", "valeur", "unite", "couleur", "note")} for d in a.get("defauts", [])], **cr})
    def tour(self, b, seance, circuit, voiture, tour, heure=None):
        self._ajouter("TOURS.jsonl", {"heure": heure or b.get("heure"), "seance": seance, "circuit": circuit, "voiture": voiture, "tour": tour, **{k: b.get(k) for k in ("temps_ms", "chrono", "complet", "valide", "record", "note", "ecart_s", "tranches_s", "plus_grosse_perte")}, **{k: (b.get("arbre") or {}).get(k) for k in ("note_virages", "note_chrono", "par_sujet", "par_moment")}, **({"meteo": b["meteo"]} if b.get("meteo") else {}), **({"detail": b["detail"], "note_style": b.get("note_style")} if b.get("detail") else {})})
        self.resumer_a_part()
    fil = None
    def resumer_a_part(self):
        'Voir CLAUDE.md.'
        import threading
        if self.fil is not None and self.fil.is_alive(): return
        def faire():
            try: self.resumer()
            except Exception as e: print("statistiques : erreur", repr(e), flush=True)
        self.fil = threading.Thread(target=faire, daemon=True); self.fil.start()
    def resumer(self):
        S = {"mis_a_jour": time.strftime("%Y-%m-%d %H:%M:%S"), "circuits": {}}; T = collections.defaultdict(list); V = collections.defaultdict(lambda: collections.defaultdict(list))
        for x in self.lire("TOURS.jsonl"): T[x["circuit"]].append(x)
        for x in self.lire("VIRAGES.jsonl"):
            if x.get("note") is not None: V[x["circuit"]][x["virage"]].append(x)
        for c in sorted(set(T) | set(V)):
            ok = [x["temps_ms"] for x in T[c] if x.get("valide") and x.get("temps_ms")]; vs = {}
            for n, l in V[c].items():
                nt = [x["note"] for x in l]; r = collections.Counter(d["code"] for x in l[-10:] for d in x["reproches"][:1])
                vs[n] = {"numero": l[-1].get("numero"), "passages": len(nt), "meilleure": max(nt), "derniere": nt[-1], "moyenne_10": round(sum(nt[-10:]) / len(nt[-10:]), 1), "progression": round(sum(nt[-10:]) / len(nt[-10:]) - sum(nt[:10]) / len(nt[:10]), 1) if len(nt) >= 20 else None, "reproche_principal": r.most_common(1)[0][0] if r else None}
            S["circuits"][c] = {"tours": len(T[c]), "tours_valides": len(ok), "meilleur_ms": min(ok) if ok else None, "meilleure_note_tour": max([x["note"] for x in T[c] if x.get("note") is not None] or [None], key=lambda x: x or 0), "virages": dict(sorted(vs.items(), key=lambda kv: kv[1]["numero"] or 0))}
        p = os.path.join(self.d, "STATS.json"); json.dump(S, open(p + ".part", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(p + ".part", p); return S
def reprendre(dossier=None):
    """Rejoue les anciennes seances d'Imola. Une seance deja presente dans la sauvegarde est sautee."""
    import glob
    sys.path.insert(0, ICI); import bilan_tour as B
    try: IMOLA = {k: {x["ms"]: x["circuit"] == "Imola" for x in v["tours"]} for k, v in json.load(open(os.path.join(ICI, "XP_TOURS.json"), encoding="utf-8")).items()}
    except Exception: IMOLA = {}
    s = Sauvegarde(dossier); vu = {x["seance"] for x in s.lire("VIRAGES.jsonl")} | {x["seance"] for x in s.lire("TOURS.jsonl")}; faites = []
    for f in sorted(glob.glob(os.path.join(RAC, "seances", "2026*.csv"))):
        n = os.path.basename(f)[:-4]
        if n in vu or os.path.getsize(f) < 300000: continue
        L = list(B.lire_seance(f)); q = "%s-%s-%s %s:%s:%s" % (n[:4], n[4:6], n[6:8], n[9:11], n[11:13], n[13:15])
        if L and time.time() - os.path.getmtime(f) < 120: continue
        import tempfile; from coach_arbre import CoachArbre
        tmp = tempfile.mkdtemp(); c = CoachArbre(os.path.join(RAC, "circuits"), "imola"); c.p.fichier = os.path.join(tmp, "m.json"); c.p.dernier = {}; c.sortie = os.path.join(tmp, "v.json"); c.mode = lambda: "complet"
        bs = B.BilanTour(c.dossier, c, "Ferrari SF25", os.path.join(tmp, "t.json")); bs.fichier = None; bs.ref = None; da = None; k = 0; nv = 0; VT = []
        for r in L:
            bs.mesure(r["a"][0], r["cur"], r["valide"])
            if r["last"] > 0 and r["last"] != da:
                if da is not None or r["tour"] > 1 or r["cur"] < 5000:
                    _, b = bs.ligne(r["last"], r["a"][0], r["a"][1], t=r["t"])
                    if b["complet"] and IMOLA.get(n, {}).get(r["last"], True) is not False:
                        k += 1; s.tour(b, n, "imola", "Ferrari SF25", k, q); nv += len(VT)
                        for a in VT: s.virage(a, n, "imola", "Ferrari SF25", k, q)
                    VT = []
                da = r["last"]
            c.mesure(*r["a"], t=r["t"])
            while c.finis: VT.append(c.finis.pop(0))
        faites.append((n, k, nv))
    s.resumer(); return faites
if __name__ == "__main__":
    if sys.argv[1:2] == ["reprendre"]: print(reprendre(sys.argv[2] if len(sys.argv) > 2 else None))
    else: print(json.dumps(Sauvegarde().resumer(), ensure_ascii=False, indent=1))
