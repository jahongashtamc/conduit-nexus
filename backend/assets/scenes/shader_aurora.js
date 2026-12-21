/* S5: shader_aurora — GLSL avrora pardasi + yorug'lik zarralari. */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.shader_aurora = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var mat = new T.ShaderMaterial({
      transparent: true, depthWrite: false, side: T.DoubleSide,
      uniforms: { uTime: { value: 0 }, uA: { value: ctx.colorA }, uB: { value: ctx.colorB } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: '#define PI 3.14159265\nuniform float uTime; uniform vec3 uA; uniform vec3 uB; varying vec2 vUv;\n' +
        'float band(float x, float freq, float speed, float off){ return sin(x*freq + uTime*speed + off) * 0.5 + 0.5; }\n' +
        'void main(){\n' +
        '  float x = vUv.x * 2.0 - 1.0; float y = vUv.y;\n' +
        '  float wave = band(vUv.x, 5.2, 0.35, 0.0) * 0.28 + band(vUv.x, 9.5, -0.22, 1.6) * 0.14 + 0.36;\n' +
        '  float curtain = smoothstep(0.0, 0.45, y) * (1.0 - smoothstep(0.55, 1.0, y));\n' +
        '  float ribbon = exp(-abs(y - wave) * 11.0) + 0.45 * exp(-abs(y - wave - 0.12) * 16.0);\n' +
        '  float edge = smoothstep(1.0, 0.55, abs(x));\n' +
        '  vec3 col = mix(uB, uA, band(vUv.x * 1.3, 3.4, 0.18, 2.0));\n' +
        '  float alpha = ribbon * curtain * edge * 0.9;\n' +
        '  gl_FragColor = vec4(col * (0.7 + 0.6 * ribbon), alpha);\n' +
        '}'
    });
    var plane = new T.Mesh(new T.PlaneGeometry(11, 5.2, 1, 1), mat);
    plane.position.y = 0.2;
    root.add(plane);
    // Yorug'lik zarralari.
    var count = 420;
    var positions = new Float32Array(count * 3);
    for (var i = 0; i < count; i++) {
      positions[i * 3] = (Math.sin(i * 12.9898) * 43758.5453 % 1) * 10 - 5;
      positions[i * 3 + 1] = ((i * 47) % 100) / 100 * 3.4 - 1.7;
      positions[i * 3 + 2] = ((i * 31) % 100) / 100 * 2.4 - 1.2;
    }
    var geo = new T.BufferGeometry();
    geo.setAttribute('position', new T.BufferAttribute(positions, 3));
    var dots = new T.Points(geo, new T.PointsMaterial({ color: ctx.accent, size: 0.06, transparent: true, opacity: 0.7, depthWrite: false }));
    root.add(dots);
    // Markaziy prizma.
    var prism = new T.Mesh(new T.IcosahedronGeometry(0.72, 1), new T.MeshStandardMaterial({ color: 0x101829, roughness: 0.2, metalness: 0.7, emissive: ctx.colorA, emissiveIntensity: 0.5, flatShading: true }));
    prism.position.y = 0.05;
    root.add(prism);
    var wire = new T.Mesh(prism.geometry, new T.MeshBasicMaterial({ color: ctx.accent2, wireframe: true, transparent: true, opacity: 0.4 }));
    wire.scale.setScalar(1.16); wire.position.copy(prism.position); root.add(wire);
    ctx.scene.add(new T.AmbientLight(0xffffff, 0.55));
    var light = new T.PointLight(ctx.colorA, 26, 20); light.position.set(2, 2, 3); ctx.scene.add(light);

    var dist = ctx.fit(ctx.camera, 3.3, 1.08);
    ctx.camera.position.set(0, 0.2, dist);
    ctx.camera.lookAt(0, 0, 0);
    return {
      update: function (t, p) {
        mat.uniforms.uTime.value = t;
        prism.rotation.y = t * 0.35; prism.rotation.x = t * 0.18;
        wire.rotation.y = -t * 0.2; wire.rotation.x = -t * 0.12;
        dots.rotation.y = t * 0.08;
        root.position.y = Math.sin(t * 0.6) * 0.06;
        ctx.camera.position.z = dist * (1 - p * 0.07);
      }
    };
  };
})();
