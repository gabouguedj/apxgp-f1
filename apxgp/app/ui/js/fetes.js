
(function () {
  'use strict';
  var N = null, D = null;                         // {niveau, titre} ; la liste des duels ouverts
  function lire(c) { return APX.stockage.lire(c, null); }
  function occupe() { return APX.saison && APX.saison.voileOuvert && APX.saison.voileOuvert(); }
  function son(nom) { if (!(APX.musique && APX.musique.petit(nom))) { if (APX.sons.eclat) APX.sons.eclat(); } }
  function niveau() {
    var vu = lire('niveau_vu'); if (!N || vu == null || N.niveau <= vu) return false;
    APX.stockage.ecrire('niveau_vu', N.niveau); son('niveau_gagne'); APX.notifier('Niveau ' + N.niveau + ' ! ' + (N.titre || ''), 4200); return true;
  }
  function duel() {
    var vus = lire('duels_vus'), l = D && vus ? D.filter(function (d) { return vus.indexOf(d.id) < 0; }) : []; if (!l.length) return false;
    APX.stockage.ecrire('duels_vus', D.map(function (d) { return d.id; })); son('porte_duel');
    APX.notifier(l.length > 1 ? l.length + ' duels viennent de s’ouvrir' : 'Un duel vient de s’ouvrir : ' + l[0].titre, 4200); return true;
  }
  APX.fetes = {
    remplir: function (d) {
      var x = ((d || {}).notes || {}).xp, u = (d || {}).duels; N = x && x.niveau ? { niveau: x.niveau, titre: x.titre } : null; D = u && u.ok && u.duels ? u.duels : null;
      if (N && lire('niveau_vu') == null) APX.stockage.ecrire('niveau_vu', N.niveau);
      if (D && lire('duels_vus') == null) APX.stockage.ecrire('duels_vus', D.map(function (d) { return d.id; }));
    },
    voir: function (onglet) { if (occupe()) return false; return onglet === 'entrainements' ? duel() : niveau(); }
  };
})();
