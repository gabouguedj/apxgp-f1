
(function () {
  'use strict';

  var ecouteurs = [];
  var enPause = false;
  var REPETITION_PREMIERE = 350, REPETITION_SUIVANTES = 120;
  var DIRECTIONS = { gauche: 1, droite: 1, haut: 1, bas: 1 };

  // Seuil de rotation du volant, en « fraction de la course totale ».
  // [SUGGESTION] 0,035 ≈ 15° si le volant est réglé sur 900° (±450°) :
  // 15 / 450 = 0,033. Réarmement à mi-seuil. Modifiable dans le stockage.
  var SEUIL_ROTATION = APX.stockage.lire('seuil_rotation', 0.035);

  function emettre(action, source) {
    if (enPause && source !== 'clavier' && action !== 'retour' && action !== 'valider') return;
    ecouteurs.forEach(function (fn) { fn(action, source); });
  }

  // ---------------------------------------------------------------- CLAVIER
  var TOUCHES = {
    ArrowLeft: 'gauche', ArrowRight: 'droite', ArrowUp: 'haut', ArrowDown: 'bas',
    Enter: 'valider', NumpadEnter: 'valider', ' ': 'valider',
    Escape: 'retour', Backspace: 'retour',
    q: 'precedent', Q: 'precedent', e: 'suivant', E: 'suivant',
    Tab: 'menu'
  };
  var appuiClavier = {};   // touche → instant du 1er appui / dernière répétition
  window.addEventListener('keydown', function (ev) {
    if (apprentissage && apprentissage.clavier(ev)) { ev.preventDefault(); return; }
    var action = TOUCHES[ev.key];
    if (!action) return;
    ev.preventDefault();
    document.body.classList.add('sans-souris');
    document.body.classList.remove('mode-manette');
    var maintenant = performance.now();
    if (ev.repeat) {
      // Répétition maison : 350 ms puis 120 ms, seulement pour les directions
      if (!DIRECTIONS[action]) return;
      var a = appuiClavier[ev.key];
      if (!a) return;
      var attente = a.repetitions === 0 ? REPETITION_PREMIERE : REPETITION_SUIVANTES;
      if (maintenant - a.dernier < attente) return;
      a.dernier = maintenant; a.repetitions++;
    } else {
      appuiClavier[ev.key] = { dernier: maintenant, repetitions: 0 };
    }
    emettre(action, 'clavier');
  });
  window.addEventListener('keyup', function (ev) { delete appuiClavier[ev.key]; });
  window.addEventListener('mousemove', function () {
    document.body.classList.remove('sans-souris');
    document.body.classList.remove('mode-manette');
  }, { passive: true });

  // ---------------------------------------------------------------- MANETTE
  var BOUTONS_STANDARD = { 12: 'haut', 13: 'bas', 14: 'gauche', 15: 'droite', 0: 'valider', 1: 'retour', 4: 'precedent', 5: 'suivant', 9: 'menu' };
  var etatManettes = {};   // index → { actions maintenues, axes armés }
  var boucleActive = false;

  function presse(b) { return b && (b.pressed || b.value > 0.5); }

  // Lit l'état « appuyé ou non » de chaque action pour une manette
  function lireActions(pad) {
    var actifs = {};
    if (pad.mapping === 'standard') {
      Object.keys(BOUTONS_STANDARD).forEach(function (i) { if (presse(pad.buttons[i])) actifs[BOUTONS_STANDARD[i]] = true; });
      // Stick gauche aussi
      if (pad.axes[0] < -0.6) actifs.gauche = true;
      if (pad.axes[0] > 0.6) actifs.droite = true;
      if (pad.axes[1] < -0.6) actifs.haut = true;
      if (pad.axes[1] > 0.6) actifs.bas = true;
    }
    // Boutons appris (volant ou toute autre manette)
    var appris = APX.stockage.lire('boutons_volant', {})[pad.id];
    if (appris) {
      var et = etatManettes[pad.index];
      Object.keys(appris).forEach(function (action) {
        var r = appris[action];
        if (r.type === 'bouton' && presse(pad.buttons[r.index])) actifs[action] = true;
        if (r.type === 'axe') {
          var v = (pad.axes[r.index] - r.centre) * r.signe;
          var cle = 'axe_' + action;
          // Hystérésis : on déclenche au seuil, on réarme sous la moitié du seuil
          if (v > SEUIL_ROTATION) { if (et[cle] !== 'tenu') { et[cle] = 'tenu'; actifs[action] = 'impulsion'; } }
          else if (v < SEUIL_ROTATION / 2) et[cle] = 'libre';
        }
      });
    }
    return actifs;
  }

  function boucleManette() {
    if (!boucleActive) return;
    var pads = navigator.getGamepads ? navigator.getGamepads() : [];
    var maintenant = performance.now();
    for (var i = 0; i < pads.length; i++) {
      var pad = pads[i];
      if (!pad) continue;
      if (!etatManettes[pad.index]) etatManettes[pad.index] = { tenues: {} };
      var et = etatManettes[pad.index];
      if (apprentissage) { apprentissage.manette(pad); continue; }
      if (enPause) continue;
      var actifs = lireActions(pad);
      Object.keys(actifs).forEach(function (action) {
        if (actifs[action] === 'impulsion') { emettre(action, 'volant'); return; }
        var t = et.tenues[action];
        if (!t) {
          et.tenues[action] = { depuis: maintenant, dernier: maintenant, repetitions: 0 };
          document.body.classList.add('sans-souris', 'mode-manette');
          emettre(action, 'manette');
        } else if (DIRECTIONS[action]) {
          var attente = t.repetitions === 0 ? REPETITION_PREMIERE : REPETITION_SUIVANTES;
          if (maintenant - t.dernier >= attente) { t.dernier = maintenant; t.repetitions++; emettre(action, 'manette'); }
        }
      });
      Object.keys(et.tenues).forEach(function (action) { if (!actifs[action]) delete et.tenues[action]; });
    }
    requestAnimationFrame(boucleManette);
  }
  function verifierManettes() {
    var pads = navigator.getGamepads ? Array.from(navigator.getGamepads()).filter(Boolean) : [];
    if (pads.length && !boucleActive) { boucleActive = true; requestAnimationFrame(boucleManette); }
    if (!pads.length) boucleActive = false;
  }
  window.addEventListener('gamepadconnected', function (ev) {
    console.info('[entrees] manette branchée : ' + ev.gamepad.id + ' (disposition : ' + (ev.gamepad.mapping || 'non standard') + ')');
    verifierManettes();
  });
  window.addEventListener('gamepaddisconnected', verifierManettes);

  // ----------------------------------------------------- APPRENTISSAGE VOLANT
  var apprentissage = null;
  var ETAPES_APPRENTISSAGE = [
    { action: 'valider', texte: 'Appuie sur le bouton qui servira à <b>VALIDER</b>' },
    { action: 'retour', texte: 'Appuie sur le bouton qui servira de <b>RETOUR</b>' },
    { action: 'gauche', texte: 'Pour aller <b>À GAUCHE</b> : appuie sur un bouton ou tourne le volant vers la gauche' },
    { action: 'droite', texte: 'Pour aller <b>À DROITE</b> : appuie sur un bouton ou tourne le volant vers la droite' },
    { action: 'menu', texte: 'Appuie sur le bouton qui ouvrira le <b>MENU</b>' }
  ];

  function lancerApprentissage(quandFini) {
    var ecran = APX.$('#ecran-apprendre');
    var consigne = APX.$('#apprendre-consigne');
    var detail = APX.$('#apprendre-detail');
    var progres = APX.$('#apprendre-progres');
    var resultats = {};       // id de l'appareil → { action: réglage }
    var etape = 0;
    var references = {};      // état de départ des boutons et axes, par appareil
    var attenteRelache = false;

    function afficher() {
      var e = ETAPES_APPRENTISSAGE[etape];
      consigne.innerHTML = e.texte;
      detail.innerHTML = 'Entrée au clavier : passer cette étape · Échap : abandonner<br><span class="mono" style="color:var(--t3)">' +
        (navigator.getGamepads ? Array.from(navigator.getGamepads()).filter(Boolean).length : 0) + ' appareil(s) de jeu visible(s)</span>';
      progres.innerHTML = ETAPES_APPRENTISSAGE.map(function (x, i) { return '<i class="' + (i < etape ? 'fait' : i === etape ? 'actuel' : '') + '"></i>'; }).join('');
    }
    function suivant() {
      etape++;
      APX.sons.confirmer(etape);
      if (etape >= ETAPES_APPRENTISSAGE.length) return terminer(true);
      attenteRelache = true;
      afficher();
    }
    function terminer(sauver) {
      apprentissage = null;
      ecran.classList.remove('actif');
      if (sauver) {
        var tout = APX.stockage.lire('boutons_volant', {});
        Object.keys(resultats).forEach(function (id) { tout[id] = Object.assign(tout[id] || {}, resultats[id]); });
        APX.stockage.ecrire('boutons_volant', tout);
        APX.notifier(Object.keys(resultats).length ? 'Boutons du volant enregistrés' : 'Aucun bouton enregistré');
      } else {
        APX.notifier('Apprentissage abandonné');
      }
      verifierManettes();
      if (quandFini) quandFini();
    }

    apprentissage = {
      clavier: function (ev) {
        if (ev.key === 'Escape') { APX.sons.back(); terminer(false); return true; }
        if (ev.key === 'Enter') { suivant(); return true; }
        return true;   // les autres touches sont ignorées pendant l'apprentissage
      },
      manette: function (pad) {
        var ref = references[pad.id];
        if (!ref) { references[pad.id] = { axes: pad.axes.slice(), boutons: pad.buttons.map(presse) }; return; }
        var unAppui = pad.buttons.some(presse);
        var axeBouge = pad.axes.some(function (v, i) { return Math.abs(v - ref.axes[i]) > 0.06; });
        if (attenteRelache) { if (!unAppui && !axeBouge) attenteRelache = false; return; }
        var action = ETAPES_APPRENTISSAGE[etape].action;
        // Un bouton vient d'être appuyé (et ne l'était pas au départ) ?
        for (var b = 0; b < pad.buttons.length; b++) {
          if (presse(pad.buttons[b]) && !ref.boutons[b]) {
            (resultats[pad.id] = resultats[pad.id] || {})[action] = { type: 'bouton', index: b };
            return suivant();
          }
        }
        // Un axe a bougé nettement (rotation du volant) ? Seulement pour gauche/droite
        if (action === 'gauche' || action === 'droite') {
          for (var a = 0; a < pad.axes.length; a++) {
            var ecart = pad.axes[a] - ref.axes[a];
            if (Math.abs(ecart) > 0.06) {
              (resultats[pad.id] = resultats[pad.id] || {})[action] = { type: 'axe', index: a, signe: ecart > 0 ? 1 : -1, centre: ref.axes[a] };
              return suivant();
            }
          }
        }
      }
    };
    ecran.classList.add('actif');
    afficher();
    // On s'assure que la boucle manette tourne pendant l'apprentissage
    boucleActive = true;
    requestAnimationFrame(boucleManette);
  }

  APX.entrees = {
    surAction: function (fn) { ecouteurs.push(fn); },
    // Pause : pendant le jeu, on arrête de lire la manette (seuls Entrée/Échap
    // au clavier restent actifs sur l'écran « en piste »)
    pause: function (oui) { enPause = !!oui; if (!oui) verifierManettes(); },
    apprendre: lancerApprentissage,
    apprentissageTouche: function (k) { if (apprentissage) apprentissage.clavier({ key: k }); },
    emettre: emettre
  };
  document.addEventListener('click', function (ev) { var b = ev.target.closest && ev.target.closest('[data-appr]'); if (b) APX.entrees.apprentissageTouche(b.dataset.appr); });
  verifierManettes();
})();
