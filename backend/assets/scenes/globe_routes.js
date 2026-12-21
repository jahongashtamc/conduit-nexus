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
