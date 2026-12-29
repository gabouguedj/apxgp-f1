
(function () {
  'use strict';
  var D = null, partir = null, redessine = null, saison = null, enCours = false, ouvert = false, ici = 0, dessus = false, numero = 0;
  var MARQUES = { reussie: ['✓', 'Réussie'], ratee: ['✗', 'Ratée'], faite: ['✓', 'Faite'], en_cours: ['▶', 'Commencée'] };
  function T(s) { return APX.texte(String(s == null ? '' : s)).replace(/ ([:!?;»])/g, '&nbsp;$1').replace(/« /g, '«&nbsp;').replace(/(\d) (?=(?:min|s|tours?|points?)(?!\w))/g, '$1&nbsp;'); }
  function temps(m) { return m === 60 ? '1&nbsp;h' : m + '&nbsp;min'; }
  function el() { return APX.$('#programme'); }
  function etape(n) { return D.etapes.filter(function (e) { return e.n === n; })[0] || null; }
  function avant(e) {                                                          // où il en est contre ce but ; rien de mesuré : rien d'écrit
    if (e.genre === 'lecon' || e.genre === 'duel' || e.genre === 'aventure') return '';
    if (e.genre === 'qualif' || e.genre === 'decouverte') return '';
    if (e.mieux != null) return 'Fait : ' + e.mieux; return e.avant == null ? 'Première fois' : 'D’habitude : ' + e.avant; }
  function marque(e) { var m = MARQUES[e.etat]; return '<i class="pg-m ' + (m ? e.etat : '') + '"' + (m ? ' title="' + m[1] + '"' : '') + '>' + (m ? m[0] : e.n) + '</i>'; }
  function lieu(e) { return e.lieu ? T(e.lieu) + ' · ' : ''; }

  // ------------------------------------------------------------------ la courbe : une seule faute, un point par jour, la première et la dernière valeur écrites
  function dessin(c) {
    var p = c.points, W = 560, H = 150, g = 14, d = 92, h = 26, b = 30, V = p.map(function (q) { return q[1]; }), hi = Math.max.apply(null, V) * 1.12 || 1, t0 = Date.parse(p[0][0]), t1 = Date.parse(p[p.length - 1][0]);
    function x(q) { return g + (Date.parse(q[0]) - t0) / ((t1 - t0) || 1) * (W - g - d); } function y(q) { return H - b - q[1] / hi * (H - b - h); }
    function jour(j) { return j.slice(8, 10) + '/' + j.slice(5, 7); } function v(n) { return n.toFixed(1).replace('.', ','); }
    var f = p[p.length - 1];
    return '<svg class="pg-courbe" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + T(c.nom) + ', jour après jour"><path class="sol" d="M' + g + ' ' + (H - b) + 'H' + (W - d) + '"/><path class="trait" d="M' + p.map(function (q) { return x(q).toFixed(1) + ' ' + y(q).toFixed(1); }).join('L') + '"/>' +
      p.map(function (q) { return '<g><circle class="prise" cx="' + x(q).toFixed(1) + '" cy="' + y(q).toFixed(1) + '" r="14"/><circle class="point" cx="' + x(q).toFixed(1) + '" cy="' + y(q).toFixed(1) + '" r="5"/><title>' + jour(q[0]) + ' : ' + v(q[1]) + ' s par tour</title></g>'; }).join('') +
      '<text class="debut" x="' + g + '" y="' + (y(p[0]) - 13).toFixed(1) + '">' + v(p[0][1]) + ' s</text><text class="fin" x="' + (x(f) + 14).toFixed(1) + '" y="' + (y(f) + 7).toFixed(1) + '">' + v(f[1]) + ' s</text><text class="axe" x="' + g + '" y="' + (H - 8) + '">' + jour(p[0][0]) + '</text><text class="axe" text-anchor="end" x="' + (W - d) + '" y="' + (H - 8) + '">' + jour(f[0]) + '</text></svg>';
  }
  function semaine() {
    var c = D.courbe || {};
    if (!c.pret) return '<h3>Ta semaine</h3><p>' + (c.dans_j ? 'Ta courbe arrive dans ' + c.dans_j + ' jour' + (c.dans_j > 1 ? 's' : '') + '. Elle dira si ta plus grosse faute recule.' : 'Ta courbe arrive au bout d’une semaine de séances.') + '</p>';
    return '<h3>Ta semaine</h3><p class="fort">' + T(c.phrase) + '</p>' + dessin(c.courbes[0]) + c.courbes.slice(1).map(function (x) { return '<p class="autre">' + T(x.nom) + ' : ' + x.avant.toFixed(1).replace('.', ',') + ' s, puis ' + x.apres.toFixed(1).replace('.', ',') + '.</p>'; }).join('') + '<small>Secondes perdues sur l’IA, par tour. Moyenne de tes quatre dernières séances.</small>';
  }
  function bilan() {
    var d = D.dernier; if (!d || !d.faites) return '<h3>Comment ça marche</h3><p>Marco refait ce programme tout seul, avec ce que tu viens de rouler. Tu peux sauter une étape, ou rouler autre chose.</p>';
    return '<h3>Ton dernier programme</h3><p>' + (d.reussies ? d.reussies + ' étape' + (d.reussies > 1 ? 's' : '') + ' réussie' + (d.reussies > 1 ? 's' : '') + ' sur ' + d.faites + '.' : d.faites > 1 ? d.faites + ' étapes faites.' : 'Une étape faite.') + (d.ratees && d.ratees.length ? ' À reprendre : ' + T(d.ratees.join(', ')) + '.' : '') + '</p>';
  }

  // ------------------------------------------------------------------ dessin
  function dessiner() {
    var z = el(); if (!z) return; z.hidden = !D; if (!D) { z.innerHTML = ''; ouvert = false; return; }
    var e = etape(D.ici), autres = D.etapes.filter(function (x) { return !e || x.n !== e.n; }), prete = !!(D.courbe || {}).pret;
    z.dataset.ligne = 'programme';
    z.innerHTML = '<div class="pg-bande"><div class="pg-t"><h3>TON <em>PROGRAMME</em></h3><div class="pg-temps" role="group" aria-label="Le temps que tu as">' + D.temps.map(function (m) { return '<button type="button" class="pg-b pg-p' + (m === D.minutes ? ' choisi' : '') + '" data-a="temps" data-m="' + m + '" aria-pressed="' + (m === D.minutes) + '">' + temps(m) + '</button>'; }).join('') + '</div></div>' +
      (e ? '<div class="pg-ici"><small>Étape ' + e.n + ' sur ' + D.etapes.length + ' · ' + lieu(e) + 'environ ' + e.minutes + ' min' + (e.etat === 'en_cours' ? ' · <u>commencée</u>' : '') + '</small><b>' + T(e.titre) + '</b><p>' + T(e.raison) + '</p></div>' +
        '<div class="pg-but"><small>But</small><b>' + T(e.but) + '</b><span>' + T(avant(e)) + '</span></div><button type="button" class="pg-b pg-go" data-a="go">' + (enCours ? 'Marco prépare…' : e.etat === 'en_cours' ? 'Reprendre' : 'Commencer') + '</button>'
        : '<div class="pg-ici fini"><b>Programme fini</b><p>Le prochain se fait avec ce que tu viens de rouler.</p></div><div></div><div></div>') +
      '<div class="pg-suite">' + autres.slice(0, 3).map(function (x) { return '<span class="' + x.etat + '">' + marque(x) + '<b>' + T(x.titre) + '</b>' + (x.lieu ? '<small>' + T(x.lieu) + '</small>' : '') + '</span>'; }).join('') + '</div>' +
      '<button type="button" class="pg-b pg-voir" data-a="voir" aria-expanded="' + ouvert + '">' + (ouvert ? 'Fermer' : prete ? 'Ta semaine' : 'Tout voir') + '</button></div>' +
      (ouvert ? '<div class="pg-grand"><ol>' + D.etapes.map(function (x) { return '<li class="' + x.etat + (x.n === D.ici ? ' ici' : '') + '">' + marque(x) + '<div class="q"><b>' + T(x.titre) + '</b><small>' + lieu(x) + 'environ ' + x.minutes + ' min</small><p>' + T(x.raison) + '</p></div><div class="b"><small>But</small><b>' + T(x.but) + '</b><span>' + (x.etat === 'ratee' ? 'Pas encore. ' : x.etat === 'reussie' ? 'Réussi. ' : '') + T(avant(x)) + '</span></div><button type="button" class="pg-b pg-l" data-a="go" data-n="' + x.n + '">' + (MARQUES[x.etat] && x.etat !== 'en_cours' ? 'Refaire' : 'Lancer') + '</button></li>'; }).join('') + '</ol><div class="pg-cote"><section>' + semaine() + '</section><section>' + bilan() + '</section></div></div>' : '');
    APX.$$('.pg-b', z).forEach(function (b, i) {
      b.addEventListener('click', function (ev) { ev.stopPropagation(); ici = i; redessine('programme'); agir(b); });
      b.addEventListener('mouseenter', function () { if (dessus) { ici = i; focus(true); } });
    });
    focus(dessus);
  }
  function boutons() { return APX.$$('.pg-b', el()); }
  function rang(a) { return Math.max(0, boutons().findIndex(function (b) { return b.dataset.a === a; })); }
  function focus(oui) { if (!D || !el()) return; if (oui && !dessus) ici = rang('go'); dessus = oui; var l = boutons(); ici = Math.max(0, Math.min(ici, l.length - 1)); l.forEach(function (b, i) { b.classList.toggle('focus', oui && i === ici); }); if (!oui && ouvert) { ouvert = false; dessiner(); } }

  // ------------------------------------------------------------------ agir
  function agir(b) {
    if (!b || enCours) return; var a = b.dataset.a;
    if (a === 'voir') { ouvert = !ouvert; if (ouvert) APX.sons.select(); else APX.sons.back(); dessiner(); ici = rang('voir'); focus(true); }
    else if (a === 'temps') { if (+b.dataset.m !== D.minutes) { APX.sons.tick(3); charger(+b.dataset.m); } }
    else if (a === 'go') lancer(b.dataset.n ? +b.dataset.n : D.ici);
  }
  function lancer(n) {
    var e = etape(n); if (!e) return; APX.sons.select(); enCours = true; dessiner();
    APX.pont.appeler('programme_lancer', n).then(function (r) {
      enCours = false; if (!APX.mode.estActif()) return;                        // il est sorti de la page pendant la préparation : on ne lance pas le jeu dans son dos
      if (!r || r.ok === false) { APX.sons.erreur(); if (!r || !r.message) APX.notifier((r && r.texte) || 'L’étape n’a pas pu être préparée', 5000); charger(0); return; }
      e.etat = e.etat === 'a_faire' ? 'en_cours' : e.etat; ouvert = false; dessiner();
      if (r.page === 'histoire') { saison(); return; }
      partir(r.jeu_id, r.nom || 'Ton programme');
    });
  }
  function charger(m) {
    var k = ++numero;
    return APX.pont.existe('programme_etat').then(function (oui) { return oui ? APX.pont.demander('programme_etat', m || 0) : null; }).then(function (r) {
      if (k !== numero) return; D = r && r.ok && r.etapes && r.etapes.length ? r : null; dessiner(); if (dessus && m) { ici = boutons().findIndex(function (b) { return +b.dataset.m === m; }); focus(true); } redessine();
    });
  }
  APX.programme = {
    initialiser: function (o) { partir = o.partir; redessine = o.redessine; saison = o.saison; dessiner(); },
    remplir: function () { return charger(0); },
    pret: function () { return !!D; },
    lignes: function () { return D ? ['programme'] : []; },
    focus: focus,
    action: function (a, ligne) {                                               // rend true si la touche a servi ici
      if (!D) return false;
      if (a === 'retour' && ouvert) { ouvert = false; APX.sons.back(); dessiner(); ici = rang('voir'); focus(true); return true; }
      if (ligne !== 'programme') return false;
      var l = boutons(), s = a === 'gauche' ? -1 : a === 'droite' ? 1 : ouvert && a === 'haut' ? -1 : ouvert && a === 'bas' ? 1 : 0;
      if (s) { var k = Math.max(0, Math.min(l.length - 1, ici + s)); if (k !== ici) { ici = k; APX.sons.tick(k); focus(true); } return true; }
      if (a === 'valider') { agir(l[ici]); return true; }
      return false;
    }
  };
})();
