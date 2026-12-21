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
