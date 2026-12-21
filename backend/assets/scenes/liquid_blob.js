/* S6: liquid_blob — vertex displacement GLSL suyuq shakl + fresnel qatlam. */
(function () {
  window.__CONDUIT_SCENES = window.__CONDUIT_SCENES || {};
  window.__CONDUIT_SCENES.liquid_blob = function (ctx) {
    var T = ctx.THREE, root = ctx.root;
    var uniforms = { uTime: { value: 0 }, uA: { value: ctx.colorA }, uB: { value: ctx.colorB } };
    var mat = new T.ShaderMaterial({
      uniforms: uniforms, transparent: true,
      vertexShader: 'uniform float uTime; varying vec3 vNormal; varying vec3 vView; varying float vWave;\n' +
        'void main(){\n' +
        '  vec3 p = position;\n' +
        '  float w = sin(p.x * 2.4 + uTime * 1.1) * cos(p.y * 2.1 - uTime * 0.9) * sin(p.z * 2.7 + uTime * 0.7);\n' +
        '  float w2 = sin(p.y * 5.2 + uTime * 1.7) * 0.35;\n' +
        '  vWave = w + w2;\n' +
        '  p += normal * (w * 0.24 + w2 * 0.12);\n' +
        '  vNormal = normalize(normalMatrix * normal);\n' +
        '  vec4 mv = modelViewMatrix * vec4(p, 1.0);\n' +
        '  vView = normalize(-mv.xyz);\n' +
        '  gl_Position = projectionMatrix * mv;\n' +
        '}',
      fragmentShader: 'uniform vec3 uA; uniform vec3 uB; varying vec3 vNormal; varying vec3 vView; varying float vWave;\n' +
        'void main(){\n' +
        '  float fresnel = pow(1.0 - abs(dot(normalize(vNormal), normalize(vView))), 2.2);\n' +
        '  vec3 col = mix(uA, uB, clamp(vWave * 0.5 + 0.5, 0.0, 1.0));\n' +
        '  col += vec3(1.0) * fresnel * 0.35;\n' +
        '  gl_FragColor = vec4(col, 0.86 + fresnel * 0.14);\n' +
        '}'
    });
    var blob = new T.Mesh(new T.IcosahedronGeometry(1.5, 5), mat);
    root.add(blob);
    var shellMat = new T.MeshBasicMaterial({ color: ctx.accent, wireframe: true, transparent: true, opacity: 0.22 });
    var shell = new T.Mesh(new T.IcosahedronGeometry(1.72, 2), shellMat);
    root.add(shell);
    var halo = new T.Mesh(new T.RingGeometry(1.95, 2.0, 96), new T.MeshBasicMaterial({ color: ctx.accent2, transparent: true, opacity: 0.4, side: T.DoubleSide }));
    halo.rotation.x = 1.05;
    root.add(halo);
    ctx.scene.add(new T.AmbientLight(0xffffff, 0.6));
    var rimLight = new T.PointLight(ctx.colorA, 30, 30); rimLight.position.set(3, 2, 4); ctx.scene.add(rimLight);

    var dist = ctx.fit(ctx.camera, 2.25, 1.14);
    ctx.camera.position.set(0, 0, dist);
    ctx.camera.lookAt(0, 0, 0);
    ctx.onResize = function () {
      dist = ctx.fit(ctx.camera, 2.25, 1.14);
      ctx.camera.position.set(0, 0, dist);
      ctx.camera.lookAt(0, 0, 0);
    };
    return {
      update: function (t, p) {
        uniforms.uTime.value = t;
        blob.rotation.y = t * 0.32; blob.rotation.z = Math.sin(t * 0.25) * 0.3;
        shell.rotation.y = -t * 0.18; shell.rotation.x = t * 0.12;
        halo.rotation.z = t * 0.4;
        ctx.camera.position.z = dist * (1 - p * 0.08);
      }
    };
  };
})();
