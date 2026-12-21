/* S8: neural_lattice — tugunlar va sinaps chiziqlari (neyro-tarmoq). */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.neural_lattice = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var nodes = [];
    var seed = 29;
    function rnd() { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; }
    for (var i = 0; i < 70; i++) {
      var theta = rnd() * Math.PI * 2, phi = Math.acos(2 * rnd() - 1), r = 1.0 + rnd() * 1.3;
      nodes.push(new T.Vector3(r * Math.sin(phi) * Math.cos(theta), r * Math.cos(phi) * 0.85, r * Math.sin(phi) * Math.sin(theta)));
    }
    var pos = [], col = [];
    var cA = ctx.colorA, cB = ctx.colorB, c = new T.Color();
    for (var a = 0; a < nodes.length; a++) {
      for (var b = a + 1; b < nodes.length; b++) {
        if (nodes[a].distanceTo(nodes[b]) > 1.15) continue;
        pos.push(nodes[a].x, nodes[a].y, nodes[a].z, nodes[b].x, nodes[b].y, nodes[b].z);
        c.copy(cA).lerp(cB, (a % 7) / 7);
        col.push(c.r, c.g, c.b, c.r, c.g, c.b);
      }
    }
    var lineGeo = new T.BufferGeometry();
    lineGeo.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
    lineGeo.setAttribute('color', new T.Float32BufferAttribute(col, 3));
    var lines = new T.LineSegments(lineGeo, new T.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.55, blending: T.AdditiveBlending }));
    root.add(lines);
    var nodeGeo = new T.BufferGeometry();
    var np = [];
    nodes.forEach(function (n) { np.push(n.x, n.y, n.z); });
    nodeGeo.setAttribute('position', new T.Float32BufferAttribute(np, 3));
    var nodeSprite = document.createElement('canvas'); nodeSprite.width = 48; nodeSprite.height = 48;
    var nx = nodeSprite.getContext('2d');
    var ng = nx.createRadialGradient(24, 24, 1, 24, 24, 24);
    ng.addColorStop(0, 'rgba(255,255,255,1)'); ng.addColorStop(0.4, 'rgba(255,255,255,0.7)'); ng.addColorStop(1, 'rgba(255,255,255,0)');
    nx.fillStyle = ng; nx.beginPath(); nx.arc(24, 24, 24, 0, Math.PI * 2); nx.fill();
    var nodeTex = new T.CanvasTexture(nodeSprite);
    var points = new T.Points(nodeGeo, new T.PointsMaterial({ color: ctx.accent2, size: 0.16, map: nodeTex, transparent: true, opacity: 0.95, depthWrite: false }));
    root.add(points);
    var orbit = new T.Mesh(new T.TorusGeometry(2.4, 0.012, 8, 160), new T.MeshBasicMaterial({ color: ctx.accent, transparent: true, opacity: 0.45 }));
    orbit.rotation.x = 1.15; root.add(orbit);
    var dist = ctx.fit(ctx.camera, 2.55, 1.12);
    ctx.camera.position.set(0, 0.25, dist);
    ctx.camera.lookAt(0, 0, 0);
    ctx.onResize = function () { dist = ctx.fit(ctx.camera, 2.55, 1.12); ctx.camera.position.set(0, 0.25, dist); };
    return {
      update: function (t, p) {
        root.rotation.y = t * 0.16;
        root.rotation.x = Math.sin(t * 0.22) * 0.12;
        orbit.rotation.z = t * 0.32;
        var mat = points.material;
        mat.opacity = 0.75 + 0.22 * Math.sin(t * 2.4);
        mat.size = 0.15 + 0.03 * Math.sin(t * 1.8);
        lines.material.opacity = 0.42 + 0.18 * Math.sin(t * 1.2);
        ctx.camera.position.z = dist * (1 - p * 0.07);
      }
    };
  };
})();
