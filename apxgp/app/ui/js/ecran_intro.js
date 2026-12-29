/* ==========================================================================
   ecran_intro.js — É0 : l'intro animée (doc 05 §2.3)
   --------------------------------------------------------------------------
   INTRO LONGUE (1re ouverture de la journée, ≈ 6 s, passable après 1 s) :
     0,0 s  noir, grondement grave qui monte
     0,4 s  la ligne de départ cyan s'étire du centre vers les bords (A1)
     1,1 s  la ligne devient une grille de piste en perspective (WebGL)
     2,2 s  LUMEN APEX se révèle lettre par lettre (A2) + pulsations au tempo
     3,5 s  un reflet traverse le logo en diagonale (A3)
     4,2 s  le logo se replie en haut à gauche (A4), les cartes arrivent (A5)
   INTRO COURTE (ouvertures suivantes du même jour, ≈ 1,5 s) :
     ligne → logo → carrousel, sans attendre.
   Le tempo vient de « Darkness Road » (165 BPM) : 1 temps = 364 ms.
   ========================================================================== */
(function () {
  'use strict';

  var TEMPS = 60000 / 165;       // 364 ms
  var minuteries = [];
  var enCours = false;
  var finIntro = null;           // fonction qui place tout dans l'état final
  var passable = false;

  // Fabrique les lettres du logo : chaque lettre dans sa « fenêtre » (masque)
  function construireLogo() {
    var mot = APX.$('#logo-mot');
    var texte = 'LUMEN APEX';
    // classe = 'lettre' (lettres animées) ou 'lettre-f' (copies fixes)
    function lettres(classe) {
      return texte.split('').map(function (c, i) {
        if (c === ' ') return '<span class="' + classe + ' espace"><span>&nbsp;</span></span>';
        return '<span class="' + classe + (i === 6 ? ' accent' : '') + '"><span>' + c + '</span></span>';
      }).join('');
    }
    // Les copies « lueur » (floue, pulsée) et « reflet » ont EXACTEMENT la même
    // structure lettre par lettre : elles tombent pile sur les vraies lettres.
    var html = lettres('lettre');
    html += '<span class="lueur" aria-hidden="true">' + lettres('lettre-f') + '</span>';
    html += '<span class="reflet" aria-hidden="true">' + lettres('lettre-f') + '</span>';
    mot.innerHTML = html;
  }

  // Calcule la transformation qui place le logo au CENTRE de l'écran, en
  // grand (technique FLIP : on part de la place finale et on « triche »).
  function transformationCentre(echelle) {
    var logo = APX.$('#logo');
    logo.style.transform = 'none';
    var r = logo.getBoundingClientRect();
    var cx = window.innerWidth / 2, cy = window.innerHeight * 0.4;
    var dx = cx - r.left - (r.width * echelle) / 2;
    var dy = cy - r.top - (r.height * echelle) / 2;
    return 'translate(' + dx.toFixed(1) + 'px, ' + dy.toFixed(1) + 'px) scale(' + echelle + ')';
  }

  function planifier(ms, fn) { minuteries.push(setTimeout(fn, ms)); }

  APX.intro = {
    // Quelle intro jouer ? (adresse ?intro=…, réglage du menu, ou date du jour)
    type: function () {
      var force = APX.param('intro');
      if (force === 'longue' || force === 'courte' || force === 'aucune') return force;
      var mode = APX.stockage.lire('intro_mode', 'auto');
      if (mode === 'longue' || mode === 'courte') return mode;
      return APX.stockage.lire('intro_jour', '') === APX.aujourdhui() ? 'courte' : 'longue';
    },

    enCours: function () { return enCours; },

    // Joue l'intro. `pretCarrousel` est une Promise : les données des jeux.
    // `entrerCarrousel(immediat)` fait arriver le carrousel en cascade.
    jouer: function (type, pretCarrousel, entrerCarrousel) {
      construireLogo();
      APX.stockage.ecrire('intro_jour', APX.aujourdhui());
      var ecran = APX.$('#ecran-intro');
      var logo = APX.$('#logo');
      var ligne = APX.$('#ligne-depart');
      var toile = APX.$('#toile-3d');
      var voile = APX.$('#voile');
      var lettres = APX.$$('#logo .lettre > span');
      var lueur = APX.$('#logo .lueur');
      var reflet = APX.$('#logo .reflet');
      var sousMot = APX.$('#logo-sous-mot');
      var C = APX.courbes;
      enCours = true;
      passable = false;
      APX.intro.debut = performance.now();   // utile aux tests automatiques
      ecran.classList.add('actif');

      return new Promise(function (resoudre) {
        var termine = false;
        // État final, appliqué à la fin normale OU quand on passe l'intro
        finIntro = function (viaPasser) {
          if (termine) return;
          termine = true;
          minuteries.forEach(clearTimeout); minuteries = [];
          if (viaPasser) APX.finirAnimations();
          logo.style.transform = 'none';
          logo.style.opacity = 1;
          lettres.forEach(function (l) { l.style.transform = 'none'; l.style.opacity = 1; });
          sousMot.style.opacity = 1;
          lueur.style.opacity = 0;
          reflet.style.opacity = 0;
          toile.style.opacity = 1;
          voile.style.opacity = 1;
          ligne.style.opacity = 0;
          APX.scene.reglerIntro(1, viaPasser ? 300 : 0);
          ecran.classList.remove('actif');
          enCours = false;
          pretCarrousel.then(function () {
            entrerCarrousel(viaPasser);
            resoudre();
          });
        };

        if (type === 'aucune') { finIntro(true); return; }

        if (type === 'courte') {
          // ---------- INTRO COURTE (1,5 s) ----------
          logo.style.opacity = 1;
          logo.style.transform = 'none';
          lettres.forEach(function (l) { l.style.transform = 'translateY(110%)'; });
          sousMot.style.opacity = 0;
          passable = true;
          APX.anim(ligne, [{ transform: 'scaleX(0)', opacity: 1 }, { transform: 'scaleX(1)', opacity: 1 }], { duration: 450, easing: C.expoOut });
          APX.anim(toile, [{ opacity: 0.01 }, { opacity: 1 }], { duration: 500, delay: 150 });
          APX.scene.reglerIntro(1, 700);
          lettres.forEach(function (l, i) {
            APX.anim(l, [{ transform: 'translateY(110%)', opacity: 0.4 }, { transform: 'none', opacity: 1 }], { duration: 380, delay: 250 + i * 25, easing: C.p3Out });
          });
          APX.anim(sousMot, [{ opacity: 0 }, { opacity: 1 }], { duration: 300, delay: 500 });
          APX.anim(ligne, [{ opacity: 1 }, { opacity: 0 }], { duration: 400, delay: 650 });
          APX.anim(voile, [{ opacity: 0 }, { opacity: 1 }], { duration: 500, delay: 500 });
          planifier(600, function () { finIntro(false); });
          return;
        }

        // ---------- INTRO LONGUE (≈ 6 s) ----------
        logo.style.opacity = 1;
        logo.style.transform = transformationCentre(4);
        lettres.forEach(function (l) { l.style.transform = 'translateY(110%)'; l.style.opacity = 0.4; });
        sousMot.style.opacity = 0;
        // 1 % et non 0 : une toile WebGL à opacité 0 n'est plus dessinée par
        // le navigateur, et sa « réapparition » coûte cher (saccade mesurée).
        toile.style.opacity = 0.01;
        APX.scene.reglerIntro(0, 0);
        APX.scene.reglerVitesse(0.05, 0);

        APX.sons.grondement(4.2);                                   // 0,0 s
        planifier(400, function () {                                 // 0,4 s — A1
          APX.anim(ligne, [{ transform: 'scaleX(0)', opacity: 1 }, { transform: 'scaleX(1)', opacity: 1 }], { duration: 700, easing: C.expoOut });
        });
        planifier(1000, function () {                                // passable après 1 s
          passable = true;
          APX.anim(APX.$('#passer-intro'), [{ opacity: 0 }, { opacity: 0.85 }], { duration: 400 });
        });
        planifier(1100, function () {                                // 1,1 s — la grille
          APX.anim(toile, [{ opacity: 0.01 }, { opacity: 1 }], { duration: 700 });
          APX.anim(ligne, [{ opacity: 1 }, { opacity: 0.55 }], { duration: 900 });
          APX.scene.reglerIntro(1, 1600);
          APX.scene.reglerVitesse(0.2, 2400);
          APX.sons.demarrerMusique();
        });
        planifier(2200, function () {                                // 2,2 s — A2 lettres
          APX.sons.eclat();
          lettres.forEach(function (l, i) {
            APX.anim(l, [{ transform: 'translateY(110%)', opacity: 0.4 }, { transform: 'none', opacity: 1 }], { duration: 500, delay: i * 50, easing: C.p3Out });
          });
          APX.anim(sousMot, [{ opacity: 0, transform: 'translateY(0.4rem)' }, { opacity: 1, transform: 'none' }], { duration: 600, delay: 700, easing: C.p3Out });
        });
        // Pulsations de la lueur sur les temps forts (9e, 10e et 11e temps),
        // juste après la révélation complète des lettres (≈ 3,15 s)
        [9, 10, 11].forEach(function (n) {
          planifier(Math.round(n * TEMPS), function () {
            APX.anim(lueur, [{ opacity: 0.85 }, { opacity: 0.12 }], { duration: Math.round(TEMPS * 0.9), easing: C.p2Out });
          });
        });
        planifier(3500, function () {                                // 3,5 s — A3 reflet
          if (APX.mouvementReduit()) return;
          // La bande (24 % de la largeur du mot) part de la gauche du mot et sort
          // à droite. Pour chaque lettre, on décale sa position de x (sa place
          // dans le mot) : la bande paraît ainsi continue d'une lettre à l'autre.
          var largeur = reflet.offsetWidth, bande = largeur * 0.24;
          APX.$$('.lettre-f > span', reflet).forEach(function (l) {
            var x = l.parentNode.offsetLeft;
            l.style.backgroundSize = bande + 'px 100%';
            APX.anim(l, [{ backgroundPosition: (-x - bande) + 'px 0' }, { backgroundPosition: (largeur - x) + 'px 0' }],
              { duration: 600, easing: C.p2InOut, commit: false, fill: 'none' });
          });
        });
        planifier(4200, function () {                                // 4,2 s — A4 repli
          APX.anim(logo, [{ transform: logo.style.transform }, { transform: 'translate(0px, 0px) scale(1)' }], { duration: 800, easing: C.p3InOut });
          APX.anim(ligne, [{ opacity: 0.55 }, { opacity: 0 }], { duration: 600 });
          APX.anim(APX.$('#passer-intro'), [{ opacity: 0.85 }, { opacity: 0 }], { duration: 200 });
          APX.anim(voile, [{ opacity: 0 }, { opacity: 1 }], { duration: 800 });
          APX.scene.reglerVitesse(0.12, 1500);   // vitesse de croisière du carrousel
        });
        planifier(4500, function () { finIntro(false); });           // cascade des cartes (A5)
      });
    },

    passer: function () {
      if (!enCours || !passable || !finIntro) return false;
      finIntro(true);
      return true;
    }
  };
})();
