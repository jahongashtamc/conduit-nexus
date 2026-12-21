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
