/* ==========================================================================
   scene3d.js — Le fond 3D génératif (Three.js, UNE SEULE toile WebGL)
   --------------------------------------------------------------------------
   Ce que dessine la carte graphique, derrière toute l'interface :
     • un ciel de nuit et une piste en perspective (grille lumineuse qui
       avance vers nous, bords de piste, tirets centraux) ;
     • une « ambiance » différente par jeu (motif génératif, AUCUNE image
       protégée) :  0 soleil couchant découpé (AC) · 1 pluie et nuages (ACC)
                    2 aurore (AC EVO) · 3 collines (AMS2) · 4 projecteurs et
                    feux arrière (LMU) · 5 ville la nuit (F1 25) · 6 étoiles
                    et montagnes filaires (iRacing Arcade) ;
     • des poussières lumineuses et des flous de lumière (« bokeh ») qui
       passent devant (A19).
   Si Python fournit une capture du jeu (champ `fond`), elle est floutée PAR
   LA CARTE GRAPHIQUE (niveaux de détail réduits) et passe sous la grille.

   PERFORMANCE (doc 05 §2.7, budget 6,9 ms par image à 144 Hz) :
     • le fond est calculé à 60 % de la résolution puis agrandi (texte net
       car le HTML est par-dessus, en pleine résolution) ;
     • le rendu s'ARRÊTE quand la fenêtre est cachée et pendant le jeu ;
     • mode « mouvements réduits » : pas de particules, pas de mouvement
       continu ; on ne redessine que lors d'un changement.
   ========================================================================== */
(function () {
  'use strict';

  // ------------------------------------------------------------------------
  // 1. Le programme de la carte graphique (« shader ») pour le fond.
  //    Il est exécuté pour CHAQUE pixel, à chaque image.
  // ------------------------------------------------------------------------
  var SHADER_SOMMETS_FOND = [
    'varying vec2 vUv;',
    'void main() {',
    '  vUv = uv;',
    // Le rectangle couvre directement tout l'écran (pas de caméra)
    '  gl_Position = vec4(position.xy, 0.0, 1.0);',
    '}'
  ].join('\n');

  var SHADER_PIXELS_FOND = [
    'varying vec2 vUv;',
    'uniform vec2 uRes;',          // taille de la toile en pixels
    'uniform float uTemps;',       // secondes écoulées
    'uniform float uAvance;',      // distance parcourue sur la piste
    'uniform vec3 uTeinteA;',      // teinte du jeu affiché
    'uniform vec3 uTeinteB;',      // teinte du jeu suivant (pendant le fondu)
    'uniform float uMotifA;',
    'uniform float uMotifB;',
    'uniform float uMix;',         // 0 = jeu A, 1 = jeu B (fondu enchaîné A8)
    'uniform float uIntro;',       // 0 → 1 : la grille se déploie (intro)
    'uniform float uWarp;',        // 0 → 1 : traînées de vitesse (lancement)
    'uniform float uLum;',         // luminosité générale
    'uniform vec2 uSouris;',       // parallaxe (-1..1)
    'uniform sampler2D uTexA;',
    'uniform sampler2D uTexB;',
    'uniform float uAvecTexA;',
    'uniform float uAvecTexB;',
    'uniform float uZoom;',        // zoom lent de la capture (A9)
    '#define CYAN vec3(0.22, 0.91, 1.0)',
    '#define AMBRE vec3(1.0, 0.48, 0.18)',

    // --- petits outils : hasard, bruit, lignes nettes -----------------------
    'float h21(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }',
    'float h11(float x) { return fract(sin(x * 127.1) * 43758.5453); }',
    'float vbruit(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);',
    '  return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y); }',
    'float fbm(vec2 p) { float v = 0.0; float a = 0.5; for (int i = 0; i < 4; i++) { v += a * vbruit(p); p *= 2.03; a *= 0.5; } return v; }',
    // Ligne fine et anti-crénelée tous les 1 unité de la coordonnée c
    'float ligne(float c, float epaisseur) { float f = abs(fract(c - 0.5) - 0.5); float d = fwidth(c); return 1.0 - smoothstep(epaisseur * d, (epaisseur + 1.5) * d, f); }',

    // --- le CIEL (au-dessus de l'horizon), selon le motif du jeu ----------
    'vec3 ciel(vec2 p, float m, vec3 t) {',
    '  float h = max(p.y, 0.0);',
    '  vec3 c = mix(vec3(0.018, 0.026, 0.05), vec3(0.006, 0.009, 0.02), smoothstep(0.0, 0.5, h));',
    '  c += t * 0.20 * exp(-h * 7.0);',
    '  c += t * 0.50 * exp(-h * 45.0);',
    '  if (m < 0.5) {',                                   // 0 : soleil couchant découpé
    '    vec2 q = p - vec2(0.46, 0.105);',
    '    float r = length(q);',
    '    float disque = smoothstep(0.165, 0.16, r);',
    '    float bandes = step(0.0, sin(p.y * 210.0 - uTemps * 0.8));',
    '    float coupe = mix(1.0, bandes, smoothstep(0.06, -0.06, q.y));',
    '    vec3 soleil = mix(t * 1.25, vec3(1.0, 0.94, 0.78), smoothstep(-0.12, 0.16, q.y));',
    '    c += soleil * disque * coupe * 0.85;',
    '    c += t * 0.32 * exp(-r * 6.0);',
    '  } else if (m < 1.5) {',                            // 1 : nuages bas (la pluie vient après)
    '    float n = fbm(vec2(p.x * 2.5 + uTemps * 0.012, h * 6.0 - uTemps * 0.01));',
    '    c += t * 0.16 * n * smoothstep(0.45, 0.0, h);',
    '  } else if (m < 2.5) {',                            // 2 : aurore
    '    for (int i = 0; i < 3; i++) { float fi = float(i);',
    '      float onde = fbm(vec2(p.x * 1.2 + fi * 3.1, uTemps * 0.03 + fi));',
    '      float centre = 0.15 + 0.07 * fi + (onde - 0.5) * 0.2;',
    '      float rideau = exp(-pow((h - centre) * 9.0, 2.0)) * (0.5 + 0.5 * fbm(vec2(p.x * 14.0 + fi * 7.0, uTemps * 0.08)));',
    '      c += mix(t, CYAN, fi * 0.35) * rideau * (0.42 - fi * 0.08);',
    '    }',
    '  } else if (m < 3.5) {',                            // 3 : collines à l'aube
    '    c += t * 0.22 * exp(-length((p - vec2(-0.3, 0.02)) * vec2(1.0, 2.2)) * 3.0);',
    '    for (int i = 0; i < 3; i++) { float fi = float(i);',
    '      float hy = 0.02 + 0.07 * (1.0 - fi * 0.3) * (0.5 + 0.5 * sin(p.x * (2.0 + fi * 1.3) + fi * 2.0)) * (0.6 + 0.4 * vbruit(vec2(p.x * 4.0 + fi * 10.0, fi)));',
    '      float dedans = smoothstep(hy + 0.002, hy - 0.002, h) * step(0.0008, h);',
    '      c = mix(c, vec3(0.01, 0.018, 0.026) + t * 0.03 * fi, dedans * (0.94 - fi * 0.2));',
    '      c += t * 0.7 * exp(-abs(h - hy) * 320.0) * (0.55 - fi * 0.15) * step(0.0008, h);',
    '    }',
    '  } else if (m < 4.5) {',                            // 4 : projecteurs de circuit la nuit
    '    vec2 g = floor(p * 160.0);',
    '    c += vec3(step(0.996, h21(g)) * 0.5) * smoothstep(0.05, 0.3, h);',
    '    for (int i = 0; i < 16; i++) { float fi = float(i);',
    '      vec2 pos = vec2(h11(fi) * 2.0 - 1.0, 0.012 + h11(fi + 7.3) * 0.09);',
    '      float r = 0.003 + h11(fi + 3.1) * 0.011;',
    '      float d = length(p - pos);',
    '      vec3 coul = mix(vec3(1.0, 0.92, 0.82), t, h11(fi + 1.7) * 0.8);',
    '      c += coul * (smoothstep(r, r * 0.25, d) * 0.85 + exp(-d * 55.0) * 0.22);',
    '    }',
    '  } else if (m < 5.5) {',                            // 5 : ville la nuit
    '    float cel = floor(p.x * 34.0);',
    '    float haut = 0.012 + pow(h11(cel + 0.37), 2.5) * 0.17;',
    '    float bat = step(h, haut) * step(0.0008, h);',
    '    vec2 fen = vec2(fract(p.x * 136.0), fract(h * 170.0));',
    '    float allume = step(0.7, h21(vec2(floor(p.x * 136.0), floor(h * 170.0)))) * step(0.35, fen.x) * step(0.45, fen.y);',
    '    vec3 batc = vec3(0.012, 0.014, 0.026) + mix(vec3(1.0, 0.78, 0.5), t, 0.45) * allume * 0.75;',
    '    c = mix(c, batc, bat);',
    '    c += t * 0.22 * exp(-h * 12.0);',
    '  } else {',                                         // 6 : étoiles et montagnes filaires
    '    vec2 g = floor(p * 170.0);',
    '    float etoile = step(0.994, h21(g)) * (0.55 + 0.45 * sin(uTemps * 2.0 + h21(g + 3.0) * 30.0));',
    '    c += vec3(etoile) * smoothstep(0.03, 0.25, h);',
    '    float tri = abs(fract(p.x * 1.6 + 0.3) - 0.5) * 2.0;',
    '    float mont = 0.015 + (1.0 - tri) * 0.12 * (0.55 + 0.45 * h11(floor(p.x * 1.6 + 0.3)));',
    '    c = mix(c, vec3(0.03, 0.01, 0.05), step(h, mont) * step(0.0008, h) * 0.92);',
    '    c += t * exp(-abs(h - mont) * 420.0) * 0.95 * step(0.0008, h);',
    '  }',
    '  return c;',
    '}',

    // --- le SOL : la piste en perspective ------------------------------------
    'vec3 sol(vec2 p, float m, vec3 t) {',
    '  float d = max(-p.y, 0.0006);',                     // distance sous l'horizon
    '  float z = 0.32 / d;',                              // profondeur sur la piste
    '  float x = (p.x - uSouris.x * 0.05) * z;',          // position latérale
    '  float brume = exp(-z * 0.03);',                    // le loin s'efface
    '  float revele = smoothstep(uIntro * 0.56, uIntro * 0.56 - 0.06, d);',   // intro : la grille se déploie
    '  vec3 c = vec3(0.012, 0.016, 0.03) + t * 0.16 * exp(-d * 9.0);',
    '  float dx = fwidth(x);',
    '  float dansRoute = 1.0 - smoothstep(2.35, 2.45, abs(x));',
    '  float gx = ligne(x * 0.5, 0.5) * (1.0 - dansRoute);',
    '  float gz = ligne(z * 0.5 - uAvance, 0.5);',
    '  float force = m > 5.5 ? 1.0 : 0.5;',
    '  float grille = max(gx, gz * mix(1.0, 0.35, dansRoute));',
    '  float bord = 1.0 - smoothstep(0.0, dx * 2.0 + 0.025, abs(abs(x) - 2.4));',
    '  float tiret = (1.0 - smoothstep(0.0, dx * 1.5 + 0.012, abs(x))) * step(0.55, fract(z * 0.2 - uAvance * 0.4));',
    '  c = mix(c, c * 0.6, dansRoute);',
    '  c += t * grille * force * brume * 0.85 * revele;',
    '  c += mix(t, CYAN, 0.55) * bord * brume * 1.25 * revele;',
    '  c += vec3(0.85) * tiret * brume * 0.45 * revele;',
    '  if (m > 3.5 && m < 4.5) {',                        // LMU : feux arrière qui s'éloignent
    '    float voie = 1.0 - smoothstep(0.0, dx * 2.0 + 0.04, abs(abs(x) - 1.15));',
    '    float decal = x > 0.0 ? 0.5 : 0.0;',
    '    float trace = smoothstep(0.55, 1.0, fract(z * 0.06 - uAvance * 0.9 + decal));',
    '    c += vec3(1.0, 0.12, 0.22) * voie * trace * brume * 1.4 * revele * (1.0 - smoothstep(0.02, 0.08, d));',
    '  }',
    '  if (m > 0.5 && m < 1.5) {',                        // ACC : sol mouillé, reflets
    '    c += t * 0.3 * exp(-d * 5.0) * (0.4 + 0.6 * vbruit(vec2(p.x * 60.0, d * 3.0 - uTemps * 0.2)));',
    '  }',
    '  if (m > 4.5 && m < 5.5) {',                        // F1 : reflets des lumières de la ville
    '    c += mix(vec3(1.0, 0.75, 0.45), t, 0.5) * 0.16 * exp(-d * 22.0) * step(0.75, h21(vec2(floor(p.x * 136.0), 1.0)));',
    '  }',
    '  return c;',
    '}',

    // --- la scène complète pour un jeu --------------------------------------
    'vec3 scene(vec2 p, float m, vec3 t) {',
    '  vec3 c = p.y > 0.0 ? ciel(p, m, t) : sol(p, m, t);',
    '  if (m > 0.5 && m < 1.5) {',                        // ACC : pluie fine
    '    float col = floor(p.x * 150.0);',
    '    float o = h11(col);',
    '    float y = fract(p.y * 0.9 + uTemps * (0.5 + o * 0.5) + o * 10.0);',
    '    float goutte = step(0.9, h11(col + 0.5)) * smoothstep(0.0, 0.12, y) * smoothstep(0.3, 0.12, y);',
    '    float fin = 1.0 - smoothstep(0.08, 0.2, abs(fract(p.x * 150.0) - 0.5));',
    '    c += mix(t, vec3(0.8, 0.9, 1.0), 0.5) * goutte * fin * 0.22;',
    '  }',
    '  return c;',
    '}',

    'void main() {',
    '  vec2 p = (gl_FragCoord.xy - 0.5 * uRes) / uRes.y;',   // centre = (0,0), horizon à y = 0
    '  vec3 cA = vec3(0.0); vec3 cB = vec3(0.0);',
    '  if (uMix < 0.999) cA = scene(p, uMotifA, uTeinteA);',
    '  if (uMix > 0.001) cB = scene(p, uMotifB, uTeinteB);',
    '  vec3 c = mix(cA, cB, uMix);',
    '  vec3 t = mix(uTeinteA, uTeinteB, uMix);',
    // Capture du jeu fournie par Python : floutée par les niveaux de détail
    '  if (uAvecTexA + uAvecTexB > 0.0) {',
    '    vec2 uv = (vUv - 0.5) / uZoom + 0.5;',
    '    vec3 ta = texture2D(uTexA, uv, 4.5).rgb * uAvecTexA;',
    '    vec3 tb = texture2D(uTexB, uv, 4.5).rgb * uAvecTexB;',
    '    float avecTex = mix(uAvecTexA, uAvecTexB, uMix);',
    '    vec3 photo = mix(ta, tb, uMix) * 0.7;',
    '    c = mix(c, photo + c * 0.45, avecTex);',
    '  }',
    // Ligne d'horizon : 1 px de lumière (la « ligne de départ » de l'intro)
    '  c += mix(CYAN, t, 0.3) * exp(-abs(p.y) * 650.0) * 0.9;',
    '  c += mix(CYAN, t, 0.5) * exp(-abs(p.y) * 60.0) * 0.12;',
    // Lancement : traînées de vitesse qui jaillissent du point de fuite
    '  if (uWarp > 0.001) {',
    '    float ang = atan(p.y, p.x);',
    '    float r = length(p);',
    '    float cel = floor(ang * 70.0);',
    '    float v = step(0.72, h11(cel)) * (1.0 - smoothstep(0.1, 0.45, abs(fract(ang * 70.0) - 0.5)));',
    '    float tr = smoothstep(0.0, 0.6, fract(r * 1.4 - uTemps * (1.2 + h11(cel + 1.0) * 1.8) + h11(cel + 2.0)));',
    '    c += mix(vec3(1.0), mix(AMBRE, t, 0.4), h11(cel + 3.0)) * v * tr * smoothstep(0.03, 0.5, r) * uWarp * 0.9;',
    '  }',
    // Vignette, compression douce des lumières fortes, luminosité, tramage anti-bandes
    '  c *= 1.0 - 0.5 * pow(length(p * vec2(0.75, 1.05)), 2.0);',
    '  c = 1.0 - exp(-c * 1.35);',
    '  c *= uLum;',
    '  c += (h21(gl_FragCoord.xy + fract(uTemps)) - 0.5) / 255.0;',
    '  gl_FragColor = vec4(c, 1.0);',
    '}'
  ].join('\n');

  // ------------------------------------------------------------------------
  // 2. Les particules : poussières lumineuses et flous de lumière (A19)
  // ------------------------------------------------------------------------
  var SHADER_SOMMETS_PARTICULES = [
    'attribute vec4 graine;',      // x, y, profondeur de départ, hasard
    'uniform float uTemps;',
    'uniform float uAvance;',
    'uniform float uEchelle;',     // taille en pixels (dépend de la résolution)
    'uniform vec3 uTeinte;',
    'varying vec3 vCouleur;',
    'varying float vAlpha;',
    'varying float vDoux;',
    'void main() {',
    '  float bokeh = step(0.95, graine.w);',              // 5 % de gros flous de lumière
    '  float prof = fract(graine.z - uAvance * 0.045 * (0.6 + graine.w * 0.8));',
    '  float zc = mix(-14.0, -0.6, prof);',
    '  vec3 pos = vec3(graine.x * 9.0 + sin(uTemps * 0.2 + graine.w * 20.0) * 0.15, graine.y * 3.2 + 0.4 + cos(uTemps * 0.17 + graine.w * 9.0) * 0.1, zc);',
    '  gl_Position = projectionMatrix * vec4(pos, 1.0);',
    '  float taille = mix(2.2, 30.0, bokeh) * (0.6 + graine.w * 0.6);',
    '  gl_PointSize = clamp(taille * uEchelle / -zc, 1.0, 140.0);',
    '  float scint = 0.65 + 0.35 * sin(uTemps * 2.5 + graine.w * 60.0);',
    '  vAlpha = smoothstep(0.0, 0.25, prof) * smoothstep(1.0, 0.82, prof) * mix(0.75 * scint, 0.07, bokeh);',
    '  vCouleur = mix(uTeinte, vec3(1.0), fract(graine.w * 7.0) * 0.6);',
    '  vDoux = bokeh;',
    '}'
  ].join('\n');
  var SHADER_PIXELS_PARTICULES = [
    'varying vec3 vCouleur;',
    'varying float vAlpha;',
    'varying float vDoux;',
    'void main() {',
    '  float d = length(gl_PointCoord - 0.5) * 2.0;',
    '  float forme = mix(1.0 - smoothstep(0.0, 1.0, d), smoothstep(1.0, 0.75, d) * (0.6 + 0.4 * d), vDoux);',
    '  gl_FragColor = vec4(vCouleur * forme * vAlpha, 1.0);',
    '}'
  ].join('\n');

  // ------------------------------------------------------------------------
  // 3. Mise en place et boucle de rendu
  // ------------------------------------------------------------------------
  var renderer = null, scene = null, camera = null, matFond = null, matPart = null, points = null;
  var enMarche = false;      // la boucle tourne-t-elle ?
  var arretVoulu = false;    // arrêtée volontairement (pendant le jeu)
  var horloge = 0, dernier = 0, avance = 0;
  var vitesse = 0.12;        // vitesse d'avance sur la piste
  var animations = [];       // petites transitions de valeurs (fondus, etc.)
  var aRedessiner = true;
  var echelle = Math.min(1, Math.max(0.3, parseFloat(APX.param('qualite', '0.6')) || 0.6));
  var compteurFps = { actif: APX.param('fps') === '1', images: 0, depuis: 0 };

  // Fait varier une valeur de `de` à `a` en `ms` millisecondes
  function transition(obtenir, regler, a, ms, courbe) {
    animations = animations.filter(function (x) { return x.regler !== regler; });
    if (!ms || APX.mouvementReduit()) { regler(a); aRedessiner = true; return; }
    animations.push({ de: obtenir(), a: a, debut: performance.now(), duree: ms, regler: regler, courbe: courbe || function (t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; } });
  }
  function uniforme(nom) {
    return {
      obtenir: function () { return matFond.uniforms[nom].value; },
      regler: function (v) { matFond.uniforms[nom].value = v; }
    };
  }

  function redimensionner() {
    if (!renderer) return;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    renderer.setPixelRatio(dpr * echelle);
    renderer.setSize(window.innerWidth, window.innerHeight, false);
    var taille = new THREE.Vector2();
    renderer.getDrawingBufferSize(taille);
    matFond.uniforms.uRes.value.copy(taille);
    matPart.uniforms.uEchelle.value = taille.y / 1080 * 22;
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    aRedessiner = true;
  }

  function image(maintenant) {
    var dt = dernier ? Math.min(0.05, (maintenant - dernier) / 1000) : 0.016;
    dernier = maintenant;
    var reduit = APX.mouvementReduit();
    // Transitions en cours
    var t = performance.now();
    animations = animations.filter(function (x) {
      var k = Math.min(1, (t - x.debut) / x.duree);
      x.regler(x.de + (x.a - x.de) * x.courbe(k));
      return k < 1;
    });
    var bouge = !reduit || animations.length > 0;
    if (!bouge && !aRedessiner) return;   // mode réduit : rien n'a changé → on ne dessine pas
    if (!reduit) {
      horloge += dt;
      avance += vitesse * dt;
      // Zoom lent de la capture 1,05 → 1,10 sur 20 s (A9), en aller-retour
      var cycle = (horloge % 40) / 20;
      matFond.uniforms.uZoom.value = 1.05 + 0.05 * (cycle < 1 ? cycle : 2 - cycle);
    }
    matFond.uniforms.uTemps.value = horloge;
    matFond.uniforms.uAvance.value = avance;
    matPart.uniforms.uTemps.value = horloge;
    matPart.uniforms.uAvance.value = avance;
    points.visible = !reduit;
    renderer.render(scene, camera);
    aRedessiner = false;
    if (compteurFps.actif) {
      compteurFps.images++;
      if (t - compteurFps.depuis > 500) {
        var el = APX.$('#compteur-fps');
        el.style.display = 'block';
        el.textContent = Math.round(compteurFps.images * 1000 / (t - compteurFps.depuis)) + ' i/s · ' + renderer.domElement.width + '×' + renderer.domElement.height;
        compteurFps.images = 0; compteurFps.depuis = t;
      }
    }
  }

  function demarrerBoucle() {
    if (!renderer || enMarche || arretVoulu || document.hidden) return;
    enMarche = true; dernier = 0;
    renderer.setAnimationLoop(image);
  }
  function arreterBoucle() {
    if (!renderer) return;
    enMarche = false;
    renderer.setAnimationLoop(null);
  }

  APX.scene = {
    ok: false,
    pret: Promise.resolve(),   // remplacée dans init() : « shaders compilés »

    init: function (toile) {
      try {
        renderer = new THREE.WebGLRenderer({ canvas: toile, antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false });
      } catch (e) {
        // Pas de WebGL (très rare) : l'interface marche quand même, fond simple
        console.warn('[scene] WebGL indisponible, fond simple utilisé.', e);
        document.body.style.background = 'radial-gradient(120vw 60vh at 50% 50%, #0B1220, #05070D)';
        return false;
      }
      renderer.setClearColor(0x05070D, 1);
      scene = new THREE.Scene();
      camera = new THREE.PerspectiveCamera(55, window.innerWidth / window.innerHeight, 0.1, 50);

      var vide = new THREE.DataTexture(new Uint8Array([5, 7, 13, 255]), 1, 1);
      vide.needsUpdate = true;
      matFond = new THREE.ShaderMaterial({
        vertexShader: SHADER_SOMMETS_FOND,
        fragmentShader: SHADER_PIXELS_FOND,
        depthTest: false,
        depthWrite: false,
        uniforms: {
          uRes: { value: new THREE.Vector2(1, 1) },
          uTemps: { value: 0 }, uAvance: { value: 0 },
          uTeinteA: { value: new THREE.Vector3(0.22, 0.91, 1.0) },
          uTeinteB: { value: new THREE.Vector3(0.22, 0.91, 1.0) },
          uMotifA: { value: 4 }, uMotifB: { value: 4 }, uMix: { value: 0 },
          uIntro: { value: 0 }, uWarp: { value: 0 }, uLum: { value: 1 },
          uSouris: { value: new THREE.Vector2(0, 0) },
          uTexA: { value: vide }, uTexB: { value: vide },
          uAvecTexA: { value: 0 }, uAvecTexB: { value: 0 }, uZoom: { value: 1.05 }
        }
      });
      var fond = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), matFond);
      fond.frustumCulled = false;
      fond.renderOrder = -1;
      scene.add(fond);

      // Particules : 900 points posés au hasard (reproductible)
      var N = 900, hasard = APX.hasard('lumen'), graines = new Float32Array(N * 4), positions = new Float32Array(N * 3);
      for (var i = 0; i < N; i++) {
        graines[i * 4] = hasard() * 2 - 1;
        graines[i * 4 + 1] = hasard() * 2 - 1;
        graines[i * 4 + 2] = hasard();
        graines[i * 4 + 3] = hasard();
      }
      var geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
      geo.setAttribute('graine', new THREE.BufferAttribute(graines, 4));
      matPart = new THREE.ShaderMaterial({
        vertexShader: SHADER_SOMMETS_PARTICULES,
        fragmentShader: SHADER_PIXELS_PARTICULES,
        transparent: true,
        depthTest: false,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        uniforms: {
          uTemps: { value: 0 }, uAvance: { value: 0 }, uEchelle: { value: 20 },
          uTeinte: { value: new THREE.Vector3(0.22, 0.91, 1.0) }
        }
      });
      points = new THREE.Points(geo, matPart);
      points.frustumCulled = false;
      scene.add(points);

      redimensionner();
      window.addEventListener('resize', redimensionner);

      // Compilation des shaders AVANT l'intro : la première compilation peut
      // prendre du temps (Direct3D via ANGLE sous Windows). Si on lançait
      // l'intro tout de suite, ses premières images seraient saccadées.
      // compileAsync utilise la compilation parallèle quand la carte la propose.
      // La toile est rendue « visible à 1 % » pendant la préparation : certains
      // pilotes ne compilent vraiment le shader qu'à la première image AFFICHÉE.
      // Ainsi ce coût tombe avant l'intro, pas au milieu.
      toile.style.opacity = '0.01';
      this.pret = new Promise(function (resoudre) {
        var fini = false;
        function termine() { if (!fini) { fini = true; resoudre(); } }
        var parallele = renderer.extensions && renderer.extensions.has('KHR_parallel_shader_compile');
        var compile;
        if (parallele && renderer.compileAsync) compile = renderer.compileAsync(scene, camera);
        else { renderer.compile(scene, camera); compile = Promise.resolve(); }   // compilation classique
        compile.then(function () {
          renderer.render(scene, camera);           // première image
          requestAnimationFrame(function () { requestAnimationFrame(function () { requestAnimationFrame(termine); }); });
        }).catch(termine);
        setTimeout(termine, 4000);                  // filet de sécurité
      });
      // Fenêtre cachée → plus aucun calcul graphique
      document.addEventListener('visibilitychange', function () {
        if (document.hidden) arreterBoucle(); else demarrerBoucle();
      });
      this.ok = true;
      demarrerBoucle();
      return true;
    },

    // Change l'ambiance : teinte + motif + capture éventuelle (fondu 600 ms, A8)
    changerJeu: function (couleurHex, motif, cheminFond, immediat) {
      if (!this.ok) return;
      var u = matFond.uniforms;
      var rgb = APX.hexVersRgb(couleurHex);
      // Si un fondu est déjà en cours, on « fige » l'état B comme nouveau départ
      if (u.uMix.value > 0.5) {
        u.uTeinteA.value.copy(u.uTeinteB.value); u.uMotifA.value = u.uMotifB.value;
        u.uTexA.value = u.uTexB.value; u.uAvecTexA.value = u.uAvecTexB.value;
      }
      u.uTeinteB.value.set(rgb[0], rgb[1], rgb[2]);
      u.uMotifB.value = motif;
      u.uAvecTexB.value = 0;
      u.uMix.value = 0;
      matPart.uniforms.uTeinte.value.set(rgb[0], rgb[1], rgb[2]);
      if (cheminFond) {
        new THREE.TextureLoader().load(cheminFond, function (tex) {
          tex.colorSpace = THREE.SRGBColorSpace;
          tex.generateMipmaps = true;
          tex.minFilter = THREE.LinearMipmapLinearFilter;
          u.uTexB.value = tex; u.uAvecTexB.value = 1; aRedessiner = true;
        }, undefined, function () { console.info('[scene] capture introuvable : ' + cheminFond + ' (fond génératif)'); });
      }
      var fin = function () {
        // Fin du fondu : B devient A
        u.uTeinteA.value.copy(u.uTeinteB.value); u.uMotifA.value = u.uMotifB.value;
        u.uTexA.value = u.uTexB.value; u.uAvecTexA.value = u.uAvecTexB.value;
        u.uMix.value = 0;
      };
      if (immediat || APX.mouvementReduit()) { fin(); aRedessiner = true; return; }
      var debut = performance.now();
      animations = animations.filter(function (x) { return x.id !== 'mix'; });
      animations.push({ id: 'mix', de: 0, a: 1, debut: debut, duree: 600, regler: function (v) { u.uMix.value = v; if (v >= 1) fin(); }, courbe: function (t) { return 0.5 - Math.cos(Math.PI * t) / 2; } });
      // Petite poussée de vitesse quand on change de jeu
      this.pousser(0.5, 500);
    },

    // Accélération brève (puis retour à la vitesse de croisière)
    pousser: function (supplement, ms) {
      var base = vitesse;
      var croisiere = this.croisiere;
      transition(function () { return vitesse; }, function (v) { vitesse = v; }, base + supplement, ms * 0.3);
      setTimeout(function () { transition(function () { return vitesse; }, function (v) { vitesse = v; }, croisiere, ms); }, ms * 0.3);
    },
    croisiere: 0.12,
    reglerVitesse: function (v, ms) {
      this.croisiere = v;
      transition(function () { return vitesse; }, function (x) { vitesse = x; }, v, ms || 800);
    },
    reglerIntro: function (v, ms) { if (this.ok) { var x = uniforme('uIntro'); transition(x.obtenir, x.regler, v, ms); } },
    reglerWarp: function (v, ms) { if (this.ok) { var x = uniforme('uWarp'); transition(x.obtenir, x.regler, v, ms); } },
    reglerLum: function (v, ms) { if (this.ok) { var x = uniforme('uLum'); transition(x.obtenir, x.regler, v, ms); } },
    reglerSouris: function (x, y) {
      if (!this.ok || APX.mouvementReduit()) return;
      matFond.uniforms.uSouris.value.set(x, y);
    },
    redessiner: function () { aRedessiner = true; },

    // Pendant le jeu : arrêt TOTAL du rendu (0 % de carte graphique pour l'UI)
    arreter: function () { arretVoulu = true; arreterBoucle(); },
    reprendre: function () { arretVoulu = false; aRedessiner = true; demarrerBoucle(); }
  };
})();
