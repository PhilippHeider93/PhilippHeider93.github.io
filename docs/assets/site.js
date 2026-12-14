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

  // Home: the header shows the name only once the hero's name has scrolled under the header,
  // so the page never shows the name twice.
  var heroName = document.querySelector('.home .hero h1');
  var header = document.querySelector('.header');
  if (heroName && header) {
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        document.body.classList.toggle('name-in-header', !entries[0].isIntersecting);
      }, { rootMargin: '-' + header.offsetHeight + 'px 0px 0px 0px' }).observe(heroName);
    } else {
      document.body.classList.add('name-in-header');
    }
  }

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
