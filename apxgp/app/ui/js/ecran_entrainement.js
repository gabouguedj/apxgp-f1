
(function () {
  'use strict';
  var T = APX.texte, COL = 3, MAXI = 3;
  var D = null, ic = 0, partir = null, redessine = null, neuf = false, avecSetup = false, multi = false, setups = null, objectif = null, numObj = 0, minuterie = null, exo = 0, exos = [], curseur = 0, enCours = false, mesure = 0, survol = null, chiffres = {}, duels = null, progres = null, duel = null;
  var ch = { genre: 'libre', troncon: null, virage: null, sujets: ['freinage'], setup: null, ciel: 'clair', minutes: 20 };
  var GENRES = [['libre', 'Tout'], ['sujet', 'Par sujet'], ['troncon', 'Tronçon'], ['virage', 'Un virage'], ['lignes', 'Lignes'], ['duel', 'Duel']];
  var TOURS = [['libre', 'Avec Marco', 'Il note et commente chaque virage', '« 71. Corde, trop lent. »', '<path d="M4 13a8 8 0 0 1 16 0"/><path d="M4 13v4a2 2 0 0 0 2 2h1v-7H4M20 13v4a2 2 0 0 1-2 2h-1v-7h3"/>'],
    ['decouverte', 'Découverte', 'Il annonce chaque virage, sans aucune note', '« À gauche. Troisième à la corde. »', '<path d="M9 4 3 6.500v13.500l6-2.500 6 2.500 6-2.500V4l-6 2.500z"/><path d="M9 4v13.500M15 6.500V20"/>'],
    ['qualif', 'Qualif', 'Il se tait, puis ton chrono à la ligne', '« Trois dixièmes derrière ton record. »', '<circle cx="12" cy="13.500" r="7.500"/><path d="M12 13.500V9M9.500 2.500h5M12 2.500V6M18 7l1.500-1.500"/>']];
  function onglet() { return ch.genre === 'decouverte' || ch.genre === 'qualif' ? 'libre' : ch.genre; }
  function vierge() { return !(D && connu(C()).tours); }
  function lesTours() { return vierge() ? [TOURS[1], TOURS[0], TOURS[2]] : TOURS; }
  function tourParDefaut() { return vierge() ? 'decouverte' : ch.genre === 'qualif' ? 'qualif' : 'libre'; }
  var AIDES = [['Un bip', 'Monte le rapport', '<path d="M12 20V5M5.500 11.500 12 5l6.500 6.500"/>'], ['Deux bips', 'Ouvre le DRS', '<path d="M3 8h18M3 16h18"/><path d="M7 16l5-8 5 8"/>'], ['Au bout de la ligne', 'Ta note, et ce qui t’a coûté du temps', '<path d="M5 21V4h13l-3 4 3 4H5"/>']];
  var ECHELLE = [100, 98, 95, 90, 85, 80, 75, 70, 60, 50];                                                      // les paliers de coach\points.py, le plus dur en haut
  // même ordre que coach\multi_sujets.py ; cinq sujets, pas un de plus
  var SUJETS = [['freinage', 'Freinage', 'Où tu freines, et comment', '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3.2"/><path d="M12 3v3.500M12 17.500V21M3 12h3.500M17.5 12H21"/>'],
    ['trajectoire', 'Trajectoire', 'Dehors, corde, dehors', '<path d="M5 21C5 10 9 5 20 5"/><path d="M15.5 1.5 20 5l-4.5 3.5"/><path d="M12 21c0-5 2-8 8-8" opacity=".45"/>'],
    ['vitesse', 'Vitesse de passage', 'Ce que tu gardes en virage', '<path d="M4 18a9 9 0 1 1 16 0"/><path d="m12 14 4.5-5.5"/><circle cx="12" cy="14" r="1.4"/>'],
    ['rapports', 'Rapports', 'La bonne vitesse engagée', '<path d="M5 4v16M12 4v16M19 4v8M5 12h14"/><circle cx="5" cy="4" r="1.3"/><circle cx="12" cy="4" r="1.3"/><circle cx="19" cy="4" r="1.3"/><circle cx="5" cy="20" r="1.3"/><circle cx="12" cy="20" r="1.3"/>'],
    ['gaz', 'Gaz', 'Quand tu accélères', '<path d="M8 3h8l1.5 14h-11z"/><path d="M9.5 7h5M9.2 10.500h5.600M8.9 14h6.200M4 21h16"/>']];
  var CIELS = [['clair', 'Clair', 'soleil'], ['couvert', 'Couvert', 'nuages'], ['pluie', 'Pluie', 'pluie']], MINUTES = [10, 20, 30];
  var PALIERS = [['or', 90, 'Or'], ['argent', 80, 'Argent'], ['bronze', 70, 'Bronze']];                       // mêmes seuils que lanceur\entrainement.py
  var SECOURS = { imola: 'Imola', monza: 'Monza', spa: 'Spa-Francorchamps', austin: 'Austin', suzuka: 'Suzuka', red_bull_ring: 'Red Bull Ring', paul_ricard: 'Paul Ricard', nurburgring_gp: 'Nürburgring', laguna_seca: 'Laguna Seca', watkins_glen: 'Watkins Glen', mount_panorama: 'Mount Panorama', fuji: 'Fuji', brands_hatch: 'Brands Hatch', sebring: 'Sebring', road_atlanta: 'Road Atlanta', donington: 'Donington Park', kyalami: 'Kyalami', oulton_park: 'Oulton Park' };

  // ------------------------------------------------------------------ petits outils
  function C() { return D.circuits[ic]; }
  function el(s) { return APX.$(s, APX.$('#entrainement')); }
  function tuiles() {
    if (D.tuiles) return D.tuiles; var l = [], k = {};
    D.circuits.forEach(function (c, i) { var f = c.famille || c.id; if (!k[f]) l.push(k[f] = { l: [] }); k[f].l.push(i); });
    l.forEach(function (t) { t.l.sort(function (a, b) { return (D.circuits[a].rang || 0) - (D.circuits[b].rang || 0); }); t.m = t.d = t.l.slice().sort(function (a, b) { return (D.circuits[b].id === 'nurburgring_24h') - (D.circuits[a].id === 'nurburgring_24h') || connu(D.circuits[b]).tours - connu(D.circuits[a]).tours || t.l.indexOf(a) - t.l.indexOf(b); })[0]; });
    return (D.tuiles = l);
  }
  function laTuile() { var T_ = tuiles(); for (var k = 0; k < T_.length; k++) if (T_[k].l.indexOf(ic) >= 0) return k; return 0; }
  function traces() { return D ? tuiles()[laTuile()].l : []; }
  function coul(n) { return n == null ? 'nr' : n >= 85 ? 'n1' : n >= 70 ? 'n2' : n >= 50 ? 'n3' : 'n4'; }
  function chrono(ms) { if (!ms) return '—'; var t = Math.round(ms), m = Math.floor(t / 60000), s = ((t - m * 60000) / 1000).toFixed(3); return m + ':' + (t - m * 60000 < 10000 ? '0' : '') + s.replace('.', ','); }
  function sec(x) { return x == null ? '—' : (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toFixed(2).replace('.', ',') + ' s'; }
  function pl(n, mot) { return n + ' ' + mot + (n > 1 ? 's' : ''); }
  function virages() { return C().virages || []; }
  function troncons() { return (D && C().troncons) || []; }
  function tronc(id) { return troncons().filter(function (t) { return t.id === id; })[0] || null; }
  function parNom(n) { return virages().filter(function (v) { return v.nom === n; })[0] || null; }
  function nomSujet(k) { return (SUJETS.filter(function (s) { return s[0] === k; })[0] || [0, k])[1]; }
  function medaille(n) { return n == null ? null : (PALIERS.filter(function (p) { return n >= p[1]; })[0] || [null])[0]; }
  // Sa meilleure note dans un virage. En attendant la mesure : la moyenne de ses derniers passages, qui ne peut que la sous-estimer (jamais une médaille de trop).
  function mieux(v) { return v.mieux != null ? v.mieux : v.note; }
  function med(m, titre) { return '<i class="med med-' + (m || 'vide') + (m ? ' gagnee' : '') + '"' + (titre ? ' title="' + T(titre) + '"' : '') + '></i>'; }
  function compte(c) { var o = { or: 0, argent: 0, bronze: 0, total: 0 }; (c.virages || []).forEach(function (v) { var m = medaille(mieux(v)); if (m) { o[m]++; o.total++; } }); return o; }
  // Les chronos d'un circuit sans note (roulé avant que Marco le connaisse) ne sont que dans les statistiques : sans elles, la page dirait « À découvrir ».
  function connu(c) { var k = chiffres[c.id] || {}; return { tours: Math.max(c.tours || 0, k.tours || 0), record: c.record_ms || k.record_ms || null, note: c.mieux != null ? c.mieux : k.meilleure_note != null ? k.meilleure_note : c.note }; }
  function sujetDemande() { return SUJETS.map(function (s) { return s[0]; }).filter(function (s) { return ch.sujets.indexOf(s) >= 0; }).join('+'); }
  function choix(plus) { return Object.assign({ circuit: C().id, genre: ch.genre, virage: ch.genre === 'virage' ? ch.virage : null, sujet: ch.genre === 'sujet' ? sujetDemande() : null, setup: ch.setup, ciel: ch.ciel, minutes: minutes_() }, ch.genre === 'troncon' ? { troncon: ch.troncon } : {}, plus || {}); }

  // ------------------------------------------------------------------ les duels
  function genres() { return GENRES.filter(function (g) { return g[0] === 'troncon' ? troncons().length : g[0] !== 'duel' || (duels && !troncons().length && !C().variante); }); }      // la grande boucle n'a pas de points, donc pas de duels
  function duelsDe(c) { return duels ? duels.duels.filter(function (d) { return d.circuit === c.id; }) : []; }
  function duelDe(c, palier) { return duelsDe(c).filter(function (d) { return d.palier === palier; })[0] || null; }
  function aDefier(c) { return duelsDe(c).filter(function (d) { return duels.a_proposer.indexOf(d.id) >= 0; })[0] || null; }      // celui que Python propose : le plus haut pas encore gagné
  function choisirDuel() { var l = duelsDe(C()), p = aDefier(C()); duel = p ? p.palier : l.length ? Math.max.apply(null, l.map(function (d) { return d.palier; })) : null; }      // tous gagnés : le plus haut, pour le refaire
  function prochainPalier(c) { return ECHELLE.slice().reverse().filter(function (n) { return !duelDe(c, n); })[0] || null; }          // la note qui ouvre le duel suivant
  function duree(d) { return 'environ ' + Math.max(1, Math.round(d.tours * d.tour_vise_s / 60)) + ' min'; }

  // ------------------------------------------------------------------ ce que Marco propose
  function pire() {                                      // où il perd le plus : la proposition de Marco, sinon l'écart à l'IA, sinon la note la plus basse
    var q = D.propose, ici = q && q.circuit === C().id && q.genre === 'virage' && parNom(q.virage); if (ici) return ici;
    return virages().filter(function (v) { return v.ecart_s > 0; }).sort(function (a, b) { return b.ecart_s - a.ecart_s; })[0] || virages().filter(function (v) { return v.note != null; }).sort(function (a, b) { return a.note - b.note; })[0] || null;
  }
  function proposition() {
    if (!neuf || !C().pret) return null;
    if (ch.genre === 'duel') { var du = duelDe(C(), duel); return du ? { dit: du.accroche || du.objectif } : { genre: 'libre', phrase: 'Il me faut un tour valide noté <b>' + prochainPalier(C()) + '</b> ici, et je te trouve un adversaire.', bouton: 'Rouler' }; }
    var q = D.propose, ici = q && q.circuit === C().id, p = pire();
    if (ici && q.genre === 'sujet') return { genre: 'sujet', sujets: String(q.sujet).split('+'), mot: String(q.sujet).split('+').map(nomSujet).join(' et '), raison: q.raison };
    if (p) return { genre: 'virage', virage: p.nom, mot: p.nom, raison: ici && q.raison ? q.raison : p.ecart_s > 0 ? 'Tu y perds ' + sec(p.ecart_s).replace('+', '') + ' sur l’IA.' : 'C’est ta note la plus basse ici : ' + p.note + '.' };
    if (vierge()) return { genre: 'decouverte', mot: 'la découverte', raison: 'Tu n’as jamais roulé ici : il t’annonce chaque virage.' };
    return { genre: 'libre', mot: 'un tour complet', raison: 'Je n’ai pas encore de note de toi ici.' };
  }
  function pris(p) { return p.genre === ch.genre && (p.genre !== 'virage' || p.virage === ch.virage) && (p.genre !== 'sujet' || p.sujets.slice().sort().join() === ch.sujets.slice().sort().join()); }

  // ------------------------------------------------------------------ les dessins
  function points(c) {                                   // le tracé de Python (TOUR_MODELE_IA.json, régulier, départ = ligne) ; sinon celui de js/traces.js
    if (c.pts) return c.pts;
    var p = c.plan && c.plan.length > 20 ? c.plan.map(function (q) { return [q[0] * 100, q[1] * 100]; }) : ((APX.TRACES || {})[c.id] || '').split(' ').filter(Boolean).map(function (q) { return q.split(',').map(Number); });
    return (c.pts = p);
  }
  function cadre(p, m) { var X = p.map(function (q) { return q[0]; }), Y = p.map(function (q) { return q[1]; }), x = Math.min.apply(null, X), y = Math.min.apply(null, Y); return [x - m, y - m, Math.max.apply(null, X) - x + 2 * m, Math.max.apply(null, Y) - y + 2 * m]; }
  function petit(c) {
    var p = points(c); if (p.length < 10) return '<svg viewBox="0 0 100 100"><text x="50" y="72">?</text></svg>';
    var s = p.map(function (q) { return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join(' '); return '<svg viewBox="' + cadre(p, 7).map(function (v) { return v.toFixed(1); }).join(' ') + '" aria-hidden="true"><polygon points="' + s + '"/></svg>';
  }
  function lieu(p, x) { var n = p.length, f = ((x % 1) + 1) % 1 * n, i = Math.floor(f) % n, a = p[i], b = p[(i + 1) % n], k = f - Math.floor(f); return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k]; }
  function chemin(p, ferme) {                            // courbe douce qui passe par tous les points
    var n = p.length, d = 'M' + p[0][0].toFixed(2) + ' ' + p[0][1].toFixed(2), g = function (i) { return ferme ? p[(i + n) % n] : p[Math.max(0, Math.min(n - 1, i))]; };
    for (var i = 0; i < (ferme ? n : n - 1); i++) { var a = g(i - 1), b = g(i), c = g(i + 1), e = g(i + 2); d += 'C' + [b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (e[0] - b[0]) / 6, c[1] - (e[1] - b[1]) / 6, c[0], c[1]].map(function (v) { return v.toFixed(2); }).join(' '); }
    return d + (ferme ? 'Z' : '');
  }
  function bande(p, a, b) { var l = [], n = Math.max(6, Math.round((b - a) * 260)); for (var k = 0; k <= n; k++) l.push(lieu(p, a + (b - a) * k / n)); return chemin(l); }      // le morceau de piste d'un tronçon
  function durees() { return (C().longueur_m || 0) > 10000 ? [30, 45, 60] : MINUTES; }           // grand circuit : huit minutes au tour, vingt minutes ne feraient que deux tours
  function minutes_() { return Math.max(ch.minutes, durees()[0]); }
  function court() { var m = C().longueur_m || 0; return m > 10000 ? 5000 / m : 1; }                // grand circuit : les mêmes mètres, pas la même part du tour
  function morceau(p, x) { var l = []; for (var k = -8; k <= 8; k++) l.push(lieu(p, x + k * 0.0028 * court())); return chemin(l); }
  var LARG = 47, HAUT = 26.5;                            // la place du grand tracé, en rem : elle donne la taille des pastilles
  function placer(p, V, u) {                             // chaque pastille prend la meilleure place libre autour de son virage : près, dehors, sans toucher la piste ni une autre, et sans que son fil traverse la piste
    var r = (V.length > 20 ? 1.1 : 1.5) * u, n = p.length, L = V.map(function (v) {
      var a = lieu(p, v.npos), e = lieu(p, v.npos - 0.014 * court()), f = lieu(p, v.npos + 0.014 * court()), dx = a[0] - (e[0] + f[0]) / 2, dy = a[1] - (e[1] + f[1]) / 2, g = Math.hypot(dx, dy) || 1, l = []; dx /= g; dy /= g;
      for (var d = 1.75; d <= 7; d += 0.5) for (var k = 0; k < 32; k++) {
        var cx = Math.cos(k * Math.PI / 16), cy = Math.sin(k * Math.PI / 16), x = a[0] + cx * d * r, y = a[1] + cy * d * r, coupe = 0, trop = false;
        for (var i = 0; i < n && !trop; i++) { if (Math.hypot(p[i][0] - x, p[i][1] - y) < 1.42 * r) trop = true; else { var ec = Math.abs(((i / n - v.npos + 1.5) % 1) - 0.5), t = (p[i][0] - a[0]) * cx + (p[i][1] - a[1]) * cy; if (ec > 0.02 && t > 0 && t < d * r && Math.abs((p[i][0] - a[0]) * cy - (p[i][1] - a[1]) * cx) < 0.5 * r) coupe = 1; } }
        if (!trop) l.push({ x: x, y: y, prix: d + 0.9 * (1 - cx * dx - cy * dy) + 3 * coupe });
      }
      l.sort(function (q, w) { return q.prix - w.prix; }); return { v: v, ax: a[0], ay: a[1], x: a[0] + dx * 2 * r, y: a[1] + dy * 2 * r, r: r, l: l };
    });
    var mis = []; L.slice().sort(function (q, w) { return ((w.l[0] || {}).prix || 99) - ((q.l[0] || {}).prix || 99); }).forEach(function (q) {      // les plus coincées d'abord
      var o = q.l.filter(function (c) { return mis.every(function (m) { return Math.hypot(m.x - c.x, m.y - c.y) >= 2.2 * r; }); })[0]; if (o) { q.x = o.x; q.y = o.y; } mis.push(q); });
    return L;
  }
  function grandTrace(c) {
    var p = points(c); if (p.length < 10) return '<div class="et-sans">Pas encore de tracé</div>';
    var b = cadre(p, 0), u = Math.max(b[2] / (LARG - 7), b[3] / (HAUT - 6.4)), V = virages().filter(function (v) { return v.npos != null; }), P = placer(p, V, u);      // u : combien d'unités du dessin font 1rem
    b = cadre(p.concat(P.map(function (a) { return [a.x - a.r, a.y - a.r]; }), P.map(function (a) { return [a.x + a.r, a.y + a.r]; })), 1.1 * u);                            // les pastilles entrent toujours dans le cadre
    var d = chemin(p, true), o = p[0], q = lieu(p, 0.006), g = Math.atan2(q[1] - o[1], q[0] - o[0]) * 180 / Math.PI;
    var h = '<svg class="et-grand" viewBox="' + b.map(function (v) { return v.toFixed(2); }).join(' ') + '" style="--u:' + u.toFixed(3) + 'px"><path class="bord" d="' + d + '"/><path class="piste" pathLength="1" d="' + d + '"/>';
    h += troncons().map(function (t) { return '<path class="tron" data-t="' + T(t.id) + '" d="' + bande(p, t.a, t.b) + '"/>'; }).join('');
    h += V.map(function (v) { return '<path class="coin ' + coul(v.note) + '" data-v="' + T(v.nom) + '" d="' + morceau(p, v.npos) + '"/>'; }).join('');
    h += '<g class="ligne-dep" transform="translate(' + o[0].toFixed(2) + ' ' + o[1].toFixed(2) + ') rotate(' + g.toFixed(1) + ') scale(' + u.toFixed(3) + ')"><path d="M0-1V1"/><path class="sens-dep" d="M1.1-.55 2 0 1.1.55"/></g>';
    if (!APX.mouvementReduit() && c.ia_ms) h += '<g class="ia"><circle r="' + (0.95 * u).toFixed(2) + '" class="halo"/><circle r="' + (0.45 * u).toFixed(2) + '"/><animateMotion dur="' + (c.ia_ms / 9000).toFixed(1) + 's" repeatCount="indefinite" path="' + d + '"/></g>';
    return h + P.map(function (a, i) {
      return '<g class="pin" data-v="' + T(a.v.nom) + '" style="--k:' + i + '"><line x1="' + a.ax.toFixed(2) + '" y1="' + a.ay.toFixed(2) + '" x2="' + a.x.toFixed(2) + '" y2="' + a.y.toFixed(2) + '"/><circle cx="' + a.x.toFixed(2) + '" cy="' + a.y.toFixed(2) + '" r="' + a.r.toFixed(2) + '"/><text x="' + a.x.toFixed(2) + '" y="' + (a.y + a.r / 3).toFixed(2) + '" font-size="' + (a.r * 1.4 / 1.5).toFixed(2) + '">' + T(a.v.n == null ? '' : a.v.n) + '</text></g>'; }).join('') + '</svg>';
  }

  // ------------------------------------------------------------------ la grille des circuits
  function points_med(c) { var k = connu(c), nb = (c.virages || []).length, m = compte(c); return '<span class="et-pts"' + (nb > 16 ? ' style="display:flex;align-items:center;font-size:1.2rem"' : '') + '>' + (nb > 16 ? ['or', 'argent', 'bronze'].filter(function (q) { return m[q]; }).map(function (q) { return '<i class="p-' + q + '"></i>' + m[q] + '&nbsp;'; }).join('') || '<i class="p-vide"></i>' + nb : (c.virages || []).map(function (v) { return '<i class="p-' + (medaille(mieux(v)) || 'vide') + '"></i>'; }).join('')) + '</span>' + (k.note != null || aDefier(c) ? '<span class="et-nv">' + (k.note != null ? '<em class="' + coul(k.note) + '">' + k.note + '</em>' : '') + (aDefier(c) ? '<i class="vs" title="Un duel t’attend">VS</i>' : '') + '</span>' : ''); }
  function tuile(t, i) {
    var c = D.circuits[t.l.indexOf(ic) >= 0 ? ic : t.m], k = connu(c), n = t.l.length > 1 ? c.famille_nom : c.nom; return '<button type="button" class="et-c' + (k.tours ? ' roule' : '') + (c.pret ? '' : ' gris') + (t.l.length > 1 ? ' multi' : '') + '" data-i="' + i + '" title="' + T(n) + '"><b>' + T(n) + '</b>' + (t.l.length < 2 ? '' : '<i class="et-nb">' + t.l.length + ' tracés</i><span class="et-ver n' + t.l.length + '" data-ligne="versions">' + t.l.map(function (q) { return '<span role="radio" aria-checked="' + (q === ic) + '" class="et-t1' + (q === ic ? ' choisi' : '') + '" data-c="' + q + '">' + T(D.circuits[q].tuile || D.circuits[q].version) + '</span>'; }).join('') + '</span>') + '<span class="et-mini">' + petit(c) + '</span><small>' + (!c.pret ? T(c.raison || 'Pas encore prêt') : k.record ? chrono(k.record) : k.tours ? pl(k.tours, 'tour') : 'À découvrir') + '</small><span class="et-bas">' + points_med(c) + '</span></button>';
  }
  function choisirTuile() {
    var ici = laTuile(); APX.$$('.et-c', APX.$('#entrainement')).forEach(function (b, i) { b.classList.toggle('choisi', i === ici); }); APX.$$('.et-t1', APX.$('#entrainement')).forEach(function (b) { b.classList.toggle('choisi', +b.dataset.c === ic); b.setAttribute('aria-checked', +b.dataset.c === ic); });
    var z = el('.et-grille'), b = el('.et-c.choisi'); if (!z || !b) return;
    if (b.offsetTop < z.scrollTop) z.scrollTop = b.offsetTop - 6; else if (b.offsetTop + b.offsetHeight > z.scrollTop + z.clientHeight) z.scrollTop = b.offsetTop + b.offsetHeight - z.clientHeight + 6;
  }

  // ------------------------------------------------------------------ le milieu : le circuit
  function heros(anime) {
    var c = C(), k = connu(c), z = el('.et-heros'); if (!z) return; survol = null;
    z.innerHTML = '<div class="et-nom"><div><b' + ((c.famille_nom || c.nom).length > 15 ? ' class="long"' : '') + '>' + T(c.famille_nom || c.nom) + '</b><span>' + [c.trace, c.longueur_m ? (c.longueur_m / 1000).toFixed(3).replace('.', ',') + ' km' : '', virages().length ? pl(virages().length, 'virage') + ' suivis' : ''].filter(Boolean).map(T).join(' · ') + '</span></div>' + (virages().some(function (v) { return v.note != null; }) ? '<p class="et-forme"><i class="n4"></i><i class="n3"></i><i class="n2"></i><i class="n1"></i>Tes 5 derniers passages</p>' : '') + '</div>' +
      '<div class="et-carte' + (anime ? ' arrive' : '') + '">' + grandTrace(c) + '</div>' +
      '<dl class="et-chiffres"><div><dt>Ton record</dt><dd>' + chrono(k.record) + '</dd></div><div><dt>L’IA</dt><dd class="ia-t">' + chrono(c.ia_ms) + '</dd></div><div><dt>Meilleure note</dt><dd class="' + coul(k.note) + '">' + (k.note == null ? '—' : k.note) + '</dd></div><div><dt>Tes tours</dt><dd>' + k.tours + '</dd></div></dl><div class="et-info"></div>';
    APX.$$('.pin, .coin', z).forEach(function (g) {
      g.addEventListener('mouseenter', function () { survol = g.dataset.v; info(); }); g.addEventListener('mouseleave', function () { survol = null; info(); });
      g.addEventListener('click', function () { if (!neuf || !C().pret) return; ch.genre = 'virage'; poser('virage', g.dataset.v); redessine('cibles'); });
    });
    info();
  }
  function info() {                                      // les pastilles, et la bande du bas : le virage regardé, sinon les médailles du circuit
    var z = el('.et-info'), v = parNom(survol) || (ch.genre === 'virage' ? parNom(ch.virage) : null), c = compte(C()); if (!z) return;
    APX.$$('.pin, .coin', el('.et-heros')).forEach(function (g) {
      var q = parNom(g.dataset.v), m = q && medaille(mieux(q)); ['or', 'argent', 'bronze'].forEach(function (x) { g.classList.toggle('m-' + x, m === x); });
      g.classList.toggle('ici', ch.genre === 'virage' && g.dataset.v === ch.virage); g.classList.toggle('vu', g.dataset.v === survol);
    });
    var tr = ch.genre === 'troncon' ? tronc(ch.troncon) : null; el('.et-heros').classList.toggle('un-virage', ch.genre === 'virage'); el('.et-heros').classList.toggle('un-troncon', !!tr);
    APX.$$('.tron', el('.et-heros')).forEach(function (g) { g.classList.toggle('ici', !!tr && g.dataset.t === tr.id); }); APX.$$('.pin, .coin', el('.et-heros')).forEach(function (g) { g.classList.toggle('loin', !!tr && tr.virages.indexOf(g.dataset.v) < 0); });
    if (v) {
      var n = mieux(v), m = medaille(n); function p(t, x) { return '<span class="ph"><small>' + t + '</small><b class="' + coul(x) + '">' + (x == null ? '—' : x) + '</b></span>'; }
      z.innerHTML = med(m) + '<div class="qui"><b>' + T(v.n) + '. ' + T(v.nom) + '</b><span>' + T(v.conseil || (v.vc_ia ? 'L’IA passe la corde à ' + v.vc_ia + ' km/h.' : '')) + '</span></div>' + (v.note == null ? '<span class="jamais">Pas encore noté</span>' : p('Entrée', v.entree) + p('Corde', v.corde) + p('Sortie', v.sortie));
    } else if (tr) z.innerHTML = med(medaille(tr.mieux)) + '<div class="qui"><b>' + T(tr.n) + '. ' + T(tr.nom) + '</b><span>' + T(tr.conseil) + ' ' + pl(tr.virages.length, 'virage') + (tr.virages.length > 2 ? ', de ' + T(tr.virages[0]) + ' à ' + T(tr.virages[tr.virages.length - 1]) : ' : ' + T(tr.virages.join(' et '))) + '.</span></div>' + (tr.note == null ? '<span class="jamais">Pas encore noté</span>' : '<span class="ph"><small>Ta note</small><b class="' + coul(tr.note) + '">' + tr.note + '</b></span>');
    else if (!virages().length) z.innerHTML = '<div class="qui"><span>' + (C().pret ? 'Marco commente ton tour.' : 'Marco n’a pas encore les repères de ce circuit.') + '</span></div>';
    else z.innerHTML = '<div class="qui"><b>' + (c.total ? pl(c.total, 'médaille') + ' sur ' + virages().length : virages().length + ' médailles à gagner') + '</b><span>Une par virage, sur ton meilleur passage.</span></div>' + PALIERS.map(function (q) { return '<span class="cm">' + med(q[0]) + '<b>' + (c.total ? c[q[0]] : q[1]) + '</b></span>'; }).join('');
  }

  // ------------------------------------------------------------------ sous le tracé : Marco, le ciel, la durée, le réglage
  function pil(ligne, cle, txt, on, dit) { return '<button type="button"' + (dit ? ' title="' + T(dit) + '"' : '') + ' class="et-p' + (on ? ' choisi' : '') + '" aria-pressed="' + !!on + '" data-l="' + ligne + '" data-cle="' + T(cle) + '">' + txt + '</button>'; }
  function setup() { return ((setups && setups.setups) || []).filter(function (s) { return s.id === (setups.impose || ch.setup || setups.choisi); })[0]; }
  function regles() {                                    // le duel a ses conditions à lui : on les montre, elles ne se règlent pas
    var d = duelDe(C(), duel), ciel = d && { CLEAR: ['soleil', 'Clair'], OVERCAST: ['nuages', 'Couvert'], RAIN: ['pluie', 'Pluie'] }[d.ciel]; if (!d) return '';
    return '<div class="et-regles">' + (ciel ? '<span><i class="ico ico-' + ciel[0] + '"></i>' + ciel[1] + '</span>' : '') + '<span>' + T(d.heure) + ' h</span><span>' + pl(d.tours, 'tour') + '</span><span>' + duree(d) + '</span></div>';
  }
  function conditions() {
    var z = el('.et-sous'), p = proposition(), s = avecSetup && setup(); if (!z) return;
    if (ch.genre === 'duel' && neuf && C().pret) s = null;
    z.innerHTML = (p && p.dit ? '<div class="t-propose et-marco dit"><img src="fonds/marco_0.png" alt=""><span>' + T(p.dit).replace(/ ([:!?])/g, '&nbsp;$1') + '</span></div>' : p && p.phrase ? '<button type="button" class="t-propose et-marco" data-ligne="propose"><img src="fonds/marco_0.png" alt=""><span>' + p.phrase + '</span><i>' + p.bouton + '</i></button>' : p ? '<button type="button" class="t-propose et-marco' + (pris(p) ? ' pris' : '') + '" data-ligne="propose"><img src="fonds/marco_0.png" alt=""><span>Marco te propose <b>' + T(p.mot) + '</b>. ' + T(p.raison || '').replace(/ ([:!?])/g, '&nbsp;$1') + '</span><i>' + (pris(p) ? 'Choisi' : 'Prendre') + '</i></button>' : '') +
      (!neuf || !C().pret ? '' : ch.genre === 'duel' ? regles() : '<div class="et-cond' + (s ? ' serre' : '') + '"><div class="et-l" data-ligne="ciel">' + CIELS.map(function (x) { return pil('ciel', x[0], '<span class="ico ico-' + x[2] + '"></span><span class="lb">' + x[1] + '</span>', ch.ciel === x[0], x[1]); }).join('') + '</div><div class="et-l" data-ligne="minutes">' + durees().map(function (m) { return pil('minutes', m, m + '<span class="lb">&nbsp;min</span>', minutes_() === m, m + ' minutes'); }).join('') + '</div>' +
        (s ? '<button type="button" class="et-setup" data-ligne="setup"><small>Réglage</small><b>' + (setups.impose ? '<i class="cadenas"></i>' : '') + T(s.nom) + '</b></button>' : '') + '</div>');
    clic('.et-p', z, function (b) { poser(b.dataset.l, b.dataset.cle); redessine(b.dataset.l); }); clic('.et-marco:not(.dit)', z, function () { proposer(); redessine('propose'); }); clic('.et-setup', z, ouvrirSetups);
  }

  // ------------------------------------------------------------------ à droite : ce qu'on travaille, et l'objectif
  function jauge(n) { return '<span class="et-j"><i class="' + coul(n) + '" style="--v:' + (n == null ? 0 : Math.max(0.04, Math.min(1, (n - 40) / 60))).toFixed(3) + '"></i><s style="left:50%"></s><s style="left:66.7%"></s><s style="left:83.3%"></s></span>'; }     // de 40 à 100, avec les trois paliers
  function panneau() {
    var z = el('.et-travail'); if (!z) return; var c = C(), garde = el('.et-liste') ? el('.et-liste').scrollTop : 0, h;
    if (!c.pret) h = '<div class="et-ferme"><b>' + T(c.raison || 'Pas encore prêt') + '</b><span>Marco n’a pas encore les repères de ce circuit. Choisis-en un autre.</span></div>';
    else if (!neuf) h = '<div class="et-liste" data-ligne="exos">' + exos.map(function (e, i) { return '<button type="button" class="et-exo' + (i === exo ? ' choisi' : '') + '" data-exo="' + i + '"><b>' + T(e.titre) + '</b><span>' + T(e.objectif) + '</span></button>'; }).join('') + '</div>';
    else {
      var G = genres(); h = '<div class="et-genres" data-ligne="genres" style="--n:' + G.length + '">' + G.map(function (g) { return pil('genres', g[0], g[1] + (g[0] === 'duel' && aDefier(c) ? '<s></s>' : ''), onglet() === g[0]); }).join('') + '<i style="--g:' + G.map(function (g) { return g[0]; }).indexOf(onglet()) + '"></i></div>';
      if (ch.genre === 'duel') {
        var L = duelsDe(c), gagnes = L.filter(function (d) { return d.gagne; }).length, suite = prochainPalier(c);
        h += '<p class="et-mot"><b>' + pl(gagnes, 'duel gagné').replace('duel gagnés', 'duels gagnés') + ' sur ' + ECHELLE.length + '.</b> Chaque palier ouvre un adversaire.</p><div class="et-liste duels" data-ligne="' + (L.length ? 'cibles' : '') + '">' + ECHELLE.map(function (n) {
          var d = duelDe(c, n), gain = ((progres || {}).prochains || {})[c.id];
          return '<button type="button" class="et-d' + (d ? d.gagne ? ' gagne' : ' ouvert' : ' ferme') + (d && n === duel ? ' choisi' : '') + (n === suite ? ' suite' : '') + '" data-p="' + n + '"><u>' + n + '</u><b>' + (d ? T(d.adversaire) : n === suite ? 'Fais ' + n + ' pour l’ouvrir' : 'Adversaire inconnu') + '</b><small>' +
            (d ? d.gagne ? 'Gagné' : d.essais ? pl(d.essais, 'essai') : 'À jouer' : n === suite && gain && gain.note === n ? '+' + gain.points + ' points' : '') + '</small><i class="' + (d ? d.gagne ? 'coupe' : 'vs' : 'cadenas') + '">' + (d && !d.gagne ? 'VS' : '') + '</i></button>'; }).join('') + '</div>';
      } else if (ch.genre === 'virage') h += '<div class="et-tete"><span>Virage</span><span>Ton mieux</span><span>Contre l’IA</span></div><div class="et-liste virages" data-ligne="cibles">' + virages().map(function (v) {
        var n = mieux(v); return '<button type="button" class="et-v' + (v.nom === ch.virage ? ' choisi' : '') + '" data-v="' + T(v.nom) + '">' + med(medaille(n)) + '<u>' + T(v.n) + '</u><b>' + T(v.nom) + '</b><em class="' + coul(n) + '">' + (n == null ? '—' : n) + '</em><s class="' + (v.ecart_s == null ? '' : v.ecart_s > 0.05 ? 'non' : 'oui') + '">' + sec(v.ecart_s) + '</s></button>'; }).join('') + '</div>';
      else if (ch.genre === 'troncon') h += '<p class="et-mot"><b>Un morceau à la fois.</b> Ailleurs, Marco se tait.</p><div class="et-liste virages troncons" data-ligne="cibles">' + troncons().map(function (t) {
        return '<button type="button" class="et-v et-t' + (t.id === ch.troncon ? ' choisi' : '') + '" data-t="' + T(t.id) + '">' + med(medaille(t.mieux)) + '<u>' + T(t.n) + '</u><b>' + T(t.nom) + '</b><em class="' + coul(t.mieux) + '">' + (t.mieux == null ? '—' : t.mieux) + '</em><s>' + ((t.b - t.a) * C().longueur_m / 1000).toFixed(1).replace('.', ',') + ' km</s></button>'; }).join('') + '</div>';
      else if (onglet() === 'libre') h += '<p class="et-mot">Un tour complet. <b>Comment veux-tu rouler ?</b></p><div class="et-liste sujets tours" data-ligne="cibles">' + lesTours().map(function (t) {
        var on = t[0] === ch.genre; return '<button type="button" role="radio" aria-checked="' + on + '" class="et-s' + (on ? ' choisi curseur' : '') + '" data-tour="' + t[0] + '"><svg class="et-ico" viewBox="0 0 24 24" aria-hidden="true">' + t[4] + '</svg><span class="tx"><b>' + t[1] + '</b><small>' + t[2] + '</small><q>' + t[3] + '</q></span><i class="coche"></i></button>'; }).join('') + '</div>';
      else if (ch.genre === 'lignes') {
        h += '<p class="et-mot"><b>Les lignes droites.</b> Dans les virages, Marco se tait.</p><div class="et-liste sujets tout">' + AIDES.map(function (a) { return '<div class="et-s aide"><svg class="et-ico" viewBox="0 0 24 24" aria-hidden="true">' + a[2] + '</svg><span class="tx"><b>' + a[0] + '</b><small>' + a[1] + '</small></span></div>'; }).join('') + '</div>';
      }
      else {
        var tout = ch.genre === 'libre', M = c.mieux_sujets || {};
        h += '<p class="et-mot">' + (tout ? 'Marco surveille tout, à chaque virage.' : multi ? '<b>' + ch.sujets.length + ' sur ' + MAXI + '.</b> Plus il y en a, moins il en dit sur chacun.' : 'Marco ne parle que de ça.') + '</p><div class="et-liste sujets' + (tout ? ' tout' : '') + '"' + (tout ? '' : ' data-ligne="cibles"') + '>' + SUJETS.map(function (s, i) {
          var on = tout || ch.sujets.indexOf(s[0]) >= 0, n = M[s[0]], att = n === undefined && c.tours > 0 && !c.mesure_finie;
          return '<button type="button" role="checkbox" aria-checked="' + on + '" class="et-s' + (on ? ' choisi' : '') + (i === curseur && !tout ? ' curseur' : '') + '" data-s="' + s[0] + '"><svg class="et-ico" viewBox="0 0 24 24" aria-hidden="true">' + s[3] + '</svg><span class="tx"><b>' + s[1] + '</b><small>' + s[2] + '</small></span><span class="mx">' + (att ? '<em class="nr att">…</em>' : '<em class="' + coul(n) + '">' + (n == null ? '—' : n) + '</em>') + jauge(n) + '</span>' + med(medaille(n)) + '<i class="coche"></i></button>'; }).join('') + '</div>';
      }
    }
    z.innerHTML = h; if (el('.et-liste')) el('.et-liste').scrollTop = garde;
    clic('.et-genres .et-p', z, function (b) { poser('genres', b.dataset.cle); redessine('genres'); });
    clic('.et-v', z, function (b) { if (b.dataset.t) poser('troncon', b.dataset.t); else poser('virage', b.dataset.v); redessine('cibles'); });
    clic('.et-s[data-s]', z, function (b) { curseur = SUJETS.findIndex(function (s) { return s[0] === b.dataset.s; }); if (ch.genre === 'libre') { ch.genre = 'sujet'; ch.sujets = [b.dataset.s]; APX.sons.tick(3); change(); } else basculer(b.dataset.s); redessine('cibles'); });
    clic('.et-s[data-tour]', z, function (b) { ch.genre = b.dataset.tour; APX.sons.tick(3); change(); redessine('cibles'); });
    clic('.et-d', z, function (b) { var n = +b.dataset.p; if (!duelDe(C(), n)) { APX.sons.erreur(); APX.notifier('Ce duel s’ouvre avec un tour valide noté ' + n + ' ici'); return; } duel = n; APX.sons.tick(3); change(); redessine('cibles'); });
    clic('.et-exo', z, function (b) { exo = +b.dataset.exo; APX.sons.tick(exo); panneau(); redessine('exos'); });
    var l = el('.et-liste'), v = el('.et-v.choisi'); if (v) { if (v.offsetTop < l.scrollTop) l.scrollTop = v.offsetTop - 4; else if (v.offsetTop + v.offsetHeight > l.scrollTop + l.clientHeight) l.scrollTop = v.offsetTop + v.offsetHeight - l.clientHeight + 4; }
  }
  var CASQUE = '<svg viewBox="0 0 100 84" aria-hidden="true"><path class="c1" d="M8 52C6 22 27 5 53 5c25 0 40 17 41 39 0 5-1 9-3 13H52l-5 17H21C12 70 9 62 8 52Z"/><path class="c2" d="M92 27H56c-7 0-11 5-11 12s4 12 11 12h37c1-8 1-16-1-24Z"/><path class="c3" d="M30 9C20 16 15 27 14 40" /></svg>';
  function but() {
    var z = el('.et-but'); if (!z) return; z.hidden = !neuf || !C().pret; if (z.hidden) return; var o = objectif; z.classList.toggle('affiche', ch.genre === 'duel');
    if (ch.genre === 'duel') {
      var d = duelDe(C(), duel), k = connu(C());
      z.innerHTML = d ? '<div class="camp toi"><small>Toi</small><b>' + (k.note == null ? '—' : k.note) + '</b><span>Ta meilleure note</span></div><div class="face"><i>VS</i></div><div class="camp lui">' + CASQUE + '<b>' + d.palier + '</b></div><div class="et-quoi"><h3>' + T(d.adversaire) + '</h3><p>' + (d.gagne ? 'Déjà battu. ' : '') + 'Finis devant en ' + pl(d.tours, 'tour') + '. Tu pars ' + (d.depart === 1 ? 'devant' : 'derrière') + '.</p><small class="dit">Palier <b>' + d.palier + '</b> · force de l’IA réglée à <b>' + Math.round(d.force * 100) + ' %</b></small></div>'
        : '<div class="camp toi"><small>Toi</small><b>' + (k.note == null ? '—' : k.note) + '</b><span>Ta meilleure note</span></div><div class="face"><i>VS</i></div><div class="camp lui inconnu">' + CASQUE + '<b>?</b></div><div class="et-quoi"><h3>Pas encore d’adversaire</h3><p>Un tour valide noté ' + prochainPalier(C()) + ' ouvre le premier duel.</p></div>';
      return;
    }
    if (!o) { z.innerHTML = '<div class="et-cible">' + med(null) + '</div><div class="et-quoi"><h3>Objectif</h3><p>…</p></div>'; return; }
    if (ch.genre === 'decouverte' || ch.genre === 'qualif') {
      var de = ch.genre === 'decouverte', k = o.mieux_avant || 0; z.innerHTML = '<div class="et-cible">' + med('or') + (de && o.vise ? '<b>' + T(o.vise) + '</b>' : '') + '</div><div class="et-quoi"><h3>Objectif</h3><p>' + T(o.objectif || '') + '</p>' + (de && o.vise ? '<div class="et-regle nue"><span class="r"><i style="--v:' + Math.min(1, k / o.vise).toFixed(3) + '"></i></span></div>' : '') +
        '<small class="dit">' + (de ? k && k >= o.vise ? 'Tu les connais déjà tous. On reprend du début ?' : (k ? 'Tu en connais <b>' + k + '</b>. ' : '') + 'Un virage est su après deux bons passages.' : 'À la ligne : ton chrono, l’écart, et les virages à revoir.') + '</small></div>'; return;
    }
    var m = o.mieux_avant, gagne = m != null && o.vise != null && m >= o.vise, nom = (PALIERS.filter(function (p) { return p[0] === o.palier; })[0] || [])[2];
    z.innerHTML = '<div class="et-cible">' + med(o.palier || 'bronze') + (o.vise != null ? '<b>' + T(o.vise) + '</b>' : '') + '</div><div class="et-quoi"><h3>Objectif' + (nom ? ' : ' + nom.toLowerCase() : '') + '</h3><p>' + T(o.objectif || '') + '</p>' +
      '<div class="et-regle"><span class="r"><i style="--v:' + (m == null ? 0 : Math.max(0.02, Math.min(1, (m - 40) / 60))).toFixed(3) + '"></i>' + PALIERS.map(function (p) { return '<span style="left:' + ((p[1] - 40) / 0.6).toFixed(1) + '%">' + med(m != null && m >= p[1] ? p[0] : null) + '<small>' + p[1] + '</small></span>'; }).join('') + '</span></div>' +
      '<small class="dit">' + (m == null ? 'Première fois : aucune note encore.' : gagne ? 'Déjà gagné avec <b>' + T(m) + '</b>. Refais-le.' : 'Ton mieux : <b>' + T(m) + '</b>. ' + (o.vise != null ? 'Il manque ' + pl(o.vise - m, 'point') + '.' : '')) + '</small></div>';
  }
  function clic(sel, z, f) { APX.$$(sel, z).forEach(function (b) { b.addEventListener('click', function () { f(b); }); }); }

  function dessiner() {
    var z = APX.$('#entrainement'); if (!z) return;
    if (!D) { z.innerHTML = '<div class="et-haut"><h2>ENTRAÎNE<em>MENT</em></h2></div><div class="et-corps"><div class="et-grille attend">' + new Array(19).join('<span class="et-c"></span>') + '</div><div class="et-milieu"><div class="et-heros"><div class="et-sans">Marco sort les plans des circuits…</div></div></div></div>'; return; }
    var TU = tuiles(), de = function (t, f) { return t.l.some(function (i) { return f(D.circuits[i]); }); }, n = TU.filter(function (t) { return de(t, function (c) { return c.pret; }); }).length, r = TU.filter(function (t) { return de(t, function (c) { return connu(c).tours; }); }).length, nt = D.circuits.filter(function (c) { return c.pret; }).length;
    var pc = progres && progres.pour_cent;
    z.innerHTML = '<div class="et-haut"><h2>ENTRAÎNE<em>MENT</em></h2><div class="et-compte">' + (pc == null ? '' : '<span class="et-cent" title="100 % : la note parfaite sur les 18 circuits, et l’or partout"><i><u style="--v:' + Math.max(0.012, Math.min(1, pc / 100)).toFixed(3) + '"></u></i><b>' + String(pc).replace('.', ',') + ' %</b> du jeu</span>') + '<span><b>' + n + '</b> circuit' + (n > 1 ? 's' : '') + ' prêt' + (n > 1 ? 's' : '') + (n < TU.length ? ' sur ' + TU.length : '') + '</span>' + (nt > n ? '<span><b>' + nt + '</b> tracés</span>' : '') + '<span><b>' + r + '</b> déjà roulé' + (r > 1 ? 's' : '') + '</span>' + (duels && duels.ouverts > duels.gagnes ? '<span><b>' + (duels.ouverts - duels.gagnes) + '</b> duel' + (duels.ouverts - duels.gagnes > 1 ? 's' : '') + ' à jouer</span>' : '') + '</div></div>' +
      '<div class="et-corps"><div class="et-grille" data-ligne="circuits_e">' + TU.map(tuile).join('') + '</div><div class="et-milieu"><div class="et-heros"></div><div class="et-sous"></div></div><div class="et-droite"><div class="et-travail"></div><div class="et-but"></div></div></div>';
    clic('.et-c', z, function (b) { circuit(tuiles()[+b.dataset.i].d); redessine('circuits_e'); });
    APX.$$('.et-t1', z).forEach(function (b) { b.addEventListener('click', function (e) { e.stopPropagation(); circuit(+b.dataset.c); redessine('versions'); }); });
    choisirTuile(); heros(true); conditions(); panneau(); but();
  }

  // ------------------------------------------------------------------ choisir
  function change() { rafraichirObjectif(); info(); conditions(); panneau(); }        // le travail a changé, pas le circuit
  function rafraichirObjectif() {
    clearTimeout(minuterie); if (!neuf || !D || !C().pret || ch.genre === 'duel') { numObj++; but(); return; } var k = ++numObj, q = choix(), c = C(); objectif = null;
    minuterie = setTimeout(function () {
      if (!objectif) but();
      APX.pont.demander('entrainement_objectif', q).then(function (r) { if (k !== numObj) return; objectif = r && r.objectif ? r : { objectif: 'Rouler propre' }; if (r && r.objectif) noter(c, q, r); but(); redessine(); });
    }, 120);
  }
  function noter(c, q, r) {                              // une réponse d'objectif porte aussi sa meilleure note : on la garde
    if (!('mieux_avant' in r)) return;
    if (q.genre === 'virage') { var v = (c.virages || []).filter(function (x) { return x.nom === q.virage; })[0]; if (v) v.mieux = r.mieux_avant; }
    else if (q.genre === 'troncon') { var t = (c.troncons || []).filter(function (x) { return x.id === q.troncon; })[0]; if (t) t.mieux = r.mieux_avant; }
    else if (q.genre === 'sujet' && q.sujet.indexOf('+') < 0) (c.mieux_sujets = c.mieux_sujets || {})[q.sujet] = r.mieux_avant;
  }
  function mesurer() {                                   // les médailles du circuit choisi : un appel après l'autre, jamais deux à la fois ; on s'arrête s'il change de circuit
    var c = C(), jeton = ++mesure; if (!neuf || !c.pret || !(c.tours > 0) || c.mesure_finie) return;
    var file = SUJETS.filter(function (s) { return (c.mieux_sujets || {})[s[0]] === undefined; }).map(function (s) { return { genre: 'sujet', sujet: s[0], virage: null }; })
      .concat((c.virages || []).filter(function (v) { return v.mieux === undefined && v.note != null; }).map(function (v) { return { genre: 'virage', virage: v.nom, sujet: null }; }));
    (function suivant() {
      if (jeton !== mesure || !APX.mode.estActif()) return; var q = file.shift();
      if (!q) { c.mesure_finie = true; if (C() === c) { info(); panneau(); redessine(); } var tk = tuiles().findIndex(function (t) { return D.circuits[t.d] === c; }), b = el('.et-c[data-i="' + tk + '"] .et-bas'); if (b) b.innerHTML = points_med(c); return; }
      APX.pont.demander('entrainement_objectif', choix(Object.assign({ circuit: c.id }, q))).then(function (r) { if (jeton !== mesure) return; if (r) noter(c, q, r); if (C() === c && q.genre === (ch.genre === 'virage' ? 'virage' : 'sujet')) { panneau(); redessine(); } if (C() === c && q.genre === 'virage') info(); suivant(); });
    })();
  }
  function chercherSetups() {
    setups = null; if (!avecSetup || !D || !C().pret) return; var id = C().id;
    APX.pont.demander('lister_setups', id).then(function (r) { if (!D || C().id !== id) return; setups = r && r.ok && r.setups && r.setups.length ? r : null; ch.setup = setups ? setups.impose || setups.choisi || null : null; if (setups) { conditions(); redessine(); } });
  }
  function circuit(i, force) {
    i = Math.max(0, Math.min(D.circuits.length - 1, i)); if (i === ic && !force) return; var kv = laTuile(), tu = tuiles()[(ic = i, laTuile())], autre = tu.d !== i; tu.d = i; if (!force) APX.sons.tick(i);
    var tv = tuiles()[kv]; if (tv !== tu) tv.d = tv.m;
    if (!force) [kv].concat(tu === tv ? [] : [laTuile()]).forEach(function (kt) { var bt = tuiles()[kt].l.length > 1 && el('.et-c[data-i="' + kt + '"]'), nf = document.createElement('div'); if (bt) { nf.innerHTML = tuile(tuiles()[kt], kt); ['.et-mini', 'small', '.et-bas'].forEach(function (s) { APX.$(s, bt).innerHTML = APX.$(s, nf).innerHTML; }); bt.classList.toggle('roule', nf.firstChild.classList.contains('roule')); } });
    ch.virage = (pire() || virages()[0] || {}).nom || null; if (ch.genre === 'virage' && !ch.virage || !genres().some(function (g) { return g[0] === onglet(); })) ch.genre = 'libre'; if (onglet() === 'libre') ch.genre = tourParDefaut(); ch.setup = null;
    var tn = troncons().filter(function (t) { return t.note != null; }).sort(function (a, b) { return a.note - b.note; })[0] || troncons()[0]; ch.troncon = tn ? tn.id : null;      // le plus faible d'abord, sinon le premier
    choisirDuel();
    if (force) dessiner(); else { choisirTuile(); heros(true); conditions(); panneau(); }
    rafraichirObjectif(); chercherSetups(); mesurer();
  }
  function poser(quoi, val) {
    if (quoi === 'genres') { if (val === 'virage' && !virages().length) { APX.sons.erreur(); APX.notifier('Pas encore de virages notés ici'); return; } ch.genre = val === 'libre' ? tourParDefaut() : val; } else if (quoi === 'minutes') ch.minutes = +val; else ch[quoi] = val;
    APX.sons.tick(3); if (quoi === 'ciel' || quoi === 'minutes') conditions(); else change();
  }
  function basculer(s) {                                 // allumer ou éteindre un sujet : de un à trois
    var i = ch.sujets.indexOf(s);
    if (!multi) { if (i >= 0) return; ch.sujets = [s]; }
    else if (i >= 0) { if (ch.sujets.length === 1) { APX.sons.erreur(); APX.notifier('Il faut au moins un sujet'); return; } ch.sujets.splice(i, 1); }
    else if (ch.sujets.length >= MAXI) { APX.sons.erreur(); APX.notifier('Trois sujets, pas plus : enlève-en un d’abord'); return; }
    else ch.sujets.push(s);
    APX.sons.tick(3); change();
  }
  function proposer() { var p = proposition(); if (!p || p.dit) return; ch.genre = p.genre; if (p.virage) ch.virage = p.virage; if (p.sujets) ch.sujets = p.sujets; APX.sons.select(); change(); }
  function ouvrirSetups() { if (!setups) return; APX.sons.select(); APX.reglages(setups, C().nom, function (id) { APX.pont.appeler('choisir_setup', C().id, id).then(function (r) { if (!r || r.ok === false) { APX.sons.erreur(); if (!r || !r.message) APX.notifier('Le réglage n’a pas pu être choisi'); return; } setups.choisi = id; ch.setup = id; conditions(); redessine('setup'); }); }); }

  function lancer() {
    if (!D || enCours) return; var c = C(); if (!c.pret) { APX.sons.erreur(); APX.notifier(c.nom + ' : ' + (c.raison || 'pas encore prêt')); return; }
    var du = ch.genre === 'duel' ? duelDe(c, duel) : null; if (ch.genre === 'duel' && !du) { APX.sons.erreur(); APX.notifier('Ce duel s’ouvre avec un tour valide noté ' + prochainPalier(c) + ' ici'); return; }
    APX.sons.select(); enCours = true; mesure++; redessine();
    (du ? APX.pont.appeler('preparer_duel', du.id) : neuf ? APX.pont.appeler('entrainement_lancer', choix()) : APX.pont.appeler('preparer_entrainement', exos[exo].numero)).then(function (r) {
      enCours = false; if (!APX.mode.estActif()) return;                                    // il est sorti de la page pendant la préparation : on ne lance pas le jeu dans son dos
      redessine();
      if (!r || r.ok === false) { APX.sons.erreur(); if (!r || !r.message) APX.notifier((r && r.texte) || (du ? 'Le duel n’a pas pu être préparé' : 'L’entraînement n’a pas pu être préparé'), 5000); return; }
      if (du) { partir(r.jeu_id || 'ac_evo_duel', du.titre); return; }
      if (r.texte) APX.notifier(r.texte, 5000);
      if (r.lance === true) return;                       // Python a déjà lancé le jeu lui-même
      partir(r.jeu_id || 'ac_evo_entrainement', 'Entraînement · ' + c.nom);
    });
  }

  APX.entrainement = {
    initialiser: function (o) { partir = o.partir; redessine = o.redessine; dessiner(); },
    remplir: function (stats) {
      progres = (stats || {}).points || null; var dd = (stats || {}).duels; duels = null; chiffres = {}; ((((stats || {}).notes || {}).circuits) || []).forEach(function (c) { chiffres[c.id] = c; });
      return Promise.all([APX.pont.existe('entrainement_liste'), APX.pont.existe('lister_setups'), APX.pont.existe('preparer_duel')]).then(function (e) { avecSetup = e[1]; if (e[2] && dd && dd.ok && dd.duels) duels = dd; if (!duels && ch.genre === 'duel') ch.genre = 'libre'; return e[0] ? APX.pont.appeler('entrainement_liste') : null; }).then(function (r) {
        var avant = D && C().id; neuf = !!(r && r.ok && r.circuits && r.circuits.length);
        D = neuf ? r : { circuits: Object.keys(SECOURS).map(function (id) { return { id: id, nom: SECOURS[id], trace: 'GP', pret: id === 'imola', raison: 'Pas encore prêt', virages: [] }; }) };
        exos = [{ numero: 0, titre: 'Tour libre', objectif: 'Rouler sans objectif, Marco commente' }].concat(APX.chapitres.commences((stats || {}).carnet).map(function (c) { return { numero: c.numero, titre: c.titre, objectif: c.objectif }; })); exo = 0;
        var k = D.circuits.findIndex(function (c) { return c.id === avant && c.pret; }); if (k < 0) k = Math.max(0, D.circuits.findIndex(function (c) { return c.pret; })); circuit(k, true); redessine();
        if (neuf) APX.pont.demander('entrainement_objectif', choix({ genre: 'sujet', virage: null, sujet: 'freinage+gaz' })).then(function (q) { multi = !!(q && q.ok !== false && q.objectif); if (!multi) ch.sujets = ch.sujets.slice(0, 1); panneau(); redessine(); });      // Python sait-il suivre plusieurs sujets ?
      });
    },
    // la page Analyse envoie ici, sur un circuit et un exercice précis
    viser: function (q) { var k = D && neuf ? D.circuits.findIndex(function (c) { return c.id === q.circuit && c.pret; }) : -1; if (k < 0) return false; circuit(k, true); ch.genre = q.genre; if (q.genre === 'virage') { if (!parNom(q.virage)) return false; ch.virage = q.virage; } if (q.genre === 'sujet') ch.sujets = [q.sujet]; change(); return true; },
    lignes: function () { var l = this.lignes_(); if (l[0] === 'circuits_e' && traces().length > 1) l.splice(1, 0, 'versions'); return l; },
    lignes_: function () { if (!D) return []; if (!C().pret) return ['circuits_e']; if (!neuf) return ['circuits_e', 'exos']; if (ch.genre === 'duel') return ['circuits_e'].concat(duelDe(C(), duel) ? [] : ['propose'], ['genres'], duelsDe(C()).length ? ['cibles'] : []); return ['circuits_e', 'propose', 'genres'].concat(ch.genre === 'lignes' ? [] : ['cibles'], ['ciel', 'minutes'], avecSetup && setup() ? ['setup'] : []); },
    boutons: function () { var ok = D && C().pret, vs = ok && ch.genre === 'duel'; if (vs && !duelDe(C(), duel)) ok = false; return [{ texte: enCours ? vs ? 'Marco prépare le duel…' : 'Marco prépare la séance…' : vs ? ok ? 'Défier' : 'Duel fermé' : ok ? 'Lancer l’entraînement' : D ? 'Pas encore prêt' : 'Un instant…', eteint: !ok || enCours, fn: lancer }]; },
    action: function (a, ligne) {
      if (!D) return false; var s = a === 'gauche' ? -1 : a === 'droite' ? 1 : 0, d = a === 'haut' ? -1 : a === 'bas' ? 1 : 0;
      function parmi(l, cle, quoi) { var i = l.indexOf(cle), k = Math.max(0, Math.min(l.length - 1, i + s)); if (k !== i) poser(quoi, l[k]); redessine(ligne); return true; }
      function cles(l) { return l.map(function (q) { return q[0]; }); }
      if (ligne === 'circuits_e') {
        var TU = tuiles(), k0 = laTuile(), va = function (k) { circuit(TU[Math.max(0, Math.min(TU.length - 1, k))].d); redessine('circuits_e'); return true; };
        if (s > 0 && (k0 % COL === COL - 1 || k0 === TU.length - 1) && this.lignes().length > 1) { redessine(neuf ? 'genres' : 'exos'); return true; }      // au bord droit de la grille, on passe au travail
        if (s) return va(k0 + s);
        if (d < 0 && k0 >= COL) return va(k0 - COL);
        if (d > 0 && Math.floor(k0 / COL) < Math.floor((TU.length - 1) / COL)) return va(k0 + COL);
        if (a === 'valider' && traces().length > 1) { redessine('versions'); return true; }      // d'abord le tracé
        if (a === 'valider') { redessine(!C().pret ? 'boutons' : neuf ? 'genres' : 'exos'); return true; }
      } else if (ligne === 'versions') {
        var tr_ = traces(), kv = tr_.indexOf(ic);
        if (s) { if (tr_[kv + s] != null) circuit(tr_[kv + s]); else if (s > 0) { redessine('genres'); return true; } redessine('versions'); return true; }
        if (d < 0) { redessine('circuits_e'); return true; }
        if (a === 'valider') { redessine(C().pret ? 'genres' : 'boutons'); return true; }
      } else if (ligne === 'genres') {
        if (s < 0 && onglet() === GENRES[0][0]) { redessine('circuits_e'); return true; }
        if (s) return parmi(cles(genres()), onglet(), 'genres');
        if (a === 'valider') { redessine(this.lignes().indexOf('cibles') >= 0 ? 'cibles' : 'boutons'); return true; }
      } else if (ligne === 'cibles') {
        if (s) { if (s < 0) redessine('circuits_e'); return true; }
        if (ch.genre === 'duel') {
          var o = ECHELLE.filter(function (n) { return duelDe(C(), n); }), w = o.indexOf(duel) + d; if (d && o[w] != null) { duel = o[w]; APX.sons.tick(3); change(); redessine('cibles'); return true; }
          if (a === 'valider') { redessine('boutons'); return true; }
        } else if (onglet() === 'libre') {
          var lo = cles(lesTours()), io = lo.indexOf(ch.genre); if (d && lo[io + d]) { ch.genre = lo[io + d]; APX.sons.tick(3); change(); redessine('cibles'); return true; }
          if (a === 'valider') { redessine('boutons'); return true; }
        } else if (ch.genre === 'troncon') {
          var lt = troncons().map(function (t) { return t.id; }), it = lt.indexOf(ch.troncon); if (d && lt[it + d] != null) { poser('troncon', lt[it + d]); redessine('cibles'); return true; }
          if (a === 'valider') { redessine('boutons'); return true; }
        } else if (ch.genre === 'virage') {
          var l = virages().map(function (v) { return v.nom; }), i = l.indexOf(ch.virage); if (d && l[i + d] != null) { poser('virage', l[i + d]); redessine('cibles'); return true; }
          if (a === 'valider') { redessine('boutons'); return true; }
        } else { if (d && SUJETS[curseur + d]) { curseur += d; APX.sons.tick(curseur); panneau(); redessine('cibles'); return true; } if (a === 'valider') { basculer(SUJETS[curseur][0]); redessine('cibles'); return true; } }
      } else if (ligne === 'ciel' && s) return parmi(cles(CIELS), ch.ciel, 'ciel');
      else if (ligne === 'minutes' && s) return parmi(durees(), minutes_(), 'minutes');
      else if (ligne === 'exos' && (d || s)) { var x = exo + (d || s); if (exos[x]) { exo = x; APX.sons.tick(exo); panneau(); redessine('exos'); return true; } if (s) return true; }
      else if (ligne === 'propose' && a === 'valider') { proposer(); redessine('boutons'); return true; }
      else if (ligne === 'setup' && a === 'valider') { ouvrirSetups(); return true; }
      if (a === 'valider' && ligne !== 'boutons' && ligne !== 'onglets') { redessine('boutons'); return true; }
      return false;
    }
  };
})();
