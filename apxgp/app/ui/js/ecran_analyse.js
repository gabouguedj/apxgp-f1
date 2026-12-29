
window.APX = window.APX || {};
APX.pageAnalyse = (function () {
  'use strict';
  var T = APX.texte, redessine = function () {}, travailler = null;
  var X = null, etat = 'attend', S = {}, is = 0, it = 0, contre = 'ia', vue = 'tour', il = 0, lieu = 0, isi = 0, ih = 0, si = { rapports: true, drs: true }, jeton = 0, montre = null;
  var REFS = [['ia', 'L’IA', 'l’IA'], ['record', 'Ton meilleur tour', 'ton meilleur tour'], ['ideal', 'Ton tour idéal', 'ton tour idéal']];
  var LISSE = 4, PLANCHER = 2;                           // la couleur : moyenne sur 45 m ; en dessous de 2 ms par mètre au plus fort, la couleur reste pâle [C]

  // ------------------------------------------------------------------ petits outils
  function el(s) { return APX.$(s, APX.$('#analyse')); }
  function clic(s, f) { APX.$$(s, APX.$('#analyse')).forEach(function (b) { b.addEventListener('click', function () { if (APX.mode.estActif()) f(b); }); }); }
  function D() { return X && X.seances.length ? S[X.seances[is].id] || null : null; }
  function tour() { return D().tours[it]; }
  function ref() { return D().refs[contre]; }
  function nomRef() { return REFS.filter(function (r) { return r[0] === contre; })[0]; }
  function chrono(ms) { var t = Math.round(ms), m = Math.floor(t / 60000), s = ((t - m * 60000) / 1000).toFixed(3); return m + ':' + (t - m * 60000 < 10000 ? '0' : '') + s.replace('.', ','); }
  function lieuDit(m) { return m.genre === 'ligne' ? m.nom.replace(/^Ligne après Virage /, 'Après le virage ').replace(/^Ligne après /, 'Après ') : m.nom; }      // la flèche dit déjà que c'est une ligne droite
  function signe(c) { return c > 0 ? '+' : c < 0 ? '−' : ''; }
  function sec(centi) { return signe(centi) + (Math.abs(centi) / 100).toFixed(2).replace('.', ','); }               // des centièmes, pour que ce qui est écrit s'additionne juste
  function jour(le) { var p = le.split(' '), d = p[0].split('-'); return d[2] + '/' + d[1] + ' à ' + p[1].replace(':', ' h '); }
  function court(le) { var d = le.split(' ')[0].split('-'); return d[2] + '/' + d[1]; }
  function mod(k, n) { return ((k % n) + n) % n; }
  function possible(r, t) { return r === 'ia' || !!(D().refs[r] && (t || tour()).contre[r]); }

  // ------------------------------------------------------------------ les comptes
  // Les pertes écrites sont en centièmes ; on répartit l'arrondi pour que leur somme soit exactement l'écart écrit en gros.
  function arrondir(P) {
    var total = Math.round(P.reduce(function (a, b) { return a + b; }, 0) / 10), b = P.map(function (p) { return Math.floor(p / 10); }), r = total - b.reduce(function (a, c) { return a + c; }, 0);
    P.map(function (p, i) { return [p / 10 - Math.floor(p / 10), i]; }).sort(function (a, c) { return c[0] - a[0]; }).slice(0, Math.max(0, r)).forEach(function (q) { b[q[1]]++; }); return b;
  }
  function pertes(d, t, r) {                             // les endroits, avec la perte additionnée case par case
    var a = t.dt, b = d.refs[r].dt, J = t.contre[r], P = d.morceaux.map(function (m) { var s = 0; for (var k = m.a; k < m.b; k++) { var i = k % d.n; s += a[i] - b[i]; } return s; }), C = arrondir(P);
    return d.morceaux.map(function (m, j) { return { j: j, m: m, ms: P[j], c: C[j], juge: J[j] }; });
  }
  function ecart(L) { return L.reduce(function (s, q) { return s + q.c; }, 0); }
  function rythme(d, t, r) {                             // ms perdues par mètre autour de chaque case
    var n = d.n, a = t.dt, b = d.refs[r].dt, o = [], s = 0, k; for (k = -LISSE; k <= LISSE; k++) s += a[mod(k, n)] - b[mod(k, n)];
    for (k = 0; k < n; k++) { o.push(s / (2 * LISSE + 1) / d.pas_m); s += a[(k + LISSE + 1) % n] - b[(k + LISSE + 1) % n] - a[mod(k - LISSE, n)] + b[mod(k - LISSE, n)]; } return o;
  }
  function force(R) { var q = R.map(Math.abs).sort(function (a, b) { return a - b; }); return Math.max(PLANCHER, q[Math.floor(q.length * 0.92)]); }
  // Du blanc (pareil) au rouge (perdu) ou au vert (gagné) ; la ligne grossit aussi, pour qui voit mal ces deux couleurs
  function teinte(x) { var a = [220, 228, 245], b = x > 0 ? [255, 74, 66] : [46, 204, 118], t = Math.min(1, Math.abs(x)); return 'rgb(' + a.map(function (v, i) { return Math.round(v + (b[i] - v) * t); }).join(',') + ')'; }

  // ------------------------------------------------------------------ le circuit coloré
  function cadre(p, m) { var x = Math.min.apply(null, p.map(function (q) { return q[0]; })), y = Math.min.apply(null, p.map(function (q) { return q[1]; })); return [x - m, y - m, Math.max.apply(null, p.map(function (q) { return q[0]; })) - x + 2 * m, Math.max.apply(null, p.map(function (q) { return q[1]; })) - y + 2 * m]; }
  function trait(p) { return 'M' + p.map(function (q) { return q[0].toFixed(1) + ' ' + q[1].toFixed(1); }).join('L'); }
  function points(d) { return d.pts || (d.pts = d.x.map(function (x, i) { return [x, d.z[i]]; })); }
  function bouts(R, f, a, b, n) {                        // des bouts de même couleur, qui se recouvrent d'une case pour ne laisser aucun trou
    var o = [], pas = 3; for (var k = a; k < b; k += pas) { var x = Math.round(Math.max(-1, Math.min(1, R[mod(k + 1, n)] / f)) * 6) / 6, d = o[o.length - 1]; if (d && d.x === x) d.b = Math.min(b, k + pas); else o.push({ x: x, a: k, b: Math.min(b, k + pas) }); } return o;
  }
  function pastilles(d, L, u) {                          // chaque gros endroit a sa pastille : près de la piste, sans toucher ni la piste ni une autre
    var p = points(d), n = d.n, r = 2.05 * u, mis = [];
    return L.map(function (q) {
      var k = mod(q.juge.k && q.juge.k[0] != null ? q.juge.k[0] + mod(q.juge.k[1] - q.juge.k[0], n) / 2 : (q.m.a + q.m.b) / 2, n) | 0, a = p[k], best = null;
      for (var e = 1.7; e <= 6; e += 0.4) for (var i = 0; i < 24; i++) {
        var cx = Math.cos(i * Math.PI / 12), cy = Math.sin(i * Math.PI / 12), x = a[0] + cx * e * r, y = a[1] + cy * e * r, pres = 1e9, coupe = 0;
        for (var j = 0; j < n; j += 3) { pres = Math.min(pres, Math.hypot(p[j][0] - x, p[j][1] - y)); var t = (p[j][0] - a[0]) * cx + (p[j][1] - a[1]) * cy; if (Math.min(mod(j - k, n), mod(k - j, n)) > 14 && t > 0 && t < e * r && Math.abs((p[j][0] - a[0]) * cy - (p[j][1] - a[1]) * cx) < 0.5 * r) coupe = 1; }
        if (pres < 1.45 * r || mis.some(function (m) { return Math.hypot(m[0] - x, m[1] - y) < 2.25 * r; })) continue;
        var prix = e + 3 * coupe; if (!best || prix < best[2]) best = [x, y, prix];
      }
      best = best || [a[0] + 2 * r, a[1], 9]; mis.push(best); return { q: q, a: a, x: best[0], y: best[1], r: r };
    });
  }
  function grandTrace(d, L, R) {
    var p = points(d), b = cadre(p, 0), u = Math.max(b[2] / 47, b[3] / 29), n = d.n, f = force(R), P = pastilles(d, L.slice().sort(function (x, y) { return Math.abs(y.c) - Math.abs(x.c); }).filter(function (q) { return Math.abs(q.c) >= 5; }).slice(0, 6), u);
    b = cadre(p.concat(P.map(function (a) { return [a.x - a.r, a.y - a.r]; }), P.map(function (a) { return [a.x + a.r, a.y + a.r]; })), 1.3 * u);
    var tout = trait(p.concat([p[0]])), o = p[0], v = p[4], g = Math.atan2(v[1] - o[1], v[0] - o[0]) * 180 / Math.PI;
    return '<svg class="an-trace" viewBox="' + b.map(function (x) { return x.toFixed(1); }).join(' ') + '" style="--u:' + u.toFixed(3) + 'px" role="img" aria-label="Le circuit, coloré par le temps perdu ou gagné"><path class="bord" d="' + tout + '"/><path class="fil" d="' + tout + '"/>' +
      bouts(R, f, 0, n, n).map(function (q) { var l = []; for (var k = q.a; k <= q.b; k++) l.push(p[k % n]); return '<path class="c" d="' + trait(l) + '" stroke="' + teinte(q.x) + '" stroke-width="' + ((0.75 + 0.85 * Math.abs(q.x)) * u).toFixed(2) + '"/>'; }).join('') +
      '<g class="ligne-dep" transform="translate(' + o[0] + ' ' + o[1] + ') rotate(' + g.toFixed(1) + ') scale(' + u.toFixed(3) + ')"><path d="M0-1.3V1.3"/><path class="sens-dep" d="M1.3-.6 2.3 0 1.3.6"/></g>' +
      L.map(function (q) { var l = []; for (var k = q.m.a; k <= q.m.b; k++) l.push(p[k % n]); return '<path class="prise" data-j="' + q.j + '" d="' + trait(l) + '"/>'; }).join('') +
      P.map(function (a) { return '<g class="an-pin ' + (a.q.c > 0 ? 'perd' : 'gagne') + '" data-j="' + a.q.j + '"><line x1="' + a.a[0] + '" y1="' + a.a[1] + '" x2="' + a.x.toFixed(1) + '" y2="' + a.y.toFixed(1) + '"/><circle cx="' + a.x.toFixed(1) + '" cy="' + a.y.toFixed(1) + '" r="' + a.r.toFixed(1) + '"/><text x="' + a.x.toFixed(1) + '" y="' + (a.y + 0.5 * u).toFixed(1) + '" font-size="' + (1.45 * u).toFixed(1) + '">' + (a.q.c < 0 ? '−' : '') + (Math.abs(a.q.c) / 100).toFixed(1).replace('.', ',') + '</text></g>'; }).join('') + '</svg>';
  }

  // ------------------------------------------------------------------ l'en-tête : la séance, et contre qui
  function tete() {
    var q = X.seances[is], n = X.seances.length;
    return '<div class="an-haut"><h2>TON <em>ANALYSE</em></h2>' + (vue === 'revient' ? '<div class="an-compte"><b>' + n + '</b> séance' + (n > 1 ? 's' : '') + '<b>' + X.seances.reduce(function (s, x) { return s + x.tours; }, 0) + '</b> tours</div>' :
      '<div class="an-seance" data-ligne="a_seance"><button type="button" class="an-f" data-s="-1"' + (is ? '' : ' disabled') + ' aria-label="Séance d’avant">‹</button><span><b>' + T(q.nom) + (q.pluie ? ' · pluie' : '') + '</b><small>Séance du ' + jour(q.le) + '</small></span><button type="button" class="an-f" data-s="1"' + (is < n - 1 ? '' : ' disabled') + ' aria-label="Séance d’après">›</button></div>') + '</div>';
  }
  function pilules() {
    return '<div class="an-contre" data-ligne="a_contre"><span>Contre</span>' + REFS.map(function (r) { var ok = possible(r[0]); return '<button type="button" class="an-p r-' + r[0] + (r[0] === contre ? ' choisi' : '') + '" data-r="' + r[0] + '" aria-pressed="' + (r[0] === contre) + '"' + (ok ? '' : ' disabled title="' + (r[0] === 'record' ? 'Ce tour est déjà ton meilleur' : 'Il faut au moins deux bons tours') + '"') + '><i></i>' + (r[0] === 'record' && tour().record ? 'C’est ton meilleur' : r[1]) + '</button>'; }).join('') + '</div>';
  }

  // ------------------------------------------------------------------ vue 1 : le tour
  function listeTours(d) {
    var R = d.refs[contre].ms, best = Math.min.apply(null, d.tours.map(function (t) { return t.valide === false ? 9e9 : t.ms; }));
    return '<div class="an-tours" data-ligne="a_tours">' + d.tours.map(function (t, i) {
      var mot = t.record ? (d.vrai_record_ms && d.vrai_record_ms < t.ms - 60 ? 'Ton meilleur' : 'Record') : t.ms === best ? 'Le meilleur du jour' : t.valide === false ? 'Non valide' : !t.bon ? 'Tour lent' : '';
      return '<button type="button" class="an-t' + (i === it ? ' choisi' : '') + (t.record ? ' record' : '') + (t.valide === false || !t.bon ? ' nul' : '') + '" data-i="' + i + '"><u>' + t.n + '</u><b>' + chrono(t.ms) + '</b><small>' + mot + '</small><s>' + (Math.round((t.ms - R) / 10) ? sec(Math.round((t.ms - R) / 10)) : '=') + '</s></button>'; }).join('') + '</div>' + (d.vrai_record_ms && d.vrai_record_ms < d.refs.record.ms - 60 ? '<p class="an-note">Ton record ici est <b>' + chrono(d.vrai_record_ms) + '</b>. Il n’a pas de courbes : le jeu ne garde que la fin de la partie.</p>' : '');
  }
  function tri(L) { return L.slice().sort(function (a, b) { return b.c - a.c; }); }
  function gainSi(t) { var a = si.rapports && t.si.rapports, b = si.drs && t.si.drs; return a && b ? t.si.deux : a || b || 0; }
  function etSi(t) {
    var s = t.si, sans = s.rapports == null && s.drs == null, g = gainSi(t), N = [['rapports', 'Rapports montés au bon moment', s.rapports], ['drs', 'DRS ouvert là où il est permis', s.drs]];
    return '<div class="an-si"><h3>Et si…</h3>' + (sans ? '<p class="an-vide">Pas de ligne droite mesurable dans ce tour.</p>' : '<div class="an-choix" data-ligne="a_si">' + N.map(function (q, i) {
      var non = q[2] == null, zero = q[2] != null && q[2] < 0.005; return '<button type="button" role="checkbox" aria-checked="' + (!non && !zero && si[q[0]]) + '" class="an-q' + (si[q[0]] && !non && !zero ? ' oui' : '') + (non || zero ? ' muet' : '') + (i === isi ? ' curseur' : '') + '" data-q="' + q[0] + '"><i class="coche"></i><span>' + q[1] + '</span><b>' + (non ? '—' : zero ? 'déjà bon' : '−' + q[2].toFixed(2).replace('.', ',') + ' s') + '</b></button>'; }).join('') + '</div>' +
      '<div class="an-donne"><span>Ton tour ferait<small>calculé, pas encore roulé</small></span><b>' + chrono(t.ms - g * 1000) + '</b></div>') + '</div>';
  }
  function dessinerTour() {
    var d = D(), t = tour(), L = pertes(d, t, contre), e = ecart(L), R = rythme(d, t, contre), l = tri(L), maxi = Math.max.apply(null, L.map(function (q) { return Math.abs(q.c); }).concat([1])); il = Math.max(0, Math.min(l.length - 1, il)); montre = l[il].j;
    return tete() + '<div class="an-corps v-tour"><div class="an-gauche"><h3>Tes tours</h3>' + listeTours(d) + '</div>' +
      '<div class="an-milieu"><div class="an-heros">' + '<div class="an-dit"><b class="' + (e > 0 ? 'perd' : e < 0 ? 'gagne' : '') + '">' + sec(e) + ' s</b><span>' + (e > 0 ? 'de plus que' : e < 0 ? 'de mieux que' : 'comme') + ' ' + nomRef()[2] + (contre === 'ia' ? ' à 100 %' : '') + '<small>' + chrono(t.ms) + ' contre ' + chrono(ref().ms) + (contre === 'record' && ref().seance !== d.id ? ', le ' + court(ref().le) : '') + '</small></span></div>' +
      '<div class="an-carte">' + (d.x ? grandTrace(d, L, R) : '<div class="an-vide">Pas de tracé pour ce circuit.</div>') + '</div><div class="an-legende"><span>Tu gagnes</span><i></i><span>Pareil</span><i class="p"></i><span>Tu perds</span></div></div>' + pilules() + '</div>' +
      '<div class="an-droite"><h3>Où part le temps</h3><div class="an-lieux" data-ligne="a_lieux">' + l.map(function (q, i) {
        return '<button type="button" class="an-l' + (i === il ? ' choisi' : '') + (q.c > 0 ? ' perd' : q.c < 0 ? ' gagne' : '') + '" data-i="' + i + '" data-j="' + q.j + '"><u>' + (q.m.genre === 'ligne' ? '<svg viewBox="0 0 20 12" aria-label="ligne droite"><path d="M1 6h16M12 1.500 17 6l-5 4.500"/></svg>' : T(q.m.n == null ? '' : q.m.n)) + '</u><span>' + T(lieuDit(q.m)) + '</span><i><s style="--v:' + (Math.abs(q.c) / maxi).toFixed(3) + '"></s></i><b>' + sec(q.c) + '</b></button>'; }).join('') + '</div>' + etSi(t) + '</div></div>';
  }
  function eclairer() {                                  // l'endroit choisi dans la liste s'allume sur le circuit
    APX.$$('.prise', APX.$('#analyse')).forEach(function (g) { g.classList.toggle('vu', +g.dataset.j === montre); }); APX.$$('.an-pin', APX.$('#analyse')).forEach(function (g) { g.classList.toggle('vu', +g.dataset.j === montre); });
  }

  // ------------------------------------------------------------------ vue 2 : l'endroit
  var LARG = 1000, BANDES = [['v', 'Vitesse', 250, 'km/h'], ['f', 'Frein', 78, '%'], ['g', 'Gaz', 78, '%'], ['r', 'Rapport', 92, '']], TROU = 26;
  function courbes(d, t, q) {
    var m = q.m, n = d.n, av = m.genre === 'virage' ? 8 : 4, a = m.a - av, b = m.b + 6, N = b - a, Z = ref(), J = q.juge, x = function (k) { return (k - a) / (N - 1) * LARG; }, h = '', y0 = 6, zero = m.genre === 'virage' ? m.corde : m.a, vu = {}, permis = [], arrivee = null;
    function num(k) { return mod(k - a, n) + a; }        // le numéro d'une case, dans la fenêtre
    function dans(k) { return k >= a && k < b; }
    var k0 = J.k ? num(J.k[0]) : null, k1 = J.k ? k0 + mod(J.k[1] - J.k[0], n) : null, val = { v: null, f: 1, g: 1 };
    BANDES.forEach(function (B) {
      var c = B[0], H = B[2], U = t[c], V = Z[c], lo = 0, hi = 100, y, haut = y0;
      if (c === 'v') { var W = []; for (var k = a; k < b; k++) W.push(U[mod(k, n)], V[mod(k, n)]); lo = Math.floor((Math.min.apply(null, W) - 8) / 50) * 50; hi = Math.ceil((Math.max.apply(null, W) + 8) / 50) * 50; if (hi - lo < 100) lo = Math.max(0, hi - 100); }
      if (c === 'r') { var G = []; for (var k2 = a; k2 < b; k2++) G.push(+U[mod(k2, n)], +V[mod(k2, n)]); lo = Math.min.apply(null, G) - 0.5; hi = Math.max.apply(null, G) + 0.5; }
      y = function (v) { return haut + H - (v - lo) / (hi - lo) * H; }; vu[c] = { y: y, y0: y0, H: H };
      var grad = c === 'v' ? (function () { var l = []; for (var g = lo; g <= hi; g += hi - lo > 200 ? 100 : 50) l.push(g); return l; })() : c === 'r' ? (function () { var l = []; for (var g = Math.ceil(lo); g <= hi; g += hi - lo > 5 ? 2 : 1) l.push(g); return l; })() : [0, 100];
      h += '<rect class="fond" x="0" y="' + y0 + '" width="' + LARG + '" height="' + H + '"/>' + grad.map(function (g) { return '<line class="g" x1="0" x2="' + LARG + '" y1="' + y(g).toFixed(1) + '" y2="' + y(g).toFixed(1) + '"/>'; }).join('');
      function ligne(Y) { var l = []; for (var k = a; k < b; k++) { var v = +Y[mod(k, n)]; if (c === 'r' && l.length && v !== +Y[mod(k - 1, n)]) l.push([x(k), y(+Y[mod(k - 1, n)])]); l.push([x(k), y(v)]); } return l; }
      var A = ligne(U), E = ligne(V);
      if (c === 'v') {                                   // là où il est plus lent que la référence : un voile rouge entre les deux courbes
        for (var i = 0, i2; i < A.length; i = i2 + 1) { i2 = i; if (U[mod(a + i, n)] >= V[mod(a + i, n)] - 1) continue; while (i2 + 1 < A.length && U[mod(a + i2 + 1, n)] < V[mod(a + i2 + 1, n)] - 1) i2++; if (i2 > i) h += '<path class="moins" d="' + trait(A.slice(i, i2 + 1).concat(E.slice(i, i2 + 1).reverse())) + 'Z"/>'; }
        if (m.genre === 'ligne') d.drs.forEach(function (z) { var z0 = num(Math.round(z[0] * n)), z1 = z0 + Math.round((z[1] - z[0]) * n); [0, -n].forEach(function (o) { var u0 = Math.max(a, z0 + o), u1 = Math.min(b - 1, z1 + o); if (u1 - u0 > 3) { h += '<rect class="drs" x="' + x(u0).toFixed(1) + '" y="' + (haut + H - 6) + '" width="' + (x(u1) - x(u0)).toFixed(1) + '" height="6"/>'; permis.push([x(u1), haut + H - 6]); } }); });
      }
      if (c === 'f' || c === 'g') h += '<path class="aire" d="' + trait([[A[0][0], y(0)]].concat(A, [[A[A.length - 1][0], y(0)]])) + 'Z"/>';
      h += '<path class="ref" d="' + trait(E) + '"/><path class="toi" d="' + trait(A) + '"/>';
      h += '<g class="noms" data-c="' + c + '" data-y="' + y0 + '" data-h="' + H + '" data-g="' + grad.map(function (g) { return g + ':' + y(g).toFixed(1); }).join(' ') + '"></g>';
      y0 += H + TROU;
    });
    var bas = y0 - TROU;
    if (n > a + 3 && n < b - 3) { h += '<line class="corde" x1="' + x(n).toFixed(1) + '" x2="' + x(n).toFixed(1) + '" y1="0" y2="' + bas + '"/>'; arrivee = x(n); }      // la ligne d'arrivée : à droite c'est le début du tour, à gauche sa fin
    if (m.genre === 'virage') h += '<line class="corde" x1="' + x(m.corde).toFixed(1) + '" x2="' + x(m.corde).toFixed(1) + '" y1="0" y2="' + bas + '"/>';
    if (J.k) { var U1 = t.v[mod(Math.round((k0 + k1) / 2), n)], V1 = Z.v[mod(Math.round((k0 + k1) / 2), n)], cy = (vu.v.y(U1) + vu.v.y(V1)) / 2, rx = Math.max(38, (x(k1) - x(k0)) / 2 + 12), ry = Math.max(34, Math.abs(vu.v.y(U1) - vu.v.y(V1)) / 2 + 24); h += '<ellipse class="rond" cx="' + x((k0 + k1) / 2).toFixed(1) + '" cy="' + cy.toFixed(1) + '" rx="' + rx.toFixed(1) + '" ry="' + ry.toFixed(1) + '"/>'; }
    var etiq = [];                                       // les textes sont posés en HTML par-dessus le dessin, qui s'étire
    if (J.m) {
      var c = J.m[2], p = num(J.m[0]), s = num(J.m[1]), F = vu[c], u = t[c], w = Z[c];
      if (c === 'v' && dans(p) && dans(s)) { h += [[p, u, 'toi'], [s, w, 'ref']].map(function (z) { return '<circle class="pt ' + z[2] + '" cx="' + x(z[0]).toFixed(1) + '" cy="' + F.y(z[1][mod(z[0], n)]).toFixed(1) + '" r="6"/>'; }).join(''); etiq.push([x(p), F.y(u[mod(p, n)]), u[mod(p, n)] + ' km/h', 'toi', u[mod(p, n)] <= w[mod(s, n)] ? 'dessous' : 'dessus'], [x(s), F.y(w[mod(s, n)]), w[mod(s, n)] + ' km/h', 'ref', u[mod(p, n)] <= w[mod(s, n)] ? 'dessus' : 'dessous']); }
      else if ((c === 'f' || c === 'g') && p !== s) { var ym = F.y(50), p1 = Math.max(a, Math.min(b - 1, p)), s1 = Math.max(a, Math.min(b - 1, s)); h += '<line class="mes" x1="' + x(p1).toFixed(1) + '" x2="' + x(s1).toFixed(1) + '" y1="' + ym + '" y2="' + ym + '"/><line class="mes b" x1="' + x(p1).toFixed(1) + '" x2="' + x(p1).toFixed(1) + '" y1="' + (ym - 16) + '" y2="' + (ym + 16) + '"/><line class="mes b" x1="' + x(s1).toFixed(1) + '" x2="' + x(s1).toFixed(1) + '" y1="' + (ym - 16) + '" y2="' + (ym + 16) + '"/>'; if (/^(frein_tot|frein_tard|frein_long|leve_tot|gaz_tard)$/.test(J.c)) etiq.push([(x(p1) + x(s1)) / 2, ym, Math.round(Math.abs(s - p) * d.pas_m) + ' m', 'mes', 'dessus']); }
    }
    // les points sur la courbe des rapports : là où il a monté, rouge s'il a trop attendu (plus de 400 tours) [C]
    t.montees.forEach(function (z) { var k = num(z[0]); if (dans(k) && k >= m.a && k < m.b && m.genre === 'ligne') { var tard = z[2] - z[3] > 400; h += '<circle class="pt ' + (tard ? 'tard' : 'bon') + '" cx="' + x(k).toFixed(1) + '" cy="' + vu.r.y(z[1] + 0.5).toFixed(1) + '" r="5"/>'; } });
    var pas = N * d.pas_m > 700 ? 200 : N * d.pas_m > 260 ? 100 : 50, axe = []; for (var g = Math.ceil((a - zero) * d.pas_m / pas) * pas; g <= (b - 1 - zero) * d.pas_m; g += pas) axe.push([x(zero + g / d.pas_m), g === 0 ? (m.genre === 'virage' ? 'corde' : '0 m') : (g > 0 && m.genre === 'virage' ? '+' : g < 0 ? '−' : '') + Math.abs(g) + ' m', g === 0 && m.genre === 'virage']);
    h += axe.map(function (g) { return '<line class="g v" x1="' + g[0].toFixed(1) + '" x2="' + g[0].toFixed(1) + '" y1="' + bas + '" y2="' + (bas + 6) + '"/>'; }).join('');
    return { svg: '<svg class="an-courbes" viewBox="0 0 ' + LARG + ' ' + (bas + 6) + '" preserveAspectRatio="none" role="img" aria-label="Tes courbes et celles de ' + nomRef()[2] + '">' + h + '<line class="regard" x1="0" x2="0" y1="0" y2="' + bas + '"/></svg>', haut: bas + 6, bandes: vu, axe: axe, etiq: etiq, permis: permis, arrivee: arrivee, a: a, N: N, x: x, vu: vu };
  }
  function vueDuCiel(d, t, q, R) {                       // le morceau vu de dessus : la couleur du temps, et ses roues par rapport à l'IA quand on a sa position
    if (!d.x) return ''; var p = points(d), n = d.n, m = q.m, a = m.a - 6, b = m.b + 6, l = [], cote = t.c, GROS = 3, k, J = q.juge;
    function normale(i) { var u = p[mod(i - 1, n)], v = p[mod(i + 1, n)], g = Math.hypot(v[0] - u[0], v[1] - u[1]) || 1; return [(v[1] - u[1]) / g, -(v[0] - u[0]) / g]; }
    for (k = a; k <= b; k++) l.push(p[mod(k, n)]);
    var moi = null; if (cote && m.genre === 'virage') { moi = []; for (k = a; k <= b; k++) { var z = 0, c = 0; for (var j = -1; j <= 1; j++) { z += cote[mod(k + j, n)]; c++; } var o = Math.max(-60, Math.min(60, z / c)) / 10 * GROS, w = normale(k); moi.push([p[mod(k, n)][0] + w[0] * o, p[mod(k, n)][1] + w[1] * o]); } }
    var B = cadre(l.concat(moi || []), 0), L0 = 33, H0 = 19, u = Math.max(B[2] / (L0 - 4), B[3] / (H0 - 4)), f = force(R); B = [B[0] - (L0 * u - B[2]) / 2, B[1] - (H0 * u - B[3]) / 2, L0 * u, H0 * u];
    var h = '<path class="route" d="' + trait(l) + '" stroke-width="' + ((moi ? 4.6 : 2.6) * u).toFixed(2) + '"/>';
    if (moi) h += '<path class="ia" d="' + trait(l) + '" stroke-width="' + (0.32 * u).toFixed(2) + '"/>' + bouts(R, f, a, b, n).map(function (s) { return '<path class="c" d="' + trait(moi.slice(s.a - a, s.b - a + 1)) + '" stroke="' + teinte(s.x) + '" stroke-width="' + (0.62 * u).toFixed(2) + '"/>'; }).join('');
    else h += bouts(R, f, a, b, n).map(function (s) { return '<path class="c" d="' + trait(l.slice(s.a - a, s.b - a + 1)) + '" stroke="' + teinte(s.x) + '" stroke-width="' + ((0.8 + 0.7 * Math.abs(s.x)) * u).toFixed(2) + '"/>'; }).join('');
    if (J.k) { var i0 = mod(J.k[0] - a, n), i1 = i0 + mod(J.k[1] - J.k[0], n), M = (moi || l)[Math.max(0, Math.min(l.length - 1, Math.round((i0 + i1) / 2)))]; h += '<circle class="rond" cx="' + M[0].toFixed(1) + '" cy="' + M[1].toFixed(1) + '" r="' + (2.5 * u).toFixed(1) + '" stroke-width="' + (0.3 * u).toFixed(2) + '"/>'; }
    var i = Math.min(4, l.length - 3), g = Math.atan2(l[i + 2][1] - l[i][1], l[i + 2][0] - l[i][0]) * 180 / Math.PI, w0 = normale(a + i), ec = (moi ? 1.5 : 2.2) * u; h += '<path class="fleche" transform="translate(' + (l[i][0] + w0[0] * ec).toFixed(1) + ' ' + (l[i][1] + w0[1] * ec).toFixed(1) + ') rotate(' + g.toFixed(1) + ') scale(' + u.toFixed(3) + ')" d="M-1.6 0H1M.3-.7 1 0 .3 .7"/>';
    return '<div class="an-ciel"><svg viewBox="' + B.map(function (x) { return x.toFixed(1); }).join(' ') + '" role="img" aria-label="Vu de dessus">' + h + '</svg><p>' + (moi ? '<i class="k-couleur"></i>Toi<i class="k-ia"></i>L’IA<small>Écarts grossis 3 fois</small>' : 'Vu de dessus') + '</p></div>';
  }
  var dessin = null;
  function dessinerLieu() {
    var d = D(), t = tour(), L = pertes(d, t, contre), q = L[lieu], R = rythme(d, t, contre), m = q.m, J = q.juge, n = d.morceaux.length; dessin = courbes(d, t, q); var Z = nomRef();
    var s = J.si || [], plus = m.genre === 'ligne' && (s[0] > 0.015 || s[1] > 0.015) ? '<p class="an-gain">' + [s[0] > 0.015 ? 'Rapports au bon moment <b>−' + s[0].toFixed(2).replace('.', ',') + ' s</b>' : '', s[1] > 0.015 ? 'DRS ouvert <b>−' + s[1].toFixed(2).replace('.', ',') + ' s</b>' : ''].filter(Boolean).map(function (x) { return '<span>' + x + '</span>'; }).join('') + '</p>' : '';
    var pc = function (v) { return (100 * v / dessin.haut).toFixed(2) + '%'; }, px = function (v) { return (v / LARG * 100).toFixed(2) + '%'; };
    return tete() + '<div class="an-corps v-lieu"><div class="an-fiche"><div class="an-nav" data-ligne="a_lieu"><button type="button" class="an-f" data-l="-1" aria-label="Endroit d’avant">‹</button><span><b' + (m.nom.length > 22 ? ' class="long"' : '') + '>' + T(lieuDit(m)) + '</b><small>' + (m.genre === 'ligne' ? 'Ligne droite' : 'Virage ' + (m.n == null ? '' : T(m.n))) + ' · endroit ' + (lieu + 1) + ' sur ' + n + '</small></span><button type="button" class="an-f" data-l="1" aria-label="Endroit d’après">›</button></div>' +
      '<div class="an-dit seul"><b class="' + (q.c > 0 ? 'perd' : q.c < 0 ? 'gagne' : '') + '">' + sec(q.c) + ' s</b><span>' + (q.c < 0 ? 'de mieux que' : q.c > 0 ? 'de plus que' : 'comme') + ' ' + (contre === 'ideal' ? 'ton meilleur passage' : Z[2]) + '<small>Tour ' + t.n + ', ' + chrono(t.ms) + '</small></span></div>' +
      '<div class="t-propose an-phrase"><img src="fonds/marco_0.png" alt=""><span>' + T(J.d).replace(/ ([:%!?])/g, '&nbsp;$1').replace(/(\d) (m|s|km\/h|tours)\b/g, '$1&nbsp;$2').replace(/'/g, '’').replace(/&#39;/g, '’') + '</span></div>' + plus + vueDuCiel(d, t, q, R) + '</div>' +
      '<div class="an-graphe r-' + contre + '"><div class="an-cles"><span><i class="k-toi"></i>Toi</span><span><i class="k-ref"></i>' + (contre === 'ideal' ? 'Ton meilleur passage' : Z[1]) + '</span>' + (J.k ? '<span><i class="k-rond"></i>C’est ici que tu perds le plus</span>' : '') + (m.genre === 'ligne' && t.montees.length ? '<span><i class="k-tard"></i>Rapport monté trop tard</span>' : '') + '</div>' +
      '<div class="an-zone"><div class="an-dessin">' + dessin.svg + BANDES.map(function (B) { var F = dessin.bandes[B[0]]; return '<b class="an-nom" style="top:' + pc(F.y0) + '">' + B[1] + (B[3] ? '<small>' + B[3] + '</small>' : '') + '</b>'; }).join('') +
      APX.$$('.noms', new DOMParser().parseFromString(dessin.svg, 'text/html')).map(function (g) { return g.dataset.g.split(' ').map(function (z) { var w = z.split(':'); return '<em style="top:' + pc(+w[1]) + '">' + w[0] + '</em>'; }).join(''); }).join('') +
      dessin.axe.map(function (g) { return '<u style="left:' + px(g[0]) + '"' + (g[2] ? ' class="c"' : '') + '>' + g[1] + '</u>'; }).join('') + dessin.etiq.map(function (z) { return '<span class="an-e ' + z[3] + ' ' + z[4] + '" style="left:' + px(Math.max(35, Math.min(LARG - 35, z[0]))) + ';top:' + pc(z[1]) + '">' + z[2] + '</span>'; }).join('') + (dessin.arrivee == null ? '' : '<span class="an-arrivee" style="left:' + px(dessin.arrivee) + '">Arrivée</span>') + dessin.permis.map(function (z) { return '<span class="an-drs" style="left:' + px(z[0]) + ';top:' + pc(z[1]) + '">DRS permis</span>'; }).join('') + '<div class="an-bulle" hidden></div></div></div>' + pilules() + '</div></div>';
  }
  function regarder(ev) {                                // la souris sur les courbes : les valeurs au même endroit, pour lui et pour la référence
    var z = el('.an-dessin'), b = el('.an-bulle'); if (!z || !dessin) return; var r = z.getBoundingClientRect(), p = Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)), k = dessin.a + Math.round(p * (dessin.N - 1)), d = D(), t = tour(), Z = ref(), i = mod(k, d.n), s = 0;
    for (var q = d.morceaux[lieu].a; q < k; q++) s += t.dt[mod(q, d.n)] - Z.dt[mod(q, d.n)];
    var l = el('.regard'); l.setAttribute('x1', dessin.x(k)); l.setAttribute('x2', dessin.x(k)); l.style.opacity = 1; b.hidden = false; b.style.left = (100 * p) + '%'; b.classList.toggle('gauche', p > 0.6);
    b.innerHTML = '<table><tr><th></th><th>Toi</th><th>' + (contre === 'ia' ? 'IA' : contre === 'record' ? 'Meilleur' : 'Idéal') + '</th></tr>' + [['Vitesse', t.v[i], Z.v[i]], ['Frein', t.f[i] + ' %', Z.f[i] + ' %'], ['Gaz', t.g[i] + ' %', Z.g[i] + ' %'], ['Rapport', t.r[i], Z.r[i]]].map(function (w) { return '<tr><th>' + w[0] + '</th><td>' + w[1] + '</td><td>' + w[2] + '</td></tr>'; }).join('') + '</table><p>Perdu depuis le début : <b>' + sec(Math.round(s / 10)) + ' s</b></p>';
  }

  // ------------------------------------------------------------------ vue 3 : ce qui revient
  function sujets() {
    var l = (X.habitudes || []).map(function (h) { return { titre: h.dire, conseil: h.conseil, sujet: h.sujet, faute: h.faute, partie: h.partie, cout: h.cout_s, unite: h.unite, points: h.points, ou: h.ou, mot: h.unite === 's' ? 'Secondes perdues par tour, séance par séance' : 'Sur 100 virages, combien avec cette faute', freq: h.regle ? 'réglé, bravo' : h.unite === 's' ? 'à chaque ligne droite' : Math.round(100 * h.frequence) + ' virages sur 100' }; });
    if (X.seances.length) l.push({ titre: 'Ton écart avec l’IA', conseil: 'Ton meilleur tour de chaque séance contre celui de l’IA à 100 %.', unite: 's', ecart: true, points: X.seances.map(function (s) { return [s.le, s.nom, (s.meilleur_ms - s.ia_ms) / 1000]; }), mot: 'Secondes de plus que l’IA, sur ton meilleur tour', freq: 'séance après séance', ou: [] });
    return l;
  }
  function progres(h) {
    var P = h.points, n = P.length, W = 1000, H = 300, pc = h.unite !== 's', max = pc ? 100 : Math.max(1, Math.ceil(Math.max.apply(null, P.map(function (p) { return p[2]; })) * 1.15)), x = function (i) { return n < 2 ? W / 2 : 70 + i * (W - 140) / (n - 1); }, y = function (v) { return H - (pc ? 100 * v : v) / max * H; }, G = pc ? [0, 50, 100] : [0, max / 2, max];
    var h1 = G.map(function (g) { return '<line class="g" x1="0" x2="' + W + '" y1="' + (H - g / max * H) + '" y2="' + (H - g / max * H) + '"/>'; }).join('');
    for (var i = 1; i < n; i++) if (P[i][1] === P[i - 1][1]) h1 += '<line class="pro" x1="' + x(i - 1) + '" y1="' + y(P[i - 1][2]).toFixed(1) + '" x2="' + x(i) + '" y2="' + y(P[i][2]).toFixed(1) + '"/>';
    var dit = function (v) { return pc ? Math.round(100 * v) : v.toFixed(2).replace('.', ',') + ' s'; };
    return '<div class="an-pro"><svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none" role="img" aria-label="' + T(h.mot) + '">' + h1 + '</svg>' + G.map(function (g) { return '<em style="top:' + (100 - 100 * g / max) + '%">' + (pc ? g : g.toFixed(g % 1 ? 1 : 0).replace('.', ',')) + '</em>'; }).join('') +
      P.map(function (p, i) { return '<i class="pp" style="left:' + x(i) / 10 + '%;top:' + (100 * y(p[2]) / H).toFixed(2) + '%"></i><span class="pv" style="left:' + x(i) / 10 + '%;top:' + (100 * y(p[2]) / H).toFixed(2) + '%">' + dit(p[2]) + '</span><u style="left:' + x(i) / 10 + '%"><b>' + court(p[0]) + '</b>' + T(p[1]) + '</u>'; }).join('') + '</div>';
  }
  function tendance(h) {                                 // la dernière séance contre celle d'avant, sur le même circuit seulement
    var p = h.points, a, b, s = h.unite === 's' ? 0.1 : 0.05; for (var i = p.length - 1; i > 0 && !b; i--) { a = p[i]; b = p.slice(0, i).filter(function (q) { return q[1] === a[1]; }).pop(); }
    if (!b) return ['', 'Pas encore deux séances sur le même circuit pour comparer.'];
    var e = a[2] - b[2], ou = ' à ' + a[1] + (court(a[0]) === court(b[0]) ? ', entre tes deux séances du ' + court(a[0]) : ', du ' + court(b[0]) + ' au ' + court(a[0])) + '.'; if (a[1].indexOf('Red Bull') === 0) ou = ou.replace(' à ', ' au ');
    return e < -s ? ['mieux', 'Ça baisse' + ou + ' Continue.'] : e > s ? ['pire', 'Ça monte' + ou] : ['', 'Ça ne bouge pas' + ou];
  }
  function dessinerRevient() {
    var H = sujets(); ih = Math.max(0, Math.min(H.length - 1, ih)); var h = H[ih];
    return tete() + '<div class="an-corps v-revient"><div class="an-gauche large"><h3>Ce qui revient</h3><div class="an-hab" data-ligne="a_habitudes">' + H.map(function (q, i) { return '<button type="button" class="an-h' + (i === ih ? ' choisi' : '') + '" data-i="' + i + '"><span><b>' + T(q.titre) + '</b><small>' + T(q.freq) + '</small></span>' + (q.cout == null ? '' : '<em>' + q.cout.toFixed(1).replace('.', ',') + ' s</em>') + '</button>'; }).join('') + '</div><p class="an-note">Les secondes sont par tour. Elles ne s’additionnent pas : deux fautes tombent souvent au même endroit.</p></div>' +
      '<div class="an-graphe"><div class="an-dit"><b>' + (h.cout == null ? (h.points.length ? h.points[h.points.length - 1][2].toFixed(2).replace('.', ',') : '—') : h.cout.toFixed(1).replace('.', ',')) + ' s</b><span>' + T(h.titre) + '<small>' + (h.ecart ? 'à ta dernière séance' : 'par tour' + (h.faute === 'rapport_tard' ? '' : ', face à l’IA, ' + T(h.partie || ''))) + '</small></span></div><div class="t-propose an-phrase"><img src="fonds/marco_0.png" alt=""><span>' + T(h.conseil).replace(/(\d) (tours|mètres)/g, '$1&nbsp;$2').replace(/&#39;/g, '’') + '</span></div>' +
      '<p class="an-axe">' + T(h.mot) + '</p>' + progres(h) + '<p class="an-tend ' + tendance(h)[0] + '">' + T(tendance(h)[1]) + (h.ou && h.ou.length ? '<small>Surtout : ' + h.ou.map(function (o) { return T(o.replace(/ \((.*)\)$/, function (x, c) { return ' (' + ((X.seances.filter(function (s) { return s.circuit === c; })[0] || {}).nom || c) + ')'; })); }).join(', ') + '</small>' : '') + '</p></div></div>';
  }

  // ------------------------------------------------------------------ dessiner, charger
  function dessiner() {
    var z = APX.$('#analyse'); if (!z) return;
    if (etat !== 'ok' || !X || !X.seances.length) { z.innerHTML = '<div class="an-haut"><h2>TON <em>ANALYSE</em></h2></div><div class="an-corps"><div class="an-rien">' + (etat === 'attend' ? '<b>Marco sort tes courbes…</b>' : '<b>Pas encore de courbes</b><span>Roule deux ou trois tours, quitte la partie normalement, et reviens ici : tes tours seront là.</span>') + '</div></div>'; return; }
    if (vue !== 'revient' && !D()) { z.innerHTML = tete() + '<div class="an-corps"><div class="an-rien"><b>' + (S[X.seances[is].id] === null ? 'Cette séance ne s’ouvre pas' : 'Marco sort tes courbes…') + '</b></div></div>'; brancher(); return; }
    var garde = ['.an-tours', '.an-lieux'].map(function (s) { return el(s) ? el(s).scrollTop : 0; });
    z.innerHTML = vue === 'tour' ? dessinerTour() : vue === 'lieu' ? dessinerLieu() : dessinerRevient();
    ['.an-tours', '.an-lieux'].forEach(function (s, i) { var l = el(s), b = l && APX.$('.choisi', l); if (!l) return; l.scrollTop = garde[i]; if (b) { if (b.offsetTop < l.scrollTop) l.scrollTop = b.offsetTop - 5; else if (b.offsetTop + b.offsetHeight > l.scrollTop + l.clientHeight) l.scrollTop = b.offsetTop + b.offsetHeight - l.clientHeight + 5; } });
    brancher(); if (vue === 'tour') eclairer();
  }
  function brancher() {
    clic('.an-seance .an-f', function (b) { seance(is + +b.dataset.s); redessine('a_seance'); });
    clic('.an-p', function (b) { choisirContre(b.dataset.r); redessine('a_contre'); });
    clic('.an-t', function (b) { choisirTour(+b.dataset.i); redessine('a_tours'); });
    clic('.an-l', function (b) { il = +b.dataset.i; ouvrir(+b.dataset.j); });
    clic('.prise, .an-pin', function (g) { ouvrir(+g.dataset.j); });
    clic('.an-nav .an-f', function (b) { aller(+b.dataset.l); redessine('a_lieu'); });
    clic('.an-q', function (b) { isi = b.dataset.q === 'drs' ? 1 : 0; basculer(); redessine('a_si'); });
    clic('.an-h', function (b) { ih = +b.dataset.i; APX.sons.tick(ih); dessiner(); redessine('a_habitudes'); });
    APX.$$('.an-l, .prise, .an-pin', APX.$('#analyse')).forEach(function (g) { g.addEventListener('mouseenter', function () { montre = +g.dataset.j; eclairer(); }); });
    var z = el('.an-dessin'); if (z) { z.addEventListener('mousemove', regarder); z.addEventListener('mouseleave', function () { el('.an-bulle').hidden = true; el('.regard').style.opacity = 0; }); }
  }
  function verifier() { if (!possible(contre)) contre = possible('ideal') && contre === 'record' ? 'ideal' : 'ia'; }
  function seance(i, muet) {
    i = Math.max(0, Math.min(X.seances.length - 1, i)); if (i === is && !muet) return; is = i; il = 0; if (vue !== 'revient') vue = 'tour'; if (!muet) APX.sons.tick(i); var id = X.seances[i].id, j = ++jeton;
    function pret() { if (j !== jeton) return; var d = D(), b = null; if (d) { d.tours.forEach(function (t, k) { if (b === null || (d.tours[b].valide === false) > (t.valide === false) || ((d.tours[b].valide === false) === (t.valide === false) && t.ms < d.tours[b].ms)) b = k; }); it = b || 0; verifier(); } dessiner(); redessine(); }
    if (S[id]) { pret(); return; } dessiner();
    APX.pont.demander('analyse_seance', id).then(function (r) { S[id] = r && r.ok !== false && r.tours && r.tours.length ? r : null; pret(); });
  }
  function choisirTour(i) { i = Math.max(0, Math.min(D().tours.length - 1, i)); if (i === it) return; it = i; il = 0; verifier(); APX.sons.tick(i); dessiner(); }
  function choisirContre(r) { if (r === contre || !possible(r)) { if (r !== contre) { APX.sons.erreur(); APX.notifier(r === 'record' ? 'Ce tour est déjà ton meilleur : compare-le à l’IA' : 'Il faut au moins deux bons tours ici'); } return; } contre = r; il = 0; APX.sons.tick(REFS.map(function (q) { return q[0]; }).indexOf(r) * 3); dessiner(); }
  function basculer() { var q = isi ? 'drs' : 'rapports', v = tour().si[q]; if (v == null || v < 0.005) return; si[q] = !si[q]; APX.sons.tick(si[q] ? 5 : 1); dessiner(); }
  function ouvrir(j) { lieu = j; vue = 'lieu'; APX.sons.select(); dessiner(); redessine('a_lieu'); }
  function aller(s) { lieu = mod(lieu + s, D().morceaux.length); APX.sons.tick(lieu); dessiner(); }
  function revenir() { if (vue === 'lieu') { var j = lieu; vue = 'tour'; il = tri(pertes(D(), tour(), contre)).findIndex(function (q) { return q.j === j; }); } vue = 'tour'; APX.sons.back(); dessiner(); redessine('a_lieux'); }
  function habitudes() { vue = 'revient'; ih = 0; APX.sons.select(); dessiner(); redessine('a_habitudes'); }
  function sEntrainer(q) { APX.sons.select(); if (!travailler || !travailler(q)) APX.notifier('Choisis cet exercice dans l’onglet Entraînement'); }

  return {
    initialiser: function (o) { redessine = o.redessine; travailler = o.travailler || null; dessiner(); },
    remplir: function () {
      return APX.pont.existe('analyse_seances').then(function (ok) {
        var o = APX.$('#mode-onglets [data-onglet="analyse"]'); if (o) o.hidden = !ok; if (!ok) { etat = 'rien'; return null; }
        return APX.pont.demander('analyse_seances').then(function (r) { var neuf = r && r.ok && r.seances && r.seances.length; if (X && neuf && X.ecrit_le !== r.ecrit_le) S = {}; X = neuf ? r : { seances: [], habitudes: [] }; etat = neuf ? 'ok' : 'rien'; vue = 'tour'; contre = 'ia'; if (neuf) seance(X.seances.length - 1, true); else dessiner(); redessine(); });
      });
    },
    lignes: function () { if (etat !== 'ok' || !X.seances.length) return []; if (vue === 'revient') return ['a_habitudes']; if (!D()) return ['a_seance']; return vue === 'lieu' ? ['a_lieu', 'a_contre'] : ['a_seance', 'a_tours', 'a_lieux'].concat(tour().si.rapports == null && tour().si.drs == null ? [] : ['a_si'], ['a_contre']); },
    boutons: function () {
      if (etat !== 'ok' || !X.seances.length) return [{ texte: etat === 'attend' ? 'Un instant…' : 'Aller rouler', eteint: etat === 'attend', fn: function () { if (etat !== 'attend') APX.mode.allerOnglet('entrainements'); } }]; if (vue === 'revient') { var h = sujets()[ih], b = h.sujet && travailler ? [{ texte: 'Travailler ça', fn: function () { sEntrainer({ circuit: X.seances[is].circuit, genre: h.sujet === 'rapports' ? 'lignes' : 'sujet', sujet: h.sujet }); } }] : []; return b.concat([{ texte: 'Retour au tour', fn: revenir }]); }
      if (!D()) return [{ texte: 'Un instant…', eteint: true, fn: function () {} }]; if (vue === 'lieu') { var m = D().morceaux[lieu]; return (travailler ? [{ texte: m.genre === 'virage' ? 'Travailler ce virage' : 'Travailler les lignes', fn: function () { sEntrainer({ circuit: D().circuit, genre: m.genre === 'virage' ? 'virage' : 'lignes', virage: m.nom }); } }] : []).concat([{ texte: 'Retour au tour', fn: revenir }]); }
      return [{ texte: 'Voir où tu perds le plus', fn: function () { var l = tri(pertes(D(), tour(), contre)); il = 0; ouvrir(l[0].j); } }, { texte: 'Ce qui revient', fn: habitudes }];
    },
    action: function (a, ligne) {
      if (etat !== 'ok') return false; var s = a === 'gauche' ? -1 : a === 'droite' ? 1 : 0, v = a === 'haut' ? -1 : a === 'bas' ? 1 : 0;
      if (a === 'retour' && vue !== 'tour') { revenir(); return true; }
      if (ligne === 'a_seance') { if (s) { seance(is + s); return true; } if (a === 'valider') { redessine('a_tours'); return true; } }
      else if (ligne === 'a_contre') {
        if (s) { var l = REFS.map(function (r) { return r[0]; }).filter(function (r) { return possible(r); }), i = l.indexOf(contre) + s; if (l[i]) choisirContre(l[i]); redessine('a_contre'); return true; }
        if (a === 'valider') { redessine('boutons'); return true; }
      } else if (ligne === 'a_tours') {
        if (v && D().tours[it + v]) { choisirTour(it + v); redessine('a_tours'); return true; }
        if (v > 0) { redessine('boutons'); return true; }
        if (s > 0 || a === 'valider') { APX.sons.tick(4); redessine('a_lieux'); return true; } if (s) return true;
      } else if (ligne === 'a_lieux') {
        if (v < 0 && il === 0) { APX.sons.tick(0); redessine('a_seance'); return true; }
        if (v && il + v >= 0 && il + v < D().morceaux.length) { il += v; APX.sons.tick(il); dessiner(); redessine('a_lieux'); return true; }
        if (s < 0) { APX.sons.tick(4); redessine('a_tours'); return true; } if (s) return true;
        if (a === 'valider') { ouvrir(tri(pertes(D(), tour(), contre))[il].j); return true; }
      } else if (ligne === 'a_si') { if (v && isi + v >= 0 && isi + v < 2) { isi += v; APX.sons.tick(isi); dessiner(); redessine('a_si'); return true; } if (s < 0) { redessine('a_tours'); return true; } if (s) return true; if (a === 'valider') { basculer(); redessine('a_si'); return true; } }
      else if (ligne === 'a_lieu') { if (s) { aller(s); redessine('a_lieu'); return true; } if (a === 'valider') { redessine('boutons'); return true; } }
      else if (ligne === 'a_habitudes') { if (v && sujets()[ih + v]) { ih += v; APX.sons.tick(ih); dessiner(); redessine('a_habitudes'); return true; } if (a === 'valider' || s) { if (!s) redessine('boutons'); return true; } }
      return false;
    },
    // pour le juge : ce que la page écrit, sans l'écran
    comptes: { pertes: pertes, ecart: ecart, arrondir: arrondir }
  };
}());
