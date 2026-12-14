// Sets the colour theme before the page paints: a stored choice wins, otherwise the system setting.
(function () {
  var theme = 'light';
  try {
    var stored = localStorage.getItem('theme');
    if (stored === 'dark' || stored === 'light') theme = stored;
    else if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) theme = 'dark';
  } catch (e) { /* storage blocked: keep light */ }
  document.documentElement.setAttribute('data-theme', theme);
})();
