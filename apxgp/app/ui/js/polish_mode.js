
(function () {
  'use strict';
  var COULEURS = {
    bronze: ['#FFB27A', '#C8692F', '#7A3A14'],
    argent: ['#FFFFFF', '#B9C6D6', '#6E7E93'],
    or:     ['#FFF0A0', '#FFC21A', '#B07800'],
    marco:  ['#FF8A98', '#FF2D55', '#8E0F25']
  };
  function reduit() { return APX.mouvementReduit && APX.mouvementReduit(); }
  function demo() { return APX.pont && APX.pont.estFaux && APX.pont.estFaux(); }

  // ------------------------------------------------------------------ ressort
  function profondeur(el) { var w = el.getBoundingClientRect().width || 100; return Math.max(0.94, Math.min(0.985, 1 - 6 / w)); }
  document.addEventListener('pointerdown', function (e) {
    var b = e.target.closest && e.target.closest('#ecran-mode button');
    if (!b || reduit()) return;
    var s = profondeur(b);
    b.animate([{ scale: 1 }, { scale: s }], { duration: 90, easing: 'cubic-bezier(.3,.7,.4,1)', fill: 'forwards' });
    function lacher() {
      document.removeEventListener('pointerup', lacher, true); document.removeEventListener('pointercancel', lacher, true);
      b.getAnimations().forEach(function (a) { if (a.effect && a.effect.getKeyframes().some(function (k) { return 'scale' in k; })) a.cancel(); });
      b.animate([{ scale: s }, { scale: 1 + (1 - s) / 2, offset: 0.42 }, { scale: 1 - (1 - s) / 10, offset: 0.74 }, { scale: 1 }],
                { duration: 460, easing: 'cubic-bezier(.2,1.45,.35,1)' });
    }
    document.addEventListener('pointerup', lacher, true); document.addEventListener('pointercancel', lacher, true);
  }, true);

  // ------------------------------------------------------------------ médaille
  function medaille(slot, type) {
    var c = COULEURS[type] || COULEURS.or;
    if (reduit()) {
      slot.classList.add('gagnee');
      slot.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 240 });
      return;
    }
    var r = slot.getBoundingClientRect();
    var grande = document.createElement('kp-medaille');
    grande.className = 'med med-' + type + ' gagnee';
    grande.style.cssText = 'left:' + (r.left + r.width / 2) + 'px;top:' + (r.top + r.height / 2) + 'px;width:' + r.width + 'px;height:' + r.height + 'px';
    document.body.appendChild(grande);
    var dx = window.innerWidth / 2 - (r.left + r.width / 2), dy = window.innerHeight * 0.42 - (r.top + r.height / 2);
    var vol = grande.animate([
      { translate: dx + 'px ' + dy + 'px', scale: 0.2, opacity: 0, rotate: 'y -160deg' },
      { translate: dx + 'px ' + dy + 'px', scale: 4.6, opacity: 1, rotate: 'y 0deg', offset: 0.32 },
      { translate: dx + 'px ' + dy + 'px', scale: 4.2, opacity: 1, rotate: 'y 0deg', offset: 0.58 },
      { translate: '0px 0px', scale: 1.14, opacity: 1, rotate: 'y 0deg', offset: 0.9 },
      { translate: '0px 0px', scale: 1, opacity: 1, rotate: 'y 0deg' }
    ], { duration: 1700, easing: 'cubic-bezier(.2,.9,.3,1)' });
    if (!demo() && APX.sons) { APX.sons.eclat(); setTimeout(function () { APX.sons.confirmer(type === 'marco' ? 7 : type === 'or' ? 5 : 3); }, 1480); }
    vol.finished.then(function () {
      grande.remove(); slot.classList.add('gagnee');
      slot.animate([{ scale: 1.14 }, { scale: 0.96, offset: 0.5 }, { scale: 1 }], { duration: 380, easing: 'cubic-bezier(.2,1.45,.35,1)' });
      eclats(slot, c);
      var t = slot.closest('.ticket'); if (t) t.classList.add('vient-de-gagner');
    }).catch(function () { grande.remove(); slot.classList.add('gagnee'); });
  }
  function eclats(slot, c) {
    if (!slot.offsetParent) return;
    var r = slot.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    for (var k = 0; k < 13; k++) {
      var e = document.createElement('kp-eclat');
      var ang = ((k * 61.8) % 100) / 100 * Math.PI * 2, dist = r.width * (1.4 + ((k * 38.2) % 100) / 100 * 1.6);
      e.style.cssText = 'left:' + cx + 'px;top:' + cy + 'px;background:' + c[k % 2] + ';width:' + (r.width * 0.16) + 'px;height:' + (r.width * 0.16) + 'px';
      document.body.appendChild(e);
      e.animate([{ translate: '0 0', scale: 1, opacity: 1 },
                 { translate: Math.cos(ang) * dist + 'px ' + Math.sin(ang) * dist + 'px', scale: 0.2, opacity: 0 }],
                { duration: 700 + (k % 4) * 90, easing: 'cubic-bezier(.15,.8,.3,1)' }).finished.then(function () { this.remove(); }.bind(e));
    }
  }
  APX.polish = { medaille: medaille };
})();
