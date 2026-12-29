// Tout vient de Python (analyseur\conseiller.py, par stats_mode.py et reglage_essai) ; rien n'est calculé ici. Sans réponse de Python : pas de carte.
window.APX = window.APX || {};
APX.carteReglage = (function () {
  'use strict';
  var D = null, B = [], choix = 0, occupe = false, sur = false;      // B : les boutons montrés [{texte, action, second}] ; sur : « Arrêter » demande une deuxième fois
  var CSS = '.st-corps.avec-r { grid-template-rows: minmax(0, 1fr) auto; } .st-corps.avec-r .st-bloc:nth-child(2) { grid-row: 1 / 3; grid-column: 2; } .st-corps.avec-r .st-bloc:first-child { padding: 1.1rem 2rem; } .st-corps.avec-r .st-bloc:first-child h3 { margin-bottom: 0.6rem; }' +
    '#carte-r { grid-column: 1; display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr) auto; gap: 0 2rem; align-items: center; padding: 1.1rem 2rem; background: var(--carton); border: 1px solid var(--lisere); border-left: 0.4rem solid var(--cyan); } #mode-droite #carte-r.ligne-focus { box-shadow: none; }' +
    '#carte-r .r-t { font-size: 1.2rem; color: var(--t2); } #carte-r .r-p { display: block; margin: 0.2rem 0 0.3rem; font: 700 1.55rem/1.2 var(--police-ui); color: var(--t1); } #carte-r small { display: block; font-size: 1.2rem; line-height: 1.35; color: #C6D0E6; } #carte-r .r-q { font-size: 1.3rem; color: var(--t1); }' +
    '#carte-r .r-v { display: flex; align-items: baseline; gap: 0.8rem; margin: 0.1rem 0 0.3rem; font: 700 1.9rem var(--police-mono); color: var(--t2); white-space: nowrap; } #carte-r .r-v b { color: var(--vert); }' +
    '#carte-r .r-b { display: flex; flex-direction: column; gap: 0.6rem; } #carte-r button { min-width: 13rem; padding: 0.7rem 1.4rem; border: 2px solid var(--cyan); border-radius: 0.6rem; background: var(--cyan); color: #04222A; font: 700 1.35rem var(--police-ui); white-space: nowrap; cursor: pointer; } #carte-r button.second { background: transparent; color: var(--t1); border-color: var(--t3); font-size: 1.2rem; } #carte-r button.focus, #carte-r button:hover { outline: 3px solid #fff; outline-offset: 2px; } #carte-r button:disabled { opacity: 0.5; }' +
    '#carte-r .r-e { display: flex; gap: 1rem; } #carte-r .r-e > span { flex: 1; font-size: 1.15rem; color: var(--t2); } #carte-r .r-e > span.ici { color: var(--t1); font-weight: 700; } #carte-r .r-e i { display: flex; gap: 0.3rem; margin-top: 0.4rem; } #carte-r .r-e i u { flex: 1; height: 0.7rem; border-radius: 0.2rem; background: rgba(255,255,255,0.12); } #carte-r .r-e i u.f { background: var(--vert); } #carte-r .r-a { color: var(--jaune); }';
  function T(x) { return APX.texte(x == null ? '' : String(x)); }
  function bouton(b, k) { return '<button type="button" data-k="' + k + '" class="' + (b.second ? 'second' : '') + '">' + T(b.texte) + '</button>'; }
  function propose(c) {                                    // le problème | le changement | « Essayer »
    var k = c.carte; B = [{ texte: 'Essayer', action: 'essayer' }];
    return '<div><span class="r-t">Ta voiture, ' + T(c.circuit_nom) + '</span><b class="r-p">' + T(k.probleme) + '.</b><small>' + T(k.pourquoi) + '</small></div>' +
      '<div><span class="r-q">' + T(k.quoi) + '</span><span class="r-v">' + T(k.avant) + ' <span>→</span> <b>' + T(k.apres) + '</b></span><small>' + T(k.voir) + '</small></div>';
  }
  function essai(e) {                                      // où il en est : trois barres de cinq tours
    B = [{ texte: sur ? 'Oui, arrêter' : 'Arrêter l’essai', action: 'arreter', second: true }];
    var n = e.passages[e.passage], reste = e.tours_par_passage - n.faits;
    return '<div><span class="r-t">Essai en cours, ' + T(e.circuit_nom) + '</span><b class="r-p">Encore ' + reste + ' tour' + (reste > 1 ? 's' : '') + ' propre' + (reste > 1 ? 's' : '') + ' avec le ' + T(e.a_charger) + '.</b><small' + (e.refus ? ' class="r-a"' : '') + '>' + T(e.refus || 'Avant de partir, au garage, charge « ACE_CHOISI ».') + '</small></div>' +
      '<div><span class="r-q">' + T(e.quoi) + ' : ' + T(e.avant) + ' → ' + T(e.apres) + '</span><div class="r-e" style="margin-top:.7rem">' + e.passages.map(function (p, i) { var u = ''; for (var j = 0; j < e.tours_par_passage; j++) u += '<u' + (j < p.faits ? ' class="f"' : '') + '></u>'; return '<span' + (i === e.passage ? ' class="ici"' : '') + '>' + (p.lettre === 'A' ? 'Départ' : 'Nouveau') + '<i>' + u + '</i></span>'; }).join('') + '</div></div>';
  }
  function verdict(e) {
    var v = e.verdict, t = { A: 'On revient au réglage de départ', B: 'Garde le nouveau réglage', '?': 'Pas assez clair pour choisir' }[v.reponse];
    B = v.prolonger ? [{ texte: 'Dix tours de plus', action: 'continuer' }] : [];
    return '<div><span class="r-t">Essai fini, ' + T(e.circuit_nom) + '</span><b class="r-p">' + t + '.</b><small>' + T(v.phrase) + (v.temoin ? ' ' + T(v.temoin) : '') + '</small></div>' +
      '<div><span class="r-q">' + T(e.quoi) + '</span><span class="r-v">' + (v.reponse === 'B' ? T(e.avant) + ' <span>→</span> <b>' + T(e.apres) + '</b>' : '<b>' + T(e.avant) + '</b>') + '</span><small>' + (v.reponse === 'B' ? 'C’est ton réglage ici, maintenant.' : 'Le réglage de départ est remis.') + '</small></div>';
  }
  function message(c) { B = []; return '<div style="grid-column: 1 / 4"><span class="r-t">Ta voiture, ' + T(c.circuit_nom) + '</span><b class="r-p" style="margin-bottom:0">' + T(c.phrase) + '</b></div>'; }
  function dessiner(d) {
    var corps = document.querySelector('[data-vue="stats"] .st-corps'), z = document.querySelector('#carte-r'); if (!corps) return false;
    D = d && d.ok && (d.essai || d.conseil) ? d : null;
    if (!document.querySelector('#carte-r-css')) { var s = document.createElement('style'); s.id = 'carte-r-css'; s.textContent = CSS; document.head.appendChild(s); }
    corps.classList.toggle('avec-r', !!D); if (!D) { B = []; if (z) z.remove(); return false; }
    if (!z) { z = document.createElement('div'); z.id = 'carte-r'; z.dataset.ligne = 'reglage'; corps.appendChild(z); }
    var e = D.essai, c = D.conseil, h = e && e.etat === 'en_cours' ? essai(e) : e && e.verdict ? verdict(e) : c.etat === 'propose' && c.carte ? propose(c) : message(c);
    z.innerHTML = h + (B.length ? '<div class="r-b">' + B.map(bouton).join('') + '</div>' : ''); choix = 0;
    Array.prototype.forEach.call(z.querySelectorAll('button'), function (b) { b.addEventListener('click', function () { choix = +b.dataset.k; valider(); }); }); focus(); return true;
  }
  function focus() { var z = document.querySelector('#carte-r'); if (z) Array.prototype.forEach.call(z.querySelectorAll('button'), function (b) { b.classList.toggle('focus', z.classList.contains('ligne-focus') && +b.dataset.k === choix); }); }
  function valider() {
    var b = B[choix]; if (!b || occupe) return;
    if (b.action === 'arreter' && !sur) { sur = true; APX.sons.select(); dessiner(D); setTimeout(function () { if (sur) { sur = false; if (D) dessiner(D); } }, 5000); return; }
    sur = false; occupe = true; APX.sons.select(); Array.prototype.forEach.call(document.querySelectorAll('#carte-r button'), function (x) { x.disabled = true; });
    APX.pont.appeler('reglage_essai', b.action).then(function (r) { occupe = false; if (!r || r.ok === false) { APX.sons.erreur(); APX.notifier((r && r.texte) || 'L’Atelier n’a pas répondu.'); dessiner(D); return; } dessiner(r); });
  }
  return { dessiner: dessiner, valider: valider, focus: focus, actif: function () { return B.length > 0; } };
}());
