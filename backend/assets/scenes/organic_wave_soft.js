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
