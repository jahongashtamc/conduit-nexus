/* ---- scenes registry ---- */
/* S13: ambient_steam_particles — issiq bug' zarralari (kafe/restoran uchun). */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.ambient_steam_particles = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var count = 480;
    var positions = new Float32Array(count * 3);
    var seeds = [];
    for (var i = 0; i < count; i++) {
      seeds.push(((i * 37) % 100) / 100);
      positions[i * 3] = (Math.sin(i * 12.9898) * 43758.5453 % 1) * 5.6 - 2.8;
      positions[i * 3 + 1] = ((i * 47) % 100) / 100 * 3.6 - 0.6;
      positions[i * 3 + 2] = (Math.sin(i * 78.233) * 43758.5453 % 1) * 3.2 - 1.6;
    }
    var geo = new T.BufferGeometry();
    geo.setAttribute('position', new T.BufferAttribute(positions, 3));
    var spriteCanvas = document.createElement('canvas'); spriteCanvas.width = 64; spriteCanvas.height = 64;
    var sx = spriteCanvas.getContext('2d');
    var sg = sx.createRadialGradient(32, 32, 0, 32, 32, 32);
    sg.addColorStop(0, 'rgba(255,255,255,0.95)'); sg.addColorStop(0.5, 'rgba(255,255,255,0.35)'); sg.addColorStop(1, 'rgba(255,255,255,0)');
    sx.fillStyle = sg; sx.beginPath(); sx.arc(32, 32, 32, 0, Math.PI * 2); sx.fill();
    var sprite = new T.CanvasTexture(spriteCanvas);
    var steam = new T.Points(geo, new T.PointsMaterial({ color: 0xf2d6a2, size: 0.42, map: sprite, transparent: true, opacity: 0.32, depthWrite: false }));
    root.add(steam);
    // Stol ustidagi chashka + bug' manbasi.
    var ceramic = new T.MeshStandardMaterial({ color: 0xf2e6d0, roughness: 0.32, metalness: 0.05 });
    var cup = new T.Mesh(new T.CylinderGeometry(0.42, 0.32, 0.5, 40), ceramic);
    cup.position.y = 0.25; root.add(cup);
    var coffee = new T.Mesh(new T.CircleGeometry(0.37, 40), new T.MeshStandardMaterial({ color: 0x3a1e12, roughness: 0.2, metalness: 0.1 }));
    coffee.rotation.x = -Math.PI / 2; coffee.position.y = 0.5; root.add(coffee);
    var saucer = new T.Mesh(new T.CylinderGeometry(0.86, 0.9, 0.06, 48), ceramic);
    saucer.position.y = -0.02; root.add(saucer);
    var handle = new T.Mesh(new T.TorusGeometry(0.2, 0.055, 12, 28), ceramic);
    handle.position.set(0.5, 0.28, 0); root.add(handle);
    var table = new T.Mesh(new T.CylinderGeometry(1.5, 1.6, 0.08, 56), new T.MeshStandardMaterial({ color: 0x5a3a24, roughness: 0.7, metalness: 0.05 }));
    table.position.y = -0.14; root.add(table);
    ctx.scene.add(new T.AmbientLight(0xfff3e0, 0.8));
    var warm = new T.DirectionalLight(0xffd9a8, 1.7); warm.position.set(3, 4, 4); ctx.scene.add(warm);
    var rim = new T.PointLight(ctx.colorA, 18, 20); rim.position.set(-3, 2, -2); ctx.scene.add(rim);
    var dist = ctx.fit(ctx.camera, 2.4, 1.14);
    ctx.camera.position.set(dist * 0.28, 1.25, dist * 0.82);
    ctx.camera.lookAt(0, 0.55, 0);
    ctx.onResize = function () {
      dist = ctx.fit(ctx.camera, 2.4, 1.14);
      ctx.camera.position.set(dist * 0.28, 1.25, dist * 0.82);
      ctx.camera.lookAt(0, 0.55, 0);
    };
    var attr = geo.attributes.position;
    return {
      update: function (t, p) {
        for (var i = 0; i < attr.count; i++) {
          var s = seeds[i];
          var y = ((s * 3.6 + t * (0.35 + s * 0.3)) % 3.6) - 0.45;
          var drift = Math.sin(t * 0.7 + i) * 0.18 * (y + 1);
          attr.setX(i, attr.getX(i) * 0.995 + drift * 0.004);
          attr.setY(i, y);
        }
        attr.needsUpdate = true;
        steam.material.opacity = 0.24 + 0.1 * Math.sin(t * 0.9);
        root.rotation.y = t * 0.1 + p * 0.5;
        ctx.camera.position.z = dist * 0.82 * (1 - p * 0.06);
        ctx.camera.lookAt(0, 0.55, 0);
      }
    };
  };
})();

/* S4: arch_massing — quyosh burchagi bilan soya tushadigan villa/bloklar. */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.arch_massing = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var limestone = new T.MeshStandardMaterial({ color: 0xe8dfd0, roughness: 0.82, metalness: 0.02 });
    var bronze = new T.MeshStandardMaterial({ color: 0x9c7a4d, roughness: 0.35, metalness: 0.7 });
    var concrete = new T.MeshStandardMaterial({ color: 0xb9b5ad, roughness: 0.9 });
    var glassMat = new T.MeshStandardMaterial({ color: 0x6fa6c4, roughness: 0.12, metalness: 0.35, emissive: 0x1b3748, emissiveIntensity: 0.5 });
    var leaf = new T.MeshStandardMaterial({ color: 0x5c7d5a, roughness: 0.85 });
    var ground = new T.Mesh(new T.CylinderGeometry(6.6, 6.9, 0.2, 64), new T.MeshStandardMaterial({ color: 0xd9d2c4, roughness: 0.95 }));
    ground.position.y = -0.1;
    root.add(ground);
    function block(w, h, d, x, y, z, mat) {
      var mesh = new T.Mesh(new T.BoxGeometry(w, h, d), mat);
      mesh.position.set(x, y + h / 2, z);
      root.add(mesh);
      return mesh;
    }
    // Asosiy villa massasi + qanot + hovli devori.
    block(3.2, 1.35, 2.2, -0.6, 0, 0, limestone);
    block(1.5, 2.1, 1.8, 1.2, 0, -0.3, limestone);
    block(1.4, 0.5, 1.6, -2.5, 0, 0.4, concrete);
    block(2.8, 0.16, 1.9, 1.0, 0, 1.75, bronze);
    var wall = block(4.8, 0.55, 0.14, 0.2, 0, 2.55, concrete);
    // Derazalar.
    [[-1.5, 0.85, 1.12], [-0.3, 0.85, 1.12], [0.9, 0.85, 1.12], [1.2, 1.55, 0.62]].forEach(function (w) {
      var win = new T.Mesh(new T.BoxGeometry(0.62, 0.48, 0.05), glassMat);
      win.position.set(w[0], w[1], w[2] + 0.001);
      root.add(win);
    });
    // Daraxtlar (konus + silindr).
    [[-3.6, 1.8], [-4.3, -0.8], [3.2, 1.4], [3.8, -1.2], [-2.2, -2.4]].forEach(function (pos, i) {
      var trunk = new T.Mesh(new T.CylinderGeometry(0.06, 0.08, 0.5, 8), bronze);
      trunk.position.set(pos[0], 0.25, pos[1]); root.add(trunk);
      var crown = new T.Mesh(new T.ConeGeometry(0.38, 1.1, 10), leaf);
      crown.position.set(pos[0], 1.0 + (i % 2) * 0.15, pos[1]); root.add(crown);
    });
    // Hovuz.
    var pool = new T.Mesh(new T.CircleGeometry(1.0, 36), new T.MeshStandardMaterial({ color: 0x2f8f9a, roughness: 0.1, metalness: 0.4 }));
    pool.rotation.x = -Math.PI / 2; pool.position.set(-1.2, 0.02, 1.7); pool.scale.set(1.3, 0.7, 1); root.add(pool);

    var sun = new T.DirectionalLight(0xfff1dc, 2.2);
    sun.castShadow = false;
    sun.position.set(4, 6, 3);
    ctx.scene.add(sun);
    ctx.scene.add(new T.AmbientLight(0xfff8ee, 0.62));
    var sky = new T.DirectionalLight(0x7fb6d9, 0.5); sky.position.set(-4, 3, -5); ctx.scene.add(sky);

    var dist = ctx.fit(ctx.camera, 6.2, 1.12);
    ctx.camera.position.set(dist * 0.42, dist * 0.5, dist * 0.74);
    ctx.camera.lookAt(0, 0.7, 0);
    return {
      update: function (t, p) {
        var angle = t * 0.25 + 0.6;
        sun.position.set(Math.cos(angle) * 6, 4.2 + Math.sin(angle * 0.7) * 1.6, Math.sin(angle) * 6);
        root.rotation.y = Math.sin(t * 0.12) * 0.22 - 0.18;
        pool.material.color.setHSL(0.52, 0.5, 0.42 + Math.sin(t * 1.4) * 0.04);
        ctx.camera.position.y = dist * (0.5 - p * 0.05);
        ctx.camera.lookAt(0, 0.7, 0);
      }
    };
  };
})();

/* S9: constellation_nodes — ko'nikma grafi: yulduz tugunlari va bog'lanishlar. */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.constellation_nodes = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var layers = [];
    var palette = [ctx.accent, ctx.accent2, 0xffffff];
    // Uch halqali yulduz turkumi.
    for (var layer = 0; layer < 3; layer++) {
      var group = new T.Group();
      var count = 10 + layer * 2;
      var radius = 1.3 + layer * 0.65;
      var pts = [];
      for (var i = 0; i < count; i++) {
        var angle = i / count * Math.PI * 2;
        var rr = radius * (0.86 + 0.14 * Math.sin(i * 4.7 + layer));
        var p = new T.Vector3(Math.cos(angle) * rr, (layer - 1) * 0.55 + Math.sin(i * 2.3) * 0.32, Math.sin(angle) * rr);
        pts.push(p);
        var star = new T.Mesh(new T.OctahedronGeometry(0.055 + (i % 3) * 0.018, 0), new T.MeshStandardMaterial({ color: palette[layer % palette.length], emissive: palette[layer % palette.length], emissiveIntensity: 1.2, roughness: 0.3 }));
        star.position.copy(p);
        group.add(star);
      }
      var linePos = [];
      for (var k = 0; k < pts.length; k++) {
        var next = pts[(k + 1) % pts.length];
        linePos.push(pts[k].x, pts[k].y, pts[k].z, next.x, next.y, next.z);
        if (k % 3 === 0) {
          var far = pts[(k + 4) % pts.length];
          linePos.push(pts[k].x, pts[k].y, pts[k].z, far.x, far.y, far.z);
        }
      }
      var geo = new T.BufferGeometry();
      geo.setAttribute('position', new T.Float32BufferAttribute(linePos, 3));
      group.add(new T.LineSegments(geo, new T.LineBasicMaterial({ color: palette[layer % palette.length], transparent: true, opacity: 0.5 })));
      root.add(group);
      layers.push({ group: group, speed: 0.12 + layer * 0.08, dir: layer % 2 ? -1 : 1 });
    }
    // Markaziy bilim yadrosi.
    var core = new T.Mesh(new T.IcosahedronGeometry(0.42, 1), new T.MeshStandardMaterial({ color: 0xffffff, emissive: ctx.colorA, emissiveIntensity: 0.8, roughness: 0.25, metalness: 0.5 }));
    root.add(core);
    ctx.scene.add(new T.AmbientLight(0xffffff, 0.7));
    var light = new T.PointLight(ctx.colorA, 28, 20); light.position.set(2, 2, 3); ctx.scene.add(light);
    var dist = ctx.fit(ctx.camera, 2.95, 1.14);
    ctx.camera.position.set(0, 0.5, dist);
    ctx.camera.lookAt(0, 0, 0);
    ctx.onResize = function () { dist = ctx.fit(ctx.camera, 2.95, 1.14); ctx.camera.position.set(0, 0.5, dist); };
    return {
      update: function (t, p) {
        layers.forEach(function (layer, index) {
          layer.group.rotation.y = t * layer.speed * layer.dir + index * 0.6;
          layer.group.rotation.x = Math.sin(t * 0.3 + index) * 0.25;
        });
        core.rotation.y = t * 0.7; core.rotation.x = t * 0.4;
        core.scale.setScalar(1 + Math.sin(t * 2.1) * 0.06);
        ctx.camera.position.z = dist * (1 - p * 0.07);
      }
    };
  };
})();

/* S1: globe_routes — kunduz/tun Yer, Fresnel atmosfera, GLSL kometa yoylar,
 * yo'nalishga qaragan samolyotlar, radar to'lqinlari. */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.globe_routes = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var dayTex = makeTexture(false);
    var nightTex = makeTexture(true);
    ctx.canvas.dataset.textureSource = 'procedural';
    var globeMat = new T.MeshStandardMaterial({ map: dayTex, roughness: 0.82, metalness: 0.08, emissive: new T.Color(0x0a1a30), emissiveIntensity: 0.35 });
    var globe = new T.Mesh(new T.SphereGeometry(1, 48, 32), globeMat);
    root.add(globe);

    // Ikki qavat atmosfera halosi — tashqi qavat kesilmasligi uchun 1.16 radius.
    function halo(scale, color, opacity, power) {
      var mat = new T.ShaderMaterial({
        transparent: true, blending: T.AdditiveBlending, side: T.BackSide, depthWrite: false,
        uniforms: { uColor: { value: new T.Color(color) }, uOpacity: { value: opacity }, uPower: { value: power } },
        vertexShader: 'varying vec3 vNormal; varying vec3 vView; void main(){ vNormal = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position,1.0); vView = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }',
        fragmentShader: 'uniform vec3 uColor; uniform float uOpacity; uniform float uPower; varying vec3 vNormal; varying vec3 vView; void main(){ float f = pow(1.0 - abs(dot(vNormal, vView)), uPower); gl_FragColor = vec4(uColor, f * uOpacity); }'
      });
      var mesh = new T.Mesh(new T.SphereGeometry(scale, 40, 28), mat);
      root.add(mesh);
      return mesh;
    }
    halo(1.07, ctx.accent2, 0.75, 2.6);
    halo(1.16, ctx.accent, 0.35, 3.4);

    // Radar to'lqinlari.
    var ripples = [];
    for (var r = 0; r < 3; r++) {
      var ring = new T.Mesh(new T.RingGeometry(0.12, 0.135, 40), new T.MeshBasicMaterial({ color: ctx.accent, transparent: true, opacity: 0.7, side: T.DoubleSide }));
      ripples.push(ring);
    }

    // GLSL oqar kometa yoylari + samolyotlar.
    var cityA = latLon(41.3, 69.2), cityB = latLon(39.65, 66.96), cityC = latLon(41.38, 60.36);
    var cityD = latLon(48.85, 2.35), cityE = latLon(35.68, 139.7), cityF = latLon(40.71, -74.0);
    var routes = [[cityA, cityB], [cityB, cityC], [cityA, cityD], [cityA, cityE], [cityA, cityF], [cityC, cityD]];
    var arcMats = [];
    var arclineMat = new T.ShaderMaterial({
      transparent: true, depthWrite: false, blending: T.AdditiveBlending,
      uniforms: { uTime: { value: 0 }, uColorA: { value: ctx.colorA }, uColorB: { value: ctx.colorB } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'uniform float uTime; uniform vec3 uColorA; uniform vec3 uColorB; varying vec2 vUv; void main(){ float pulse = 0.45 + 0.55 * sin(vUv.x * 18.0 - uTime * 4.0); vec3 col = mix(uColorA, uColorB, vUv.x); gl_FragColor = vec4(col, 0.35 + 0.55 * pulse); }'
    });
    arcMats.push(arclineMat);
    var crafts = [];
    routes.forEach(function (pair, index) {
      var a = pair[0].clone().multiplyScalar(1.01), b = pair[1].clone().multiplyScalar(1.01);
      var mid = a.clone().add(b).multiplyScalar(0.5).normalize().multiplyScalar(1.0 + a.distanceTo(b) * 0.34);
      var curve = new T.QuadraticBezierCurve3(a, mid, b);
      var tube = new T.Mesh(new T.TubeGeometry(curve, 48, 0.007, 6, false), arclineMat);
      root.add(tube);
      var craft = new T.Mesh(new T.ConeGeometry(0.036, 0.11, 8), new T.MeshBasicMaterial({ color: index % 2 ? ctx.accent : ctx.accent2 }));
      craft.userData = { curve: curve, offset: index / routes.length };
      root.add(craft);
      crafts.push(craft);
      if (index === 0) {
        var ripple = ripples[0];
        ripple.position.copy(b).multiplyScalar(1.012);
        ripple.lookAt(b.clone().multiplyScalar(2));
        root.add(ripple);
      }
    });
    var s1 = new T.Mesh(new T.RingGeometry(0.10, 0.115, 32), new T.MeshBasicMaterial({ color: ctx.accent2, transparent: true, opacity: 0.55, side: T.DoubleSide }));
    s1.position.copy(cityA).multiplyScalar(1.012); s1.lookAt(cityA.clone().multiplyScalar(2)); root.add(s1); ripples[1] = s1;
    var s2 = new T.Mesh(new T.RingGeometry(0.10, 0.115, 32), new T.MeshBasicMaterial({ color: ctx.accent, transparent: true, opacity: 0.55, side: T.DoubleSide }));
    s2.position.copy(cityC).multiplyScalar(1.012); s2.lookAt(cityC.clone().multiplyScalar(2)); root.add(s2); ripples[2] = s2;

    ctx.scene.add(new T.AmbientLight(0xffffff, 0.65));
    var sun = new T.DirectionalLight(0xffffff, 1.7);
    sun.position.set(3.5, 2.5, 4.5);
    ctx.scene.add(sun);
    var rim = new T.PointLight(ctx.colorB, 18, 30);
    rim.position.set(-3, -1, 3);
    ctx.scene.add(rim);

    var fit = 0;
    function computeFit() {
      var radius = 1.32;
      fit = ctx.fit(ctx.camera, radius, 1.3);
      ctx.camera.position.set(0, 0.18, fit);
      ctx.camera.lookAt(0, 0, 0);
    }
    computeFit();
    ctx.onResize = computeFit;

    var next = new T.Vector3();
    return {
      update: function (t, p) {
        root.rotation.y = t * 0.12 + p * 0.9;
        arclineMat.uniforms.uTime.value = t;
        crafts.forEach(function (craft, index) {
          var info = craft.userData;
          var u = (t * 0.08 + info.offset) % 1;
          var u2 = Math.min(0.999, u + 0.01);
          var pos = info.curve.getPoint(u);
          var ahead = info.curve.getPoint(u2);
          craft.position.copy(pos);
          root.updateMatrixWorld(true);
          next.copy(ahead);
          root.localToWorld(next);
          craft.lookAt(next);
        });
        ripples.forEach(function (ring, index) {
          var phase = (t * 0.6 + index * 0.33) % 1;
          ring.scale.setScalar(0.8 + phase * 2.6);
          ring.material.opacity = 0.65 * (1 - phase);
        });
        // Scroll dolly: kamera yaqinlashadi, lekin globus kesilmaydi.
        ctx.camera.position.z = fit * (1 - p * 0.06);
        ctx.camera.lookAt(0, 0, 0);
      },
      onDayNight: function (mode) {
        globeMat.map = mode === 'night' ? nightTex : dayTex;
        globeMat.emissiveIntensity = mode === 'night' ? 1.1 : 0.35;
        globeMat.emissive.set(mode === 'night' ? 0x0d2244 : 0x0a1a30);
        sun.intensity = mode === 'night' ? 0.55 : 1.7;
        ctx.canvas.dataset.dayNight = mode || 'day';
      }
    };

    function latLon(lat, lon) {
      var phi = (90 - lat) * Math.PI / 180;
      var theta = (lon + 180) * Math.PI / 180;
      return new T.Vector3(-Math.sin(phi) * Math.cos(theta), Math.cos(phi), Math.sin(phi) * Math.sin(theta));
    }

    function makeTexture(isNight) {
      var c = document.createElement('canvas');
      c.width = 512; c.height = 256;
      var x = c.getContext('2d');
      var g = x.createLinearGradient(0, 0, 0, 256);
      if (isNight) { g.addColorStop(0, '#030814'); g.addColorStop(0.5, '#0a1630'); g.addColorStop(1, '#040a18'); }
      else { g.addColorStop(0, '#2b6fa3'); g.addColorStop(0.5, '#1c5b86'); g.addColorStop(1, '#143f63'); }
      x.fillStyle = g; x.fillRect(0, 0, 512, 256);
      // Deterministik quruqlik dog'lari.
      var seed = 17;
      function rnd() { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; }
      for (var i = 0; i < 90; i++) {
        var cx = rnd() * 512, cy = 30 + rnd() * 196, w = 8 + rnd() * 34, h = 5 + rnd() * 18;
        x.fillStyle = isNight ? 'rgba(34,58,84,0.85)' : 'rgba(86,130,88,0.9)';
        x.beginPath(); x.ellipse(cx, cy, w, h, rnd() * 3, 0, Math.PI * 2); x.fill();
      }
      if (isNight) {
        for (var j = 0; j < 260; j++) {
          x.fillStyle = 'rgba(255,214,140,' + (0.35 + rnd() * 0.6) + ')';
          x.fillRect(rnd() * 512, rnd() * 256, 1.6, 1.6);
        }
      }
      var tex = new T.CanvasTexture(c);
      tex.wrapS = T.RepeatWrapping;
      tex.needsUpdate = true;
      return tex;
    }
  };
  // Fintech koridorlari — xuddi shu globus, boshqa palitra va kamroq yoy.
  window.__CONDUIT_SCENES.globe_corridors = window.__CONDUIT_SCENES.globe_routes;
})();

/* S10: kinetic_grid_pulse — beat bilan pulsatsiyalanuvchi bar grid. */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.kinetic_grid_pulse = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var cols = 12, rows = 12, total = cols * rows;
    var geo = new T.BoxGeometry(0.42, 1, 0.42);
    var mat = new T.MeshStandardMaterial({ color: ctx.colorA, emissive: ctx.colorA, emissiveIntensity: 0.9, roughness: 0.35, metalness: 0.4 });
    var mesh = new T.InstancedMesh(geo, mat, total);
    root.add(mesh);
    var dummy = new T.Object3D();
    var accentBars = new T.InstancedMesh(geo, new T.MeshStandardMaterial({ color: ctx.colorB, emissive: ctx.colorB, emissiveIntensity: 1.0, roughness: 0.3 }), 18);
    root.add(accentBars);
    var floor = new T.Mesh(new T.PlaneGeometry(14, 14), new T.MeshStandardMaterial({ color: 0x070808, roughness: 0.9 }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = -0.5; root.add(floor);
    ctx.scene.add(new T.AmbientLight(0xffffff, 0.55));
    var light = new T.PointLight(ctx.colorA, 40, 30); light.position.set(0, 5, 4); ctx.scene.add(light);
    var rim = new T.PointLight(ctx.colorB, 26, 30); rim.position.set(-4, 2, -4); ctx.scene.add(rim);
    var dist = ctx.fit(ctx.camera, 6.2, 1.02);
    ctx.camera.position.set(0, dist * 0.34, dist * 0.78);
    ctx.camera.lookAt(0, 0.4, 0);
    return {
      update: function (t, p) {
        var beat = Math.pow(Math.abs(Math.sin(t * 3.1)), 2.2);
        var idx = 0;
        for (var gx = 0; gx < cols; gx++) {
          for (var gz = 0; gz < rows; gz++) {
            var d = Math.sqrt(Math.pow(gx - cols / 2 + 0.5, 2) + Math.pow(gz - rows / 2 + 0.5, 2));
            var h = 0.25 + (Math.sin(t * 2.2 - d * 0.85) * 0.5 + 0.5) * 1.8 * (0.45 + beat * 0.75);
            dummy.position.set((gx - cols / 2 + 0.5) * 0.62, h / 2 - 0.45, (gz - rows / 2 + 0.5) * 0.62);
            dummy.scale.set(1, Math.max(0.1, h), 1);
            dummy.updateMatrix();
            mesh.setMatrixAt(idx++, dummy.matrix);
          }
        }
        mesh.instanceMatrix.needsUpdate = true;
        for (var a = 0; a < 18; a++) {
          var h2 = 0.6 + Math.abs(Math.sin(t * 4.2 + a * 0.7)) * 2.6 * (0.5 + beat);
          dummy.position.set((a - 8.5) * 0.62, h2 / 2 - 0.45, 4.0);
          dummy.scale.set(1, h2, 1);
          dummy.updateMatrix();
          accentBars.setMatrixAt(a, dummy.matrix);
        }
        accentBars.instanceMatrix.needsUpdate = true;
        light.intensity = 30 + beat * 30;
        root.rotation.y = Math.sin(t * 0.16) * 0.2 + p * 0.5;
        ctx.camera.position.y = dist * (0.34 - p * 0.05);
        ctx.camera.lookAt(0, 0.4, 0);
      }
    };
  };
})();

/* S6: liquid_blob — vertex displacement GLSL suyuq shakl + fresnel qatlam. */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.liquid_blob = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var uniforms = { uTime: { value: 0 }, uA: { value: ctx.colorA }, uB: { value: ctx.colorB } };
    var mat = new T.ShaderMaterial({
      uniforms: uniforms, transparent: true,
      vertexShader: 'uniform float uTime; varying vec3 vNormal; varying vec3 vView; varying float vWave;\n' +
        'void main(){\n' +
        '  vec3 p = position;\n' +
        '  float w = sin(p.x * 2.4 + uTime * 1.1) * cos(p.y * 2.1 - uTime * 0.9) * sin(p.z * 2.7 + uTime * 0.7);\n' +
        '  float w2 = sin(p.y * 5.2 + uTime * 1.7) * 0.35;\n' +
        '  vWave = w + w2;\n' +
        '  p += normal * (w * 0.24 + w2 * 0.12);\n' +
        '  vNormal = normalize(normalMatrix * normal);\n' +
        '  vec4 mv = modelViewMatrix * vec4(p, 1.0);\n' +
        '  vView = normalize(-mv.xyz);\n' +
        '  gl_Position = projectionMatrix * mv;\n' +
        '}',
      fragmentShader: 'uniform vec3 uA; uniform vec3 uB; varying vec3 vNormal; varying vec3 vView; varying float vWave;\n' +
        'void main(){\n' +
        '  float fresnel = pow(1.0 - abs(dot(normalize(vNormal), normalize(vView))), 2.2);\n' +
        '  vec3 col = mix(uA, uB, clamp(vWave * 0.5 + 0.5, 0.0, 1.0));\n' +
        '  col += vec3(1.0) * fresnel * 0.35;\n' +
        '  gl_FragColor = vec4(col, 0.86 + fresnel * 0.14);\n' +
        '}'
    });
    var blob = new T.Mesh(new T.IcosahedronGeometry(1.5, 5), mat);
    root.add(blob);
    var shellMat = new T.MeshBasicMaterial({ color: ctx.accent, wireframe: true, transparent: true, opacity: 0.22 });
    var shell = new T.Mesh(new T.IcosahedronGeometry(1.72, 2), shellMat);
    root.add(shell);
    var halo = new T.Mesh(new T.RingGeometry(1.95, 2.0, 96), new T.MeshBasicMaterial({ color: ctx.accent2, transparent: true, opacity: 0.4, side: T.DoubleSide }));
    halo.rotation.x = 1.05;
    root.add(halo);
    ctx.scene.add(new T.AmbientLight(0xffffff, 0.6));
    var rimLight = new T.PointLight(ctx.colorA, 30, 30); rimLight.position.set(3, 2, 4); ctx.scene.add(rimLight);

    var dist = ctx.fit(ctx.camera, 2.25, 1.14);
    ctx.camera.position.set(0, 0, dist);
    ctx.camera.lookAt(0, 0, 0);
    ctx.onResize = function () {
      dist = ctx.fit(ctx.camera, 2.25, 1.14);
      ctx.camera.position.set(0, 0, dist);
      ctx.camera.lookAt(0, 0, 0);
    };
    return {
      update: function (t, p) {
        uniforms.uTime.value = t;
        blob.rotation.y = t * 0.32; blob.rotation.z = Math.sin(t * 0.25) * 0.3;
        shell.rotation.y = -t * 0.18; shell.rotation.x = t * 0.12;
        halo.rotation.z = t * 0.4;
        ctx.camera.position.z = dist * (1 - p * 0.08);
      }
    };
  };
})();

/* S8: neural_lattice — tugunlar va sinaps chiziqlari (neyro-tarmoq). */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.neural_lattice = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var nodes = [];
    var seed = 29;
    function rnd() { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; }
    for (var i = 0; i < 70; i++) {
      var theta = rnd() * Math.PI * 2, phi = Math.acos(2 * rnd() - 1), r = 1.0 + rnd() * 1.3;
      nodes.push(new T.Vector3(r * Math.sin(phi) * Math.cos(theta), r * Math.cos(phi) * 0.85, r * Math.sin(phi) * Math.sin(theta)));
    }
    var pos = [], col = [];
    var cA = ctx.colorA, cB = ctx.colorB, c = new T.Color();
    for (var a = 0; a < nodes.length; a++) {
      for (var b = a + 1; b < nodes.length; b++) {
        if (nodes[a].distanceTo(nodes[b]) > 1.15) continue;
        pos.push(nodes[a].x, nodes[a].y, nodes[a].z, nodes[b].x, nodes[b].y, nodes[b].z);
        c.copy(cA).lerp(cB, (a % 7) / 7);
        col.push(c.r, c.g, c.b, c.r, c.g, c.b);
      }
    }
    var lineGeo = new T.BufferGeometry();
    lineGeo.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
    lineGeo.setAttribute('color', new T.Float32BufferAttribute(col, 3));
    var lines = new T.LineSegments(lineGeo, new T.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.55, blending: T.AdditiveBlending }));
    root.add(lines);
    var nodeGeo = new T.BufferGeometry();
    var np = [];
    nodes.forEach(function (n) { np.push(n.x, n.y, n.z); });
    nodeGeo.setAttribute('position', new T.Float32BufferAttribute(np, 3));
    var nodeSprite = document.createElement('canvas'); nodeSprite.width = 48; nodeSprite.height = 48;
    var nx = nodeSprite.getContext('2d');
    var ng = nx.createRadialGradient(24, 24, 1, 24, 24, 24);
    ng.addColorStop(0, 'rgba(255,255,255,1)'); ng.addColorStop(0.4, 'rgba(255,255,255,0.7)'); ng.addColorStop(1, 'rgba(255,255,255,0)');
    nx.fillStyle = ng; nx.beginPath(); nx.arc(24, 24, 24, 0, Math.PI * 2); nx.fill();
    var nodeTex = new T.CanvasTexture(nodeSprite);
    var points = new T.Points(nodeGeo, new T.PointsMaterial({ color: ctx.accent2, size: 0.16, map: nodeTex, transparent: true, opacity: 0.95, depthWrite: false }));
    root.add(points);
    var orbit = new T.Mesh(new T.TorusGeometry(2.4, 0.012, 8, 160), new T.MeshBasicMaterial({ color: ctx.accent, transparent: true, opacity: 0.45 }));
    orbit.rotation.x = 1.15; root.add(orbit);
    var dist = ctx.fit(ctx.camera, 2.55, 1.12);
    ctx.camera.position.set(0, 0.25, dist);
    ctx.camera.lookAt(0, 0, 0);
    ctx.onResize = function () { dist = ctx.fit(ctx.camera, 2.55, 1.12); ctx.camera.position.set(0, 0.25, dist); };
    return {
      update: function (t, p) {
        root.rotation.y = t * 0.16;
        root.rotation.x = Math.sin(t * 0.22) * 0.12;
        orbit.rotation.z = t * 0.32;
        var mat = points.material;
        mat.opacity = 0.75 + 0.22 * Math.sin(t * 2.4);
        mat.size = 0.15 + 0.03 * Math.sin(t * 1.8);
        lines.material.opacity = 0.42 + 0.18 * Math.sin(t * 1.2);
        ctx.camera.position.z = dist * (1 - p * 0.07);
      }
    };
  };
})();

/* S12: organic_wave_soft — klinika uchun xotirjam past-chastotali to'lqin. */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.organic_wave_soft = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var geo = new T.PlaneGeometry(9, 9, 56, 56);
    geo.rotateX(-Math.PI / 2);
    var mat = new T.MeshStandardMaterial({ color: ctx.colorB, roughness: 0.7, metalness: 0.1, transparent: true, opacity: 0.72, wireframe: false, side: T.DoubleSide, emissive: ctx.colorA, emissiveIntensity: 0.25 });
    var waves = new T.Mesh(geo, mat);
    waves.position.y = -0.9;
    root.add(waves);
    var wire = new T.Mesh(geo, new T.MeshBasicMaterial({ color: ctx.accent, wireframe: true, transparent: true, opacity: 0.22 }));
    wire.position.y = -0.88;
    root.add(wire);
    var orbs = [];
    [[-1.6, 0.8, 0.2, 0.42], [1.5, 0.3, -0.4, 0.56], [0.4, 1.4, 0.5, 0.34], [-0.6, 0.1, -0.9, 0.28], [2.1, 1.2, 0.4, 0.22]].forEach(function (o, i) {
      var orb = new T.Mesh(new T.SphereGeometry(o[3], 32, 24), new T.MeshStandardMaterial({ color: i % 2 ? ctx.colorA : ctx.colorB, roughness: 0.2, metalness: 0.1, transparent: true, opacity: 0.86, emissive: i % 2 ? ctx.colorA : ctx.colorB, emissiveIntensity: 0.22 }));
      orb.position.set(o[0], o[1], o[2]);
      root.add(orb);
      orbs.push(orb);
    });
    ctx.scene.add(new T.AmbientLight(0xffffff, 0.82));
    var sun = new T.DirectionalLight(0xffffff, 1.1); sun.position.set(3, 5, 4); ctx.scene.add(sun);
    var soft = new T.PointLight(ctx.colorB, 16, 20); soft.position.set(-3, 2, 2); ctx.scene.add(soft);
    var base = geo.attributes.position.array.slice();
    var dist = ctx.fit(ctx.camera, 4.6, 1.06);
    ctx.camera.position.set(0, 1.4, dist * 0.8);
    ctx.camera.lookAt(0, 0.2, 0);
    ctx.onResize = function () {
      dist = ctx.fit(ctx.camera, 4.6, 1.06);
      ctx.camera.position.set(0, 1.4, dist * 0.8);
      ctx.camera.lookAt(0, 0.2, 0);
    };
    var attr = geo.attributes.position;
    return {
      update: function (t, p) {
        for (var i = 0; i < attr.count; i++) {
          var x = base[i * 3], z = base[i * 3 + 2];
          var y = Math.sin(x * 0.8 + t * 0.55) * 0.16 + Math.cos(z * 0.9 - t * 0.4) * 0.14 + Math.sin((x + z) * 0.4 + t * 0.3) * 0.08;
          attr.setY(i, y);
        }
        attr.needsUpdate = true;
        geo.computeVertexNormals();
        orbs.forEach(function (orb, index) {
          orb.position.y += Math.sin(t * 0.8 + index * 1.7) * 0.0022;
          orb.rotation.y = t * 0.25;
        });
        root.rotation.y = Math.sin(t * 0.14) * 0.16 + p * 0.4;
        ctx.camera.position.z = dist * 0.8 * (1 - p * 0.06);
        ctx.camera.lookAt(0, 0.2, 0);
      }
    };
  };
})();

/* S2: product_rig_rgb — korpus, aylanuvchi ventilyatorlar, RGB presetlar,
 * radial alfa-pedestal. `conduit:config` (rgb) rangni darhol almashtiradi. */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.product_rig_rgb = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var presets = { ice: 0x53b6ff, molten: 0xff5a1f, emerald: 0x2ee59d };
    var rgbColor = new T.Color(presets.ice);
    var rgbMat = new T.MeshStandardMaterial({ color: rgbColor, emissive: rgbColor, emissiveIntensity: 1.5, roughness: 0.3 });
    var metal = new T.MeshStandardMaterial({ color: 0x23272e, roughness: 0.38, metalness: 0.85 });
    var silver = new T.MeshStandardMaterial({ color: 0xb9c2cf, roughness: 0.28, metalness: 0.92 });
    var glass = new T.MeshStandardMaterial({ color: 0x0d1118, roughness: 0.12, metalness: 0.4, transparent: true, opacity: 0.92 });

    var rig = new T.Group();
    root.add(rig);
    var chassis = new T.Mesh(new T.BoxGeometry(1.5, 1.9, 1.5), metal);
    chassis.position.y = 1.25;
    rig.add(chassis);
    var side = new T.Mesh(new T.BoxGeometry(0.06, 1.72, 1.36), glass);
    side.position.set(0.74, 1.25, 0);
    rig.add(side);
    var top = new T.Mesh(new T.BoxGeometry(1.36, 0.05, 1.3), silver);
    top.position.y = 2.21;
    rig.add(top);
    for (var i = 0; i < 3; i++) {
      var strip = new T.Mesh(new T.BoxGeometry(0.035, 1.6, 0.035), rgbMat);
      strip.position.set(0.77, 1.25, -0.48 + i * 0.48);
      rig.add(strip);
    }
    var fanMat = new T.MeshStandardMaterial({ color: 0x161a20, roughness: 0.5, metalness: 0.6 });
    var bladeMat = new T.MeshStandardMaterial({ color: 0x8fa3bb, roughness: 0.3, metalness: 0.85 });
    var fans = [];
    var fanPositions = [[-0.38, 0.55], [-0.38, 1.25], [-0.38, 1.95], [0.38, 0.92], [0.38, 1.62]];
    fanPositions.forEach(function (pos) {
      var fan = new T.Group();
      var frame = new T.Mesh(new T.TorusGeometry(0.27, 0.035, 10, 32), fanMat);
      fan.add(frame);
      var hub = new T.Mesh(new T.CylinderGeometry(0.06, 0.06, 0.05, 16), bladeMat);
      hub.rotation.x = Math.PI / 2;
      fan.add(hub);
      for (var b = 0; b < 7; b++) {
        var blade = new T.Mesh(new T.BoxGeometry(0.07, 0.22, 0.02), bladeMat);
        blade.position.set(Math.cos(b / 7 * Math.PI * 2) * 0.14, Math.sin(b / 7 * Math.PI * 2) * 0.14, 0);
        blade.rotation.z = b / 7 * Math.PI * 2;
        fan.add(blade);
      }
      fan.position.set(-0.78, pos[1], pos[0]);
      fan.rotation.y = Math.PI / 2;
      rig.add(fan);
      fans.push(fan);
    });
    var pedestal = new T.Mesh(
      new T.CylinderGeometry(1.45, 1.6, 0.14, 64, 1, true),
      new T.MeshBasicMaterial({ map: ctx.pedestalTexture('rgba(255,255,255,0.55)', 'rgba(120,150,190,0.25)'), transparent: true, depthWrite: false, side: T.DoubleSide })
    );
    pedestal.position.y = 0.05;
    rig.add(pedestal);

    var glow = new T.PointLight(rgbColor, 22, 14);
    glow.position.set(1.6, 1.6, 1.2);
    ctx.scene.add(glow);
    ctx.scene.add(new T.AmbientLight(0xffffff, 0.5));
    var key = new T.DirectionalLight(0xffffff, 1.6); key.position.set(3, 5, 4); ctx.scene.add(key);
    var rim = new T.DirectionalLight(ctx.colorB, 0.9); rim.position.set(-4, 2, -3); ctx.scene.add(rim);

    var radial = ctx.fit(ctx.camera, 2.35, 1.16);
    ctx.camera.position.set(radial * 0.42, 1.7 + radial * 0.18, radial * 0.78);
    ctx.camera.lookAt(0, 1.1, 0);
    var fanSpeed = 2.4;
    return {
      update: function (t, p) {
        rig.rotation.y = Math.sin(t * 0.35) * 0.35 + 0.35;
        rig.position.y = Math.sin(t * 1.1) * 0.035;
        fans.forEach(function (fan, i) { fan.rotation.z += fanSpeed * (i % 2 ? 0.14 : 0.12); });
        var pulse = 0.75 + 0.35 * Math.sin(t * 2.2);
        rgbMat.emissiveIntensity = 1.2 + pulse;
        glow.intensity = 16 + pulse * 8;
        var dist = radial * (1 - p * 0.07);
        ctx.camera.position.set(dist * 0.42, 1.7 + dist * 0.18, dist * 0.78);
        ctx.camera.lookAt(0, 1.1, 0);
      },
      onConfig: function (cfg) {
        var name = String((cfg && cfg.rgb) || 'ice');
        var hex = presets[name] || presets.ice;
        rgbMat.color.setHex(hex); rgbMat.emissive.setHex(hex); glow.color.setHex(hex);
        fanSpeed = name === 'molten' ? 5.2 : name === 'emerald' ? 3.4 : 2.2;
        ctx.canvas.dataset.rgb = name;
      }
    };
  };
})();

/* S5: shader_aurora — GLSL avrora pardasi + yorug'lik zarralari. */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.shader_aurora = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var mat = new T.ShaderMaterial({
      transparent: true, depthWrite: false, side: T.DoubleSide,
      uniforms: { uTime: { value: 0 }, uA: { value: ctx.colorA }, uB: { value: ctx.colorB } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: '#define PI 3.14159265\nuniform float uTime; uniform vec3 uA; uniform vec3 uB; varying vec2 vUv;\n' +
        'float band(float x, float freq, float speed, float off){ return sin(x*freq + uTime*speed + off) * 0.5 + 0.5; }\n' +
        'void main(){\n' +
        '  float x = vUv.x * 2.0 - 1.0; float y = vUv.y;\n' +
        '  float wave = band(vUv.x, 5.2, 0.35, 0.0) * 0.28 + band(vUv.x, 9.5, -0.22, 1.6) * 0.14 + 0.36;\n' +
        '  float curtain = smoothstep(0.0, 0.45, y) * (1.0 - smoothstep(0.55, 1.0, y));\n' +
        '  float ribbon = exp(-abs(y - wave) * 11.0) + 0.45 * exp(-abs(y - wave - 0.12) * 16.0);\n' +
        '  float edge = smoothstep(1.0, 0.55, abs(x));\n' +
        '  vec3 col = mix(uB, uA, band(vUv.x * 1.3, 3.4, 0.18, 2.0));\n' +
        '  float alpha = ribbon * curtain * edge * 0.9;\n' +
        '  gl_FragColor = vec4(col * (0.7 + 0.6 * ribbon), alpha);\n' +
        '}'
    });
    var plane = new T.Mesh(new T.PlaneGeometry(11, 5.2, 1, 1), mat);
    plane.position.y = 0.2;
    root.add(plane);
    // Yorug'lik zarralari.
    var count = 420;
    var positions = new Float32Array(count * 3);
    for (var i = 0; i < count; i++) {
      positions[i * 3] = (Math.sin(i * 12.9898) * 43758.5453 % 1) * 10 - 5;
      positions[i * 3 + 1] = ((i * 47) % 100) / 100 * 3.4 - 1.7;
      positions[i * 3 + 2] = ((i * 31) % 100) / 100 * 2.4 - 1.2;
    }
    var geo = new T.BufferGeometry();
    geo.setAttribute('position', new T.BufferAttribute(positions, 3));
    var dots = new T.Points(geo, new T.PointsMaterial({ color: ctx.accent, size: 0.06, transparent: true, opacity: 0.7, depthWrite: false }));
    root.add(dots);
    // Markaziy prizma.
    var prism = new T.Mesh(new T.IcosahedronGeometry(0.72, 1), new T.MeshStandardMaterial({ color: 0x101829, roughness: 0.2, metalness: 0.7, emissive: ctx.colorA, emissiveIntensity: 0.5, flatShading: true }));
    prism.position.y = 0.05;
    root.add(prism);
    var wire = new T.Mesh(prism.geometry, new T.MeshBasicMaterial({ color: ctx.accent2, wireframe: true, transparent: true, opacity: 0.4 }));
    wire.scale.setScalar(1.16); wire.position.copy(prism.position); root.add(wire);
    ctx.scene.add(new T.AmbientLight(0xffffff, 0.55));
    var light = new T.PointLight(ctx.colorA, 26, 20); light.position.set(2, 2, 3); ctx.scene.add(light);

    var dist = ctx.fit(ctx.camera, 3.3, 1.08);
    ctx.camera.position.set(0, 0.2, dist);
    ctx.camera.lookAt(0, 0, 0);
    return {
      update: function (t, p) {
        mat.uniforms.uTime.value = t;
        prism.rotation.y = t * 0.35; prism.rotation.x = t * 0.18;
        wire.rotation.y = -t * 0.2; wire.rotation.x = -t * 0.12;
        dots.rotation.y = t * 0.08;
        root.position.y = Math.sin(t * 0.6) * 0.06;
        ctx.camera.position.z = dist * (1 - p * 0.07);
      }
    };
  };
})();

/* S11: stage_spotlights_particles — sahna chiroqlari, nur konuslari, zarralar. */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.stage_spotlights_particles = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var floor = new T.Mesh(new T.CircleGeometry(4.6, 64), new T.MeshStandardMaterial({ color: 0x120c1e, roughness: 0.55, metalness: 0.45 }));
    floor.rotation.x = -Math.PI / 2; root.add(floor);
    var stageRing = new T.Mesh(new T.RingGeometry(1.4, 1.48, 64), new T.MeshBasicMaterial({ color: ctx.accent, transparent: true, opacity: 0.7, side: T.DoubleSide }));
    stageRing.rotation.x = -Math.PI / 2; stageRing.position.y = 0.02; root.add(stageRing);
    var beams = [];
    var beamColors = [ctx.accent, ctx.accent2, 0xffffff];
    for (var i = 0; i < 4; i++) {
      var beam = new T.Mesh(
        new T.ConeGeometry(1.25, 5.6, 28, 1, true),
        new T.MeshBasicMaterial({ color: beamColors[i % 3], transparent: true, opacity: 0.16, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide })
      );
      beam.position.set((i - 1.5) * 1.3, 3.4, -1.6);
      root.add(beam);
      beams.push(beam);
    }
    // Yorug'lik zarralari.
    var count = 520;
    var positions = new Float32Array(count * 3);
    for (var p = 0; p < count; p++) {
      positions[p * 3] = (Math.sin(p * 78.233) * 43758.5453 % 1) * 7 - 3.5;
      positions[p * 3 + 1] = ((p * 53) % 100) / 100 * 4.2;
      positions[p * 3 + 2] = (Math.sin(p * 12.9898) * 43758.5453 % 1) * 5 - 2.5;
    }
    var geo = new T.BufferGeometry();
    geo.setAttribute('position', new T.BufferAttribute(positions, 3));
    var dust = new T.Points(geo, new T.PointsMaterial({ color: ctx.accent, size: 0.055, transparent: true, opacity: 0.75, depthWrite: false, blending: T.AdditiveBlending }));
    root.add(dust);
    // Treklar / ekran bloklari.
    for (var s = 0; s < 3; s++) {
      var screen = new T.Mesh(new T.BoxGeometry(2.2, 0.9, 0.06), new T.MeshStandardMaterial({ color: 0x1c1330, emissive: ctx.colorA, emissiveIntensity: 0.35, roughness: 0.3, metalness: 0.5 }));
      screen.position.set((s - 1) * 2.4, 0.55, -2.6);
      root.add(screen);
    }
    ctx.scene.add(new T.AmbientLight(0xffffff, 0.4));
    var key = new T.SpotLight(ctx.accent, 70, 30, 0.6, 0.7, 1.3);
    key.position.set(0, 6, 2); key.target.position.set(0, 0, 0); ctx.scene.add(key); ctx.scene.add(key.target);
    var dist = ctx.fit(ctx.camera, 6.0, 1.05);
    ctx.camera.position.set(0, dist * 0.28, dist * 0.86);
    ctx.camera.lookAt(0, 1.3, 0);
    return {
      update: function (t, p) {
        beams.forEach(function (beam, index) {
          beam.rotation.z = Math.sin(t * (0.5 + index * 0.13) + index * 1.4) * 0.42;
          beam.rotation.x = Math.cos(t * (0.4 + index * 0.1)) * 0.2;
          beam.material.opacity = 0.12 + 0.08 * Math.abs(Math.sin(t * 1.4 + index));
        });
        dust.rotation.y = t * 0.05;
        dust.position.y = Math.sin(t * 0.4) * 0.18;
        stageRing.scale.setScalar(1 + 0.05 * Math.sin(t * 2.4));
        root.rotation.y = Math.sin(t * 0.1) * 0.15 + p * 0.5;
        ctx.camera.position.y = dist * (0.28 - p * 0.04);
        ctx.camera.lookAt(0, 1.3, 0);
      }
    };
  };
})();

/* S7: terrain_flyover — tepaliklar ustidan pastdan uchish. */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.terrain_flyover = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var size = 14, seg = 72;
    var geo = new T.PlaneGeometry(size, size, seg, seg);
    geo.rotateX(-Math.PI / 2);
    var pos = geo.attributes.position;
    for (var i = 0; i < pos.count; i++) {
      var x = pos.getX(i), z = pos.getZ(i);
      var h = Math.sin(x * 0.55) * Math.cos(z * 0.45) * 0.9 + Math.sin(x * 1.3 + z * 0.9) * 0.35 + Math.cos(z * 0.2) * 0.3;
      pos.setY(i, h);
    }
    geo.computeVertexNormals();
    var mat = new T.MeshStandardMaterial({ color: 0x24506b, roughness: 0.75, metalness: 0.25, flatShading: true, emissive: 0x07131f, emissiveIntensity: 0.6 });
    var terrain = new T.Mesh(geo, mat);
    root.add(terrain);
    var wire = new T.Mesh(geo, new T.MeshBasicMaterial({ color: ctx.accent, wireframe: true, transparent: true, opacity: 0.28 }));
    wire.position.y = 0.02;
    root.add(wire);
    // Yorug'lik nuqtalari / minoralar.
    for (var j = 0; j < 12; j++) {
      var bx = (j * 37 % 20 - 10) * 0.55, bz = (j * 53 % 20 - 10) * 0.55;
      var beam = new T.Mesh(new T.BoxGeometry(0.05, 1.6, 0.05), new T.MeshBasicMaterial({ color: j % 2 ? ctx.accent : ctx.accent2 }));
      beam.position.set(bx, 0.9, bz);
      root.add(beam);
    }
    ctx.scene.add(new T.AmbientLight(0xffffff, 0.55));
    var sun = new T.DirectionalLight(0xffe8c8, 1.8); sun.position.set(4, 8, 2); ctx.scene.add(sun);
    var fill = new T.PointLight(ctx.colorB, 30, 40); fill.position.set(-4, 4, -4); ctx.scene.add(fill);
    var dist = ctx.fit(ctx.camera, 6.4, 1.04);
    ctx.camera.position.set(dist * 0.32, 2.4, dist * 0.72);
    ctx.camera.lookAt(0, 0.3, 0);
    return {
      update: function (t, p) {
        terrain.position.z = ((t * 1.4) % 4) - 2;
        wire.position.z = terrain.position.z;
        root.rotation.y = Math.sin(t * 0.12) * 0.16 + p * 0.5;
        ctx.camera.position.x = dist * 0.32 + Math.sin(t * 0.35) * 0.5;
        ctx.camera.position.y = 2.4 + Math.sin(t * 0.5) * 0.16 - p * 0.5;
        ctx.camera.lookAt(0, 0.3 - p * 0.4, 0);
      }
    };
  };
})();

/* S3: turntable_studio — studio yorug'lik, jonli rang/material almashtirish,
 * .glb yuklash ko'prigi. `conduit:config` paint/wheel ni darhol qo'llaydi. */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.turntable_studio = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var paint = new T.MeshStandardMaterial({ color: 0x111318, roughness: 0.2, metalness: 0.78 });
    var glass = new T.MeshStandardMaterial({ color: 0x0c1220, roughness: 0.08, metalness: 0.65 });
    var rubber = new T.MeshStandardMaterial({ color: 0x0d0e11, roughness: 0.9, metalness: 0.05 });
    var chrome = new T.MeshStandardMaterial({ color: 0xd7dde6, roughness: 0.18, metalness: 0.95 });
    var turntable = new T.Group();
    root.add(turntable);
    var plate = new T.Mesh(new T.CylinderGeometry(2.2, 2.3, 0.14, 64), new T.MeshStandardMaterial({ color: 0x1c2028, roughness: 0.35, metalness: 0.7 }));
    plate.position.y = 0.02;
    root.add(plate);
    var glowDisc = new T.Mesh(
      new T.CircleGeometry(2.18, 64),
      new T.MeshBasicMaterial({ map: ctx.pedestalTexture('rgba(255,255,255,0.45)', 'rgba(140,160,190,0.18)'), transparent: true, depthWrite: false })
    );
    glowDisc.rotation.x = -Math.PI / 2; glowDisc.position.y = 0.1; root.add(glowDisc);

    var car = new T.Group();
    turntable.add(car);
    var body = new T.Mesh(new T.SphereGeometry(1, 40, 24), paint);
    body.scale.set(1.85, 0.42, 0.86);
    body.position.y = 0.62;
    car.add(body);
    var cabin = new T.Mesh(new T.SphereGeometry(1, 32, 20), glass);
    cabin.scale.set(0.95, 0.34, 0.72);
    cabin.position.set(-0.12, 0.96, 0);
    car.add(cabin);
    var nose = new T.Mesh(new T.BoxGeometry(0.9, 0.16, 1.3), paint);
    nose.position.set(0.95, 0.48, 0);
    car.add(nose);
    var wheels = [];
    [[1.15, 0.62], [1.15, -0.62], [-1.15, 0.62], [-1.15, -0.62]].forEach(function (pos) {
      var wheel = new T.Mesh(new T.CylinderGeometry(0.36, 0.36, 0.24, 28), rubber);
      wheel.rotation.x = Math.PI / 2;
      wheel.position.set(pos[0], 0.38, pos[1]);
      car.add(wheel);
      var rim = new T.Mesh(new T.CylinderGeometry(0.2, 0.2, 0.26, 20), chrome);
      rim.rotation.x = Math.PI / 2;
      wheel.add(rim);
      wheels.push(wheel);
    });
    // GLB bo'lsa — protsedural avtomobil yashiriladi.
    ctx.loadModel(car, ctx.canvas, function () { car.visible = true; ctx.canvas.dataset.modelUsed = '1'; });

    ctx.scene.add(new T.AmbientLight(0xffffff, 0.45));
    var key = new T.SpotLight(0xfff4e6, 80, 30, 0.55, 0.6, 1.4);
    key.position.set(4, 7, 4); key.target.position.set(0, 0.6, 0);
    ctx.scene.add(key); ctx.scene.add(key.target);
    var rim = new T.SpotLight(ctx.accent2, 60, 30, 0.6, 0.6, 1.4);
    rim.position.set(-5, 5, -4); rim.target.position.set(0, 0.6, 0);
    ctx.scene.add(rim); ctx.scene.add(rim.target);
    var fill = new T.DirectionalLight(ctx.accent, 0.7);
    fill.position.set(0, 2, 6); ctx.scene.add(fill);

    var dist = ctx.fit(ctx.camera, 2.65, 1.12);
    ctx.camera.position.set(dist * 0.45, 1.5 + dist * 0.22, dist * 0.82);
    ctx.camera.lookAt(0, 0.7, 0);
    return {
      update: function (t, p) {
        turntable.rotation.y = t * 0.42 + p * 1.2;
        wheels.forEach(function (wheel) { wheel.rotation.y = t * 0.4; });
        ctx.camera.position.x = dist * 0.45 * Math.cos(Math.sin(t * 0.2) * 0.12);
        ctx.camera.lookAt(0, 0.7, 0);
      },
      onConfig: function (cfg) {
        if (cfg && cfg.paint) {
          try { paint.color.set(String(cfg.paint)); } catch (err) { /* noto'g'ri rang */ }
          ctx.canvas.dataset.paint = String(cfg.paint);
        }
        if (cfg && cfg.wheel) {
          var scale = cfg.wheel === '21' ? 1.16 : cfg.wheel === '20' ? 1.08 : 1.0;
          wheels.forEach(function (wheel) { wheel.scale.setScalar(scale); });
          ctx.canvas.dataset.wheel = String(cfg.wheel);
        }
      }
    };
  };
  window.__CONDUIT_SCENES.turntable_material_swap = function (ctx) {
    // Moda/mato uchun: torus-knot "matoni" + studio chiroqlari.
    var T = ctx.THREE;
    var scene = window.__CONDUIT_SCENES.turntable_studio(ctx);
    var cloth = new T.MeshStandardMaterial({ color: 0x9a8468, roughness: 0.85, metalness: 0.04 });
    var knot = new T.Mesh(new T.TorusKnotGeometry(0.95, 0.3, 160, 28), cloth);
    knot.position.y = 1.45;
    knot.rotation.x = 0.4;
    ctx.root.add(knot);
    var orig = scene.update;
    return {
      update: function (t, p, dt) { orig(t, p, dt); knot.rotation.y = t * 0.5; },
      onConfig: function (cfg) {
        if (cfg && cfg.color) { try { cloth.color.set(String(cfg.color)); } catch (err) { /* */ } }
        if (scene.onConfig) scene.onConfig(cfg);
      }
    };
  };
})();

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
