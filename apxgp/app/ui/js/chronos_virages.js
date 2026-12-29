
(function () {
  'use strict';
  var X = null, k = 0;
  var SUJETS = [['freinage', 'Freinage'], ['trajectoire', 'Trajectoire'], ['vitesse', 'Vitesse'], ['rapports', 'Rapports']];
  function T(s) { return APX.texte(String(s == null ? '' : s)); }
  function sec(x) { return x == null ? '—' : x.toFixed(2).replace('.', ','); }
  function signe(x) { return x == null ? '—' : (x > 0.004 ? '+' : x < -0.004 ? '−' : '') + Math.abs(x).toFixed(2).replace('.', ','); }
  function cher(x) { return x == null ? 'nr' : x >= 1.5 ? 'n4' : x >= 0.8 ? 'n3' : x >= 0.3 ? 'n2' : 'n1'; }          // secondes perdues [C]
  function note(n) { return n == null ? 'nr' : n >= 85 ? 'n1' : n >= 70 ? 'n2' : n >= 50 ? 'n3' : 'n4'; }             // mêmes seuils que ecran_mode.js
  function de(id) { var c = X && X.ok && X.circuits ? X.circuits[id] : null; return c && c.virages.length ? c : null; }
  function detail(v) {
    var ph = v.relance_ecart == null ? (v.relance_ia == null ? 'Le virage d’après suit tout de suite : pas de relance à chronométrer.' : '')
      : v.relance_ecart > v.ecart ? 'Le plus gros se perd à la relance.' : 'Le plus gros se perd dans le virage.';
    var pr = v.progres == null ? '' : Math.abs(v.progres) < 0.05 ? 'Même temps qu’à tes débuts.' : v.progres < 0 ? '<em class="n1">' + sec(-v.progres) + ' s de mieux</em> qu’à tes débuts.' : '<em class="n3">' + sec(v.progres) + ' s de plus</em> qu’à tes débuts.';
    return '<h4><i>' + T(v.numero) + '</i>' + T(v.virage) + '</h4>' + SUJETS.map(function (s) { var n = v.sujets[s[0]]; return '<div class="cv-s"><span>' + s[1] + '</span><u><i class="' + note(n) + '" style="width:' + (n || 0) + '%"></i></u><b class="' + note(n) + '">' + (n == null ? '—' : n) + '</b></div>'; }).join('') +
      '<p>' + [ph, pr].filter(Boolean).join(' ') + '</p><button type="button" class="cv-go">Travailler ce virage</button>';
  }
  APX.chronos = {
    remplir: function (d) { X = d || null; },
    a: function (id) { return !!de(id); },
    debut: function () { k = 0; },
    choisi: function (id) { var c = de(id); return c ? c.virages[Math.min(k, c.virages.length - 1)] : null; },
    html: function (c) {
      var q = de(c.id); if (!q) return ''; k = Math.min(k, q.virages.length - 1);
      var max = Math.max.apply(null, q.virages.map(function (v) { return v.perdu || 0; }).concat([0.5])), n = q.virages.length;
      return '<div class="chronos-v' + (n > 10 ? ' serre' : '') + '" data-ligne="virages_c"><div class="cv-g"><div class="cv-plan">' + APX.trace(c.id, 'grande') + '</div><div class="cv-d">' + detail(q.virages[k]) + '</div></div>' +
        '<div class="cv-t"><div class="cv-r"><span><b class="' + cher(q.perdu == null ? null : q.perdu / n) + '">' + (q.perdu == null ? '—' : q.perdu.toFixed(1).replace('.', ',') + ' s') + '</b> à prendre à l’IA sur un tour</span>' +
        (q.progres == null || Math.abs(q.progres) < 0.05 ? '' : '<span><b class="' + (q.progres < 0 ? 'n1' : 'n3') + '">' + Math.abs(q.progres).toFixed(1).replace('.', ',') + ' s</b> ' + (q.progres < 0 ? 'de mieux' : 'de plus') + ' qu’à tes débuts</span>') +
        (n < q.en_tout ? '<span>' + n + ' virages chronométrés sur ' + q.en_tout + '</span>' : '') + '</div>' +
        '<div class="cv-l cv-tete"><span></span><span>Virage</span><span>Ton<br>meilleur</span><span>Ta<br>moyenne</span><span>IA à<br>100 %</span><span>Écart<br>virage</span><span>Écart<br>relance</span><span>Perdu<br>en tout</span><span>Depuis<br>le début</span></div>' +
        '<div class="cv-liste">' + q.virages.map(function (v, i) {
          return '<div class="cv-l' + (i === k ? ' choisi' : '') + '" data-k="' + i + '"><i class="nu">' + T(v.numero) + '</i><b class="nom">' + T(v.virage) + '</b><span>' + sec(v.meilleur) + '</span><span class="moi">' + sec(v.recent) + '</span><span>' + sec(v.ia) + '</span>' +
            '<span class="' + cher(v.ecart) + ' c">' + signe(v.ecart) + '</span><span class="' + cher(v.relance_ecart) + ' c">' + signe(v.relance_ecart) + '</span>' +
            '<span class="p"><u><i class="' + cher(v.perdu) + '" style="width:' + Math.max(0, Math.min(100, Math.round(100 * (v.perdu || 0) / max))) + '%"></i></u><b class="' + cher(v.perdu) + '">' + signe(v.perdu) + '</b></span>' +
            '<span class="' + (v.progres == null ? '' : v.progres <= -0.05 ? 'n1 c' : v.progres >= 0.05 ? 'n3 c' : '') + '">' + signe(v.progres) + '</span></div>'; }).join('') + '</div>' +
        '<p class="cv-leg"><b>Virage</b> : du freinage à 20 m après la corde. <b>Relance</b> : de là au freinage d’après. En secondes. Moyenne de tes ' + X.recents + ' derniers passages, sans les ratés.</p></div></div>';
    },
    // Après chaque dessin : la souris choisit une ligne ; le bouton envoie à l'entraînement. quand(i) : un virage choisi ; aller() : « Travailler ce virage »
    brancher: function (c, quand, aller) {
      var z = APX.$('#mode-competences .chronos-v'), q = de(c.id); if (!z || !q) return;
      APX.$$('.cv-liste .cv-l', z).forEach(function (e) { e.addEventListener('click', function () { APX.chronos.choisir(c, +e.dataset.k); quand(); }); });
      this.montrer(c, aller);
    },
    montrer: function (c, aller) {
      var z = APX.$('#mode-competences .chronos-v'), q = de(c.id); if (!z || !q) return; if (aller) this.aller = aller; var moi = this;
      APX.$$('.cv-liste .cv-l', z).forEach(function (e, i) { e.classList.toggle('choisi', i === k); });
      APX.$('.cv-d', z).innerHTML = detail(q.virages[k]); APX.$('.cv-go', z).addEventListener('click', function () { moi.aller(); });
      var e = APX.$('.cv-liste .choisi', z), l = APX.$('.cv-liste', z); if (e.offsetTop < l.scrollTop) l.scrollTop = e.offsetTop; else if (e.offsetTop + e.offsetHeight > l.scrollTop + l.clientHeight) l.scrollTop = e.offsetTop + e.offsetHeight - l.clientHeight;
    },
    choisir: function (c, i) { var q = de(c.id); if (!q || i < 0 || i >= q.virages.length || i === k) return false; k = i; APX.sons.tick(i % 7); this.montrer(c); return true; },
    bouger: function (c, sens) { return this.choisir(c, k + sens); }
  };
})();
