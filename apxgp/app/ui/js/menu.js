/* ==========================================================================
   menu.js — Le menu des réglages (Tab au clavier, Start à la manette)
   --------------------------------------------------------------------------
   Réglages retenus dans la mémoire de WebView2 (localStorage) :
     • Musique oui/non · Effets sonores oui/non
     • Mouvements réduits oui/non (doc 05 §2.4 : coupe A3, A9, A19, ≤ 120 ms)
     • Intro : automatique (longue 1 fois par jour) / toujours longue / toujours courte
     • Apprendre les boutons du volant
     • Fermer APXGP (appelle quitter() côté Python)
   ========================================================================== */
(function () {
  'use strict';

  var ouvert = false;
  var index = 0;
  var MODES_INTRO = { auto: 'Auto (1 fois par jour)', longue: 'Toujours longue', courte: 'Toujours courte' };

  function lignes() {
    var systeme = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    return [
      { id: 'musique', texte: 'Musique', valeur: APX.stockage.lire('musique_v2', false) ? 'Oui' : 'Non' },
      { id: 'sons', texte: 'Effets sonores', valeur: APX.stockage.lire('sons', true) ? 'Oui' : 'Non' },
      { id: 'mouvement', texte: 'Mouvements réduits', valeur: systeme ? 'Oui (Windows)' : (APX.stockage.lire('mouvement_reduit', false) ? 'Oui' : 'Non') },
      { id: 'intro', texte: 'Intro', valeur: MODES_INTRO[APX.stockage.lire('intro_mode', 'auto')] },
      { id: 'apprendre', texte: 'Apprendre les boutons du volant', valeur: '›' },
      { id: 'videos', texte: 'Ouvrir mes enregistrements', valeur: '›' },
      { id: 'quitter', texte: 'Fermer APXGP', valeur: '›' }
    ];
  }

  function dessiner() {
    var l = lignes();
    APX.$('#lignes-menu').innerHTML = l.map(function (x, i) {
      return '<div class="ligne-menu' + (i === index ? ' focus' : '') + '" data-i="' + i + '"><span>' + APX.texte(x.texte) + '</span><span class="valeur">' + APX.texte(x.valeur) + '</span></div>';
    }).join('');
    APX.$$('#lignes-menu .ligne-menu').forEach(function (el) {
      var i = parseInt(el.dataset.i, 10);
      el.addEventListener('mouseenter', function () { if (i !== index) { index = i; APX.sons.tick(i); dessiner(); } });
      el.addEventListener('click', function () { index = i; activer(); });
    });
  }

  function activer() {
    var l = lignes()[index];
    APX.sons.select();
    if (l.id === 'musique') APX.sons.reglerMusique(!APX.stockage.lire('musique_v2', false));
    else if (l.id === 'sons') APX.sons.reglerEffets(!APX.stockage.lire('sons', true));
    else if (l.id === 'mouvement') {
      APX.stockage.ecrire('mouvement_reduit', !APX.stockage.lire('mouvement_reduit', false));
      APX.appliquerMouvement();
      APX.scene.redessiner();
    } else if (l.id === 'intro') {
      var ordre = ['auto', 'longue', 'courte'];
      var actuel = APX.stockage.lire('intro_mode', 'auto');
      APX.stockage.ecrire('intro_mode', ordre[(ordre.indexOf(actuel) + 1) % ordre.length]);
    } else if (l.id === 'apprendre') {
      APX.menu.fermer(true);
      APX.entrees.apprendre(function () { APX.app.retourCarrousel(); });
      return;
    } else if (l.id === 'videos') {
      APX.pont.appeler('ouvrir_enregistrements');
    } else if (l.id === 'quitter') {
      APX.app.demanderQuitter();
    }
    dessiner();
  }

  document.addEventListener('DOMContentLoaded', function () {
    APX.$('#ecran-menu').addEventListener('click', function (ev) { if (ouvert && (ev.target.id === 'ecran-menu' || ev.target.id === 'fermer-menu')) APX.menu.action('retour'); });
  });

  APX.menu = {
    estOuvert: function () { return ouvert; },
    ouvrir: function () {
      ouvert = true;
      index = 0;
      dessiner();
      APX.$('#ecran-menu').classList.add('actif');
      APX.anim(APX.$('#ecran-menu'), [{ opacity: 0 }, { opacity: 1 }], { duration: 250, commit: false });
      APX.anim(APX.$('#panneau-menu'), [{ transform: 'translateX(110%)' }, { transform: 'translateX(0)' }], { duration: 380, easing: APX.courbes.expoOut });
      APX.sons.ouvrir();
      APX.app.aides([['↑ ↓', 'Choisir'], ['Entrée', 'Changer'], ['Échap', 'Fermer']]);
    },
    fermer: function (sansSon) {
      ouvert = false;
      if (!sansSon) APX.sons.fermer();
      APX.anim(APX.$('#panneau-menu'), [{ transform: 'translateX(0)' }, { transform: 'translateX(110%)' }], { duration: 260, easing: APX.courbes.p2In });
      APX.anim(APX.$('#ecran-menu'), [{ opacity: 1 }, { opacity: 0 }], { duration: 260, commit: false }).then(function () {
        APX.$('#ecran-menu').classList.remove('actif');
      });
    },
    action: function (a) {
      var n = lignes().length;
      if (a === 'haut' || a === 'gauche') { index = (index - 1 + n) % n; APX.sons.tick(index); dessiner(); }
      else if (a === 'bas' || a === 'droite') { index = (index + 1) % n; APX.sons.tick(index); dessiner(); }
      else if (a === 'valider') activer();
      else if (a === 'retour' || a === 'menu') { this.fermer(); APX.app.retourCarrousel(true); }
    }
  };
})();
