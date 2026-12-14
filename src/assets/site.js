// The theme button, the email link and the copy buttons. The page is complete without this file.
(function () {
  var root = document.documentElement;

  var toggle = document.querySelector('[data-theme-toggle]');
  function labelToggle() {
    if (!toggle) return;
    toggle.setAttribute('aria-label', root.getAttribute('data-theme') === 'dark' ? 'Use the light theme' : 'Use the dark theme');
  }
  labelToggle();
  if (toggle) {
    toggle.addEventListener('click', function () {
      var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('theme', next); } catch (e) { /* not stored: the choice lasts for this page */ }
      labelToggle();
    });
  }

  // The address is joined here, so the HTML holds no mailto link for address harvesters.
  Array.prototype.forEach.call(document.querySelectorAll('[data-mail]'), function (a) {
    var parts = a.getAttribute('data-mail').split('|');
    var address = parts[0] + '@' + parts[1];
    a.setAttribute('href', 'mailto:' + address);
    if (a.hasAttribute('data-mail-show')) a.textContent = address;
  });

  if (!navigator.clipboard) return;
  Array.prototype.forEach.call(document.querySelectorAll('.code'), function (figure) {
    var button = figure.querySelector('.code-copy');
    var code = figure.querySelector('pre code');
    if (!button || !code) return;
    button.hidden = false;
    button.addEventListener('click', function () {
      navigator.clipboard.writeText(code.textContent).then(function () {
        button.textContent = 'Copied';
        setTimeout(function () { button.textContent = 'Copy'; }, 1600);
      }, function () { button.textContent = 'Copy failed'; });
    });
  });
})();
