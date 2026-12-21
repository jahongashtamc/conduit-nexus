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
