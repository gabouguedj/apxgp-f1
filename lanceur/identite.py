# -*- coding: utf-8 -*-
"""QUI EST LE JOUEUR, POUR LE JEU ? Chaque séance écrite pour Assetto Corsa EVO porte l'identité du joueur (numéro Steam et clé de pilote).
Les modèles livrés contiennent des repères (@STEAM_ID@, @CLE_JOUEUR@...) ; ici, on les remplace par l'identité de CET ordinateur, lue dans les fichiers du jeu.
Rien n'est envoyé nulle part.   python identite.py -> dit si l'identité est trouvée (sans l'afficher en entier)"""
import json, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(ICI); SG = os.environ.get("APX_SAVED") or os.path.join(os.environ.get("USERPROFILE", ""), "Saved Games", "ACE")
class SansIdentite(Exception): pass
def _varint(b, i):
    n = s = 0
    while True:
        c = b[i]; i += 1; n |= (c & 127) << s; s += 7
        if c < 128: return n, i
def _champs(b):
    i = 0; out = {}
    while i < len(b):
        t, i = _varint(b, i)
        if t & 7 == 2: n, i = _varint(b, i); out[t >> 3] = b[i:i + n]; i += n
        elif t & 7 == 0: out[t >> 3], i = _varint(b, i)
        else: raise ValueError("forme inconnue")
    return out
_lu = [None]
def lire():
    """{steam, cle, prenom, nom, court, nation}. Lève SansIdentite si le jeu n'a jamais été lancé."""
    if _lu[0]: return _lu[0]
    f = os.path.join(SG, "account.printabledriveraccount")
    try:
        c = _champs(open(f, "rb").read()); steam = c[2 if isinstance(c.get(2), bytes) and c[2].isdigit() else 1].decode("ascii"); k = _champs(next(v for v in c.values() if isinstance(v, bytes) and not v.isdigit()))
        h = "%016x%016x" % (k[1], k[2]); cle = "-".join((h[:8], h[8:12], h[12:16], h[16:20], h[20:]))
        if len(steam) != 17: raise ValueError("numéro Steam inattendu")
    except Exception as e: raise SansIdentite("Identité du joueur introuvable (%s). Lance une fois Assetto Corsa EVO jusqu'au menu, ferme-le, puis réessaie. [%s]" % (os.path.basename(f), type(e).__name__))
    r = {"steam": steam, "cle": cle, "prenom": "Yado", "nom": "Pilote", "court": "YAD", "nation": "FRA"}
    try:                                                   # les noms choisis dans le jeu, s'il a déjà roulé
        for d in json.load(open(os.path.join(SG, "last_season.seasondefinition.json"), encoding="utf-8"))["entrylist"]["drivers"]:
            if d.get("driver_key") == cle: r.update({a: d[b] for a, b in (("prenom", "first_name"), ("nom", "last_name"), ("court", "nick_name"), ("nation", "nation")) if d.get(b)})
    except Exception: pass
    _lu[0] = r; return r
def charger(nom):
    """Un modèle de lanceur\\modeles, avec l'identité du joueur de cet ordinateur."""
    q = lire(); t = open(os.path.join(ICI, "modeles", nom), encoding="utf-8").read()
    for a, b in (("@STEAM_ID@", "steam"), ("@CLE_JOUEUR@", "cle"), ("@PRENOM@", "prenom"), ("@NOM@", "nom"), ("@COURT@", "court"), ("@NATION@", "nation")): t = t.replace(a, json.dumps(q[b], ensure_ascii=False)[1:-1])
    return json.loads(t)
def fabriquer_base():
    """seances\\ACE_crepuscule.seasondefinition et .json : la base des séances à la carte."""
    d = os.path.join(ICI, "seances"); os.makedirs(d, exist_ok=True); j = charger("ACE_crepuscule.json"); f = os.path.join(d, "ACE_crepuscule.seasondefinition"); ou = os.getcwd(); o = os.path.join(A, "outils"); os.chdir(o); sys.path.insert(0, o)
    try:
        import decoder as D; from google.protobuf import json_format, message_factory
        m = json_format.ParseDict(j, message_factory.GetMessageClass(D.pool.FindMessageTypeByName("SeasonDefinition"))(), descriptor_pool=D.pool)
    finally: os.chdir(ou)
    with open(f, "wb") as h: h.write(m.SerializeToString())
    with open(f + ".json", "w", encoding="utf-8") as h: json.dump(j, h, ensure_ascii=False, indent=1)
if __name__ == "__main__":
    try: q = lire(); print("OK : joueur trouvé (Steam ...%s), pilote %s %s" % (q["steam"][-4:], q["prenom"], q["nom"]))
    except SansIdentite as e: print("MANQUE :", e); sys.exit(1)
