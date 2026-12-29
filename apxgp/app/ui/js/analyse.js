window.APX = window.APX || {};
APX.analyse = (function () {
  'use strict';
  function s(n, d) { return n == null ? '—' : n.toFixed(d == null ? 1 : d).replace('.', ',') + ' s'; }
  function chrono(x) { var m = Math.floor(x / 60), r = (x - m * 60).toFixed(3); return m + ':' + (r < 10 ? '0' : '') + r.replace('.', ','); }
  function dessiner(a) {
    var z = document.querySelector('#mode-points'); if (!z || !a || !a.pertes || !a.pertes.length) return false;
    var T = APX.texte, h = z.parentNode.querySelector('h3'), maxi = a.pertes[0].perdu_s || 1, m = (a.rapports || []).filter(function (r) { return r.ideal && r.fois > 2; });
    if (h) h.textContent = 'Ta dernière séance';
    var tard = m.length ? Math.round(m.reduce(function (t, r) { return t + r.regime; }, 0) / m.length / 100) * 100 : 0, bon = m.length ? Math.round(m.reduce(function (t, r) { return t + r.ideal; }, 0) / m.length / 100) * 100 : 0;
    function gain(t, p, v) { return '<div class="bn-r"><span><b>' + t + '</b><small>' + p + '</small></span><b class="g">−' + s(v) + '</b></div>'; }
    var gains = [];                                        // ce qui se prend dans les lignes droites, sans toucher aux virages
    if (a.rapports_gagnable_s >= 0.1 && tard > bon) gains.push(gain('Monte plus tôt', bon.toLocaleString('fr-FR') + ' tours, pas ' + tard.toLocaleString('fr-FR'), a.rapports_gagnable_s));
    if (a.drs_gagnable_s >= 0.1) gains.push(gain('Ouvre le DRS', 'jamais ouvert', a.drs_gagnable_s));
    z.innerHTML = '<div class="bn-tete"><b>' + T(a.circuit_nom || a.circuit) + '</b><span>' + chrono(a.meilleur_s) + '</span></div><p class="bn-dit">Ce que tu perds sur l’IA, ligne droite d’après comprise.</p>' +
      a.pertes.slice(0, 3).map(function (p) { return '<div class="bn-l"><span class="v">' + T(p.virage) + '<small>' + T(p.ou) + '</small></span><span class="b"><i style="width:' + Math.max(6, Math.round(100 * p.perdu_s / maxi)) + '%"></i></span><b>' + s(p.perdu_s) + '</b></div>'; }).join('') +
(gains.length ? '<div class="bn-g">' + gains.join('') + '</div>' : '') +
      ((a.habitudes || []).length ? '<h4>Ce qui revient</h4>' + a.habitudes.filter(function (x) { return x.faute !== 'rapport_tard' && !x.regle; }).slice(0, 1).map(function (x) { return '<div class="bn-h"><span><b>' + T(x.dire) + '</b><small>' + T(x.conseil) + '</small></span><em>' + Math.round(100 * x.frequence) + ' %</em></div>'; }).join('') : '');
    return true;
  }
  return { dessiner: dessiner };
}());
