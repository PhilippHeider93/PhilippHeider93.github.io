// Scroll-driven dissolve of the halftone portrait on the home page.
// As the page scrolls down, the dots gather into a stream of vapour that rises above the head
// and then drifts to the left; on the way back up, the stream flows back into the portrait.
// A dot that has left the portrait floats in the window: its route is planned in window
// coordinates at the moment of its release, so the stream stays in view below the header while
// the hero scrolls away. The picture is a pure function of the scroll position. The static SVG
// stays in place at the top of the page and without JavaScript. When the reader asks for reduced
// motion, the dots only shrink and fade in place: no dot moves.
(function () {
  'use strict';

  var wrap = document.querySelector('.hero-portrait');
  if (!wrap || !window.matchMedia) return;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');

  // The canvas covers the window and lies behind all content (see .hero-vapour in site.css).
  var canvas = document.createElement('canvas');
  canvas.className = 'hero-vapour';
  canvas.setAttribute('aria-hidden', 'true');
  var ctx = canvas.getContext('2d');
  if (!ctx) return;
  wrap.appendChild(canvas);
  var header = document.querySelector('.header');

  var BUCKETS = 12;
  var WINDOW = 0.5;   // share of the scroll range over which one dot makes its whole journey
  var cache = {};
  var queued = false;

  function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }

  // Deterministic noise per dot, so the dissolve looks the same each time it plays.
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
        start: 0.34 * (y / 1000) + 0.16 * noise(i, 1),
        spread: noise(i, 2) - 0.5, gather: noise(i, 3), rise: noise(i, 4),
        band: noise(i, 5), reach: noise(i, 6),
        phase: noise(i, 7) * 6.2832, wobble: 0.012 + noise(i, 8) * 0.03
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
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);

    var k = size / 1000;
    var move = reduce.matches ? 0 : 1;
    var ceiling = (header ? header.getBoundingClientRect().bottom : 0) + 18;

    // The disc fades out over the first part of the scroll.
    var discAlpha = 1 - clamp(p / 0.5, 0, 1);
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
      var alpha = 1 - t * t * t;
      if (alpha <= 0.02) continue;
      var x = rect.left + dot.x * k, y = rect.top + dot.y * k;
      if (t > 0 && move) {
        // Where the dot was when it left the portrait: the portrait has scrolled on since then.
        var top0 = rect.top + (window.scrollY - (start + dot.start * span));
        var x0 = x, y0 = top0 + dot.y * k;
        // Route in window coordinates: gather above the head, rise to a band below the header,
        // then drift left along that band, rising a little more.
        var gx = rect.left + (520 + dot.spread * 120) * k;
        var x1 = x0 * 0.3 + gx * 0.7, y1 = y0 - (0.16 + 0.08 * dot.gather) * size;
        var band = Math.max(ceiling + dot.band * 0.25 * size, top0 - (0.18 + 0.14 * dot.rise) * size);
        var x2 = gx - 0.15 * size, y2 = band;
        var x3 = rect.left - (2.1 + 0.6 * dot.reach) * size, y3 = Math.max(ceiling, band - (0.08 + 0.1 * dot.rise) * size);
        var u = 1 - t, a = u * u * u, bq = 3 * u * u * t, c = 3 * u * t * t, dq = t * t * t;
        x = a * x0 + bq * x1 + c * x2 + dq * x3;
        y = a * y0 + bq * y1 + c * y2 + dq * y3;
        // A sideways wobble that grows as the vapour travels.
        y += Math.sin(t * 10 + dot.phase) * dot.wobble * size * t;
      }
      var r = dot.r * k * (1 - 0.4 * t);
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
