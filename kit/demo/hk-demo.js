// hk-demo.js · kit-demo v1.0.0
// Small behaviour shared by every demo page. Load with `defer`.
// - .hk-copy buttons copy the <code> in their .hk-prompt.
// - iframes with data-src load only when the value isn't a REPLACE_ placeholder;
//   otherwise the sibling .hk-empty message shows.

(function () {
  function fallbackCopy(text) {
    var t = document.createElement('textarea');
    t.value = text;
    t.setAttribute('readonly', '');
    t.style.position = 'absolute';
    t.style.left = '-9999px';
    document.body.appendChild(t);
    t.select();
    try { document.execCommand('copy'); } catch (e) { /* nothing else to try */ }
    document.body.removeChild(t);
  }

  document.querySelectorAll('.hk-copy').forEach(function (button) {
    button.addEventListener('click', function () {
      var code = button.closest('.hk-prompt').querySelector('code');
      var text = code ? code.textContent : '';
      var done = function () {
        button.textContent = 'Copied';
        setTimeout(function () { button.textContent = 'Copy'; }, 1500);
      };
      try {
        navigator.clipboard.writeText(text).then(done, function () { fallbackCopy(text); done(); });
      } catch (e) {
        fallbackCopy(text);
        done();
      }
    });
  });

  document.querySelectorAll('iframe[data-src]').forEach(function (frame) {
    var src = frame.getAttribute('data-src') || '';
    var empty = frame.parentElement.querySelector('.hk-empty');
    if (src && src.indexOf('REPLACE') !== 0) {
      frame.src = src;
    } else {
      frame.hidden = true;
      if (empty) empty.hidden = false;
    }
  });
})();
