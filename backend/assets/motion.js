/* Nexus motion layer — anime.js + native fallback (68-bo'lim + flagship v2).
 *
 * Oflayn: anime.js repo ichida (`assets/vendor/anime.min.js`), CDN yo'q.
 * Yaxshilanishlar:
 *  - yuqorida scroll-progress lazer chizig'i
 *  - hero Ken Burns (CSS) + parallaks
 *  - kartalar uchun 3D tilt va radial yorug'lik (--tilt-x/y, --glare-x/y)
 *  - scroll-reveal hech qachon `opacity: 0` da qotib qolmaydi (fallback pass)
 *  - sanagichlar va progress barlar
 *  - `prefers-reduced-motion: reduce` da avtomatik harakat to'xtaydi, lekin
 *    foydalanuvchi ko'rinadigan "Davom etish" tugmasi bilan yoqishi mumkin.
 */
(function () {
  'use strict';
  var anime = window.anime;
  var reducedQuery = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var reduced = !!(reducedQuery && reducedQuery.matches);
  var STATIC = location.search.indexOf('static=1') !== -1;
  var userPaused = false;
  var userPlayed = false;
  var started = false;

  function canMove() {
    if (STATIC) { return false; }
    if (userPaused) { return false; }
    if (reduced && !userPlayed) { return false; }
    return true;
  }

  // 0. Yuqori scroll-progress lazer chizig'i.
  var progressBar = null;
  function ensureProgressBar() {
    if (STATIC || progressBar) { return; }
    progressBar = document.createElement('div');
    progressBar.className = 'scroll-progress';
    progressBar.setAttribute('aria-hidden', 'true');
    document.body.appendChild(progressBar);
  }
  function updateProgress() {
    if (!progressBar) { return; }
    var max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    var ratio = Math.min(1, Math.max(0, (window.scrollY || 0) / max));
    progressBar.style.transform = 'scaleX(' + ratio.toFixed(4) + ')';
  }

  // 1. Hero: matn bloklari ketma-ket chiqadi.
  function heroStagger() {
    var bits = document.querySelectorAll('.hero-copy > *');
    if (!bits.length) { return; }
    Array.prototype.forEach.call(bits, function (node, index) {
      if (canMove() && anime) {
        anime({
          targets: node,
          translateY: [16, 0],
          opacity: [0, 1],
          delay: index * 70,
          duration: 620,
          easing: 'easeOutCubic'
        });
      } else {
        node.style.opacity = '1';
        node.style.transform = 'none';
      }
    });
  }

  // 2. Statistik raqamlar sanab chiqadi (matn oxiridagi qo'shimcha saqlanadi).
  function runCounter(node) {
    if (node.dataset.counted === '1') { return; }
    var text = (node.textContent || '').trim();
    var match = text.match(/^(\d[\d\s]*)(.*)$/);
    if (!match) { return; }
    var target = parseInt(match[1].replace(/\s/g, ''), 10);
    if (!isFinite(target) || target <= 0) { return; }
    var suffix = match[2] || '';
    node.dataset.counted = '1';
    if (anime && canMove()) {
      var box = { value: 0 };
      anime({
        targets: box,
        value: target,
        round: 1,
        duration: 900,
        easing: 'easeOutQuad',
        update: function () { node.textContent = Math.round(box.value) + suffix; }
      });
    } else {
      node.textContent = String(target) + suffix;
    }
  }
  function counters() {
    var nodes = document.querySelectorAll(
      '.stats strong, .hero-band-stats strong, .aside-stat strong, .stat strong'
    );
    Array.prototype.forEach.call(nodes, runCounter);
  }

  // 3. Scroll-reveal: anime.js + CSS. Qotib qolishdan himoya: har bir
  //    ko'rinadigan element 1.4s ichida majburiy ochiladi.
  var revealObserver = null;
  var revealNodes = [];
  function showNode(node) {
    if (!node || node.classList.contains('is-visible')) { return; }
    node.classList.add('is-visible');
    node.style.opacity = '1';
    node.style.transform = 'none';
    if (anime && canMove()) {
      var kids = node.querySelectorAll('h2, .section-lede, .card, .work, .plan, .feature-row, .feature-list-item, .feature-cell, .stat');
      if (kids.length) {
        anime({
          targets: kids,
          opacity: [0, 1],
          translateY: [14, 0],
          delay: anime.stagger(45),
          duration: 520,
          easing: 'easeOutQuad'
        });
      }
    }
  }
  function sweepReveal() {
    var viewport = window.innerHeight || 900;
    revealNodes.forEach(function (node) {
      var rect = node.getBoundingClientRect();
      // Element allaqachon ko'rinish maydonidan o'tib ketgan bo'lsa ham
      // (tez scroll) ochiladi — opacity: 0 da qotib qolish yo'q.
      if (rect.top < viewport * 1.08) { showNode(node); }
    });
  }
  function sectionReveal() {
    revealNodes = Array.prototype.slice.call(document.querySelectorAll('.reveal, [data-reveal]'));
    if (!revealNodes.length) { return; }
    if ('IntersectionObserver' in window) {
      revealObserver = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) { return; }
          revealObserver.unobserve(entry.target);
          showNode(entry.target);
        });
      }, { threshold: 0.05, rootMargin: '0px 0px 0px 0px' });
      revealNodes.forEach(function (node) {
        if (node.classList.contains('is-visible')) { return; }
        var rect = node.getBoundingClientRect();
        if (rect.top < (window.innerHeight || 900) * 0.96 && rect.bottom > 0) {
          // Birinchi ekrandagi bo'lim darhol ko'rinadi.
          showNode(node);
          return;
        }
        revealObserver.observe(node);
      });
    } else {
      revealNodes.forEach(showNode);
    }
    // Majburiy fallback: scroll paytida va 1.4s dan keyin ko'rinadiganlar ochiladi.
    window.addEventListener('scroll', sweepReveal, { passive: true });
    setTimeout(sweepReveal, 700);
    setTimeout(sweepReveal, 1500);
    // 105-bo'lim: xavfsiz tarmoq — 2.6s dan keyin HECH BIR reveal opacity:0 da
    // qolmaydi (skrinshot/probe va tez scroll uchun; pastda qolgan kontent ham
    // ko'rinadigan bo'ladi).
    setTimeout(function () {
      revealNodes.forEach(function (node) {
        node.classList.add('is-visible');
        node.style.opacity = '1';
        node.style.transform = 'none';
      });
    }, 2600);
  }

  // 4. Scroll-triggered progress barlar va counterlar.
  function progressWidgets() {
    var bars = document.querySelectorAll('[data-progress], .meter > i');
    if (!bars.length) { return; }
    var activate = function (node) {
      if (node.getAttribute('data-progress-done') === '1') { return; }
      node.setAttribute('data-progress-done', '1');
      var value = node.getAttribute('data-progress') || node.getAttribute('data-val') || '70';
      node.style.transition = 'transform 1s cubic-bezier(0.22, 1, 0.36, 1), width 1s cubic-bezier(0.22, 1, 0.36, 1)';
      node.style.width = String(value).replace('%', '') + '%';
    };
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) { if (entry.isIntersecting) { activate(entry.target); io.unobserve(entry.target); } });
      }, { threshold: 0.2 });
      Array.prototype.forEach.call(bars, function (node) { io.observe(node); });
    } else {
      Array.prototype.forEach.call(bars, activate);
    }
  }

  // 5. Tilt kartalar: 3D burilish + radial specular yorug'lik.
  function tiltCards() {
    var cards = document.querySelectorAll('.tilt, .card, .work');
    if (!cards.length || !window.matchMedia || !window.matchMedia('(hover: hover)').matches) { return; }
    Array.prototype.forEach.call(cards, function (card) {
      card.classList.add('tilt');
      card.addEventListener('pointermove', function (event) {
        if (!canMove()) { return; }
        var rect = card.getBoundingClientRect();
        var px = (event.clientX - rect.left) / rect.width;
        var py = (event.clientY - rect.top) / rect.height;
        card.style.setProperty('--tilt-x', ((0.5 - py) * 7).toFixed(2) + 'deg');
        card.style.setProperty('--tilt-y', ((px - 0.5) * 9).toFixed(2) + 'deg');
        card.style.setProperty('--glare-x', (px * 100).toFixed(1) + '%');
        card.style.setProperty('--glare-y', (py * 100).toFixed(1) + '%');
        card.classList.add('is-tilting');
      });
      card.addEventListener('pointerleave', function () {
        card.style.setProperty('--tilt-x', '0deg');
        card.style.setProperty('--tilt-y', '0deg');
        card.classList.remove('is-tilting');
      });
    });
  }

  // 6. Parallaks: [data-parallax] elementlar scroll'da suriladi.
  function parallax() {
    var items = document.querySelectorAll('[data-parallax], .hero-art, .cta-art');
    if (!items.length) { return; }
    var onScroll = function () {
      if (!canMove()) { return; }
      var y = window.scrollY || 0;
      Array.prototype.forEach.call(items, function (node) {
        var speed = Number(node.getAttribute('data-parallax')) || 0.08;
        node.style.setProperty('--parallax-y', (y * speed).toFixed(1) + 'px');
      });
    };
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  // 7. Motion holati: pauza/davom etish.
  function applyState() {
    var paused = !canMove();
    document.documentElement.classList.toggle('motion-paused', paused);
    Array.prototype.forEach.call(document.querySelectorAll('[data-motion-toggle]'), function (btn) {
      btn.setAttribute('aria-pressed', paused ? 'true' : 'false');
      btn.textContent = paused ? 'Davom etish' : 'Pauza';
    });
    if (!paused) { sweepReveal(); updateProgress(); }
  }
  if (window.matchMedia) {
    var onReduceChange = function (event) { reduced = !!event.matches; applyState(); };
    if (reducedQuery && reducedQuery.addEventListener) { reducedQuery.addEventListener('change', onReduceChange); }
  }
  document.addEventListener('conduit:motion', function (event) {
    var detail = (event && event.detail) || {};
    userPaused = !!detail.paused;
    if (!userPaused) { userPlayed = true; }
    applyState();
  });
  document.addEventListener('click', function (event) {
    var target = event.target && event.target.closest ? event.target.closest('[data-motion-toggle]') : null;
    if (!target) { return; }
    if (typeof window.__conduitSetPaused === 'function') { return; } // 3D yadro boshqaradi
    var next = target.getAttribute('aria-pressed') !== 'true';
    userPaused = next;
    if (!next && reduced) { userPlayed = true; }
    applyState();
  });

  function start() {
    if (STATIC) { return; }
    started = true;
    ensureProgressBar();
    updateProgress();
    window.addEventListener('scroll', updateProgress, { passive: true });
    if (!canMove()) { applyState(); }
    heroStagger();
    counters();
    sectionReveal();
    progressWidgets();
    tiltCards();
    parallax();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start, { once: true });
  } else {
    start();
  }
})();
