/**
 * Kutubxonasiz glTF 2.0 / GLB o'quvchi (Model3DViewer uchun).
 *
 * Qamrov: bitta fayl ichidagi JSON + BIN chunk, node ierarxiyasi (matrix yoki
 * TRS), mesh primitivlari (TRIANGLES), POSITION/NORMAL/indeks, materialning
 * baseColorFactor'i, skin (joints/weights/inverseBindMatrices) va animatsiya
 * kanallari (translation/rotation/scale; STEP/LINEAR/CUBICSPLINE).
 *
 * Matritsalar — column-major Float32Array(16) (glTF va WebGL bilan bir xil).
 */

export type Vec3 = [number, number, number];
export type Quat = [number, number, number, number]; // x, y, z, w

export interface GltfNode {
  name?: string;
  mesh?: number;
  skin?: number;
  children?: number[];
  matrix?: number[];
  translation?: number[];
  rotation?: number[];
  scale?: number[];
}

interface GltfAccessor {
  bufferView?: number;
  byteOffset?: number;
  componentType: number;
  normalized?: boolean;
  count: number;
  type: string;
}

interface GltfBufferView {
  buffer: number;
  byteOffset?: number;
  byteLength: number;
  byteStride?: number;
}

interface GltfPrimitive {
  attributes?: Record<string, number>;
  indices?: number;
  material?: number;
  mode?: number;
}

interface GltfMesh {
  primitives?: GltfPrimitive[];
  name?: string;
}

interface GltfMaterial {
  pbrMetallicRoughness?: { baseColorFactor?: number[] };
}

interface GltfSkin {
  joints?: number[];
  inverseBindMatrices?: number;
}

interface GltfAnimation {
  name?: string;
  channels?: { sampler: number; target?: { node?: number; path?: string } }[];
  samplers?: { input: number; output?: number; interpolation?: string }[];
}

interface GltfDoc {
  scene?: number;
  scenes?: { nodes?: number[] }[];
  nodes?: GltfNode[];
  meshes?: GltfMesh[];
  materials?: GltfMaterial[];
  accessors?: GltfAccessor[];
  bufferViews?: GltfBufferView[];
  buffers?: { byteLength?: number; uri?: string }[];
  skins?: GltfSkin[];
  animations?: GltfAnimation[];
}

export interface GlbPrimitive {
  positions: Float32Array;
  normals: Float32Array;
  indices: Uint32Array;
  color: Vec3;
  node: number;
  skin: number; // -1 — skin yo'q
  joints: Uint32Array | null;
  weights: Float32Array | null;
}

export interface GlbSkin {
  joints: number[];
  inverseBind: Float32Array | null; // joints.length * 16
}

export interface GlbChannel {
  node: number;
  path: 'translation' | 'rotation' | 'scale';
  times: Float32Array;
  values: Float32Array;
  interpolation: 'LINEAR' | 'STEP' | 'CUBICSPLINE';
}

export interface GlbClip {
  name: string;
  channels: GlbChannel[];
  duration: number;
}

export interface NodePose {
  translation?: Vec3;
  rotation?: Quat;
  scale?: Vec3;
}

export interface ParsedGlb {
  primitives: GlbPrimitive[];
  nodes: GltfNode[];
  roots: number[];
  skins: GlbSkin[];
  clips: GlbClip[];
  boundsMin: Vec3;
  boundsMax: Vec3;
  triangles: number;
  vertices: number;
  hasSkin: boolean;
}

// ---------------------------------------------------------------------------
// Matritsa yordamchilari (column-major)
// ---------------------------------------------------------------------------

export function mat4Identity(): Float32Array {
  return new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
}

export function mat4Multiply(a: Float32Array, b: Float32Array): Float32Array {
  const out = new Float32Array(16);
  for (let col = 0; col < 4; col++) {
    for (let row = 0; row < 4; row++) {
      out[col * 4 + row] =
        a[row] * b[col * 4] +
        a[4 + row] * b[col * 4 + 1] +
        a[8 + row] * b[col * 4 + 2] +
        a[12 + row] * b[col * 4 + 3];
    }
  }
  return out;
}

export function mat4FromTRS(t: Vec3, q: Quat, s: Vec3): Float32Array {
  const [x, y, z, w] = q;
  const x2 = x + x;
  const y2 = y + y;
  const z2 = z + z;
  const xx = x * x2;
  const xy = x * y2;
  const xz = x * z2;
  const yy = y * y2;
  const yz = y * z2;
  const zz = z * z2;
  const wx = w * x2;
  const wy = w * y2;
  const wz = w * z2;
  const m = new Float32Array(16);
  m[0] = (1 - (yy + zz)) * s[0];
  m[1] = (xy + wz) * s[0];
  m[2] = (xz - wy) * s[0];
  m[3] = 0;
  m[4] = (xy - wz) * s[1];
  m[5] = (1 - (xx + zz)) * s[1];
  m[6] = (yz + wx) * s[1];
  m[7] = 0;
  m[8] = (xz + wy) * s[2];
  m[9] = (yz - wx) * s[2];
  m[10] = (1 - (xx + yy)) * s[2];
  m[11] = 0;
  m[12] = t[0];
  m[13] = t[1];
  m[14] = t[2];
  m[15] = 1;
  return m;
}

export function mat4Perspective(fovY: number, aspect: number, near: number, far: number): Float32Array {
  const f = 1 / Math.tan(fovY / 2);
  const nf = 1 / (near - far);
  const m = new Float32Array(16);
  m[0] = f / aspect;
  m[5] = f;
  m[10] = (far + near) * nf;
  m[11] = -1;
  m[14] = 2 * far * near * nf;
  return m;
}

export function mat4LookAt(eye: Vec3, target: Vec3, up: Vec3): Float32Array {
  let zx = eye[0] - target[0];
  let zy = eye[1] - target[1];
  let zz = eye[2] - target[2];
  let len = Math.hypot(zx, zy, zz) || 1;
  zx /= len;
  zy /= len;
  zz /= len;
  let xx = up[1] * zz - up[2] * zy;
  let xy = up[2] * zx - up[0] * zz;
  let xz = up[0] * zy - up[1] * zx;
  len = Math.hypot(xx, xy, xz) || 1;
  xx /= len;
  xy /= len;
  xz /= len;
  const yx = zy * xz - zz * xy;
  const yy = zz * xx - zx * xz;
  const yz = zx * xy - zy * xx;
  const m = new Float32Array(16);
  m[0] = xx;
  m[1] = yx;
  m[2] = zx;
  m[3] = 0;
  m[4] = xy;
  m[5] = yy;
  m[6] = zy;
  m[7] = 0;
  m[8] = xz;
  m[9] = yz;
  m[10] = zz;
  m[11] = 0;
  m[12] = -(xx * eye[0] + xy * eye[1] + xz * eye[2]);
  m[13] = -(yx * eye[0] + yy * eye[1] + yz * eye[2]);
  m[14] = -(zx * eye[0] + zy * eye[1] + zz * eye[2]);
  m[15] = 1;
  return m;
}

// ---------------------------------------------------------------------------
// Accessor o'qish
// ---------------------------------------------------------------------------

const COMPONENT_SIZE: Record<number, number> = {
  5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4,
};
const TYPE_COUNT: Record<string, number> = {
  SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT2: 4, MAT3: 9, MAT4: 16,
};

function readAccessor(doc: GltfDoc, bin: ArrayBuffer, index: number): Float32Array {
  const accessors = doc.accessors || [];
  const views = doc.bufferViews || [];
  const acc = accessors[index];
  if (!acc) throw new Error(`Accessor topilmadi: ${index}`);
  if (acc.bufferView === undefined) return new Float32Array(acc.count * (TYPE_COUNT[acc.type] || 1));
  const view = views[acc.bufferView];
  const compSize = COMPONENT_SIZE[acc.componentType];
  const itemSize = TYPE_COUNT[acc.type];
  if (!view || !compSize || !itemSize) {
    throw new Error(`Accessor ${index} formati qo'llab-quvvatlanmaydi`);
  }
  const stride = view.byteStride || compSize * itemSize;
  const base = (view.byteOffset || 0) + (acc.byteOffset || 0);
  const dv = new DataView(bin);
  const out = new Float32Array(acc.count * itemSize);
  for (let i = 0; i < acc.count; i++) {
    for (let c = 0; c < itemSize; c++) {
      const off = base + i * stride + c * compSize;
      if (off + compSize > bin.byteLength) {
        throw new Error(`Accessor ${index} BIN chegarasidan chiqdi`);
      }
      let value = 0;
      switch (acc.componentType) {
        case 5120: value = dv.getInt8(off); break;
        case 5121: value = dv.getUint8(off); break;
        case 5122: value = dv.getInt16(off, true); break;
        case 5123: value = dv.getUint16(off, true); break;
        case 5125: value = dv.getUint32(off, true); break;
        default: value = dv.getFloat32(off, true); break;
      }
      if (acc.normalized) {
        if (acc.componentType === 5121) value /= 255;
        else if (acc.componentType === 5123) value /= 65535;
        else if (acc.componentType === 5120) value = Math.max(value / 127, -1);
        else if (acc.componentType === 5122) value = Math.max(value / 32767, -1);
      }
      out[i * itemSize + c] = value;
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// Node lokal/world matritsalari
// ---------------------------------------------------------------------------

const DEFAULT_TRANSLATION: Vec3 = [0, 0, 0];
const DEFAULT_ROTATION: Quat = [0, 0, 0, 1];
const DEFAULT_SCALE: Vec3 = [1, 1, 1];

export function nodeLocalMatrix(node: GltfNode, pose?: NodePose): Float32Array {
  if (!pose && node.matrix && node.matrix.length === 16) {
    return Float32Array.from(node.matrix);
  }
  const t = (pose?.translation || node.translation || DEFAULT_TRANSLATION) as Vec3;
  const r = (pose?.rotation || node.rotation || DEFAULT_ROTATION) as Quat;
  const s = (pose?.scale || node.scale || DEFAULT_SCALE) as Vec3;
  return mat4FromTRS(
    [t[0], t[1], t[2]],
    [r[0], r[1], r[2], r[3]],
    [s[0], s[1], s[2]]
  );
}

export function computeWorldMatrices(glb: ParsedGlb, poses?: Map<number, NodePose>): Float32Array[] {
  const world: Float32Array[] = glb.nodes.map(() => mat4Identity());
  const seen = new Uint8Array(glb.nodes.length);
  const visit = (index: number, parent: Float32Array | null) => {
    if (index < 0 || index >= glb.nodes.length || seen[index]) return;
    seen[index] = 1;
    const local = nodeLocalMatrix(glb.nodes[index], poses?.get(index));
    const mat = parent ? mat4Multiply(parent, local) : local;
    world[index] = mat;
    for (const child of glb.nodes[index].children || []) visit(child, mat);
  };
  for (const root of glb.roots) visit(root, null);
  return world;
}

// ---------------------------------------------------------------------------
// Animatsiya namunalash
// ---------------------------------------------------------------------------

function lerp3(
  a: ArrayLike<number>,
  b: ArrayLike<number>,
  t: number,
  out: Vec3,
  ai: number,
  bi: number
) {
  out[0] = a[ai] + (b[bi] - a[ai]) * t;
  out[1] = a[ai + 1] + (b[bi + 1] - a[ai + 1]) * t;
  out[2] = a[ai + 2] + (b[bi + 2] - a[ai + 2]) * t;
}

function slerp(
  a: ArrayLike<number>,
  ac: number,
  b: ArrayLike<number>,
  bc: number,
  t: number,
  out: Quat
) {
  let bx = b[bc];
  let by = b[bc + 1];
  let bz = b[bc + 2];
  let bw = b[bc + 3];
  let dot = a[ac] * bx + a[ac + 1] * by + a[ac + 2] * bz + a[ac + 3] * bw;
  if (dot < 0) {
    dot = -dot;
    bx = -bx;
    by = -by;
    bz = -bz;
    bw = -bw;
  }
  if (dot > 0.9995) {
    const x = a[ac] + (bx - a[ac]) * t;
    const y = a[ac + 1] + (by - a[ac + 1]) * t;
    const z = a[ac + 2] + (bz - a[ac + 2]) * t;
    const w = a[ac + 3] + (bw - a[ac + 3]) * t;
    const len = Math.hypot(x, y, z, w) || 1;
    out[0] = x / len;
    out[1] = y / len;
    out[2] = z / len;
    out[3] = w / len;
    return;
  }
  const theta0 = Math.acos(Math.min(dot, 1));
  const theta = theta0 * t;
  const sinTheta = Math.sin(theta);
  const sinTheta0 = Math.sin(theta0);
  const s0 = Math.cos(theta) - (dot * sinTheta) / sinTheta0;
  const s1 = sinTheta / sinTheta0;
  out[0] = a[ac] * s0 + bx * s1;
  out[1] = a[ac + 1] * s0 + by * s1;
  out[2] = a[ac + 2] * s0 + bz * s1;
  out[3] = a[ac + 3] * s0 + bw * s1;
}

/**
 * Klipni `time` (soniya) da namunalab, node -> pose xaritasini qaytaradi.
 * `time` 0..duration oralig'ida halqalanadi.
 */
export function sampleClip(clip: GlbClip, time: number): Map<number, NodePose> {
  const poses = new Map<number, NodePose>();
  const duration = clip.duration > 0 ? clip.duration : 0;
  const t = duration > 0 ? ((time % duration) + duration) % duration : 0;
  for (const channel of clip.channels) {
    const { times, values, path, interpolation } = channel;
    if (times.length === 0) continue;
    let pose = poses.get(channel.node);
    if (!pose) {
      pose = {};
      poses.set(channel.node, pose);
    }
    const last = times.length - 1;
    // Segment topish: times[i] <= t < times[i+1]
    let i = 0;
    while (i < last && times[i + 1] <= t) i++;
    const stride = path === 'rotation' ? 4 : 3;
    if (interpolation === 'STEP' || i >= last) {
      const base = i * stride;
      if (path === 'rotation') pose.rotation = [values[base], values[base + 1], values[base + 2], values[base + 3]];
      else if (path === 'translation') pose.translation = [values[base], values[base + 1], values[base + 2]];
      else pose.scale = [values[base], values[base + 1], values[base + 2]];
      continue;
    }
    const t0 = times[i];
    const t1 = times[i + 1];
    const alpha = t1 > t0 ? (t - t0) / (t1 - t0) : 0;
    if (interpolation === 'CUBICSPLINE') {
      // values: [inTangent, value, outTangent] uchliklari
      const prevBase = (i * 3 + 1) * stride;
      const prevOut = (i * 3 + 2) * stride;
      const nextIn = ((i + 1) * 3) * stride;
      const nextBase = ((i + 1) * 3 + 1) * stride;
      const dt = t1 - t0;
      const a2 = alpha * alpha;
      const a3 = a2 * alpha;
      const h00 = 2 * a3 - 3 * a2 + 1;
      const h10 = a3 - 2 * a2 + alpha;
      const h01 = -2 * a3 + 3 * a2;
      const h11 = a3 - a2;
      const out = path === 'rotation' ? ([0, 0, 0, 1] as Quat) : ([0, 0, 0] as Vec3);
      for (let c = 0; c < stride; c++) {
        out[c] =
          h00 * values[prevBase + c] +
          h10 * dt * values[prevOut + c] +
          h01 * values[nextBase + c] +
          h11 * dt * values[nextIn + c];
      }
      if (path === 'rotation') {
        const q = out as Quat;
        const len = Math.hypot(q[0], q[1], q[2], q[3]) || 1;
        pose.rotation = [q[0] / len, q[1] / len, q[2] / len, q[3] / len];
      } else {
        const v = out as Vec3;
        if (path === 'translation') pose.translation = [v[0], v[1], v[2]];
        else pose.scale = [v[0], v[1], v[2]];
      }
      continue;
    }
    const a = i * stride;
    const b = (i + 1) * stride;
    if (path === 'rotation') {
      const q: Quat = [0, 0, 0, 1];
      slerp(values, a, values, b, alpha, q);
      pose.rotation = q;
    } else {
      const v: Vec3 = [0, 0, 0];
      lerp3(values, values, alpha, v, a, b);
      if (path === 'translation') pose.translation = v;
      else pose.scale = v;
    }
  }
  return poses;
}

// ---------------------------------------------------------------------------
// Normallar va chegaralar
// ---------------------------------------------------------------------------

function computeNormals(positions: Float32Array, indices: Uint32Array): Float32Array {
  const normals = new Float32Array(positions.length);
  for (let i = 0; i < indices.length; i += 3) {
    const ia = indices[i] * 3;
    const ib = indices[i + 1] * 3;
    const ic = indices[i + 2] * 3;
    const ax = positions[ia];
    const ay = positions[ia + 1];
    const az = positions[ia + 2];
    const e1x = positions[ib] - ax;
    const e1y = positions[ib + 1] - ay;
    const e1z = positions[ib + 2] - az;
    const e2x = positions[ic] - ax;
    const e2y = positions[ic + 1] - ay;
    const e2z = positions[ic + 2] - az;
    const nx = e1y * e2z - e1z * e2y;
    const ny = e1z * e2x - e1x * e2z;
    const nz = e1x * e2y - e1y * e2x;
    for (const idx of [ia, ib, ic]) {
      normals[idx] += nx;
      normals[idx + 1] += ny;
      normals[idx + 2] += nz;
    }
  }
  for (let i = 0; i < normals.length; i += 3) {
    const len = Math.hypot(normals[i], normals[i + 1], normals[i + 2]);
    if (len > 1e-9) {
      normals[i] /= len;
      normals[i + 1] /= len;
      normals[i + 2] /= len;
    } else {
      normals[i + 1] = 1;
    }
  }
  return normals;
}

function transformPoint(m: Float32Array, x: number, y: number, z: number): Vec3 {
  return [
    m[0] * x + m[4] * y + m[8] * z + m[12],
    m[1] * x + m[5] * y + m[9] * z + m[13],
    m[2] * x + m[6] * y + m[10] * z + m[14],
  ];
}

// ---------------------------------------------------------------------------
// GLB parser
// ---------------------------------------------------------------------------

const GLB_MAGIC = 0x46546c67;
const CHUNK_JSON = 0x4e4f534a;
const CHUNK_BIN = 0x004e4942;

export function parseGlb(buffer: ArrayBuffer): ParsedGlb {
  const view = new DataView(buffer);
  if (buffer.byteLength < 20 || view.getUint32(0, true) !== GLB_MAGIC) {
    throw new Error("GLB fayli noto\u2018g\u2018ri (magic mos emas)");
  }
  const version = view.getUint32(4, true);
  if (version !== 2) throw new Error(`GLB versiyasi qo\u2018llab-quvvatlanmaydi: ${version}`);

  let offset = 12;
  let doc: GltfDoc | null = null;
  let bin: ArrayBuffer | null = null;
  while (offset + 8 <= buffer.byteLength) {
    const length = view.getUint32(offset, true);
    const type = view.getUint32(offset + 4, true);
    const start = offset + 8;
    if (start + length > buffer.byteLength) break;
    if (type === CHUNK_JSON && !doc) {
      doc = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, start, length))) as GltfDoc;
    } else if (type === CHUNK_BIN && !bin) {
      bin = buffer.slice(start, start + length);
    }
    offset = start + length;
  }
  if (!doc) throw new Error('GLB ichida JSON chunk topilmadi');
  if (!bin) throw new Error('GLB ichida BIN chunk topilmadi');

  const nodes = doc.nodes || [];
  const meshes = doc.meshes || [];
  const skins: GlbSkin[] = (doc.skins || []).map((skin) => {
    const joints = skin.joints || [];
    let inverseBind: Float32Array | null = null;
    if (skin.inverseBindMatrices !== undefined) {
      inverseBind = readAccessor(doc as GltfDoc, bin as ArrayBuffer, skin.inverseBindMatrices);
    }
    return { joints, inverseBind };
  });

  // Root node'lar: scenedan yoki ota-siz node'lardan.
  const hasParent = new Uint8Array(nodes.length);
  for (const node of nodes) {
    for (const child of node.children || []) {
      if (child >= 0 && child < nodes.length) hasParent[child] = 1;
    }
  }
  let roots: number[] = [];
  const sceneIndex = doc.scene ?? 0;
  const scene = doc.scenes?.[sceneIndex];
  if (scene?.nodes?.length) {
    roots = scene.nodes.filter((n) => n >= 0 && n < nodes.length);
  } else {
    for (let i = 0; i < nodes.length; i++) if (!hasParent[i]) roots.push(i);
  }
  if (roots.length === 0 && nodes.length > 0) roots = [0];

  const baseGlb = {
    nodes,
    roots,
  } as ParsedGlb;
  const baseWorld = computeWorldMatrices(baseGlb);

  const primitives: GlbPrimitive[] = [];
  let triangles = 0;
  let vertices = 0;
  const boundsMin: Vec3 = [Infinity, Infinity, Infinity];
  const boundsMax: Vec3 = [-Infinity, -Infinity, -Infinity];

  nodes.forEach((node, nodeIndex) => {
    if (node.mesh === undefined) return;
    const mesh = meshes[node.mesh];
    if (!mesh) return;
    for (const prim of mesh.primitives || []) {
      const mode = prim.mode === undefined ? 4 : prim.mode;
      if (mode !== 4) continue; // faqat TRIANGLES
      const attrs = prim.attributes || {};
      if (attrs.POSITION === undefined) continue;
      const positions = readAccessor(doc as GltfDoc, bin as ArrayBuffer, attrs.POSITION);
      const vertexCount = Math.floor(positions.length / 3);
      if (vertexCount === 0) continue;

      let indices: Uint32Array;
      if (prim.indices !== undefined) {
        const raw = readAccessor(doc as GltfDoc, bin as ArrayBuffer, prim.indices);
        indices = new Uint32Array(raw.length);
        for (let i = 0; i < raw.length; i++) {
          const idx = Math.round(raw[i]);
          indices[i] = idx >= 0 && idx < vertexCount ? idx : 0;
        }
      } else {
        indices = new Uint32Array(vertexCount);
        for (let i = 0; i < vertexCount; i++) indices[i] = i;
      }
      const trianglesIdx = Math.floor(indices.length / 3) * 3;
      if (trianglesIdx === 0) continue;
      if (indices.length !== trianglesIdx) indices = indices.slice(0, trianglesIdx);

      let normals: Float32Array;
      if (attrs.NORMAL !== undefined) {
        const rawNormals = readAccessor(doc as GltfDoc, bin as ArrayBuffer, attrs.NORMAL);
        if (rawNormals.length >= vertexCount * 3) {
          normals = rawNormals.slice(0, vertexCount * 3);
        } else {
          normals = computeNormals(positions, indices);
        }
      } else {
        normals = computeNormals(positions, indices);
      }

      const material = prim.material !== undefined ? doc.materials?.[prim.material] : undefined;
      const factor = material?.pbrMetallicRoughness?.baseColorFactor;
      const color: Vec3 = factor
        ? [factor[0], factor[1], factor[2]]
        : [0.72, 0.76, 0.85];

      const skinIndex = node.skin !== undefined && node.skin >= 0 && node.skin < skins.length ? node.skin : -1;
      let joints: Uint32Array | null = null;
      let weights: Float32Array | null = null;
      if (skinIndex >= 0 && attrs.JOINTS_0 !== undefined && attrs.WEIGHTS_0 !== undefined) {
        const rawJ = readAccessor(doc as GltfDoc, bin as ArrayBuffer, attrs.JOINTS_0);
        const rawW = readAccessor(doc as GltfDoc, bin as ArrayBuffer, attrs.WEIGHTS_0);
        if (rawJ.length >= vertexCount * 4 && rawW.length >= vertexCount * 4) {
          joints = new Uint32Array(vertexCount * 4);
          weights = new Float32Array(vertexCount * 4);
          for (let i = 0; i < vertexCount * 4; i++) {
            joints[i] = Math.max(0, Math.round(rawJ[i]));
            weights[i] = rawW[i];
          }
        }
      }

      const world = baseWorld[nodeIndex] || mat4Identity();
      for (let i = 0; i < vertexCount; i++) {
        const [x, y, z] = transformPoint(world, positions[i * 3], positions[i * 3 + 1], positions[i * 3 + 2]);
        if (x < boundsMin[0]) boundsMin[0] = x;
        if (y < boundsMin[1]) boundsMin[1] = y;
        if (z < boundsMin[2]) boundsMin[2] = z;
        if (x > boundsMax[0]) boundsMax[0] = x;
        if (y > boundsMax[1]) boundsMax[1] = y;
        if (z > boundsMax[2]) boundsMax[2] = z;
      }
      triangles += trianglesIdx / 3;
      vertices += vertexCount;
      primitives.push({
        positions: positions.slice(0, vertexCount * 3),
        normals,
        indices,
        color,
        node: nodeIndex,
        skin: joints && weights ? skinIndex : -1,
        joints,
        weights,
      });
    }
  });

  if (!Number.isFinite(boundsMin[0]) || !Number.isFinite(boundsMax[0])) {
    boundsMin[0] = boundsMin[1] = boundsMin[2] = -1;
    boundsMax[0] = boundsMax[1] = boundsMax[2] = 1;
  }

  // Animatsiya kliplari
  const clips: GlbClip[] = [];
  for (const [index, animation] of (doc.animations || []).entries()) {
    const channels: GlbChannel[] = [];
    let duration = 0;
    for (const channel of animation.channels || []) {
      const target = channel.target;
      const sampler = animation.samplers?.[channel.sampler];
      if (!target || target.node === undefined || !sampler) continue;
      const path = target.path;
      if (path !== 'translation' && path !== 'rotation' && path !== 'scale') continue;
      if (sampler.input === undefined || sampler.output === undefined) continue;
      const times = readAccessor(doc as GltfDoc, bin as ArrayBuffer, sampler.input);
      const values = readAccessor(doc as GltfDoc, bin as ArrayBuffer, sampler.output);
      const stride = path === 'rotation' ? 4 : 3;
      if (times.length === 0 || values.length < times.length * stride) continue;
      const interpolation = sampler.interpolation === 'STEP'
        ? 'STEP'
        : sampler.interpolation === 'CUBICSPLINE'
        ? 'CUBICSPLINE'
        : 'LINEAR';
      const lastTime = times[times.length - 1];
      if (lastTime > duration) duration = lastTime;
      channels.push({ node: target.node, path, times, values, interpolation });
    }
    if (channels.length > 0) {
      clips.push({
        name: animation.name || `Klip ${index + 1}`,
        channels,
        duration,
      });
    }
  }

  return {
    primitives,
    nodes,
    roots,
    skins,
    clips,
    boundsMin,
    boundsMax,
    triangles,
    vertices,
    hasSkin: primitives.some((p) => p.skin >= 0),
  };
}

/**
 * Skinning: har bir vertex uchun jointMatrix = world(joint) * inverseBindMatrix.
 * Natija world-space koordinatalarda (shuning uchun model matritsasi = I).
 */
export function computeSkinMatrices(glb: ParsedGlb, world: Float32Array[]): Float32Array[][] {
  return glb.skins.map((skin) => {
    const matrices: Float32Array[] = [];
    for (let j = 0; j < skin.joints.length; j++) {
      const jointWorld = world[skin.joints[j]] || mat4Identity();
      const ibm = skin.inverseBind && skin.inverseBind.length >= (j + 1) * 16
        ? skin.inverseBind.subarray(j * 16, j * 16 + 16)
        : mat4Identity();
      matrices.push(mat4Multiply(jointWorld, ibm as Float32Array));
    }
    return matrices;
  });
}

/** Bitta primitivni CPU'da skin qiladi (natija world-space). */
export function skinPrimitive(
  prim: GlbPrimitive,
  skinMatrices: Float32Array[],
  outPositions: Float32Array,
  outNormals: Float32Array
): void {
  const { positions, normals, joints, weights } = prim;
  const vertexCount = positions.length / 3;
  if (!joints || !weights) {
    outPositions.set(positions);
    outNormals.set(normals);
    return;
  }
  for (let v = 0; v < vertexCount; v++) {
    const px = positions[v * 3];
    const py = positions[v * 3 + 1];
    const pz = positions[v * 3 + 2];
    const nx = normals[v * 3];
    const ny = normals[v * 3 + 1];
    const nz = normals[v * 3 + 2];
    let ox = 0;
    let oy = 0;
    let oz = 0;
    let onx = 0;
    let ony = 0;
    let onz = 0;
    let total = 0;
    for (let k = 0; k < 4; k++) {
      const w = weights[v * 4 + k];
      if (w <= 0) continue;
      const j = joints[v * 4 + k];
      const m = skinMatrices[j];
      if (!m) continue;
      total += w;
      ox += w * (m[0] * px + m[4] * py + m[8] * pz + m[12]);
      oy += w * (m[1] * px + m[5] * py + m[9] * pz + m[13]);
      oz += w * (m[2] * px + m[6] * py + m[10] * pz + m[14]);
      onx += w * (m[0] * nx + m[4] * ny + m[8] * nz);
      ony += w * (m[1] * nx + m[5] * ny + m[9] * nz);
      onz += w * (m[2] * nx + m[6] * ny + m[10] * nz);
    }
    if (total <= 0) {
      ox = px;
      oy = py;
      oz = pz;
      onx = nx;
      ony = ny;
      onz = nz;
    } else if (Math.abs(total - 1) > 1e-4) {
      ox /= total;
      oy /= total;
      oz /= total;
    }
    const len = Math.hypot(onx, ony, onz) || 1;
    outPositions[v * 3] = ox;
    outPositions[v * 3 + 1] = oy;
    outPositions[v * 3 + 2] = oz;
    outNormals[v * 3] = onx / len;
    outNormals[v * 3 + 1] = ony / len;
    outNormals[v * 3 + 2] = onz / len;
  }
}
