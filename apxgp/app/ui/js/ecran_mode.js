
(function () {
  'use strict';

  var ONGLETS = ['entrainements', 'ecole', 'competences', 'stats', 'analyse', 'coach', 'carte'];
  var SUJETS = [['trajectoires', 'Virages'], ['freinage', 'Freinage'], ['gaz', 'Gaz'],
                ['ers_drs', 'Batterie, DRS'], ['chronos', 'Chronos'], ['rappels', 'Rappels']];
  var BAVARDAGES = [['discret', 'Discret'], ['normal', 'Normal']];
  var DIT_BAVARDAGE = { discret: 'Que l\u2019essentiel : ni rappels, ni batterie, ni compliments.', normal: 'Tout ce que tu coches plus bas.' };
  // la bulle de Marco sur les deux pages où on le voit en grand : elle parle de la page, pas de la prochaine mission
  var DIT_PAGE = { coach: 'Dis-moi ce que tu veux entendre. Je m\u2019adapte dès la phrase d\u2019après.', carte: 'Choisis l\u2019heure et le ciel. On part rouler à Imola, sans objectif.' };
  var METEOS = [['soleil', 'Soleil'], ['nuages', 'Nuages'], ['pluie', 'Pluie']];
  // Lignes de chaque onglet, de haut en bas (« boutons » = la rangée du bas)
  var LIGNES = { coach: ['volume', 'bavardage', 'sujets'], carte: ['heure', 'meteo'] };
  function lignesDe(o) {
    var l = o === 'histoire' ? APX.saison.lignes() : o === 'entrainements' ? (APX.programme ? APX.programme.lignes() : []).concat(APX.entrainement.lignes()) : o === 'analyse' ? APX.pageAnalyse.lignes() : o === 'ecole' ? APX.ecole.lignes() : o === 'competences' ? ['circuits'].concat(chronosDe() ? ['virages_c'] : [], aRevenir().length ? ['chapitres_c'] : [], ['tours']) : o === 'stats' ? (aRevenir().length ? ['chapitres_s'] : []).concat(APX.carteReglage && APX.carteReglage.actif() ? ['reglage'] : []) : LIGNES[o];
    return ['onglets'].concat(l, ['boutons']);
  }

  var jeu = null, actif = false, minuteries = [];
  var onglet = 'entrainements', ligne = 'boutons', choix = 0, sujetIdx = 0, chapIdx = 0, carnet = null;
  var reglages = { volume: 100, bavardage: 'normal', sujets: {} };
  var carte = { minutes: 18 * 60, meteo: 'soleil' };
  var minuterieEcriture = null, auRetour = false, revenirA = 'entrainements', exercice = false;      // revenirA : l'onglet qui montre le résultat de ce qu'on vient de lancer

  function effacerMinuteries() { minuteries.forEach(clearTimeout); minuteries = []; }

  // ---------------------------------------------------------------- focus
  function dessinerFocus() {
    APX.$$('#mode-onglets .onglet').forEach(function (b) {
      b.classList.toggle('choisi', b.dataset.onglet === onglet);
      b.classList.toggle('focus', ligne === 'onglets' && b.dataset.onglet === onglet);
    });
    if (DIT_PAGE[onglet]) APX.$('#mode-bulle-texte').textContent = DIT_PAGE[onglet];
    APX.$('#panneau-mode').classList.toggle('large', onglet !== 'coach' && onglet !== 'carte');          // Marco en grand seulement là où il y a la place
    APX.$$('#mode-droite .mode-vue').forEach(function (v) { v.hidden = v.dataset.vue !== onglet; });
    APX.$$('#mode-droite [data-ligne]').forEach(function (el) { el.classList.toggle('ligne-focus', el.dataset.ligne === ligne); });
    if (APX.carteReglage) APX.carteReglage.focus();
    if (APX.programme) APX.programme.focus(ligne === 'programme');
    APX.$$('#mode-sujets .case').forEach(function (c, k) { c.classList.toggle('focus', ligne === 'sujets' && k === sujetIdx); });
    APX.$$('.revenir').forEach(function (b) { b.classList.toggle('focus', /^chapitres_/.test(ligne) && b.offsetParent && +b.dataset.k === chapIdx); });
    var l = boutons(), un = APX.$('#mode-bouton-marco'); choix = Math.max(0, Math.min(choix, l.length - 1));
    un.hidden = !l.length; if (l.length) { un.firstChild.nodeValue = l[0].texte + ' '; un.classList.toggle('eteint', !!l[0].eteint); }
    var z = APX.$('#mode-boutons-plus'), cle = l.slice(1).map(function (b) { return b.texte; }).join('|');
    if (z.dataset.cle !== cle) {
      z.dataset.cle = cle;
      z.innerHTML = l.slice(1).map(function (b, k) { return '<button type="button" class="bouton" data-k="' + (k + 1) + '">' + APX.texte(b.texte) + '</button>'; }).join('');
      APX.$$('.bouton', z).forEach(function (b) {
        b.addEventListener('mouseenter', function () { if (actif) { ligne = 'boutons'; choix = +b.dataset.k; dessinerFocus(); } });
        b.addEventListener('click', function () { if (actif) { ligne = 'boutons'; choix = +b.dataset.k; dessinerFocus(); valider(); } });
      });
    }
    [un].concat(APX.$$('.bouton', z)).forEach(function (b, k) { b.classList.toggle('focus', ligne === 'boutons' && k === choix); });
  }
  // Les boutons du bas, onglet par onglet : [{texte, fn, eteint}] ; le premier est le gros bouton
  function boutons() {
    if (onglet === 'histoire') return APX.saison.boutons().concat(APX.programme && APX.programme.pret() && APX.saison.boutons().length < 6 ? [{ texte: 'Ton programme', fn: function () { APX.sons.select(); changerOnglet('entrainements', false); allerLigne('programme'); } }] : []);
    if (onglet === 'entrainements') return APX.entrainement.boutons();
    if (onglet === 'analyse') return APX.pageAnalyse.boutons();
    if (onglet === 'ecole') return APX.ecole.boutons();
    if (onglet === 'carte') return [{ texte: 'Lancer à la carte', fn: lancerCarte }];
    return [{ texte: 'S\u2019entraîner', fn: function () { APX.sons.select(); changerOnglet('entrainements', false); allerLigne('boutons'); } }];
  }
  function allerLigne(l) { if (l && lignesDe(onglet).indexOf(l) >= 0) ligne = l; else if (lignesDe(onglet).indexOf(ligne) < 0) ligne = 'boutons'; if (l === 'boutons') choix = 0; dessinerFocus(); }

  function changerOnglet(nom, son) {
    if (ONGLETS.indexOf(nom) < 0 || nom === onglet) return;
    if (nom === 'analyse' && APX.$('#mode-onglets [data-onglet="analyse"]').hidden) { if (onglet === 'stats') nom = 'coach'; else nom = 'stats'; }
    onglet = nom; APX.$$('kp-medaille').forEach(function (e) { e.remove(); });      // la médaille en vol ne reste pas au-dessus d'un autre onglet
    if (lignesDe(onglet).indexOf(ligne) < 0) ligne = 'onglets'; choix = 0; chapIdx = 0;
    if (son) APX.sons.tick(ONGLETS.indexOf(nom) * 3);
    var vue = APX.$('#mode-droite .mode-vue[data-vue="' + nom + '"]');
    if (vue) APX.anim(vue, [{ opacity: 0, transform: 'translateX(2rem)' }, { opacity: 1, transform: 'none' }], { duration: 260, easing: APX.courbes.expoOut, fill: 'none', commit: false });
    dessinerFocus(); if (son && APX.fetes) APX.fetes.voir(nom);
  }

  // ---------------------------------------------------------------- Marco parle (karaoké)
  function parler(texte) {
    effacerMinuteries();
    var bulles = APX.$$('.marco-dit');
    var mots = String(texte || '').split(/\s+/).filter(Boolean);
    bulles.forEach(function (b) { b.innerHTML = mots.map(function (m) { return '<span class="mot">' + APX.texte(m) + '</span>'; }).join(' '); });
    function tete(src) { APX.$$('.marco-tete').forEach(function (i) { i.src = src; }); }
    function marquer(i) { APX.$$('.marco-dit').forEach(function (b) { b.querySelectorAll('.mot').forEach(function (s, k) { s.classList.toggle('dit', k < i); s.classList.toggle('en-cours', k === i); }); }); }
    var t = 350;
    mots.forEach(function (m, i) {
      var duree = 140 + m.length * 38 + (/[.!?:,]$/.test(m) ? 260 : 0);
      minuteries.push(setTimeout(function () {
        marquer(i); tete('fonds/marco_' + (1 + (i % 2)) + '.png');
      }, t));
      minuteries.push(setTimeout(function () { tete('fonds/marco_0.png'); }, t + duree * 0.6));
      t += duree;
    });
    minuteries.push(setTimeout(function () {
      marquer(mots.length); tete('fonds/marco_0.png');
    }, t));
    (function cligner() {
      minuteries.push(setTimeout(function () {
        if (!actif) return;
        tete('fonds/marco_cligne.png');
        setTimeout(function () { APX.$$('.marco-tete').forEach(function (i) { if (/cligne/.test(i.src)) i.src = 'fonds/marco_0.png'; }); }, 130);
        cligner();
      }, 2600 + Math.random() * 2200));
    })();
  }

  // ---------------------------------------------------------------- chiffres, chapitres et saison
  function remplir(d) {
    d = d || {};
    var ch = d.chapitre || {}, st = d.stats || {};
    carnet = null;
    var tuiles = [
      { lib: 'Meilleur tour', val: String(st.meilleur_tour || '—').replace('.', ','), sous: st.circuit_meilleur || '' },
      { lib: 'Séances', val: st.seances != null ? st.seances : '—', sous: 'avec un tour au moins' },
      { lib: 'Tours', val: st.tours != null ? st.tours : '—', sous: 'bouclés' },
      { lib: 'Dernière séance', val: (st.derniere_seance || '—').split(' ')[0], sous: (st.derniere_seance || '').split(' ')[1] ? 'à ' + st.derniere_seance.split(' ')[1].replace(':', ' h ') + (st.dernier_circuit ? ' · ' + st.dernier_circuit : '') : '' }
    ];
    APX.$('#mode-tuiles').innerHTML = tuiles.map(function (t) {
      return '<div class="tuile"><span class="lib">' + APX.texte(t.lib) + '</span><b>' + APX.texte(String(t.val)) +
        '</b><span class="sous">' + APX.texte(t.sous) + '</span></div>';
    }).join('');
    var circ = ((d.notes || {}).circuits || []).filter(function (c) { return c.note != null; })[0], vf = circ ? circ.virages.filter(function (v) { return v.passages >= 3; }).sort(function (a, b) { return a.note - b.note; }).slice(0, 5) : [];
    var pf = d.points_faibles || [], max = Math.max.apply(null, pf.map(function (p) { return p.perte_kmh; }).concat([1]));
    APX.$('#mode-points').innerHTML = vf.length ? vf.map(function (v) {
      return '<div class="point"><span class="ou">' + APX.texte(v.virage) + '</span><span class="barre"><i class="' + coul(v.note) + '" style="width:' + v.note + '%"></i></span><span class="kmh ' + coul(v.note) + '">' + v.note + '</span></div>';
    }).join('') : pf.length ? pf.map(function (p) {
      return '<div class="point"><span class="ou">' + APX.texte(p.ou) + '</span><span class="barre"><i style="width:' +
        Math.round(p.perte_kmh / max * 100) + '%"></i></span><span class="kmh">−' + p.perte_kmh + ' km/h</span></div>';
    }).join('') : '<div class="vide">Roule une séance chronométrée : Marco te dira où tu perds du temps.</div>';
    if (APX.analyse) APX.analyse.dessiner(d.analyse);
    if (APX.carteReglage) APX.carteReglage.dessiner(d.reglage);
    if (APX.chronos) APX.chronos.remplir(d.chronos); if (APX.fetes) APX.fetes.remplir(d);
    dessinerCompetences(d.notes || {}); dessinerChapitres(); APX.entrainement.remplir(d); if (APX.programme) APX.programme.remplir(); APX.pageAnalyse.remplir(); APX.ecole.remplir();
    APX.saison.remplir(d).then(function (S) {
      carnet = S.carnet ? d.carnet || null : deLaSaison(S); dessinerChapitres(); dessinerFocus();
      if (!actif) return;
      var ici = S.chapitres.filter(function (c) { return S.etape && c.numero === S.etape.chapitre; })[0], phrase = S.carnet ? ch.accroche : S.accroche || (ici && ici.accroche);
      var nv = S.nouvelle;
      if (nv) phrase = NOMS_MEDAILLE[nv.medaille] + ' au chapitre ' + nv.chapitre + ' ! Bravo, Yado.';
      parler(phrase || 'Salut Yado, c\u2019est Marco. On roule ?');       // (parler() efface les minuteries : la révélation vient après)
      if (nv) minuteries.push(setTimeout(function () {
        if (!actif || onglet !== 'histoire' || APX.saison.voileOuvert()) return;                // il regarde déjà autre chose : la médaille se montrera la prochaine fois
        var slot = APX.saison.caseMedaille(nv.chapitre, nv.medaille);
        if (APX.polish && slot) APX.polish.medaille(slot, nv.medaille);
        S.nouvelle = null; APX.pont.appeler('medaille_vue');
      }, 900));
      if (auRetour) { auRetour = false; if (revenirA === 'histoire') APX.saison.presenter(); else if (exercice && d.resultat) APX.notifier((d.resultat.atteint ? 'Objectif atteint ! ' : '') + d.resultat.titre + '. ' + d.resultat.detail, 9000); }
      if (APX.fetes) minuteries.push(setTimeout(function () { if (actif) APX.fetes.voir(onglet); }, nv ? 3400 : 1100));
    });
  }

  // Les chapitres pas encore ouverts ne sont ni nommés ni comptés.
  function deLaSaison(S) {                              // la saison dans la forme du carnet ; « à compléter » : un chapitre passé avec une mission manquée
    return { commences: S.total, chapitres: S.chapitres.map(function (c) {
      var ms = c.missions || [], f = ms.filter(function (m) { return m.atteint === true; }).length, m = ms.filter(function (q) { return q.atteint !== true; })[0];
      return { numero: c.numero, titre: c.titre, circuit: c.circuit, objectif: m ? m.titre : c.circuit, etat: c.etat, medaille: c.medaille, missions: ms.length, faites: f, ouvert: true };
    }) };
  }
  function commences() { return APX.chapitres.commences(carnet); }
  function aRevenir() { return commences().filter(APX.chapitres.manque); }
  function dessinerChapitres() {
    var l = commences(), rev = aRevenir(), total = l.length ? APX.chapitres.total(carnet) : '';
    function bouton(c) { var k = rev.indexOf(c); return k < 0 ? '<span></span>' : '<button type="button" class="revenir" data-k="' + k + '" data-n="' + c.numero + '">Y retourner</button>'; }
    function fait(c) { return c.missions != null ? '<span class="mi"><b class="' + (c.faites === c.missions ? 'oui' : 'non') + '">' + c.faites + '</b> mission' + (c.faites > 1 ? 's' : '') + ' sur ' + c.missions + '</span><span>' + (c.medaille && c.medaille !== 'aucune' ? '<i class="med med-' + c.medaille + ' gagnee"></i>' : '') + '</span>' : c.atteint == null && c.valeur == null ? '<span></span><span></span>' : '<span class="vf">Visé <b>' + APX.texte(c.vise == null ? '—' : c.vise) + '</b></span><span class="vf">Fait <b class="' + (c.atteint ? 'oui' : 'non') + '">' + APX.texte(APX.chapitres.fait(c)) + '</b></span>'; }
    APX.$('#stats-compte').innerHTML = total;
    APX.$('#stats-chapitres').innerHTML = !carnet ? '<div class="vide">Marco prépare ta saison…</div>' : l.length ? l.slice().sort(function (a, b) { return (rev.indexOf(a) < 0) - (rev.indexOf(b) < 0) || b.numero - a.numero; }).map(function (c) {      // à compléter d'abord, puis le dernier en haut
      return '<div class="chap' + (c.missions != null ? ' sais' : '') + '"><span class="num">' + c.numero + '</span><span class="tx"><b>' + APX.texte(c.titre) + '</b><span>' + (APX.chapitres.manque(c) ? 'Il manque : ' : '') + APX.texte(c.objectif) + '</span></span>' + fait(c) +
        (c.missions != null ? '' : '<span class="es">') + (c.essais ? c.essais + ' essai' + (c.essais > 1 ? 's' : '') : '') + (c.missions != null ? '' : '</span>') + APX.chapitres.badge(c) + bouton(c) + '</div>';
    }).join('') : '<div class="vide">Lance la saison : tes chapitres viendront ici.</div>';
    var z = APX.$('#comp-chapitres'); if (z) z.innerHTML = '<div class="cc-t">' + total + '</div>' + l.slice().sort(function (a, b) { return (rev.indexOf(a) < 0) - (rev.indexOf(b) < 0); }).filter(function (c) { return c.missions == null || rev.indexOf(c) >= 0; }).slice(0, 2).map(function (c) {
      return '<div class="cc"><b>' + c.numero + '</b><span class="n">' + APX.texte(APX.chapitres.manque(c) ? c.objectif : c.titre) + '</span>' + APX.chapitres.badge(c, true) + bouton(c) + '</div>'; }).join('');
    APX.$$('.revenir').forEach(function (b) { if (b.branche) return; b.branche = true; b.addEventListener('click', function () { if (actif) APX.saison.retourner(+b.dataset.n); }); });
  }

  // Tous les chiffres viennent de coach\notes_pilote.py (mêmes que Marco et que l'onglet du jeu) ; rien n'est calculé ici.
  function chronosDe() { var c = N && N.ok && circIdx ? N.circuits[circIdx - 1] : null; return c && APX.chronos && APX.chronos.a(c.id) ? c : null; }
  function travailler(q) { if (!APX.entrainement.viser || !APX.entrainement.viser(q)) return false; changerOnglet('entrainements', false); allerLigne('boutons'); return true; }
  function travaillerVirage() { var c = chronosDe(), v = c && APX.chronos.choisi(c.id); if (!v) return; if (travailler({ circuit: c.id, genre: 'virage', virage: v.virage })) APX.sons.select(); else { APX.sons.erreur(); APX.notifier('Ce virage n\u2019est pas encore prêt à l\u2019entraînement'); } }
  var N = null, circIdx = 0;                       // 0 = tous les circuits
  var DETAIL = { trajectoire: 'le dessin de ta courbe', freinage: 'où et comment', rapports: 'au bon moment', vitesse: 'trop lent ou trop vite', proprete: 'sans patiner' };
  function coul(n) { return n == null ? 'nr' : n >= 85 ? 'n1' : n >= 70 ? 'n2' : n >= 50 ? 'n3' : 'n4'; }
  function val(n) { return n == null ? '—' : n; }
  function chrono(ms) { if (!ms) return '—'; var m = Math.floor(ms / 60000), s = ((ms - m * 60000) / 1000).toFixed(3); return m + ':' + (s < 10 ? '0' : '') + s.replace('.', ','); }
  function signe(n) { return n > 0 ? '+' + n : n < 0 ? '−' + (-n) : '='; }
  function tendance(n) { return n == null ? '' : '<span class="tend ' + (n > 0 ? 'plus' : n < 0 ? 'moins' : '') + '">' + (n > 0 ? '▲ ' : n < 0 ? '▼ ' : '') + signe(n) + '</span>'; }
  // Le dessin du soleil est celui de la bulle : js/soleil.js est une copie de volet\soleil.js (refaite par greffe_apxgp\sync_notes.py).
  function carteSoleil(s, k) {
    var c = s.compte || [], v = s.vitesse, nom = function (q) { return APX.texte((N.noms_sujets[q] || q).toLowerCase()); };
    var dessin = window.Soleil ? window.Soleil.svg({ branches: N.ordre_sujets.map(function (q) { return [q, s.sujets[q]]; }), note: s.note, titre: s.nom.toUpperCase(), taille: 240, anime: true, retard: k * 0.12 }) : '<div class="nom-phase">' + APX.texte(s.nom) + ' ' + val(s.note) + '</div>';
    var lignes = N.ordre_sujets.map(function (q) { var n = s.sujets[q]; return '<div class="suj"><b>' + APX.texte(N.noms_sujets[q]) + '</b><span>' + APX.texte(DETAIL[q] || '') + '</span><em class="' + coul(n) + '">' + (n == null ? '—' : n + ' %') + '</em></div>'; }).join('');
    var phrase = c.length > 1 ? 'Compte le plus ici : <b>' + nom(c[0][0]) + '</b>, puis <b>' + nom(c[1][0]) + '</b>' : '';
    var jauge = !v || v.lent == null ? '' : '<div class="allure"><span class="j"><i class="lent" style="width:' + v.lent + '%"></i><i class="juste" style="width:' + v.juste + '%"></i><i class="vite" style="width:' + (v.vite || 0) + '%"></i></span>' +
      '<span class="mots"><span class="c-lent">Trop lent ' + v.lent + ' %</span><span class="c-juste">Juste ' + v.juste + ' %</span>' + (v.vite == null ? '' : '<span class="c-vite">Trop vite ' + v.vite + ' %</span>') + '</span></div>';
    return '<div class="phase"><div class="dessin">' + dessin + '</div>' + lignes + '<p class="compte">' + phrase + '</p>' + jauge + '</div>';
  }
  function courbe(l) {                              // chronos des tours valides, du plus ancien au plus récent ; plus haut = plus rapide
    var v = l.filter(function (t) { return t.valide; }).slice(0, 25).reverse(); if (v.length < 3) return '';
    var ms = v.map(function (t) { return t.ms; }), lo = Math.min.apply(null, ms), haut = Math.max.apply(null, ms), hi = Math.min(haut, lo * 1.12), W = 460, H = 74;
    return '<div class="courbe"><div class="axe-c"><span>' + chrono(lo) + '</span><span>' + chrono(hi) + '</span></div><svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none" role="img" aria-label="Tes chronos, tour après tour"><polyline points="' +
      v.map(function (t, i) { return (12 + i * (W - 24) / (v.length - 1)).toFixed(1) + ',' + (10 + (Math.min(t.ms, hi) - lo) / ((hi - lo) || 1) * (H - 20)).toFixed(1); }).join(' ') + '"/></svg></div>' +
      '<div class="leg-c">Tes ' + v.length + ' derniers tours valides : plus haut, plus rapide.' + '</div>';
  }
  function listeTours(l, avecCircuit) {
    return '<div class="tours-tete"><span>Temps</span><span>Écart</span><span>Note</span><span>Virages</span><span>Chrono</span><span>' + (avecCircuit ? 'Circuit' : 'Quand') + '</span></div><div class="tours-liste">' + l.map(function (t) {
      return '<div class="tour' + (t.record ? ' record' : '') + (t.valide ? '' : ' nul') + '"><b>' + chrono(t.ms) + '</b><span class="ec">' + (t.record ? 'Record' : !t.valide ? 'Non valide' : t.ecart_ms == null ? '' : '+' + (t.ecart_ms / 1000).toFixed(3).replace('.', ',')) + '</span>' +
        '<span class="no ' + coul(t.note) + '">' + val(t.note) + '</span><span class="pt">' + val(t.note_virages) + '</span><span class="pt">' + val(t.note_chrono) + '</span><span class="qd">' + APX.texte(avecCircuit ? t.circuit : t.quand) + '</span></div>';
    }).join('') + '</div>';
  }
  function virages(c) {
    var v = (c.virages || []).slice().sort(function (a, b) { return a.numero - b.numero; });
    if (!v.length) return '<div class="phases sans"><p><b>Pas encore de note ici.</b><br>Marco n\u2019a pas la référence de ce circuit. Tes chronos sont gardés à droite.</p></div>';
    return '<div class="virages-c"><div class="vc-plan">' + APX.trace(c.id, 'grande') + '</div><div class="vc-liste">' + v.map(function (q) {
      return '<div class="vc"><span class="nu">' + q.numero + '</span><b>' + APX.texte(q.virage) + '</b><span class="ba"><i class="' + coul(q.note) + '" style="width:' + (q.note || 0) + '%"></i></span><em class="' + coul(q.note) + '">' + val(q.note) + '</em></div>'; }).join('') + '</div></div>';
  }
  function dessinerCompetences(n) {
    if (n) { N = n; if (circIdx > (n.circuits || []).length) circIdx = 0; }
    var el = APX.$('#mode-competences'), tete = APX.$('#comp-tete');
    if (!N || !N.ok) { tete.innerHTML = ''; el.innerHTML = '<div class="vide">Roule quelques tours chronométrés : Marco remplira ta fiche.</div>'; return; }
    var g = N.generale, x = N.xp, C = N.circuits, c = circIdx ? C[circIdx - 1] : null;
    function part(cl, v, lib) { return '<div class="part"><b class="' + cl + '">' + v + '</b><span class="lib">' + lib + '</span></div>'; }
    tete.innerHTML = '<div class="gen"><b class="' + coul(g.note) + '">' + val(g.note) + '</b><span class="lib">Note<br>générale</span></div>' + part(coul(g.note_virages), val(g.note_virages), 'Virages') + part(coul(g.note_chrono), val(g.note_chrono), 'Chrono') + part('', g.tours, 'Tours') +
      (g.tendance == null ? '' : '<div class="part">' + tendance(g.tendance) + '<span class="lib">Tendance</span></div>') +
      (x && x.niveau ? '<div class="niv"><span class="l1"><b>Niveau ' + x.niveau + '</b><span>' + APX.texte(x.titre) + '</span></span><span class="jx"><i style="width:' + Math.round(100 * (x.xp_dans_niveau || 0) / (x.xp_pour_suivant || 1)) + '%"></i></span><span class="l2"><b>' + Number(x.xp_total || 0).toLocaleString('fr-FR') + ' points</b><span>Niveau ' + (x.niveau + 1) + ' dans ' + Number(x.reste || 0).toLocaleString('fr-FR') + ' points</span></span></div>' : '');
    function carte(k, titre, note, l2) { return '<div class="circ' + (k === circIdx ? ' choisi' : '') + '" data-k="' + k + '"><span class="nc ' + coul(note) + '">' + val(note) + '</span><span class="tx"><b>' + APX.texte(titre) + '</b><span>' + l2 + '</span></span></div>'; }
    var cartes = carte(0, 'Tous les circuits', g.note, g.circuits_notes + (g.circuits_notes > 1 ? ' circuits notés' : ' circuit noté') + (g.circuits > g.circuits_notes ? ' sur ' + g.circuits : '')) + C.map(function (q, i) {
      return carte(i + 1, q.circuit, q.note, chrono(q.record_ms) + ' · ' + q.tours + (q.tours > 1 ? ' tours' : ' tour'));
    }).join('');
    var S = N.soleils;
    var soleils = c ? (chronosDe() ? APX.chronos.html(c) : virages(c)) : S ? '<div class="phases">' + ['entree', 'corde', 'sortie'].map(function (m, k) { return carteSoleil(S[m], k); }).join('') + '</div>'
      : '<div class="phases sans"><p><b>Pas encore de note ici.</b><br>Marco n\u2019a pas la référence de ce circuit. Tes chronos sont gardés à droite.</p></div>';
    var l = c ? c.liste : [].concat.apply([], C.map(function (q) { return q.liste.map(function (t) { return Object.assign({ circuit: q.circuit }, t); }); })).sort(function (p, q) { return q.rang - p.rang; }).slice(0, 60);
    var titre = c ? '<div class="bloc-tours-titre"><b>' + APX.texte(c.circuit) + '</b><span>Record <em>' + chrono(c.record_ms) + '</em>' + (c.meilleure_note != null ? ' · meilleure note <em>' + c.meilleure_note + '</em>' : '') + (c.tendance ? ' · ' + tendance(c.tendance) + ' ces derniers tours' : '') + '</span>' +
        (c.fort && c.faible ? '<span>Ton plus fort : <em>' + APX.texte(c.fort.virage) + ' ' + c.fort.note + '</em> · à travailler : <em>' + APX.texte(c.faible.virage) + ' ' + c.faible.note + '</em></span>' : '') + '</div>'
      : '<div class="bloc-tours-titre"><b>Tes tours</b><span>Tous les circuits, le dernier en haut</span></div>';
    el.innerHTML = '<div class="circuits" data-ligne="circuits">' + cartes + '</div><div class="comp-corps"><div>' + soleils + '</div><div class="droite-c"><div id="comp-chapitres" data-ligne="chapitres_c"></div><div class="bloc-tours" data-ligne="tours">' + titre + (c ? courbe(l) : '') + listeTours(l, !c) + '</div></div></div>';
    dessinerChapitres(); if (chronosDe()) APX.chronos.brancher(c, function () { if (actif) { ligne = 'virages_c'; dessinerFocus(); } }, function () { if (actif) travaillerVirage(); });
    APX.$$('#mode-competences .circ').forEach(function (e) { e.addEventListener('click', function () { if (!actif) return; ligne = 'circuits'; choisirCircuit(+e.dataset.k); }); });
    var ch = APX.$('#mode-competences .circ.choisi'), bande = APX.$('#mode-competences .circuits'); if (ch && bande) { bande.scrollLeft = Math.max(0, ch.offsetLeft - bande.offsetLeft - 40); bande.classList.toggle('deborde', bande.scrollWidth > bande.clientWidth + 4); }
  }
  function choisirCircuit(k) {
    if (!N || !N.ok || k < 0 || k > N.circuits.length) return;
    if (k !== circIdx) { circIdx = k; if (APX.chronos) APX.chronos.debut(); APX.sons.tick(k * 2); dessinerCompetences(); }
    dessinerFocus();
  }

  var NOMS_MEDAILLE = { bronze: 'Médaille de bronze', argent: 'Médaille d\u2019argent', or: 'Médaille d\u2019or', marco: 'Médaille Marco' };

  // ---------------------------------------------------------------- onglet Coach
  function dessinerCoach() {
    APX.$('#mode-volume-val').textContent = reglages.volume;
    APX.$('#mode-volume-barre i').style.width = APX.$('#mode-volume-barre s').style.left = reglages.volume + '%'; APX.$('#mode-volume-barre').setAttribute('aria-valuenow', reglages.volume);
    APX.$$('#mode-bavardage .pilule').forEach(function (b) { b.classList.toggle('choisi', b.dataset.val === reglages.bavardage); });
    APX.$('#mode-bavardage-dit').textContent = DIT_BAVARDAGE[reglages.bavardage] || '';
    APX.$$('#mode-sujets .case').forEach(function (c) { c.classList.toggle('coche', !c.disabled && reglages.sujets[c.dataset.sujet] !== false); });
  }
  function enregistrerReglages() {
    clearTimeout(minuterieEcriture);
    minuterieEcriture = setTimeout(function () { APX.pont.appeler('ecrire_reglages_coach', reglages); }, 300);
  }
  function regler(quoi, sens) {
    if (quoi === 'volume') reglages.volume = Math.max(0, Math.min(100, reglages.volume + sens * 5));
    else if (quoi === 'bavardage') {
      var i = BAVARDAGES.map(function (b) { return b[0]; }).indexOf(reglages.bavardage);
      var v = BAVARDAGES[Math.max(0, Math.min(BAVARDAGES.length - 1, i + sens))]; if (v[2]) return; reglages.bavardage = v[0];
    } else if (quoi === 'sujet') {
      if (SUJETS[sujetIdx][2]) return;
      var s = SUJETS[sujetIdx][0];
      reglages.sujets[s] = reglages.sujets[s] === false;
    }
    APX.sons.tick(Math.round(reglages.volume / 20));
    dessinerCoach(); enregistrerReglages();
  }

  // ---------------------------------------------------------------- onglet À la carte
  function hhmm(m) { return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'); }
  function dessinerCarte() {
    APX.$('#mode-heure-val').textContent = hhmm(carte.minutes);
    APX.$('#mode-heure').value = carte.minutes;
    var ap = APX.$('#carte-apercu'), j = (carte.minutes - 360) / 900; ap.dataset.meteo = carte.meteo; ap.style.setProperty('--j', j.toFixed(3)); ap.style.setProperty('--h', Math.sin(Math.PI * Math.min(1, Math.max(0, j * 1.02))).toFixed(3));
    APX.$('#mode-heure-ciel').style.setProperty('--ciel', String((carte.minutes - 360) / (21 * 60 - 360)));
    APX.$$('#mode-meteo .pilule').forEach(function (b) { b.classList.toggle('choisi', b.dataset.val === carte.meteo); });
  }
  function reglerCarte(quoi, sens) {
    if (quoi === 'heure') carte.minutes = Math.max(360, Math.min(1260, carte.minutes + sens * 15));
    else {
      var i = METEOS.map(function (m) { return m[0]; }).indexOf(carte.meteo);
      carte.meteo = METEOS[(i + sens + 3) % 3][0];
    }
    APX.sons.tick(Math.round((carte.minutes - 360) / 150));
    dessinerCarte();
  }

  // ---------------------------------------------------------------- lancer
  function valider() { if (!actif) return; var b = boutons()[choix]; if (b) b.fn(); }
  function lancerCarte() {
    APX.sons.select();
    APX.pont.appeler('preparer_a_la_carte', Math.floor(carte.minutes / 60), carte.minutes % 60, carte.meteo).then(function (r) {
      if (!r || r.ok === false) { APX.sons.erreur(); if (r && !r.message) APX.notifier('La séance à la carte n\u2019a pas pu être écrite'); return; }
      partir(Object.assign({}, jeu, { id: 'ac_evo_carte', nom: 'AC EVO · À la carte ' + hhmm(carte.minutes) }), true);
    });
  }
  function lancerJeu(id, nom) { partir(Object.assign({}, jeu, { id: id, nom: nom }), true); }     // les jeux cachés de app/config/jeux_greffes.json
  function partir(cible, sansSon) {
    if (!sansSon) APX.sons.select();
    revenirA = /_(saison|marco)$/.test(cible.id) ? 'entrainements' : /_carte$/.test(cible.id) ? 'stats' : onglet === 'ecole' ? 'ecole' : 'entrainements'; exercice = /_entrainement$/.test(cible.id);
    APX.mode.fermer(true).then(function () { APX.volant.direct(cible, 'fx_pro'); });
  }

  // ---------------------------------------------------------------- l'écran
  APX.mode = {
    pourJeu: function (j) { return !!j && j.id === 'carriere_f1'; },

    ouvrir: function (j, retour) {
      jeu = j; actif = true; onglet = retour ? revenirA : 'entrainements'; ligne = 'boutons'; choix = 0; sujetIdx = 0; auRetour = !!retour;
      dessinerFocus();
      var ecran = APX.$('#ecran-mode');
      ecran.classList.add('actif');
      APX.$('#ecran-carrousel').classList.add('recule');
      APX.anim(APX.$('#panneau-mode'), [{ transform: 'translateX(110%) skewX(-6deg)' }, { transform: 'none' }], { duration: 460, easing: APX.courbes.expoOut });
      APX.anim(APX.$('#mode-case'), [{ transform: 'translateX(-30%) rotate(-4deg)', opacity: 0 }, { transform: 'rotate(-2deg)', opacity: 1 }], { duration: 520, delay: 160, easing: APX.courbes.expoOut });
      APX.sons.ouvrir();
      APX.scene.reglerLum(0.6, 420);
      APX.$$('.marco-dit').forEach(function (b) { b.innerHTML = ''; });
      if (!N) { APX.$('#mode-competences').innerHTML = '<div class="vide">Marco relit tes tours…</div>'; APX.$('#mode-tuiles').innerHTML = ''; APX.$('#mode-points').innerHTML = APX.$('#stats-chapitres').innerHTML = '<div class="vide">Un instant…</div>'; }
      ['entrainement_liste', 'ecole_liste'].forEach(function (m) { APX.pont.existe(m).then(function (oui) { if (oui && actif) APX.pont.enAvance(m); }); });
      APX.pont.appeler('stats_mode_marco').then(remplir);
      APX.pont.appeler('lire_reglages_coach').then(function (r) {
        if (r && typeof r === 'object' && r.volume != null) reglages = { volume: r.volume, bavardage: r.bavardage === 'discret' ? 'discret' : 'normal', sujets: r.sujets || {} };
        dessinerCoach();
      });
      dessinerCoach(); dessinerCarte();
      APX.mode.aides();
    },
    aides: function () { APX.app.aides([['Tab', 'Onglet'], ['↑ ↓', 'Ligne'], ['← →', 'Choisir'], ['Entrée', 'Valider'], ['Échap', 'Retour']]); },

    fermer: function (versJante) {
      actif = false; effacerMinuteries(); APX.saison.fermerVoile();
      var p = APX.anim(APX.$('#panneau-mode'), [{ transform: 'none' }, { transform: 'translateX(110%) skewX(-6deg)' }], { duration: 280, easing: APX.courbes.p2In });
      if (!versJante) {
        APX.sons.fermer();
        APX.$('#ecran-carrousel').classList.remove('recule');
        APX.scene.reglerLum(1, 400);
      }
      return p.then(function () { APX.$('#ecran-mode').classList.remove('actif'); });
    },

    estActif: function () { return actif; },
    onglet: function () { return onglet; },
    allerOnglet: function (nom) { changerOnglet(nom, false); },

    action: function (a) {
      if (!actif) return;
      if (APX.saison.voileOuvert()) { APX.saison.actionVoile(a); return; }          // appel, bilan ou rivaux par-dessus la page
      if (onglet === 'histoire' && APX.saison.action(a, ligne)) return;
      if (onglet === 'entrainements' && APX.programme && APX.programme.action(a, ligne)) return;
      if (onglet === 'entrainements' && APX.entrainement.action(a, ligne)) return;
      if (onglet === 'analyse' && APX.pageAnalyse.action(a, ligne)) return;
      if (onglet === 'ecole' && APX.ecole.action(a, ligne)) return;
      var lignes = lignesDe(onglet), li = lignes.indexOf(ligne);
      var sens = (a === 'gauche') ? -1 : (a === 'droite') ? 1 : 0;
      if (a === 'retour') { APX.sons.back(); this.fermer(false); APX.app.retourCarrousel(); return; }
      if (a === 'menu' || a === 'suivant' || a === 'precedent') {
        var k = ONGLETS.indexOf(onglet) + (a === 'precedent' ? -1 : 1);
        changerOnglet(ONGLETS[(k + ONGLETS.length) % ONGLETS.length], true); return;
      }
      if (a === 'haut' || a === 'bas') {
        var n = Math.max(0, Math.min(lignes.length - 1, li + (a === 'haut' ? -1 : 1)));
        if (n !== li) { ligne = lignes[n]; if (ligne === 'boutons') choix = 0; APX.sons.tick(n * 2); dessinerFocus(); }
        return;
      }
      if (ligne === 'onglets') {
        if (sens) { var o = ONGLETS.indexOf(onglet) + sens; if (o >= 0 && o < ONGLETS.length) changerOnglet(ONGLETS[o], true); }
        else if (a === 'valider') { ligne = lignes[1]; dessinerFocus(); }
      } else if (ligne === 'boutons') {
        if (sens) { var c = Math.max(0, Math.min(boutons().length - 1, choix + sens)); if (c !== choix) { choix = c; APX.sons.tick(c * 4); dessinerFocus(); } }
        else if (a === 'valider') valider();
      } else if (ligne === 'volume' || ligne === 'bavardage') {
        if (sens) regler(ligne, sens);
      } else if (ligne === 'sujets') {
        if (sens) { var si = sujetIdx + sens; while (SUJETS[si] && SUJETS[si][2]) si += sens; if (SUJETS[si]) { sujetIdx = si; APX.sons.tick(sujetIdx); dessinerFocus(); } }
        else if (a === 'valider') regler('sujet', 0);
      } else if (ligne === 'circuits') {
        if (sens) choisirCircuit(circIdx + sens);
        else if (a === 'valider') { ligne = 'tours'; dessinerFocus(); }
      } else if (ligne === 'virages_c') {
        if (sens) APX.chronos.bouger(chronosDe(), sens); else if (a === 'valider') travaillerVirage();
      } else if (ligne === 'tours') {
        var lt = APX.$('#mode-competences .tours-liste'); if (sens && lt) lt.scrollTop += sens * lt.clientHeight * 0.8;
      } else if (/^chapitres_/.test(ligne)) {
        var ar = aRevenir(); if (sens) { chapIdx = Math.max(0, Math.min(ar.length - 1, chapIdx + sens)); APX.sons.tick(chapIdx); dessinerFocus(); }
        else if (a === 'valider' && ar[chapIdx]) APX.saison.retourner(ar[chapIdx].numero);
      } else if (ligne === 'reglage') {
        if (a === 'valider') APX.carteReglage.valider();
      } else if (ligne === 'heure' || ligne === 'meteo') {
        if (sens) reglerCarte(ligne, sens);
        else if (a === 'valider') { ligne = 'boutons'; choix = 0; dessinerFocus(); }
      }
    }
  };

  // ---------------------------------------------------------------- souris
  document.addEventListener('DOMContentLoaded', function () {
    APX.$('#mode-bavardage').innerHTML = BAVARDAGES.map(function (b) { return '<button class="pilule' + (b[2] ? ' bientot" disabled' : '"') + ' data-val="' + b[0] + '">' + b[1] + (b[2] ? '<small>bientôt</small>' : '') + '</button>'; }).join('');
    APX.$('#mode-sujets').innerHTML = SUJETS.map(function (s) { return '<button class="case' + (s[2] ? ' bientot" disabled' : '"') + ' data-sujet="' + s[0] + '"><i></i>' + s[1] + (s[2] ? '<small>bientôt</small>' : '') + '</button>'; }).join('');
    APX.$('#mode-meteo').innerHTML = METEOS.map(function (m) { return '<button class="pilule" data-val="' + m[0] + '"><span class="ico ico-' + m[0] + '"></span>' + m[1] + '</button>'; }).join('');
    APX.$$('#mode-onglets .onglet').forEach(function (b) { b.addEventListener('click', function () { if (actif) { ligne = 'onglets'; changerOnglet(b.dataset.onglet, true); dessinerFocus(); } }); });
    (function () {
      var b = APX.$('#mode-volume-barre'), tenu = false;
      function poser(ev) { var r = b.getBoundingClientRect(); reglages.volume = Math.round(Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)) * 20) * 5; dessinerCoach(); enregistrerReglages(); }
      b.addEventListener('pointerdown', function (ev) { if (!actif) return; tenu = true; b.setPointerCapture(ev.pointerId); ligne = 'volume'; dessinerFocus(); poser(ev); });
      b.addEventListener('pointermove', function (ev) { if (tenu) poser(ev); });
      ['pointerup', 'pointercancel'].forEach(function (n) { b.addEventListener(n, function () { if (tenu) APX.sons.tick(Math.round(reglages.volume / 20)); tenu = false; }); });
    })();
    APX.$('#mode-volume-moins').addEventListener('click', function () { if (actif) { ligne = 'volume'; regler('volume', -1); dessinerFocus(); } });
    APX.$('#mode-volume-plus').addEventListener('click', function () { if (actif) { ligne = 'volume'; regler('volume', 1); dessinerFocus(); } });
    APX.$$('#mode-bavardage .pilule').forEach(function (b) { b.addEventListener('click', function () { if (!actif) return; ligne = 'bavardage'; reglages.bavardage = b.dataset.val; dessinerCoach(); enregistrerReglages(); dessinerFocus(); }); });
    APX.$$('#mode-sujets .case').forEach(function (c, k) { c.addEventListener('click', function () { if (!actif) return; ligne = 'sujets'; sujetIdx = k; regler('sujet', 0); dessinerFocus(); }); });
    APX.$('#mode-heure').addEventListener('input', function (e) { if (!actif) return; ligne = 'heure'; carte.minutes = +e.target.value; dessinerCarte(); dessinerFocus(); });
    APX.$$('#mode-meteo .pilule').forEach(function (b) { b.addEventListener('click', function () { if (!actif) return; ligne = 'meteo'; carte.meteo = b.dataset.val; dessinerCarte(); dessinerFocus(); }); });
    (function (b) {
      b.addEventListener('mouseenter', function () { if (actif) { ligne = 'boutons'; choix = 0; dessinerFocus(); } });
      b.addEventListener('click', function () { if (actif) { ligne = 'boutons'; choix = 0; dessinerFocus(); valider(); } });
    })(APX.$('#mode-bouton-marco'));
    APX.$('#mode-videos').addEventListener('click', function () { APX.sons.select(); APX.pont.appeler('ouvrir_enregistrements'); });
    if (APX.programme) APX.programme.initialiser({ partir: lancerJeu, redessine: allerLigne, saison: function () { changerOnglet('histoire', false); APX.saison.continuer(); } });
    APX.saison.initialiser({ partir: lancerJeu, redessine: allerLigne }); APX.entrainement.initialiser({ partir: lancerJeu, redessine: allerLigne });
    APX.pageAnalyse.initialiser({ redessine: function (l) { if (onglet === 'analyse') allerLigne(l); }, travailler: travailler });
    APX.ecole.initialiser({ partir: lancerJeu, redessine: allerLigne });
  });
})();
