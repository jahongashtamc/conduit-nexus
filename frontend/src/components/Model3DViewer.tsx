'use client';

import React, { useEffect, useRef, useState } from 'react';
import { Play, Pause, RotateCcw, Box } from 'lucide-react';
import {
  parseGlb,
  computeWorldMatrices,
  computeSkinMatrices,
  skinPrimitive,
  sampleClip,
  mat4Perspective,
  mat4LookAt,
  mat4Multiply,
  mat4Identity,
  type GlbPrimitive,
  type NodePose,
  type ParsedGlb,
  type Vec3,
} from '@/lib/glb';

interface Model3DViewerProps {
  url: string;
  lang: 'uz' | 'en';
}

interface GpuPrimitive {
  posBuf: WebGLBuffer;
  normBuf: WebGLBuffer;
  idxBuf: WebGLBuffer;
  indexCount: number;
  indexType: number;
  color: Vec3;
  node: number;
  skin: number;
  source: GlbPrimitive;
  scratchPos: Float32Array;
  scratchNorm: Float32Array;
}

const VERTEX_SHADER = `
attribute vec3 aPos;
attribute vec3 aNormal;
uniform mat4 uModel;
uniform mat4 uViewProj;
uniform mat3 uNormalMat;
varying vec3 vNormal;
void main() {
  gl_Position = uViewProj * uModel * vec4(aPos, 1.0);
  vNormal = uNormalMat * aNormal;
}
`;

const FRAGMENT_SHADER = `
precision mediump float;
varying vec3 vNormal;
uniform vec3 uColor;
uniform vec3 uLightDir;
void main() {
  vec3 n = normalize(vNormal);
  if (!gl_FrontFacing) n = -n;
  float diff = max(dot(n, uLightDir), 0.0);
  float hemi = 0.5 + 0.5 * n.y;
  float light = 0.26 + 0.30 * hemi + 0.66 * diff;
  gl_FragColor = vec4(uColor * light, 1.0);
}
`;

const IDENTITY_NORMAL = new Float32Array([1, 0, 0, 0, 1, 0, 0, 0, 1]);

function normalMatrix3(m: Float32Array): Float32Array {
  return new Float32Array([m[0], m[1], m[2], m[4], m[5], m[6], m[8], m[9], m[10]]);
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

function compileShader(gl: WebGLRenderingContext, type: number, source: string): WebGLShader {
  const shader = gl.createShader(type);
  if (!shader) throw new Error('Shader yaratilmadi');
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    const info = gl.getShaderInfoLog(shader) || 'shader compile error';
    gl.deleteShader(shader);
    throw new Error(info);
  }
  return shader;
}

function createProgram(gl: WebGLRenderingContext): WebGLProgram {
  const vs = compileShader(gl, gl.VERTEX_SHADER, VERTEX_SHADER);
  const fs = compileShader(gl, gl.FRAGMENT_SHADER, FRAGMENT_SHADER);
  const program = gl.createProgram();
  if (!program) throw new Error('WebGL program yaratilmadi');
  gl.attachShader(program, vs);
  gl.attachShader(program, fs);
  gl.linkProgram(program);
  gl.deleteShader(vs);
  gl.deleteShader(fs);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    const info = gl.getProgramInfoLog(program) || 'program link error';
    gl.deleteProgram(program);
    throw new Error(info);
  }
  return program;
}

export const Model3DViewer: React.FC<Model3DViewerProps> = ({ url, lang }) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const wrapRef = useRef<HTMLDivElement | null>(null);
  const controlRef = useRef<{
    setPlaying: (value: boolean) => void;
    selectClip: (index: number) => void;
    resetCamera: () => void;
  } | null>(null);

  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading');
  const [error, setError] = useState<string | null>(null);
  const [playing, setPlaying] = useState(true);
  const [clips, setClips] = useState<string[]>([]);
  const [clipIndex, setClipIndex] = useState(0);
  const [info, setInfo] = useState<{ triangles: number; vertices: number } | null>(null);

  const t = (uz: string, en: string) => (lang === 'uz' ? uz : en);

  useEffect(() => {
    const canvas = canvasRef.current;
    const wrap = wrapRef.current;
    if (!canvas) return;
    let disposed = false;
    let raf = 0;
    let observer: ResizeObserver | null = null;
    let cleanup: Array<() => void> = [];
    const buffersToDelete: WebGLBuffer[] = [];
    let program: WebGLProgram | null = null;
    let glCtx: WebGLRenderingContext | null = null;

    setStatus('loading');
    setError(null);
    setClips([]);
    setClipIndex(0);
    setInfo(null);

    const load = async () => {
      let buffer: ArrayBuffer;
      try {
        const res = await fetch(url);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        buffer = await res.arrayBuffer();
      } catch (e) {
        if (!disposed) {
          setStatus('error');
          setError(t('Model yuklanmadi: ', 'Failed to load model: ') + (e instanceof Error ? e.message : String(e)));
        }
        return;
      }
      if (disposed) return;

      let glb: ParsedGlb;
      try {
        glb = parseGlb(buffer);
      } catch (e) {
        setStatus('error');
        setError(t('GLB o\u2018qilmadi: ', 'GLB parse error: ') + (e instanceof Error ? e.message : String(e)));
        return;
      }
      if (glb.primitives.length === 0) {
        setStatus('error');
        setError(t('Modelda uchburchak geometriya topilmadi', 'No triangle geometry in the model'));
        return;
      }

      const rawGl = (canvas.getContext('webgl2', { antialias: true, alpha: true }) ||
        canvas.getContext('webgl', { antialias: true, alpha: true })) as WebGLRenderingContext | null;
      if (!rawGl) {
        setStatus('error');
        setError(t('WebGL mavjud emas (brauzer/GPU qo\u2018llab-quvvatlamaydi)', 'WebGL is unavailable'));
        return;
      }
      const gl = rawGl;
      glCtx = gl;
      const isWeb2 = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext;
      const canUint32 = isWeb2 || !!gl.getExtension('OES_element_index_uint');
      if (!canUint32 && glb.primitives.some((p) => p.positions.length / 3 > 65535)) {
        setStatus('error');
        setError(t('Model juda katta: WebGL2 kerak', 'Model too large: WebGL2 required'));
        return;
      }

      try {
        program = createProgram(gl);
      } catch (e) {
        setStatus('error');
        setError(t('Shader xatosi: ', 'Shader error: ') + (e instanceof Error ? e.message : String(e)));
        return;
      }

      const aPos = gl.getAttribLocation(program, 'aPos');
      const aNormal = gl.getAttribLocation(program, 'aNormal');
      const uModel = gl.getUniformLocation(program, 'uModel');
      const uViewProj = gl.getUniformLocation(program, 'uViewProj');
      const uNormalMat = gl.getUniformLocation(program, 'uNormalMat');
      const uColor = gl.getUniformLocation(program, 'uColor');
      const uLightDir = gl.getUniformLocation(program, 'uLightDir');

      // GPU primitivlari
      const gpu: GpuPrimitive[] = [];
      try {
        for (const prim of glb.primitives) {
          const posBuf = gl.createBuffer();
          const normBuf = gl.createBuffer();
          const idxBuf = gl.createBuffer();
          if (!posBuf || !normBuf || !idxBuf) throw new Error('Buffer yaratilmadi');
          buffersToDelete.push(posBuf, normBuf, idxBuf);
          gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
          gl.bufferData(gl.ARRAY_BUFFER, prim.positions, gl.STATIC_DRAW);
          gl.bindBuffer(gl.ARRAY_BUFFER, normBuf);
          gl.bufferData(gl.ARRAY_BUFFER, prim.normals, gl.STATIC_DRAW);
          gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, idxBuf);
          let indexType: number = gl.UNSIGNED_SHORT;
          if (canUint32) {
            gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, prim.indices, gl.STATIC_DRAW);
            indexType = gl.UNSIGNED_INT;
          } else {
            const small = new Uint16Array(prim.indices.length);
            for (let i = 0; i < prim.indices.length; i++) small[i] = prim.indices[i];
            gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, small, gl.STATIC_DRAW);
          }
          gpu.push({
            posBuf,
            normBuf,
            idxBuf,
            indexCount: prim.indices.length,
            indexType,
            color: prim.color,
            node: prim.node,
            skin: prim.skin,
            source: prim,
            scratchPos: new Float32Array(prim.positions.length),
            scratchNorm: new Float32Array(prim.normals.length),
          });
        }
      } catch (e) {
        setStatus('error');
        setError(t('Geometriya yuklanmadi: ', 'Geometry upload failed: ') + (e instanceof Error ? e.message : String(e)));
        return;
      }

      // Kamera
      const min = glb.boundsMin;
      const max = glb.boundsMax;
      const center: Vec3 = [(min[0] + max[0]) / 2, (min[1] + max[1]) / 2, (min[2] + max[2]) / 2];
      const radius = Math.max(0.001, 0.5 * Math.hypot(max[0] - min[0], max[1] - min[1], max[2] - min[2]));
      const fov = (45 * Math.PI) / 180;
      const defaultDist = (radius / Math.sin(fov / 2)) * 1.08;
      const camera = { yaw: 0.6, pitch: 0.32, dist: defaultDist, center, radius };

      // Kontrollerlar
      let dragging = false;
      let lastX = 0;
      let lastY = 0;
      const onPointerDown = (event: PointerEvent) => {
        dragging = true;
        lastX = event.clientX;
        lastY = event.clientY;
        try {
          canvas.setPointerCapture(event.pointerId);
        } catch {
          /* pointer capture qo'llanmasa ham drag ishlaydi */
        }
      };
      const onPointerMove = (event: PointerEvent) => {
        if (!dragging) return;
        const dx = event.clientX - lastX;
        const dy = event.clientY - lastY;
        lastX = event.clientX;
        lastY = event.clientY;
        camera.yaw -= dx * 0.01;
        camera.pitch = clamp(camera.pitch + dy * 0.01, -1.45, 1.45);
      };
      const onPointerUp = (event: PointerEvent) => {
        dragging = false;
        try {
          canvas.releasePointerCapture(event.pointerId);
        } catch {
          /* allaqachon bo'shatilgan */
        }
      };
      const onWheel = (event: WheelEvent) => {
        event.preventDefault();
        camera.dist = clamp(camera.dist * Math.exp(event.deltaY * 0.0012), radius * 0.35, radius * 12);
      };
      canvas.addEventListener('pointerdown', onPointerDown);
      canvas.addEventListener('pointermove', onPointerMove);
      canvas.addEventListener('pointerup', onPointerUp);
      canvas.addEventListener('pointercancel', onPointerUp);
      canvas.addEventListener('wheel', onWheel, { passive: false });
      cleanup.push(() => {
        canvas.removeEventListener('pointerdown', onPointerDown);
        canvas.removeEventListener('pointermove', onPointerMove);
        canvas.removeEventListener('pointerup', onPointerUp);
        canvas.removeEventListener('pointercancel', onPointerUp);
        canvas.removeEventListener('wheel', onWheel);
      });

      // O'lcham
      const resize = () => {
        const dpr = Math.min(2, window.devicePixelRatio || 1);
        const width = Math.max(1, Math.round((wrap?.clientWidth || canvas.clientWidth || 320) * dpr));
        const height = Math.max(1, Math.round((wrap?.clientHeight || canvas.clientHeight || 200) * dpr));
        if (canvas.width !== width || canvas.height !== height) {
          canvas.width = width;
          canvas.height = height;
        }
      };
      resize();
      if (typeof ResizeObserver !== 'undefined') {
        observer = new ResizeObserver(resize);
        observer.observe(wrap || canvas);
      }

      const state = { playing: true, clipIndex: 0, time: 0 };
      let skinDirty = true;
      setPlaying(true);

      controlRef.current = {
        setPlaying: (value: boolean) => {
          state.playing = value;
          setPlaying(value);
        },
        selectClip: (index: number) => {
          state.clipIndex = index;
          state.time = 0;
          skinDirty = true;
          setClipIndex(index);
        },
        resetCamera: () => {
          camera.yaw = 0.6;
          camera.pitch = 0.32;
          camera.dist = defaultDist;
        },
      };

      let lastNow = performance.now();
      const lightDir = new Float32Array([0.45, 0.72, 0.52]);
      const lightLength = Math.hypot(lightDir[0], lightDir[1], lightDir[2]);
      lightDir[0] /= lightLength;
      lightDir[1] /= lightLength;
      lightDir[2] /= lightLength;

      const renderFrame = (now: number) => {
        if (disposed) return;
        const dt = Math.min(0.05, Math.max(0, (now - lastNow) / 1000));
        lastNow = now;

        const clip = glb.clips[state.clipIndex];
        if (state.playing) {
          camera.yaw += dt * 0.5;
          if (clip) {
            state.time += dt;
            skinDirty = true;
          }
        }

        const poses: Map<number, NodePose> | undefined = clip ? sampleClip(clip, state.time) : undefined;
        const world = computeWorldMatrices(glb, poses);
        const skinMatrices: Float32Array[][] = glb.hasSkin ? computeSkinMatrices(glb, world) : [];

        resize();
        gl.viewport(0, 0, canvas.width, canvas.height);
        gl.clearColor(0.035, 0.05, 0.08, 0);
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
        gl.enable(gl.DEPTH_TEST);
        gl.disable(gl.CULL_FACE);
        gl.useProgram(program);

        const aspect = canvas.width / Math.max(1, canvas.height);
        const eye: Vec3 = [
          center[0] + camera.dist * Math.cos(camera.pitch) * Math.sin(camera.yaw),
          center[1] + camera.dist * Math.sin(camera.pitch),
          center[2] + camera.dist * Math.cos(camera.pitch) * Math.cos(camera.yaw),
        ];
        const view = mat4LookAt(eye, center, [0, 1, 0]);
        const proj = mat4Perspective(fov, aspect, Math.max(radius / 200, 0.0005), camera.dist * 8 + radius * 6);
        const viewProj = mat4Multiply(proj, view);
        gl.uniformMatrix4fv(uViewProj, false, viewProj);
        gl.uniform3fv(uLightDir, lightDir);

        const identity = mat4Identity();
        for (const prim of gpu) {
          let model = world[prim.node] || identity;
          let normalMat: Float32Array = normalMatrix3(model);
          if (prim.skin >= 0) {
            if (skinDirty) {
              const mats = skinMatrices[prim.skin];
              if (mats) skinPrimitive(prim.source, mats, prim.scratchPos, prim.scratchNorm);
              gl.bindBuffer(gl.ARRAY_BUFFER, prim.posBuf);
              gl.bufferData(gl.ARRAY_BUFFER, prim.scratchPos, gl.DYNAMIC_DRAW);
              gl.bindBuffer(gl.ARRAY_BUFFER, prim.normBuf);
              gl.bufferData(gl.ARRAY_BUFFER, prim.scratchNorm, gl.DYNAMIC_DRAW);
            }
            model = identity;
            normalMat = IDENTITY_NORMAL;
          }

          gl.uniformMatrix4fv(uModel, false, model);
          gl.uniformMatrix3fv(uNormalMat, false, normalMat);
          gl.uniform3fv(uColor, prim.color);

          gl.bindBuffer(gl.ARRAY_BUFFER, prim.posBuf);
          gl.enableVertexAttribArray(aPos);
          gl.vertexAttribPointer(aPos, 3, gl.FLOAT, false, 0, 0);
          gl.bindBuffer(gl.ARRAY_BUFFER, prim.normBuf);
          gl.enableVertexAttribArray(aNormal);
          gl.vertexAttribPointer(aNormal, 3, gl.FLOAT, false, 0, 0);
          gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, prim.idxBuf);
          gl.drawElements(gl.TRIANGLES, prim.indexCount, prim.indexType, 0);
        }
        skinDirty = false;
        raf = requestAnimationFrame(renderFrame);
      };

      setClips(glb.clips.map((clip) => clip.name));
      setClipIndex(0);
      setInfo({ triangles: glb.triangles, vertices: glb.vertices });
      setStatus('ready');
      lastNow = performance.now();
      raf = requestAnimationFrame(renderFrame);
    };

    void load();

    return () => {
      disposed = true;
      cancelAnimationFrame(raf);
      if (observer) observer.disconnect();
      for (const fn of cleanup) fn();
      cleanup = [];
      if (program && glCtx) {
        glCtx.deleteProgram(program);
        for (const buf of buffersToDelete) glCtx.deleteBuffer(buf);
      }
      controlRef.current = null;
    };
    // Til almashganda 3D qaytadan yuklanmasin — faqat URL o'zgarsa qayta quriladi.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [url]);

  return (
    <div ref={wrapRef} className="relative flex-1 min-h-0 w-full overflow-hidden bg-[#070b12] select-none">
      <canvas
        ref={canvasRef}
        className="absolute inset-0 w-full h-full cursor-grab active:cursor-grabbing touch-none"
        aria-label={t('3D model ko\u2018rinishi', '3D model view')}
      />

      {status === 'loading' && (
        <div className="absolute inset-0 flex items-center justify-center text-[11px] text-slate-400 gap-2">
          <Box size={14} className="animate-pulse" aria-hidden="true" />
          <span>{t('3D model yuklanmoqda...', 'Loading 3D model...')}</span>
        </div>
      )}

      {status === 'error' && (
        <div className="absolute inset-0 flex items-center justify-center p-4 text-center text-[11px] text-rose-300">
          {error}
        </div>
      )}

      {status === 'ready' && (
        <>
          <div className="absolute left-2 top-2 px-2 py-1 rounded-md bg-black/40 border border-white/10 text-[10px] font-mono text-slate-400 pointer-events-none">
            {info ? `${info.triangles.toLocaleString('en-US')} tri` : ''}
          </div>

          <div className="absolute left-2 bottom-2 flex items-center gap-1.5">
            <button
              onClick={() => controlRef.current?.setPlaying(!playing)}
              aria-label={playing ? t('Pauza', 'Pause') : t('Ijro', 'Play')}
              title={playing ? t('Pauza (aylanishni to\u2018xtatish)', 'Pause auto-rotate') : t('Ijro (aylantirish)', 'Play auto-rotate')}
              className="px-2 h-7 rounded-md bg-slate-900/80 border border-white/10 text-[11px] text-slate-200 hover:border-sky-400/40 flex items-center gap-1.5"
            >
              {playing ? <Pause size={12} aria-hidden="true" /> : <Play size={12} aria-hidden="true" />}
              <span>{playing ? t('Pauza', 'Pause') : t('Ijro', 'Play')}</span>
            </button>
            <button
              onClick={() => controlRef.current?.resetCamera()}
              aria-label={t('Kamerani tiklash', 'Reset camera')}
              title={t('Kamerani tiklash', 'Reset camera')}
              className="w-7 h-7 rounded-md bg-slate-900/80 border border-white/10 text-slate-300 hover:border-sky-400/40 flex items-center justify-center"
            >
              <RotateCcw size={12} />
            </button>
          </div>

          {clips.length > 0 && (
            <div className="absolute right-2 top-2 flex items-center gap-1 flex-wrap justify-end max-w-[70%]">
              {clips.map((name, index) => (
                <button
                  key={`${name}-${index}`}
                  onClick={() => controlRef.current?.selectClip(index)}
                  aria-pressed={clipIndex === index}
                  className={`px-2 h-6 rounded-md border text-[10px] font-mono transition-colors ${
                    clipIndex === index
                      ? 'bg-sky-500/25 border-sky-400/50 text-sky-100'
                      : 'bg-slate-900/70 border-white/10 text-slate-400 hover:text-white'
                  }`}
                >
                  {name}
                </button>
              ))}
            </div>
          )}

          <div className="absolute right-2 bottom-2 text-[10px] text-slate-500 pointer-events-none">
            {t('Sudrab aylantiring · g\u2018ildirak — zoom', 'Drag to orbit · wheel to zoom')}
          </div>
        </>
      )}
    </div>
  );
};
