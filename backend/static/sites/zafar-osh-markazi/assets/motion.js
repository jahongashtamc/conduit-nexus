/* Nexus motion layer — anime.js asosida (68-bo'lim).
 *
 * Sayt oflayn ishlaydi: anime.js repo ichida (`assets/vendor/anime.min.js`),
 * CDN yo'q. Agar kutubxona yuklanmasa yoki foydalanuvchi harakatni
 * kamaytirishni so'ragan bo'lsa, bu fayl HECH NARSA qilmaydi — CSS
 * scroll-reveal va statik holat o'z kuchida qoladi (progressive enhancement).
 */
(function () {
  'use strict';
  var anime = window.anime;
  if (!anime) { return; }
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { return; }

  var STATIC = location.search.indexOf('static=1') !== -1;

  // 1. Hero: matn bloklari ketma-ket chiqadi (faqat birinchi ekranda).
  function heroStagger() {
    var bits = document.querySelectorAll('.hero-copy > *');
    if (!bits.length) { return; }
    anime({
      targets: bits,
      translateY: [16, 0],
      opacity: [0, 1],
      delay: anime.stagger(80),
      duration: 620,
      easing: 'easeOutCubic'
    });
  }

  // 2. Statistik raqamlar sanab chiqadi (matn oxiridagi qo'shimcha saqlanadi).
  function counters() {
    var nodes = document.querySelectorAll(
      '.stats strong, .hero-band-stats strong, .aside-stat strong, .stat strong'
    );
    Array.prototype.forEach.call(nodes, function (node) {
      if (node.dataset.counted === '1') { return; }
      var text = (node.textContent || '').trim();
      var match = text.match(/^(\d[\d\s]*)(.*)$/);
      if (!match) { return; }
      var target = parseInt(match[1].replace(/\s/g, ''), 10);
      if (!isFinite(target) || target <= 0) { return; }
      var suffix = match[2] || '';
      node.dataset.counted = '1';
      var box = { value: 0 };
      anime({
        targets: box,
        value: target,
        round: 1,
        duration: 900,
        easing: 'easeOutQuad',
        update: function () { node.textContent = Math.round(box.value) + suffix; }
      });
    });
  }

  // 3. Scroll-reveal: anime.js bilan yumshoqroq, ammo CSS fallback ham qoladi.
  function sectionReveal() {
    var targets = document.querySelectorAll('main > section.reveal:not(.is-visible)');
    if (!targets.length) { return; }
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) { return; }
        observer.unobserve(entry.target);
        entry.target.classList.add('is-visible');
        var kids = entry.target.querySelectorAll('h2, .section-lede, .card, .work, .plan, .feature-row, .feature-list-item, .feature-cell, .stat');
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
      });
    }, { threshold: 0.14, rootMargin: '0px 0px -8% 0px' });
    Array.prototype.forEach.call(targets, function (node) { observer.observe(node); });
  }

  function start() {
    if (STATIC) { return; }         // to'liq sahifa skrinshoti / chop etish
    heroStagger();
    counters();
    sectionReveal();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start, { once: true });
  } else {
    start();
  }
})();
