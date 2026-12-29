
(function () {
  var etat = null, voile = null, occupe = false;
  function el(t, c, x) { var e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; }
  function actif() { return etat && etat.joueurs.filter(function (j) { return j.actif; })[0]; }
  function bouton() {
    var b = document.getElementById('mode-joueur'), j = actif(); if (!b) return;
    b.hidden = !j; if (!j) return; b.innerHTML = ''; var i = el('img'); i.src = 'fonds/joueur_' + j.cle + '.png'; i.alt = ''; b.appendChild(i); b.appendChild(el('span', '', j.nom));
  }
  function fermer() { if (voile && !occupe) { voile.remove(); voile = null; } }
  function carte(j) {
    var c = el('button', 'jo-carte' + (j.actif ? ' jo-actif' : '')); c.type = 'button'; var i = el('img'); i.src = 'fonds/joueur_' + j.cle + '.png'; i.alt = ''; c.appendChild(i);
    c.appendChild(el('b', '', j.nom)); c.appendChild(el('em', '', j.tours ? 'Niveau ' + j.niveau + (j.titre ? ' · ' + j.titre : '') : 'Pas encore arrivé'));
    var s = el('div', 'jo-stats'); [['Points', Number(j.points || 0).toLocaleString('fr-FR')], ['Tours', j.tours || 0], ['Note', j.note === null || j.note === undefined ? '–' : j.note]].forEach(function (x) { var d = el('span'); d.appendChild(el('small', '', x[0])); d.appendChild(el('strong', '', x[1])); s.appendChild(d); }); c.appendChild(s);
    c.appendChild(el('span', 'jo-choix', j.actif ? 'Au volant' : 'Prendre le volant')); c.addEventListener('click', function () { if (occupe) return; if (j.actif) return fermer(); changer(j); }); return c;
  }
  function changer(j) {
    occupe = true; var d = voile.querySelector('.jo-dit'); d.textContent = j.nom + ' arrive… Je range les affaires de ' + actif().nom + '. La première fois, ça prend une minute ou deux.'; voile.classList.add('jo-attend');
    APX.pont.appeler('joueur', j.cle).then(function (r) {
      occupe = false; if (r && r.ok && r.actif === j.cle) { location.reload(); return; }
      if (voile) { voile.classList.remove('jo-attend'); d.textContent = (r && r.texte) || 'Le changement n\'a pas marché. Rien n\'est perdu.'; }
    }, function () { occupe = false; if (voile) { voile.classList.remove('jo-attend'); d.textContent = 'Le changement n\'a pas marché. Rien n\'est perdu.'; } });
  }
  function ouvrir() {
    if (voile || !etat) return; voile = el('div', 'jo-voile'); var b = el('div', 'jo-boite'); b.appendChild(el('h2', '', 'Qui prend le volant ?')); var r = el('div', 'jo-rangee'); etat.joueurs.forEach(function (j) { r.appendChild(carte(j)); }); b.appendChild(r);
    b.appendChild(el('p', 'jo-dit', 'Chacun a ses tours, ses notes, ses points et ses records. Rien ne se mélange.')); voile.appendChild(b); voile.addEventListener('click', function (e) { if (e.target === voile) fermer(); }); document.body.appendChild(voile);
  }
  document.addEventListener('keydown', function (e) { if (voile && e.key === 'Escape') { e.stopPropagation(); e.preventDefault(); fermer(); } }, true);
  function depart(n) {
    if (!window.APX || !APX.pont || !document.getElementById('mode-joueur')) { if (n < 60) setTimeout(function () { depart(n + 1); }, 500); return; }
    document.getElementById('mode-joueur').addEventListener('click', ouvrir);
    APX.pont.appeler('joueur', 'voir').then(function (r) { if (r && r.joueurs) { etat = r; bouton(); } else if (n < 6) setTimeout(function () { depart(n + 1); }, 3000); }, function () {});
  }
  setTimeout(function () { depart(0); }, 1500);
})();
