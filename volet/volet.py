# -*- coding: utf-8 -*-
'Le VOLET de Marco :'
import ctypes, json, math, os, re, random, sys, time, tkinter as tk
import tkinter.font as tkfont
from PIL import Image, ImageDraw, ImageFont, ImageTk, ImageFilter

ICI = os.path.dirname(os.path.abspath(__file__))
MODE_ACTIF = os.path.join(os.path.dirname(ICI), "MODE_ACTIF")
CLE = "#010203"; CLE_RGB = (1, 2, 3)

PERSOS = {
    "marco": {"nom": "MARCO", "role": "INGÉNIEUR DE COURSE", "accent": (230, 30, 55), "iris": (40, 175, 190),
              "cheveux": (28, 32, 62), "peau": (244, 205, 168), "voix": ["paul", "hortense"]},

    "rival": {"nom": "LUCA", "role": "LE RIVAL", "accent": (20, 20, 24), "iris": (120, 90, 40),
              "cheveux": (60, 40, 25), "peau": (226, 186, 150), "voix": ["paul", "hortense"]},
    "directrice": {"nom": "ELENA", "role": "DIRECTRICE D'ÉQUIPE", "accent": (255, 212, 0), "iris": (70, 120, 60),
              "cheveux": (90, 30, 30), "peau": (240, 200, 170), "voix": ["hortense", "julie"]},
    "commentateur": {"nom": "RADIO", "role": "COMMENTATEUR", "accent": (40, 120, 230), "iris": (60, 60, 70),
              "cheveux": (150, 150, 155), "peau": (236, 196, 160), "voix": ["paul", "hortense"]},
}
HUMEURS = {
    "calme":     {"sourcil": (0, 0),   "sourire": 2,  "rate": 0,  "pitch": 0},
    "content":   {"sourcil": (-6, -6), "sourire": 9,  "rate": 1,  "pitch": 3},
    "concentre": {"sourcil": (4, 2),   "sourire": 0,  "rate": 0,  "pitch": -2},
    "surpris":   {"sourcil": (-2, -9), "sourire": -1, "rate": 2,  "pitch": 6},
    "inquiet":   {"sourcil": (-6, -2), "sourire": -3, "rate": -1, "pitch": 1},
}

def arg(nom, defaut=None):
    return sys.argv[sys.argv.index(nom) + 1] if nom in sys.argv else defaut

POLICES = os.path.join(ICI, "polices")
def police(noms, taille):
    for n in noms:
        if os.path.exists(os.path.join(POLICES, n)): return ImageFont.truetype(os.path.join(POLICES, n), taille)
        for p in (os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", n),):
            if os.path.exists(p): return ImageFont.truetype(p, taille)
    return ImageFont.load_default()

def portrait(perso, humeur, bouche, yeux, taille):
    K = taille * 2 / 200.0
    im = Image.new("RGB", (int(200 * K), int(200 * K)), (250, 244, 228)); d = ImageDraw.Draw(im)
    P = lambda *xy: [v * K for v in xy]
    ac, ir, ch, pe = perso["accent"], perso["iris"], perso["cheveux"], perso["peau"]
    cx, cy = 100, 112
    for i in range(36):
        a = i * math.tau / 36 + 0.05
        r1, r2 = 62 + (i % 3) * 6, 150
        w = 3 if i % 2 else 1.4
        d.line(P(cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + r2 * math.cos(a), cy + r2 * math.sin(a)),
               fill=(ac[0], ac[1] + 60, ac[2] + 60) if i % 4 == 0 else (215, 205, 190), width=int(w * K))
    d.ellipse(P(38, 120, 162, 232), fill=(24, 26, 34), outline=(0, 0, 0), width=int(3 * K))
    d.polygon(P(82, 150, 118, 150, 112, 172, 88, 172), fill=pe, outline=(0, 0, 0))
    d.polygon(P(70, 182, 100, 200, 130, 182, 128, 200, 72, 200), fill=ac)
    d.ellipse(P(60, 52, 140, 160), fill=pe, outline=(0, 0, 0), width=int(3 * K))
    d.polygon(P(61.5, 120, 100, 166, 138.5, 120), fill=pe)
    d.line(P(61.5, 120, 100, 166, 138.5, 120), fill=(0, 0, 0), width=int(3 * K), joint="curve")
    pics = [(52, 98), (50, 62), (66, 72), (64, 36), (84, 54), (92, 24), (106, 50), (124, 28), (126, 56),
            (146, 44), (140, 72), (154, 70), (148, 100), (136, 78), (118, 70), (100, 80), (82, 70), (66, 86)]
    d.polygon(P(*sum(pics, ())), fill=ch, outline=(0, 0, 0))
    d.line(P(96, 40, 112, 58), fill=(90, 100, 150), width=int(3 * K))
    d.arc(P(48, 40, 152, 150), 190, 350, fill=(60, 62, 70), width=int(7 * K))
    d.rounded_rectangle(P(44, 92, 62, 126), radius=6 * K, fill=(50, 52, 60), outline=(0, 0, 0), width=int(2 * K))
    d.rounded_rectangle(P(138, 92, 156, 126), radius=6 * K, fill=(50, 52, 60), outline=(0, 0, 0), width=int(2 * K))
    d.line(P(56, 124, 64, 142, 84, 148), fill=(60, 62, 70), width=int(3 * K), joint="curve")
    d.ellipse(P(82, 143, 92, 153), fill=ac, outline=(0, 0, 0))
    h = HUMEURS[humeur]; ang, haut = h["sourcil"]
    for s in (-1, 1):
        ex = 100 + s * 19
        if yeux:
            d.ellipse(P(ex - 12, 96, ex + 12, 120), fill=(255, 255, 255), outline=(0, 0, 0), width=int(2 * K))
            d.ellipse(P(ex - 8, 99, ex + 8, 119), fill=ir)
            d.ellipse(P(ex - 4.5, 103, ex + 4.5, 115), fill=(10, 12, 20))
            d.ellipse(P(ex - 6, 101, ex - 1, 106), fill=(255, 255, 255))
            d.ellipse(P(ex + 2, 111, ex + 4.5, 113.5), fill=(255, 255, 255))
            d.line(P(ex - 13, 97, ex + 13, 96), fill=(0, 0, 0), width=int(3 * K))
        else:
            d.arc(P(ex - 12, 100, ex + 12, 116), 200, 340, fill=(0, 0, 0), width=int(3 * K))
        x_int, x_ext = ex - s * 12, ex + s * 12
        d.line(P(x_int, 88 + haut + ang, x_ext, 86 + haut - ang * 0.3), fill=ch, width=int(4 * K))
    if humeur == "content":
        for s in (-1, 1): d.ellipse(P(100 + s * 27 - 7, 124, 100 + s * 27 + 7, 130), fill=(245, 160, 150))
    my = 142
    if bouche == 0:
        sm = h["sourire"]
        d.line(P(90, my - sm * 0.3, 100, my + sm * 0.5, 110, my - sm * 0.3), fill=(60, 20, 20), width=int(2.5 * K), joint="curve")
    else:
        hb = 5 if bouche == 1 else 9
        d.ellipse(P(92, my - hb / 2, 108, my + hb / 2 + 2), fill=(120, 25, 35), outline=(0, 0, 0), width=int(2 * K))
        d.ellipse(P(96, my + hb / 2 - 2, 104, my + hb / 2 + 2), fill=(230, 110, 120))
    z = 16 * K
    return im.crop((int(z), int(z * 0.7), int(200 * K - z), int(200 * K - z * 1.3))).resize((taille, taille), Image.LANCZOS)

def panneau(W, H, u, perso, titre, porte, bulle, infos):
    K = 2
    im = Image.new("RGB", (W * K, H * K), CLE_RGB); d = ImageDraw.Draw(im)
    S = lambda *xy: [v * K for v in xy]
    ac = perso["accent"]; ob = int(26 * u)
    d.polygon(S(ob, 0, W, 0, W, H, 0, H), fill=(18, 20, 27))
    for yy in range(0, int(110 * u), int(9 * u)):
        for xx in range(int(W - 260 * u), W, int(9 * u)):
            r = max(0.6, (xx - (W - 260 * u)) / (260 * u) * 2.6 * u * (1 - yy / (110 * u)))
            d.ellipse(S(xx - r, yy - r, xx + r, yy + r), fill=(70, 22, 32))
    d.polygon(S(ob, 0, W, 0, W, 6 * u, ob - 6 * u * ob / H, 6 * u), fill=ac)
    f_nom = police(["Unbounded-Black.ttf", "bahnschrift.ttf", "segoeuib.ttf"], int(44 * u * K))
    f_role = police(["Saira-SemiBold.ttf", "bahnschrift.ttf", "segoeui.ttf"], int(15 * u * K))
    bx0, by0, bx1, by1 = 40 * u, 16 * u, 400 * u, 66 * u
    d.polygon(S(bx0 + 14 * u, by0, bx1, by0, bx1 - 14 * u, by1, bx0, by1), fill=ac, outline=(0, 0, 0))
    d.text(S(bx0 + 24 * u, by0 + 1 * u), perso["nom"], font=f_nom, fill=(255, 255, 255))
    rx = bx0 + 24 * u + d.textlength(perso["nom"], font=f_nom) / K + 14 * u
    d.text(S(rx, by0 + 7 * u), perso["role"], font=f_role, fill=(255, 225, 225))
    d.ellipse(S(rx + 1 * u, by0 + 31 * u, rx + 9 * u, by0 + 39 * u), fill=(255, 255, 255))
    d.text(S(rx + 14 * u, by0 + 28 * u), "RADIO", font=f_role, fill=(255, 255, 255))
    if titre:
        f_t = police(["Saira-Bold.ttf", "bahnschrift.ttf", "segoeuib.ttf"], int(20 * u * K))

        ty = (H - 44 * u) if infos else (28 * u)
        d.text(S(W - 24 * u - d.textlength(titre, font=f_t) / K, ty), titre, font=f_t, fill=(255, 210, 0))
    px0, py0, px1, py1 = porte
    d.polygon(S(px0 + 10 * u, py0, px1, py0, px1 - 10 * u, py1, px0, py1), fill=(0, 0, 0))
    qx0, qy0, qx1, qy1 = bulle
    d.rounded_rectangle(S(qx0, qy0, qx1, qy1), radius=26 * u * K, fill=(255, 255, 255), outline=(0, 0, 0), width=int(4 * u * K))
    ty = qy0 + 46 * u
    d.polygon(S(qx0 + 3 * u, ty - 14 * u, porte[2] - 6 * u, ty + 8 * u, qx0 + 3 * u, ty + 14 * u), fill=(255, 255, 255))
    d.line(S(qx0 + 1 * u, ty - 15 * u, porte[2] - 6 * u, ty + 8 * u, qx0 + 1 * u, ty + 15 * u), fill=(0, 0, 0), width=int(4 * u * K))
    f_lab = police(["Saira-Bold.ttf", "bahnschrift.ttf", "segoeuib.ttf"], int(14 * u * K))
    f_val = police(["Saira-Bold.ttf", "bahnschrift.ttf", "segoeuib.ttf"], int(24 * u * K))
    x = 40 * u; y0 = H - 58 * u
    for lab, val in infos:
        wv = max(d.textlength(val, font=f_val), d.textlength(lab, font=f_lab)) / K + 34 * u
        d.polygon(S(x + 10 * u, y0, x + wv, y0, x + wv - 10 * u, y0 + 44 * u, x, y0 + 44 * u), fill=(34, 37, 48), outline=ac)
        d.text(S(x + 18 * u, y0 + 3 * u), lab, font=f_lab, fill=ac)
        d.text(S(x + 16 * u, y0 + 16 * u), val, font=f_val, fill=(255, 255, 255))
        x += wv + 12 * u
    return im.resize((W, H), Image.LANCZOS)

MED = {"bronze": ((255, 178, 122), (200, 105, 47), (122, 58, 20)), "argent": ((255, 255, 255), (185, 198, 214), (110, 126, 147)),
       "or": ((255, 240, 160), (255, 194, 26), (176, 120, 0)), "marco": ((255, 138, 152), (255, 45, 85), (142, 15, 37))}
def medaille(d, cx, cy, r, sorte, gagnee, K):
    if not gagnee:
        d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], outline=(90, 96, 112), width=int(r * 0.16 * K)); return
    c1, c2, c3 = MED[sorte]
    for k in range(12, 0, -1):
        t = k / 12; col = tuple(int(c3[j] + (c1[j] - c3[j]) * (1 - t) ** 0.8) for j in range(3)) if t > 0.5 else c2
        rr = r * t; ox = -r * 0.25 * (1 - t); oy = -r * 0.3 * (1 - t)
        d.ellipse([(cx + ox - rr) * K, (cy + oy - rr) * K, (cx + ox + rr) * K, (cy + oy + rr) * K], fill=col)
    d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], outline=(0, 0, 0), width=int(r * 0.12 * K))
    d.ellipse([(cx - r * 0.55) * K, (cy - r * 0.7) * K, (cx - r * 0.05) * K, (cy - r * 0.35) * K], fill=(255, 255, 255))

def grand_panneau(W, H, u, perso, chap, objectif, bulle_h, infos, meds):
    """Fond fixe du grand panneau. Renvoie l'image et les repères (case du portrait, bulle)."""
    K = 2; im = Image.new("RGB", (W * K, H * K), CLE_RGB); d = ImageDraw.Draw(im)
    S = lambda *xy: [v * K for v in xy]
    ac = perso["accent"]; ob = 34 * u; m = 30 * u

    d.polygon(S(0, 0, W, 0, W - ob, H, 0, H), fill=(14, 16, 22))
    for k in range(0, int(H), int(4 * u)):
        a = k / H; d.line(S(0, k, W - ob * a, k), fill=(14 + int(10 * a), 16 + int(6 * a), 22 + int(14 * a)), width=int(4 * u * K))
    for yy in range(0, int(260 * u), int(10 * u)):
        for xx in range(0, int(300 * u), int(10 * u)):
            r = max(0.5, (1 - xx / (300 * u)) * 3.0 * u * (1 - yy / (260 * u)))
            d.ellipse(S(xx - r, yy - r, xx + r, yy + r), fill=(78, 20, 34))
    d.line(S(W, 0, W - ob, H), fill=ac, width=int(7 * u * K))
    d.line(S(W - 10 * u, 0, W - ob - 10 * u, H), fill=(255, 212, 0), width=int(2 * u * K))
    f_nom = police(["Unbounded-Black.ttf", "bahnschrift.ttf", "segoeuib.ttf"], int(52 * u * K))
    f_role = police(["Saira-SemiBold.ttf", "bahnschrift.ttf", "segoeui.ttf"], int(17 * u * K))
    f_tit = police(["Saira-Bold.ttf", "bahnschrift.ttf", "segoeuib.ttf"], int(22 * u * K))
    f_chap = police(["Unbounded-Black.ttf", "bahnschrift.ttf", "segoeuib.ttf"], int(34 * u * K))
    f_lab = police(["Saira-Bold.ttf", "bahnschrift.ttf", "segoeuib.ttf"], int(15 * u * K))
    f_val = police(["Saira-Bold.ttf", "bahnschrift.ttf", "segoeuib.ttf"], int(24 * u * K))
    x0, x1 = m, W - ob - m
    y = 42 * u
    d.polygon(S(x0 + 16 * u, y, x1, y, x1 - 16 * u, y + 70 * u, x0, y + 70 * u), fill=ac, outline=(0, 0, 0))
    d.text(S(x0 + 26 * u, y + 2 * u), perso["nom"], font=f_nom, fill=(255, 255, 255))
    rx = x0 + 26 * u + d.textlength(perso["nom"], font=f_nom) / K + 16 * u
    d.text(S(rx, y + 12 * u), perso["role"], font=f_role, fill=(255, 225, 225))
    d.ellipse(S(rx + 2 * u, y + 42 * u, rx + 12 * u, y + 52 * u), fill=(255, 255, 255))
    d.text(S(rx + 18 * u, y + 38 * u), "RADIO", font=f_role, fill=(255, 255, 255))
    y += 70 * u + 22 * u
    ch = min(x1 - x0, 360 * u)
    porte = (x0, y, x1, y + ch)
    d.polygon(S(x0 + 14 * u, y, x1, y, x1 - 14 * u, y + ch, x0, y + ch), fill=(0, 0, 0))
    y += ch + 26 * u
    if chap:
        d.text(S(x0, y), chap[0], font=f_tit, fill=(255, 212, 0))
        d.text(S(x0, y + 26 * u), chap[1].upper(), font=f_chap, fill=(255, 255, 255))
        y += 26 * u + 46 * u
    if objectif:
        wv = min(d.textlength(objectif, font=f_val) / K + 52 * u, x1 - x0)
        d.polygon(S(x0 + 12 * u, y, x0 + wv, y, x0 + wv - 12 * u, y + 66 * u, x0, y + 66 * u), fill=(60, 14, 26), outline=ac, width=int(2 * u * K))
        d.text(S(x0 + 24 * u, y + 6 * u), "OBJECTIF", font=f_lab, fill=(255, 90, 110))
        d.text(S(x0 + 22 * u, y + 26 * u), objectif, font=f_val, fill=(255, 255, 255))
        y += 66 * u + 24 * u
    bulle = (x0, y + 20 * u, x1, y + 20 * u + bulle_h)
    qx0, qy0, qx1, qy1 = bulle
    d.rounded_rectangle(S(qx0, qy0, qx1, qy1), radius=28 * u * K, fill=(255, 255, 255), outline=(0, 0, 0), width=int(4 * u * K))
    tx = qx0 + 70 * u
    d.polygon(S(tx, qy0 + 3 * u, tx + 18 * u, qy0 - 26 * u, tx + 40 * u, qy0 + 3 * u), fill=(255, 255, 255))
    d.line(S(tx - 1 * u, qy0 + 1 * u, tx + 18 * u, qy0 - 27 * u, tx + 41 * u, qy0 + 1 * u), fill=(0, 0, 0), width=int(4 * u * K))
    yb = H - 46 * u
    d.text(S(x0, yb), "ATELIER ACE  ·  MODE MARCO", font=f_lab, fill=(91, 103, 133))
    if meds is not None:
        ym = qy1 + 52 * u
        d.text(S(x0, ym - 6 * u), "TON CARNET", font=f_lab, fill=(154, 168, 199))
        for k, sorte in enumerate(("bronze", "argent", "or", "marco")):
            rang = ["aucune", "bronze", "argent", "or", "marco"].index(meds) if meds in ("aucune", "bronze", "argent", "or", "marco") else 0
            gagnee = k < rang
            cx = x0 + 160 * u + k * 56 * u; cy = ym + 6 * u
            if sorte == "marco" and not gagnee:
                d.ellipse(S(cx - 19 * u, cy - 19 * u, cx + 19 * u, cy + 19 * u), outline=(90, 96, 112), width=int(3 * u * K))
                d.text(S(cx - 6 * u, cy - 14 * u), "?", font=f_lab, fill=(91, 103, 133))
            else: medaille(d, cx, cy, 19 * u, sorte, gagnee, K)
    if infos:
        x = x0 + 160 * u + 4 * 56 * u - 6 * u; yi = qy1 + 52 * u - 17 * u
        for lab, val in infos:
            wv = max(d.textlength(val, font=f_val), d.textlength(lab, font=f_lab)) / K + 34 * u
            d.polygon(S(x + 10 * u, yi, x + wv, yi, x + wv - 10 * u, yi + 46 * u, x, yi + 46 * u), fill=(34, 37, 48), outline=ac)
            d.text(S(x + 18 * u, yi + 3 * u), lab, font=f_lab, fill=ac)
            d.text(S(x + 16 * u, yi + 17 * u), val, font=f_val, fill=(255, 255, 255))
            x += wv + 12 * u
    return im.resize((W, H), Image.LANCZOS), porte, bulle

def son_palier(chemin, rang, volume):
    """Clochette (f, 2,76 f, 5,4 f) + petite gamme qui monte (une note par palier) ; écrit un WAV, rien d'installé."""
    import wave, struct
    sr = 44100; notes = [523.25, 659.25, 783.99, 1046.5][:max(1, rang)] + [1567.98]
    out = []
    for k, f in enumerate(notes):
        d = 0.11 if k < len(notes) - 1 else 0.9
        for i in range(int(sr * d)):
            t = i / sr
            a = (math.exp(-t / 1.1) * math.sin(2 * math.pi * f * t) + 0.35 * math.exp(-t / 0.34) * math.sin(2 * math.pi * 2.76 * f * t)
                 + 0.15 * math.exp(-t / 0.14) * math.sin(2 * math.pi * 5.4 * f * t))
            out.append(a * min(1, t / 0.004) * 0.32 * volume)
    with wave.open(chemin, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x)) * 32000)) for x in out))

def image_medaille(sorte, taille):
    K = 2; im = Image.new("RGBA", (taille * K, taille * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = taille * K / 2 * 0.92; cx = cy = taille * K / 2
    c1, c2, c3 = MED.get(sorte, MED["or"])
    for k in range(40, 0, -1):
        t = k / 40; col = tuple(int(c3[j] + (c1[j] - c3[j]) * (1 - t) ** 0.9) for j in range(3))
        rr = r * t; ox, oy = -r * 0.22 * (1 - t), -r * 0.28 * (1 - t)
        d.ellipse([cx + ox - rr, cy + oy - rr, cx + ox + rr, cy + oy + rr], fill=col + (255,))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(0, 0, 0, 255), width=int(r * 0.07))
    d.ellipse([cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78], outline=c3 + (255,), width=int(r * 0.04))
    f = police(["Unbounded-Black.ttf", "bahnschrift.ttf", "segoeuib.ttf"], int(r * (0.62 if sorte == "marco" else 0.5)))
    lettre = {"bronze": "3", "argent": "2", "or": "1", "marco": "M"}.get(sorte, "★")
    d.text((cx, cy + r * 0.02), lettre, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=int(r * 0.05), stroke_fill=(0, 0, 0, 255))
    d.ellipse([cx - r * 0.55, cy - r * 0.72, cx - r * 0.1, cy - r * 0.42], fill=(255, 255, 255, 170))
    return im.resize((taille, taille), Image.LANCZOS)

def _a(*chemin): return os.path.join(os.path.dirname(ICI), *chemin)
def etat_menu():
    try: r = json.load(open(_a("coach", "reglages_coach.json"), encoding="utf-8"))
    except Exception: r = {"sujets": {}}
    try: n = json.load(open(_a("lanceur", "entrainement_choisi.json"), encoding="utf-8")).get("numero")
    except Exception: n = None
    return {"marco": os.path.exists(MODE_ACTIF), "remarques": any(r.get("sujets", {}).get(k, True) for k in ("trajectoires", "freinage", "gaz")), "entr": n}
def action_menu(quoi, val=None):
    import subprocess
    PYW = _a(".venv", "Scripts", "pythonw.exe")
    if quoi == "marco":
        if os.path.exists(MODE_ACTIF): os.replace(MODE_ACTIF, _a("lanceur", time.strftime("MODE_ACTIF_retire_%Y%m%d_%H%M%S")))
        else: open(MODE_ACTIF, "w", encoding="utf-8").write(json.dumps({"mode": "menu du bord", "depuis": time.strftime("%Y-%m-%d %H:%M:%S")}))
    elif quoi == "remarques":
        p = _a("coach", "reglages_coach.json")
        try: r = json.load(open(p, encoding="utf-8"))
        except Exception: r = {"volume": 100, "bavardage": "normal", "sujets": {}}
        S = r.setdefault("sujets", {}); S.update(dict.fromkeys(("trajectoires", "freinage", "gaz"), not any(S.get(k, True) for k in ("trajectoires", "freinage", "gaz"))))
        json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    elif quoi == "entr":
        json.dump({"numero": val}, open(_a("lanceur", "entrainement_choisi.json"), "w", encoding="utf-8"))
        q = "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ? { $_.CommandLine -like '*medailles.py*guetter*' } | % { Stop-Process -Id $_.ProcessId -Force }"
        subprocess.run(["powershell", "-NoProfile", "-Command", q], creationflags=0x08000000)
        if val:
            subprocess.Popen([PYW, _a("lanceur", "medailles.py"), "guetter", str(val)], creationflags=0x08000000)
            try:
                ch = next(c for c in json.load(open(_a("lanceur", "chapitres.json"), encoding="utf-8"))["chapitres"] if c["numero"] == val)
                if not os.path.exists(MODE_ACTIF): action_menu("marco")
                subprocess.Popen([PYW, os.path.join(ICI, "volet.py"), f"Entraînement : {ch['titre']}. Objectif : {ch['objectif']}.",
                                  "--humeur", "concentre", "--titre", "ENTRAÎNEMENT", "--objectif", ch["objectif"]], creationflags=0x08000000)
            except Exception: pass

def menu_survol(c, W, H, u, root, E):
    f = tkfont.Font(family="Saira Atelier SemiBold" if "Saira Atelier SemiBold" in tkfont.families() else "Segoe UI Semibold", size=-int(19 * u), weight="bold")
    x0, x1 = 30 * u, W - 34 * u - 30 * u; y = H - 300 * u
    c.create_rectangle(x0 - 10 * u, y - 16 * u, x1 + 10 * u, H - 70 * u, fill="#0e1016", outline="#e61e37", width=max(2, int(2 * u)))
    c.create_text(x0, y - 2 * u, text="MENU MARCO", anchor="nw", fill="#ffd400", font=f)
    boutons = []
    def bouton(x, yy, w, h, txt, actif, cb):
        r = c.create_rectangle(x, yy, x + w, yy + h, fill="#e61e37" if actif else "#22252f", outline="#000", width=2)
        t = c.create_text(x + w / 2, yy + h / 2, text=txt, fill="#fff", font=f)
        for it in (r, t): c.tag_bind(it, "<Button-1>", lambda e: cb())
        boutons.extend([r, t])
    def dessiner():
        for it in boutons: c.delete(it)
        boutons.clear(); e = etat_menu(); bw = (x1 - x0 - 12 * u) / 2; yy = y + 34 * u
        bouton(x0, yy, bw, 52 * u, "MARCO : " + ("ALLUMÉ" if e["marco"] else "ÉTEINT"), e["marco"], lambda: (action_menu("marco"), dessiner()))
        bouton(x0 + bw + 12 * u, yy, bw, 52 * u, "VIRAGES : " + ("OUI" if e["remarques"] else "NON"), e["remarques"], lambda: (action_menu("remarques"), dessiner()))
        yy += 70 * u; c.create_text(x0, yy, text="ENTRAÎNEMENT", anchor="nw", fill="#9aa8c7", font=f); yy += 32 * u
        w4 = (x1 - x0 - 3 * 10 * u) / 4
        for k, (n, lab) in enumerate([(1, "RIVAZZA"), (2, "TOSA"), (3, "V. ALTA"), (0, "LIBRE")]):
            bouton(x0 + k * (w4 + 10 * u), yy, w4, 50 * u, lab, e["entr"] == n, lambda n=n: (action_menu("entr", n), dessiner()))
    dessiner()

def main():
    texte = next((a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--")
                  and sys.argv[i - 1] not in ("--perso", "--humeur", "--titre", "--objectif", "--info", "--volume", "--taille", "--recompense")), "")
    essai = "--essai" in sys.argv
    survol = "--survol" in sys.argv
    DERNIER = os.path.join(ICI, "dernier.json")
    if survol:
        try:
            dj = json.load(open(DERNIER, encoding="utf-8"))
            texte = dj.get("texte", ""); sys.argv += ["--humeur", dj.get("humeur", "calme")]
            if dj.get("titre"): sys.argv += ["--titre", dj["titre"]]
            if dj.get("objectif"): sys.argv += ["--objectif", dj["objectif"]]
        except Exception: texte = "Salut Yado, c'est Marco. Je suis là si tu as besoin."
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(ICI), "coach")); import fil
            fl = fil.derniers(4)
            if fl: texte = "\n".join(f"{m['h']}  {m['texte']}" for m in fl)
        except Exception: pass
    elif texte and not essai:
        try: sys.path.insert(0, os.path.join(os.path.dirname(ICI), "coach")); import fil; fil.ajouter(texte, arg("--humeur"))
        except Exception: pass
        try: json.dump({"texte": texte, "humeur": arg("--humeur", "calme"), "titre": arg("--titre", ""), "objectif": arg("--objectif", "")},
                       open(DERNIER, "w", encoding="utf-8"), ensure_ascii=False)
        except Exception: pass
    if not texte: return 2
    if not essai and not survol and not os.path.exists(MODE_ACTIF): return 0
    perso = PERSOS.get(arg("--perso", "marco"), PERSOS["marco"])
    humeur = arg("--humeur", "calme"); humeur = humeur if humeur in HUMEURS else "calme"
    infos = []
    if arg("--objectif"): infos.append(("OBJECTIF", arg("--objectif")))
    if arg("--info") and "|" in arg("--info"): infos.append(tuple(arg("--info").split("|", 1)))
    try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    for n in ("Saira-SemiBold.ttf", "Saira-Bold.ttf"):
        try: ctypes.windll.gdi32.AddFontResourceExW(os.path.join(POLICES, n), 0x10, 0)
        except Exception: pass

    taille_v = arg("--taille", "auto")
    if taille_v == "auto":
        taille_v = "stand"
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(ICI), "coach"))
            from lecteur_telemetrie import lire_bloc
            from structures_acevo import Physique
            ph = lire_bloc("Local\\acevo_pmf_physics", Physique)
            if ph is not None and getattr(ph, "speed_kmh", 0) > 5: taille_v = "course"
        except Exception: pass
    echelle = 0.85 if taille_v == "course" else 1.0
    calme = "--calme" in sys.argv

    ctypes.windll.user32.GetForegroundWindow.restype = ctypes.c_void_p; devant = ctypes.windll.user32.GetForegroundWindow()
    root = tk.Tk(); root.overrideredirect(True); root.configure(bg=CLE)
    root.wm_attributes("-topmost", True); root.wm_attributes("-transparentcolor", CLE); root.wm_attributes("-alpha", 1.0)
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight(); u = sh / 1080 * echelle
    W, H = int(560 * u), sh
    mots = [(m.start(), m.end(), m.group()) for m in re.finditer(r"\S+|\n", texte)]
    def mise_en_page(taille, larg):
        f = tkfont.Font(family="Saira Atelier SemiBold" if "Saira Atelier SemiBold" in tkfont.families() else "Segoe UI Semibold", size=-int(taille * u)); sp = f.measure(" ")
        lh = f.metrics("linespace") * 0.98; x, yy, pos = 0, 0, []
        for (a, b, m) in mots:
            if m == "\n": pos.append((x, yy, 0)); x = 0; yy += lh * 1.25; continue
            w = f.measure(m)
            if x + w > larg and x > 0: x = 0; yy += lh
            pos.append((x, yy, w)); x += w + sp
        return f, lh, pos, yy + lh
    larg = (560 - 34 - 60 - 56) * u
    for taille in (30, 28, 26, 24, 22, 20):
        f, lh, pos, haut = mise_en_page(taille, larg)
        if haut <= 200 * u: break
    hb = max(140 * u, haut + 48 * u)
    A_ = os.path.dirname(ICI); chap, meds = None, None
    try:
        cc = json.load(open(os.path.join(A_, "lanceur", "chapitre_en_cours.json"), encoding="utf-8"))
        if arg("--titre", "").upper().startswith("CHAPITRE"): chap = (arg("--titre"), cc.get("titre", ""))
        elif arg("--titre"): chap = (arg("--titre"), "")
        pr = json.load(open(os.path.join(A_, "lanceur", "progression.json"), encoding="utf-8"))
        meds = pr.get("chapitres", {}).get(str(cc.get("numero", 1)), {}).get("medaille", "aucune")
        try:
            if json.load(open(os.path.join(A_, "MODE_ACTIF"), encoding="utf-8")).get("seance", "").startswith("HIST_"): cc = json.load(open(os.path.join(A_, "histoire", "sortie", "chapitre.json"), encoding="utf-8")); chap = (arg("--titre"), cc.get("titre", "")); meds = "aucune"
        except Exception: pass
    except Exception:
        if arg("--titre"): chap = (arg("--titre"), "")
    infos2 = [i for i in infos if i[0] != "OBJECTIF"]
    img, porte, bulle = grand_panneau(W, H, u, perso, chap, arg("--objectif"), hb, infos2, meds)
    fond = ImageTk.PhotoImage(img)
    xf, y = 0, 0
    c = tk.Canvas(root, width=W, height=H, bg=CLE, highlightthickness=0); c.pack()
    c.create_image(0, 0, image=fond, anchor="nw")
    ts = int(porte[3] - porte[1] - 16 * u)
    sprites = {(b, e): ImageTk.PhotoImage(portrait(perso, humeur, b, e, ts)) for b in (0, 1, 2) for e in (True, False)}
    tete = c.create_image(int((porte[0] + porte[2]) / 2), int(porte[1] + 8 * u), image=sprites[(0, True)], anchor="n")

    x0, y0 = bulle[0] + 28 * u, bulle[1] + (hb - haut) / 2
    items = [(c.create_text(x0 + px, y0 + py, text=m, anchor="nw", font=f, fill="#7c838e"), x0 + px, y0 + py, w)
             for (a, b, m), (px, py, w) in zip(mots, pos)]
    surl = c.create_rectangle(0, 0, 0, 0, fill="#ffd400", outline="")
    c.tag_lower(surl); c.tag_raise(surl, 1)

    root.geometry(f"{W}x{H}+{-W}+{y}"); root.update_idletasks()
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
    ex = ctypes.windll.user32.GetWindowLongW(hwnd, -20) | 0x00080000 | 0x08000000 | 0x00000080
    if not survol: ex |= 0x00000020
    ctypes.windll.user32.SetWindowLongW(hwnd, -20, ex)
    if devant and ctypes.windll.user32.GetForegroundWindow() != devant: ctypes.windll.user32.SetForegroundWindow(ctypes.c_void_p(devant))

    import comtypes, comtypes.client
    comtypes.CoInitialize()
    v = comtypes.client.CreateObject("SAPI.SpVoice"); lv = v.GetVoices(); choisie = "défaut"
    noms = [lv.Item(i).GetDescription() for i in range(lv.Count)]
    for pref in perso["voix"]:
        k = next((i for i, n in enumerate(noms) if pref in n.lower()), None)
        if k is not None: v.Voice = lv.Item(k); choisie = noms[k]; break
    h = HUMEURS[humeur]; v.Rate = h["rate"]
    vol_reglages = 100
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(ICI), "coach")); import reglages; vol_reglages = reglages.volume_marco()
    except Exception: pass
    v.Volume = int(arg("--volume", 0 if essai else vol_reglages))
    oc = None
    if not survol and perso["voix"]:
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(ICI), "coach"))
            try:
                import voix_piper as vmod; nom_mod = ""
                wav, duree, reps, nomv = vmod.synthetiser(texte, "Tom", 1 + h["rate"] * 0.06, 1.0, v.Volume / 100.0, humeur=humeur, perso=arg("--perso", "marco"))
            except Exception:
                import voix_onecore as vmod; nom_mod = " (OneCore)"
                wav, duree, reps, nomv = vmod.synthetiser(texte, "Paul", 1 + h["rate"] * 0.06, 1 + h["pitch"] * 0.04, v.Volume / 100.0)
            oc = {"wav": wav, "duree": duree, "reps": reps, "mod": vmod}; choisie = nomv + nom_mod
        except Exception as e:
            oc = None; choisie += f" (Paul impossible : {e})"
    pre = f'<pitch absmiddle="{h["pitch"]}">'
    xml = pre + texte.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") + "</pitch>"
    E = {"t0": time.time(), "parle": False, "fin": None, "sortie": None, "cap": 0, "trace": [], "cligne": time.time() + 2.5}

    def glisser(depart, arrivee, duree, suite=None):
        t0 = time.time()
        def pas():
            k = min(1, (time.time() - t0) / duree); e = 1 - (1 - k) ** 3
            root.geometry(f"+{int(depart + (arrivee - depart) * e)}+{y}")
            if k < 1: root.after(12, pas)
            elif suite: suite()
        pas()

    def parler():
        if oc: oc["mod"].jouer(oc["wav"]); E["parle"] = True; E["t1"] = time.time(); return
        E["parle"] = True; E["t1"] = time.time(); v.Speak(xml, 1 | 8)

    def capture(nom):
        try:
            from PIL import ImageGrab
            ImageGrab.grab(bbox=(xf, y, xf + W, y + H), all_screens=True).save(os.path.join(ICI, nom))
        except Exception as e: print("capture impossible :", e)

    class PT(ctypes.Structure): _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
    def tic():
        now = time.time()
        if survol:
            pt = PT(); ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
            if pt.x <= W + int(30 * u): E["vu"] = now
            if now - E.get("vu", now) > 0.6 and E["sortie"] is None:
                def rendre():
                    root.destroy()
                    try:
                        import subprocess
                        r = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process AssettoCorsaEVO -ErrorAction SilentlyContinue | ? { $_.MainWindowHandle -ne 0 } | Select -First 1).MainWindowHandle"], capture_output=True, text=True, creationflags=0x08000000)
                        hj = int((r.stdout.strip().splitlines() or ["0"])[0] or 0)
                        if hj: ctypes.windll.user32.keybd_event(0xE8, 0, 0, 0); ctypes.windll.user32.keybd_event(0xE8, 0, 2, 0); ctypes.windll.user32.SetForegroundWindow(hj)
                    except Exception: pass
                E["sortie"] = 1; glisser(xf, -W, 0.01 if calme else 0.28, rendre); return
            root.after(60, tic); return
        if E["parle"]:
            if oc:
                el = now - E["t1"]; fini = el >= oc["duree"] + 0.05
                pos = max([p for t, p in oc["reps"] if t <= el] or [0]) if oc["reps"] else int(len(texte) * el / max(0.1, oc["duree"]))
            else:
                s = v.Status; fini = s.RunningState == 1
                pos = s.InputWordPosition - len(pre)
            cur = len(mots) if fini else max([i for i, (a, b, m) in enumerate(mots) if a <= pos] or [0])
            for i, (it, ix, iy, iw) in enumerate(items):
                c.itemconfigure(it, fill="#111111" if i <= cur else "#7c838e")
            if not fini and cur < len(items):
                it, ix, iy, iw = items[cur]; p = 4 * u
                c.coords(surl, ix - p, iy + 2 * u, ix + iw + p, iy + lh - 2 * u)
            else: c.coords(surl, 0, 0, 0, 0)
            b = 0 if fini else (1 + int(now * 11) % 2 if random.random() > 0.12 else 0)
            e = not (E["cligne"] <= now < E["cligne"] + 0.13)
            if now > E["cligne"] + 0.13: E["cligne"] = now + random.uniform(2.2, 4.5)
            c.itemconfigure(tete, image=sprites[(b, e)])
            E["trace"].append((round(now - E["t1"], 2), pos, cur))
            if "--capture" in sys.argv and not fini and E["cap"] == 0 and cur >= len(mots) * 0.55:
                E["cap"] = 1; capture("essai_volet_milieu.png")
            if fini and E["fin"] is None:
                E["fin"] = now
                if "--capture" in sys.argv: capture("essai_volet_fin.png")
            if E["fin"] and now - E["fin"] > 3.0 and E["sortie"] is None:
                E["sortie"] = 1; glisser(xf, -W, 0.01 if calme else 0.35, root.destroy); return
        root.after(30, tic)

    recompense = arg("--recompense")
    def palier(suite):
        """La médaille arrive en grand au milieu de la case (ressort), des éclats partent, un son de palier sonne,
        puis elle se range en coin de case ; ensuite Marco parle."""
        rang = {"bronze": 1, "argent": 2, "or": 3, "marco": 4}.get(recompense, 3)
        try:
            import tempfile, winsound
            wav = os.path.join(tempfile.gettempdir(), "marco_palier.wav"); vol = max(0.0, min(1.0, v.Volume / 100.0))
            try: sys.path.insert(0, _a("musique")); import jouer; jouer.copie("medaille_" + {1: "bronze", 2: "argent"}.get(rang, "or"), vol, wav)
            except Exception: son_palier(wav, rang, vol)
            winsound.PlaySound(wav, winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception: pass
        cxp, cyp = (porte[0] + porte[2]) / 2, (porte[1] + porte[3]) / 2; T = int(ts * 0.62)
        base = image_medaille(recompense, T)
        echelles = [0.25, 0.6, 1.0, 1.18, 1.1, 1.0, 0.97, 1.0] if not calme else [1.0]
        imgs = [ImageTk.PhotoImage(base.resize((max(8, int(T * e)), max(8, int(T * e))), Image.LANCZOS)) for e in echelles]
        E["med_imgs"] = imgs
        med = c.create_image(cxp, cyp, image=imgs[0])
        coul = ["#%02x%02x%02x" % MED.get(recompense, MED["or"])[k % 2] for k in range(13)]
        def pas(k=0):
            if k < len(imgs): c.itemconfigure(med, image=imgs[k]); root.after(45, pas, k + 1); return
            rayons = []
            for j in range(13):
                a = ((j * 61.8) % 100) / 100 * math.tau
                rayons.append((c.create_line(cxp, cyp, cxp, cyp, fill=coul[j], width=max(2, int(6 * u)), capstyle="round"), a))
            def eclat(t=0):
                k2 = t / 10.0; r0, r1 = T * 0.55 + T * 0.4 * k2, T * 0.6 + T * 0.9 * k2
                for it, a in rayons: c.coords(it, cxp + r0 * math.cos(a), cyp + r0 * math.sin(a), cxp + r1 * math.cos(a), cyp + r1 * math.sin(a))
                if t < 10: root.after(30, eclat, t + 1)
                else:
                    for it, _ in rayons: c.delete(it)
                    petit = ImageTk.PhotoImage(base.resize((int(T * 0.42), int(T * 0.42)), Image.LANCZOS)); E["med_petit"] = petit
                    root.after(500, lambda: (c.itemconfigure(med, image=petit), c.coords(med, porte[2] - T * 0.26, porte[1] + T * 0.26), suite()))
            eclat()
        pas()
    if survol:
        for it, *_ in items: c.itemconfigure(it, fill="#111111")
        menu_survol(c, W, H, u, root, E)
        glisser(-W, xf, 0.01 if calme else 0.22)
    elif recompense:
        glisser(-W, xf, 0.01 if calme else 0.32, lambda: root.after(80, lambda: palier(lambda: root.after(150, parler))))
    else:
        glisser(-W, xf, 0.01 if calme else 0.32, lambda: root.after(150, parler))
    root.after(30, tic)
    try:
        open(os.path.join(ICI, "journal.txt"), "a", encoding="utf-8").write(time.strftime("%Y-%m-%d %H:%M:%S ")
            + f"volet ({'survol' if survol else 'essai' if essai else 'mode actif'}) {humeur} voix {choisie} vol {v.Volume} {W}x{H} en {xf},{y} écran {sw}x{sh} | « {texte} »\n")
    except Exception: pass
    root.mainloop()
    if oc:
        try: os.remove(oc["wav"])
        except Exception: pass
    if essai:
        print("voix SAPI disponibles :", noms, "| choisie :", choisie)
        print("durée", round(time.time() - E["t0"], 2), "s | suivi (t, position, mot) :", E["trace"][::max(1, len(E["trace"]) // 15)])
    return 0

if __name__ == "__main__":
    sys.exit(main())
