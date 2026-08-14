// Purelane shared animation system.
// Original prototype JS ran once against a static page. Rewritten so each
// section re-inits itself after theme-editor loads (shopify:section:load),
// which is what keeps add/remove/reorder from breaking animations.
(function () {
  'use strict';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- reveal on scroll ---------- */
  var ro = null;
  function getObserver() {
    if (ro || reduce) return ro;
    ro = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (e.isIntersecting) {
          e.target.classList.add('in');
          ro.unobserve(e.target);
        }
      });
    }, { rootMargin: '0px 0px -12% 0px', threshold: 0.12 });
    return ro;
  }
  function initReveals(root) {
    var els = root.querySelectorAll('.rv:not(.in)');
    if (reduce || !('IntersectionObserver' in window)) {
      els.forEach(function (el) { el.classList.add('in'); });
      return;
    }
    var obs = getObserver();
    els.forEach(function (el) { obs.observe(el); });
  }

  /* ---------- hero stage: 1 -> 2 -> 3 products ---------- */
  // Ported from the prototype: autoplay 3.8s, pauses on hover and off-screen,
  // dots are real buttons. Scoped per section so editor re-loads re-init.
  function initHeroStage(root) {
    var stage = root.querySelector('[data-hstage]');
    if (!stage) return;
    var slides = stage.querySelectorAll('.hslide');
    if (!slides.length) return;
    var dots = root.querySelectorAll('[data-hdots] button');
    var i = 0, timer = null;
    function go(n) {
      i = (n + slides.length) % slides.length;
      slides.forEach(function (s, j) { s.classList.toggle('on', j === i); });
      dots.forEach(function (d, j) { d.classList.toggle('on', j === i); });
    }
    function play() { if (!timer && !reduce) timer = setInterval(function () { go(i + 1); }, 3800); }
    function stop() { if (timer) { clearInterval(timer); timer = null; } }
    dots.forEach(function (d, j) {
      d.addEventListener('click', function () { stop(); go(j); play(); });
    });
    stage.addEventListener('mouseenter', stop);
    stage.addEventListener('mouseleave', play);
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (es) {
        es.forEach(function (e) { e.isIntersecting ? play() : stop(); });
      }, { threshold: 0.2 }).observe(stage);
    } else { play(); }
  }

  /* ---------- hero parallax (scroll + mouse) ---------- */
  // No registry: query live each frame. Sections come and go in the editor;
  // this is always current and needs no cleanup.
  var raf = null, mx = 0, my = 0;
  function frame() {
    raf = null;
    var y = window.scrollY || window.pageYOffset;
    /* prototype: header slides from top:38px to top:10px past the ticker */
    var hdr = document.querySelector('.header');
    if (hdr) hdr.classList.toggle('up', y > 90);
    if (!reduce) {
      var waves = document.querySelectorAll('[data-water] .wl');
      for (var w = 0; w < waves.length; w++) {
        var d = [0.05, 0.09, 0.03, 0.02][w % 4] || 0.05;
        waves[w].style.setProperty('--px', (mx * d * 130).toFixed(1) + 'px');
        waves[w].style.setProperty('--py', (-y * d + my * d * 90).toFixed(1) + 'px');
      }
      var prods = document.querySelectorAll('[data-hero-product]');
      for (var p = 0; p < prods.length; p++) {
        var f = Math.min(y / 700, 1);
        prods[p].style.transform = 'translate3d(' + (mx * -16).toFixed(2) + 'px,' + (-f * 54 + my * -10).toFixed(2) + 'px,0) scale(' + (1 - f * 0.06).toFixed(3) + ')';
        prods[p].style.opacity = (1 - f * 0.55).toFixed(3);
      }
    }
    pickScene();
    syncRail();
  }
  function onScroll() { if (!raf) raf = requestAnimationFrame(frame); }
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);
  if (!reduce && window.matchMedia('(min-width: 1024px)').matches) {
    window.addEventListener('mousemove', function (e) {
      mx = (e.clientX / window.innerWidth - 0.5) * 2;
      my = (e.clientY / window.innerHeight - 0.5) * 2;
      onScroll();
    }, { passive: true });
  }

  /* ---------- scene crossfade (scroll driven, deterministic) ---------- */
  // Ported from the prototype. Zones are sections carrying data-scene=N;
  // the scene stage lives in theme.liquid. Live queries mean reordering or
  // removing sections in the editor just works.
  var sceneEls = document.querySelectorAll('#scenes .scene');
  var stage = document.getElementById('scenes');
  var current = 0;
  function setScene(n) {
    if (n === current || !n) return;
    current = n;
    sceneEls.forEach(function (s, i) { s.classList.toggle('on', i + 1 === n); });
    if (stage) stage.setAttribute('data-d', String(n));
  }
  function pickScene() {
    var zones = document.querySelectorAll('[data-scene]');
    var focus = window.scrollY + window.innerHeight * 0.5;
    var n = 1;
    for (var i = 0; i < zones.length; i++) {
      var top = 0, el = zones[i];
      while (el) { top += el.offsetTop; el = el.offsetParent; }
      if (top <= focus) n = parseInt(zones[i].getAttribute('data-scene'), 10) || n;
    }
    setScene(n);
  }

  /* ---------- rail sync (prototype: section progress dots) ---------- */
  // Chrome lives in theme.liquid; targets are re-queried per frame so dots
  // for removed sections simply never light up.
  var railLinks = [].slice.call(document.querySelectorAll('.rail a'));
  function syncRail() {
    if (!railLinks.length) return;
    // prototype focus: 0.42 × viewport (scene crossfade above uses 0.5)
    var focus = window.scrollY + window.innerHeight * 0.42;
    var idx = 0;
    for (var i = 0; i < railLinks.length; i++) {
      var t = document.querySelector(railLinks[i].getAttribute('href'));
      if (!t) continue;
      var top = 0, el = t;
      while (el) { top += el.offsetTop; el = el.offsetParent; }
      if (top <= focus) idx = i;
    }
    railLinks.forEach(function (a, i) { a.classList.toggle('on', i === idx); });
  }

  /* ---------- proof rotator ---------- */
  // Ported from the prototype: rotates the product showcase every 2.9s,
  // pauses off-screen and honours reduced motion. Scoped per section.
  function initRot(root) {
    var rot = root.querySelector('[data-rot]');
    if (!rot) return;
    var imgs = rot.querySelectorAll('.frame .pimg');
    if (!imgs.length) return;
    var dots = rot.querySelectorAll('.dots i');
    var capB = rot.querySelector('.cap b');
    var capS = rot.querySelector('.cap span');
    var ri = 0, rtimer = null;
    function rstep() {
      imgs[ri].classList.remove('on');
      if (dots[ri]) dots[ri].classList.remove('on');
      ri = (ri + 1) % imgs.length;
      imgs[ri].classList.add('on');
      if (dots[ri]) dots[ri].classList.add('on');
      if (capB) capB.textContent = imgs[ri].getAttribute('data-name');
      if (capS) capS.textContent = imgs[ri].getAttribute('data-note');
    }
    if (!reduce) {
      new IntersectionObserver(function (es) {
        es.forEach(function (e) {
          if (e.isIntersecting && !rtimer) rtimer = setInterval(rstep, 2900);
          else if (!e.isIntersecting && rtimer) { clearInterval(rtimer); rtimer = null; }
        });
      }, { threshold: 0.25 }).observe(rot);
    }
  }

  /* ---------- init ---------- */
  function init(root) {
    initReveals(root);
    initHeroStage(root);
    initRot(root);
    if (root.querySelector && root.querySelector('[data-hero-product]')) {
      var prod = root.querySelector('[data-hero-product]');
      if (!reduce && prod.animate) {
        prod.animate(
          [{ filter: 'drop-shadow(0 34px 54px rgba(2,20,19,.6))' },
           { filter: 'drop-shadow(0 42px 68px rgba(2,20,19,.68))' },
           { filter: 'drop-shadow(0 34px 54px rgba(2,20,19,.6))' }],
          { duration: 7000, iterations: Infinity, easing: 'ease-in-out' }
        );
      }
    }
  }
  document.addEventListener('DOMContentLoaded', function () { init(document); });
  // Dawn reloads sections over AJAX in the editor; re-init each one.
  document.addEventListener('shopify:section:load', function (e) { init(e.target); });
  document.addEventListener('shopify:section:select', function (e) { init(e.target); });
  document.addEventListener('shopify:section:deselect', onScroll);
  // Drawer links navigate to same-page sections; Dawn leaves the drawer open
  // over the scrolled page, so close it on any drawer link click.
  document.addEventListener('click', function (e) {
    var a = e.target.closest ? e.target.closest('.menu-drawer a') : null;
    if (a) {
      var d = document.getElementById('Details-menu-drawer-container');
      if (d) d.open = false;
    }
  });
  if (document.readyState !== 'loading') { init(document); frame(); }
})();
