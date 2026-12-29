/* ==========================================================================
   illustrations.js — Les visuels « faits maison » (SVG générés par le code)
   --------------------------------------------------------------------------
   • artCarte(jeu, motif)  : petite illustration générative en haut de chaque
     carte de jeu (même motif que le fond 3D : soleil, pluie, aurore…).
     Aucune image du jeu, aucun logo : seulement des formes et la teinte.
   • dessinVolant(type)    : silhouette en traits lumineux de la jante
     (FX Pro = jante « formule », 330R = jante ronde GT). Dessins ORIGINAUX,
     schématiques, qui ne reproduisent pas un produit à l'identique.
   • monogramme(jeu)       : 2 à 4 lettres qui représentent le jeu en typo.
   ========================================================================== */
(function () {
  'use strict';

  // Motif d'ambiance par identifiant de jeu (voir scene3d.js).
  // Un jeu inconnu reçoit un motif calculé à partir de son identifiant.
  // Les deux orthographes sont acceptées : « acevo/f125 » (faux backend) et « ac_evo/f1_25 » (vrai backend, jeux.json)
  var MOTIFS = { ac: 0, acc: 1, acevo: 2, ac_evo: 2, carriere_f1: 2, ams2: 3, lmu: 4, f125: 5, f1_25: 5, iracing_arcade: 6 };
  APX.motifDuJeu = function (jeu) {
    if (MOTIFS.hasOwnProperty(jeu.id)) return MOTIFS[jeu.id];
    var h = APX.hasard(jeu.id);
    return Math.floor(h() * 7);
  };

  // Monogramme : dictionnaire pour les jeux connus, sinon les initiales
  var MONOGRAMMES = { ac: 'AC', acc: 'ACC', acevo: 'EVO', ac_evo: 'EVO', carriere_f1: 'F1·M', ams2: 'AMS2', lmu: 'LMU', f125: 'F1', f1_25: 'F1', iracing_arcade: 'iRA' };
  APX.monogramme = function (jeu) {
    if (MONOGRAMMES[jeu.id]) return MONOGRAMMES[jeu.id];
    var mots = String(jeu.nom || jeu.id).split(/\s+/);
    var m = mots.map(function (w) { return /^[A-Z0-9]+$/.test(w) ? w : w.charAt(0).toUpperCase(); }).join('');
    return m.slice(0, 4);
  };

  // ----------------------------------------------------------------------
  // Illustration d'une carte : 300 × 224 « unités » (s'adapte à la carte)
  // ----------------------------------------------------------------------
  APX.artCarte = function (jeu, motif) {
    var t = jeu.couleur_hex || '#38E8FF';
    var id = 'c_' + String(jeu.id).replace(/[^a-z0-9]/gi, '');
    var r = APX.hasard(jeu.id + '_art');
    var H = 132;                 // hauteur de l'horizon dans l'illustration
    var s = [];
    s.push('<svg viewBox="0 0 300 224" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">');
    s.push('<defs>' +
      '<linearGradient id="' + id + 'ciel" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0" stop-color="#05070D"/><stop offset="0.55" stop-color="#0B1220"/>' +
        '<stop offset="0.59" stop-color="' + t + '" stop-opacity="0.55"/><stop offset="0.6" stop-color="#070A14"/><stop offset="1" stop-color="#05070D"/>' +
      '</linearGradient>' +
      '<radialGradient id="' + id + 'halo" cx="0.5" cy="' + (H / 224) + '" r="0.6">' +
        '<stop offset="0" stop-color="' + t + '" stop-opacity="0.55"/><stop offset="1" stop-color="' + t + '" stop-opacity="0"/>' +
      '</radialGradient>' +
      '<filter id="' + id + 'flou" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6"/></filter>' +
      '<filter id="' + id + 'lueur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>' +
    '</defs>');
    s.push('<rect width="300" height="224" fill="url(#' + id + 'ciel)"/>');
    s.push('<rect width="300" height="224" fill="url(#' + id + 'halo)"/>');

    // --- l'élément propre au motif, dans le ciel ---
    if (motif === 0) {            // soleil couchant découpé
      s.push('<circle cx="208" cy="' + (H - 28) + '" r="62" fill="' + t + '" opacity="0.25" filter="url(#' + id + 'flou)"/>');
      s.push('<clipPath id="' + id + 'sol"><rect x="0" y="0" width="300" height="' + H + '"/></clipPath>');
      s.push('<g clip-path="url(#' + id + 'sol)"><circle cx="208" cy="' + (H - 22) + '" r="44" fill="' + t + '"/>');
      for (var b = 0; b < 6; b++) s.push('<rect x="150" y="' + (H - 30 + b * 6.5) + '" width="120" height="' + (1.2 + b * 0.9) + '" fill="#0B1220"/>');
      s.push('</g>');
    } else if (motif === 1) {     // pluie et nuages
      s.push('<ellipse cx="90" cy="' + (H - 40) + '" rx="120" ry="22" fill="' + t + '" opacity="0.18" filter="url(#' + id + 'flou)"/>');
      s.push('<ellipse cx="230" cy="' + (H - 60) + '" rx="90" ry="16" fill="' + t + '" opacity="0.14" filter="url(#' + id + 'flou)"/>');
      for (var p = 0; p < 46; p++) {
        var x = r() * 320 - 10, y = r() * 200, l = 10 + r() * 18;
        s.push('<line x1="' + x.toFixed(1) + '" y1="' + y.toFixed(1) + '" x2="' + (x - l * 0.25).toFixed(1) + '" y2="' + (y + l).toFixed(1) + '" stroke="#CFE6FF" stroke-opacity="' + (0.15 + r() * 0.35).toFixed(2) + '" stroke-width="0.8"/>');
      }
    } else if (motif === 2) {     // aurore
      for (var a = 0; a < 3; a++) {
        var y0 = 34 + a * 18, d = 'M -10 ' + y0;
        for (var k = 0; k <= 8; k++) d += ' Q ' + (k * 40 + 10) + ' ' + (y0 + (r() * 40 - 20)) + ' ' + (k * 40 + 30) + ' ' + (y0 + (r() * 16 - 8));
        s.push('<path d="' + d + '" fill="none" stroke="' + (a === 1 ? '#38E8FF' : t) + '" stroke-width="' + (14 - a * 3) + '" stroke-opacity="' + (0.5 - a * 0.1) + '" filter="url(#' + id + 'flou)"/>');
        s.push('<path d="' + d + '" fill="none" stroke="' + t + '" stroke-width="1" stroke-opacity="0.8"/>');
      }
    } else if (motif === 3) {     // collines
      for (var c = 2; c >= 0; c--) {
        var dd = 'M 0 ' + H, base = H - 16 - c * 10;
        for (var q = 0; q <= 10; q++) dd += ' L ' + (q * 30) + ' ' + (base - Math.abs(Math.sin(q * 0.9 + c * 1.7)) * (18 + c * 6) * (0.6 + r() * 0.4)).toFixed(1);
        dd += ' L 300 ' + H + ' Z';
        s.push('<path d="' + dd + '" fill="#081018" fill-opacity="' + (0.9 - c * 0.15) + '" stroke="' + t + '" stroke-opacity="' + (0.9 - c * 0.25) + '" stroke-width="1.2" filter="url(#' + id + 'lueur)"/>');
      }
    } else if (motif === 4) {     // projecteurs la nuit
      for (var f = 0; f < 14; f++) {
        var fx = r() * 300, fy = H - 6 - r() * 34, fr = 1.2 + r() * 3.2;
        s.push('<circle cx="' + fx.toFixed(1) + '" cy="' + fy.toFixed(1) + '" r="' + (fr * 4).toFixed(1) + '" fill="' + (r() > 0.5 ? t : '#FFE9CF') + '" opacity="0.18" filter="url(#' + id + 'flou)"/>');
        s.push('<circle cx="' + fx.toFixed(1) + '" cy="' + fy.toFixed(1) + '" r="' + fr.toFixed(1) + '" fill="#FFF3E2"/>');
      }
    } else if (motif === 5) {     // ville la nuit
      var xx = 0;
      while (xx < 300) {
        var w = 10 + r() * 18, hh = 10 + Math.pow(r(), 1.8) * 70;
        s.push('<rect x="' + xx.toFixed(1) + '" y="' + (H - hh).toFixed(1) + '" width="' + (w - 1.5).toFixed(1) + '" height="' + hh.toFixed(1) + '" fill="#0A0E18" stroke="' + t + '" stroke-opacity="0.35" stroke-width="0.6"/>');
        for (var fy2 = H - hh + 4; fy2 < H - 3; fy2 += 5) for (var fx2 = xx + 2; fx2 < xx + w - 3; fx2 += 4) if (r() > 0.72) s.push('<rect x="' + fx2.toFixed(1) + '" y="' + fy2.toFixed(1) + '" width="1.6" height="1.6" fill="' + (r() > 0.5 ? '#FFD9A8' : t) + '" opacity="0.9"/>');
        xx += w;
      }
    } else {                      // étoiles et montagnes filaires
      for (var e = 0; e < 40; e++) s.push('<circle cx="' + (r() * 300).toFixed(1) + '" cy="' + (r() * (H - 30)).toFixed(1) + '" r="' + (0.4 + r() * 0.9).toFixed(2) + '" fill="#FFFFFF" opacity="' + (0.3 + r() * 0.7).toFixed(2) + '"/>');
      var m = 'M 0 ' + H;
      for (var n = 0; n <= 6; n++) m += ' L ' + (n * 50 + 25) + ' ' + (H - 20 - r() * 42).toFixed(1) + ' L ' + (n * 50 + 50) + ' ' + H;
      s.push('<path d="' + m + '" fill="#12051C" stroke="' + t + '" stroke-width="1.4" filter="url(#' + id + 'lueur)"/>');
    }

    // --- la piste en perspective (commune à toutes les cartes) ---
    var g = '<g stroke="' + t + '" fill="none" filter="url(#' + id + 'lueur)">';
    for (var i = -7; i <= 7; i++) {
      var bx = 150 + i * 46;
      var route = Math.abs(i) === 2;
      g += '<line x1="150" y1="' + H + '" x2="' + bx + '" y2="224" stroke-width="' + (route ? 1.6 : 0.7) + '" stroke-opacity="' + (route ? 0.95 : 0.4) + '"' + (route ? ' stroke="#9FF4FF"' : '') + '/>';
    }
    for (var j = 1; j <= 7; j++) {
      var yy = H + Math.pow(j / 7, 2.2) * (224 - H);
      g += '<line x1="0" y1="' + yy.toFixed(1) + '" x2="300" y2="' + yy.toFixed(1) + '" stroke-width="0.7" stroke-opacity="' + (0.15 + j * 0.06).toFixed(2) + '"/>';
    }
    g += '</g>';
    s.push(g);
    if (motif === 4) {            // feux arrière rouges sur la piste
      s.push('<line x1="150" y1="' + H + '" x2="104" y2="224" stroke="#FF2B47" stroke-width="2.4" stroke-dasharray="3 9" filter="url(#' + id + 'lueur)"/>');
      s.push('<line x1="150" y1="' + H + '" x2="196" y2="224" stroke="#FF2B47" stroke-width="2.4" stroke-dasharray="3 9" stroke-dashoffset="6" filter="url(#' + id + 'lueur)"/>');
    }
    s.push('<line x1="0" y1="' + H + '" x2="300" y2="' + H + '" stroke="#E9FCFF" stroke-width="1" opacity="0.9"/>');
    s.push('</svg>');
    return s.join('');
  };

  // ----------------------------------------------------------------------
  // Silhouettes des jantes (traits lumineux), viewBox 400 × 300
  // ----------------------------------------------------------------------
  APX.dessinVolant = function (type) {
    if (type === 'formule' || type === 'fx_pro') {
      var leds = '';
      for (var i = 0; i < 12; i++) leds += '<circle class="point" cx="' + (148 + i * 9.5) + '" cy="74" r="2.6"/>';
      return '<svg viewBox="0 0 400 300" xmlns="http://www.w3.org/2000/svg">' +
        // palettes derrière la jante
        '<path class="trait-fin" d="M 92 70 L 64 22 Q 60 14 68 12 L 104 10"/>' +
        '<path class="trait-fin" d="M 308 70 L 336 22 Q 340 14 332 12 L 296 10"/>' +
        // contour de la jante formule (poignées et échancrures en bas)
        '<path class="trait" d="M 78 58 L 322 58 Q 352 58 360 84 L 380 196 Q 386 240 350 246 L 302 246 Q 286 246 279 233 L 263 206 L 137 206 L 121 233 Q 114 246 98 246 L 50 246 Q 14 240 20 196 L 40 84 Q 48 58 78 58 Z"/>' +
        // relief des poignées
        '<path class="trait-fin" d="M 54 96 L 40 196 Q 38 222 60 226 L 92 226"/>' +
        '<path class="trait-fin" d="M 346 96 L 360 196 Q 362 222 340 226 L 308 226"/>' +
        // écran central
        '<rect class="trait" x="152" y="88" width="96" height="54" rx="7"/>' +
        '<path class="trait-fin" d="M 164 128 L 186 128 M 214 128 L 236 128 M 200 100 L 200 116"/>' +
        leds +
        // boutons et molettes
        '<circle class="trait" cx="112" cy="104" r="9"/><circle class="trait" cx="112" cy="134" r="9"/><circle class="trait" cx="128" cy="166" r="9"/>' +
        '<circle class="trait" cx="288" cy="104" r="9"/><circle class="trait" cx="288" cy="134" r="9"/><circle class="trait" cx="272" cy="166" r="9"/>' +
        '<circle class="trait" cx="172" cy="174" r="15"/><circle class="trait-fin" cx="172" cy="174" r="7"/>' +
        '<circle class="trait" cx="228" cy="174" r="15"/><circle class="trait-fin" cx="228" cy="174" r="7"/>' +
        '</svg>';
    }
    // Jante ronde GT (330R)
    return '<svg viewBox="0 0 400 300" xmlns="http://www.w3.org/2000/svg">' +
      '<circle class="trait" cx="200" cy="150" r="134"/>' +
      '<circle class="trait-fin" cx="200" cy="150" r="114"/>' +
      // repère de centre à midi
      '<rect class="trait" x="193" y="14" width="14" height="22" rx="2"/>' +
      // branches gauche, droite et basse
      '<path class="trait" d="M 87 136 L 142 130 M 87 166 L 142 172"/>' +
      '<path class="trait" d="M 313 136 L 258 130 M 313 166 L 258 172"/>' +
      '<path class="trait" d="M 184 196 L 178 262 M 216 196 L 222 262"/>' +
      // moyeu
      '<rect class="trait" x="142" y="112" width="116" height="84" rx="30"/>' +
      '<circle class="point" cx="166" cy="136" r="5"/><circle class="point" cx="166" cy="160" r="5"/>' +
      '<circle class="point" cx="234" cy="136" r="5"/><circle class="point" cx="234" cy="160" r="5"/>' +
      '<circle class="trait-fin" cx="200" cy="148" r="16"/>' +
      // grip texturé
      '<path class="trait-fin" d="M 72 96 Q 64 150 72 204 M 328 96 Q 336 150 328 204"/>' +
      '</svg>';
  };
})();
