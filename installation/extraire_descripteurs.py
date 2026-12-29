# -*- coding: utf-8 -*-
"""Lit (sans rien changer) les plans de fichiers « protobuf » dans TON exemplaire d'AssettoCorsaEVO.exe et les range dans outils\\acevo_descripteurs.pb.
Ils ne sont pas livrés avec APXGP parce qu'ils appartiennent au jeu.   python extraire_descripteurs.py [chemin de l'exe]"""
import os, re, sys
A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(A, "lanceur")); SORTIE = os.path.join(A, "outils", "acevo_descripteurs.pb")
OK_WT = {1: 2, 2: 2, 3: 2, 4: 2, 5: 2, 6: 2, 7: 2, 8: 2, 9: 2, 10: None, 11: None, 12: 2, 13: 2, 14: 0}; UTILES = ("SeasonDefinition", "AudioSettingsData", "UIStorage")
def varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 127) << s; s += 7
        if c < 128: return r, i
        if s > 63: raise ValueError
def extraire(data):
    from google.protobuf import descriptor_pb2 as D
    out = {}
    for m in re.finditer(rb"\n([\x01-\x7f])([A-Za-z0-9_/\.\-]{1,120}\.proto)", data):
        if m.group(1)[0] != len(m.group(2)): continue
        i = fin = m.start()
        try:
            while i < len(data):
                t, j = varint(data, i); f, w = t >> 3, t & 7
                if f not in OK_WT or (OK_WT[f] is not None and OK_WT[f] != w) or (f in (10, 11) and w not in (0, 2)): break
                if w == 2: n, j = varint(data, j); j += n
                elif w == 0: _, j = varint(data, j)
                else: break
                if j > len(data): break
                i = fin = j
        except Exception: pass
        d = D.FileDescriptorProto()
        try: d.ParseFromString(data[m.start():fin])
        except Exception: continue
        if d.name and (d.message_type or d.enum_type) and d.name not in out: out[d.name] = d
    s = D.FileDescriptorSet(); s.file.extend(out.values()); return s
def main():
    if len(sys.argv) > 1: exe = sys.argv[1]
    else:
        import precontrole
        d = precontrole.dossier_du_jeu()
        if not d: print("MANQUE : Assetto Corsa EVO n'est pas installé par Steam sur cet ordinateur."); return 1
        exe = os.path.join(d, "AssettoCorsaEVO.exe")
    if not os.path.exists(exe): print("MANQUE :", exe); return 1
    s = extraire(open(exe, "rb").read()); noms = {m.name for f in s.file for m in f.message_type}; pas = [u for u in UTILES if u not in noms]
    if pas: print("ÉCHEC : plans introuvables dans cet exe (%s). Le jeu a sans doute changé : voir CLAUDE.md, section 7." % ", ".join(pas)); return 2
    open(SORTIE + ".part", "wb").write(s.SerializeToString()); os.replace(SORTIE + ".part", SORTIE); print("OK : %d plans extraits de %s" % (len(s.file), exe)); return 0
if __name__ == "__main__": sys.exit(main())
