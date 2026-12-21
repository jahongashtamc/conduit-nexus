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
