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
