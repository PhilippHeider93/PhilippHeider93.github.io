// Scroll-driven dissolve of the halftone portrait on the home page.
// As the page scrolls down, the portrait's dots stream towards the "PH" mark in the sticky header:
// they leave the head first, rise in an arc and fade out just below the header, so they never cross
// text or the mark. On the way back up, the stream flows back and rebuilds the portrait.
// The picture is a pure function of the scroll position. A dot's route is planned in window
// coordinates at the moment of its release, so it travels through the window while the page
// scrolls on. The static SVG stays in place at the top of the page and without JavaScript.
// When the reader asks for reduced motion, the dots only shrink and fade in place.
(function () {
  'use strict';

  var wrap = document.querySelector('.hero-portrait');
  var mark = document.querySelector('.logo-mark');
  if (!wrap || !mark || !window.matchMedia) return;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');

  // One canvas over the whole window, under the header and the text, never taking a click (.hero-vapour in site.css).
  var canvas = document.createElement('canvas');
  canvas.className = 'hero-vapour';
  canvas.setAttribute('aria-hidden', 'true');
  var ctx = canvas.getContext('2d');
  if (!ctx) return;
  document.body.appendChild(canvas);
  var header = document.querySelector('.header');

  var BUCKETS = 12;
  var WINDOW = 0.45;  // share of the scroll range over which one dot makes its whole journey
  var cache = {};
  var queued = false;

  function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }

  // Deterministic noise per dot, so the stream looks the same each time it plays.
  function noise(i, k) {
    var x = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453;
    return x - Math.floor(x);
  }

  function theme() {
    return document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
  }

  // Reads the dots back from the SVG path: "m dx dy" moves to a dot's left edge,
  // and the two arcs of radius r that follow draw the dot and return to that edge.
  // Coordinates are in the SVG's 0..1000 units.
  function dotsOf(mode) {
    if (cache[mode]) return cache[mode];
    var svg = wrap.querySelector('.hero-dots--' + mode);
    if (!svg) return null;
    var path = svg.querySelector('.dp-dots');
    var disc = svg.querySelector('.dp-bg');
    var d = path ? path.getAttribute('d') || '' : '';
    var re = /m(-?\d*\.?\d+)[\s,]*(-?\d*\.?\d+)a(\d*\.?\d+)/g;
    var x = 0, y = 0, m, i = 0, dots = [];
    while ((m = re.exec(d)) !== null) {
      x += parseFloat(m[1]);
      y += parseFloat(m[2]);
      var r = parseFloat(m[3]);
      dots.push({
        x: x + r, y: y, r: r,
        // Dots near the top of the head leave first; the noise keeps the front ragged.
        start: 0.4 * (y / 1000) + 0.15 * noise(i, 1),
        // Where in the mark the dot lands, and how its arc bends.
        tx: 0.18 + 0.64 * noise(i, 2), ty: 0.18 + 0.64 * noise(i, 3),
        lift: noise(i, 4), lean: noise(i, 5) - 0.5, run: noise(i, 6)
      });
      i += 1;
    }
    cache[mode] = {
      dots: dots,
      ink: path ? path.getAttribute('fill') || '#12333a' : '#12333a',
      disc: disc ? disc.getAttribute('fill') || 'transparent' : 'transparent'
    };
    return cache[mode];
  }

  function draw() {
    queued = false;
    var rect = wrap.getBoundingClientRect();
    var size = rect.width;
    // The dissolve starts once the portrait is in view and lasts 1.5 portrait heights of scroll.
    var start = Math.max(0, rect.top + window.scrollY - window.innerHeight * 0.55);
    var span = size * 1.5;
    var p = clamp((window.scrollY - start) / span, 0, 1);
    var move = reduce.matches ? 0 : 1;


    if (p <= 0) {
      wrap.classList.remove('is-dissolving');
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      return;
    }
    var set = dotsOf(theme());
    if (!set) return;
    wrap.classList.add('is-dissolving');

    var ratio = Math.min(window.devicePixelRatio || 1, 2);
    var w = Math.round(window.innerWidth * ratio), h = Math.round(window.innerHeight * ratio);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, w, h);
    if (p >= 1) return;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);

    var k = size / 1000;
    var logo = mark.getBoundingClientRect();
    var headerBottom = header ? header.getBoundingClientRect().bottom : 0;

    // The disc fades out over the first part of the scroll.
    var discAlpha = 1 - clamp(p / 0.45, 0, 1);
    if (discAlpha > 0) {
      ctx.globalAlpha = discAlpha;
      ctx.fillStyle = set.disc;
      ctx.beginPath();
      ctx.arc(rect.left + 500 * k, rect.top + 500 * k, 500 * k, 0, 6.2832);
      ctx.fill();
    }

    // Dots are batched by opacity: one path per bucket keeps the frame cheap.
    var buckets = [];
    for (var b = 0; b < BUCKETS; b++) buckets.push([]);
    var dots = set.dots;
    for (var i = 0; i < dots.length; i++) {
      var dot = dots[i];
      var t = clamp((p - dot.start) / WINDOW, 0, 1);
      // Fades steadily on the way, so the stream thins out before it reaches the mark.
      var alpha = 1 - t * t;
      if (alpha <= 0.02) continue;
      var x = rect.left + dot.x * k, y = rect.top + dot.y * k;
      if (t > 0 && move) {
        // Where the dot was when it left: the portrait has scrolled on since then.
        var x0 = x, y0 = rect.top + (window.scrollY - (start + dot.start * span)) + dot.y * k;
        var x3 = logo.left + dot.tx * logo.width, y3 = logo.top + dot.ty * logo.height;
        // Rise first, then run in along the header towards the mark.
        var x1 = x0 + dot.lean * 0.25 * size, y1 = y0 - (0.35 + 0.3 * dot.lift) * size;
        var x2 = x3 + Math.max(120, (0.35 + 0.25 * dot.run) * (x0 - x3)), y2 = y3 + (dot.lift - 0.5) * 30;
        var e = t * t * (3 - 2 * t);
        var u = 1 - e, a = u * u * u, bq = 3 * u * u * e, c = 3 * u * e * e, dq = e * e * e;
        x = a * x0 + bq * x1 + c * x2 + dq * x3;
        y = a * y0 + bq * y1 + c * y2 + dq * y3;
      }
      // A dot is gone before it reaches the header bar, so the header stays clean.
      alpha *= clamp((y - headerBottom) / 48, 0, 1);
      if (alpha <= 0.02) continue;
      var r = Math.max(0.6, dot.r * k * (1 - 0.65 * t));
      buckets[Math.min(BUCKETS - 1, Math.floor(alpha * BUCKETS))].push(x, y, r);
    }
    ctx.fillStyle = set.ink;
    for (var n = 0; n < BUCKETS; n++) {
      var list = buckets[n];
      if (!list.length) continue;
      ctx.globalAlpha = (n + 0.5) / BUCKETS;
      ctx.beginPath();
      for (var j = 0; j < list.length; j += 3) {
        ctx.moveTo(list[j] + list[j + 2], list[j + 1]);
        ctx.arc(list[j], list[j + 1], list[j + 2], 0, 6.2832);
      }
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  }

  function schedule() {
    if (!queued) { queued = true; window.requestAnimationFrame(draw); }
  }

  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('resize', schedule);
  if (reduce.addEventListener) reduce.addEventListener('change', schedule);
  new MutationObserver(schedule).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  schedule();
})();
