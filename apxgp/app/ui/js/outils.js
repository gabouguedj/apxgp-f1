/* ==========================================================================
   outils.js — Petites fonctions utilisées partout dans l'interface
   --------------------------------------------------------------------------
   Tout notre code range ses morceaux dans UN SEUL objet global : `APX`.
   Comme ça, on ne pollue pas la page avec des dizaines de variables, et on
   sait toujours où chercher : APX.sons, APX.scene, APX.pont, etc.
   ========================================================================== */
window.APX = window.APX || {};

(function () {
  'use strict';

  // --- Raccourcis pour trouver des éléments de la page ---------------------
  // $('#logo') renvoie l'élément dont l'id est « logo ».
  APX.$ = function (selecteur, parent) { return (parent || document).querySelector(selecteur); };
  APX.$$ = function (selecteur, parent) { return Array.from((parent || document).querySelectorAll(selecteur)); };

  var params = new URLSearchParams(window.location.search);
  APX.param = function (nom, defaut) {
    return params.has(nom) ? params.get(nom) : defaut;
  };

  // --- Mode « mouvements réduits » -----------------------------------------
  // Vrai si Windows demande moins d'animations, si l'adresse contient
  var media = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  APX.mouvementReduit = function () {
    if (APX.param('mouvement') === 'reduit') return true;
    if (APX.stockage.lire('mouvement_reduit') === true) return true;
    return !!(media && media.matches);
  };
  APX.appliquerMouvement = function () {
    document.documentElement.classList.toggle('mouvement-reduit', APX.mouvementReduit());
  };

  // --- Courbes d'animation (équivalents des courbes GSAP du doc 05 §2.4) ---
  APX.courbes = {
    expoOut:   'cubic-bezier(0.16, 1, 0.3, 1)',
    expoIn:    'cubic-bezier(0.7, 0, 0.84, 0)',
    p1InOut:   'cubic-bezier(0.45, 0, 0.55, 1)',
    p1Out:     'cubic-bezier(0.25, 0.46, 0.45, 0.94)',
    p2In:      'cubic-bezier(0.55, 0.085, 0.68, 0.53)',
    p2Out:     'cubic-bezier(0.25, 0.46, 0.45, 0.94)',
    p2InOut:   'cubic-bezier(0.455, 0.03, 0.515, 0.955)',
    p3Out:     'cubic-bezier(0.215, 0.61, 0.355, 1)',
    p3InOut:   'cubic-bezier(0.645, 0.045, 0.355, 1)',
    sineInOut: 'cubic-bezier(0.445, 0.05, 0.55, 0.95)',
    focus:     'cubic-bezier(0.2, 0.8, 0.2, 1)',
    lineaire:  'linear'
  };

  // --- anim() : lance une animation sur un élément -------------------------
  // On utilise l'API « Web Animations » du navigateur (element.animate),
  // intégrée à WebView2 : pas besoin de bibliothèque. Elle anime transform
  // et opacity sur la carte graphique, sans recalcul de la page.
  // En mode « mouvements réduits », la durée est plafonnée à 120 ms.
  // Option `commit: false` : à la fin, on ne recopie PAS le résultat dans le
  // style de l'élément (le CSS normal — classes .focus, etc. — reprend la main).
  // Renvoie une Promise qui se termine à la fin de l'animation.
  APX.animations = [];   // animations en cours (pour pouvoir « passer » l'intro)
  APX.anim = function (element, images, options) {
    if (!element) return Promise.resolve();
    var opts = Object.assign({ duration: 300, easing: APX.courbes.p2Out, fill: 'both' }, options || {});
    var recopier = opts.commit !== false;
    delete opts.commit;
    if (APX.mouvementReduit()) {
      opts.duration = Math.min(opts.duration, 120);
      opts.delay = Math.min(opts.delay || 0, 120);
    }
    var a = element.animate(images, opts);
    APX.animations.push(a);
    return a.finished.then(function () {
      // On « fige » le résultat dans le style de l'élément puis on supprime
      // l'animation : ainsi, le CSS normal reprend la main ensuite.
      if (recopier) { try { a.commitStyles(); } catch (e) { /* élément caché : pas grave */ } }
      a.cancel();
      APX.animations = APX.animations.filter(function (x) { return x !== a; });
    }).catch(function () { /* animation annulée : pas grave */ });
  };
  // Termine immédiatement toutes les animations en cours (utile pour « passer »)
  APX.finirAnimations = function () {
    APX.animations.slice().forEach(function (a) { try { a.finish(); } catch (e) {} });
  };

  // --- attendre(ms) : une pause, à utiliser avec « await » -----------------
  APX.attendre = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };

  // --- Petit stockage local (mémoire du navigateur WebView2) ---------------
  // Sert à retenir : la date de la dernière intro, la jante choisie par jeu,
  // les réglages du menu, l'apprentissage des boutons du volant.
  APX.stockage = {
    lire: function (cle, defaut) {
      try {
        var v = localStorage.getItem('apxgp_' + cle);
        return v === null ? defaut : JSON.parse(v);
      } catch (e) { return defaut; }
    },
    ecrire: function (cle, valeur) {
      try { localStorage.setItem('apxgp_' + cle, JSON.stringify(valeur)); } catch (e) {}
    }
  };

  // --- Dates et durées -------------------------------------------------------
  APX.aujourdhui = function () {
    var d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  };
  // 3725 secondes → « 01:02:05 »
  APX.formatDuree = function (secondes) {
    var h = Math.floor(secondes / 3600), m = Math.floor((secondes % 3600) / 60), s = Math.floor(secondes % 60);
    return String(h).padStart(2, '0') + ':' + String(m).padStart(2, '0') + ':' + String(s).padStart(2, '0');
  };
  APX.formatDate = function (iso) {
    var d = new Date(iso);
    if (isNaN(d)) return '—';
    return String(d.getDate()).padStart(2, '0') + '/' + String(d.getMonth() + 1).padStart(2, '0') +
      ' à ' + String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
  };

  // --- Couleurs : « #FF7A2F » → [1.0, 0.478, 0.184] (pour le WebGL) --------
  APX.hexVersRgb = function (hex) {
    var h = String(hex || '#38E8FF').replace('#', '');
    if (h.length === 3) h = h.split('').map(function (c) { return c + c; }).join('');
    var n = parseInt(h, 16);
    if (isNaN(n)) n = 0x38E8FF;
    return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
  };

  // --- Échapper le texte avant de l'insérer dans la page (sécurité) --------
  APX.texte = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };

  // --- Notification : UN seul endroit à l'écran pour les messages ----------
  var minuterieNotif = null;
  APX.notifier = function (message, dureeMs) {
    var n = APX.$('#notification');
    if (!n) return;
    n.textContent = message;
    n.classList.add('visible');
    clearTimeout(minuterieNotif);
    minuterieNotif = setTimeout(function () { n.classList.remove('visible'); }, dureeMs || 2600);
  };

  // --- Petit générateur de hasard « reproductible » -------------------------
  // Même graine → mêmes nombres : chaque jeu garde toujours la même illustration.
  APX.hasard = function (graine) {
    var s = 0;
    for (var i = 0; i < String(graine).length; i++) s = (s * 31 + String(graine).charCodeAt(i)) >>> 0;
    s = s || 1;
    return function () {
      s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0;
      return (s % 100000) / 100000;
    };
  };
})();
