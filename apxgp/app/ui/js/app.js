/* ==========================================================================
   app.js — Le chef d'orchestre de l'interface
   --------------------------------------------------------------------------
   1. Démarre le fond 3D, choisit le pont (vrai Python ou faux backend).
   2. Charge les données (jeux, jantes, dernier choix, mode démo).
   3. Joue l'intro, puis affiche le carrousel.
   4. Aiguille chaque ACTION (clavier, manette, volant) vers l'écran actif.
   5. Expose `window.apxgp`, les fonctions que PYTHON appelle :
        window.apxgp.onEtape({etape, statut, message})
        window.apxgp.onFin({ok, message})
        window.apxgp.onSessionTerminee({jeu_id, duree_minutes})
        window.apxgp.action('gauche' | 'droite' | 'valider' | 'retour' | …)
          (secours si WebView2 ne voit pas les boutons du volant : Python
           peut les lire lui-même et envoyer l'action)
   ========================================================================== */
(function () {
  'use strict';

  var ecran = 'intro', pageVoulue = null;
  // État des pastilles de la barre du bas (inconnu tant qu'aucun lancement)
  var peripheriques = { controle: 'inconnu', jeu: 'inconnu' };
  var NOMS_PERIPH = { controle: 'Contrôle', jeu: 'Assetto Corsa EVO' };

  function dessinerPastilles() {
    APX.$('#pastilles').innerHTML = Object.keys(peripheriques).map(function (k) {
      var e = peripheriques[k];
      var titre = e === 'inconnu' ? 'Vérifié au lancement' : e === 'ok' ? 'OK' : e === 'echec' ? 'En échec' : 'Ignoré';
      return '<span class="pastille" data-etat="' + e + '" title="' + titre + '"><i></i>' + NOMS_PERIPH[k] + '</span>';
    }).join('');
  }

  var ACTIONS_AIDES = { 'Entrée': 'valider', 'Échap': 'retour', 'Tab': 'menu' };
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest && ev.target.closest('[data-aide]'); if (a) APX.entrees.emettre(a.dataset.aide, 'souris');
  });

  function horloge() {
    var d = new Date();
    APX.$('#heure').textContent = String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
  }

  // Rend 'posee' (question affichée) ou 'deja' (elle l'était : Python ferme alors sans redemander, voir main.py).
  var quitterOui = true;
  function questionOuverte() { return !APX.$('#question-quitter').hidden; }
  function dessinerQuitter() {
    APX.$$('#question-quitter .bouton').forEach(function (b) { b.classList.toggle('focus', (b.dataset.quitter === 'oui') === quitterOui); });
  }
  function demanderQuitter() {
    if (questionOuverte()) return 'deja';
    quitterOui = true; dessinerQuitter();
    APX.$('#question-quitter').hidden = false;
    APX.sons.ouvrir();
    return 'posee';
  }
  function repondreQuitter(oui) {
    APX.$('#question-quitter').hidden = true;
    if (oui) { APX.sons.select(); APX.pont.appeler('quitter'); } else APX.sons.fermer();
  }
  APX.$$('#question-quitter .bouton').forEach(function (b) {
    b.addEventListener('mouseenter', function () { quitterOui = b.dataset.quitter === 'oui'; dessinerQuitter(); });
    b.addEventListener('click', function () { repondreQuitter(b.dataset.quitter === 'oui'); });
  });

  APX.app = {
    demanderQuitter: demanderQuitter,
    ecran: function () { return ecran; },

    // Les aides de la barre du bas : [['Entrée', 'Valider'], …]
    aides: function (liste) {
      APX.$('#aides').innerHTML = (liste || []).map(function (a) {
        var act = ACTIONS_AIDES[a[0]];
        return '<span class="aide' + (act ? ' cliquable" data-aide="' + act : '') + '"><span class="touche">' + APX.texte(a[0]) + '</span>' + APX.texte(a[1]) + '</span>';
      }).join('');
    },

    majPeripherique: function (etape, statut) {
      if (statut !== 'ok' && statut !== 'echec' && statut !== 'ignore') return;
      if (etape in peripheriques) peripheriques[etape] = statut;
      dessinerPastilles();
    },

    ouvrirMode: function (jeu) {           // greffe Atelier ACE : page du mode Marco
      ecran = 'mode';
      APX.carrousel.activer(false);
      APX.mode.ouvrir(jeu);
    },

    ouvrirCarriere: function (retour) {
      var j = APX.carrousel.jeux().filter(function (x) { return x.id === 'carriere_f1'; })[0]; if (!j) return;
      ecran = 'mode'; APX.carrousel.activer(false); APX.mode.ouvrir(j, retour);
    },

    ouvrirVolant: function (jeu) {
      ecran = 'volant';
      APX.carrousel.activer(false);
      APX.volant.ouvrir(jeu);
    },

    lancer: function (jeu, volant) {
      ecran = 'lancement';
      APX.volant.fermer(true);
      var c = APX.$('#ecran-carrousel');
      c.style.opacity = 0;
      APX.lancement.demarrer(jeu, volant);
    },

    retourCarrousel: function () {
      ecran = 'carrousel';
      var c = APX.$('#ecran-carrousel');
      c.classList.remove('recule');
      c.style.opacity = '';
      APX.scene.reglerLum(1, 500);
      APX.carrousel.activer(true);
      APX.carrousel.rafraichir();
      APX.app.aides([['← →', 'Choisir'], ['Entrée', 'Valider'], ['Tab', 'Menu'], ['Échap', 'Quitter']]);
    },

    ouvrirMenu: function () {
      ecran = 'menu';
      APX.carrousel.activer(false);
      APX.menu.ouvrir();
    },

    enPiste: function (jeu, volant, message) {
      ecran = 'piste';
      APX.piste.afficher(jeu, volant, message);
    }
  };

  // --- Aiguillage des actions vers l'écran actif ----------------------------
  APX.entrees.surAction(function (action) {
    if (questionOuverte()) {
      if (action === 'gauche' || action === 'droite' || action === 'haut' || action === 'bas') { quitterOui = !quitterOui; APX.sons.tick(quitterOui ? 0 : 4); dessinerQuitter(); }
      else if (action === 'valider') repondreQuitter(quitterOui);
      else if (action === 'retour') repondreQuitter(false);
      return;
    }
    if (APX.intro.enCours()) { APX.intro.passer(); return; }
    if (APX.menu.estOuvert()) { APX.menu.action(action); return; }
    if (APX.piste.mode()) { APX.piste.action(action); return; }
    if (APX.lancement.estActif()) { APX.lancement.action(action); return; }
    if (APX.mode && APX.mode.estActif()) { APX.mode.action(action); return; }
    if (APX.volant.estActif()) { APX.volant.action(action); return; }
    if (ecran === 'carrousel') APX.carrousel.action(action);
  });
  // Un clic pendant l'intro la passe aussi
  window.addEventListener('pointerdown', function () { if (APX.intro.enCours()) APX.intro.passer(); });

  // --- Les fonctions que Python appelle (contrat d'interface) --------------
  window.apxgp = {
    onEtape: function (e) { APX.lancement.onEtape(e); },
    onFin: function (f) { APX.lancement.onFin(f); },
    onSessionTerminee: function (s) {
      ecran = 'piste';
      APX.piste.onSessionTerminee(s);
    },
    demanderQuitter: demanderQuitter,
    ouvrirPage: function (onglet) {
      if (ecran !== 'carrousel') { pageVoulue = onglet; return; }
      var j = APX.carrousel.jeux().filter(function (x) { return x.id === 'carriere_f1'; })[0]; if (!j) return;
      APX.app.ouvrirMode(j); APX.mode.allerOnglet(onglet);
    },
    action: function (nom) { APX.entrees.emettre(nom, 'python'); }
  };

  // --- Démarrage ------------------------------------------------------------
  APX.appliquerMouvement();
  if (window.matchMedia) {
    var mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    if (mq.addEventListener) mq.addEventListener('change', APX.appliquerMouvement);
  }
  APX.scene.init(APX.$('#toile-3d'));
  dessinerPastilles();
  horloge();
  setInterval(horloge, 1000);

  // Les 4 questions posées à Python au démarrage
  var donnees = APX.pont.pret.then(function () {
    return Promise.all([
      APX.pont.appeler('lister_jeux'),
      APX.pont.appeler('lister_volants'),
      APX.pont.appeler('dernier_choix'),
      APX.pont.appeler('mode_demo')
    ]);
  }).then(function (r) {
    var jeux = Array.isArray(r[0]) ? r[0] : [];
    var volants = Array.isArray(r[1]) && r[1].length ? r[1] : [{ id: 'fx_pro', nom: 'Ton volant', type: 'formule' }];
    var dernier = r[2] && r[2].jeu_id ? r[2] : null;
    if (!jeux.length) APX.notifier('Aucun jeu reçu du lanceur : vérifie app/config/jeux.json', 6000);
    var depart = dernier ? Math.max(0, jeux.map(function (j) { return j.id; }).indexOf(dernier.jeu_id)) : 0;
    APX.carrousel.construire(jeux, volants, depart);
    APX.volant.configurer(volants, dernier);
    APX.$('#badge-demo').hidden = !r[3];
  });

  // L'intro démarre quand les polices sont chargées ET les shaders compilés
  Promise.all([document.fonts.ready, APX.scene.pret]).then(function () {
    APX.intro.jouer(APX.intro.type(), donnees, function (rapide) {
      APX.carrousel.entrer(rapide);
      ecran = 'carrousel';
      APX.sons.demarrerMusique();
      if (pageVoulue) window.apxgp.ouvrirPage(pageVoulue);
    });
  });
})();
