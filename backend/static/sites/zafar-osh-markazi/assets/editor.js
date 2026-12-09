/* Conduit sayt muharriri — faqat ?edit=1 bilan ishlaydi.
   Oddiy tashrifda hech narsa qilmaydi: sahifa statik qoladi. */
(function () {
  if (!/[?&]edit=1(?:&|$)/.test(window.location.search)) return;
  var KEY = 'conduit-site-edit:' + window.location.pathname;
  var saved = {};
  try { saved = JSON.parse(window.localStorage.getItem(KEY) || '{}') || {}; } catch (err) { saved = {}; }

  var targets = document.querySelectorAll(
    'h1, h2, h3, p.lede, .section-lede, .stat span, .plan h3, .plan-price, summary, blockquote, figcaption strong'
  );

  Array.prototype.forEach.call(targets, function (el, index) {
    var key = 'e' + index;
    el.setAttribute('contenteditable', 'true');
    el.setAttribute('data-edit-key', key);
    if (saved[key]) el.textContent = saved[key];
    el.addEventListener('blur', function () {
      saved[key] = el.textContent;
      try { window.localStorage.setItem(KEY, JSON.stringify(saved)); } catch (err) {}
    });
  });

  var bar = document.createElement('div');
  bar.className = 'editor-bar';
  var hint = document.createElement('span');
  hint.textContent = 'Tahrirlash rejimi — matn ustiga bosing';
  var save = document.createElement('button');
  save.type = 'button';
  save.textContent = 'HTML yuklab olish';
  save.addEventListener('click', function () {
    var clone = document.documentElement.cloneNode(true);
    Array.prototype.forEach.call(clone.querySelectorAll('[contenteditable]'), function (el) {
      el.removeAttribute('contenteditable');
      el.removeAttribute('data-edit-key');
    });
    var barClone = clone.querySelector('.editor-bar');
    if (barClone) barClone.parentNode.removeChild(barClone);
    var blob = new Blob(['<!doctype html>\n' + clone.outerHTML], { type: 'text/html;charset=utf-8' });
    var link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'index.html';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  });
  bar.appendChild(hint);
  bar.appendChild(save);
  document.body.appendChild(bar);
})();
