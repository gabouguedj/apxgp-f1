/* L'AVENTURE N'EST PAS DANS CETTE VERSION. Son bouton est gris (« bientôt »), et ce fichier garde les petits outils que les autres pages empruntaient à la sienne. */
(function () {
  'use strict';
  var ETATS = { complet: ['complet', '✓', 'Complet'], passe: ['passe', '!', 'À compléter'], en_cours: ['encours', '▶', 'En cours'] };
  function sorte(c) { return c.etat || (c.medaille && c.medaille !== 'aucune' ? 'complet' : 'en_cours'); }
  APX.trace = function (id, classe, plus) {
    var p = (APX.TRACES || {})[id], cadre = '-8 -8 116 116';
    if (!p) return '<svg class="trace sans-trace ' + (classe || '') + '" viewBox="-8 -8 116 116"><text x="50" y="74">?</text></svg>';
    if (/grande/.test(classe || '')) {
      var xy = p.split(' ').map(function (q) { return q.split(',').map(Number); }), X = xy.map(function (q) { return q[0]; }), Y = xy.map(function (q) { return q[1]; });
      var x0 = Math.min.apply(null, X), y0 = Math.min.apply(null, Y); cadre = [x0 - 6, y0 - 6, Math.max.apply(null, X) - x0 + 12, Math.max.apply(null, Y) - y0 + 12].join(' ');
    }
    return '<svg class="trace ' + (classe || '') + '" viewBox="' + cadre + '"><polygon class="bord" points="' + p + '"/><polygon class="piste" points="' + p + '"/>' + (plus || '') + '</svg>';
  };
  APX.chapitres = {
    commences: function () { return []; }, total: function () { return ''; }, manque: function () { return false; }, fait: function () { return '—'; },
    badge: function (c, court) { var e = ETATS[sorte(c)]; return e ? '<span class="etat etat-' + e[0] + '"><i>' + e[1] + '</i>' + (court ? '' : e[2]) + '</span>' : ''; }
  };
  APX.reglages = function () { APX.notifier('Le réglage de la voiture se choisit dans le jeu'); };
  var VIDE = { ok: true, carnet: true, total: 0, chapitres: [], etape: null, appel: null, bilan: null, rivaux: null, nouvelle: null, accroche: null };
  function rien() {}
  APX.saison = {
    initialiser: rien, remplir: function () { return Promise.resolve(VIDE); }, etat: function () { return VIDE; }, lignes: function () { return []; }, boutons: function () { return []; }, caseMedaille: function () { return null; },
    continuer: rien, retourner: rien, ouvrirAppel: rien, presenter: rien, action: function () { return false; }, voileOuvert: function () { return false; }, actionVoile: rien, fermerVoile: rien
  };
  document.addEventListener('click', function (e) { if (e.target.closest && e.target.closest('#aventure-grisee')) { if (APX.sons && APX.sons.erreur) APX.sons.erreur(); APX.notifier('L’aventure arrive plus tard. En attendant : entraînement, école et courses.', 4200); } });
})();
