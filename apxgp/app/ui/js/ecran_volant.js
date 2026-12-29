/* ==========================================================================
   ecran_volant.js — É2 : le choix de la jante (doc 05 §2.3)
   --------------------------------------------------------------------------
   • Un panneau en verre glisse depuis le bas (420 ms, A11) ; le carrousel
     recule (échelle 0,96) et s'assombrit.
   • Deux cartes : FX Pro (jante formule) et 330R (jante ronde GT), dessinées
     en traits lumineux (SVG maison).
   • PRÉSÉLECTION : la dernière jante utilisée POUR CE JEU (mémorisée ici),
     sinon le dernier choix renvoyé par Python s'il concerne ce jeu, sinon la
     jante conseillée. Résultat : deux appuis sur Entrée/A lancent la course.
   • Le bouton LANCER est le seul élément ambre de l'écran ; il « respire ».
   ========================================================================== */
(function () {
  'use strict';

  var jeu = null;
  var volants = [];
  var index = 0;
  var cartes = [];
  var actif = false;
  var dernierChoixPython = null;   // {jeu_id, volant_id} renvoyé au démarrage

  function preselection(j) {
    var parJeu = APX.stockage.lire('jante_par_jeu', {});
    var id = parJeu[j.id];
    if (!id && dernierChoixPython && dernierChoixPython.jeu_id === j.id) id = dernierChoixPython.volant_id;
    if (!id) id = j.volant_conseille;
    var i = volants.map(function (v) { return v.id; }).indexOf(id);
    return { index: i < 0 ? 0 : i, dernier: parJeu[j.id] || (dernierChoixPython && dernierChoixPython.jeu_id === j.id ? dernierChoixPython.volant_id : null) };
  }

  function focus(i, avecSon) {
    if (!volants.length) return;
    i = Math.max(0, Math.min(volants.length - 1, i));
    if (avecSon && i !== index) APX.sons.tick(i * 3);
    else if (avecSon) return;      // déjà au bord : pas de son
    index = i;
    cartes.forEach(function (c, k) { c.classList.toggle('focus', k === i); });
    APX.$('#bouton-lancer').setAttribute('aria-label', 'Lancer avec la jante ' + volants[i].nom);
  }

  function lancer() {
    if (!actif) return;
    actif = false;
    var v = volants[index];
    var parJeu = APX.stockage.lire('jante_par_jeu', {});
    parJeu[jeu.id] = v.id;
    APX.stockage.ecrire('jante_par_jeu', parJeu);
    APX.app.lancer(jeu, v);
  }

  APX.volant = {
    configurer: function (listeVolants, dernier) {
      volants = listeVolants || [];
      dernierChoixPython = dernier || null;
    },

    ouvrir: function (j) {
      jeu = j;
      var pre = preselection(j);
      index = pre.index;
      APX.$('#volant-pour-jeu').textContent = j.nom;
      var rangee = APX.$('#rangee-volants');
      rangee.innerHTML = '';
      cartes = volants.map(function (v, i) {
        var c = document.createElement('div');
        c.className = 'carte-volant';
        var etiquettes = '';
        if (v.id === j.volant_conseille) etiquettes += '<span class="etiquette conseil">Conseillée</span>';
        if (pre.dernier && v.id === pre.dernier) etiquettes += '<span class="etiquette dernier">Dernier choix</span>';
        c.innerHTML =
          '<div class="dessin">' + APX.dessinVolant(v.type === 'formule' ? 'formule' : v.id) + '</div>' +
          '<div class="legende"><div><div class="nom-volant">' + APX.texte(v.nom) + '</div>' +
          '<div class="type-volant">Jante ' + APX.texte(v.type.replace('rond ', 'ronde ')) + '</div></div>' +
          '<div class="etiquettes">' + etiquettes + '</div></div>' +
          '<div class="lueur"></div>';
        c.addEventListener('mouseenter', function () { if (actif) focus(i, true); });
        c.addEventListener('click', function () { if (!actif) return; if (i !== index) focus(i, true); });
        c.addEventListener('dblclick', function () { if (actif) { focus(i, false); APX.sons.select(); lancer(); } });
        rangee.appendChild(c);
        return c;
      });
      focus(index, false);

      // Entrée en scène (A11) et recul du carrousel
      var ecran = APX.$('#ecran-volant');
      ecran.classList.add('actif');
      APX.$('#ecran-carrousel').classList.add('recule');
      APX.anim(APX.$('#panneau-volant'), [{ transform: 'translateY(130%)' }, { transform: 'translateY(0)' }], { duration: 420, easing: APX.courbes.expoOut });
      APX.sons.ouvrir();
      APX.scene.reglerLum(0.72, 420);
      actif = true;
      APX.app.aides([['← →', 'Jante'], ['Entrée', 'Lancer'], ['Échap', 'Retour']]);
    },

    // Une jante imposée : on part tout de suite, sans montrer le choix
    direct: function (j, id) {
      actif = false;
      APX.app.lancer(j, volants.filter(function (v) { return v.id === id; })[0] || { id: 'fx_pro', nom: 'Ton volant', type: 'formule' });
    },

    // Sortie (A12 : 280 ms, accélère au départ)
    fermer: function (versLancement) {
      actif = false;
      var ecran = APX.$('#ecran-volant');
      var p = APX.anim(APX.$('#panneau-volant'), [{ transform: 'translateY(0)' }, { transform: 'translateY(130%)' }], { duration: 280, easing: APX.courbes.p2In });
      if (!versLancement) {
        APX.sons.fermer();
        APX.$('#ecran-carrousel').classList.remove('recule');
        APX.scene.reglerLum(1, 400);
      }
      return p.then(function () { ecran.classList.remove('actif'); });
    },

    estActif: function () { return actif; },

    action: function (a) {
      if (!actif) return;
      if (a === 'gauche' || a === 'precedent') focus(index - 1, true);
      else if (a === 'droite' || a === 'suivant') focus(index + 1, true);
      else if (a === 'valider') { APX.sons.select(); lancer(); }
      else if (a === 'retour') { APX.sons.back(); this.fermer(false); APX.app.retourCarrousel(); }
    },
    reactiver: function () { actif = true; }
  };

  // Clic sur le bouton LANCER
  document.addEventListener('DOMContentLoaded', function () {
    APX.$('#bouton-lancer').addEventListener('click', function () { if (actif) { APX.sons.select(); lancer(); } });
  });
})();
