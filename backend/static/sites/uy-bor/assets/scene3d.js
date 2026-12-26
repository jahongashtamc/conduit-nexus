/* Conduit 3D dunyo - raw WebGL, tashqi kutubxona yo'q.
   Canvas: <canvas class="scene3d scene3d--world" data-scene="world"> —
   butun ekranni qoplaydi (fixed), kontent uning ustida turadi.
   61-bo'lim: ko'p obyektli chuqurlik (asosiy ko'pburchak, sun'iy yo'ldoshlar,
   bo'laklar, orbit halqa, yulduzlar) va scroll-kamera yo'li.
   WebGL bo'lmasa: canvas yashiriladi, .scene-fallback ko'rsatiladi.
   prefers-reduced-motion: bitta statik kadr, aylanish yo'q. */
(function () {
  'use strict';

  function hexToRgb(value) {
    var text = (value || '').trim().replace('#', '');
    if (text.length === 3) {
      text = text[0] + text[0] + text[1] + text[1] + text[2] + text[2];
    }
    if (text.length !== 6) { return [0.4, 0.7, 1.0]; }
    return [
      parseInt(text.slice(0, 2), 16) / 255,
      parseInt(text.slice(2, 4), 16) / 255,
      parseInt(text.slice(4, 6), 16) / 255
    ];
  }

  function mat4Identity() {
    return new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]);
  }

  function mat4Multiply(a, b) {
    var out = new Float32Array(16);
    for (var i = 0; i < 4; i++) {
      for (var j = 0; j < 4; j++) {
        out[i * 4 + j] =
          a[i * 4] * b[j] + a[i * 4 + 1] * b[4 + j] +
          a[i * 4 + 2] * b[8 + j] + a[i * 4 + 3] * b[12 + j];
      }
    }
    return out;
  }

  function mat4Perspective(fov, aspect, near, far) {
    var f = 1 / Math.tan(fov / 2);
    var nf = 1 / (near - far);
    return new Float32Array([
      f / aspect, 0, 0, 0,
      0, f, 0, 0,
      0, 0, (far + near) * nf, -1,
      0, 0, 2 * far * near * nf, 0
    ]);
  }

  function mat4Rotation(rx, ry) {
    var cx = Math.cos(rx), sx = Math.sin(rx);
    var cy = Math.cos(ry), sy = Math.sin(ry);
    // X keyin Y: R = Ry * Rx
    return new Float32Array([
      cy, sy * sx, sy * cx, 0,
      0, cx, -sx, 0,
      -sy, cy * sx, cy * cx, 0,
      0, 0, 0, 1
    ]);
  }

  function mat4Translation(x, y, z) {
    var m = mat4Identity();
    m[12] = x; m[13] = y; m[14] = z;
    return m;
  }

  function mat4Scale(size) {
    var m = mat4Identity();
    m[0] = size; m[5] = size; m[10] = size;
    return m;
  }

  // Ikosaedr: 12 uchi, 20 yuzi (flat shading uchun har yuz alohida uchburchak).
  function buildIcosahedron() {
    var t = (1 + Math.sqrt(5)) / 2;
    var v = [
      [-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0],
      [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t],
      [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]
    ];
    var f = [
      [0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11],
      [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
      [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9],
      [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]
    ];
    var positions = new Float32Array(f.length * 9);
    var normals = new Float32Array(f.length * 9);
    var offset = 0;
    for (var i = 0; i < f.length; i++) {
      var a = v[f[i][0]], b = v[f[i][1]], c = v[f[i][2]];
      var ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
      var ac = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
      var n = [
        ab[1] * ac[2] - ab[2] * ac[1],
        ab[2] * ac[0] - ab[0] * ac[2],
        ab[0] * ac[1] - ab[1] * ac[0]
      ];
      var len = Math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) || 1;
      n = [n[0] / len, n[1] / len, n[2] / len];
      var tri = [a, b, c];
      for (var k = 0; k < 3; k++) {
        positions[offset] = tri[k][0];
        positions[offset + 1] = tri[k][1];
        positions[offset + 2] = tri[k][2];
        normals[offset] = n[0];
        normals[offset + 1] = n[1];
        normals[offset + 2] = n[2];
        offset += 3;
      }
    }
    return { positions: positions, normals: normals, count: f.length * 3 };
  }

  // Orbital halqa: hero atrofida sekin aylanadigan yupqa chiziq (60-bo'lim).
  function buildRing(segments, radius) {
    var positions = new Float32Array((segments + 1) * 3);
    var normals = new Float32Array((segments + 1) * 3);
    for (var i = 0; i <= segments; i++) {
      var angle = (i / segments) * Math.PI * 2;
      positions[i * 3] = Math.cos(angle) * radius;
      positions[i * 3 + 1] = Math.sin(angle * 3) * 0.14;
      positions[i * 3 + 2] = Math.sin(angle) * radius;
      normals[i * 3] = Math.cos(angle);
      normals[i * 3 + 1] = 0.3;
      normals[i * 3 + 2] = Math.sin(angle);
    }
    return { positions: positions, normals: normals, count: segments + 1 };
  }

  // Yulduz maydoni: chuqurlik hissi uchun nuqtalar (gl.POINTS).
  function buildStars(count) {
    var positions = new Float32Array(count * 3);
    var sizes = new Float32Array(count);
    for (var i = 0; i < count; i++) {
      var angle = i * 2.399963;
      var radius = 4.4 + ((i * 37) % 100) / 100 * 4.6;
      positions[i * 3] = Math.cos(angle) * radius;
      positions[i * 3 + 1] = Math.sin(i * 1.7) * 3.1;
      positions[i * 3 + 2] = Math.sin(angle) * radius - 1.6;
      sizes[i] = 1.4 + ((i * 53) % 100) / 100 * 3.1;
    }
    return { positions: positions, sizes: sizes, count: count };
  }

  var VERTEX_SHADER = [
    'attribute vec3 aPos;',
    'attribute vec3 aNormal;',
    'uniform mat4 uProj;',
    'uniform mat4 uView;',
    'uniform mat4 uModel;',
    'varying vec3 vNormal;',
    'varying vec3 vViewPos;',
    'void main() {',
    '  vec4 world = uModel * vec4(aPos, 1.0);',
    '  vNormal = mat3(uModel) * aNormal;',
    '  vViewPos = (uView * world).xyz;',
    '  gl_Position = uProj * uView * world;',
    '}'
  ].join('\n');

  var FRAGMENT_SHADER = [
    'precision mediump float;',
    'uniform vec3 uColorA;',
    'uniform vec3 uColorB;',
    'uniform float uPulse;',
    'varying vec3 vNormal;',
    'varying vec3 vViewPos;',
    'void main() {',
    '  vec3 n = normalize(vNormal);',
    '  vec3 lightDir = normalize(vec3(0.45, 0.8, 0.55));',
    '  float diff = max(dot(n, lightDir), 0.0);',
    '  float rim = pow(1.0 - abs(n.z), 2.0);',
    '  vec3 color = mix(uColorA, uColorB, n.y * 0.5 + 0.5);',
    '  color = color * (0.32 + 0.68 * diff) + uColorB * rim * 0.55;',
    '  float alpha = 0.72 + 0.24 * diff + uPulse * 0.04;',
    '  gl_FragColor = vec4(color, alpha);',
    '}'
  ].join('\n');

  var STAR_VERTEX = [
    'attribute vec3 aPos;',
    'attribute float aSize;',
    'uniform mat4 uProj;',
    'uniform mat4 uView;',
    'uniform float uTime;',
    'uniform float uDpr;',
    'varying float vFade;',
    'void main() {',
    '  vec3 p = aPos;',
    '  p.y += sin(uTime * 0.6 + aPos.x * 0.9) * 0.15;',
    '  gl_Position = uProj * uView * vec4(p, 1.0);',
    '  gl_PointSize = aSize * uDpr;',
    '  vFade = clamp(0.35 + 0.65 * sin(uTime * 1.3 + aPos.z * 1.7), 0.15, 1.0);',
    '}'
  ].join('\n');

  var STAR_FRAGMENT = [
    'precision mediump float;',
    'uniform vec3 uColor;',
    'varying float vFade;',
    'void main() {',
    '  vec2 d = gl_PointCoord - vec2(0.5);',
    '  float r = length(d);',
    '  if (r > 0.5) { discard; }',
    '  float glow = smoothstep(0.5, 0.0, r);',
    '  gl_FragColor = vec4(uColor, glow * 0.55 * vFade);',
    '}'
  ].join('\n');

  function compile(gl, type, source) {
    var shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      gl.deleteShader(shader);
      return null;
    }
    return shader;
  }

  function createScene(canvas) {
    var gl = canvas.getContext('webgl', { alpha: true, antialias: true, premultipliedAlpha: true });
    if (!gl) { return null; }

    var vs = compile(gl, gl.VERTEX_SHADER, VERTEX_SHADER);
    var fs = compile(gl, gl.FRAGMENT_SHADER, FRAGMENT_SHADER);
    if (!vs || !fs) { return null; }
    var program = gl.createProgram();
    gl.attachShader(program, vs);
    gl.attachShader(program, fs);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) { return null; }
    gl.useProgram(program);

    var mesh = buildIcosahedron();
    var posBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, posBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, mesh.positions, gl.STATIC_DRAW);
    var posLoc = gl.getAttribLocation(program, 'aPos');
    gl.enableVertexAttribArray(posLoc);
    gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);

    var normBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, normBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, mesh.normals, gl.STATIC_DRAW);
    var normLoc = gl.getAttribLocation(program, 'aNormal');
    gl.enableVertexAttribArray(normLoc);
    gl.vertexAttribPointer(normLoc, 3, gl.FLOAT, false, 0, 0);

    // 60-bo'lim: qo'shimcha qatlamlar — orbital halqa va yulduz maydoni.
    var ring = buildRing(120, 2.15);
    var ringPosBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, ringPosBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, ring.positions, gl.STATIC_DRAW);
    var ringNormBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, ringNormBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, ring.normals, gl.STATIC_DRAW);

    var stars = buildStars(110);
    var starProgram = null;
    var starUniforms = null;
    var starPosBuffer = null;
    var starSizeBuffer = null;
    var starVS = compile(gl, gl.VERTEX_SHADER, STAR_VERTEX);
    var starFS = compile(gl, gl.FRAGMENT_SHADER, STAR_FRAGMENT);
    if (starVS && starFS) {
      starProgram = gl.createProgram();
      gl.attachShader(starProgram, starVS);
      gl.attachShader(starProgram, starFS);
      gl.linkProgram(starProgram);
      if (gl.getProgramParameter(starProgram, gl.LINK_STATUS)) {
        starPosBuffer = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, starPosBuffer);
        gl.bufferData(gl.ARRAY_BUFFER, stars.positions, gl.STATIC_DRAW);
        starSizeBuffer = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, starSizeBuffer);
        gl.bufferData(gl.ARRAY_BUFFER, stars.sizes, gl.STATIC_DRAW);
        starUniforms = {
          proj: gl.getUniformLocation(starProgram, 'uProj'),
          view: gl.getUniformLocation(starProgram, 'uView'),
          time: gl.getUniformLocation(starProgram, 'uTime'),
          dpr: gl.getUniformLocation(starProgram, 'uDpr'),
          color: gl.getUniformLocation(starProgram, 'uColor')
        };
      } else {
        starProgram = null;
      }
    }

    var styles = getComputedStyle(document.documentElement);
    var colorA = hexToRgb(styles.getPropertyValue('--accent'));
    var colorB = hexToRgb(styles.getPropertyValue('--accent-2'));

    var uniforms = {
      proj: gl.getUniformLocation(program, 'uProj'),
      view: gl.getUniformLocation(program, 'uView'),
      model: gl.getUniformLocation(program, 'uModel'),
      colorA: gl.getUniformLocation(program, 'uColorA'),
      colorB: gl.getUniformLocation(program, 'uColorB'),
      pulse: gl.getUniformLocation(program, 'uPulse')
    };
    gl.uniform3fv(uniforms.colorA, new Float32Array(colorA));
    gl.uniform3fv(uniforms.colorB, new Float32Array(colorB));
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.enable(gl.DEPTH_TEST);

    // 61-bo'lim: dunyo rejimida chuqurlik obyektlari.
    var isWorld = canvas.dataset.scene === 'world';
    var satellites = [];
    var shards = [];
    if (isWorld) {
      for (var s = 0; s < 7; s++) {
        satellites.push({
          radius: 2.35 + (s % 3) * 0.62,
          speed: 0.13 + s * 0.028,
          phase: s * 0.92,
          size: 0.12 + (s % 4) * 0.036,
          yOff: Math.sin(s * 2.1) * 1.05
        });
      }
      for (var h = 0; h < 12; h++) {
        shards.push({
          x: Math.cos(h * 2.399) * (1.9 + (h % 5) * 0.5),
          y: Math.sin(h * 1.7) * 2.4,
          z: Math.sin(h * 2.399) * (1.9 + (h % 5) * 0.5),
          size: 0.045 + (h % 4) * 0.022,
          speed: 0.18 + (h % 6) * 0.05
        });
      }
    }

    var pointer = { x: 0, y: 0 };
    var scrollTurn = 0;
    var worldProgress = 0;
    var start = performance.now();
    var frames = 0;

    function updateProgress() {
      var doc = document.documentElement;
      var max = Math.max(1, (doc.scrollHeight || 0) - window.innerHeight);
      worldProgress = Math.min(1, Math.max(0, (window.scrollY || 0) / max));
      canvas.dataset.scrollProgress = worldProgress.toFixed(3);
    }

    function resize() {
      var dpr = Math.min(window.devicePixelRatio || 1, 2);
      var width = Math.max(1, Math.round(canvas.clientWidth * dpr));
      var height = Math.max(1, Math.round(canvas.clientHeight * dpr));
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width;
        canvas.height = height;
      }
      gl.viewport(0, 0, canvas.width, canvas.height);
    }

    function draw(time) {
      resize();
      var elapsed = (time - start) / 1000;
      if (isWorld) { updateProgress(); }
      var rx = -0.35 + pointer.y * 0.35 + Math.sin(elapsed * 0.4) * 0.12;
      var ry = elapsed * 0.5 + pointer.x * 0.6 + scrollTurn;
      var proj = mat4Perspective(Math.PI / 4, canvas.width / Math.max(1, canvas.height), 0.1, 100);
      // 60/61-bo'lim: scroll — kamera yo'li (dolly + ko'tarilish + burilish).
      var dolly = Math.min(0.95, (window.scrollY || 0) * 0.0011);
      var view = mat4Translation(0, 0, -4.2 + dolly);
      var model = mat4Multiply(mat4Rotation(rx, ry), mat4Identity());
      if (isWorld) {
        var camZ = -6.3 + worldProgress * 3.4;
        var camY = worldProgress * 1.25;
        view = mat4Translation(0, -camY, camZ);
        rx = -0.22 + pointer.y * 0.26 - worldProgress * 0.32;
        ry = elapsed * 0.24 + pointer.x * 0.5 + worldProgress * 1.6;
        // Siljishni to'g'ridan-to'g'ri matritsaga yozamiz: mat4Multiply ichida
        // ko'paytirish tartibi tufayli T*R*S zanjirida scale siljishga ham
        // ta'sir qilardi (obyekt markazi 2.75 o'rniga ~1.37 bo'lardi).
        model = mat4Multiply(mat4Rotation(rx, ry), mat4Scale(0.55));
        model[12] = 3.2;
        model[13] = 0.1 + Math.sin(elapsed * 0.5) * 0.12;
        model[14] = 0;
      }
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

      if (starProgram) {
        gl.useProgram(starProgram);
        gl.uniformMatrix4fv(starUniforms.proj, false, proj);
        gl.uniformMatrix4fv(starUniforms.view, false, view);
        gl.uniform1f(starUniforms.time, elapsed);
        gl.uniform1f(starUniforms.dpr, Math.min(window.devicePixelRatio || 1, 2));
        gl.uniform3f(starUniforms.color, colorB[0], colorB[1], colorB[2]);
        var starPosLoc = gl.getAttribLocation(starProgram, 'aPos');
        var starSizeLoc = gl.getAttribLocation(starProgram, 'aSize');
        gl.bindBuffer(gl.ARRAY_BUFFER, starPosBuffer);
        gl.enableVertexAttribArray(starPosLoc);
        gl.vertexAttribPointer(starPosLoc, 3, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, starSizeBuffer);
        gl.enableVertexAttribArray(starSizeLoc);
        gl.vertexAttribPointer(starSizeLoc, 1, gl.FLOAT, false, 0, 0);
        gl.disable(gl.DEPTH_TEST);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE);
        gl.drawArrays(gl.POINTS, 0, stars.count);
        gl.enable(gl.DEPTH_TEST);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
        gl.useProgram(program);
        // Asosiy programmaning atributlarini qayta bog'laymiz (nuqta programmasi
        // ularni o'zgartirib qo'ygan bo'lishi mumkin).
        gl.bindBuffer(gl.ARRAY_BUFFER, posBuffer);
        gl.enableVertexAttribArray(posLoc);
        gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, normBuffer);
        gl.enableVertexAttribArray(normLoc);
        gl.vertexAttribPointer(normLoc, 3, gl.FLOAT, false, 0, 0);
      }

      gl.uniformMatrix4fv(uniforms.proj, false, proj);
      gl.uniformMatrix4fv(uniforms.view, false, view);
      gl.uniformMatrix4fv(uniforms.model, false, model);
      gl.uniform1f(uniforms.pulse, 0.5 + Math.sin(elapsed * 1.4) * 0.5);
      gl.drawArrays(gl.TRIANGLES, 0, mesh.count);

      // 61-bo'lim: sun'iy yo'ldoshlar va bo'laklar — chuqurlik qatlamlari.
      if (isWorld) {
        for (var si = 0; si < satellites.length; si++) {
          var sat = satellites[si];
          var ang = elapsed * sat.speed + sat.phase + worldProgress * 1.4;
          // 61-bo'lim: sun'iy yo'ldoshlar asosiy obyekt atrofida o'ng tomonda
          // aylanadi (markaz matritsaga to'g'ridan-to'g'ri yoziladi).
          var satModel = mat4Multiply(
            mat4Rotation(elapsed * 0.8 + sat.phase, elapsed * 1.1 + sat.phase),
            mat4Scale(sat.size)
          );
          satModel[12] = 4.0 + Math.cos(ang) * (0.5 + sat.radius * 0.28);
          satModel[13] = sat.yOff + Math.sin(elapsed * 0.6 + sat.phase) * 0.22;
          satModel[14] = Math.sin(ang) * (0.5 + sat.radius * 0.28) - 0.4;
          gl.uniformMatrix4fv(uniforms.model, false, satModel);
          gl.uniform1f(uniforms.pulse, 0.35);
          gl.drawArrays(gl.TRIANGLES, 0, mesh.count);
        }
        for (var hi = 0; hi < shards.length; hi++) {
          var sh = shards[hi];
          var drift = elapsed * sh.speed + worldProgress * 1.2;
          var shModel = mat4Multiply(mat4Rotation(drift, drift * 0.7), mat4Scale(sh.size));
          shModel[12] = 3.75 + sh.x * 0.55;
          shModel[13] = sh.y + Math.sin(drift) * 0.3;
          shModel[14] = sh.z;
          gl.uniformMatrix4fv(uniforms.model, false, shModel);
          gl.drawArrays(gl.TRIANGLES, 0, mesh.count);
        }
        canvas.dataset.objects = String(satellites.length + shards.length);
      }

      // Orbital halqa: teskari yo'nalishda sekin aylanadi.
      var ringModel = mat4Multiply(mat4Rotation(1.35, -elapsed * 0.32), mat4Identity());
      gl.uniformMatrix4fv(uniforms.model, false, ringModel);
      gl.bindBuffer(gl.ARRAY_BUFFER, ringPosBuffer);
      gl.enableVertexAttribArray(posLoc);
      gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, ringNormBuffer);
      gl.enableVertexAttribArray(normLoc);
      gl.vertexAttribPointer(normLoc, 3, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.LINE_LOOP, 0, ring.count);

      frames++;
      canvas.dataset.frames = String(frames);
    }

    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduce) {
      draw(performance.now());
      return { resize: resize, reduce: true };
    }

    var running = false;
    var rafId = 0;
    function loop(time) {
      if (!running) { return; }
      draw(time);
      rafId = window.requestAnimationFrame(loop);
    }
    function play() {
      if (running) { return; }
      running = true;
      rafId = window.requestAnimationFrame(loop);
    }
    function pause() {
      running = false;
      window.cancelAnimationFrame(rafId);
    }

    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) { play(); } else { pause(); }
        });
      }, { threshold: 0.05 }).observe(canvas);
    } else {
      play();
    }
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) { pause(); } else { play(); }
    });

    window.addEventListener('pointermove', function (event) {
      var rect = canvas.getBoundingClientRect();
      pointer.x = ((event.clientX - rect.left) / Math.max(1, rect.width) - 0.5) * 2;
      pointer.y = ((event.clientY - rect.top) / Math.max(1, rect.height) - 0.5) * 2;
    }, { passive: true });

    window.addEventListener('scroll', function () {
      scrollTurn = (window.scrollY || 0) * 0.0016;
    }, { passive: true });

    return { resize: resize, play: play };
  }

  function markFallback(canvas) {
    canvas.setAttribute('hidden', '');
    canvas.classList.add('scene-off');
    var fallback = canvas.parentElement && canvas.parentElement.querySelector('.scene-fallback');
    if (fallback) { fallback.classList.add('scene-fallback-on'); }
  }

  function init() {
    var scenes = Array.prototype.slice.call(document.querySelectorAll('canvas.scene3d'));

    scenes.forEach(function (canvas) {
      // 77-bo'lim: three.js sahna allaqachon chizayotgan bo'lsa, raw WebGL
      // qatlamini umuman yaratmaymiz — aks holda ikki renderer ustma-ust tushadi.
      if (canvas.dataset.three === '1') { return; }
      var handle = null;
      try {
        handle = createScene(canvas);
      } catch (error) {
        handle = null;
      }
      if (!handle) {
        markFallback(canvas);
        return;
      }
      canvas.dataset.webgl = '1';
      window.addEventListener('resize', handle.resize, { passive: true });
    });
    initTilt();
    initReveal();
  }

  // 60-bo'lim: bo'limlar scroll'da paydo bo'ladi (faqat premium/3D sahifada).
  function initReveal() {
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { return; }
    // 64-bo'lim: `?static=1` — to'liq sahifa skrinshoti/chop etish uchun
    // barcha bo'limlar darhol ko'rinadi (scroll-reveal o'chadi).
    if (location.search.indexOf('static=1') !== -1) { return; }
    var targets = document.querySelectorAll('main > section');
    if (!targets.length) { return; }
    if (!('IntersectionObserver' in window)) {
      Array.prototype.forEach.call(targets, function (node) {
        node.classList.add('reveal', 'is-visible');
      });
      return;
    }
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) { return; }
        entry.target.classList.add('is-visible');
        observer.unobserve(entry.target);
      });
    }, { threshold: 0.14, rootMargin: '0px 0px -8% 0px' });
    Array.prototype.forEach.call(targets, function (node, index) {
      if (index === 0) { return; } // Hero darhol ko'rinadi.
      node.classList.add('reveal');
      observer.observe(node);
    });
    // 64-bo'lim: yashirish faqat JS kuzatuvchi tayyor bo'lgach yoqiladi —
    // aks holda JS xatosida/chop etishda sahifa bo'sh ko'rinardi.
    document.documentElement.dataset.revealReady = '1';
    document.documentElement.dataset.reveal = String(targets.length - 1);
  }

  // Kartalarda chuqurlik: sichqoncha ostida yengil 3D burilish.
  function initTilt() {
    if (window.matchMedia && !window.matchMedia('(hover: hover)').matches) { return; }
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { return; }
    var nodes = document.querySelectorAll('.card, .work, .plan');
    Array.prototype.forEach.call(nodes, function (node) {
      node.classList.add('tilt');
      node.addEventListener('pointermove', function (event) {
        var rect = node.getBoundingClientRect();
        var px = (event.clientX - rect.left) / Math.max(1, rect.width) - 0.5;
        var py = (event.clientY - rect.top) / Math.max(1, rect.height) - 0.5;
        node.style.setProperty('--tilt-x', (py * -7).toFixed(2) + 'deg');
        node.style.setProperty('--tilt-y', (px * 9).toFixed(2) + 'deg');
      }, { passive: true });
      node.addEventListener('pointerleave', function () {
        node.style.setProperty('--tilt-x', '0deg');
        node.style.setProperty('--tilt-y', '0deg');
      }, { passive: true });
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
