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
