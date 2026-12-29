# -*- coding: utf-8 -*-
"L'ÉCHELLE D'UN CIRCUIT ."
LONG_M, REF_M = 10000.0, 5000.0
def long(L): return bool(L) and float(L) > LONG_M
def part(x, L):
    """Une marge écrite en part du tour, pour un circuit de 5 km -> la même distance en mètres sur ce circuit. part(0.012, 25947) = 60 m."""
    return x * REF_M / float(L) if long(L) else x
def points(n, L):
    """Combien de points pour garder la même finesse en mètres. points(500, 25947) = 2595, un tous les 10 m."""
    return int(round(n * float(L) / REF_M)) if long(L) else n
def chiffres(L): return 5 if long(L) else 4
