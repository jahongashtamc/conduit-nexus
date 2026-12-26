// Zafar Osh Markazi — sahifa xatti-harakati (qo'shimcha kutubxonasiz).
(function () {
  "use strict";

  var body = document.body;
  var toggle = document.querySelector(".nav-toggle");
  var links = document.querySelectorAll("#navLinks a");

  if (toggle) {
    toggle.addEventListener("click", function () {
      var open = body.classList.toggle("nav-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  links.forEach(function (link) {
    link.addEventListener("click", function () {
      body.classList.remove("nav-open");
      if (toggle) toggle.setAttribute("aria-expanded", "false");
    });
  });

  var header = document.querySelector(".site-header");
  var onScroll = function () {
    if (!header) return;
    header.classList.toggle("is-scrolled", window.scrollY > 8);
  };
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  var reveal = document.querySelectorAll("[data-reveal]");
  if ("IntersectionObserver" in window && reveal.length) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.15 });
    reveal.forEach(function (el) { observer.observe(el); });
  } else {
    reveal.forEach(function (el) { el.classList.add("is-visible"); });
  }

  var year = document.getElementById("year");
  if (year) year.textContent = String(new Date().getFullYear());
})();


/* Conduit interaktiv modullar — vanilla JS, XSS-xavfsiz (textContent). */
(function () {
  "use strict";
  var doc = document;

  function el(tag, cls, text) {
    var node = doc.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }
  function money(value) {
    var num = Math.round(Number(value) || 0);
    return String(num).replace(/\B(?=(\d{3})+(?!\d))/g, " ") + " so'm";
  }
  function all(selector, root) { return Array.prototype.slice.call((root || doc).querySelectorAll(selector)); }
  function find(selector, root) { return (root || doc).querySelector(selector); }
  function isOpen(node) { return node && !node.hasAttribute("hidden"); }
  function openDialog(node, trigger) {
    if (!node) return;
    node.hidden = false;
    node.setAttribute("data-return-focus", trigger ? trigger.id || "" : "");
    node._trigger = trigger || null;
    var focusable = node.querySelector("input, select, button, [tabindex]");
    if (focusable) focusable.focus();
  }
  function closeDialog(node) {
    if (!node) return;
    node.hidden = true;
    if (node._trigger && typeof node._trigger.focus === "function") node._trigger.focus();
  }
  var openLayer = null;
  doc.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    if (openLayer && isOpen(openLayer)) { closeDialog(openLayer); openLayer = null; return; }
    all(".mod-modal, .mod-drawer, .mod-lightbox").forEach(function (node) {
      if (isOpen(node)) closeDialog(node);
    });
  });

  /* 1) Filtrlar */
  all("[data-mod-card]").forEach(function (card) {
    var chips = all(".mod-chip[data-filter]", card);
    if (chips.length) {
      chips.forEach(function (chip) {
        chip.addEventListener("click", function () {
          var value = chip.getAttribute("data-filter");
          chips.forEach(function (other) {
            other.classList.toggle("is-active", other === chip);
            other.setAttribute("aria-pressed", other === chip ? "true" : "false");
          });
          var shown = 0;
          all("[data-filter-item]", card).forEach(function (item) {
            var show = value === "all" || item.getAttribute("data-filter-item") === value;
            item.hidden = !show;
            if (show) shown += 1;
          });
          var result = find("[data-filter-result]", card);
          if (result) result.textContent = shown + " ta natija";
        });
      });
    }
    /* 2) Bron modali */
    all("[data-open-modal]", card).forEach(function (trigger) {
      trigger.addEventListener("click", function () {
        var modal = find('.mod-modal[data-modal="' + trigger.getAttribute("data-open-modal") + '"]', doc);
        openDialog(modal, trigger);
        openLayer = modal;
      });
    });
    all("[data-modal]", card).forEach(function (modal) {
      all("[data-close-modal]", modal).forEach(function (btn) {
        btn.addEventListener("click", function () { closeDialog(modal); openLayer = null; });
      });
      var form = find("[data-modal-form]", modal);
      if (!form) return;
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        var error = find(".mod-error", modal);
        var confirm = find("[data-confirm]", modal);
        var missing = all("input[required]", form).some(function (input) { return !String(input.value || "").trim(); });
        if (error) error.hidden = missing ? false : true;
        if (missing) {
          if (error) error.textContent = "Iltimos, majburiy maydonlarni to'ldiring.";
          if (confirm) confirm.hidden = true;
          return;
        }
        var code = form.getAttribute("data-prefix") + "-" + String(1000 + Math.floor(Math.random() * 9000));
        if (confirm) {
          confirm.textContent = (form.getAttribute("data-ok") || "Band qilindi.") + " Kod: #" + code;
          confirm.hidden = false;
        }
        form.reset();
      });
    });

    /* 3) Savat + promo + wishlist */
    var drawer = find("[data-cart-drawer]", card);
    if (drawer) {
      var cart = {};
      var promo = 0;
      var catalog = all("[data-add-cart]", card);
      var renderCart = function () {
        var list = find("[data-cart-list]", drawer);
        if (!list) return;
        while (list.firstChild) list.removeChild(list.firstChild);
        var subtotal = 0;
        var count = 0;
        Object.keys(cart).forEach(function (name) {
          var entry = cart[name];
          subtotal += entry.price * entry.qty;
          count += entry.qty;
          var li = el("li");
          li.appendChild(el("strong", "", name));
          li.appendChild(el("span", "", money(entry.price * entry.qty)));
          var minus = el("button", "mod-mini", "−");
          minus.type = "button";
          minus.setAttribute("aria-label", name + " kamaytirish");
          minus.addEventListener("click", function () {
            entry.qty -= 1;
            if (entry.qty <= 0) delete cart[name];
            renderCart();
          });
          var plus = el("button", "mod-mini", "+");
          plus.type = "button";
          plus.setAttribute("aria-label", name + " oshirish");
          plus.addEventListener("click", function () { entry.qty += 1; renderCart(); });
          var remove = el("button", "mod-mini", "O'chirish");
          remove.type = "button";
          remove.addEventListener("click", function () { delete cart[name]; renderCart(); });
          li.appendChild(minus); li.appendChild(plus); li.appendChild(remove);
          list.appendChild(li);
        });
        var empty = find("[data-cart-empty]", drawer);
        if (empty) empty.hidden = count > 0;
        var discount = Math.round(subtotal * promo);
        var sub = find("[data-cart-subtotal]", drawer);
        var dis = find("[data-cart-discount]", drawer);
        var tot = find("[data-cart-total]", drawer);
        if (sub) sub.textContent = money(subtotal);
        if (dis) dis.textContent = money(discount);
        if (tot) tot.textContent = money(subtotal - discount);
        var confirm = find("[data-cart-confirm]", drawer);
        if (confirm) confirm.hidden = true;
      };
      catalog.forEach(function (btn) {
        btn.addEventListener("click", function () {
          var item = btn.closest("[data-product]");
          if (!item) return;
          var name = item.getAttribute("data-product");
          var price = Number(item.getAttribute("data-price")) || 0;
          if (!cart[name]) cart[name] = { price: price, qty: 0 };
          cart[name].qty += 1;
          renderCart();
          var trigger = find("[data-open-cart]", card);
          openDialog(drawer, trigger);
          openLayer = drawer;
        });
      });
      var openBtn = find("[data-open-cart]", card);
      if (openBtn) openBtn.addEventListener("click", function () { renderCart(); openDialog(drawer, openBtn); openLayer = drawer; });
      all("[data-close-cart]", drawer).forEach(function (btn) {
        btn.addEventListener("click", function () { closeDialog(drawer); openLayer = null; });
      });
      var promoForm = find("[data-promo-form]", drawer);
      if (promoForm) {
        promoForm.addEventListener("submit", function (event) {
          event.preventDefault();
          var input = find("input", promoForm);
          var error = find("[data-promo-error]", drawer);
          var code = String((input && input.value) || "").trim().toUpperCase();
          var table = { SAVE10: 0.10, CONDUIT15: 0.15, VIP20: 0.20 };
          if (table[code]) {
            promo = table[code];
            if (error) error.hidden = true;
          } else {
            promo = 0;
            if (error) { error.textContent = "Promo kod noto'g'ri. SAVE10 yoki CONDUIT15 ni sinang."; error.hidden = false; }
          }
          renderCart();
        });
      }
      var checkout = find("[data-checkout]", drawer);
      if (checkout) {
        checkout.addEventListener("click", function () {
          var total = find("[data-cart-total]", drawer);
          var confirm = find("[data-cart-confirm]", drawer);
          if (confirm) {
            confirm.textContent = "Buyurtma qabul qilindi. Kod: #" + String(1000 + Math.floor(Math.random() * 9000)) + " · " + (total ? total.textContent : "");
            confirm.hidden = false;
          }
        });
      }
    }
    /* Wishlist */
    var wishButtons = all("[data-wish]", card);
    if (wishButtons.length) {
      wishButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
          var on = btn.getAttribute("aria-pressed") !== "true";
          btn.setAttribute("aria-pressed", on ? "true" : "false");
          btn.textContent = on ? "♥" : "♡";
          var total = wishButtons.filter(function (b) { return b.getAttribute("aria-pressed") === "true"; }).length;
          var out = find("[data-wish-count]", card);
          if (out) out.textContent = "Sevimlilar: " + total;
        });
      });
    }

    /* 4) Konfigurator — narx, TDP, PSU va 3D sahnaga signal */
    var config = find("[data-configurator]", card);
    if (config) {
      var updateConfig = function () {
        var gpu = find('select[name="gpu"]', config);
        var ram = find('select[name="ram"]', config);
        var rgb = find('select[name="rgb"]', config);
        var gpuOpt = gpu && gpu.options[gpu.selectedIndex];
        var ramOpt = ram && ram.options[ram.selectedIndex];
        var base = Number(gpuOpt && gpuOpt.getAttribute("data-price")) || 0;
        var total = base + (Number(ramOpt && ramOpt.getAttribute("data-price")) || 0);
        var tdp = (Number(gpuOpt && gpuOpt.getAttribute("data-tdp")) || 115) + 65;
        var psu = Math.ceil((tdp * 1.6) / 50) * 50;
        var tdpOut = find("[data-cfg-tdp]", card);
        var psuOut = find("[data-cfg-psu]", card);
        var priceOut = find("[data-cfg-price]", card);
        if (tdpOut) tdpOut.textContent = tdp + " W";
        if (psuOut) psuOut.textContent = psu + " W";
        if (priceOut) priceOut.textContent = money(total);
        var payload = { gpu: gpu ? gpu.value : "", tdp: tdp, psu: psu, rgb: rgb ? rgb.value : "ice", price: total };
        window.__conduitConfig = payload;
        var evt;
        try { evt = new CustomEvent("conduit:config", { detail: payload }); } catch (err) { evt = doc.createEvent("CustomEvent"); evt.initCustomEvent("conduit:config", false, false, payload); }
        doc.dispatchEvent(evt);
      };
      all("select", config).forEach(function (select) { select.addEventListener("change", updateConfig); });
      updateConfig();
    }

    /* 5) Paint / trim konfiguratori */
    var paintButtons = all("[data-paint]", card);
    if (paintButtons.length) {
      var paintName = find("[data-paint-name]", card);
      var paintPrice = find("[data-paint-price]", card);
      var wheel = find('select[name="wheel"]', card);
      var paintBase = 28900;
      var updatePaint = function () {
        var extra = wheel ? Number(wheel.options[wheel.selectedIndex].getAttribute("data-price")) || 0 : 0;
        if (paintPrice) paintPrice.textContent = String(paintBase + Math.round(extra / 100)) + " USD";
        var colorHex = "111318";
        paintButtons.forEach(function (btn) {
          if (btn.getAttribute("aria-pressed") === "true") colorHex = btn.getAttribute("data-paint");
        });
        window.__conduitConfig = { paint: "#" + colorHex.replace("#", ""), wheel: wheel ? wheel.value : "18" };
        var evt;
        try { evt = new CustomEvent("conduit:config", { detail: window.__conduitConfig }); } catch (err) { evt = doc.createEvent("CustomEvent"); evt.initCustomEvent("conduit:config", false, false, window.__conduitConfig); }
        doc.dispatchEvent(evt);
      };
      paintButtons.forEach(function (btn) {
        btn.setAttribute("aria-pressed", btn.getAttribute("data-name") === "Obsidian" ? "true" : "false");
        btn.addEventListener("click", function () {
          paintButtons.forEach(function (other) { other.setAttribute("aria-pressed", other === btn ? "true" : "false"); });
          if (paintName) paintName.textContent = btn.getAttribute("data-name");
          updatePaint();
        });
      });
      if (wheel) wheel.addEventListener("change", updatePaint);
      updatePaint();
    }

    /* 6) Variant tanlagich */
    var sizeButtons = all("[data-size]", card);
    if (sizeButtons.length) {
      var sizes = ["XS", "S", "M", "L", "XL"];
      var prices = { XS: 470000, S: 480000, M: 490000, L: 500000, XL: 520000 };
      var colors = { "Qora": "111111", "Krem": "EDE6DA", "Zaytun": "5B6B3A" };
      var updateVariant = function () {
        var size = "M"; var color = "Qora";
        sizeButtons.forEach(function (b) { if (b.getAttribute("aria-pressed") === "true") size = b.getAttribute("data-size"); });
        all("[data-variant]", card).forEach(function (b) { if (b.getAttribute("aria-pressed") === "true") color = b.getAttribute("data-name"); });
        var s = find("[data-variant-size]", card); var c = find("[data-variant-color]", card); var p = find("[data-variant-price]", card);
        if (s) s.textContent = size; if (c) c.textContent = color; if (p) p.textContent = money(prices[size] || 490000);
        window.__conduitConfig = { size: size, color: "#" + (colors[color] || "111111") };
        var evt;
        try { evt = new CustomEvent("conduit:config", { detail: window.__conduitConfig }); } catch (err) { evt = doc.createEvent("CustomEvent"); evt.initCustomEvent("conduit:config", false, false, window.__conduitConfig); }
        doc.dispatchEvent(evt);
      };
      sizeButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
          sizeButtons.forEach(function (other) {
            other.classList.toggle("is-active", other === btn);
            other.setAttribute("aria-pressed", other === btn ? "true" : "false");
          });
          updateVariant();
        });
      });
      all("[data-variant]", card).forEach(function (btn) {
        btn.setAttribute("aria-pressed", btn.getAttribute("data-name") === "Qora" ? "true" : "false");
        btn.addEventListener("click", function () {
          all("[data-variant]", card).forEach(function (other) { other.setAttribute("aria-pressed", other === btn ? "true" : "false"); });
          updateVariant();
        });
      });
      updateVariant();
    }

    /* 7) Kalkulyatorlar */
    var calc = find("[data-calc]", card);
    if (calc) {
      var kind = calc.getAttribute("data-calc");
      var out = find("[data-calc-out]", card);
      var value = function (name) { var input = find('[name="' + name + '"]', calc); return input ? Number(input.value) || 0 : 0; };
      var runCalc = function () {
        if (!out) return;
        if (kind === "mortgage_calc") {
          var price = value("price") * 1000000;
          var principal = price * (1 - value("down") / 100);
          var rate = value("rate") / 100 / 12;
          var months = Math.max(1, value("years") * 12);
          var monthly = rate > 0 ? principal * rate / (1 - Math.pow(1 + rate, -months)) : principal / months;
          out.textContent = money(monthly);
        } else if (kind === "roi_fee_calc") {
          var amount = value("amount");
          out.textContent = money(amount * value("fee") / 100 * Math.max(1, value("months")));
        } else if (kind === "bmi_goal_calc") {
          var h = value("height") / 100;
          var bmi = h > 0 ? value("weight") / (h * h) : 0;
          var label = bmi < 18.5 ? "kam vazn" : bmi < 25 ? "normal" : bmi < 30 ? "ortiqcha vazn" : "semizlik";
          out.textContent = bmi.toFixed(1) + " (" + label + ")";
        } else if (kind === "range_calc") {
          var hours = value("speed") > 0 ? value("distance") / value("speed") : 0;
          var stops = Math.max(0, Math.ceil((value("distance") - 380) / 300));
          out.textContent = hours.toFixed(1) + " soat · " + stops + " quvvatlash to'xtashi";
        } else if (kind === "quote_estimator") {
          var zone = find('[name="zone"]', calc);
          var z = zone ? zone.value : "shahar";
          var factor = z === "xalqaro" ? 1.9 : z === "viloyat" ? 1.35 : 1;
          var total = (120000 + value("distance") * 520 * factor + value("weight") * 95 * factor);
          out.textContent = money(total);
        }
      };
      all("input, select", calc).forEach(function (input) {
        input.addEventListener("input", runCalc);
        input.addEventListener("change", runCalc);
      });
      runCalc();
    }

    /* 8) Countdown */
    var cd = find("[data-countdown]", card);
    if (cd) {
      var target = new Date(cd.getAttribute("data-countdown")).getTime();
      var tick = function () {
        var diff = Math.max(0, target - Date.now());
        var d = Math.floor(diff / 86400000);
        var h = Math.floor(diff / 3600000) % 24;
        var m = Math.floor(diff / 60000) % 60;
        var s = Math.floor(diff / 1000) % 60;
        var set = function (key, val) { var node = find('[data-cd="' + key + '"]', cd); if (node) node.textContent = String(val).padStart(2, "0"); };
        set("d", d); set("h", h); set("m", m); set("s", s);
      };
      tick();
      setInterval(tick, 1000);
    }

    /* 9) Currency switch */
    var currencyButtons = all("[data-currency]", card);
    if (currencyButtons.length) {
      var note = find("[data-currency-note]", card);
      var applyCurrency = function (code) {
        all("[data-price-usd]").forEach(function (node) {
          var usd = Number(node.getAttribute("data-price-usd")) || 0;
          node.textContent = code === "UZS" ? money(usd * 12650) : "$" + String(usd);
        });
        if (note) note.textContent = code;
      };
      currencyButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
          currencyButtons.forEach(function (other) {
            other.classList.toggle("is-active", other === btn);
            other.setAttribute("aria-pressed", other === btn ? "true" : "false");
          });
          applyCurrency(btn.getAttribute("data-currency"));
        });
      });
    }

    /* 10) Pricing toggle */
    var billingButtons = all("[data-billing]", card);
    if (billingButtons.length) {
      billingButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
          var mode = btn.getAttribute("data-billing");
          billingButtons.forEach(function (other) {
            other.classList.toggle("is-active", other === btn);
            other.setAttribute("aria-pressed", other === btn ? "true" : "false");
          });
          all("[data-monthly]", card).forEach(function (node) {
            node.textContent = mode === "annual" ? node.getAttribute("data-annual") : node.getAttribute("data-monthly");
          });
        });
      });
    }

    /* 11) Day / night */
    var dayNight = find("[data-daynight]", card);
    if (dayNight) {
      dayNight.addEventListener("click", function () {
        var night = dayNight.getAttribute("aria-pressed") !== "true";
        dayNight.setAttribute("aria-pressed", night ? "true" : "false");
        dayNight.textContent = night ? "Kunduz rejimini yoqish" : "Tun rejimini yoqish";
        var note = find("[data-daynight-note]", card);
        if (note) note.textContent = night ? "tun" : "kunduz";
        doc.body.classList.toggle("is-night", night);
        var evt;
        try { evt = new CustomEvent("conduit:scene-command", { detail: { command: "daynight", value: night ? "night" : "day" } }); } catch (err) { evt = doc.createEvent("CustomEvent"); evt.initCustomEvent("conduit:scene-command", false, false, { command: "daynight", value: night ? "night" : "day" }); }
        doc.dispatchEvent(evt);
      });
    }

    /* 12) Route telemetry (Haversine) */
    var fromSel = find("[data-route-from]", card);
    var toSel = find("[data-route-to]", card);
    if (fromSel && toSel) {
      var coords = { "Toshkent": [41.2995, 69.2401], "Samarqand": [39.6542, 66.9597], "Buxoro": [39.7747, 64.4286], "Xiva": [41.3783, 60.3639], "Almaty": [43.2389, 76.8897] };
      toSel.selectedIndex = Math.min(1, toSel.options.length - 1);
      var haversine = function (a, b) {
        var R = 6371; var toRad = Math.PI / 180;
        var dLat = (b[0] - a[0]) * toRad; var dLon = (b[1] - a[1]) * toRad;
        var s = Math.sin(dLat / 2) * Math.sin(dLat / 2) + Math.cos(a[0] * toRad) * Math.cos(b[0] * toRad) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
        return 2 * R * Math.asin(Math.sqrt(s));
      };
      var updateRoute = function () {
        var a = coords[fromSel.value] || coords["Toshkent"];
        var b = coords[toSel.value] || coords["Samarqand"];
        var km = haversine(a, b) * 1.18;
        var hours = km / 80 + 0.4;
        var distance = find("[data-route-distance]", card); var time = find("[data-route-time]", card); var price = find("[data-route-price]", card);
        if (distance) distance.textContent = Math.round(km) + " km";
        if (time) time.textContent = Math.floor(hours) + " soat " + Math.round((hours % 1) * 60) + " daqiqa";
        if (price) price.textContent = money(km * 60 + 180000);
      };
      fromSel.addEventListener("change", updateRoute);
      toSel.addEventListener("change", updateRoute);
      updateRoute();
    }

    /* 13) Lightbox */
    var lightbox = find("[data-lightbox]", card);
    if (lightbox) {
      all("[data-lightbox-open]", card).forEach(function (tile) {
        tile.addEventListener("click", function () {
          var title = find("[data-lightbox-title]", lightbox);
          var caption = find("[data-lightbox-caption]", lightbox);
          if (title) title.textContent = tile.getAttribute("data-lightbox-open");
          if (caption) caption.textContent = tile.getAttribute("data-caption");
          openDialog(lightbox, tile); openLayer = lightbox;
        });
      });
      all("[data-lightbox-close]", lightbox).forEach(function (btn) {
        btn.addEventListener("click", function () { closeDialog(lightbox); openLayer = null; });
      });
    }

    /* 14) Accordion */
    all("[data-acc-btn]", card).forEach(function (btn) {
      btn.addEventListener("click", function () {
        var panel = btn.nextElementSibling;
        var open = btn.getAttribute("aria-expanded") !== "true";
        btn.setAttribute("aria-expanded", open ? "true" : "false");
        if (panel) panel.hidden = !open;
      });
    });

    /* 15) Tiers */
    all("[data-tier]", card).forEach(function (btn) {
      btn.addEventListener("click", function () {
        var out = find("[data-tier-out]", card);
        if (out) out.textContent = "Tanlangan tarif: " + btn.getAttribute("data-tier") + ". Ro'yxatdan o'tish uchun bog'laning.";
      });
    });

    /* 16) Terminal */
    var termForm = find("[data-term-form]", card);
    if (termForm) {
      var termOut = find("[data-term-out]", card);
      var history = [];
      var print = function (line) { history.push(line); if (history.length > 14) history.shift(); if (termOut) termOut.textContent = history.join("\n"); };
      termForm.addEventListener("submit", function (event) {
        event.preventDefault();
        var input = find("input", termForm);
        var cmd = String((input && input.value) || "").trim();
        if (!cmd) return;
        print("> " + cmd);
        var low = cmd.toLowerCase();
        if (low === "help") print("help · status · ask <savol> · clear");
        else if (low === "status") print("NeuralDesk: 99.95% uptime · 180 ms o'rtacha javob");
        else if (low === "clear") { history = []; if (termOut) termOut.textContent = ""; }
        else if (low.indexOf("ask ") === 0) print("Agent: savolingiz qabul qilindi va navbatga qo'yildi — demo rejim.");
        else print("Noma'lum buyruq. 'help' deb yozing.");
        if (input) input.value = "";
      });
    }
  });

  /* 17) Scroll-triggered bars, counters, hours */
  var animateCounters = function (root) {
    all("[data-count]", root || doc).forEach(function (node) {
      if (node.getAttribute("data-animate-done") === "1") return;
      node.setAttribute("data-animate-done", "1");
      var target = Number(node.getAttribute("data-count")) || 0;
      var decimals = Number(node.getAttribute("data-decimals")) || 0;
      var suffix = node.getAttribute("data-suffix") || "";
      var start = null;
      var step = function (ts) {
        if (!start) start = ts;
        var p = Math.min(1, (ts - start) / 900);
        var val = target * (1 - Math.pow(1 - p, 3));
        node.textContent = (decimals ? val.toFixed(decimals) : String(Math.round(val))) + suffix;
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });
  };
  var activate = function (node) {
    if (node.getAttribute("data-animated") === "1") return;
    node.setAttribute("data-animated", "1");
    all(".mod-bar", node).forEach(function (bar) { bar.classList.add("is-animated"); });
    animateCounters(node);
  };
  var cards = all("[data-mod-card]");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) { if (entry.isIntersecting) { activate(entry.target); io.unobserve(entry.target); } });
    }, { threshold: 0.2 });
    cards.forEach(function (card) { io.observe(card); });
  } else {
    cards.forEach(activate);
  }
})();
