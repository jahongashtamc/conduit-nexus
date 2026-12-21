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
