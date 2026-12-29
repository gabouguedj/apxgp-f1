/* ==========================================================================
   ecran_carrousel.js — É1 : le choix du jeu (doc 05 §2.3)
   --------------------------------------------------------------------------
   • Une rangée de cartes en verre (une par jeu) dans le tiers bas.
   • La carte qui a le focus grossit (×1,12), monte de 16 px, prend la teinte
     du jeu et une lueur ; les autres restent à 70 % d'opacité (A6/A7).
   • Inclinaison 3D de ±6° selon la souris, reflet qui suit le curseur
     (à la manette, le reflet « respire » en 4 s).
   • Au-dessus : le panneau d'infos du jeu actif. Derrière : le fond 3D change
     d'ambiance en fondu enchaîné de 600 ms (A8).
   • Chaque changement de carte joue un « tic » dont la note monte avec la
     position (gamme de 7 notes).
   ========================================================================== */
(function () {
  'use strict';

  var jeux = [];
  var volants = [];
  var index = 0;
  var cartes = [];
  var actif = false;

  function nomVolant(id) {
    var v = volants.filter(function (x) { return x.id === id; })[0];
    return v ? v.nom : (id || '—');
  }

  // Remplit le panneau d'infos (nom, sous-titre, fiches)
  function remplirInfos(jeu, i) {
    APX.$('#infos-rang').textContent = 'Jeu ' + String(i + 1).padStart(2, '0') + ' / ' + String(jeux.length).padStart(2, '0');
    var nom = APX.$('#nom-jeu');
    nom.textContent = jeu.nom;
    nom.classList.toggle('long', String(jeu.nom).length > 18);
    APX.$('#sous-titre-jeu').textContent = jeu.sous_titre || '';
    var derniers = APX.stockage.lire('derniers_lancements', {});
    var fiches = [
      { lib: 'Installation', val: jeu.installe ? 'Prêt' : 'Introuvable', cls: jeu.installe ? 'ok' : 'ko' },
      { lib: 'Dernier lancement', val: derniers[jeu.id] ? APX.formatDate(derniers[jeu.id]) : 'Jamais d’ici', cls: derniers[jeu.id] ? 'mono' : '' }
    ];
    // Champs FACULTATIFS : affichés seulement si Python les fournit un jour
    // (ils ne font pas partie du contrat actuel, on n'invente rien).
    APX.$('#fiches-jeu').innerHTML = fiches.map(function (f) {
      return '<div class="fiche"><span class="libelle-petit">' + APX.texte(f.lib) + '</span><span class="valeur ' + (f.cls || '') + '">' + APX.texte(f.val) + '</span></div>';
    }).join('');
    APX.$('#monogramme').textContent = APX.monogramme(jeu);
  }

  // Donne le focus à la carte numéro i
  function focus(i, avecSon) {
    if (!jeux.length) return;
    i = (i + jeux.length) % jeux.length;   // on boucle aux extrémités
    var change = i !== index;
    index = i;
    var jeu = jeux[i];
    cartes.forEach(function (c, k) {
      c.classList.toggle('focus', k === i);
      if (k !== i) { c.style.setProperty('--rx', '0deg'); c.style.setProperty('--ry', '0deg'); }
    });
    document.documentElement.style.setProperty('--teinte', jeu.couleur_hex || '#38E8FF');
    remplirInfos(jeu, i);
    APX.scene.changerJeu(jeu.couleur_hex, APX.motifDuJeu(jeu), jeu.fond, !change && !avecSon);
    if (avecSon) {
      APX.sons.tick(i);
      // Le panneau d'infos « glisse » légèrement (fondu 0,4 → 1, 5 à 40 px)
      APX.anim(APX.$('#infos-jeu'), [{ opacity: 0.4, transform: 'translateX(1.5rem)' }, { opacity: 1, transform: 'none' }], { duration: 260, easing: APX.courbes.expoOut, fill: 'none', commit: false });
      APX.anim(APX.$('#monogramme'), [{ opacity: 0, transform: 'translateX(3rem)' }, { opacity: 0.14, transform: 'none' }], { duration: 420, easing: APX.courbes.expoOut, fill: 'none', commit: false });
    }
  }

  // Inclinaison 3D et reflet qui suit la souris (carte active seulement)
  function suivreSouris(ev) {
    var x = ev.clientX / window.innerWidth * 2 - 1, y = ev.clientY / window.innerHeight * 2 - 1;
    APX.scene.reglerSouris(x, y);
    if (APX.mouvementReduit()) return;
    var mono = APX.$('#monogramme');
    mono.style.transform = 'translate(' + (-x * 1.2).toFixed(2) + 'rem, ' + (-y * 0.6).toFixed(2) + 'rem)';
    var c = cartes[index];
    if (!c) return;
    var r = c.getBoundingClientRect();
    var px = (ev.clientX - r.left) / r.width, py = (ev.clientY - r.top) / r.height;
    if (px < -0.3 || px > 1.3 || py < -0.3 || py > 1.3) {
      c.style.setProperty('--rx', '0deg'); c.style.setProperty('--ry', '0deg'); return;
    }
    px = Math.max(0, Math.min(1, px)); py = Math.max(0, Math.min(1, py));
    c.style.setProperty('--ry', ((px - 0.5) * 12).toFixed(2) + 'deg');      // ±6°
    c.style.setProperty('--rx', ((0.5 - py) * 12).toFixed(2) + 'deg');
    c.style.setProperty('--rfx', (px * 125).toFixed(1) + '%');
    c.style.setProperty('--rfy', (py * 125).toFixed(1) + '%');
  }

  APX.carrousel = {
    construire: function (listeJeux, listeVolants, indexDepart) {
      jeux = (listeJeux || []).slice();
      var kEvo = jeux.findIndex(function (j) { return j.id === 'ac_evo' || j.id === 'acevo'; });
      if (kEvo >= 0 && !jeux.some(function (j) { return j.id === 'carriere_f1'; })) {
        var evo = jeux[kEvo];
        jeux.splice(kEvo + 1, 0, Object.assign({}, evo, { id: 'carriere_f1', nom: 'Carrière F1', sous_titre: 'AC EVO · avec Marco',
          couleur_hex: '#FF2D55', volant_conseille: 'fx_pro', jeu_base: evo.id }));
      }
      volants = listeVolants || [];
      index = Math.max(0, Math.min(jeux.length - 1, indexDepart || 0));
      var rangee = APX.$('#rangee-cartes');
      rangee.innerHTML = '';
      cartes = jeux.map(function (jeu, i) {
        var c = document.createElement('div');
        c.className = 'carte' + (jeu.installe ? '' : ' non-installe');
        c.style.setProperty('--teinte-carte', jeu.couleur_hex || '#38E8FF');
        c.style.opacity = 0;   // invisible jusqu'à la cascade
        c.innerHTML =
          '<div class="corps">' +
            '<div class="art">' + APX.artCarte(jeu, APX.motifDuJeu(jeu)) + '</div>' +
            '<div class="code">' + APX.texte(APX.monogramme(jeu)) + '</div>' +
            '<div class="nom">' + APX.texte(jeu.nom) + '</div>' +
            '<div class="sous">' + APX.texte(jeu.sous_titre || '') + '</div>' +
            '<div class="pied"><span class="barre-teinte"></span><span class="puce">' + APX.texte(nomVolant(jeu.volant_conseille)) + '</span></div>' +
            (jeu.installe ? '' : '<span class="non-inst">Non trouvé</span>') +
            '<div class="reflet-carte"></div>' +
          '</div>' +
          '<div class="lueur"></div><div class="ombre"></div>';
        c.addEventListener('mouseenter', function () { if (actif && i !== index) focus(i, true); });
        c.addEventListener('click', function () { if (!actif) return; if (i !== index) focus(i, true); else APX.carrousel.action('valider'); });
        rangee.appendChild(c);
        return c;
      });
      APX.$('#infos-jeu').style.opacity = 0;
      APX.$('#monogramme').style.opacity = 0;
      focus(index, false);
      window.addEventListener('mousemove', suivreSouris, { passive: true });
    },

    // Arrivée en cascade des cartes (A5 : y 40 → 0, décalage 60 ms)
    entrer: function (rapide) {
      var C = APX.courbes;
      var ecran = APX.$('#ecran-carrousel');
      ecran.classList.add('actif');
      cartes.forEach(function (c, i) {
        APX.anim(c, [{ opacity: 0, transform: 'translateY(40px) scale(0.97)' }, { opacity: i === index ? 1 : 0.7, transform: i === index ? 'translateY(-1rem) scale(1.12)' : 'translateY(0) scale(0.97)' }],
          { duration: rapide ? 300 : 500, delay: (rapide ? 25 : 60) * i, easing: C.expoOut, fill: 'backwards', commit: false });
        c.style.opacity = '';
      });
      APX.anim(APX.$('#infos-jeu'), [{ opacity: 0, transform: 'translateY(1.5rem)' }, { opacity: 1, transform: 'none' }], { duration: 600, delay: rapide ? 50 : 200, easing: C.expoOut, fill: 'backwards', commit: false });
      APX.$('#infos-jeu').style.opacity = '';
      APX.anim(APX.$('#monogramme'), [{ opacity: 0 }, { opacity: 0.14 }], { duration: 900, delay: rapide ? 100 : 400, fill: 'backwards', commit: false });
      APX.$('#monogramme').style.opacity = '';
      APX.anim(APX.$('#barre-etat'), [{ opacity: 0 }, { opacity: 1 }], { duration: 500, delay: rapide ? 100 : 500 });
      // Ne pas laisser les lettres du logo en calques séparés (texte net)
      APX.$$('#logo .lettre > span').forEach(function (l) { l.style.willChange = 'auto'; });
      actif = true;
      APX.app.aides([['← →', 'Choisir'], ['Entrée', 'Valider'], ['Tab', 'Menu'], ['Échap', 'Quitter']]);
    },

    activer: function (oui) { actif = oui; },
    jeuActif: function () { return jeux[index]; },
    jeux: function () { return jeux; },
    rafraichir: function () { if (jeux.length) remplirInfos(jeux[index], index); },

    action: function (a) {
      if (!actif) return;
      if (a === 'gauche' || a === 'precedent') focus(index - 1, true);
      else if (a === 'droite' || a === 'suivant') focus(index + 1, true);
      else if (a === 'valider') {
        var jeu = jeux[index];
        if (!jeu) return;
        if (!jeu.installe) { APX.sons.erreur(); APX.notifier(jeu.nom + ' n’est pas bien installé : relance INSTALLER.bat'); return; }
        APX.sons.select();
        if (APX.mode && APX.mode.pourJeu(jeu)) { APX.app.ouvrirMode(jeu); return; }   // greffe Atelier ACE
        APX.app.ouvrirVolant(jeu);
      } else if (a === 'menu') APX.app.ouvrirMenu();
      else if (a === 'retour') APX.app.demanderQuitter();
    }
  };
})();
