
(function () {
  'use strict';

  var api = null;          // l'objet qui possède les méthodes du contrat
  var faux = false;        // vrai si c'est le faux backend
  var avance = {};
  function prise(m, n) { var p = n < 2 && avance[m]; if (p) delete avance[m]; return p || null; }

  // APX.pont.pret est une Promise qui se termine quand un pont est choisi.
  var pret = new Promise(function (resoudre) {
    function brancherVrai() {
      if (api) return;
      api = window.pywebview.api;
      faux = false;
      console.info('[pont] pywebview détecté : on parle au vrai Python.');
      resoudre(api);
    }
    function brancherFaux() {
      if (api) return;
      api = {}; faux = true; APX.notifier('Cette page s’ouvre avec l’icône APXGP du bureau, pas dans un navigateur.', 60000);
      console.info('[pont] pas de pywebview : faux backend de démonstration branché.');
      resoudre(api);
    }

    if (APX.param('faux') === '1') { brancherFaux(); return; }
    if (window.pywebview && window.pywebview.api) { brancherVrai(); return; }
    // pywebview injecte son objet un peu après le chargement de la page
    window.addEventListener('pywebviewready', brancherVrai);
    // Ouverture dans un navigateur ordinaire (file://) : rien à attendre.
    // Servie par http (cas pywebview) : on laisse 1,5 s à pywebview.
    var delai = window.location.protocol === 'file:' ? 150 : 1500;
    setTimeout(function () {
      if (window.pywebview && window.pywebview.api) brancherVrai(); else brancherFaux();
    }, delai);
  });

  APX.pont = {
    pret: pret,
    estFaux: function () { return faux; },
    existe: function (methode) { return pret.then(function (a) { return !!a && typeof a[methode] === 'function'; }); },

    enAvance: function (methode) { avance[methode] = null; avance[methode] = APX.pont.demander(methode); },

    // Comme appeler(), mais un refus ne s'affiche pas (la page cache simplement ce qui manque)
    demander: function (methode) {
      var deja = prise(methode, arguments.length); if (deja) return deja;
      var args = Array.prototype.slice.call(arguments, 1);
      return pret.then(function (a) { return a && typeof a[methode] === 'function' ? a[methode].apply(a, args) : null; }).catch(function (e) { console.warn('[pont] ' + methode, e); return null; });
    },

    // Appelle une méthode du contrat et renvoie une Promise.
    // En cas d'erreur côté Python, on l'affiche et on renvoie `null`
    // au lieu de bloquer toute l'interface.
    appeler: function (methode) {
      var deja = prise(methode, arguments.length); if (deja) return deja;
      var args = Array.prototype.slice.call(arguments, 1);
      return pret.then(function (a) {
        if (!a || typeof a[methode] !== 'function') {
          console.error('[pont] méthode absente du backend : ' + methode);
          return null;
        }
        return Promise.resolve(a[methode].apply(a, args)).then(function (resultat) {
          // On affiche ce message proprement, au seul endroit prévu pour ça.
          if (resultat && typeof resultat === 'object' && resultat.ok === false && resultat.message) {
            APX.notifier(resultat.message, 4200);
          }
          return resultat;
        });
      }).catch(function (err) {
        console.error('[pont] erreur pendant ' + methode + ' :', err);
        APX.notifier('Erreur de communication avec le lanceur (' + methode + ')');
        return null;
      });
    }
  };
})();
