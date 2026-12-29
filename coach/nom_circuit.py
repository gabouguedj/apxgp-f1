# -*- coding: utf-8 -*-
'LE NOM DU CIRCUIT, MÊME QUAND LE JEU SE TAIT .'
import json, os
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.environ.get("ATELIER_ESSAI") or os.path.dirname(ICI)
TOL = 0.003
def _texte(b):
    b = b if isinstance(b, bytes) else str(b or "").encode("utf-8"); return b.split(b"\0")[0].decode("utf-8", "replace").strip()
def _simple(x): return "".join(c for c in str(x or "").lower() if c.isalnum())
def _json(*p):
    with open(os.path.join(A, *p), encoding="utf-8") as f: return json.load(f)
_garde = {}
def attendu():
    try:
        se = str(_json("MODE_ACTIF").get("seance") or "")
        if not se or os.path.basename(se) != se: return None
        p = os.path.join(A, "lanceur", "seances", se + ".seasondefinition.json"); cle = (p, os.path.getmtime(p))
        if _garde.get("cle") == cle: return _garde["x"]
        ev = _json("lanceur", "seances", se + ".seasondefinition.json")["event_map"]; e = ev.get("0") or next(iter(ev.values())); m = e["session_map"]; c = (m.get("0") or next(iter(m.values())))["scene"]
        nom, tr, ep = c["track_content_data"]["name"], c.get("track_layout_name") or "", c.get("event_name") or ""
        calques = [_simple(os.path.basename(q.replace("\\", "/"))[:-6].replace("layout_", "", 1)) for q in c.get("containers", []) if os.path.basename(q.replace("\\", "/")).startswith("layout_")]
        L = [x for x in _json("circuits", "LISTE_OFFICIELLE.json") if _simple(x["nom"]) == _simple(nom)]
        r = next((x for x in L if _simple(x["trace"]) == _simple(tr)), None) or next((x for x in L if x["epreuve"] == ep), None) or next((x for x in L if _simple(x["trace"]) in calques), None) or (L[0] if len(L) == 1 else None)
        x = {"nom": nom, "trace": r["trace"] if r else tr, "longueur_m": float(r["longueur_m"]) if r else None, "seance": se}; _garde.update(cle=cle, x=x); return x
    except Exception: return None
def _pres(a, b): return bool(a and b) and abs(a - b) <= TOL * b
def fiche(s=None, g=None):
    """{"circuit", "trace", "longueur_m", "source"}."""
    n, t, L = "", "", None
    try: n, t, L = _texte(s.track), _texte(getattr(s, "track_configuration", b"")), float(s.track_length_m or 0) or None
    except Exception: pass
    a = attendu(); direct = None
    try: direct = float(g.session_state.lap_length_km) * 1000 or None
    except Exception: pass
    if n and a and a["longueur_m"] and direct and not meme(n, L, a["nom"], a["longueur_m"]) and L and not _pres(direct, L) and _pres(direct, a["longueur_m"]): n = ""
    if n: return {"circuit": n, "trace": t, "longueur_m": L or (a["longueur_m"] if a and _simple(a["nom"]) == _simple(n) else None), "source": "jeu"}
    if a: return {"circuit": a["nom"], "trace": a["trace"], "longueur_m": a["longueur_m"], "source": "séance"}
    return {"circuit": "", "trace": t, "longueur_m": L, "source": ""}
def circuit(s=None, g=None): f = fiche(s, g); return f["circuit"], f["longueur_m"], f["source"]
def meme(n1, l1, n2, l2): return _simple(n1) == _simple(n2) and (not l1 or not l2 or _pres(l1, l2))
def ma_place(g):
    try: n, p = int(g.total_drivers), int(g.current_pos)
    except Exception: return None
    return (p + 1, n) if n > 1 and 0 <= p < n else None
class Reveil:
    """La mémoire d'un jeu arrêté net reste lisible, figée. On attend que les compteurs du mouvement ET de l'affichage avancent (sans l'affichage : 40 pas de mouvement, 2 s [C])."""
    def __init__(s): s.p = s.g0 = None; s.n = 0; s.ok = False
    def vivant(s, p, g): return s.compte(p.packet_id, g.packet_id)
    def compte(s, a, b):
        if s.ok: return True
        if s.p is None: s.p, s.g0 = a, b; return False
        if a != s.p: s.p = a; s.n += 1
        s.ok = s.n >= 40 or (s.n > 0 and b != s.g0); return s.ok
_vu = {}
def bouge(qui, p):
    """Le compteur du mouvement a-t-il avancé depuis la dernière question de « qui » ? Pour ceux qui regardent plusieurs fois par seconde."""
    n = getattr(p, "packet_id", None); a = _vu.get(qui); _vu[qui] = n; return n is not None and a is not None and n != a
if __name__ == "__main__":
    try:
        from lecteur_telemetrie import lire_bloc; from structures_acevo import Graphiques, Statique
        print("le jeu :", fiche(lire_bloc("Local\\acevo_pmf_static", Statique), lire_bloc("Local\\acevo_pmf_graphics", Graphiques)))
    except Exception as e: print("jeu pas lisible ici :", e)
    print("la séance lancée :", attendu())
