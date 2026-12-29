
(function () {
  'use strict';
  var T = APX.texte, D = null, manque = false, il = 0, partir = null, redessine = null, enCours = false, choisie = false;
  var SONS = { monte: ['Un bip', '<path d="M4 12h3l2-6 3 12 2-6h6"/>'], drs: ['Deux bips', '<path d="M2 12h2l1.500-5 2 10 1.500-5h2M13 12h2l1.500-5 2 10 1.500-5h2"/>'], frein: ['Bip grave', '<path d="M3 12c3-7 5-7 9 0s6 7 9 0"/>'], gaz: ['Deux petits bips', '<path d="M2 12h3l1.500-5 2 10 1.500-5h2M13 12h1.500l1.500-5 2 10 1.500-5H22"/>'], rien: ['Aucun bip', '<path d="M4 12h16"/>'] };
  var ICONES = {                                                                // un dessin par leçon, au trait
    drs: '<path d="M3 7h18M5 17h14"/><path d="M12 17V7"/><path d="M15.5 10.500 19 7l-3.500-3.500"/>', rapports: '<path d="M5 4v16M12 4v16M19 4v8M5 12h14"/>', batterie: '<rect x="2.500" y="7" width="16" height="10" rx="2"/><path d="M21.500 10.500v3M11.500 8.500 8 12.500h4L8.500 16"/>',
    freinage: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3.200"/><path d="M12 3v3.500M12 17.500V21M3 12h3.500M17.500 12H21"/>', gaz: '<path d="M8 3h8l1.500 14h-11z"/><path d="M9.500 7h5M9.200 10.500h5.600M4 21h16"/>', stands: '<path d="M4 21V5l8-2 8 2v16"/><path d="M4 11h16M9 21v-6h6v6"/>', depart: '<circle cx="5" cy="12" r="2.300"/><circle cx="12" cy="12" r="2.300"/><circle cx="19" cy="12" r="2.300"/><path d="M3 5h18M3 19h18"/>',
    arret: '<path d="M8 3h8l5 5v8l-5 5H8l-5-5V8z"/><path d="M9.500 8v8M14.500 8v8"/>', reglage: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2.200"/><circle cx="9" cy="17" r="2.200"/>' };

  var CLEF = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>';

  function el(s) { return APX.$(s, APX.$('#ecole')); }
  function L() { return D.lecons[il]; }
  function sec(x) { return String(x.toFixed(1)).replace('.', ','); }
  function svg(d, cl) { return '<svg class="' + (cl || 'et-ico') + '" viewBox="0 0 24 24" aria-hidden="true">' + d + '</svg>'; }
  function propre(t) { return T(t).replace(/ ([:!?;»])/g, '&nbsp;$1').replace(/« /g, '«&nbsp;').replace(/(\d) (?=(?:\d{3}|mètres?|secondes?|points?|min|%|sur)(?!\w))/g, '$1&nbsp;'); }

  // ------------------------------------------------------------------ le tracé : la piste, l'endroit de la leçon en rouge, les numéros de virage
  function lieu(p, x) { var n = p.length, f = ((x % 1) + 1) % 1 * n, i = Math.floor(f) % n, a = p[i], b = p[(i + 1) % n], k = f - Math.floor(f); return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k]; }
  function ligne(q, ferme) { return 'M' + q.map(function (a) { return a[0].toFixed(2) + ' ' + a[1].toFixed(2); }).join('L') + (ferme ? 'Z' : ''); }
  function morceau(p, z) { var l = [], n = Math.max(6, Math.ceil((z[1] - z[0]) * p.length)); for (var k = 0; k <= n; k++) l.push(lieu(p, z[0] + (z[1] - z[0]) * k / n)); return l; }
  function trace() {
    var p = (D.plan || []).map(function (q) { return [q[0] * 100, q[1] * 100]; }); if (p.length < 20) return '<div class="et-sans">Pas encore de tracé</div>';
    var X = p.map(function (q) { return q[0]; }), Y = p.map(function (q) { return q[1]; }), x0 = Math.min.apply(null, X), y0 = Math.min.apply(null, Y), w = Math.max.apply(null, X) - x0, h = Math.max.apply(null, Y) - y0, u = Math.max(w / 43, h / 19), cx = x0 + w / 2, cy = y0 + h / 2, m = 3.4 * u;
    var o = lieu(p, 0), q = lieu(p, 0.006), g = Math.atan2(q[1] - o[1], q[0] - o[0]) * 180 / Math.PI, out = '<svg class="et-grand" viewBox="' + [x0 - m, y0 - m, w + 2 * m, h + 2 * m].map(function (v) { return v.toFixed(2); }).join(' ') + '" style="--u:' + u.toFixed(3) + 'px" role="img" aria-label="L’endroit de la leçon sur le circuit"><path class="bord" d="' + ligne(p, true) + '"/><path class="piste" pathLength="1" d="' + ligne(p, true) + '"/>';
    out += L().zones.map(function (z) {                                          // l'endroit, avec une flèche au milieu pour le sens
      var s = morceau(p, z), c = (z[0] + z[1]) / 2, a = lieu(p, c - 0.004), b = lieu(p, c + 0.004), r = Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI, i = lieu(p, c);
      return '<path class="zone" pathLength="1" d="' + ligne(s) + '"/>' + ((z[1] - z[0]) > 0.045 ? '<path class="fleche" transform="translate(' + i[0].toFixed(2) + ' ' + i[1].toFixed(2) + ') rotate(' + r.toFixed(1) + ') scale(' + u.toFixed(3) + ')" d="M-.55-.75 .55 0-.55.75"/>' : ''); }).join('');
    out += '<g class="ligne-dep" transform="translate(' + o[0].toFixed(2) + ' ' + o[1].toFixed(2) + ') rotate(' + g.toFixed(1) + ') scale(' + u.toFixed(3) + ')"><path d="M0-1V1"/></g>';
    return out + D.virages.map(function (v) {                                    // les numéros, du côté extérieur du virage
      var a = lieu(p, v.npos), e = lieu(p, v.npos - 0.014), f = lieu(p, v.npos + 0.014), dx = a[0] - (e[0] + f[0]) / 2, dy = a[1] - (e[1] + f[1]) / 2, k = Math.hypot(dx, dy); if (k < 1e-6) { dx = a[0] - cx; dy = a[1] - cy; k = Math.hypot(dx, dy) || 1; } var x = a[0] + dx / k * 2.1 * u, y = a[1] + dy / k * 2.1 * u;
      return '<g class="pin"><circle cx="' + x.toFixed(2) + '" cy="' + y.toFixed(2) + '" r="' + (1.15 * u).toFixed(2) + '"/><text x="' + x.toFixed(2) + '" y="' + (y + 0.45 * u).toFixed(2) + '" font-size="' + (1.25 * u).toFixed(2) + '">' + T(v.n) + '</text></g>'; }).join('') + '</svg>';
  }

  // ------------------------------------------------------------------ les trois zones
  function points(n, gros) { var h = ''; for (var k = 0; k < 3; k++) h += '<i class="' + (k < n ? 'ok' : '') + '"></i>'; return '<span class="ec-suite' + (gros ? ' gros' : '') + '" role="img" aria-label="' + n + ' sur 3">' + h + '</span>'; }
  function liste() {
    el('.ec-liste').innerHTML = D.lecons.map(function (l, i) {
      return '<button type="button" class="ec-l' + (i === il ? ' choisi' : '') + (l.apprise ? ' apprise' : '') + (l.verrou ? ' fermee' : '') + '" data-i="' + i + '" aria-pressed="' + (i === il) + '"><u>' + l.n + '</u><span class="tx"><b>' + T(l.titre) + '</b><small>' + T(l.court) + '</small></span>' +
        '<span class="fin">' + (l.verrou ? '<em class="ec-clef">' + CLEF + 'Dès ' + l.verrou.note + '</em>' : l.apprise ? '<em class="ec-ok"><i></i>Apprise</em>' : l.essais ? points(l.serie) : l.n === D.suivante ? '<em class="ec-pro">Marco te propose</em>' : '<small>' + l.minutes + '&nbsp;min</small>') + '</span></button>'; }).join('');
    APX.$$('.ec-l', APX.$('#ecole')).forEach(function (b) { b.addEventListener('click', function () { choisir(+b.dataset.i); redessine('lecons'); }); });
  }
  function etapes(e) {
    return '<ol class="ec-etapes arrive">' + e.lignes.map(function (x, i) { return '<li style="--i:' + i + '"><b>' + propre(x[0]) + '</b><span>' + propre(x[1]) + '</span></li>'; }).join('') + '</ol>'; }
  function milieu() {
    var l = L(); if (l.etapes) { el('.et-heros').innerHTML = '<div class="et-nom"><div><b>' + T(l.etapes.titre) + '</b></div></div>' + etapes(l.etapes); el('.ec-marco').innerHTML = '<img src="fonds/marco_0.png" alt="Marco"><p>' + propre(l.avant) + '</p>'; return; }
     el('.et-heros').innerHTML = '<div class="et-nom"><div><b>' + T(D.circuit_nom) + '</b><span>En rouge, l’endroit de la leçon</span></div><p class="ec-min">' + l.minutes + '&nbsp;minutes de piste, environ</p></div><div class="et-carte arrive">' + trace() + '</div>';
    el('.ec-marco').innerHTML = '<img src="fonds/marco_0.png" alt="Marco"><p>' + propre(l.avant) + '</p>';
  }
  function droite() {
    var l = L(), s = SONS[l.bips[0] || 'rien'], c = l.chez_toi, n = l.apprise ? 3 : l.serie, reste = 3 - n;
    el('.et-droite').innerHTML =
      '<section class="ec-faire"><h3>' + svg(ICONES[l.cle] || ICONES.drs) + 'Ton exercice</h3><p>' + propre(l.faire) + '</p></section>' +
      '<section class="ec-preuve"><div class="haut">' + points(n, true) + '<b>' + (l.apprise ? 'Leçon apprise' : 'Trois de suite') + '</b></div><p>' + propre(l.preuve) + '</p><small>' + (l.verrou ? 'Elle s’ouvre quand ta note atteint ' + l.verrou.note + '. ' + (l.verrou.toi ? 'Tu es à ' + l.verrou.toi + '.' : '') : !l.essais ? 'Pas encore essayée.' : l.apprise ? l.reussis + ' réussites sur ' + l.essais + ' essais. Tu peux la refaire quand tu veux.' : 'Ta plus longue suite : ' + l.serie + '. ' + (l.derniere_faute ? 'Dernier essai : « ' + T(l.derniere_faute.split('. ')[0].replace(/\.$/, '')) + ' ».' : '')) + '</small>' +
        (l.derniers.length ? '<div class="ec-essais"><span>Tes derniers essais</span>' + l.derniers.map(function (o) { return '<i class="' + (o ? 'ok' : 'non') + '" title="' + (o ? 'Réussi' : 'Raté') + '"></i>'; }).join('') + '</div>' : '') + '</section>' +
      '<section class="ec-gestes"><div>' + svg(s[1]) + '<span><b>' + s[0] + '</b><small>' + propre(l.bips.length ? l.signal.replace(/^[^:]*: ?/, function (m) { return ''; }).replace(/^./, function (m) { return m.toUpperCase(); }) : 'Marco te parle après chaque essai') + '</small></span></div><div>' + svg('<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/><path d="M3.500 10h5.600M14.900 10h5.600M12 15v6"/>') + '<span><b>Sur ton volant</b><small>' + propre(l.bouton) + '</small></span></div></section>' +
      (c ? '<section class="ec-toi"><p>' + propre(c.mot) + '</p>' + (c.gain_s ? '<b>−' + sec(c.gain_s) + '&nbsp;s<small>à gagner par tour, environ</small></b>' : '') + '</section>' : '');
  }
  function dessiner() {
    var z = APX.$('#ecole'); if (!z) return;
    if (!D) { z.innerHTML = '<div class="et-haut"><h2>L’ÉCOLE <em>DE MARCO</em></h2></div><div class="ec-vide">' + (manque ? 'L’école n’est pas encore ouverte ici.' : 'Marco prépare le tableau…') + '</div>'; return; }
    z.innerHTML = '<div class="et-haut"><h2>L’ÉCOLE <em>DE MARCO</em></h2><div class="et-compte"><span><b>' + D.apprises + '</b> leçon' + (D.apprises > 1 ? 's' : '') + ' apprise' + (D.apprises > 1 ? 's' : '') + ' sur ' + D.lecons.length + '</span></div></div>' +
      '<div class="et-corps"><div class="ec-liste" data-ligne="lecons"></div><div class="et-milieu"><div class="et-heros"></div><div class="ec-marco"></div></div><div class="et-droite"></div></div>';
    liste(); milieu(); droite();
  }

  // ------------------------------------------------------------------ choisir, lancer
  function choisir(i) { i = Math.max(0, Math.min(D.lecons.length - 1, i)); if (i === il) return; il = i; choisie = true; APX.sons.tick(i * 2); liste(); milieu(); droite(); }
  function lancer() {
    if (!D || enCours || L().verrou) return; var l = L(); APX.sons.select(); enCours = true; redessine();
    APX.pont.appeler('entrainement_lancer', { circuit: D.circuit, genre: 'lecon', lecon: l.n }).then(function (r) {
      enCours = false; if (!APX.mode.estActif()) return; redessine();             // il est sorti de la page pendant la préparation : on ne lance pas le jeu dans son dos
      if (!r || r.ok === false) { APX.sons.erreur(); if (!r || !r.message) APX.notifier((r && r.texte) || 'La leçon n’a pas pu être préparée', 5000); return; }
      if (r.texte) APX.notifier(r.texte, 5000); if (r.lance === true) return;
      partir(r.jeu_id || 'ac_evo_entrainement', 'École · ' + l.titre);
    });
  }
  APX.ecole = {
    initialiser: function (o) { partir = o.partir; redessine = o.redessine; dessiner(); },
    remplir: function () {
      return APX.pont.existe('ecole_liste').then(function (e) { manque = !e; return e ? APX.pont.demander('ecole_liste') : null; }).then(function (r) {
        if (!(r && r.ok && r.lecons && r.lecons.length)) { manque = true; D = null; dessiner(); redessine(); return; }
        D = r; if (!choisie) il = Math.max(0, r.lecons.findIndex(function (l) { return l.n === r.suivante; })); il = Math.min(il, r.lecons.length - 1); dessiner(); redessine();
      });
    },
    lignes: function () { return D ? ['lecons'] : []; },
    boutons: function () { return [{ texte: !D ? manque ? 'Pas encore prête' : 'Un instant…' : enCours ? 'Marco prépare la leçon…' : L().verrou ? 'Fermée pour l’instant' : L().apprise ? 'Refaire la leçon ' + L().n : 'Commencer la leçon ' + L().n, eteint: !D || enCours || !!L().verrou, fn: lancer }]; },
    action: function (a, ligne) {                                                 // rend true si la touche a servi ici
      if (!D || ligne !== 'lecons') return false; var d = a === 'haut' ? -1 : a === 'bas' ? 1 : 0;
      if (d && D.lecons[il + d]) { choisir(il + d); redessine('lecons'); return true; }
      if (a === 'valider' || a === 'droite') { redessine('boutons'); return true; }
      return a === 'gauche';
    }
  };
})();
