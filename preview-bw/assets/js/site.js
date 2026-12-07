/* Page behaviour for the black-and-white portfolio.
   - Dither background on every page (dither.js), the dithered orb in the home hero (orb.js).
   - Decrypt: the headline resolves from scrambled characters once, on first load
     (the idea of React Bits' DecryptedText, written here from scratch).
   - Spotlight: cards light up where the pointer is (the idea of React Bits'
     SpotlightCard and Magic Bento glow), via CSS variables.
 */
(function () {
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Background: React Bits Dither, slow ordered-dither waves behind the page.
  var HK = window.HK || {};
  var gl2 = !!document.createElement('canvas').getContext('webgl2');
  var bgRoot = document.querySelector('[data-bg]');
  if (bgRoot && gl2 && HK.mountDither) {
    HK.mountDither(bgRoot, {
      waveColor: [0.05, 0.05, 0.05], backgroundColor: 'transparent',
      colorNum: 4, pixelSize: 2, waveSpeed: 0.03, waveFrequency: 3, waveAmplitude: 0.3,
      mouseRadius: 0.6, mouseEffect: 'erase', clickRipple: false, intro: true
    });
  }

  // Orb: greyscale palette, only where WebGL2 is available
  var orbRoot = document.querySelector('[data-orb]');
  if (orbRoot && window.HK && window.HK.mountOrb) {
    var test = document.createElement('canvas').getContext('webgl2');
    if (test) {
      orbRoot.classList.add('has-webgl');
      // The orb is dithered in the same 2px grid as the background.
      window.HK.mountOrb(orbRoot, {
        colors: ['#ffffff', '#9a9a9a', '#1c1c1c'],
        backgroundColor: '#0a0a0a',
        size: 0.9,
        glow: 1.4,
        hoverIntensity: 1,
        dither: true,
        pixelSize: 2,
        levels: 5,
        peak: 1
      });
    }
  }

  // Decrypt: each character sits in a cell sized by the real (hidden) letter, so
  // the scrambled glyphs never change the layout. Finishes in about a second.
  var GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#%&*+=?/<>';
  document.querySelectorAll('[data-decrypt]').forEach(function (el) {
    if (reduce) return;
    var original = el.innerHTML;
    el.setAttribute('aria-label', el.textContent.replace(/\s+/g, ' ').trim());
    var glyphs = [];
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    var nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(function (node) {
      var frag = document.createDocumentFragment();
      node.nodeValue.split(/(\s+)/).forEach(function (part) {
        if (!part) return;
        if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
        var word = document.createElement('span');
        word.className = 'dc-word';
        word.setAttribute('aria-hidden', 'true');
        Array.prototype.forEach.call(part, function (ch) {
          var cell = document.createElement('span');
          cell.className = 'dc-cell';
          var ghost = document.createElement('span');
          ghost.className = 'dc-ghost';
          ghost.textContent = ch;
          var glyph = document.createElement('span');
          glyph.className = 'dc-glyph';
          glyph.textContent = ch;
          cell.appendChild(ghost);
          cell.appendChild(glyph);
          word.appendChild(cell);
          glyphs.push({ el: glyph, ch: ch });
        });
        frag.appendChild(word);
      });
      node.parentNode.replaceChild(frag, node);
    });
    var duration = 1100;
    var startAt = performance.now();
    var step = function (now) {
      var done = Math.floor(glyphs.length * Math.min(1, (now - startAt) / duration));
      glyphs.forEach(function (g, i) {
        g.el.textContent = i < done ? g.ch : GLYPHS[Math.floor(Math.random() * GLYPHS.length)];
      });
      if (done < glyphs.length) requestAnimationFrame(step);
      else { el.innerHTML = original; el.removeAttribute('aria-label'); }
    };
    requestAnimationFrame(step);
  });

  // Spotlight
  document.querySelectorAll('[data-spotlight]').forEach(function (card) {
    card.addEventListener('pointermove', function (e) {
      var r = card.getBoundingClientRect();
      card.style.setProperty('--x', (e.clientX - r.left) + 'px');
      card.style.setProperty('--y', (e.clientY - r.top) + 'px');
    });
  });

  // Project film loops: hold on the still for visitors who prefer reduced motion,
  // and only play the ones on screen.
  var loops = document.querySelectorAll('video[data-loop]');
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    loops.forEach(function (v) { v.removeAttribute('autoplay'); v.pause(); });
  } else if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { var p = e.target.play(); if (p && p.catch) p.catch(function () {}); }
        else e.target.pause();
      });
    }, { threshold: 0.1 });
    loops.forEach(function (v) { io.observe(v); });
  }
})();
