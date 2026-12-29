/* UN SOLEIL, version page web (23/12/2026) : même dessin que volet/soleil.py, en SVG. Aucune dépendance.
   Soleil.svg({branches: [["trajectoire", 88], ["freinage", null], …], note: 76, titre: "CORDE", fautive: "vitesse", taille: 240, anime: true}) -> texte SVG
   Soleil.poser(element, options) : le pose dans la page. note null : sujet sans mesure, piste éteinte et dessin gris, jamais zéro.
   Police de l'étiquette : « Saira » si la page l'a, sinon une police sans empattement. */
(function (racine) {
  "use strict";
  const CENTRE = 0.17, BOUT = 0.68, DESSIN = 0.835, TAILLE_DESSIN = 0.12, LARGEUR = 0.74, MONTE = 0.033;
  const PALIERS = [[0.0, [226, 38, 54]], [0.35, [250, 84, 54]], [0.55, [255, 156, 38]], [0.72, [255, 222, 56]], [0.86, [150, 222, 84]], [1.0, [34, 206, 104]]];
  const PISTE = [50, 55, 70], PISTE_VIDE = [27, 30, 39], SANS_MESURE = [92, 99, 118], FAUTE = [255, 92, 92], FOND = [14, 16, 22], NOIR = [10, 12, 18];
  const NOTES = { vert: [46, 204, 113], vert_pale: [178, 224, 92], orange: [255, 160, 40], rouge: [255, 92, 92], gris: [150, 156, 170] }, POUSSE_S = 0.35;
  const rgb = c => "rgb(" + c.join(",") + ")", f = v => (Math.round(v * 100) / 100).toString(), rad = a => a * Math.PI / 180;
  let compteur = 0;
  function degrade(t) {
    t = Math.max(0, Math.min(1, t));
    for (let i = 1; i < PALIERS.length; i++) { const [a, ca] = PALIERS[i - 1], [b, cb] = PALIERS[i]; if (t <= b) { const k = (t - a) / (b - a); return ca.map((x, j) => Math.round(x + (cb[j] - x) * k)); } }
    return PALIERS[PALIERS.length - 1][1];
  }
  const LUEUR = [[0.036, 0.09], [0.018, 0.2], [0.0, 1.0], [-0.055, 0.55], [-0.068, 0.42], [-0.081, 0.3], [-0.094, 0.19], [-0.107, 0.09], [-0.12, 0.0]];     /* le bout fluo (16:14) : mêmes valeurs que soleil.py */
  function fluo(t) {
    const [r, g, b] = degrade(t).map(v => v / 255), M = Math.max(r, g, b), m = Math.min(r, g, b);     /* même teinte, saturation et clarté à fond, 12 % de blanc */
    return [r, g, b].map(v => Math.round(255 * ((M === m ? 1 : (v - m) / (M - m)) * .88 + .12)));
  }
  const longueur = n => CENTRE + (BOUT - CENTRE) * Math.max(0, Math.min(100, n)) / 100;
  const couleurNote = n => NOTES[n == null ? "gris" : n >= 85 ? "vert" : n >= 70 ? "vert_pale" : n >= 50 ? "orange" : "rouge"];
  /* Un rayon : il part du centre et s'élargit jusqu'à l. */
  function secteur(cx, cy, a, demi, r0, l) {
    const b0 = demi, b1 = demi, p = (r, d) => f(cx + r * Math.cos(rad(d))) + " " + f(cy + r * Math.sin(rad(d)));
    return { plein: "M" + p(r0, a - b0) + "L" + p(l, a - b1) + "A" + f(l) + " " + f(l) + " 0 0 1 " + p(l, a + b1) + "L" + p(r0, a + b0) + "A" + f(r0) + " " + f(r0) + " 0 0 0 " + p(r0, a - b0) + "Z", bout: "M" + p(l, a - b1) + "A" + f(l) + " " + f(l) + " 0 0 1 " + p(l, a + b1) };
  }
  function icone(sujet, x, y, r, c) {
    const s = sujet.toLowerCase(), k = rgb(c), rond = (a, b, q, col) => `<circle cx="${f(a)}" cy="${f(b)}" r="${f(q)}" fill="${col}"/>`;
    const trait = (pts, e) => `<polyline points="${pts.map(p => f(p[0]) + "," + f(p[1])).join(" ")}" fill="none" stroke="${k}" stroke-width="${f(e)}" stroke-linecap="round" stroke-linejoin="round"/>`;
    if (s.startsWith("traj")) return `<circle cx="${f(x)}" cy="${f(y)}" r="${f(r * .8)}" fill="none" stroke="${k}" stroke-width="${f(r * .24)}"/>` + rond(x, y, r * .22, k) + [180, 0, 90].map(a => trait([[x, y], [x + r * .74 * Math.cos(rad(a)), y + r * .74 * Math.sin(rad(a))]], r * .2)).join("");
    if (s.startsWith("frein")) return rond(x, y, r * .95, k) + rond(x, y, r * .36, rgb(c === NOIR ? FAUTE : FOND)) + [.3, 1.87, 3.44, 5].map(a => rond(x + r * .64 * Math.cos(a), y + r * .64 * Math.sin(a), r * .12, rgb(c === NOIR ? FAUTE : FOND))).join("");
    if (s.startsWith("vit") || s.startsWith("pass")) return `<path d="M${f(x - r * .82)} ${f(y + r * .4)}A${f(r * .82)} ${f(r * .82)} 0 0 1 ${f(x + r * .82)} ${f(y + r * .4)}" fill="none" stroke="${k}" stroke-width="${f(r * .34)}"/>` + trait([[x, y + r * .45], [x + r * .5, y - r * .3]], r * .3);
    if (s.startsWith("rapp")) return trait([[x - r * .7, y - r * .75], [x - r * .7, y + r * .75]], r * .3) + trait([[x, y - r * .75], [x, y + r * .75]], r * .3) + trait([[x - r * .7, y], [x + r * .7, y], [x + r * .7, y - r * .75]], r * .3);
    if (s.startsWith("prop")) return `<polygon points="${[0, 1, 2, 3, 4, 5, 6, 7].map(i => { const q = i % 2 ? r * .3 : r; return f(x + q * Math.sin(i * Math.PI / 4)) + "," + f(y - q * Math.cos(i * Math.PI / 4)); }).join(" ")}" fill="${k}"/>`;
    if (s.startsWith("acc") || s.startsWith("gaz")) return `<polygon points="${[[-.35, -.95], [.6, -.8], [.35, .95], [-.6, .8]].map(p => f(x + r * p[0]) + "," + f(y + r * p[1])).join(" ")}" fill="${k}"/>`;
    return `<text x="${f(x)}" y="${f(y + r * .7)}" text-anchor="middle" font-weight="700" font-size="${f(r * 2)}" fill="${k}">${s.slice(0, 1).toUpperCase()}</text>`;
  }
  function svg(o) {
    const b = o.branches || [], n = Math.max(3, b.length), r = 50, x = 52, y = o.titre ? 51 : 52, yc = y - MONTE * r, h = o.titre ? 114 : 104, id = "soleil" + (++compteur), c = couleurNote(o.note), demi = LARGEUR * 180 / n, r0 = CENTRE * r, t = o.taille || 240;
    const net = v => String(v).replace(/[&<>"]/g, q => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[q]);
    const stops = PALIERS.map(([a, q]) => `<stop offset="${f((CENTRE + (BOUT - CENTRE) * a) / BOUT)}" stop-color="${rgb(q)}"/>`).join("");
    let pistes = "", rayons = "", dessins = "";
    b.forEach(([s, k], i) => {
      const a = -90 + 360 * i / n, ix = x + DESSIN * r * Math.cos(rad(a)), iy = yc + DESSIN * r * Math.sin(rad(a)), ti = TAILLE_DESSIN * r;
      pistes += `<path d="${secteur(x, yc, a, demi, r0, BOUT * r).plein}" fill="${rgb(k == null ? PISTE_VIDE : PISTE)}"/>`;
      if (k != null) { const q = secteur(x, yc, a, demi, r0, Math.max(r0 + .1, longueur(k) * r)); rayons += `<path d="${q.plein}" fill="url(#${id}g)"/>` + LUEUR.slice(1).map(([d], j) => { const [d0, force] = LUEUR[j], bas = Math.max(CENTRE, longueur(k) + d), haut = longueur(k) + d0; return haut > bas ? `<path d="${secteur(x, yc, a, demi, bas * r, haut * r).plein}" fill="${rgb(fluo(k / 100))}" fill-opacity="${force}"/>` : ""; }).join(""); }
      dessins += s === o.fautive ? `<circle cx="${f(ix)}" cy="${f(iy)}" r="${f(ti * 1.42)}" fill="${rgb(FAUTE)}"/>` + icone(s, ix, iy, ti * .98, NOIR) : icone(s, ix, iy, ti, k == null ? SANS_MESURE : degrade(k / 100));
    });
    const anime = o.anime && !(racine.matchMedia && racine.matchMedia("(prefers-reduced-motion: reduce)").matches), fin = f((BOUT + .04) * r);
    const pousse = anime ? `<animate attributeName="r" from="${f(r0)}" to="${fin}" dur="${POUSSE_S}s" begin="${o.retard || 0}s" calcMode="spline" keyTimes="0;1" keySplines="0.2 0.8 0.3 1" fill="freeze"/>` : "";
    const nom = (o.titre ? o.titre + " " : "") + (o.note == null ? "sans note" : o.note) + " : " + b.map(([s, k]) => s + " " + (k == null ? "pas de mesure" : k)).join(", ");
    const pied = o.titre ? `<rect x="${x - 44}" y="${y + r - 9}" width="88" height="21" rx="10.5" fill="${rgb(c)}"/><text x="${x}" y="${y + r + 7.6}" text-anchor="middle" fill="${rgb(NOIR)}" font-family="Saira, 'Segoe UI', sans-serif" font-weight="700" font-size="12.5">${net(o.titre)}<tspan dx="6" font-size="19">${o.note == null ? "–" : net(o.note)}</tspan></text>` : "";
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 104 ${h}" width="${t}" height="${f(t * h / 104)}" role="img" aria-label="${net(nom)}"><defs><radialGradient id="${id}g" gradientUnits="userSpaceOnUse" cx="${x}" cy="${f(yc)}" r="${f(BOUT * r)}">${stops}</radialGradient><clipPath id="${id}c"><circle cx="${x}" cy="${f(yc)}" r="${anime ? f(r0) : fin}">${pousse}</circle></clipPath></defs>` +
      `<circle cx="${x}" cy="${y}" r="${f(r * .975)}" fill="rgba(14,16,22,.925)" stroke="${rgb(c)}" stroke-width="${f(.05 * r)}"/>${pistes}<g clip-path="url(#${id}c)">${rayons}</g>${dessins}${pied}</svg>`;
  }
  const api = { svg, poser: (el, o) => { el.innerHTML = svg(o); return el.firstChild; }, degrade, fluo, longueur, constantes: { LUEUR, CENTRE, BOUT, DESSIN, TAILLE_DESSIN, LARGEUR, MONTE, PALIERS, POUSSE_S } };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else racine.Soleil = api;
})(typeof window !== "undefined" ? window : globalThis);
