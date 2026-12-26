# Sports car (mid-engine supercar) — procedural Blender model, revision 2
# Design brief:
#   Category : mid-engine sports coupe / supercar
#   Scale    : L 4.65 m (4.79 m with splitter) x W 2.00 m x H 1.17 m, wheelbase 2.72 m
#   Palette  : candy red paint, tinted glass, carbon fibre, dark rubber,
#              gunmetal rim barrels + satin alloy spokes, yellow calipers,
#              chrome exhaust, LED headlights, red tail light bar, dark trim
# Fixes vs previous attempt:
#   - mirrors rooted deep into body shoulder (no floating pod)
#   - real wheel arches (boolean wheel wells + carbon arch lips), wheels tucked in
#   - ray-cast conforming side skirts, splitter, intakes, light bar (no floating)
#   - real lathe tires with shoulder+grooves, dished rims with 10 spokes, brake discs, calipers
#   - roof scoop block removed, roof panel painted on canopy; low shark fin instead
#   - paint roughness raised / clearcoat reduced (no blown-out hood highlight)
#   - sculpted splitter, slatted grille + bumper intakes, airfoil wing, louvered engine deck
import bpy
import bmesh
import math
from math import sin, cos, pi, radians, sqrt
from mathutils import Vector


# ---------------------------------------------------------------------------
# Materials: Principled BSDF + procedural Noise / Wave -> Bump -> Normal.
# Base colour / metallic / roughness stay constant so the GLB keeps colours.
# ---------------------------------------------------------------------------
def _bsdf(mat):
    nt = mat.node_tree
    node = nt.nodes.get("Principled BSDF")
    if node is None:
        node = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    return node


def _set(node, name, value):
    if name in node.inputs:
        node.inputs[name].default_value = value


def new_mat(name, base, metallic, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = _bsdf(mat)
    _set(b, "Base Color", (base[0], base[1], base[2], 1.0))
    _set(b, "Metallic", metallic)
    _set(b, "Roughness", roughness)
    return mat, mat.node_tree, b


def noise_bump(nt, b, scale=25.0, detail=4.0, strength=0.15, distance=0.004):
    tex = nt.nodes.new("ShaderNodeTexNoise")
    _set(tex, "Scale", scale)
    _set(tex, "Detail", detail)
    bump = nt.nodes.new("ShaderNodeBump")
    _set(bump, "Strength", strength)
    _set(bump, "Distance", distance)
    nt.links.new(tex.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])


def wave_bump(nt, b, scale=50.0, distortion=2.0, detail=2.0,
              strength=0.25, distance=0.004):
    tex = nt.nodes.new("ShaderNodeTexWave")
    _set(tex, "Scale", scale)
    _set(tex, "Distortion", distortion)
    _set(tex, "Detail", detail)
    bump = nt.nodes.new("ShaderNodeBump")
    _set(bump, "Strength", strength)
    _set(bump, "Distance", distance)
    nt.links.new(tex.outputs[1], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])


MAT_PAINT, _nt, _b = new_mat("CarPaint_CandyRed", (0.42, 0.009, 0.013), 0.88, 0.11)
_set(_b, "Specular IOR Level", 0.45)
_set(_b, "Coat Weight", 0.28)
_set(_b, "Coat Roughness", 0.04)
noise_bump(_nt, _b, scale=16.0, detail=2.0, strength=0.020, distance=0.002)

MAT_GLASS, _nt, _b = new_mat("Glass_Tinted", (0.05, 0.07, 0.09), 0.14, 0.05)
if "Transmission Weight" in _b.inputs:
    _set(_b, "Transmission Weight", 0.92)
if "Transmission Roughness" in _b.inputs:
    _set(_b, "Transmission Roughness", 0.0)
if "IOR" in _b.inputs:
    _set(_b, "IOR", 1.45)
_set(_b, "Coat Weight", 0.0)
_set(_b, "Coat Roughness", 0.05)
noise_bump(_nt, _b, scale=40.0, detail=2.0, strength=0.02, distance=0.001)

MAT_CARBON, _nt, _b = new_mat("Carbon_Fibre", (0.026, 0.026, 0.030), 0.0, 0.50)
_set(_b, "Specular IOR Level", 0.05)
wave_bump(_nt, _b, scale=55.0, distortion=2.0, detail=2.0,
          strength=0.30, distance=0.004)

MAT_RUBBER, _nt, _b = new_mat("Tire_Rubber", (0.016, 0.016, 0.018), 0.0, 0.86)
_set(_b, "Specular IOR Level", 0.15)
noise_bump(_nt, _b, scale=45.0, detail=4.0, strength=0.45, distance=0.010)

MAT_RIM, _nt, _b = new_mat("Rim_SatinAlloy", (0.60, 0.62, 0.66), 1.0, 0.23)
noise_bump(_nt, _b, scale=70.0, detail=2.0, strength=0.05, distance=0.002)

MAT_RIM_DARK, _nt, _b = new_mat("Rim_Gunmetal", (0.085, 0.090, 0.100), 1.0, 0.32)
noise_bump(_nt, _b, scale=70.0, detail=2.0, strength=0.06, distance=0.002)

MAT_STEEL, _nt, _b = new_mat("Brake_Steel", (0.26, 0.26, 0.28), 1.0, 0.42)
noise_bump(_nt, _b, scale=80.0, detail=3.0, strength=0.18, distance=0.002)

MAT_CALIPER, _nt, _b = new_mat("Caliper_Yellow", (0.82, 0.42, 0.020), 0.45, 0.30)
noise_bump(_nt, _b, scale=50.0, detail=2.0, strength=0.04, distance=0.002)

MAT_PLASTIC, _nt, _b = new_mat("Trim_DarkPlastic", (0.012, 0.012, 0.014), 0.0, 0.55)
wave_bump(_nt, _b, scale=34.0, distortion=1.0, detail=2.0,
          strength=0.25, distance=0.005)

MAT_GLOSS, _nt, _b = new_mat("Housing_GlossBlack", (0.006, 0.006, 0.008), 0.55, 0.14)
_set(_b, "Coat Weight", 0.10)
_set(_b, "Coat Roughness", 0.05)
noise_bump(_nt, _b, scale=50.0, detail=2.0, strength=0.02, distance=0.001)

MAT_LED, _nt, _b = new_mat("Headlight_LED", (0.85, 0.92, 1.0), 0.0, 0.15)
_set(_b, "Emission Color", (0.82, 0.92, 1.0, 1.0))
_set(_b, "Emission Strength", 1.5)
noise_bump(_nt, _b, scale=50.0, detail=2.0, strength=0.03, distance=0.001)

MAT_TAIL, _nt, _b = new_mat("Taillight_Red", (0.55, 0.008, 0.010), 0.0, 0.15)
_set(_b, "Emission Color", (1.0, 0.025, 0.015, 1.0))
_set(_b, "Emission Strength", 1.8)
noise_bump(_nt, _b, scale=50.0, detail=2.0, strength=0.03, distance=0.001)

MAT_CHROME, _nt, _b = new_mat("Exhaust_Chrome", (0.80, 0.81, 0.84), 1.0, 0.07)
noise_bump(_nt, _b, scale=80.0, detail=2.0, strength=0.02, distance=0.001)

MAT_PLATE, _nt, _b = new_mat("Plate_White", (0.80, 0.80, 0.76), 0.0, 0.45)
noise_bump(_nt, _b, scale=30.0, detail=2.0, strength=0.03, distance=0.001)


# ---------------------------------------------------------------------------
# Mesh helpers
# ---------------------------------------------------------------------------
def mesh_from(name, verts, faces, mat, recalc=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        uv = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for l in f.loops:
                co = l.vert.co
                l[uv].uv = (co.x * 0.5, co.y * 0.5 + co.z * 0.35)
        bm.to_mesh(me)
        bm.free()
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def loft(name, sections, mat, closed=False, cap_start=True, cap_end=True):
    """Skin a list of equal-length rings. closed=True wraps sections (lathe)."""
    n = len(sections)
    m = len(sections[0])
    verts = [p for sec in sections for p in sec]
    faces = []
    lim = n if closed else n - 1
    for i in range(lim):
        a = i * m
        b = ((i + 1) % n) * m
        for j in range(m):
            j2 = (j + 1) % m
            faces.append((a + j, a + j2, b + j2, b + j))
    if not closed:
        if cap_start:
            faces.append(tuple(range(m - 1, -1, -1)))
        if cap_end:
            faces.append(tuple((n - 1) * m + j for j in range(m)))
    return mesh_from(name, verts, faces, mat)


def extrude_prism(name, pts, plane, a0, a1, mat):
    def P(p, a):
        if plane == "xy":
            return (p[0], p[1], a)
        if plane == "xz":
            return (p[0], a, p[1])
        return (a, p[0], p[1])
    r0 = [P(p, a0) for p in pts]
    r1 = [P(p, a1) for p in pts]
    return loft(name, [r0, r1], mat, closed=False, cap_start=True, cap_end=True)


def revolve_y(name, cx, cy, cz, profile, segs, mat, side=1.0):
    side = 1.0 if side >= 0 else -1.0
    sections = []
    for k in range(segs):
        a = 2.0 * pi * k / segs
        ca, sa = cos(a), sin(a)
        ring = [(cx + r * ca, cy + side * dy, cz + r * sa) for (r, dy) in profile]
        sections.append(ring)
    return loft(name, sections, mat, closed=True)


def add_box(name, center, size, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    ob.scale = size
    ob.rotation_euler = rot
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return ob


def add_cyl(name, center, radius, depth, axis, mat, vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius,
                                        depth=depth, location=center)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    if axis == "Y":
        ob.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    elif axis == "X":
        ob.rotation_euler = (0.0, math.pi / 2.0, 0.0)
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return ob


def swept_plate(name, outline, zfun, thick, mat):
    top = [(x, y, zfun(x, y) + thick * 0.5) for (x, y) in outline]
    bot = [(x, y, zfun(x, y) - thick * 0.5) for (x, y) in outline]
    return loft(name, [bot, top], mat, closed=False, cap_start=True, cap_end=True)


# ---------------------------------------------------------------------------
# Body hull — lofted cross sections, +X = front, ground at z = 0
#   station: (x, half_width, z_bottom, z_shoulder, z_top, top_flat_halfwidth)
# ---------------------------------------------------------------------------
HULL_STATIONS = [
    (2.30, 0.300, 0.360, 0.450, 0.430, 0.140),   # nose tip
    (2.26, 0.580, 0.270, 0.490, 0.470, 0.340),
    (2.14, 0.790, 0.200, 0.545, 0.525, 0.480),
    (1.98, 0.905, 0.160, 0.625, 0.575, 0.560),
    (1.78, 0.960, 0.150, 0.715, 0.645, 0.560),
    (1.60, 0.978, 0.140, 0.765, 0.685, 0.570),
    (1.38, 0.982, 0.140, 0.795, 0.705, 0.580),   # front axle
    (1.16, 0.972, 0.140, 0.782, 0.708, 0.580),
    (0.98, 0.955, 0.140, 0.755, 0.710, 0.620),
    (0.82, 0.945, 0.140, 0.742, 0.715, 0.660),   # cowl
    (0.55, 0.938, 0.140, 0.732, 0.722, 0.680),
    (0.10, 0.938, 0.140, 0.735, 0.730, 0.680),
    (-0.35, 0.948, 0.140, 0.750, 0.745, 0.660),
    (-0.75, 0.972, 0.150, 0.785, 0.775, 0.640),
    (-1.05, 0.996, 0.160, 0.815, 0.800, 0.620),
    (-1.34, 1.002, 0.160, 0.830, 0.805, 0.600),  # rear axle
    (-1.60, 0.992, 0.170, 0.825, 0.795, 0.600),
    (-1.85, 0.958, 0.190, 0.805, 0.775, 0.600),
    (-2.08, 0.900, 0.220, 0.780, 0.755, 0.560),
    (-2.22, 0.800, 0.240, 0.735, 0.720, 0.500),
    (-2.30, 0.690, 0.280, 0.675, 0.665, 0.420),
    (-2.33, 0.610, 0.300, 0.635, 0.630, 0.360),
    (-2.35, 0.550, 0.320, 0.590, 0.590, 0.300),  # tail face
]


def body_ring(x, hw, zb, zs, zt, tw):
    zm = zb + 0.55 * (zs - zb)
    zu = zb + 0.82 * (zs - zb)
    ze = tw + 0.42 * (hw - tw)
    right = [
        (0.55 * hw, zb),
        (0.90 * hw, zb + 0.012),
        (0.985 * hw, zb + 0.40 * (zs - zb)),
        (1.000 * hw, zm),
        (0.985 * hw, zu),
        (0.88 * hw, zs),
        (ze, zs - 0.015),
        (tw, zt),
        (0.50 * tw, zt + 0.012),
        (0.0, zt + 0.022),
    ]
    ring = right + [(-y, z) for (y, z) in reversed(right[:-1])]
    return [(x, y, z) for (y, z) in ring]


hull = loft("Body_Hull", [body_ring(*st) for st in HULL_STATIONS], MAT_PAINT)


# ---------------------------------------------------------------------------
# Wheel arch cut-outs (boolean wheel wells), then delete the cutters
# ---------------------------------------------------------------------------
ARCHES = [
    ("FL", 1.38, 0.820, 0.335, 0.405, 1.0),
    ("FR", 1.38, -0.820, 0.335, 0.405, -1.0),
    ("RL", -1.34, 0.822, 0.350, 0.400, 1.0),
    ("RR", -1.34, -0.822, 0.350, 0.400, -1.0),
]
for _tag, _ax, _ay, _az, _ar, _side in ARCHES:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64, radius=_ar, depth=0.72,
        location=(_ax, 1.0 * _side * 0.96, _az),
        rotation=(math.pi / 2.0, 0.0, 0.0))
    _cutter = bpy.context.active_object
    _mod = hull.modifiers.new("ArchCut_%s" % _tag, "BOOLEAN")
    _mod.operation = "DIFFERENCE"
    _mod.object = _cutter
    try:
        _mod.solver = "EXACT"
    except Exception:
        ...  # optional: missing Blender API property is not an error
    for _o in list(bpy.context.selected_objects):
        _o.select_set(False)
    hull.select_set(True)
    bpy.context.view_layer.objects.active = hull
    bpy.ops.object.modifier_apply(modifier=_mod.name)
    bpy.data.objects.remove(_cutter, do_unlink=True)


# ---------------------------------------------------------------------------
# Ray-cast queries on the finished hull (conforming parts never float)
# ---------------------------------------------------------------------------
def surf_abs_y(x, z, side):
    side = 1.0 if side >= 0 else -1.0
    ok, loc, nrm, idx = hull.ray_cast((x, 3.0 * side, z), (0.0, -side, 0.0), distance=6.0)
    return abs(loc.y) if ok else 0.90


def surf_hit_z(x, y):
    ok, loc, nrm, idx = hull.ray_cast((x, y, 3.0), (0.0, 0.0, -1.0), distance=6.0)
    return loc.z if ok else None


def surf_back_x(y, z):
    ok, loc, nrm, idx = hull.ray_cast((-4.5, y, z), (1.0, 0.0, 0.0), distance=9.0)
    return loc.x if ok else -2.33


# ---------------------------------------------------------------------------
# Glass canopy (one loft: glass everywhere, body-colour roof panel on top)
# ---------------------------------------------------------------------------
CANOPY_STATIONS = [
    # x,    hw,    zt,    tw
    (0.96, 0.560, 0.735, 0.460),
    (0.74, 0.600, 0.845, 0.450),
    (0.44, 0.615, 0.990, 0.440),
    (0.14, 0.620, 1.105, 0.420),
    (-0.22, 0.620, 1.152, 0.420),
    (-0.56, 0.605, 1.112, 0.420),
    (-0.88, 0.580, 0.965, 0.440),
    (-1.16, 0.530, 0.845, 0.460),
    (-1.36, 0.470, 0.790, 0.380),
]


def canopy_ring(x, hw, zt, tw, zb=0.655):
    right = [
        (0.55 * hw, zb),
        (0.86 * hw, zb + 0.52 * (zt - zb)),
        (tw + 0.30 * (hw - tw), zt - 0.045),
        (tw, zt - 0.018),
        (0.50 * tw, zt + 0.008),
        (0.0, zt + 0.014),
    ]
    ring = right + [(-y, z) for (y, z) in reversed(right[:-1])]
    return [(x, y, z) for (y, z) in ring]


canopy = loft("Cabin_Canopy", [canopy_ring(*st) for st in CANOPY_STATIONS], MAT_GLASS)
canopy.data.materials.append(MAT_PAINT)
for _p in canopy.data.polygons:
    _c = _p.center
    if -1.00 < _c.x < 0.45 and abs(_c.y) < 0.55 and _c.z > 0.90:
        _p.material_index = 1

# low shark fin antenna on the roof
extrude_prism("Roof_Fin", [(-0.44, 1.080), (-0.47, 1.160),
                           (-0.58, 1.172), (-0.61, 1.080)],
              "xz", -0.018, 0.018, MAT_PAINT)

# Ichki salon: panel (dashboard) va ikki kirsilu (kamera orqali shisha orqali ko'rinadi).
add_box("Dashboard", (0.82, 0.0, 0.80), (0.14, 1.10, 0.18), MAT_GLOSS)
add_box("Seat_L", (0.15, 0.30, 0.86), (0.30, 0.10, 0.26), MAT_GLOSS)
add_box("Seat_R", (0.15, -0.30, 0.86), (0.30, 0.10, 0.26), MAT_GLOSS)
add_box("Steering_Wheel", (0.90, 0.0, 0.86), (0.010, 0.13, 0.09), MAT_PLASTIC)


# ---------------------------------------------------------------------------
# Carbon arch lips — swept bead that follows the fender surface around each arch
# ---------------------------------------------------------------------------
def build_arch_lip(name, ax, az, ar, side):
    side = 1.0 if side >= 0 else -1.0
    a0, a1, steps = radians(-14.0), radians(194.0), 26
    r_in, r_out = ar - 0.006, ar + 0.048
    sections = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        ca, sa = cos(a), sin(a)
        ys = surf_abs_y(ax + (ar + 0.022) * ca, az + (ar + 0.022) * sa, side)
        sections.append([
            (ax + r_in * ca, side * (ys - 0.055), az + r_in * sa),
            (ax + r_out * ca, side * (ys - 0.055), az + r_out * sa),
            (ax + r_out * ca, side * (ys + 0.032), az + r_out * sa),
            (ax + r_in * ca, side * (ys + 0.032), az + r_in * sa),
        ])
    return loft(name, sections, MAT_CARBON, closed=False, cap_start=True, cap_end=True)


for _tag, _ax, _ay, _az, _ar, _side in ARCHES:
    build_arch_lip("Arch_Lip_%s" % _tag, _ax, _az, _ar, _side)


# ---------------------------------------------------------------------------
# Side skirts — swept blade conforming to the sill (ray-cast along the door)
# ---------------------------------------------------------------------------
SKIRT_PROFILE = [(-0.045, 0.225), (0.030, 0.225), (0.054, 0.150),
                 (0.044, 0.112), (-0.030, 0.112)]


def build_skirt(side):
    side = 1.0 if side >= 0 else -1.0
    xs = [-0.92 + (0.97 + 0.92) * i / 16.0 for i in range(17)]
    sections = []
    for x in xs:
        ys = surf_abs_y(x, 0.19, side)
        sections.append([(x, side * (ys + dy), z) for (dy, z) in SKIRT_PROFILE])
    return loft("Side_Skirt_L" if side > 0 else "Side_Skirt_R", sections,
                MAT_CARBON, closed=False, cap_start=True, cap_end=True)


build_skirt(1.0)
build_skirt(-1.0)


# ---------------------------------------------------------------------------
# Front splitter (sculpted plan outline), end fences and support rods
# ---------------------------------------------------------------------------
SPLITTER_OUTLINE = [
    (1.96, 0.945), (2.06, 0.905), (2.15, 0.845), (2.23, 0.755),
    (2.31, 0.600), (2.38, 0.420), (2.42, 0.220),
    (2.42, -0.220), (2.38, -0.420), (2.31, -0.600), (2.23, -0.755),
    (2.15, -0.845), (2.06, -0.905), (1.96, -0.945),
]
extrude_prism("Front_Splitter", SPLITTER_OUTLINE, "xy", 0.148, 0.188, MAT_CARBON)

extrude_prism("Splitter_Fin_L",
              [(1.97, 0.925), (2.07, 0.888), (2.09, 0.900), (1.99, 0.938)],
              "xy", 0.148, 0.265, MAT_CARBON)
extrude_prism("Splitter_Fin_R",
              [(1.97, -0.938), (2.09, -0.900), (2.07, -0.888), (1.99, -0.925)],
              "xy", 0.148, 0.265, MAT_CARBON)

add_cyl("Splitter_Rod_L", (2.235, 0.40, 0.235), 0.011, 0.19, "Z", MAT_CARBON, vertices=12)
add_cyl("Splitter_Rod_R", (2.235, -0.40, 0.235), 0.011, 0.19, "Z", MAT_CARBON, vertices=12)

# bumper canards (tilted dive planes)
for _s in (1.0, -1.0):
    _out = [(1.70, 0.64), (1.78, 0.70), (1.84, 0.76), (1.90, 0.80),
             (1.92, 0.84), (1.86, 0.85), (1.78, 0.83), (1.72, 0.78)]
    if _s < 0:
        _out = [(x, -y) for (x, y) in _out]
    swept_plate("Canard_L" if _s > 0 else "Canard_R", _out,
                lambda x, y: 0.290 - 0.115 * (abs(y) - 0.80) + 0.02 * (x - 2.0),
                0.016, MAT_CARBON)


# ---------------------------------------------------------------------------
# Front grille (panel + horizontal slats) and bumper side intakes
# ---------------------------------------------------------------------------
add_box("Grille_Panel", (2.31, 0.0, 0.435), (0.095, 0.78, 0.175), MAT_PLASTIC)
for _i, _z in enumerate((0.355, 0.405, 0.455)):
    add_box("Grille_Slat_%d" % (_i + 1), (2.340, 0.0, _z), (0.030, 0.70, 0.020),
            MAT_RIM_DARK)


def build_bumper_intake(side):
    side = 1.0 if side >= 0 else -1.0
    xs = [2.03, 2.07, 2.11, 2.15, 2.19]
    zb_l = [0.285, 0.292, 0.302, 0.318, 0.335]
    zt_l = [0.450, 0.440, 0.425, 0.408, 0.392]
    sections = []
    for i, x in enumerate(xs):
        ys = surf_abs_y(x, 0.36, side)
        sections.append([
            (x, side * (ys - 0.050), zb_l[i]),
            (x, side * (ys + 0.028), zb_l[i]),
            (x, side * (ys + 0.040), zt_l[i]),
            (x, side * (ys - 0.050), zt_l[i]),
        ])
    return loft("Bumper_Intake_L" if side > 0 else "Bumper_Intake_R", sections,
                MAT_PLASTIC, closed=False, cap_start=True, cap_end=True)


def build_bumper_slat(name, side, zc):
    side = 1.0 if side >= 0 else -1.0
    sections = []
    for x in (2.05, 2.10, 2.15):
        ys = surf_abs_y(x, 0.36, side)
        sections.append([
            (x, side * (ys + 0.012), zc - 0.007),
            (x, side * (ys + 0.058), zc - 0.007),
            (x, side * (ys + 0.065), zc + 0.007),
            (x, side * (ys + 0.012), zc + 0.007),
        ])
    return loft(name, sections, MAT_RIM_DARK, closed=False, cap_start=True, cap_end=True)


for _s in (1.0, -1.0):
    _tg = "L" if _s > 0 else "R"
    build_bumper_intake(_s)
    build_bumper_slat("Bumper_Slat_%s1" % _tg, _s, 0.347)
    build_bumper_slat("Bumper_Slat_%s2" % _tg, _s, 0.397)


# ---------------------------------------------------------------------------
# Hood vents (two dark slots following the hood crown)
# ---------------------------------------------------------------------------
def build_hood_vent(side):
    side = 1.0 if side >= 0 else -1.0
    yc = 0.20
    sections = []
    for x in (1.56, 1.64, 1.72, 1.80):
        zc = surf_hit_z(x, side * yc)
        if zc is None:
            zc = 0.69
        sections.append([
            (x, side * (yc - 0.055), zc - 0.015),
            (x, side * (yc + 0.055), zc - 0.015),
            (x, side * (yc + 0.055), zc - 0.055),
            (x, side * (yc - 0.055), zc - 0.055),
        ])
    return loft("Hood_Vent_L" if side > 0 else "Hood_Vent_R", sections,
                MAT_PLASTIC, closed=False, cap_start=True, cap_end=True)


build_hood_vent(1.0)
build_hood_vent(-1.0)


# ---------------------------------------------------------------------------
# Headlights — gloss-black housing conforming to the fender corner,
# two LED blades set into it
# ---------------------------------------------------------------------------
HL_XS = [1.88, 1.95, 2.01, 2.07, 2.12, 2.15]
HL_YS = [0.42, 0.52, 0.62, 0.70, 0.77]


def build_headlight_housing(side):
    side = 1.0 if side >= 0 else -1.0
    sections = []
    for x in HL_XS:
        top, bot = [], []
        for ya in HL_YS:
            zc = surf_hit_z(x, side * ya)
            if zc is None:
                zc = 0.55
            top.append((x, side * ya, zc + 0.013))
            bot.append((x, side * ya, zc - 0.036))
        sections.append(top + list(reversed(bot)))
    return loft("Headlight_Housing_L" if side > 0 else "Headlight_Housing_R",
                sections, MAT_GLOSS, closed=False, cap_start=True, cap_end=True)


def build_led_strip(name, side, y0, y1, xs):
    side = 1.0 if side >= 0 else -1.0
    sections = []
    for x in xs:
        z0 = surf_hit_z(x, side * y0)
        z1 = surf_hit_z(x, side * y1)
        if z0 is None:
            z0 = 0.56
        if z1 is None:
            z1 = 0.56
        sections.append([
            (x, side * y0, z0 + 0.024),
            (x, side * y1, z1 + 0.024),
            (x, side * y1, z1 - 0.004),
            (x, side * y0, z0 - 0.004),
        ])
    return loft(name, sections, MAT_LED, closed=False, cap_start=True, cap_end=True)


for _s in (1.0, -1.0):
    _tg = "L" if _s > 0 else "R"
    build_headlight_housing(_s)
    build_led_strip("Headlight_LED_%s1" % _tg, _s, 0.465, 0.525, (1.93, 1.99, 2.05, 2.105))
    build_led_strip("Headlight_LED_%s2" % _tg, _s, 0.585, 0.635, (1.94, 1.99, 2.04, 2.085))


# ---------------------------------------------------------------------------
# Rear fascia: curved light bar, end hooks, dark panel, licence plate
# ---------------------------------------------------------------------------
def build_taillight_bar():
    sections = []
    ys = [-0.50 + 1.0 * i / 20.0 for i in range(21)]
    for y in ys:
        x = surf_back_x(y, 0.575)
        sections.append([
            (x - 0.060, y, 0.552),
            (x + 0.030, y, 0.552),
            (x + 0.030, y, 0.600),
            (x - 0.060, y, 0.600),
        ])
    return loft("Taillight_Bar", sections, MAT_TAIL, closed=False,
                cap_start=True, cap_end=True)


build_taillight_bar()

for _s in (1.0, -1.0):
    _y0, _y1 = 0.500 * _s, 0.544 * _s
    _x = surf_back_x(0.50 * _s, 0.52)
    _sec = [[
        (_x - 0.060, 0.50 * _s, 0.430), (_x + 0.030, 0.50 * _s, 0.430),
        (_x + 0.030, 0.50 * _s, 0.600), (_x - 0.060, 0.50 * _s, 0.600),
    ], [
        (_x - 0.060, 0.544 * _s, 0.430), (_x + 0.030, 0.544 * _s, 0.430),
        (_x + 0.030, 0.544 * _s, 0.600), (_x - 0.060, 0.544 * _s, 0.600),
    ]]
    loft("Taillight_Hook_L" if _s > 0 else "Taillight_Hook_R", _sec, MAT_TAIL,
         closed=False, cap_start=True, cap_end=True)


def build_rear_panel():
    sections = []
    ys = [-0.52 + 1.04 * i / 14.0 for i in range(15)]
    for y in ys:
        x = surf_back_x(y, 0.44)
        sections.append([
            (x - 0.070, y, 0.360),
            (x + 0.028, y, 0.360),
            (x + 0.028, y, 0.535),
            (x - 0.070, y, 0.535),
        ])
    return loft("Rear_Panel", sections, MAT_PLASTIC, closed=False,
                cap_start=True, cap_end=True)


build_rear_panel()
_xp = surf_back_x(0.0, 0.468)
add_box("License_Plate", (_xp + 0.036, 0.0, 0.468), (0.014, 0.36, 0.10), MAT_PLATE)

# exhaust tips + dark bores
for _s in (1.0, -1.0):
    _tg = "L" if _s > 0 else "R"
    add_cyl("Exhaust_%s" % _tg, (-2.360, 0.23 * _s, 0.378), 0.058, 0.17, "X", MAT_CHROME)
    add_cyl("Exhaust_Bore_%s" % _tg, (-2.443, 0.23 * _s, 0.378), 0.046, 0.030, "X",
            MAT_PLASTIC, vertices=18)


# ---------------------------------------------------------------------------
# Rear diffuser + strakes, engine deck vents
# ---------------------------------------------------------------------------
extrude_prism("Rear_Diffuser",
              [(-1.92, 0.162), (-2.06, 0.178), (-2.40, 0.292),
               (-2.40, 0.352), (-2.06, 0.238), (-1.92, 0.222)],
              "xz", -0.72, 0.72, MAT_CARBON)

DIFF_FIN = [(-2.01, 0.135), (-2.41, 0.252), (-2.41, 0.335), (-2.01, 0.214)]
for _i, _fy in enumerate((-0.56, -0.34, -0.12, 0.12, 0.34, 0.56)):
    extrude_prism("Diffuser_Fin_%d" % (_i + 1), DIFF_FIN, "xz",
                  _fy - 0.012, _fy + 0.012, MAT_CARBON)

add_box("Engine_Vent_Panel", (-1.70, 0.0, 0.805), (0.46, 0.82, 0.030),
        MAT_PLASTIC, rot=(0.0, radians(-4.0), 0.0))
for _i, _lx in enumerate((-1.52, -1.64, -1.76, -1.88)):
    _lz = 0.768 + (_lx + 1.70) * 0.040 + 0.025
    add_box("Engine_Louver_%d" % (_i + 1), (_lx, 0.0, _lz), (0.070, 0.72, 0.028),
            MAT_CARBON, rot=(0.0, radians(16.0), 0.0))


# ---------------------------------------------------------------------------
# Rear wing: cambered blade, endplates, struts (leaning swan-neck)
# ---------------------------------------------------------------------------
WING_PROFILE = [
    (-1.94, 1.085), (-1.99, 1.107), (-2.08, 1.140), (-2.20, 1.160),
    (-2.31, 1.166), (-2.34, 1.158), (-2.31, 1.144), (-2.20, 1.126),
    (-2.08, 1.106), (-1.99, 1.082),
]
extrude_prism("Rear_Wing", WING_PROFILE, "xz", -0.865, 0.865, MAT_CARBON)

ENDPLATE = [(-1.90, 1.030), (-1.88, 1.125), (-2.00, 1.190), (-2.27, 1.200),
            (-2.39, 1.150), (-2.40, 1.070), (-2.27, 1.005), (-2.06, 1.000)]
extrude_prism("Wing_Endplate_L", ENDPLATE, "xz", 0.858, 0.884, MAT_CARBON)
extrude_prism("Wing_Endplate_R", ENDPLATE, "xz", -0.884, -0.858, MAT_CARBON)

add_box("Wing_Strut_L", (-2.085, 0.44, 0.935), (0.11, 0.042, 0.42),
        MAT_CARBON, rot=(0.0, radians(-10.0), 0.0))
add_box("Wing_Strut_R", (-2.085, -0.44, 0.935), (0.11, 0.042, 0.42),
        MAT_CARBON, rot=(0.0, radians(-10.0), 0.0))


# ---------------------------------------------------------------------------
# Side intakes (conforming dark scoops + strakes) ahead of the rear arch
# ---------------------------------------------------------------------------
def build_side_intake(side):
    side = 1.0 if side >= 0 else -1.0
    sections = []
    for x in (-0.60, -0.69, -0.78, -0.87, -0.95):
        ys = surf_abs_y(x, 0.58, side)
        sections.append([
            (x, side * (ys - 0.060), 0.470),
            (x, side * (ys + 0.036), 0.470),
            (x, side * (ys + 0.046), 0.710),
            (x, side * (ys - 0.060), 0.710),
        ])
    return loft("Side_Intake_L" if side > 0 else "Side_Intake_R", sections,
                MAT_PLASTIC, closed=False, cap_start=True, cap_end=True)


def build_intake_strake(name, side, zc):
    side = 1.0 if side >= 0 else -1.0
    sections = []
    for x in (-0.63, -0.72, -0.81, -0.90):
        ys = surf_abs_y(x, 0.58, side)
        sections.append([
            (x, side * (ys + 0.020), zc - 0.008),
            (x, side * (ys + 0.066), zc - 0.008),
            (x, side * (ys + 0.072), zc + 0.008),
            (x, side * (ys + 0.020), zc + 0.008),
        ])
    return loft(name, sections, MAT_CARBON, closed=False, cap_start=True, cap_end=True)


for _s in (1.0, -1.0):
    _tg = "L" if _s > 0 else "R"
    build_side_intake(_s)
    build_intake_strake("Intake_Strake_%s1" % _tg, _s, 0.545)
    build_intake_strake("Intake_Strake_%s2" % _tg, _s, 0.640)


# ---------------------------------------------------------------------------
# Door mirrors — stalk buried in the shoulder, pod + glass overlapping stalk
# ---------------------------------------------------------------------------
for _s in (1.0, -1.0):
    _tg = "L" if _s > 0 else "R"
    add_box("Mirror_Stalk_%s" % _tg, (0.660, 0.85 * _s, 0.738), (0.072, 0.260, 0.034),
            MAT_GLOSS)
    add_box("Mirror_Pod_%s" % _tg, (0.730, 1.015 * _s, 0.790), (0.105, 0.095, 0.072),
            MAT_GLOSS)
    add_box("Mirror_Glass_%s" % _tg, (0.808, 1.015 * _s, 0.790), (0.009, 0.075, 0.045),
            MAT_GLASS)


# ---------------------------------------------------------------------------
# Wheels: lathe tire (shoulders + 2 circumferential grooves), rim barrel,
# lip ring, 10-spoke alloy spider, hub/cap, brake disc, yellow caliper
# ---------------------------------------------------------------------------
def tire_profile(R, W, bead):
    h = W * 0.5
    return [
        (bead, -h + 0.020),
        (bead + 0.030, -h + 0.003),
        (R - 0.025, -h + 0.010),
        (R - 0.022, -h + 0.034),
        (R - 0.004, -h + 0.062),
        (R - 0.013, -h * 0.42),
        (R - 0.001, -h * 0.26),
        (R, 0.0),
        (R - 0.001, h * 0.26),
        (R - 0.013, h * 0.42),
        (R - 0.004, h - 0.062),
        (R - 0.022, h - 0.034),
        (R - 0.025, h - 0.010),
        (bead + 0.030, h - 0.003),
        (bead, h - 0.020),
        (bead - 0.012, h - 0.070),
        (bead - 0.012, -h + 0.070),
    ]


def build_spokes(name, cx, cy, cz, side, y_face, r1, mat):
    r0 = 0.055
    yb = y_face - 0.078
    yf = y_face - 0.020
    verts, faces = [], []
    for k in range(5):
        base = 90.0 + 72.0 * k
        for sgn in (-1.0, 1.0):
            phi = radians(base + sgn * 8.5)
            d0, d1 = radians(7.5), radians(4.8)
            quad = [(r0, phi - d0), (r0, phi + d0), (r1, phi + d1), (r1, phi - d1)]
            pts = [(cx + r * cos(a), cz + r * sin(a)) for (r, a) in quad]
            bi = len(verts)
            for (px, pz) in pts:
                verts.append((px, cy + side * yb, pz))
            for (px, pz) in pts:
                verts.append((px, cy + side * yf, pz))
            faces += [
                (bi, bi + 1, bi + 2, bi + 3),
                (bi + 4, bi + 7, bi + 6, bi + 5),
                (bi, bi + 4, bi + 5, bi + 1),
                (bi + 1, bi + 5, bi + 6, bi + 2),
                (bi + 2, bi + 6, bi + 7, bi + 3),
                (bi + 3, bi + 7, bi + 4, bi),
            ]
    return mesh_from(name, verts, faces, mat)


def build_caliper(name, cx, cy, cz, side, y_disc, r0, r1, ang0, ang1, steps=6):
    y0 = y_disc - 0.034
    y1 = y_disc + 0.024
    sections = []
    for i in range(steps + 1):
        a = radians(ang0 + (ang1 - ang0) * i / steps)
        ca, sa = cos(a), sin(a)
        sections.append([
            (cx + r0 * ca, cy + side * y0, cz + r0 * sa),
            (cx + r1 * ca, cy + side * y0, cz + r1 * sa),
            (cx + r1 * ca, cy + side * y1, cz + r1 * sa),
            (cx + r0 * ca, cy + side * y1, cz + r0 * sa),
        ])
    return loft(name, sections, MAT_CALIPER, closed=False, cap_start=True, cap_end=True)


def build_wheel(tag, wx, wy, R, W, bead, side):
    wz = R
    h = W * 0.5
    y_face = h - 0.022
    y_back = -(h - 0.020)
    rb = bead + 0.002

    revolve_y("Tire_%s" % tag, wx, wy, wz, tire_profile(R, W, bead), 32,
              MAT_RUBBER, side)

    barrel = [(rb - 0.014, y_back), (rb, y_back), (rb, y_face), (rb - 0.014, y_face)]
    revolve_y("Rim_Barrel_%s" % tag, wx, wy, wz, barrel, 32, MAT_RIM_DARK, side)

    lip = [(rb + 0.001 + 0.011 * cos(2 * pi * k / 8),
            y_face + 0.004 + 0.011 * sin(2 * pi * k / 8)) for k in range(8)]
    revolve_y("Rim_Lip_%s" % tag, wx, wy, wz, lip, 32, MAT_RIM, side)

    build_spokes("Spokes_%s" % tag, wx, wy, wz, side, y_face, rb - 0.008, MAT_RIM)

    hub = [(0.002, y_face - 0.110), (0.064, y_face - 0.110),
           (0.064, y_face - 0.030), (0.050, y_face - 0.018),
           (0.002, y_face - 0.018)]
    revolve_y("Hub_%s" % tag, wx, wy, wz, hub, 24, MAT_RIM, side)

    cap = [(0.002, y_face - 0.040), (0.028, y_face - 0.040),
           (0.026, y_face - 0.004), (0.002, y_face - 0.004)]
    revolve_y("Hub_Cap_%s" % tag, wx, wy, wz, cap, 16, MAT_PLASTIC, side)

    y_disc = y_face - 0.095
    disc = [(0.062, y_disc - 0.013), (0.198, y_disc - 0.013),
            (0.198, y_disc + 0.013), (0.062, y_disc + 0.013)]
    revolve_y("Brake_Disc_%s" % tag, wx, wy, wz, disc, 32, MAT_STEEL, side)

    build_caliper("Caliper_%s" % tag, wx, wy, wz, side, y_disc,
                  0.148, 0.212, 118.0, 168.0)


WHEELS = [
    # tag, x, y, R, W, bead, side
    ("FL", 1.38, 0.820, 0.335, 0.250, 0.248, 1.0),
    ("FR", 1.38, -0.820, 0.335, 0.250, 0.248, -1.0),
    ("RL", -1.34, 0.822, 0.350, 0.315, 0.256, 1.0),
    ("RR", -1.34, -0.822, 0.350, 0.315, 0.256, -1.0),
]
for _tag, _wx, _wy, _R, _W, _bead, _side in WHEELS:
    build_wheel(_tag, _wx, _wy, _R, _W, _bead, _side)


# Kamera: past, sport uslubi 3/4 rakrsidan (wrapper 0.5 to'ldirish tekshiruvidan o'tadi).
cd = bpy.data.cameras.new("Car Camera")
cd.lens = 50.0
cd.sensor_width = 36.0
cd.clip_start = 0.05
cd.clip_end = 1000.0
co = bpy.data.objects.new("Car Camera", cd)
co.location = (3.10, -3.90, 0.80)
tgt = Vector((0.0, 0.0, 0.70))
co.rotation_euler = (tgt - Vector(co.location)).to_track_quat("-Z", "Y").to_euler()
bpy.context.scene.collection.objects.link(co)
bpy.context.scene.camera = co

# 102: "bo'sh fon" nuqsoni — world fonga qora-ko'k gradient rang beramiz.
_world = bpy.context.scene.world
if _world is None:
    _world = bpy.data.worlds.new("CarWorld")
    bpy.context.scene.world = _world
_world.use_nodes = True
_bg = _world.node_tree.nodes.get("Background")
if _bg is None:
    _bg = next((n for n in _world.node_tree.nodes if n.type == "BACKGROUND"), None)
if _bg is not None:
    _bg.inputs[0].default_value = (0.06, 0.07, 0.09, 1.0)
    _bg.inputs[1].default_value = 1.2

# Wrapper default yorug'ligini o'chirib, sport kupe uchun kontrastli kontakt soyalari o'rnatamiz.
for _o in list(bpy.context.scene.objects):
    if _o.type == "LIGHT":
        bpy.data.objects.remove(_o, do_unlink=True)
        bpy.data.lights.remove(_o.data, do_unlink=True)

def _new_light(name, ltype, loc=None, dir_=None, energy=1000.0, size=3.0,
               angle_deg=0.8, color=(1.0, 0.93, 0.88)):
    ld = bpy.data.lights.new(name, ltype)
    ld.energy = energy
    if ltype == "SUN":
        ld.angle = math.radians(angle_deg)
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc or (0.0, 0.0, 10.0)
        if dir_ is None:
            dir_ = (-loc[0], -loc[1], -loc[2])
        d = Vector(dir_).to_track_quat("-Z", "Y").to_euler()
        lo.rotation_euler = d
    else:
        ld.shape = "SQUARE"
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc or (0.0, 0.0, 5.0)
        if dir_:
            d = Vector(dir_) - Vector(lo.location)
            d.normalize()
            lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(lo)
    return lo

_new_light("Sun Key", "SUN", loc=(4.0, -4.0, 3.0), dir_=(-4.0, 4.0, -3.0),
           energy=400.0, angle_deg=2.2, color=(1.0, 0.93, 0.88))
_new_light("Sky Fill Right", "AREA", loc=(12.0, -14.0, 4.0),
           dir_=(0.0, 0.0, 0.0), energy=650.0, size=7.0,
           color=(0.86, 0.93, 1.0))
_new_light("Warm Rim Back", "AREA", loc=(-2.0, 8.0, 5.0),
           dir_=(0.0, 0.0, 0.0), energy=600.0, size=7.0,
           color=(1.0, 0.90, 0.78))

# Finishing pass (Bevel + Subdivision + smooth; wrapper calls it too)
nexus_finish()
