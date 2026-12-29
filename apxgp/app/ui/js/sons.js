
(function () {
  'use strict';

  function db(x) { return Math.pow(10, x / 20); }

  var ctx = null;          // le « moteur » audio du navigateur (un seul)
  var sortie = null;       // volume général
  var busEffets = null;    // volume des effets d'interface
  var busMusique = null;   // volume de la musique (baissé pendant les effets)
  var bruit = null;        // 2 secondes de bruit blanc, fabriquées une fois
  var howl = null;         // la musique intro.mp3 si elle existe (Howler)
  var musiqueFichier = false;  // vrai si intro.mp3 a été trouvée
  var ambiance = null;     // le fond sonore synthétique (si pas de fichier)
  var VOLUME_MUSIQUE = db(-6);
  // Le navigateur refuse de démarrer l'audio avant un geste de l'utilisateur
  // (et l'écrit dans la console). On attend donc ce premier geste, SAUF si la
  // avec l'option --autoplay-policy=no-user-gesture-required (voir rapport).
  var gesteRecu = APX.param('autoplay') === '1';
  var musiqueEnAttente = false;

  function reglage(nom, defaut) { return APX.stockage.lire(nom, defaut); }

  // --- Création du moteur audio (une seule fois) ---------------------------
  function preparer() {
    if (ctx) return ctx;
    if (!gesteRecu) return null;          // pas encore le droit de jouer du son
    var Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return null;
    ctx = new Ctx({ latencyHint: 'interactive' });
    sortie = ctx.createGain();
    sortie.gain.value = 0.9;
    // Un « compresseur » doux évite que plusieurs sons ensemble saturent
    var compresseur = ctx.createDynamicsCompressor();
    compresseur.threshold.value = -14;
    compresseur.ratio.value = 4;
    sortie.connect(compresseur).connect(ctx.destination);
    busEffets = ctx.createGain();
    busEffets.gain.value = reglage('sons', true) ? 1 : 0;
    busEffets.connect(sortie);
    busMusique = ctx.createGain();
    busMusique.gain.value = reglage('musique_v2', false) ? VOLUME_MUSIQUE : 0;
    busMusique.connect(sortie);
    // Bruit blanc : des valeurs au hasard entre -1 et 1
    bruit = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
    var d = bruit.getChannelData(0);
    for (var i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    return ctx;
  }

  // Déverrouillage au premier geste (exigence des navigateurs)
  function deverrouiller() {
    gesteRecu = true;
    if (!preparer()) return;
    if (musiqueEnAttente) { musiqueEnAttente = false; APX.sons.demarrerMusique(); }
    if (ctx.state === 'suspended' && !document.hidden && !APX.sons.coupe) ctx.resume();
  }
  ['keydown', 'pointerdown', 'mousedown', 'touchstart'].forEach(function (ev) {
    window.addEventListener(ev, deverrouiller, { capture: true, passive: true });
  });

  // --- Briques de base -------------------------------------------------------
  // Une note : oscillateur + enveloppe (attaque rapide, décroissance)
  function note(opts) {
    if (!preparer() || ctx.state !== 'running') return;
    var t = ctx.currentTime + (opts.retard || 0);
    var osc = ctx.createOscillator();
    var g = ctx.createGain();
    osc.type = opts.forme || 'sine';
    osc.frequency.setValueAtTime(opts.freq, t);
    if (opts.freqFin) osc.frequency.exponentialRampToValueAtTime(opts.freqFin, t + opts.duree);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(opts.volume, t + (opts.attaque || 0.003));
    g.gain.exponentialRampToValueAtTime(0.0001, t + opts.duree);
    var dernier = osc.connect(g);
    if (opts.filtre) {
      var f = ctx.createBiquadFilter();
      f.type = opts.filtre.type; f.frequency.value = opts.filtre.freq; f.Q.value = opts.filtre.q || 0.7;
      dernier = g.connect(f);
    }
    dernier.connect(opts.bus || busEffets);
    osc.start(t);
    osc.stop(t + opts.duree + 0.05);
  }
  // Un souffle de bruit filtré, dont le filtre peut « balayer » les fréquences
  function souffle(opts) {
    if (!preparer() || ctx.state !== 'running') return;
    var t = ctx.currentTime + (opts.retard || 0);
    var src = ctx.createBufferSource();
    src.buffer = bruit;
    src.loop = true;
    var f = ctx.createBiquadFilter();
    f.type = opts.type || 'bandpass';
    f.Q.value = opts.q || 1;
    f.frequency.setValueAtTime(opts.de, t);
    f.frequency.exponentialRampToValueAtTime(opts.a || opts.de, t + opts.duree);
    var g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(opts.volume, t + (opts.attaque || 0.01));
    g.gain.exponentialRampToValueAtTime(0.0001, t + opts.duree);
    src.connect(f).connect(g).connect(opts.bus || busEffets);
    src.start(t, Math.random());
    src.stop(t + opts.duree + 0.05);
  }

  // Gamme de 7 notes (ré majeur pentatonique) : la note du « tick » MONTE
  // selon la position de la carte dans le carrousel (idée Lumines Arise).
  var GAMME = [587.33, 659.25, 739.99, 880.0, 987.77, 1174.66, 1318.51];

  // --- La musique baisse pendant chaque effet de plus de 200 ms ------------
  function baisserMusique(dureeMs) {
    if (!ctx || !busMusique || !reglage('musique_v2', false)) return;
    var t = ctx.currentTime;
    busMusique.gain.cancelScheduledValues(t);
    busMusique.gain.setTargetAtTime(VOLUME_MUSIQUE * db(-8), t, 0.03);
    busMusique.gain.setTargetAtTime(VOLUME_MUSIQUE, t + dureeMs / 1000, 0.25);
    if (howl && musiqueFichier) {
      howl.fade(howl.volume(), VOLUME_MUSIQUE * db(-8), 60);
      setTimeout(function () { if (howl && !APX.sons.coupe) howl.fade(howl.volume(), VOLUME_MUSIQUE, 400); }, dureeMs);
    }
  }

  // ============ Fond sonore synthétique (si intro.mp3 est absente) =========
  // 165 BPM : 1 temps = 364 ms. Accords ré mineur → si bémol → fa → do.
  function creerAmbiance() {
    var BPM = 165, TEMPS = 60 / BPM;
    var ACCORDS = [[73.42, 146.83, 174.61, 220.0], [58.27, 116.54, 146.83, 174.61], [87.31, 130.81, 174.61, 220.0], [65.41, 130.81, 164.81, 196.0]];
    var nappe = ctx.createGain();
    nappe.gain.value = 0;
    var filtre = ctx.createBiquadFilter();
    filtre.type = 'lowpass'; filtre.frequency.value = 520; filtre.Q.value = 3;
    // Un oscillateur très lent fait « respirer » le filtre (0,07 Hz)
    var lfo = ctx.createOscillator(); lfo.frequency.value = 0.07;
    var lfoG = ctx.createGain(); lfoG.gain.value = 260;
    lfo.connect(lfoG).connect(filtre.frequency); lfo.start();
    nappe.connect(filtre).connect(busMusique);
    var oscs = [];
    ACCORDS[0].forEach(function (f, i) {
      [-7, 7].forEach(function (desaccord) {
        var o = ctx.createOscillator();
        o.type = 'sawtooth'; o.frequency.value = f; o.detune.value = desaccord;
        var g = ctx.createGain(); g.gain.value = i === 0 ? 0.09 : 0.05;
        o.connect(g).connect(nappe); o.start();
        oscs.push({ osc: o, index: i });
      });
    });
    var prochain = ctx.currentTime + 0.1, temps = 0, minuterie = null, actif = false;
    function programmer() {
      // On programme les sons qui tombent dans les 150 ms à venir
      while (prochain < ctx.currentTime + 0.15) {
        var mesure = Math.floor(temps / 4);
        if (temps % 8 === 0) {   // changement d'accord toutes les 2 mesures
          var acc = ACCORDS[Math.floor(mesure / 2) % 4];
          oscs.forEach(function (x) { x.osc.frequency.setTargetAtTime(acc[x.index], prochain, 0.08); });
        }
        // Battement grave doux sur chaque temps
        note({ freq: 120, freqFin: 44, duree: 0.2, volume: 0.32, bus: busMusique, retard: prochain - ctx.currentTime });
        // Charleston filtré sur le contretemps
        souffle({ type: 'highpass', de: 7500, duree: 0.045, volume: 0.06, bus: busMusique, retard: prochain + TEMPS / 2 - ctx.currentTime });
        // Basse en croches sur la fondamentale
        var acc2 = ACCORDS[Math.floor(mesure / 2) % 4];
        note({ freq: acc2[0], forme: 'square', duree: 0.16, volume: 0.07, bus: busMusique, filtre: { type: 'lowpass', freq: 380 }, retard: prochain + TEMPS / 2 - ctx.currentTime });
        prochain += TEMPS; temps++;
      }
    }
    return {
      demarrer: function () {
        if (actif) return; actif = true;
        prochain = ctx.currentTime + 0.05;
        nappe.gain.setTargetAtTime(0.5, ctx.currentTime, 1.2);
        minuterie = setInterval(programmer, 40);
      },
      arreter: function () {
        actif = false; clearInterval(minuterie);
        nappe.gain.setTargetAtTime(0, ctx.currentTime, 0.3);
      }
    };
  }

  APX.sons = {
    coupe: false,

    // Démarre la musique : intro.mp3 si présente, sinon le fond synthétique
    demarrerMusique: function () {
      if (!preparer()) { musiqueEnAttente = true; return; }   // on attend le premier geste
      if (!reglage('musique_v2', false)) return;
      // Pas de fichier de musique déclaré (voir audio/musique.js) : on ne tente
      // même pas de le charger (aucune erreur dans la console), fond synthétique.
      if (!window.APX_MUSIQUE_FICHIER || typeof Howl === 'undefined') {
        if (!ambiance) ambiance = creerAmbiance();
        if (!APX.sons.coupe) ambiance.demarrer();
        return;
      }
      if (!howl) {
        howl = new Howl({
          src: [window.APX_MUSIQUE_FICHIER],
          html5: true,            // lecture par <audio> : marche aussi en file://
          loop: true,
          volume: 0,
          onload: function () {
            musiqueFichier = true;
            if (ambiance) ambiance.arreter();
            if (!APX.sons.coupe) { howl.play(); howl.fade(0, VOLUME_MUSIQUE, 1500); }
          },
          onloaderror: function () {
            // Fichier absent : c'est normal tant que TELECHARGER_AUDIO.ps1 n'a pas tourné
            musiqueFichier = false;
            console.info('[sons] audio/intro.mp3 absent : fond sonore synthétique.');
            if (!ambiance) ambiance = creerAmbiance();
            if (!APX.sons.coupe) ambiance.demarrer();
          },
          onplayerror: function () {
            // Lecture refusée (pas encore de geste) : on réessaie au premier geste
            howl.once('unlock', function () { howl.play(); howl.fade(0, VOLUME_MUSIQUE, 1500); });
          }
        });
      } else if (howl && musiqueFichier) {
        if (!howl.playing()) { howl.play(); howl.fade(0, VOLUME_MUSIQUE, 1200); }
      } else if (ambiance) {
        ambiance.demarrer();
      }
    },

    // Éteint la musique en douceur (fin de séquence : 1,5 s)
    eteindreMusique: function (dureeMs) {
      var d = dureeMs || 1500;
      if (howl && musiqueFichier) howl.fade(howl.volume(), 0, d);
      if (ctx && busMusique) busMusique.gain.setTargetAtTime(0, ctx.currentTime, d / 4000);
      setTimeout(function () {
        if (ambiance) ambiance.arreter();
        if (howl) howl.pause();
      }, d + 50);
    },
    retablirMusique: function () {
      if (!ctx) return;
      busMusique.gain.cancelScheduledValues(ctx.currentTime);
      busMusique.gain.setTargetAtTime(reglage('musique_v2', false) ? VOLUME_MUSIQUE : 0, ctx.currentTime, 0.4);
      this.demarrerMusique();
    },
    // Pendant le jeu : TOUT l'audio est arrêté (la machine est pour le jeu)
    couper: function () {
      this.coupe = true;
      this.eteindreMusique(600);
      setTimeout(function () { if (ctx && APX.sons.coupe) ctx.suspend(); }, 700);
    },
    reprendre: function () {
      this.coupe = false;
      if (ctx) ctx.resume();
      this.retablirMusique();
    },
    reglerMusique: function (oui) {
      APX.stockage.ecrire('musique_v2', oui);
      if (oui) this.retablirMusique(); else this.eteindreMusique(400);
    },
    reglerEffets: function (oui) {
      APX.stockage.ecrire('sons', oui);
      if (busEffets) busEffets.gain.value = oui ? 1 : 0;
    },

    // ---------------- Les effets d'interface (doc 05 §2.5) ----------------
    // Focus : petit « tic » de verre dont la note dépend de la position
    tick: function (position) {
      var f = GAMME[Math.max(0, Math.min(GAMME.length - 1, position || 0))];
      f *= 1 + (Math.random() * 0.06 - 0.03);        // ±3 % au hasard
      note({ freq: f, duree: 0.07, volume: db(-18) });
      note({ freq: f * 2, forme: 'triangle', duree: 0.04, volume: db(-26) });
      souffle({ type: 'highpass', de: 6000, duree: 0.012, volume: db(-30) });
    },
    // Sélection (Entrée / A) : deux notes qui montent, −12 dB
    select: function () {
      note({ freq: 880, duree: 0.07, volume: db(-12) });
      note({ freq: 1318.5, duree: 0.09, volume: db(-14), retard: 0.035 });
    },
    // Retour (Échap / B) : une note qui descend, −14 dB
    back: function () {
      note({ freq: 620, freqFin: 360, duree: 0.1, volume: db(-14), forme: 'triangle' });
    },
    // Ouverture du panneau des jantes : souffle qui monte (245 ms)
    ouvrir: function () {
      baisserMusique(300);
      souffle({ de: 350, a: 2600, duree: 0.26, volume: db(-16), q: 1.4, attaque: 0.08 });
      note({ freq: 330, freqFin: 660, duree: 0.25, volume: db(-22), forme: 'sine' });
    },
    // Fermeture du panneau : souffle qui descend (270 ms)
    fermer: function () {
      baisserMusique(300);
      souffle({ de: 2400, a: 300, duree: 0.27, volume: db(-16), q: 1.4, attaque: 0.02 });
    },
    // Étape OK : une cloche, UN TON plus haut à chaque étape (+2 demi-tons)
    confirmer: function (numero) {
      baisserMusique(320);
      var f = 523.25 * Math.pow(2, (2 * (numero || 0)) / 12);
      note({ freq: f, duree: 0.32, volume: db(-11) });
      note({ freq: f * 2.0, duree: 0.22, volume: db(-20) });
      note({ freq: f * 2.76, duree: 0.12, volume: db(-26) });   // partiel « cloche »
    },
    // Un feu de la rampe s'allume : petit choc grave
    feu: function () {
      note({ freq: 150, freqFin: 52, duree: 0.16, volume: db(-9) });
    },
    // Échec : deux notes basses et rugueuses, −10 dB
    erreur: function () {
      note({ freq: 233, duree: 0.08, volume: db(-12), forme: 'square', filtre: { type: 'lowpass', freq: 1400 } });
      note({ freq: 185, duree: 0.11, volume: db(-12), forme: 'square', filtre: { type: 'lowpass', freq: 1400 }, retard: 0.07 });
    },
    // Lancement final : « whoosh » (bruit filtré 200 Hz → 4 kHz en 900 ms)
    // + basse qui descend de 80 à 40 Hz + accord lumineux.
    whoosh: function () {
      baisserMusique(1000);
      souffle({ de: 200, a: 4000, duree: 0.95, volume: db(-7), q: 1.1, attaque: 0.55 });
      note({ freq: 80, freqFin: 40, duree: 0.95, volume: db(-6), attaque: 0.2 });
      [523.25, 659.25, 783.99, 1046.5].forEach(function (f, i) {
        note({ freq: f, duree: 0.6, volume: db(-19), retard: 0.55 + i * 0.012 });
      });
    },
    // Grondement d'ouverture de l'intro : monte jusqu'à −12 dB en 600 ms
    grondement: function (dureeS) {
      if (!preparer() || ctx.state !== 'running') return;
      var d = dureeS || 3;
      souffle({ type: 'lowpass', de: 140, a: 180, duree: d, volume: db(-12), attaque: 0.6 });
      note({ freq: 42, freqFin: 55, duree: d, volume: db(-14), attaque: 0.6 });
    },
    // Petit éclat lumineux (révélation du logo)
    eclat: function () {
      [1174.66, 1760, 2349.3].forEach(function (f, i) {
        note({ freq: f, duree: 0.5, volume: db(-24), retard: i * 0.05 });
      });
    }
  };

  // Fenêtre cachée (jeu au premier plan, réduite…) → on suspend l'audio
  document.addEventListener('visibilitychange', function () {
    if (!ctx) return;
    if (document.hidden) ctx.suspend();
    else if (!APX.sons.coupe) ctx.resume();
  });
})();
