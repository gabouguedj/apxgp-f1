
(function () {
  'use strict';

  var mode = null;           // null | 'piste' | 'stand'
  var debut = 0;
  var minuterie = null;
  var minuterieRetour = null;
  var boutons = [];
  var focusIndex = 0;
  var RETOUR_AUTO_MS = 6000;
  var carriere = false;

  // 72 minutes → « 1 h 12 » ; 45 → « 45 min »
  function formatMinutes(m) {
    m = Math.max(0, Math.round(m || 0));
    if (m < 60) return m + '\u202fmin';
    return Math.floor(m / 60) + '\u202fh\u202f' + String(m % 60).padStart(2, '0');
  }

  function drapeau() {
    // Petit damier dessiné en CSS (motif générique, aucun logo)
    var html = '';
    for (var l = 0; l < 2; l++) for (var c = 0; c < 8; c++) html += '<i style="background:' + ((l + c) % 2 ? '#F2F6FF' : 'transparent') + ';' + (c === 0 ? 'clear:left;' : '') + '"></i>';
    var el = APX.$('#piste-drapeau');
    el.style.display = 'inline-grid';
    el.style.gridTemplateColumns = 'repeat(8, 1.1rem)';
    el.style.border = '1px solid rgba(242,246,255,0.5)';
    el.innerHTML = html;
  }

  function construireBoutons(liste) {
    var zone = APX.$('#ecran-piste .actions');
    zone.innerHTML = liste.map(function (b) {
      return '<button class="bouton ' + (b.classe || '') + '" data-action="' + b.action + '">' + APX.texte(b.texte) + '</button>';
    }).join('');
    boutons = APX.$$('button', zone);
    boutons.forEach(function (b, i) {
      b.addEventListener('mouseenter', function () { focusBouton(i, true); });
      b.addEventListener('click', function () { executer(b.dataset.action); });
    });
    focusBouton(0, false);
  }
  function focusBouton(i, son) {
    i = Math.max(0, Math.min(boutons.length - 1, i));
    if (son && i !== focusIndex) APX.sons.tick(i + 2);
    focusIndex = i;
    boutons.forEach(function (b, k) { b.classList.toggle('focus', k === i); });
  }

  function executer(action) {
    if (action === 'retour') { APX.sons.select(); APX.piste.fermer(); }
    else if (action === 'quitter') APX.app.demanderQuitter();
  }

  function chrono() {
    APX.$('#piste-chrono').textContent = APX.formatDuree((Date.now() - debut) / 1000);
  }

  APX.piste = {
    mode: function () { return mode; },

    // Le jeu vient d'être lancé
    afficher: function (jeu, volant, message) {
      mode = 'piste';
      clearTimeout(minuterieRetour);
      APX.$('#barre-retour') && APX.$('#barre-retour').remove();
      document.documentElement.style.setProperty('--teinte', jeu.couleur_hex || '#38E8FF');
      drapeau();
      APX.$('#piste-titre').textContent = 'En piste';
      APX.$('#piste-jeu').textContent = jeu.nom;
      APX.$('#piste-detail').textContent = (message || 'Ferrari SF-25');
      APX.$('#piste-chrono-lib').textContent = 'Durée de la session';
      debut = Date.now();
      chrono();
      clearInterval(minuterie);
      minuterie = setInterval(chrono, 1000);   // une mise à jour par seconde : coût nul
      APX.$('#piste-pastilles').innerHTML = APX.$('#pastilles').innerHTML;
      construireBoutons([{ action: 'retour', texte: 'Retour au lanceur' }, { action: 'quitter', texte: 'Fermer APXGP', classe: 'danger' }]);

      // Arrêt de TOUT ce qui consomme : rendu 3D, audio, lecture de la manette
      APX.scene.arreter();
      APX.$('#toile-3d').style.visibility = 'hidden';
      APX.sons.couper();
      APX.entrees.pause(true);
      APX.$('#barre-etat').style.opacity = 0;
      APX.$('#logo').style.opacity = 0;

      var ecran = APX.$('#ecran-piste');
      ecran.classList.add('actif');
      APX.anim(APX.$('#rideau'), [{ opacity: 1 }, { opacity: 0 }], { duration: 350, easing: APX.courbes.p2Out });
      APX.anim(APX.$('#ecran-piste .contenu'), [{ opacity: 0, transform: 'translateY(2rem)' }, { opacity: 1, transform: 'none' }], { duration: 600, easing: APX.courbes.expoOut, commit: false });
    },

    // Python → JS : le jeu s'est fermé (ajout validé au contrat)
    onSessionTerminee: function (s) {
      s = s || {}; carriere = /^ac_evo_(marco|carte|entrainement|saison|duel)$/.test(s.jeu_id);
      if (s.duree_minutes == null && s.duree_s != null) s.duree_minutes = s.duree_s / 60;
      var jeu = (APX.carrousel.jeux() || []).filter(function (j) { return j.id === s.jeu_id; })[0] || { nom: carriere ? 'Carrière F1' : s.jeu_id || 'Le jeu', couleur_hex: '#FF2D55' };
      if (APX.lancement.estActif()) return;     // une nouvelle séquence est en cours : on ne la coupe pas
      var ecran = APX.$('#ecran-piste');
      var dejaAffiche = mode === 'piste';
      mode = 'stand';
      clearInterval(minuterie);
      // On rallume l'audio et la manette pour pouvoir répondre
      APX.sons.reprendre();
      APX.entrees.pause(false);
      document.documentElement.style.setProperty('--teinte', jeu.couleur_hex || '#38E8FF');
      drapeau();
      APX.$('#piste-titre').textContent = 'Retour au stand';
      APX.$('#piste-jeu').textContent = jeu.nom;
      APX.$('#piste-detail').textContent = 'Session terminée : ' + formatMinutes(s.duree_minutes);
      APX.$('#piste-chrono').textContent = formatMinutes(s.duree_minutes);
      APX.$('#piste-chrono-lib').textContent = 'Temps passé en piste';
      APX.$('#piste-pastilles').innerHTML = APX.$('#pastilles').innerHTML;
      construireBoutons([{ action: 'retour', texte: carriere ? 'Voir mon résultat' : 'Retour aux jeux' }]);
      // Barre de compte à rebours (transform seulement)
      var barre = document.createElement('div');
      barre.id = 'barre-retour';
      barre.style.cssText = 'position:absolute;left:50%;top:calc(100% + 1.4rem);width:22rem;height:3px;margin-left:-11rem;border-radius:3px;background:var(--teinte);transform-origin:0 50%;opacity:0.8';
      APX.$('#ecran-piste .actions').style.position = 'relative';
      APX.$('#ecran-piste .actions').appendChild(barre);
      APX.anim(barre, [{ transform: 'scaleX(1)' }, { transform: 'scaleX(0)' }], { duration: RETOUR_AUTO_MS, easing: 'linear', commit: false });
      if (!dejaAffiche) {
        APX.scene.arreter();
        APX.$('#toile-3d').style.visibility = 'hidden';
        ecran.classList.add('actif');
      }
      APX.anim(APX.$('#ecran-piste .contenu'), [{ opacity: 0.4, transform: 'translateY(1rem)' }, { opacity: 1, transform: 'none' }], { duration: 500, easing: APX.courbes.expoOut, commit: false });
      APX.sons.confirmer(4);
      clearTimeout(minuterieRetour);
      minuterieRetour = setTimeout(function () { if (mode === 'stand') APX.piste.fermer(); }, RETOUR_AUTO_MS);
      APX.carrousel.rafraichir();
    },

    // Retour au carrousel
    fermer: function () {
      if (!mode) return;
      var etaitStand = mode === 'stand';
      mode = null;
      clearInterval(minuterie);
      clearTimeout(minuterieRetour);
      var ecran = APX.$('#ecran-piste');
      APX.$('#toile-3d').style.visibility = '';
      APX.scene.reprendre();
      APX.scene.reglerWarp(0, 0);
      APX.scene.reglerVitesse(0.12, 1200);
      APX.scene.reglerLum(1, 600);
      if (!etaitStand) APX.sons.reprendre();
      APX.entrees.pause(false);
      APX.$('#logo').style.opacity = 1;
      APX.anim(APX.$('#barre-etat'), [{ opacity: 0 }, { opacity: 1 }], { duration: 400 });
      APX.anim(ecran, [{ opacity: 1 }, { opacity: 0 }], { duration: 400, easing: APX.courbes.p2In, commit: false }).then(function () {
        ecran.classList.remove('actif');
      });
      APX.app.retourCarrousel();
      if (etaitStand && carriere) { carriere = false; APX.app.ouvrirCarriere(true); }
    },

    action: function (a) {
      if (!mode) return;
      if (a === 'gauche' || a === 'haut') focusBouton(focusIndex - 1, true);
      else if (a === 'droite' || a === 'bas') focusBouton(focusIndex + 1, true);
      else if (a === 'valider') executer(boutons[focusIndex].dataset.action);
      else if (a === 'retour') { APX.sons.back(); APX.piste.fermer(); }
    }
  };
})();
