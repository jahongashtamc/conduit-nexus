/* Conduit 3D sahna yadrosi (three.js, repo ichida — CDN'siz).
 * 77-bo'lim + flagship v2: ko'p sohali sahna registri.
 *
 * Sahna tanlash: `canvas.dataset.scene3d` (yangi registr, `assets/scenes/`
 * fayllari `window.__CONDUIT_SCENES` ga yozadi) yoki eski `data-variant`
 * (particles / city / knot / model).
 *
 * Har bir sahna `window.__conduitFit(camera, radius, margin)` bilan
 * kamera masofasini bounding sphere + konteyner nisbatidan hisoblaydi —
 * globus, halo va modellar 1440/768/390 kenglikda ham kesilmaydi.
 *
 * Boshqaruv: `[data-motion-toggle]` tugmasi pauza/davom etishni almashtiradi.
 * `prefers-reduced-motion: reduce` da sahna STATIK boshlanadi (probe shuni
 * tekshiradi) va foydalanuvchi tugmani bosgandagina harakatlanadi.
 */
(function () {
  'use strict';
  var THREE = window.THREE;
  if (!THREE) return;
  var canvases = document.querySelectorAll('canvas.scene3d');
  if (!canvases.length) return;
  if (location.search.indexOf('static=1') !== -1) return;

  var reduceQuery = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var startPaused = !!(reduceQuery && reduceQuery.matches);
  var paused = startPaused;
  var scenes = [];

  // Bounding sphere asosida kamera masofasi (vertikal + gorizontal FOV).
  function fitDistance(camera, radius, margin) {
    var aspect = camera.aspect || 1;
    var vFov = (camera.fov || 50) * Math.PI / 180;
    var hFov = 2 * Math.atan(Math.tan(vFov / 2) * aspect);
    var distV = radius / Math.sin(vFov / 2);
    var distH = radius / Math.sin(hFov / 2);
    return Math.max(distV, distH) * (margin || 1.12);
  }
  window.__conduitFit = fitDistance;

  function radialPedestalTexture(inner, outer) {
    var c = document.createElement('canvas');
    c.width = 256; c.height = 256;
    var x = c.getContext('2d');
    var g = x.createRadialGradient(128, 128, 8, 128, 128, 128);
    g.addColorStop(0, inner || 'rgba(255,255,255,0.85)');
    g.addColorStop(0.45, outer || 'rgba(120,140,170,0.35)');
    g.addColorStop(1, 'rgba(0,0,0,0)');
    x.fillStyle = g; x.fillRect(0, 0, 256, 256);
    var tex = new THREE.CanvasTexture(c);
    tex.needsUpdate = true;
    return tex;
  }

  // GLB -> THREE.Mesh (78/84-bo'lim: kutubxona modeli).
  function glbToMesh(buffer) {
    try {
      var dv = new DataView(buffer);
      if (dv.getUint32(0, true) !== 0x46546c67) { return null; }
      var offset = 12, json = null, bin = null;
      while (offset < dv.byteLength) {
        var len = dv.getUint32(offset, true);
        var type = dv.getUint32(offset + 4, true);
        var body = new Uint8Array(buffer, offset + 8, len);
        if (type === 0x4e4f534a) { json = JSON.parse(new TextDecoder().decode(body)); }
        else if (type === 0x004e4942) { bin = body; }
        offset += 8 + len + ((4 - (len % 4)) % 4);
      }
      if (!json || !bin || !json.meshes || !json.meshes.length) { return null; }
      var group = new THREE.Group();
      var added = 0;
      for (var m = 0; m < json.meshes.length; m++) {
        var prims = json.meshes[m].primitives || [];
        for (var pi = 0; pi < prims.length; pi++) {
          var prim = prims[pi];
          if (prim.attributes.POSITION === undefined) { continue; }
          var posAcc = json.accessors[prim.attributes.POSITION];
          var posView = json.bufferViews[posAcc.bufferView];
          var pos = new Float32Array(bin.buffer, bin.byteOffset + (posView.byteOffset || 0), posAcc.count * 3);
          var geo = new THREE.BufferGeometry();
          geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
          if (prim.indices !== undefined) {
            var idxAcc = json.accessors[prim.indices];
            var idxView = json.bufferViews[idxAcc.bufferView];
            var start = bin.byteOffset + (idxView.byteOffset || 0);
            var idx = idxAcc.componentType === 5125
              ? new Uint32Array(bin.buffer, start, idxAcc.count)
              : new Uint16Array(bin.buffer, start, idxAcc.count);
            geo.setIndex(new THREE.BufferAttribute(idx, 1));
          }
          geo.computeVertexNormals();
          var material = new THREE.MeshStandardMaterial({ color: 0xd9c08a, roughness: 0.45, metalness: 0.25, flatShading: true });
          group.add(new THREE.Mesh(geo, material));
          added += 1;
        }
      }
      if (!added) { return null; }
      var box = new THREE.Box3().setFromObject(group);
      var size = box.getSize(new THREE.Vector3());
      var center = box.getCenter(new THREE.Vector3());
      var radius = Math.max(0.001, Math.max(size.x, size.y, size.z) * 0.5);
      group.children.forEach(function (child) {
        child.position.sub(center);
        child.position.y += radius;
      });
      group.scale.setScalar(1.6 / radius);
      return group;
    } catch (error) { return null; }
  }
  window.__conduitGlbToMesh = glbToMesh;

  function loadModelInto(group, canvas, onLoaded) {
    var local = canvas.getAttribute('data-model');
    var allowApi = !canvas.dataset.scene3d;
    function fromApi() {
      if (typeof fetch !== 'function') { return; }
      fetch('/api/models?limit=1')
        .then(function (res) { return res.json(); })
        .then(function (data) {
          var first = data && data.models && data.models[0];
          if (!first) { return null; }
          return fetch('/api/models/file?path=' + encodeURIComponent(first.path))
            .then(function (res) { return res.arrayBuffer(); })
            .then(function (buffer) {
              var mesh = glbToMesh(buffer);
              if (mesh) { group.add(mesh); canvas.dataset.model = first.path; if (onLoaded) onLoaded(mesh); }
            });
        })
        .catch(function () { /* oflayn: protsedural shakl qoladi */ });
    }
    // Statik saytlarda `data-model` bo'lmasa API so'rovi yuborilmaydi: aks holda
    // har bir turntable sahifasida 404 tarmoq xatosi paydo bo'ladi.
    function loadFromApi(group) { if (allowApi) { fromApi(); } }
    if (!local || typeof fetch !== 'function') { loadFromApi(group); return; }
    fetch(local)
      .then(function (res) {
        if (!res.ok) { throw new Error('model ' + res.status); }
        return res.arrayBuffer();
      })
      .then(function (buffer) {
        var mesh = glbToMesh(buffer);
        if (mesh) { group.add(mesh); canvas.dataset.model = local; if (onLoaded) onLoaded(mesh); }
        else { loadFromApi(group); }
      })
      .catch(function () { loadFromApi(group); });
  }

  function boot(canvas) {
    var variant = canvas.dataset.variant || 'particles';
    var sceneName = canvas.dataset.scene3d || '';
    var renderer;
    try {
      renderer = new THREE.WebGLRenderer({ canvas: canvas, alpha: true, antialias: true, preserveDrawingBuffer: true });
    } catch (err) {
      return; // WebGL yo'q — scene3d.js fallback ishlaydi
    }
    canvas.dataset.three = '1';
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setClearColor(0x000000, 0);
    var scene = new THREE.Scene();
    var camera = new THREE.PerspectiveCamera(46, 1, 0.05, 400);
    var style = getComputedStyle(canvas);
    var accent = (style.getPropertyValue('--accent') || '#4f8ef7').trim() || '#4f8ef7';
    var accent2 = (style.getPropertyValue('--accent-2') || '#5aa9c9').trim() || '#5aa9c9';
    var colorA = new THREE.Color(accent);
    var colorB = new THREE.Color(accent2);
    var root = new THREE.Group();
    scene.add(root);
    canvas.__conduitRoot = root;
    var frames = 0;
    var clock = new THREE.Clock();
    var active = null;
    var configState = window.__conduitConfig || {};
    var userData = { config: configState, dayNight: 'day' };

    function onConfig(event) {
      userData.config = (event && event.detail) || window.__conduitConfig || {};
      if (active && typeof active.onConfig === 'function') { active.onConfig(userData.config); }
    }
    function onCommand(event) {
      var detail = (event && event.detail) || {};
      if (detail.command === 'daynight') {
        userData.dayNight = detail.value || 'day';
        if (active && typeof active.onDayNight === 'function') { active.onDayNight(userData.dayNight); }
      }
      if (detail.command === 'toggle') {
        setPaused(!paused);
      }
    }
    document.addEventListener('conduit:config', onConfig);
    document.addEventListener('conduit:scene-command', onCommand);

    var ctx = {
      THREE: THREE, scene: scene, camera: camera, root: root, renderer: renderer, canvas: canvas,
      colorA: colorA, colorB: colorB, accent: accent, accent2: accent2, clock: clock, userData: userData,
      fit: fitDistance, pedestalTexture: radialPedestalTexture, glbToMesh: glbToMesh, loadModel: loadModelInto,
      config: function () { return userData.config || {}; }
    };

    var started = false;
    if (sceneName && window.__CONDUIT_SCENES && typeof window.__CONDUIT_SCENES[sceneName] === 'function') {
      try {
        active = window.__CONDUIT_SCENES[sceneName](ctx) || null;
        canvas.dataset.sceneActive = sceneName;
        started = true;
      } catch (err) {
        canvas.dataset.sceneError = String(err && err.message || err).slice(0, 120);
      }
    }

    if (!started) {
      // Eski 4 variant (77-bo'lim) — registr sahnasi bo'lmasa ishlaydi.
      if (variant === 'model') {
        root.add(new THREE.Mesh(
          new THREE.TorusKnotGeometry(1.2, 0.34, 160, 24),
          new THREE.MeshStandardMaterial({ color: colorA, roughness: 0.35, metalness: 0.5, emissive: colorA, emissiveIntensity: 0.35 })
        ));
        scene.add(new THREE.AmbientLight(0xffffff, 0.7));
        var modelKey = new THREE.DirectionalLight(0xffffff, 1.25);
        modelKey.position.set(4, 6, 5);
        scene.add(modelKey);
        var modelRim = new THREE.DirectionalLight(colorB, 0.85);
        modelRim.position.set(-5, 2, -4);
        scene.add(modelRim);
        loadModelInto(root, canvas);
      }
      if (variant === 'city') {
        var geo = new THREE.BoxGeometry(1, 1, 1);
        var mat = new THREE.MeshStandardMaterial({ color: colorA, roughness: 0.35, metalness: 0.6 });
        var grid = 14;
        var mesh = new THREE.InstancedMesh(geo, mat, grid * grid);
        var dummy = new THREE.Object3D();
        var index = 0;
        for (var gx = 0; gx < grid; gx++) {
          for (var gz = 0; gz < grid; gz++) {
            var h = 0.6 + ((gx * 7 + gz * 13) % 11) * 0.42;
            dummy.position.set((gx - grid / 2) * 1.5, h / 2 - 3.2, (gz - grid / 2) * 1.5);
            dummy.scale.set(0.8, h, 0.8);
            dummy.updateMatrix();
            mesh.setMatrixAt(index++, dummy.matrix);
          }
        }
        root.add(mesh);
        scene.add(new THREE.AmbientLight(0xffffff, 0.55));
        var key = new THREE.DirectionalLight(0xffffff, 1.4);
        key.position.set(6, 12, 8);
        scene.add(key);
        var rim = new THREE.PointLight(colorB, 40, 60);
        rim.position.set(-6, 3, -6);
        scene.add(rim);
        camera.position.set(0, 2.4, 12);
        active = {
          update: function (t, p) {
            root.rotation.y = t * 0.05;
            camera.position.y = 2.4 + p * 5.5;
            camera.position.z = 12 - p * 3.5;
            camera.lookAt(0, 0, 0);
          }
        };
      } else if (variant === 'knot') {
        var knot = new THREE.Mesh(
          new THREE.TorusKnotGeometry(1.9, 0.52, 220, 28),
          new THREE.MeshStandardMaterial({ color: colorA, roughness: 0.3, metalness: 0.6, emissive: colorA, emissiveIntensity: 0.35 })
        );
        root.add(knot);
        root.position.x = 3.6;
        root.scale.setScalar(0.52);
        var wire = new THREE.Mesh(
          new THREE.TorusKnotGeometry(1.94, 0.56, 120, 16),
          new THREE.MeshBasicMaterial({ color: colorB, wireframe: true, transparent: true, opacity: 0.35 })
        );
        root.add(wire);
        scene.add(new THREE.AmbientLight(0xffffff, 0.45));
        var l1 = new THREE.DirectionalLight(0xffffff, 1.6);
        l1.position.set(5, 6, 7);
        scene.add(l1);
        var l2 = new THREE.PointLight(colorB, 30, 40);
        l2.position.set(-5, -3, 4);
        scene.add(l2);
        camera.position.set(0, 0.4, 7.4);
        active = {
          update: function (t, p) {
            root.rotation.y = t * 0.35 + p * 2.2;
            root.rotation.x = Math.sin(t * 0.3) * 0.25;
            camera.position.z = 7.4 - p * 2.0;
            camera.lookAt(0, 0, 0);
          }
        };
      } else if (variant === 'model') {
        camera.position.set(0, 0.9, 6.6);
        active = {
          update: function (t, p) {
            root.rotation.y = t * 0.4 + p * 1.6;
            camera.position.z = 6.6 - p * 1.4;
            camera.position.y = 0.9 + p * 0.6;
            camera.lookAt(0, 0.6, 0);
          }
        };
      } else {
        var count = 1200;
        var positions = new Float32Array(count * 3);
        for (var i = 0; i < count; i++) {
          var r = 2.2 + Math.pow((i % 97) / 97, 0.6) * 7.5;
          var a = i * 2.399963;
          positions[i * 3] = Math.cos(a) * r;
          positions[i * 3 + 1] = (((i * 37) % 200) / 100 - 1) * 2.6;
          positions[i * 3 + 2] = Math.sin(a) * r;
        }
        var pgeo = new THREE.BufferGeometry();
        pgeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
        var spriteCanvas = document.createElement('canvas');
        spriteCanvas.width = 64;
        spriteCanvas.height = 64;
        var sctx = spriteCanvas.getContext('2d');
        var grad = sctx.createRadialGradient(32, 32, 0, 32, 32, 32);
        grad.addColorStop(0, 'rgba(255,255,255,1)');
        grad.addColorStop(0.35, 'rgba(255,255,255,0.85)');
        grad.addColorStop(1, 'rgba(255,255,255,0)');
        sctx.fillStyle = grad;
        sctx.beginPath();
        sctx.arc(32, 32, 32, 0, Math.PI * 2);
        sctx.fill();
        var sprite = new THREE.CanvasTexture(spriteCanvas);
        var points = new THREE.Points(
          pgeo,
          new THREE.PointsMaterial({
            color: colorA, size: 0.14, map: sprite, transparent: true, opacity: 0.75,
            depthWrite: false, sizeAttenuation: true
          })
        );
        root.add(points);
        var ring = new THREE.Mesh(
          new THREE.TorusGeometry(5.4, 0.012, 8, 220),
          new THREE.MeshBasicMaterial({ color: colorB, transparent: true, opacity: 0.32 })
        );
        ring.rotation.x = 1.2;
        root.add(ring);
        camera.position.set(0, 0.6, 10);
        active = {
          update: function (t, p) {
            root.rotation.y = t * 0.06 + p * 1.6;
            camera.position.z = 10 - p * 3.2;
            camera.position.y = 0.6 + p * 1.2;
            camera.lookAt(0, 0, 0);
          }
        };
      }
    }

    function resize() {
      var rect = canvas.getBoundingClientRect();
      var w = Math.max(1, Math.floor(rect.width));
      var h = Math.max(1, Math.floor(rect.height));
      if (canvas.width !== Math.floor(w * renderer.getPixelRatio()) || canvas.height !== Math.floor(h * renderer.getPixelRatio())) {
        renderer.setSize(w, h, false);
      }
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      if (typeof ctx.onResize === 'function') { ctx.onResize(w, h); }
    }

    function progress() {
      var max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      return Math.min(1, Math.max(0, (window.scrollY || 0) / max));
    }

    var last = 0;
    function frame() {
      requestAnimationFrame(frame);
      var now = performance.now();
      var dt = Math.min(0.05, (now - last) / 1000 || 0.016);
      last = now;
      resize();
      if (paused) {
        canvas.dataset.paused = '1';
        return;
      }
      canvas.dataset.paused = '0';
      var t = clock.getElapsedTime();
      var p = progress();
      if (active && typeof active.update === 'function') {
        active.update(t, p, dt);
      }
      renderer.render(scene, camera);
      frames += 1;
      canvas.dataset.frames = String(frames);
      canvas.dataset.scrollProgress = p.toFixed(3);
    }

    scenes.push({
      setPaused: function (value) {
        paused = value;
        if (!value) { clock.getElapsedTime(); }
      }
    });

    resize();
    window.addEventListener('resize', resize, { passive: true });
    requestAnimationFrame(frame);
  }

  function setPaused(value) {
    paused = !!value;
    document.documentElement.classList.toggle('motion-paused', paused);
    Array.prototype.forEach.call(document.querySelectorAll('[data-motion-toggle]'), function (btn) {
      btn.setAttribute('aria-pressed', paused ? 'true' : 'false');
      btn.textContent = paused ? 'Davom etish' : 'Pauza';
    });
    scenes.forEach(function (item) { item.setPaused(paused); });
    try {
      window.dispatchEvent(new CustomEvent('conduit:motion', { detail: { paused: paused } }));
    } catch (err) { /* eski brauzer */ }
  }
  window.__conduitSetPaused = setPaused;

  Array.prototype.forEach.call(canvases, boot);

  Array.prototype.forEach.call(document.querySelectorAll('[data-motion-toggle]'), function (btn) {
    if (startPaused) {
      btn.setAttribute('aria-pressed', 'true');
      btn.textContent = 'Davom etish';
    }
    btn.addEventListener('click', function () { setPaused(!paused); });
  });
  if (startPaused) { document.documentElement.classList.add('motion-paused'); }

  // -----------------------------------------------------------------------
  // Orbit drag control (PointerEvent) — modelni beshqarish
  // -----------------------------------------------------------------------
  var dragState = { active: false, startX: 0, startY: 0 };
  canvases.forEach(function (canvas) {
    var sceneGroup = null;
    Object.defineProperty(canvas, '__conduitRoot', {
      get: function () { return sceneGroup; },
      set: function (v) { sceneGroup = v; },
    });
    canvas.addEventListener('pointerdown', function (e) {
      if (e.button !== 0) return;
      dragState.active = true;
      dragState.startX = e.clientX;
      dragState.startY = e.clientY;
      canvas.setPointerCapture(e.pointerId);
    }, { passive: false });
    canvas.addEventListener('pointermove', function (e) {
      if (!dragState.active || !sceneGroup) return;
      var dx = (e.clientX - dragState.startX) * 0.005;
      var dy = (e.clientY - dragState.startY) * 0.005;
      sceneGroup.rotation.y += dx;
      sceneGroup.rotation.x = Math.max(-Math.PI / 3, Math.min(Math.PI / 3, sceneGroup.rotation.x + dy));
      dragState.startX = e.clientX;
      dragState.startY = e.clientY;
    }, { passive: false });
    canvas.addEventListener('pointerup', function () {
      dragState.active = false;
      try { canvas.releasePointerCapture(); } catch (err) { /* eski brauzer */ }
    }, { passive: false });
    canvas.addEventListener('pointercancel', function () {
      dragState.active = false;
    }, { passive: false });
  });

  // -----------------------------------------------------------------------
  // Material / rang variant almashtirish API
  // window.__conduitSwapVariant(canvas, variantKey)
  // variantKey: 'silver', 'obsidian', 'champagne', 'default'
  // -----------------------------------------------------------------------
  window.__conduitSwapVariant = function (canvas, variantKey) {
    if (!canvas || !canvas.__conduitRoot) return false;
    var root = canvas.__conduitRoot;
    var colors = {
      silver: [0.72, 0.74, 0.76],
      obsidian: [0.08, 0.08, 0.10],
      champagne: [0.85, 0.78, 0.62],
      default: [0.42, 0.44, 0.46],
    };
    var target = colors[variantKey] || colors.default;
    var changed = 0;
    root.traverse(function (child) {
      if (child.isMesh && child.material) {
        if (Array.isArray(child.material)) {
          child.material.forEach(function (m) {
            if (m.isMeshStandardMaterial) {
              m.color.setRGB(target[0], target[1], target[2]);
              m.needsUpdate = true;
              changed += 1;
            }
          });
        } else if (child.material.isMeshStandardMaterial) {
          child.material.color.setRGB(target[0], target[1], target[2]);
          child.material.needsUpdate = true;
          changed += 1;
        }
      }
    });
    canvas.dataset.variant = variantKey;
    try {
      window.dispatchEvent(new CustomEvent('conduit:variant', { detail: { variant: variantKey, canvas: canvas } }));
    } catch (err) { /* eski brauzer */ }
    return changed > 0;
  };

  // -----------------------------------------------------------------------
  // GLB yuklangandan so'ra avto-framing (kamera masofasini bounding sphere bo'yicha)
  // -----------------------------------------------------------------------
  var _originalLoadModel = loadModelInto;
  loadModelInto = function (group, canvas, onLoaded) {
    var wrapped = function (mesh) {
      if (onLoaded) onLoaded(mesh);
      try {
        var box = new THREE.Box3().setFromObject(mesh);
        var size = box.getSize(new THREE.Vector3());
        var radius = Math.max(0.001, Math.max(size.x, size.y, size.z) * 0.5);
        var center = box.getCenter(new THREE.Vector3());
        if (canvas.dataset.scene3d || canvas.dataset.variant === 'model') {
          var dist = Math.max(radius * 2.5, 3.0);
          camera.position.set(center.x + dist * 0.6, center.y + dist * 0.3, center.z + dist);
          camera.lookAt(center);
        }
        canvas.dataset.modelRadius = String(radius);
        canvas.dataset.modelCenter = [center.x, center.y, center.z].join(',');
      } catch (err) { /* framing xatosi — kritmaslik */ }
    };
    _originalLoadModel(group, canvas, wrapped);
  };

})();
