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
