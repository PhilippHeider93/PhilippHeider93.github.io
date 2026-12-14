// Scroll-driven dissolve of the halftone portrait on the home page.
// Each dot rises, drifts and fades as the page scrolls down, and returns on the way back up:
// the picture is a pure function of the scroll position. The static SVG stays in place at the
// top of the page, without JavaScript, and when the reader asks for reduced motion.
(function () {
  'use strict';

  var wrap = document.querySelector('.hero-portrait');
  if (!wrap || !window.matchMedia) return;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  if (reduce.matches) return;

  var canvas = document.createElement('canvas');
  canvas.className = 'hero-vapour';
  canvas.setAttribute('aria-hidden', 'true');
  var ctx = canvas.getContext('2d');
  if (!ctx) return;
  wrap.appendChild(canvas);

  // The canvas reaches above and beside the portrait, so rising dots have room to travel.
  var PAD_X = 0.15, PAD_TOP = 0.7;
  var BUCKETS = 12;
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
      var cx = x + r, cy = y;
      // Dots near the top leave first; the noise keeps the front ragged, like vapour.
      var start = 0.42 * (cy / 1000) + 0.3 * noise(i, 1);
      dots.push({ x: cx, y: cy, r: r, start: start, rise: 0.25 + 0.55 * noise(i, 2),
        drift: noise(i, 3) - 0.5, phase: noise(i, 4) * 6.2832 });
      i += 1;
    }
    cache[mode] = {
      dots: dots,
      ink: path ? path.getAttribute('fill') || '#12333a' : '#12333a',
      disc: disc ? disc.getAttribute('fill') || 'transparent' : 'transparent'
    };
    return cache[mode];
  }

  function progress() {
    var rect = wrap.getBoundingClientRect();
    var top = rect.top + window.scrollY;
    var start = Math.max(0, top - window.innerHeight * 0.55);
    return clamp((window.scrollY - start) / (rect.height * 1.25), 0, 1);
  }

  function draw() {
    queued = false;
    var p = progress();
    if (p <= 0) {
      wrap.classList.remove('is-dissolving');
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      return;
    }
    var set = dotsOf(theme());
    if (!set) return;
    wrap.classList.add('is-dissolving');

    var size = wrap.clientWidth;
    var ratio = Math.min(window.devicePixelRatio || 1, 2);
    var w = Math.round(canvas.clientWidth * ratio), h = Math.round(canvas.clientHeight * ratio);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, w, h);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);

    var k = size / 1000, ox = PAD_X * size, oy = PAD_TOP * size;

    // The disc fades out over the first part of the scroll.
    var discAlpha = 1 - clamp(p / 0.6, 0, 1);
    if (discAlpha > 0) {
      ctx.globalAlpha = discAlpha;
      ctx.fillStyle = set.disc;
      ctx.beginPath();
      ctx.arc(ox + 500 * k, oy + 500 * k, 500 * k, 0, 6.2832);
      ctx.fill();
    }

    // Dots are batched by opacity: one path per bucket keeps the frame cheap.
    var buckets = [];
    for (var b = 0; b < BUCKETS; b++) buckets.push([]);
    var dots = set.dots;
    for (var i = 0; i < dots.length; i++) {
      var dot = dots[i];
      var q = clamp((p - dot.start) / 0.28, 0, 1);
      var e = q * q;
      var alpha = Math.pow(1 - q, 1.5);
      if (alpha <= 0.02) continue;
      var x = ox + dot.x * k + (dot.drift * 0.25 * size + Math.sin(e * 6 + dot.phase) * 0.02 * size) * e;
      var y = oy + dot.y * k - dot.rise * size * e;
      var r = dot.r * k * (1 - 0.5 * e);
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
  reduce.addEventListener('change', function () {
    if (reduce.matches) { wrap.classList.remove('is-dissolving'); canvas.remove(); window.removeEventListener('scroll', schedule); }
  });
  new MutationObserver(schedule).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  schedule();
})();
