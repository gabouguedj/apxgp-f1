
(function () {
  'use strict';

  var ETAPES = [
    { id: 'controle', titre: 'Contrôle avant départ', detail: 'Version du jeu, EvoForge, séance' },
    { id: 'jeu',      titre: 'Lancement du jeu',  detail: '' }
  ];
  var STATUTS = { attente: 'En attente', en_cours: 'En cours', ok: 'OK', echec: 'Échec', ignore: 'Ignorée' };

  var actif = false;          // l'écran est-il affiché ?
  var annule = false;
  var jeu = null, volant = null;
  var etats = {};             // etape → statut
  var debuts = {};            // etape → instant où elle a commencé
  var durees = {};            // etape → durée finale (s)
  var minuterieChrono = null;
  var modeActions = null;     // null | 'echec' | 'fin_ko'
  var etapeEnEchec = null;
  var focusAction = 0;
  var boutons = [];
  var nbOk = 0;

  function ligne(etape) { return APX.$('.ligne-etape[data-id="' + etape + '"]'); }
  function feu(etape) { return APX.$('.feu[data-id="' + etape + '"]'); }

  function construire() {
    APX.$('#rampe-feux').innerHTML = ETAPES.map(function (e) {
      return '<div class="feu" data-id="' + e.id + '" data-etat="attente"><div class="allume"></div><div class="reflet-feu"></div></div>';
    }).join('');
    APX.$('#rampe-feux').classList.remove('extinction');
    APX.$('#checklist').innerHTML = ETAPES.map(function (e) {
      var detail = e.id === 'jeu' ? jeu.nom : e.detail;
      return '<div class="ligne-etape" data-id="' + e.id + '" data-etat="attente">' +
        '<div class="icone"><svg viewBox="0 0 40 40">' +
          '<circle class="anneau" cx="20" cy="20" r="16"/>' +
          '<circle class="arc" cx="20" cy="20" r="16" pathLength="122"/>' +
          '<path class="coche" d="M 12.5 20.5 L 18 26 L 28 14.5" pathLength="30"/>' +
          '<path class="croix" d="M 14 14 L 26 26 M 26 14 L 14 26"/>' +
          '<path class="tiret" d="M 13 20 L 27 20"/>' +
        '</svg></div>' +
        '<div class="titre-etape">' + APX.texte(e.titre) + '<small>' + APX.texte(detail) + '</small></div>' +
        '<div class="statut">' + STATUTS.attente + '</div>' +
        '<div class="chrono mono">—</div>' +
      '</div>';
    }).join('');
  }

  // Format « 1,8 s » (virgule française)
  function secondes(s) { return s.toFixed(1).replace('.', ',') + ' s'; }

  function majChronos() {
    var maintenant = performance.now();
    ETAPES.forEach(function (e) {
      var el = ligne(e.id);
      if (!el) return;
      var c = el.querySelector('.chrono');
      if (etats[e.id] === 'en_cours' && debuts[e.id]) c.textContent = secondes((maintenant - debuts[e.id]) / 1000);
      else if (durees[e.id] != null) c.textContent = secondes(durees[e.id]);
    });
  }

  // --- La barre d'actions (échec, ou fin sans succès) ---------------------
  function montrerActions(mode) {
    modeActions = mode;
    var barre = APX.$('#actions-echec');
    if (mode === 'echec') {
      barre.innerHTML =
        '<button class="bouton" data-action="reessayer">Réessayer</button>' +
        '<button class="bouton attention" data-action="ignorer">Ignorer l’étape</button>' +
        '<button class="bouton danger" data-action="annuler">Annuler</button>';
    } else {
      barre.innerHTML = '<button class="bouton" data-action="retour">Retour au lanceur</button>';
    }
    boutons = APX.$$('button', barre);
    boutons.forEach(function (b, i) {
      b.addEventListener('mouseenter', function () { focusBouton(i, true); });
      b.addEventListener('click', function () { focusBouton(i, false); executer(b.dataset.action); });
    });
    focusBouton(0, false);
    barre.classList.add('visible');
    APX.$('#lancement-aide').style.opacity = 0;
  }
  function cacherActions() {
    modeActions = null;
    APX.$('#actions-echec').classList.remove('visible');
    APX.$('#lancement-aide').style.opacity = '';
  }
  function focusBouton(i, avecSon) {
    i = Math.max(0, Math.min(boutons.length - 1, i));
    if (avecSon && i !== focusAction) APX.sons.tick(i + 2);
    focusAction = i;
    boutons.forEach(function (b, k) { b.classList.toggle('focus', k === i); });
  }

  function executer(action) {
    if (action === 'reessayer') {
      APX.sons.select();
      APX.pont.appeler('reessayer_etape', etapeEnEchec).then(function (r) {
        if (r && r.ok === false) return;           // refus : le message est déjà affiché
        cacherActions();
      });
    } else if (action === 'ignorer') {
      APX.sons.select();
      APX.pont.appeler('ignorer_etape', etapeEnEchec).then(function (r) {
        if (r && r.ok === false) return;
        cacherActions();
      });
    } else if (action === 'annuler') {
      annulerLancement();
    } else if (action === 'retour') {
      APX.sons.back();
      quitterEcran();
    }
  }

  function annulerLancement() {
    APX.sons.back();
    annule = true;
    APX.pont.appeler('annuler');
    APX.notifier('Lancement annulé');
    quitterEcran();
  }

  function quitterEcran() {
    actif = false;
    clearInterval(minuterieChrono);
    cacherActions();
    var ecran = APX.$('#ecran-lancement');
    APX.anim(ecran, [{ opacity: 1 }, { opacity: 0 }], { duration: 280, easing: APX.courbes.p2In, commit: false }).then(function () {
      ecran.classList.remove('actif');
    });
    APX.scene.reglerVitesse(0.12, 900);
    APX.scene.reglerWarp(0, 400);
    APX.app.retourCarrousel();
  }

  // --- Fin réussie : extinction des feux, traînée, flash, fondu ----------
  function sequenceFinale(message) {
    var C = APX.courbes;
    clearInterval(minuterieChrono);
    APX.attendre(380).then(function () {
      if (!actif) return;
      APX.$('#rampe-feux').classList.add('extinction');     // « lights out »
      APX.sons.whoosh();
      APX.sons.eteindreMusique(1500);
      APX.scene.reglerWarp(1, 250);
      APX.scene.reglerVitesse(3.5, 500);
      return APX.anim(APX.$('#trainee'), [{ transform: 'translateX(-140vw)', opacity: 1 }, { transform: 'translateX(100vw)', opacity: 1 }], { duration: 500, easing: C.expoIn, commit: false });
    }).then(function () {
      if (!actif) return;
      return APX.anim(APX.$('#flash'), [{ opacity: 0 }, { opacity: 1, offset: 0.25 }, { opacity: 0 }], { duration: 120, easing: C.p1Out, commit: false });
    }).then(function () {
      if (!actif) return;
      return APX.anim(APX.$('#rideau'), [{ opacity: 0 }, { opacity: 1 }], { duration: 400, easing: C.p2In });
    }).then(function () {
      if (!actif) return;
      actif = false;
      APX.$('#ecran-lancement').classList.remove('actif');
      APX.app.enPiste(jeu, volant, message);
    });
  }

  APX.lancement = {
    demarrer: function (j, v) {
      jeu = j; volant = v;
      actif = true; annule = false;
      etats = {}; debuts = {}; durees = {}; nbOk = 0; etapeEnEchec = null;
      construire();
      cacherActions();
      APX.$('#message-fin').classList.remove('visible');
      APX.$('#actions-echec').style.top = '';
      APX.$('#lancement-jeu').textContent = j.nom;
      APX.$('#lancement-volant').innerHTML = 'Ferrari SF-25';
      var ecran = APX.$('#ecran-lancement');
      ecran.style.opacity = '';
      ecran.classList.add('actif');
      APX.anim(ecran, [{ opacity: 0 }, { opacity: 1 }], { duration: 350, easing: APX.courbes.expoOut, commit: false });
      APX.anim(APX.$('#rampe-feux'), [{ opacity: 0, transform: 'translateX(-50%) translateY(2rem)' }, { opacity: 1, transform: 'translateX(-50%) translateY(0)' }], { duration: 500, delay: 80, easing: APX.courbes.expoOut, fill: 'backwards', commit: false });
      APX.anim(APX.$('#checklist'), [{ opacity: 0, transform: 'translateX(-50%) translateY(2rem)' }, { opacity: 1, transform: 'translateX(-50%) translateY(0)' }], { duration: 500, delay: 160, easing: APX.courbes.expoOut, fill: 'backwards', commit: false });
      APX.scene.reglerLum(0.85, 500);
      APX.scene.reglerVitesse(0.32, 1200);
      APX.app.aides([]);
      minuterieChrono = setInterval(majChronos, 100);
      APX.pont.appeler('lancer_sequence', j.id, v.id).then(function (r) {
        if (!r || r.ok === false) {
          // Refus (message déjà affiché par le pont) → retour au carrousel
          APX.sons.erreur();
          annule = true;
          quitterEcran();
        }
      });
    },

    estActif: function () { return actif; },

    // Python → JS : une étape change d'état
    onEtape: function (e) {
      if (!actif || !e || !e.etape) return;
      var el = ligne(e.etape), lampe = feu(e.etape);
      if (!el) { console.warn('[lancement] étape inconnue :', e.etape); return; }
      var precedent = etats[e.etape];
      etats[e.etape] = e.statut;
      el.dataset.etat = e.statut;
      lampe.dataset.etat = e.statut;
      el.querySelector('.statut').textContent = STATUTS[e.statut] || e.statut;
      if (e.message) el.querySelector('small').textContent = e.message;
      APX.app.majPeripherique(e.etape, e.statut);
      var numero = ETAPES.map(function (x) { return x.id; }).indexOf(e.etape);

      if (e.statut === 'en_cours') {
        debuts[e.etape] = performance.now();
        delete durees[e.etape];
        if (precedent === 'echec') cacherActions();
      } else {
        if (debuts[e.etape]) durees[e.etape] = (performance.now() - debuts[e.etape]) / 1000;
      }
      if (e.statut === 'ok') {
        nbOk++;
        APX.sons.confirmer(numero);
        APX.sons.feu();
        APX.scene.reglerVitesse(0.32 + nbOk * 0.18, 700);
        APX.scene.pousser(0.6, 450);
      } else if (e.statut === 'echec') {
        etapeEnEchec = e.etape;
        APX.sons.erreur();
        // Secousse horizontale ±6 px, 3 allers-retours, 300 ms (A16)
        APX.anim(el, [{ transform: 'translateX(0)' }, { transform: 'translateX(-6px)' }, { transform: 'translateX(6px)' }, { transform: 'translateX(-6px)' },
          { transform: 'translateX(6px)' }, { transform: 'translateX(-6px)' }, { transform: 'translateX(0)' }], { duration: 300, easing: APX.courbes.p1InOut, commit: false });
        APX.scene.reglerVitesse(0.08, 500);
        montrerActions('echec');
      } else if (e.statut === 'ignore') {
        APX.sons.back();
        if (etapeEnEchec === e.etape) cacherActions();
      }
      majChronos();
    },

    // Python → JS : la séquence est terminée
    onFin: function (f) {
      if (!actif || annule) return;
      f = f || {};
      if (f.ok) {
        var derniers = APX.stockage.lire('derniers_lancements', {});
        derniers[jeu.id] = new Date().toISOString();
        APX.stockage.ecrire('derniers_lancements', derniers);
        cacherActions();
        sequenceFinale(f.message);
      } else {
        // Fin sans succès (ex. étape « jeu » ignorée) : message + retour
        clearInterval(minuterieChrono);
        APX.sons.erreur();
        APX.scene.reglerVitesse(0.08, 600);
        var m = APX.$('#message-fin');
        m.textContent = f.message || 'La séquence s’est arrêtée.';
        m.classList.add('visible');
        APX.$('#actions-echec').style.top = '72rem';
        montrerActions('fin_ko');
      }
    },

    action: function (a) {
      if (!actif) return;
      if (modeActions) {
        if (a === 'gauche' || a === 'haut') focusBouton(focusAction - 1, true);
        else if (a === 'droite' || a === 'bas') focusBouton(focusAction + 1, true);
        else if (a === 'valider') executer(boutons[focusAction].dataset.action);
        else if (a === 'retour') { if (modeActions === 'echec') annulerLancement(); else executer('retour'); }
        return;
      }
      if (a === 'retour') annulerLancement();
    }
  };
})();
