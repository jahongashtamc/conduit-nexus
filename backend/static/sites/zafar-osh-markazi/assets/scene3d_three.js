/* Conduit 3D sahna (three.js, repo ichida — CDN'siz).
 * 77-bo'lim: three.js ko'rgazmasidagi kabi haqiqiy sahnalar:
 *   particles — zarrachalar kosmosi (additive, scroll dolly)
 *   city      — instanced shahar/grid, scroll flyover
 *   knot      — torus-knot, yorug'lik va wireframe
 * Variant `canvas.dataset.variant` orqali beriladi; THREE bo'lmasa
 * scene3d.js (qo'lda yozilgan WebGL) ishlaydi.
 */
(function () {
  'use strict';
  var THREE = window.THREE;
  if (!THREE) return;
  var canvases = document.querySelectorAll('canvas.scene3d');
  if (!canvases.length) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  if (location.search.indexOf('static=1') !== -1) return;

  function boot(canvas) {
    var variant = canvas.dataset.variant || 'particles';
    var renderer;
    try {
      renderer = new THREE.WebGLRenderer({ canvas: canvas, alpha: true, antialias: true });
    } catch (err) {
      return; // WebGL yo'q — scene3d.js fallback ishlaydi
    }
    canvas.dataset.three = '1';
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    var scene = new THREE.Scene();
    var camera = new THREE.PerspectiveCamera(50, 1, 0.1, 200);
    var style = getComputedStyle(canvas);
    var accent = (style.getPropertyValue('--accent') || '#4f8ef7').trim();
    var accent2 = (style.getPropertyValue('--accent-2') || '#5aa9c9').trim();
    var colorA = new THREE.Color(accent);
    var colorB = new THREE.Color(accent2);
    var root = new THREE.Group();
    scene.add(root);
    var frames = 0;
    var clock = new THREE.Clock();

    if (variant === 'model') {
      // 84-bo'lim: avval protsedural zaxira, GLB kelgach u bilan almashtiriladi.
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
      loadFirstModel(root);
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
    } else if (variant === 'knot') {
      var knot = new THREE.Mesh(
        new THREE.TorusKnotGeometry(1.9, 0.52, 220, 28),
        new THREE.MeshStandardMaterial({ color: colorA, roughness: 0.3, metalness: 0.6, emissive: colorA, emissiveIntensity: 0.35 })
      );
      root.add(knot);
      // Matn ustunini to'smasligi uchun obyekt o'ngga suriladi (77-bo'lim).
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
      // Yumshoq dumaloq zarra (kvadrat nuqtalar emas) — showcase sifati.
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
    }

    // 84-bo'lim: model varianti — kutubxonadagi birinchi GLB ni sahnaga qo'yadi.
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
        var prim = json.meshes[0].primitives[0];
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
        var mesh = new THREE.Mesh(geo, material);
        mesh.position.y = 0.6;
        geo.computeBoundingSphere();
        var radius = geo.boundingSphere ? geo.boundingSphere.radius : 1;
        mesh.scale.setScalar(1.8 / Math.max(0.001, radius));
        return mesh;
      } catch (error) { return null; }
    }

    function applyModelBuffer(group, buffer) {
      var mesh = glbToMesh(buffer);
      if (!mesh) { return false; }
      while (group.children.length) { group.remove(group.children[0]); }
      group.add(mesh);
      return true;
    }

    function loadFromApi(group) {
      if (typeof fetch !== 'function') { return; }
      fetch('/api/models?limit=1')
        .then(function (res) { return res.json(); })
        .then(function (data) {
          var first = data && data.models && data.models[0];
          if (!first) { return null; }
          return fetch('/api/models/file?path=' + encodeURIComponent(first.path))
            .then(function (res) { return res.arrayBuffer(); })
            .then(function (buffer) {
              if (applyModelBuffer(group, buffer)) { canvas.dataset.model = first.path; }
            });
        })
        .catch(function () { /* oflayn: protsedural shakl qoladi */ });
    }

    function loadFirstModel(group) {
      // 58.7: nashr etilgan statik sayt API tokenni bilmaydi (/api/models -> 401).
      // Shuning uchun model sayt ichiga `assets/models/` ga nusxalanadi va
      // nisbiy yo'ldan yuklanadi; API faqat zaxira (studio ichida).
      var local = canvas.getAttribute('data-model');
      if (!local || typeof fetch !== 'function') { loadFromApi(group); return; }
      fetch(local)
        .then(function (res) {
          if (!res.ok) { throw new Error('model ' + res.status); }
          return res.arrayBuffer();
        })
        .then(function (buffer) {
          if (!applyModelBuffer(group, buffer)) { loadFromApi(group); }
          else { canvas.dataset.model = local; }
        })
        .catch(function () { loadFromApi(group); });
    }

    function resize() {
      var rect = canvas.getBoundingClientRect();
      var w = Math.max(1, Math.floor(rect.width));
      var h = Math.max(1, Math.floor(rect.height));
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    }

    function progress() {
      var max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      return Math.min(1, Math.max(0, (window.scrollY || 0) / max));
    }

    function frame() {
      var t = clock.getElapsedTime();
      var p = progress();
      resize();
      if (variant === 'city') {
        root.rotation.y = t * 0.05;
        camera.position.y = 2.4 + p * 5.5;
        camera.position.z = 12 - p * 3.5;
        camera.lookAt(0, 0, 0);
      } else if (variant === 'knot') {
        root.rotation.y = t * 0.35 + p * 2.2;
        root.rotation.x = Math.sin(t * 0.3) * 0.25;
        camera.position.z = 7.4 - p * 2.0;
        camera.lookAt(0, 0, 0);
      } else if (variant === 'model') {
        root.rotation.y = t * 0.4 + p * 1.6;
        camera.position.z = 6.6 - p * 1.4;
        camera.position.y = 0.9 + p * 0.6;
        camera.lookAt(0, 0.6, 0);
      } else {
        root.rotation.y = t * 0.06 + p * 1.6;
        camera.position.z = 10 - p * 3.2;
        camera.position.y = 0.6 + p * 1.2;
        camera.lookAt(0, 0, 0);
      }
      renderer.render(scene, camera);
      frames += 1;
      canvas.dataset.frames = String(frames);
      canvas.dataset.scrollProgress = p.toFixed(3);
      requestAnimationFrame(frame);
    }

    resize();
    window.addEventListener('resize', resize, { passive: true });
    requestAnimationFrame(frame);
  }

  Array.prototype.forEach.call(canvases, boot);
})();
