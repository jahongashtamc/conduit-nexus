# villa_spec.py — Modern hillside villa: pure geometry/look spec (no bpy imports).
# Shared by planner.py (framing / assembly pre-check) and villa.py (Blender build).
#
# Layout (metres, Z up, front facade faces -Y), camera on the +X / -Y three-quarter:
#   Main stucco volume     x[-7.0, 1.0]   y[-2.8, 3.4]    z[0.24, 3.56]
#   Glazed living pavilion x[1.0, 6.88]   y[-3.26, 3.48]  z[0.24, 3.42]
#   Carved upper storey    x[-5.6, 2.4]   y[-5.2, 3.4]    z[3.62, 6.66]
#       -> real recessed picture-window room (front) + reading room (right)
#   Travertine terrace, deep pool, loungers, layered planting, mature trees,
#   cypress row, distant hillside village, rolling ridges + cloud sky.

import math
import random

CAM = {"loc": (12.8, -18.0, 2.25), "target": (-0.5, -1.0, 3.5), "lens": 26.0, "sensor": 36.0}

LIGHTS = [
    {"name": "Sun Key", "type": "SUN", "dir": (-0.45, 0.80, -0.90),
     "energy": 5.2, "color": (1.0, 0.91, 0.78), "angle_deg": 1.2, "spec": 1.0},
    {"name": "Sky Fill Right", "type": "AREA", "loc": (15.0, -15.0, 11.0),
     "target": (0.0, 0.0, 3.0), "energy": 360.0, "size": 10.0,
     "color": (0.86, 0.93, 1.0), "spec": 0.12},
    {"name": "Sky Fill Left", "type": "AREA", "loc": (-13.0, -11.0, 7.5),
     "target": (-1.0, 0.0, 3.2), "energy": 110.0, "size": 11.0,
     "color": (0.84, 0.92, 1.0), "spec": 0.12},
    {"name": "Warm Rim Back", "type": "AREA", "loc": (-2.0, 13.0, 10.0),
     "target": (0.0, 1.0, 4.0), "energy": 300.0, "size": 7.0,
     "color": (1.0, 0.90, 0.78), "spec": 0.25},
    {"name": "Living Interior Glow", "type": "POINT", "loc": (3.5, 0.4, 2.72),
     "energy": 170.0, "color": (1.0, 0.72, 0.45), "radius": 0.55, "spec": 0.4},
    {"name": "Picture Room Glow", "type": "POINT", "loc": (0.15, -4.74, 5.78),
     "energy": 68.0, "color": (1.0, 0.74, 0.48), "radius": 0.35, "spec": 0.4},
    {"name": "Reading Room Glow", "type": "POINT", "loc": (1.96, -1.32, 5.88),
     "energy": 46.0, "color": (1.0, 0.78, 0.55), "radius": 0.30, "spec": 0.4},
]


# --------------------------------------------------------------------- window helpers
def _win(name, plane, sign, face, u0, u1, z0, z1, fw=0.07, mull=0, depth=0.10,
         backing=True, backing_mat="reveal", glass_mat="glass"):
    """Applied window unit on a flat wall face (for minor / non-carved windows)."""
    out = []
    n_in = face - sign * 0.02
    n_out = face + sign * depth
    nlo, nhi = min(n_in, n_out), max(n_in, n_out)

    def bx(a0, a1, c0, c1):
        if plane == 'Y':
            return (a0, a1, nlo, nhi, c0, c1)
        return (nlo, nhi, a0, a1, c0, c1)

    rails = [bx(u0, u0 + fw, z0, z1), bx(u1 - fw, u1, z0, z1),
             bx(u0, u1, z1 - fw, z1), bx(u0, u1, z0, z0 + fw)]
    for k in range(1, mull + 1):
        uc = u0 + (u1 - u0) * k / (mull + 1)
        rails.append(bx(uc - 0.025, uc + 0.025, z0 + fw - 0.01, z1 - fw + 0.01))
    out.append({"k": "joined", "name": name + " Frame", "boxes": rails, "mat": "anthracite", "fine": True})

    cn = face + sign * (depth - 0.05)
    gu0, gu1 = u0 + fw * 0.6, u1 - fw * 0.6
    gz0, gz1 = z0 + fw * 0.6, z1 - fw * 0.6
    if plane == 'Y':
        gb = (gu0, gu1, cn - 0.009, cn + 0.009, gz0, gz1)
    else:
        gb = (cn - 0.009, cn + 0.009, gu0, gu1, gz0, gz1)
    out.append({"k": "box", "name": name + " Glass", "b": gb, "mat": glass_mat, "fine": True})

    if backing:
        rn0, rn1 = face - sign * 0.016, face + sign * 0.006
        ru0, ru1 = u0 + fw * 0.5, u1 - fw * 0.5
        rz0, rz1 = z0 + fw * 0.5, z1 - fw * 0.5
        if plane == 'Y':
            rb = (ru0, ru1, min(rn0, rn1), max(rn0, rn1), rz0, rz1)
        else:
            rb = (min(rn0, rn1), max(rn0, rn1), ru0, ru1, rz0, rz1)
        out.append({"k": "box", "name": name + " Backing", "b": rb, "mat": backing_mat})
    return out


def _bay_win(name, axis, face, sign, u0, u1, z0, z1, fw=0.062, mull=0,
             proud=0.045, depth=0.135, glass_mat="glass"):
    """Recessed window set inside a real wall opening.

    axis 'Y': opening in a facade whose outward normal is along Y (u = x).
    axis 'X': opening in a side wall (u = y).
    The pane sits ~6 cm behind the facade plane so the reveals read as depth.
    """
    out = []
    n_out = face + sign * proud
    n_in = face - sign * depth
    nlo, nhi = min(n_in, n_out), max(n_in, n_out)

    def bx(a0, a1, c0, c1):
        if axis == 'Y':
            return (a0, a1, nlo, nhi, c0, c1)
        return (nlo, nhi, a0, a1, c0, c1)

    rails = [bx(u0, u0 + fw, z0, z1), bx(u1 - fw, u1, z0, z1),
             bx(u0, u1, z1 - fw, z1), bx(u0, u1, z0, z0 + fw)]
    for k in range(1, mull + 1):
        uc = u0 + (u1 - u0) * k / (mull + 1)
        rails.append(bx(uc - 0.024, uc + 0.024, z0 + fw - 0.008, z1 - fw + 0.008))
    out.append({"k": "joined", "name": name + " Frame", "boxes": rails, "mat": "anthracite", "fine": True})

    n_glass = face - sign * 0.062
    gu0, gu1 = u0 + fw * 0.72, u1 - fw * 0.72
    gz0, gz1 = z0 + fw * 0.72, z1 - fw * 0.72
    if axis == 'Y':
        gb = (gu0, gu1, n_glass - 0.008, n_glass + 0.008, gz0, gz1)
    else:
        gb = (n_glass - 0.008, n_glass + 0.008, gu0, gu1, gz0, gz1)
    out.append({"k": "box", "name": name + " Glass", "b": gb, "mat": glass_mat, "fine": True})
    return out


def _slats(name, face_y, x0, x1, z0, z1, mat="walnut", sw=0.07, gap=0.055,
           depth=0.105, embed=0.012):
    """Vertical timber slat screen mounted proud of a front wall (face_y)."""
    n = int((x1 - x0 + gap) / (sw + gap))
    total = n * sw + (n - 1) * gap
    start = x0 + ((x1 - x0) - total) / 2.0
    boxes = []
    for i in range(n):
        a = start + i * (sw + gap)
        boxes.append((a, a + sw, face_y - depth, face_y + embed, z0, z1))
    return {"k": "joined", "name": name, "boxes": boxes, "mat": mat, "fine": True}


def _curtain_y(name, x0, x1, y_front, z0, z1, folds=4, depth=0.05, mat="curtain"):
    """Curtain folds hanging behind a Y-axis window (inside room = +Y)."""
    w = (x1 - x0) / folds
    boxes = []
    for j in range(folds):
        a = x0 + j * w
        yf = y_front + (0.013 if j % 2 else 0.0)
        boxes.append((a + 0.004, a + w - 0.004, yf, yf + depth, z0, z1))
    return {"k": "joined", "name": name, "boxes": boxes, "mat": mat, "fine": True}


def _curtain_x(name, y0, y1, x_front, z0, z1, folds=4, depth=0.05, mat="curtain"):
    """Curtain folds hanging behind an X-axis window (inside room = -X)."""
    w = (y1 - y0) / folds
    boxes = []
    for j in range(folds):
        a = y0 + j * w
        xf = x_front - (0.013 if j % 2 else 0.0)
        boxes.append((xf - depth, xf, a + 0.004, a + w - 0.004, z0, z1))
    return {"k": "joined", "name": name, "boxes": boxes, "mat": mat, "fine": True}


# --------------------------------------------------------------------- trees / plants
def _tree(P, tag, x, y, height, spread, seed=1,
          mat_main="leaf_dark", mat_light="leaf_light"):
    """Mature broadleaf tree: trunk + branch limbs + smooth canopy cluster
    + smaller olive-light accent blobs + fine leaf clumps around the silhouette."""
    rnd = random.Random(seed)
    h = height
    S = spread
    zc = 0.735 * h
    trunk_top = (x + 0.10 * S, y - 0.04 * S, 0.55 * h)
    r0 = 0.050 * h + 0.04
    r1 = 0.55 * r0
    limbs = [((x, y, 0.0), trunk_top, r0, r1)]
    limb_targets = []
    main = [
        (0.00, 0.00, 0.735, 0.39, 0.37, 0.200),
        (0.33, 0.08, 0.690, 0.31, 0.29, 0.170),
        (-0.32, 0.10, 0.680, 0.32, 0.28, 0.170),
        (0.10, -0.28, 0.655, 0.30, 0.30, 0.160),
        (-0.10, 0.29, 0.775, 0.29, 0.29, 0.160),
        (0.18, 0.18, 0.855, 0.25, 0.25, 0.140),
        (-0.20, -0.14, 0.800, 0.26, 0.25, 0.140),
    ]
    blobs = []
    for i, (dx, dy, zf, rx, ry, rz) in enumerate(main):
        c = (x + dx * S, y + dy * S, zf * h)
        r = (rx * S * 0.86, ry * S * 0.86, rz * h)
        blobs.append((c, r))
        if i < 4:
            limb_targets.append(c)
    for j, tgt in enumerate(limb_targets):
        start_z = (0.30 + 0.045 * j) * h
        t = start_z / trunk_top[2]
        start = (x + (trunk_top[0] - x) * t, y + (trunk_top[1] - y) * t, start_z)
        mid = ((start[0] + tgt[0]) * 0.5, (start[1] + tgt[1]) * 0.5,
               (start[2] + tgt[2]) * 0.5 + 0.10 * h)
        limbs.append((start, mid, r1 * 0.78, r1 * 0.50))
        limbs.append((mid, (tgt[0], tgt[1], tgt[2] - 0.02 * h), r1 * 0.52, r1 * 0.20))

    # leaf clumps grow ON the canopy shells (detached sharmalar yo'q)
    for k in range(10):
        c0, r0 = blobs[rnd.randrange(len(main))]
        ang = rnd.random() * 6.28318
        off = (r0[0] * 0.80 * math.cos(ang), r0[1] * 0.85 * math.sin(ang),
               rnd.uniform(-0.30, 0.30) * r0[2] * 0.9)
        c = (c0[0] + off[0], c0[1] + off[1], c0[2] + off[2])
        rr = (r0[0] * rnd.uniform(0.18, 0.30), r0[1] * rnd.uniform(0.18, 0.30),
              r0[2] * rnd.uniform(0.15, 0.28))
        blobs.append((c, rr))

    P.append({"k": "clusters", "name": tag + " Foliage", "blobs": blobs, "mat": mat_main,
              "subdiv": 1, "lump": 0.11, "seed": seed})
    P.append({"k": "limbs", "name": tag + " Trunk", "limbs": limbs, "mat": "bark"})

    # olive-light accent clumps on the sunlit flank
    light = []
    for (dx, dy, zf, sx) in [(0.27, -0.18, 0.72, 0.25), (-0.24, 0.22, 0.78, 0.23),
                             (0.08, 0.10, 0.90, 0.20)]:
        light.append(((x + dx * S, y + dy * S, zf * h), (sx * S, sx * S * 0.9, sx * S * 0.72)))
    P.append({"k": "clusters", "name": tag + " Foliage Light", "blobs": light, "mat": mat_light,
              "subdiv": 1, "lump": 0.13, "seed": seed + 17})


def _cypress(P, tag, x, y, height, radius, seed=1, mat="cypress"):
    """Columnar cypress: slim trunk + 5 stacked, softly jittered foliage spindles."""
    rnd = random.Random(seed)
    h = height
    r = radius
    trunk_top = (x, y, 0.36 * h)
    P.append({"k": "limbs", "name": tag + " Trunk",
              "limbs": [((x, y, 0.0), trunk_top, 0.040 * h * 0.45 + 0.04, 0.035)], "mat": "bark"})
    blobs = []
    layers = [(0.34, 0.95, 0.78, 0.155), (0.52, 1.02, 0.90, 0.165),
              (0.68, 0.88, 0.80, 0.155), (0.82, 0.66, 0.62, 0.130),
              (0.93, 0.38, 0.38, 0.095)]
    for (zf, rf, rf2, rzf) in layers:
        jx = rnd.uniform(-0.12, 0.12) * r
        jy = rnd.uniform(-0.12, 0.12) * r
        blobs.append(((x + jx, y + jy, zf * h), (r * rf, r * rf2, h * rzf)))
    P.append({"k": "clusters", "name": tag + " Foliage", "blobs": blobs, "mat": mat,
              "subdiv": 1, "lump": 0.14, "seed": seed})


def _shrub(P, name, x, y, z, size, seed=1, mat="leaf_mid"):
    """Rounded multi-lobe garden shrub resting on the soil (z = soil level)."""
    rnd = random.Random(seed)
    s = size
    blobs = []
    for i in range(7):
        a = rnd.uniform(0.0, 6.2832)
        rad = rnd.uniform(0.0, 0.52) * s
        rr = rnd.uniform(0.34, 0.50) * s
        cz = z + rr * 0.78 + rnd.uniform(0.0, 0.18) * s
        blobs.append(((x + rad * math.cos(a), y + rad * math.sin(a), cz),
                      (rr, rr * rnd.uniform(0.85, 1.05), rr * 0.82)))
    blobs.append(((x, y, z + 0.48 * s), (0.52 * s, 0.52 * s, 0.46 * s)))
    P.append({"k": "clusters", "name": name, "blobs": blobs, "mat": mat,
              "subdiv": 2, "lump": 0.09, "seed": seed})


def _tuft(P, name, x, y, z, radius, height, count=16, seed=1, mat="grass_orn"):
    P.append({"k": "tuft", "name": name, "c": (x, y, z), "radius": radius,
              "height": height, "count": count, "seed": seed, "mat": mat})


def _lavender(P, tag, x, y, z, size=1.0, seed=1):
    """Lavender clump: grey-green mound + ring of stems with violet flower spikes."""
    rnd = random.Random(seed)
    s = size
    blobs = []
    for i in range(5):
        a = rnd.uniform(0.0, 6.2832)
        rad = rnd.uniform(0.05, 0.34) * s
        rr = rnd.uniform(0.24, 0.34) * s
        blobs.append(((x + rad * math.cos(a), y + rad * math.sin(a), z + rr * 0.62),
                      (rr, rr * rnd.uniform(0.9, 1.05), rr * 0.66)))
    P.append({"k": "clusters", "name": tag + " Mound", "blobs": blobs, "mat": "lav_leaf",
              "subdiv": 2, "lump": 0.10, "seed": seed})
    P.append({"k": "spikes", "name": tag + " Blooms", "c": (x, y, z + 0.05 * s),
              "radius": 0.46 * s, "height": 0.88 * s, "count": 26, "seed": seed + 3,
              "mat": "lav_stem", "mat_tip": "lav_flower"})


def _villa_on_hill(walls, roofs, windows, x, y, w, d, h, roof_h, windows_n=3, wing=True):
    """Distant hillside villa: cream boxes, terracotta gable roof, dark window holes."""
    x0, x1 = x - w * 0.5, x + w * 0.5
    y0, y1 = y - d * 0.5, y + d * 0.5
    walls.append((x0, x1, y0, y1, 0.0, h))
    roofs.append((x0 - 0.35, x1 + 0.35, y0 - 0.35, y1 + 0.35, h - 0.06, h + roof_h))
    yf = y0 - 0.015
    for k in range(windows_n):
        u = x0 + (x1 - x0) * (k + 0.5) / windows_n
        windows.append((u - 0.36, u + 0.36, yf - 0.03, yf + 0.04, h * 0.38, h * 0.84))
    if wing:
        wx0, wx1 = x1, x1 + w * 0.42
        wy0, wy1 = y + d * 0.10, y + d * 0.92
        wh = h * 0.74
        walls.append((wx0, wx1, wy0, wy1, 0.0, wh))
        roofs.append((wx0 - 0.28, wx1 + 0.28, wy0 - 0.25, wy1 + 0.25, wh - 0.05, wh + roof_h * 0.72))
        windows.append((wx0 + (wx1 - wx0) * 0.30, wx0 + (wx1 - wx0) * 0.75,
                        wy0 - 0.03, wy0 + 0.04, wh * 0.38, wh * 0.82))


# --------------------------------------------------------------------- main spec
def build_parts():
    P = []

    def box(name, x0, x1, y0, y1, z0, z1, mat, fine=False):
        d = {"k": "box", "name": name, "b": (x0, x1, y0, y1, z0, z1), "mat": mat}
        if fine:
            d["fine"] = True
        P.append(d)

    def joined(name, boxes, mat, fine=False):
        d = {"k": "joined", "name": name, "boxes": boxes, "mat": mat}
        if fine:
            d["fine"] = True
        P.append(d)

    def rbox(name, c, s, rot, mat):
        P.append({"k": "rbox", "name": name, "c": c, "s": s, "rot": rot, "mat": mat})

    def clusters(name, blobs, mat, subdiv=2, lump=0.06, seed=0):
        P.append({"k": "clusters", "name": name, "blobs": blobs, "mat": mat,
                  "subdiv": subdiv, "lump": lump, "seed": seed})

    def cyljoin(name, cyls, mat, fine=False):
        P.append({"k": "cyljoin", "name": name, "cyls": cyls, "mat": mat, "fine": fine})

    # ============================================================ ground & terrain
    box("Villa Lawn", -150.0, 150.0, -175.0, 150.0, -0.20, 0.0, "lawn")
    joined("Garden Mulch Beds", [
        (9.35, 10.95, -5.40, 1.85, -0.04, 0.05),      # east border planting
    ], "mulch", fine=True)

    # layered horizon ridges (large, dropped by wrapper framing)
    P.append({"k": "ridge", "name": "Meadow Ridge", "x0": -220.0, "x1": 45.0, "y": 58.0,
              "depth": 38.0, "base_z": -0.35,
              "peaks": [(-150, 48, 6.5), (-98, 34, 7.5), (-52, 36, 8.2), (-16, 30, 7.2), (18, 24, 5.0)],
              "mat": "ridge_meadow"})
    P.append({"k": "ridge", "name": "Foothill Ridge", "x0": -290.0, "x1": 60.0, "y": 102.0,
              "depth": 58.0, "base_z": -0.60,
              "peaks": [(-215, 72, 19.0), (-150, 56, 17.0), (-88, 48, 20.0), (-34, 44, 16.0), (18, 36, 13.0)],
              "mat": "ridge_foothill"})
    P.append({"k": "ridge", "name": "Mountain Ridge", "x0": -380.0, "x1": 80.0, "y": 148.0,
              "depth": 96.0, "base_z": -1.0,
              "peaks": [(-320, 92, 42.0), (-236, 78, 36.0), (-156, 66, 34.0), (-82, 60, 38.0), (-18, 48, 28.0), (36, 38, 22.0)],
              "mat": "ridge_mountain"})

    # woodland belts on the slopes behind the garden (big joined clusters)
    rnd = random.Random(77)
    west_d, west_o, east_d, east_o = [], [], [], []
    for i in range(18):
        x = -118.0 + i * 5.2 + rnd.uniform(-1.5, 1.5)
        y = rnd.uniform(37.0, 53.0)
        r = rnd.uniform(3.2, 5.4)
        cz = r * rnd.uniform(0.55, 0.80)
        (west_d if i % 2 == 0 else west_o).append(((x, y, cz), (r, r * 0.9, r * 0.84)))
    for i in range(8):
        x = -2.0 + i * 1.9 + rnd.uniform(-0.5, 0.5)
        y = rnd.uniform(35.0, 52.0)
        r = rnd.uniform(2.4, 3.8)
        cz = r * rnd.uniform(0.55, 0.85)
        (east_d if i % 2 == 0 else east_o).append(((x, y, cz), (r, r * 0.9, r * 0.86)))
    P.append({"k": "clusters", "name": "West Woodland Dark", "blobs": west_d,
              "mat": "leaf_dark", "subdiv": 2, "lump": 0.07, "seed": 31})
    P.append({"k": "clusters", "name": "West Woodland Olive", "blobs": west_o,
              "mat": "leaf_olive", "subdiv": 2, "lump": 0.07, "seed": 32})
    P.append({"k": "clusters", "name": "East Woodland Dark", "blobs": east_d,
              "mat": "leaf_dark", "subdiv": 2, "lump": 0.07, "seed": 33})
    P.append({"k": "clusters", "name": "East Woodland Olive", "blobs": east_o,
              "mat": "leaf_olive", "subdiv": 2, "lump": 0.07, "seed": 34})

    # distant hillside village (4 villas; walls/roofs/windows grouped by material)
    v_walls, v_roofs, v_windows = [], [], []
    _villa_on_hill(v_walls, v_roofs, v_windows, -68.0, 29.0, 7.6, 4.8, 3.4, 1.6, 3, True)
    _villa_on_hill(v_walls, v_roofs, v_windows, -88.0, 33.5, 6.2, 4.0, 2.9, 1.4, 2, False)
    _villa_on_hill(v_walls, v_roofs, v_windows, 3.6, 25.8, 6.2, 4.0, 3.0, 1.45, 3, True)
    _villa_on_hill(v_walls, v_roofs, v_windows, 6.6, 30.2, 5.0, 3.4, 2.6, 1.25, 2, False)
    P.append({"k": "joined", "name": "Distant Village Walls", "boxes": v_walls, "mat": "hill_wall"})
    P.append({"k": "gables", "name": "Distant Village Roofs", "roofs": v_roofs, "mat": "terracotta"})
    P.append({"k": "joined", "name": "Distant Village Windows", "boxes": v_windows, "mat": "hill_dark"})
    dc = []
    for (cx, cy, ch, cr) in [(-62.0, 27.2, 9.0, 0.95), (-74.5, 30.2, 8.2, 0.85), (-92.0, 32.4, 7.4, 0.8),
                             (0.5, 24.0, 8.6, 0.9), (9.2, 28.4, 7.8, 0.85), (7.6, 31.8, 8.4, 0.9)]:
        for (zf, rf, rzf) in [(0.30, 0.72, 0.16), (0.50, 0.95, 0.18), (0.72, 0.70, 0.15)]:
            dc.append(((cx, cy, zf * ch), (cr * rf, cr * rf, ch * rzf)))
    P.append({"k": "clusters", "name": "Distant Village Cypresses", "blobs": dc,
              "mat": "cypress", "subdiv": 2, "lump": 0.06, "seed": 61})

    # ============================================================ terrace, pool & steps
    box("Terrace Deck", -9.6, 9.4, -9.8, 4.2, 0.0, 0.24, "trav", fine=True)
    box("Terrace Step 1", 4.6, 9.4, -10.5, -9.8, 0.0, 0.12, "trav")
    box("Terrace Step 2", 4.6, 9.4, -10.98, -10.5, 0.0, 0.06, "trav")
    box("Entry Step", -5.2, 0.4, -10.25, -9.8, 0.0, 0.12, "trav")
    box("Stepping Slab 1", -3.6, -2.2, -10.95, -10.30, 0.0, 0.05, "conc", fine=True)
    box("Stepping Slab 2", -3.6, -2.2, -11.35, -10.75, 0.0, 0.05, "conc", fine=True)

    # foreground sun deck descending from the pool steps (frames the bottom-centre)
    joined("Sun Deck Slabs", [(4.60, 5.82, -12.65, -10.96, 0.0, 0.08),
                              (5.96, 7.20, -12.65, -10.96, 0.0, 0.08)], "trav", fine=True)
    box("Sun Deck Planter", 4.68, 5.28, -12.55, -11.82, 0.08, 0.55, "conc", fine=True)
    box("Sun Deck Planter Soil", 4.74, 5.22, -12.49, -11.88, 0.55, 0.575, "soil", fine=True)
    _tuft(P, "Sun Deck Grass 01", 4.96, -12.36, 0.575, 0.30, 0.72, 16, 251, "grass_orn")
    _tuft(P, "Sun Deck Grass 02", 5.02, -12.02, 0.575, 0.26, 0.56, 16, 252, "grass_green")
    _lavender(P, "Sun Deck Lavender", 6.40, -11.30, 0.55, 0.50, 351)

    # pool shell: real depth (-0.48 basin), tiled walls, wavy water, entry steps, LED
    box("Pool Coping Front", 2.9, 8.9, -9.2, -9.0, 0.24, 0.40, "trav", fine=True)
    box("Pool Coping Back", 2.9, 8.9, -6.2, -6.0, 0.24, 0.40, "trav", fine=True)
    box("Pool Coping Left", 2.9, 3.1, -9.0, -6.0, 0.24, 0.40, "trav", fine=True)
    box("Pool Coping Right", 8.7, 8.9, -9.0, -6.0, 0.24, 0.40, "trav", fine=True)
    box("Pool Basin", 3.1, 8.7, -9.0, -6.2, -0.48, -0.36, "pooltile")
    box("Pool Wall West", 3.10, 3.24, -9.0, -6.2, -0.38, 0.32, "pooltile_wall")
    box("Pool Wall East", 8.56, 8.70, -9.0, -6.2, -0.38, 0.32, "pooltile_wall")
    box("Pool Wall Front", 3.10, 8.70, -9.0, -8.86, -0.38, 0.32, "pooltile_wall")
    box("Pool Wall Back", 3.10, 8.70, -6.34, -6.20, -0.38, 0.32, "pooltile_wall")
    box("Pool Entry Step Low", 3.22, 4.55, -8.55, -6.65, -0.38, -0.20, "pooltile")
    box("Pool Entry Step High", 3.22, 3.92, -8.55, -6.65, -0.20, 0.04, "pooltile")
    box("Pool LED Strip", 3.55, 8.25, -6.345, -6.32, 0.11, 0.17, "emit_aqua", fine=True)
    P.append({"k": "water", "name": "Pool Water", "b": (3.115, 8.685, -8.985, -6.225, 0.325, 0.345),
              "mat": "water"})
    cyljoin("Pool Ladder", [
        (8.12, -6.10, 0.57, 0.022, 0.86, 'Z'), (8.44, -6.10, 0.57, 0.022, 0.86, 'Z'),
        (8.28, -6.10, 0.97, 0.020, 0.36, 'X'), (8.28, -6.10, 0.66, 0.018, 0.36, 'X')], "steel", fine=True)

    # ============================================================ poolside loungers & table
    for idx, lx0 in enumerate([-2.30, -1.32], start=1):
        lx1 = lx0 + 0.72
        ly0, ly1 = -8.85, -6.85
        joined("Lounger %d Frame" % idx, [
            (lx0, lx1, ly0, ly1, 0.34, 0.39),
            (lx0 + 0.04, lx0 + 0.10, ly0 + 0.06, ly0 + 0.14, 0.24, 0.35),
            (lx1 - 0.10, lx1 - 0.04, ly0 + 0.06, ly0 + 0.14, 0.24, 0.35),
            (lx0 + 0.04, lx0 + 0.10, ly1 - 0.14, ly1 - 0.06, 0.24, 0.35),
            (lx1 - 0.10, lx1 - 0.04, ly1 - 0.14, ly1 - 0.06, 0.24, 0.35)], "teak")
        box("Lounger %d Cushion" % idx, lx0 + 0.035, lx1 - 0.035, ly0 + 0.04, ly1 - 0.36, 0.39, 0.52, "fabric")
        rbox("Lounger %d Backrest" % idx, ((lx0 + lx1) * 0.5, ly1 - 0.31, 0.60),
             (0.64, 0.66, 0.11), (-24.0, 0.0, 0.0), "fabric")
        rbox("Lounger %d Pillow" % idx, ((lx0 + lx1) * 0.5, ly1 - 0.53, 0.69),
             (0.40, 0.12, 0.24), (-24.0, 0.0, 0.0), "cushion_rust" if idx == 1 else "cushion_olive")
    cyljoin("Lounger Side Table", [
        (-0.92, -7.55, 0.56, 0.25, 0.035, 'Z'), (-0.92, -7.55, 0.41, 0.045, 0.30, 'Z'),
        (-0.92, -7.55, 0.27, 0.17, 0.03, 'Z')], "walnut", fine=True)
    cyljoin("Side Table Cup", [(-0.88, -7.50, 0.62, 0.045, 0.10, 'Z')], "art_teal", fine=True)

    # ============================================================ planting beds
    _shrub(P, "West Shrub 1", -14.2, -4.8, 0.05, 0.72, 101, "leaf_mid")
    _shrub(P, "West Shrub 2", -13.6, -0.4, 0.05, 0.64, 102, "leaf_light")
    _shrub(P, "West Shrub 3", -12.7, 2.6, 0.05, 0.70, 103, "leaf_mid")
    _shrub(P, "West Shrub 4", -14.5, 2.7, 0.05, 0.58, 104, "leaf_dark")
    for i, (tx, ty, tr, th, sd, mt) in enumerate([
            (-10.4, -4.9, 0.50, 1.05, 201, "grass_orn"), (-11.7, -3.2, 0.58, 1.25, 202, "grass_green"),
            (-13.8, -2.9, 0.44, 0.90, 203, "grass_orn"), (-9.95, -1.4, 0.40, 0.78, 204, "grass_green"),
            (-12.5, -1.5, 0.52, 1.12, 205, "grass_orn"), (-14.2, 0.9, 0.46, 0.95, 206, "grass_green"),
            (-11.3, 1.0, 0.55, 1.20, 207, "grass_orn"), (-10.25, 2.4, 0.42, 0.86, 208, "grass_green"),
            (-13.2, 3.5, 0.48, 1.00, 209, "grass_orn")], start=1):
        _tuft(P, "West Grass %02d" % i, tx, ty, 0.05, tr, th, 18, sd, mt)
    for i, (lx, ly, ls, sd) in enumerate([(-12.2, -4.3, 1.0, 301), (-13.1, 1.7, 1.05, 302),
                                          (-10.7, 0.1, 0.95, 303), (-14.6, 1.5, 0.86, 304)], start=1):
        _lavender(P, "West Lavender %d" % i, lx, ly, 0.05, ls, sd)

    _tuft(P, "Entry Grass 01", -5.88, -10.55, 0.05, 0.34, 0.82, 16, 221, "grass_orn")
    _tuft(P, "Entry Grass 02", -5.55, -10.90, 0.05, 0.30, 0.68, 16, 222, "grass_green")
    _lavender(P, "Entry Lavender 1", -5.80, -11.02, 0.05, 0.62, 321)
    _lavender(P, "Entry Lavender 2", -5.60, -10.30, 0.05, 0.66, 322)
    _shrub(P, "Entry Shrub", -5.85, -10.02, 0.05, 0.40, 121, "leaf_mid")

    _shrub(P, "East Shrub 1", 10.25, -4.75, 0.05, 0.64, 131, "leaf_mid")
    _shrub(P, "East Shrub 2", 10.35, -1.60, 0.05, 0.58, 132, "leaf_dark")
    _shrub(P, "East Shrub 3", 10.05, 0.85, 0.05, 0.54, 133, "leaf_light")
    for i, (tx, ty, tr, th, sd, mt) in enumerate([
            (9.80, -3.85, 0.44, 0.98, 231, "grass_orn"), (10.45, -3.35, 0.38, 0.88, 232, "grass_green"),
            (9.88, -2.35, 0.44, 1.05, 233, "grass_orn"), (10.20, -0.65, 0.38, 0.84, 234, "grass_green"),
            (9.95, 0.10, 0.38, 0.88, 235, "grass_orn"), (10.38, 0.50, 0.32, 0.78, 236, "grass_green")], start=1):
        _tuft(P, "East Grass %02d" % i, tx, ty, 0.05, tr, th, 18, sd, mt)
    for i, (lx, ly, ls, sd) in enumerate([(10.15, -4.20, 0.88, 331), (10.40, -2.65, 0.82, 332),
                                          (10.15, -0.85, 0.84, 333)], start=1):
        _lavender(P, "East Lavender %d" % i, lx, ly, 0.05, ls, sd)

    # ============================================================ trees & cypresses
    _tree(P, "Tree A", -15.2, 2.0, 7.6, 4.6, 401, "leaf_dark", "leaf_light")
    _tree(P, "Tree B", -12.2, -6.4, 6.0, 3.9, 402, "leaf_mid", "leaf_light")
    _tree(P, "Tree C", 7.4, 5.2, 6.4, 3.8, 403, "leaf_dark", "leaf_light")
    _tree(P, "Tree D", -8.9, 11.4, 6.9, 4.2, 404, "leaf_dark", "leaf_mid")
    _tree(P, "Tree E", 4.9, 12.0, 6.6, 3.9, 405, "leaf_mid", "leaf_light")
    for i, (cx, cy, ch, cr, sd) in enumerate([(-4.7, 9.7, 5.9, 0.72, 411), (-2.2, 10.2, 6.5, 0.76, 412),
                                              (0.4, 9.8, 5.7, 0.68, 413), (2.8, 10.4, 6.2, 0.72, 414),
                                              (-10.9, 4.6, 5.2, 0.64, 415), (-11.9, 6.1, 5.8, 0.68, 416)], start=1):
        _cypress(P, "Cypress %d" % i, cx, cy, ch, cr, sd)

    # planter box beside pavilion with lush organic shrubs and spill planting
    box("Planter Box", 7.48, 9.32, -2.62, 0.62, 0.24, 0.66, "conc", fine=True)
    box("Planter Soil", 7.60, 9.20, -2.50, 0.50, 0.66, 0.70, "soil", fine=True)
    _shrub(P, "Planter Shrub 1", 7.98, -2.02, 0.70, 0.44, 141, "leaf_light")
    _shrub(P, "Planter Shrub 2", 8.62, -1.20, 0.70, 0.50, 142, "leaf_mid")
    _shrub(P, "Planter Shrub 3", 8.02, -0.22, 0.70, 0.42, 143, "leaf_light")
    _shrub(P, "Planter Shrub 4", 8.60, 0.22, 0.70, 0.38, 144, "leaf_dark")
    _tuft(P, "Planter Grass 1", 8.30, -1.65, 0.70, 0.34, 0.72, 16, 241, "grass_orn")
    _tuft(P, "Planter Grass 2", 7.82, -1.20, 0.70, 0.30, 0.62, 16, 242, "grass_green")
    _lavender(P, "Planter Lavender", 8.78, -0.62, 0.70, 0.62, 341)

    # clipped box balls flanking the entry door
    clusters("Entry Box Ball Left", [((-4.45, -3.30, 0.58), (0.32, 0.32, 0.34)),
                                     ((-4.55, -3.22, 0.80), (0.24, 0.24, 0.24))], "leaf_mid", 2, 0.08, 151)
    clusters("Entry Box Ball Right", [((-1.96, -3.25, 0.54), (0.28, 0.28, 0.30)),
                                      ((-2.04, -3.18, 0.75), (0.20, 0.20, 0.22))], "leaf_mid", 2, 0.08, 152)

    # garden bollards
    for i, (bx_, by_) in enumerate([(-4.9, -11.35), (0.5, -11.35)], start=1):
        box("Garden Bollard %d Post" % i, bx_ - 0.05, bx_ + 0.05, by_ - 0.05, by_ + 0.05, 0.0, 0.55, "anthracite", fine=True)
        box("Garden Bollard %d Light" % i, bx_ - 0.04, bx_ + 0.04, by_ - 0.04, by_ + 0.04, 0.55, 0.63, "emit_warm", fine=True)

    # ============================================================ house: main volume
    box("Main Stucco Volume", -7.0, 1.0, -2.8, 3.4, 0.24, 3.56, "stucco")
    box("Stone Plinth", -7.05, 1.05, -2.86, 3.45, 0.24, 0.52, "slate", fine=True)
    box("Stone Pier", -7.02, -5.42, -2.98, -2.78, 0.24, 3.56, "slate", fine=True)
    P.append(_slats("Entrance Wood Screen", -2.8, -5.34, -4.32, 0.52, 3.46))

    joined("Entrance Door Frame", [
        (-3.66, -3.58, -2.99, -2.78, 0.24, 2.74),
        (-2.42, -2.34, -2.99, -2.78, 0.24, 2.74),
        (-3.66, -2.34, -2.99, -2.78, 2.66, 2.74)], "anthracite", fine=True)
    box("Entrance Door Leaf", -3.58, -2.42, -2.96, -2.90, 0.24, 2.66, "walnut", fine=True)
    cyljoin("Entrance Pull Handle", [
        (-2.64, -3.03, 1.50, 0.022, 1.10, 'Z'),
        (-2.64, -3.00, 1.05, 0.012, 0.08, 'Y'),
        (-2.64, -3.00, 1.95, 0.012, 0.08, 'Y')], "steel", fine=True)
    box("Entrance Sconce", -4.10, -4.02, -2.87, -2.80, 1.65, 2.45, "emit_warm", fine=True)

    P += _win("Entrance Sidelight", 'Y', -1, -2.8, -2.26, -1.44, 0.62, 2.62,
              fw=0.06, mull=1, backing=True, backing_mat="curtain")
    P += _win("Hall Slot Window", 'Y', -1, -2.8, -0.78, 0.68, 1.95, 2.85,
              fw=0.06, mull=1, backing=True, backing_mat="warm_wall")
    P += _win("Living Side Window A", 'X', -1, -7.0, 0.10, 1.00, 0.95, 3.0,
              fw=0.06, backing=True, backing_mat="reveal")
    P += _win("Living Side Window B", 'X', -1, -7.0, 1.70, 2.60, 0.95, 3.0,
              fw=0.06, backing=True, backing_mat="reveal")

    box("Lower Roof Slab", -7.2, 7.0, -3.45, 3.65, 3.42, 3.62, "stucco")
    box("Roof Fascia Band", -7.24, 7.04, -3.49, 3.69, 3.49, 3.62, "anthracite", fine=True)

    # ============================================================ glazed pavilion
    box("Pavilion Plinth", 1.0, 6.88, -3.26, 3.48, 0.24, 0.44, "trav", fine=True)
    box("Pavilion Return Wall", 1.0, 1.12, -3.24, -2.76, 0.24, 3.44, "stucco")
    box("Pavilion Back Wall", 1.0, 6.84, 3.30, 3.44, 0.44, 3.44, "stucco")

    for i, xc in enumerate([1.17, 2.34, 3.48, 4.62, 5.76, 6.80], start=1):
        box("Pavilion Front Post %d" % i, xc - 0.04, xc + 0.04, -3.27, -3.16, 0.44, 3.42, "anthracite", fine=True)
    box("Pavilion Front Top Rail", 1.12, 6.84, -3.27, -3.16, 3.31, 3.42, "anthracite", fine=True)
    box("Pavilion Front Bottom Rail", 1.12, 6.84, -3.27, -3.16, 0.44, 0.55, "anthracite", fine=True)
    box("Pavilion Front Glass", 1.18, 6.78, -3.242, -3.226, 0.52, 3.34, "glass", fine=True)

    joined("Sliding Door Frame", [
        (3.56, 3.64, -3.31, -3.22, 0.55, 3.31),
        (4.46, 4.54, -3.31, -3.22, 0.55, 3.31),
        (3.56, 4.54, -3.31, -3.22, 3.23, 3.31),
        (3.56, 4.54, -3.31, -3.22, 0.55, 0.63)], "anthracite", fine=True)
    cyljoin("Sliding Door Handle", [
        (4.50, -3.38, 1.55, 0.020, 1.10, 'Z'),
        (4.50, -3.34, 1.12, 0.011, 0.10, 'Y'),
        (4.50, -3.34, 1.98, 0.011, 0.10, 'Y')], "steel", fine=True)

    for i, yc in enumerate([-1.55, 0.07, 1.67, 3.28], start=1):
        box("Pavilion Right Post %d" % i, 6.74, 6.84, yc - 0.04, yc + 0.04, 0.44, 3.42, "anthracite", fine=True)
    box("Pavilion Right Top Rail", 6.74, 6.84, -3.27, 3.36, 3.31, 3.42, "anthracite", fine=True)
    box("Pavilion Right Bottom Rail", 6.74, 6.84, -3.27, 3.36, 0.44, 0.55, "anthracite", fine=True)
    box("Pavilion Right Glass", 6.774, 6.790, -3.20, 3.30, 0.52, 3.34, "glass", fine=True)

    # interior seen through the glass
    box("Interior Oak Deck", 1.02, 6.76, -3.14, 3.28, 0.44, 0.48, "oak", fine=True)
    box("Interior Timber Ceiling", 1.02, 6.76, -3.14, 3.28, 3.34, 3.42, "oak", fine=True)
    box("Interior Feature Wall", 1.02, 6.76, 3.20, 3.30, 0.48, 3.36, "walnut", fine=True)
    box("Interior Warm Wall", 0.995, 1.025, -2.72, 3.20, 0.48, 3.36, "warm_wall", fine=True)
    box("Interior Rug", 1.90, 4.90, -0.90, 1.30, 0.48, 0.505, "rug", fine=True)
    box("Sofa Base", 2.00, 4.60, 0.90, 1.90, 0.50, 0.86, "fabric")
    box("Sofa Back", 2.00, 4.60, 1.72, 1.94, 0.50, 1.28, "fabric")
    box("Sofa Arm L", 1.90, 2.06, 0.90, 1.90, 0.50, 1.06, "fabric")
    box("Sofa Arm R", 4.54, 4.70, 0.90, 1.90, 0.50, 1.06, "fabric")
    rbox("Sofa Pillow Rust", (2.48, 1.60, 1.04), (0.42, 0.14, 0.40), (-12.0, 0.0, 0.0), "cushion_rust")
    rbox("Sofa Pillow Olive", (4.12, 1.60, 1.04), (0.40, 0.14, 0.38), (-12.0, 0.0, 0.0), "cushion_olive")
    box("Coffee Table Top", 2.50, 3.90, -0.35, 0.45, 0.72, 0.77, "walnut", fine=True)
    box("Coffee Table Base", 2.72, 3.68, -0.18, 0.28, 0.505, 0.72, "anthracite", fine=True)
    box("Sideboard", 5.40, 6.65, 2.72, 3.26, 0.48, 1.25, "walnut")
    cyljoin("Sideboard Vase", [(6.05, 2.95, 1.42, 0.11, 0.34, 'Z')], "art_ochre")
    box("Linear Pendant", 3.00, 4.40, 1.12, 1.24, 2.42, 2.49, "emit_warm", fine=True)
    joined("Pendant Cords", [
        (3.17, 3.20, 1.16, 1.20, 2.49, 3.35),
        (4.20, 4.23, 1.16, 1.20, 2.49, 3.35)], "anthracite", fine=True)
    cyljoin("Interior Plant Pot", [(5.95, -2.55, 0.68, 0.22, 0.40, 'Z')], "conc")
    clusters("Interior Plant Leaves", [
        ((5.95, -2.55, 1.34), (0.50, 0.50, 0.48)), ((5.62, -2.42, 1.12), (0.34, 0.34, 0.32)),
        ((6.24, -2.35, 1.20), (0.36, 0.34, 0.34)), ((5.88, -2.86, 1.08), (0.31, 0.30, 0.28)),
        ((6.12, -2.80, 1.48), (0.28, 0.28, 0.26)), ((5.74, -2.64, 1.60), (0.24, 0.24, 0.22))],
        "leaf_light", 2, 0.10, 161)
    cyljoin("Interior Standing Lamp", [
        (6.18, 2.46, 0.508, 0.16, 0.03, 'Z'), (6.18, 2.46, 1.25, 0.026, 1.46, 'Z')], "anthracite", fine=True)
    clusters("Interior Standing Lamp Shade", [((6.18, 2.46, 2.02), (0.18, 0.18, 0.14))],
             "emit_warm", 2, 0.0, 162)

    # ============================================================ carved upper storey
    box("Upper Core", -5.6, 1.55, -4.35, 3.4, 3.62, 6.66, "stucco")
    box("Upper Front Left Pier", -5.6, -1.9, -5.2, -4.35, 3.62, 6.66, "stucco")
    box("Upper Front Right Pier", 2.0, 2.4, -5.2, -4.35, 3.62, 6.66, "stucco")
    box("Upper Front Spandrel", -1.9, 2.0, -5.2, -4.35, 3.62, 4.45, "stucco")
    box("Upper Front Lintel", -1.9, 2.0, -5.2, -4.35, 6.15, 6.66, "stucco")
    box("Upper Side Front Block", 1.55, 2.4, -4.35, -2.2, 3.62, 6.66, "stucco")
    box("Upper Side Back Block", 1.55, 2.4, -0.4, 3.4, 3.62, 6.66, "stucco")
    box("Upper Side Spandrel", 1.55, 2.4, -2.2, -0.4, 3.62, 4.70, "stucco")
    box("Upper Side Lintel", 1.55, 2.4, -2.2, -0.4, 6.30, 6.66, "stucco")

    P.append(_slats("Upper Wood Screen", -5.2, -5.52, -2.16, 3.68, 6.60))

    # recessed front picture window (deep reveals, true glass)
    P += _bay_win("Picture Window", 'Y', -5.2, -1, -1.9, 2.0, 4.45, 6.15, fw=0.064, mull=2)
    # recessed right-side upper window
    P += _bay_win("Upper Side Window", 'X', 2.4, +1, -2.2, -0.4, 4.70, 6.30, fw=0.060, mull=1)
    # minor upper windows on unseen elevations
    P += _win("Upper Left Window", 'X', -1, -5.6, 0.30, 1.70, 4.7, 6.3,
              fw=0.06, backing=True, backing_mat="warm_wall")
    P += _win("Upper Back Window", 'Y', +1, 3.4, -3.60, -1.40, 4.7, 6.2,
              fw=0.06, mull=1, backing=True, backing_mat="warm_wall")

    box("Soffit LED Strip", -5.4, 2.2, -4.94, -4.86, 3.58, 3.63, "emit_warm", fine=True)

    # ---- front picture-window room (x -1.9..2.0, y -5.2..-4.35, z 4.45..6.15)
    box("Picture Room Back Panel", -1.89, 1.99, -4.36, -4.33, 4.46, 6.14, "warm_wall", fine=True)
    box("Picture Room Side Panel L", -1.91, -1.89, -5.16, -4.36, 4.46, 6.14, "warm_wall", fine=True)
    box("Picture Room Side Panel R", 1.99, 2.01, -5.16, -4.36, 4.46, 6.14, "warm_wall", fine=True)
    box("Picture Room Oak Decking", -1.89, 1.99, -5.16, -4.36, 4.42, 4.452, "oak", fine=True)
    box("Picture Room Ceiling", -1.89, 1.99, -5.16, -4.36, 6.14, 6.16, "ceiling_white", fine=True)
    box("Picture Room Daybed Base", -1.20, 0.60, -4.86, -4.40, 4.452, 4.84, "fabric")
    box("Picture Room Daybed Seat L", -1.18, -0.32, -4.86, -4.46, 4.84, 4.96, "fabric")
    box("Picture Room Daybed Seat R", -0.28, 0.58, -4.86, -4.46, 4.84, 4.96, "fabric")
    box("Picture Room Daybed Back L", -1.18, -0.32, -4.46, -4.36, 4.96, 5.34, "fabric")
    box("Picture Room Daybed Back R", -0.28, 0.58, -4.46, -4.36, 4.96, 5.34, "fabric")
    rbox("Picture Room Pillow Rust", (-0.90, -4.53, 5.06), (0.32, 0.12, 0.32), (-12.0, 0.0, 0.0), "cushion_rust")
    rbox("Picture Room Pillow Olive", (0.26, -4.53, 5.06), (0.30, 0.12, 0.30), (-12.0, 0.0, 0.0), "cushion_olive")
    box("Picture Room Console", 1.15, 1.86, -4.88, -4.38, 4.452, 5.30, "walnut", fine=True)
    cyljoin("Picture Room Vase", [(1.42, -4.63, 5.49, 0.10, 0.38, 'Z')], "art_teal", fine=True)
    joined("Picture Room Books", [(1.54, 1.82, -4.74, -4.46, 5.30, 5.38),
                                  (1.58, 1.80, -4.70, -4.48, 5.38, 5.44)], "art_rust", fine=True)
    box("Picture Room Art Frame", -1.62, 0.22, -4.388, -4.36, 5.36, 6.04, "anthracite", fine=True)
    box("Picture Room Art Teal", -1.54, -0.98, -4.405, -4.390, 5.43, 5.97, "art_teal", fine=True)
    box("Picture Room Art Ochre", -0.90, -0.34, -4.405, -4.390, 5.43, 5.97, "art_ochre", fine=True)
    box("Picture Room Art Rust", -0.26, 0.14, -4.405, -4.390, 5.43, 5.97, "art_rust", fine=True)
    cyljoin("Picture Room Pendant Cord", [(0.15, -4.68, 5.85, 0.011, 0.58, 'Z')], "anthracite", fine=True)
    clusters("Picture Room Pendant Shade", [((0.15, -4.68, 5.48), (0.19, 0.19, 0.12))],
             "emit_warm", 2, 0.0, 163)
    box("Picture Room Curtain Track", -1.88, 1.98, -5.125, -5.085, 6.06, 6.15, "anthracite", fine=True)
    P.append(_curtain_y("Picture Room Curtain L", -1.86, -1.63, -5.095, 4.53, 6.07, 4, 0.050))
    P.append(_curtain_y("Picture Room Curtain R", 1.73, 1.96, -5.095, 4.53, 6.07, 4, 0.050))

    # ---- right-side reading room (x 1.55..2.4, y -2.2..-0.4, z 4.70..6.30)
    box("Reading Room Back Panel", 1.55, 1.58, -2.19, -0.41, 4.71, 6.29, "warm_wall", fine=True)
    box("Reading Room Side Panel S", 1.56, 2.38, -2.21, -2.19, 4.71, 6.29, "warm_wall", fine=True)
    box("Reading Room Side Panel N", 1.56, 2.38, -0.41, -0.39, 4.71, 6.29, "warm_wall", fine=True)
    box("Reading Room Oak Decking", 1.56, 2.39, -2.19, -0.41, 4.66, 4.702, "oak", fine=True)
    box("Reading Room Ceiling", 1.56, 2.39, -2.19, -0.41, 6.278, 6.30, "ceiling_white", fine=True)
    box("Reading Room Chair Back", 1.59, 1.84, -1.52, -1.02, 4.78, 5.32, "fabric")
    box("Reading Room Chair Seat", 1.80, 2.28, -1.52, -1.02, 4.702, 4.86, "fabric")
    box("Reading Room Chair Cushion", 1.84, 2.26, -1.50, -1.04, 4.86, 4.95, "fabric")
    rbox("Reading Room Pillow", (1.92, -1.27, 5.03), (0.12, 0.34, 0.32), (0.0, -12.0, 0.0), "cushion_rust")
    box("Reading Room Console", 1.59, 2.16, -2.16, -1.68, 4.702, 5.28, "walnut", fine=True)
    cyljoin("Reading Room Vase", [(1.96, -1.93, 5.48, 0.085, 0.40, 'Z')], "art_ochre", fine=True)
    joined("Reading Room Books", [(1.66, 1.84, -2.10, -1.74, 5.28, 5.36),
                                  (1.68, 1.82, -2.06, -1.78, 5.36, 5.42)], "art_teal", fine=True)
    box("Reading Room Art Frame", 1.575, 1.600, -2.12, -1.70, 5.42, 6.06, "anthracite", fine=True)
    box("Reading Room Art Ochre", 1.600, 1.618, -2.08, -1.74, 5.47, 6.01, "art_ochre", fine=True)
    cyljoin("Reading Room Lamp Stem", [(1.93, -1.72, 5.56, 0.018, 0.56, 'Z')], "anthracite", fine=True)
    clusters("Reading Room Lamp Shade", [((1.93, -1.72, 5.92), (0.15, 0.15, 0.10))],
             "emit_warm", 2, 0.0, 164)
    box("Reading Room Curtain Track", 2.28, 2.33, -2.18, -0.42, 6.22, 6.29, "anthracite", fine=True)
    P.append(_curtain_x("Reading Room Curtain S", -2.17, -1.97, 2.325, 4.74, 6.21, 4, 0.045))
    P.append(_curtain_x("Reading Room Curtain N", -0.63, -0.43, 2.325, 4.74, 6.21, 4, 0.045))

    # roof slab, fascia, skylight
    box("Upper Roof Slab", -5.9, 2.7, -5.5, 3.7, 6.66, 6.90, "stucco")
    box("Upper Roof Fascia", -5.94, 2.74, -5.54, 3.74, 6.77, 6.90, "anthracite", fine=True)
    box("Skylight Curb", -3.6, -1.9, -1.6, -0.2, 6.90, 7.03, "anthracite", fine=True)
    box("Skylight Glass", -3.45, -2.05, -1.45, -0.35, 7.03, 7.055, "glass", fine=True)

    # ============================================================ sky vault
    P.append({"k": "sky", "name": "Sky Cylinder", "mat": "sky",
              "radius": 430.0, "z0": -25.0, "z1": 260.0, "verts": 80})
    return P


# --------------------------------------------------------------------- AABB helpers
def _rot_aabb(c, s, rot):
    rx, ry, rz = (math.radians(a) for a in rot)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    # R = Rz * Ry * Rx
    R = [
        [cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx],
        [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
        [-sy, cy * sx, cy * cx],
    ]
    h = [sum(abs(R[i][j]) * s[j] * 0.5 for j in range(3)) for i in range(3)]
    return (c[0] - h[0], c[0] + h[0], c[1] - h[1], c[1] + h[1], c[2] - h[2], c[2] + h[2])


def part_aabb(p):
    """Conservative world AABB (x0,x1,y0,y1,z0,z1) for a spec part."""
    k = p["k"]
    if k == "box":
        return p["b"]
    if k == "joined":
        bs = p["boxes"]
        return (min(b[0] for b in bs), max(b[1] for b in bs),
                min(b[2] for b in bs), max(b[3] for b in bs),
                min(b[4] for b in bs), max(b[5] for b in bs))
    if k == "rbox":
        return _rot_aabb(p["c"], p["s"], p["rot"])
    if k == "clusters":
        f = 1.0 + p.get("lump", 0.06)
        lo = [1e9, 1e9, 1e9]
        hi = [-1e9, -1e9, -1e9]
        for c, r in p["blobs"]:
            for j in range(3):
                lo[j] = min(lo[j], c[j] - abs(r[j]) * f)
                hi[j] = max(hi[j], c[j] + abs(r[j]) * f)
        return (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
    if k == "limbs":
        lo = [1e9, 1e9, 1e9]
        hi = [-1e9, -1e9, -1e9]
        for p0, p1, r0, r1 in p["limbs"]:
            r = max(r0, r1)
            for j in range(3):
                lo[j] = min(lo[j], p0[j] - r, p1[j] - r)
                hi[j] = max(hi[j], p0[j] + r, p1[j] + r)
        return (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
    if k in ("tuft", "spikes"):
        c = p["c"]
        r = p["radius"]
        return (c[0] - r, c[0] + r, c[1] - r, c[1] + r, c[2], c[2] + p["height"] * 1.08)
    if k == "ridge":
        hmax = max(h for _, _, h in p["peaks"]) if p["peaks"] else 0.0
        return (p["x0"], p["x1"], p["y"], p["y"] + p["depth"], p["base_z"], p["base_z"] + hmax)
    if k == "gables":
        rs = p["roofs"]
        return (min(r[0] for r in rs), max(r[1] for r in rs),
                min(r[2] for r in rs), max(r[3] for r in rs),
                min(r[4] for r in rs), max(r[5] for r in rs))
    if k == "water":
        return p["b"]
    if k == "cyljoin":
        cs = p["cyls"]
        lo = [1e9, 1e9, 1e9]
        hi = [-1e9, -1e9, -1e9]
        for (cx, cy, cz, r, d, ax) in cs:
            if ax == 'Z':
                b = (cx - r, cx + r, cy - r, cy + r, cz - d / 2, cz + d / 2)
            elif ax == 'Y':
                b = (cx - r, cx + r, cy - d / 2, cy + d / 2, cz - r, cz + r)
            else:
                b = (cx - d / 2, cx + d / 2, cy - r, cy + r, cz - r, cz + r)
            for j in range(3):
                lo[j] = min(lo[j], b[j * 2])
                hi[j] = max(hi[j], b[j * 2 + 1])
        return (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
    if k == "sky":
        r = p["radius"]
        return (-r, r, -r, r, p["z0"], p["z1"])
    raise ValueError(k)

# villa.py — Modern hillside villa: procedural geometry, materials, camera/light rig.
# Render engine / AgX / HDRI / resolution are supplied by the Nexus wrapper.
import bpy
import bmesh
import json
import math
import os
import random
import sys
from mathutils import Vector, Matrix

SCENE = bpy.context.scene
MATS = {}


# ============================================================ material helpers
def _base(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    return m, nt, bsdf, out


def _set(node, key, val):
    if node is None:
        return
    inp = node.inputs.get(key)
    if inp is not None:
        try:
            inp.default_value = val
        except Exception:
            ...  # optional: missing Blender API property is not an error


def _new(nt, kind, loc=(0, 0)):
    n = nt.nodes.new(kind)
    n.location = loc
    return n


def _ramp(nt, stops, loc=(-120, 240)):
    r = _new(nt, 'ShaderNodeValToRGB', loc)
    el = r.color_ramp.elements
    el[0].position = stops[0][0]
    el[0].color = (stops[0][1][0], stops[0][1][1], stops[0][1][2], 1.0)
    el[1].position = stops[-1][0]
    el[1].color = (stops[-1][1][0], stops[-1][1][1], stops[-1][1][2], 1.0)
    for pos, col in stops[1:-1]:
        e = el.new(pos)
        e.color = (col[0], col[1], col[2], 1.0)
    return r


def _bump(nt, height_socket, strength, distance=0.02, loc=(-120, -80)):
    b = _new(nt, 'ShaderNodeBump', loc)
    _set(b, 'Strength', strength)
    _set(b, 'Distance', distance)
    nt.links.new(height_socket, b.inputs['Height'])
    return b


def _principled(name, color, metallic=0.0, rough=0.5, coat=0.0, coat_rough=0.03,
                spec_level=0.5, sheen=0.0):
    m, nt, bsdf, out = _base(name)
    _set(bsdf, 'Base Color', (color[0], color[1], color[2], 1.0))
    _set(bsdf, 'Metallic', metallic)
    _set(bsdf, 'Roughness', rough)
    _set(bsdf, 'Specular IOR Level', spec_level)
    if coat:
        _set(bsdf, 'Coat Weight', coat)
        _set(bsdf, 'Coat Roughness', coat_rough)
    if sheen:
        _set(bsdf, 'Sheen Weight', sheen)
    return m


def _noise_mat(name, c1, c2, nscale=3.0, detail=5.0, rough=0.6, bump_scale=30.0,
               bump_strength=0.15, p0=0.32, p1=0.68, metallic=0.0, sheen=0.0,
               bump_distance=0.025, spec_level=0.5):
    m, nt, bsdf, out = _base(name)
    tc = _new(nt, 'ShaderNodeTexCoord', (-900, 100))
    n = _new(nt, 'ShaderNodeTexNoise', (-650, 240))
    _set(n, 'Scale', nscale)
    _set(n, 'Detail', detail)
    _set(n, 'Roughness', 0.55)
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    r = _ramp(nt, [(p0, c1), (p1, c2)])
    nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], bsdf.inputs['Base Color'])
    _set(bsdf, 'Roughness', rough)
    _set(bsdf, 'Metallic', metallic)
    _set(bsdf, 'Specular IOR Level', spec_level)
    if sheen:
        _set(bsdf, 'Sheen Weight', sheen)
    if bump_strength > 0:
        nb = _new(nt, 'ShaderNodeTexNoise', (-650, -120))
        _set(nb, 'Scale', bump_scale)
        _set(nb, 'Detail', 5.0)
        _set(nb, 'Roughness', 0.55)
        nt.links.new(tc.outputs['Object'], nb.inputs['Vector'])
        b = _bump(nt, nb.outputs['Fac'], bump_strength, bump_distance)
        nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def _haze_noise_mat(name, c1, c2, nscale, emis, em_strength, rough=1.0, bump_strength=0.0):
    """Matte terrain material with aerial-perspective emission tint."""
    m, nt, bsdf, out = _base(name)
    tc = _new(nt, 'ShaderNodeTexCoord', (-900, 100))
    n = _new(nt, 'ShaderNodeTexNoise', (-650, 240))
    _set(n, 'Scale', nscale)
    _set(n, 'Detail', 3.0)
    _set(n, 'Roughness', 0.55)
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    r = _ramp(nt, [(0.34, c1), (0.66, c2)])
    nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], bsdf.inputs['Base Color'])
    _set(bsdf, 'Roughness', rough)
    _set(bsdf, 'Specular IOR Level', 0.15)
    _set(bsdf, 'Emission Color', (emis[0], emis[1], emis[2], 1.0))
    _set(bsdf, 'Emission Strength', em_strength)
    if bump_strength > 0:
        nb = _new(nt, 'ShaderNodeTexNoise', (-650, -120))
        _set(nb, 'Scale', nscale * 4.0)
        _set(nb, 'Detail', 4.0)
        nt.links.new(tc.outputs['Object'], nb.inputs['Vector'])
        b = _bump(nt, nb.outputs['Fac'], bump_strength, 0.04)
        nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def _wave_mat(name, c1, c2, wscale=6.0, distortion=5.0, direction='X', detail=3.0,
              detail_scale=1.5, rough=0.45, bump_strength=0.10, p0=0.25, p1=0.75,
              metallic=0.0, bump_distance=0.02):
    m, nt, bsdf, out = _base(name)
    tc = _new(nt, 'ShaderNodeTexCoord', (-900, 100))
    w = _new(nt, 'ShaderNodeTexWave', (-650, 240))
    try:
        w.wave_type = 'BANDS'
        w.bands_direction = direction
    except Exception:
        ...  # optional: missing Blender API property is not an error
    _set(w, 'Scale', wscale)
    _set(w, 'Distortion', distortion)
    _set(w, 'Detail', detail)
    _set(w, 'Detail Scale', detail_scale)
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    r = _ramp(nt, [(p0, c1), (p1, c2)])
    nt.links.new(w.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], bsdf.inputs['Base Color'])
    _set(bsdf, 'Roughness', rough)
    _set(bsdf, 'Metallic', metallic)
    if bump_strength > 0:
        b = _bump(nt, w.outputs['Fac'], bump_strength, bump_distance)
        nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def _brick_mat(name, c1, c2, mortar, bw, rh, ms, rough=0.55, bump_strength=0.12,
               bump_scale=25.0, rotate_x=False, offset=0.5):
    m, nt, bsdf, out = _base(name)
    tc = _new(nt, 'ShaderNodeTexCoord', (-1100, 100))
    src = tc.outputs['Object']
    if rotate_x:
        mp = _new(nt, 'ShaderNodeMapping', (-900, 100))
        try:
            mp.inputs['Rotation'].default_value = (math.radians(90.0), 0.0, 0.0)
        except Exception:
            ...  # optional: missing Blender API property is not an error
        nt.links.new(src, mp.inputs['Vector'])
        src = mp.outputs['Vector']
    br = _new(nt, 'ShaderNodeTexBrick', (-650, 220))
    _set(br, 'Color1', (c1[0], c1[1], c1[2], 1.0))
    _set(br, 'Color2', (c2[0], c2[1], c2[2], 1.0))
    _set(br, 'Mortar', (mortar[0], mortar[1], mortar[2], 1.0))
    _set(br, 'Scale', 1.0)
    _set(br, 'Brick Width', bw)
    _set(br, 'Row Height', rh)
    _set(br, 'Mortar Size', ms)
    _set(br, 'Mortar Smooth', 0.15)
    _set(br, 'Bias', 0.0)
    try:
        br.offset = offset
        br.offset_frequency = 2
    except Exception:
        ...  # optional: missing Blender API property is not an error
    nt.links.new(src, br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], bsdf.inputs['Base Color'])
    _set(bsdf, 'Roughness', rough)
    if bump_strength > 0:
        nb = _new(nt, 'ShaderNodeTexNoise', (-650, -180))
        _set(nb, 'Scale', bump_scale)
        _set(nb, 'Detail', 5.0)
        nt.links.new(src, nb.inputs['Vector'])
        b = _bump(nt, nb.outputs['Fac'], bump_strength, 0.02)
        nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def _grass_mat(name):
    """Clean lawn: three low-frequency colour scales + gentle bump. NO wave bands,
    so there is no periodic pattern to alias into diagonal moire / shadow acne."""
    m, nt, bsdf, out = _base(name)
    tc = _new(nt, 'ShaderNodeTexCoord', (-1080, 120))

    n1 = _new(nt, 'ShaderNodeTexNoise', (-840, 360))
    _set(n1, 'Scale', 0.085)
    _set(n1, 'Detail', 5.0)
    _set(n1, 'Roughness', 0.58)
    _set(n1, 'Distortion', 0.35)
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    r1 = _ramp(nt, [(0.30, (0.024, 0.055, 0.016)), (0.50, (0.055, 0.108, 0.032)),
                    (0.72, (0.105, 0.165, 0.054))], (-600, 360))
    nt.links.new(n1.outputs['Fac'], r1.inputs['Fac'])

    n2 = _new(nt, 'ShaderNodeTexNoise', (-840, 100))
    _set(n2, 'Scale', 0.35)
    _set(n2, 'Detail', 4.0)
    _set(n2, 'Roughness', 0.55)
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    r2 = _ramp(nt, [(0.34, (0.030, 0.068, 0.020)), (0.68, (0.175, 0.235, 0.078))], (-600, 100))
    nt.links.new(n2.outputs['Fac'], r2.inputs['Fac'])
    mix1 = _new(nt, 'ShaderNodeMixRGB', (-360, 260))
    mix1.blend_type = 'MIX'
    _set(mix1, 'Fac', 0.42)
    nt.links.new(r1.outputs['Color'], mix1.inputs['Color1'])
    nt.links.new(r2.outputs['Color'], mix1.inputs['Color2'])

    n3 = _new(nt, 'ShaderNodeTexNoise', (-840, -160))
    _set(n3, 'Scale', 1.9)
    _set(n3, 'Detail', 5.0)
    _set(n3, 'Roughness', 0.6)
    nt.links.new(tc.outputs['Object'], n3.inputs['Vector'])
    r3 = _ramp(nt, [(0.36, (0.045, 0.080, 0.026)), (0.68, (0.195, 0.215, 0.080))], (-600, -160))
    nt.links.new(n3.outputs['Fac'], r3.inputs['Fac'])
    mix2 = _new(nt, 'ShaderNodeMixRGB', (-160, 180))
    mix2.blend_type = 'OVERLAY'
    _set(mix2, 'Fac', 0.30)
    nt.links.new(mix1.outputs['Color'], mix2.inputs['Color1'])
    nt.links.new(r3.outputs['Color'], mix2.inputs['Color2'])
    nt.links.new(mix2.outputs['Color'], bsdf.inputs['Base Color'])

    nb = _new(nt, 'ShaderNodeTexNoise', (-840, -420))
    _set(nb, 'Scale', 2.8)
    _set(nb, 'Detail', 4.0)
    _set(nb, 'Roughness', 0.55)
    nt.links.new(tc.outputs['Object'], nb.inputs['Vector'])
    b = _bump(nt, nb.outputs['Fac'], 0.14, 0.05)
    nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    _set(bsdf, 'Roughness', 0.93)
    _set(bsdf, 'Specular IOR Level', 0.22)
    return m


def _glass_pbr(name, tint=(0.86, 0.95, 0.97), rough=0.025, ior=1.45, base_f=0.045, fres_gain=0.72):
    """EEVEE-safe architectural glazing: tinted Transparent BSDF + Fresnel-weighted
    Glossy reflection. Clear at normal incidence (interior visible), mirror-like at
    grazing angles (sky / garden glare on the panes)."""
    m, nt, bsdf, out = _base(name)
    if bsdf is not None:
        nt.nodes.remove(bsdf)
    tr = _new(nt, 'ShaderNodeBsdfTransparent', (-420, 220))
    _set(tr, 'Color', (tint[0], tint[1], tint[2], 1.0))
    gl = _new(nt, 'ShaderNodeBsdfGlossy', (-420, -40))
    _set(gl, 'Color', (0.93, 0.97, 1.0, 1.0))
    _set(gl, 'Roughness', rough)
    try:
        gl.distribution = 'GGX'
    except Exception:
        ...  # optional: missing Blender API property is not an error
    fr = _new(nt, 'ShaderNodeFresnel', (-760, -160))
    _set(fr, 'IOR', ior)
    mul = _new(nt, 'ShaderNodeMath', (-540, -160))
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = fres_gain
    add = _new(nt, 'ShaderNodeMath', (-360, -160))
    add.operation = 'ADD'
    add.inputs[1].default_value = base_f
    nt.links.new(fr.outputs['Fac'], mul.inputs[0])
    nt.links.new(mul.outputs['Value'], add.inputs[0])
    mx = _new(nt, 'ShaderNodeMixShader', (-140, 100))
    nt.links.new(add.outputs['Value'], mx.inputs[0])
    nt.links.new(tr.outputs['BSDF'], mx.inputs[1])
    nt.links.new(gl.outputs['BSDF'], mx.inputs[2])
    nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND'),
                      ('use_backface_culling', False), ('show_transparent_back', True)):
        try:
            setattr(m, attr, val)
        except Exception:
            ...  # optional: missing Blender API property is not an error
    return m


def _water_mat(name):
    """Pool water for EEVEE: aqua-tinted Transparent BSDF (so the tiled basin and
    entry steps read clearly) under a Fresnel-weighted rippled Glossy reflection."""
    m, nt, bsdf, out = _base(name)
    if bsdf is not None:
        nt.nodes.remove(bsdf)
    tr = _new(nt, 'ShaderNodeBsdfTransparent', (-220, 320))
    _set(tr, 'Color', (0.34, 0.72, 0.79, 1.0))
    gl = _new(nt, 'ShaderNodeBsdfGlossy', (-220, 60))
    _set(gl, 'Color', (0.90, 0.96, 1.0, 1.0))
    _set(gl, 'Roughness', 0.022)
    try:
        gl.distribution = 'GGX'
    except Exception:
        ...  # optional: missing Blender API property is not an error

    tc = _new(nt, 'ShaderNodeTexCoord', (-1240, -80))
    mp = _new(nt, 'ShaderNodeMapping', (-1040, -80))
    try:
        mp.inputs['Scale'].default_value = (1.0, 0.42, 1.0)
    except Exception:
        ...  # optional: missing Blender API property is not an error
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    n1 = _new(nt, 'ShaderNodeTexNoise', (-820, 20))
    _set(n1, 'Scale', 2.3)
    _set(n1, 'Detail', 5.0)
    _set(n1, 'Roughness', 0.58)
    _set(n1, 'Distortion', 0.45)
    nt.links.new(mp.outputs['Vector'], n1.inputs['Vector'])
    n2 = _new(nt, 'ShaderNodeTexNoise', (-820, -200))
    _set(n2, 'Scale', 8.5)
    _set(n2, 'Detail', 2.0)
    _set(n2, 'Roughness', 0.5)
    nt.links.new(mp.outputs['Vector'], n2.inputs['Vector'])
    mixh = _new(nt, 'ShaderNodeMixRGB', (-580, -90))
    mixh.blend_type = 'MIX'
    _set(mixh, 'Fac', 0.32)
    nt.links.new(n1.outputs['Fac'], mixh.inputs['Color1'])
    nt.links.new(n2.outputs['Fac'], mixh.inputs['Color2'])
    b = _bump(nt, mixh.outputs['Color'], 0.38, 0.085, (-360, -140))
    nt.links.new(b.outputs['Normal'], gl.inputs['Normal'])

    fr = _new(nt, 'ShaderNodeFresnel', (-760, -460))
    _set(fr, 'IOR', 1.333)
    mul = _new(nt, 'ShaderNodeMath', (-560, -460))
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 0.94
    add = _new(nt, 'ShaderNodeMath', (-380, -460))
    add.operation = 'ADD'
    add.inputs[1].default_value = 0.06
    nt.links.new(fr.outputs['Fac'], mul.inputs[0])
    nt.links.new(mul.outputs['Value'], add.inputs[0])
    mx = _new(nt, 'ShaderNodeMixShader', (40, 180))
    nt.links.new(add.outputs['Value'], mx.inputs[0])
    nt.links.new(tr.outputs['BSDF'], mx.inputs[1])
    nt.links.new(gl.outputs['BSDF'], mx.inputs[2])
    nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND'),
                      ('use_backface_culling', False), ('show_transparent_back', True)):
        try:
            setattr(m, attr, val)
        except Exception:
            ...  # optional: missing Blender API property is not an error
    return m


def _emission_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == 'BSDF_PRINCIPLED':
            nt.nodes.remove(n)
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    em = _new(nt, 'ShaderNodeEmission', (-200, 100))
    _set(em, 'Color', (color[0], color[1], color[2], 1.0))
    _set(em, 'Strength', strength)
    if out is not None:
        nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return m


def _sky_mat(name):
    """Horizon-to-zenith gradient with two-scale procedural cumulus + wisps."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == 'BSDF_PRINCIPLED':
            nt.nodes.remove(n)
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    tc = _new(nt, 'ShaderNodeTexCoord', (-1500, 160))
    sep = _new(nt, 'ShaderNodeSeparateXYZ', (-1280, 260))
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])

    # vertical sky gradient
    mr = _new(nt, 'ShaderNodeMapRange', (-1060, 320))
    _set(mr, 'From Min', 0.0)
    _set(mr, 'From Max', 110.0)
    _set(mr, 'To Min', 0.0)
    _set(mr, 'To Max', 1.0)
    try:
        mr.clamp = True
    except Exception:
        ...  # optional: missing Blender API property is not an error
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    sky = _ramp(nt, [
        (0.00, (0.85, 0.89, 0.94)),
        (0.045, (0.58, 0.74, 0.90)),
        (0.14, (0.30, 0.55, 0.88)),
        (0.36, (0.12, 0.33, 0.76)),
        (0.70, (0.045, 0.17, 0.56)),
        (1.00, (0.020, 0.085, 0.36)),
    ], (-820, 320))
    nt.links.new(mr.outputs['Result'], sky.inputs['Fac'])

    # cloud layer 1: billowy cumulus shapes (object coords flattened horizontally)
    mp1 = _new(nt, 'ShaderNodeMapping', (-1280, -40))
    try:
        mp1.inputs['Scale'].default_value = (0.0032, 0.0032, 0.013)
    except Exception:
        ...  # optional: missing Blender API property is not an error
    nt.links.new(tc.outputs['Object'], mp1.inputs['Vector'])
    n1 = _new(nt, 'ShaderNodeTexNoise', (-1040, -20))
    _set(n1, 'Scale', 2.6)
    _set(n1, 'Detail', 6.0)
    _set(n1, 'Roughness', 0.56)
    _set(n1, 'Distortion', 0.45)
    nt.links.new(mp1.outputs['Vector'], n1.inputs['Vector'])
    c1 = _ramp(nt, [(0.40, (0.0, 0.0, 0.0)), (0.58, (1.0, 1.0, 1.0))], (-820, -20))
    nt.links.new(n1.outputs['Fac'], c1.inputs['Fac'])

    # cloud layer 2: wispy breakup
    mp2 = _new(nt, 'ShaderNodeMapping', (-1280, -340))
    try:
        mp2.inputs['Scale'].default_value = (0.0125, 0.0125, 0.032)
    except Exception:
        ...  # optional: missing Blender API property is not an error
    nt.links.new(tc.outputs['Object'], mp2.inputs['Vector'])
    n2 = _new(nt, 'ShaderNodeTexNoise', (-1040, -320))
    _set(n2, 'Scale', 1.9)
    _set(n2, 'Detail', 4.0)
    _set(n2, 'Roughness', 0.6)
    _set(n2, 'Distortion', 0.3)
    nt.links.new(mp2.outputs['Vector'], n2.inputs['Vector'])
    c2 = _ramp(nt, [(0.29, (0.0, 0.0, 0.0)), (0.53, (1.0, 1.0, 1.0))], (-820, -320))
    nt.links.new(n2.outputs['Fac'], c2.inputs['Fac'])

    cmul = _new(nt, 'ShaderNodeMath', (-560, -180))
    cmul.operation = 'MULTIPLY'
    nt.links.new(c1.outputs['Color'], cmul.inputs[0])
    nt.links.new(c2.outputs['Color'], cmul.inputs[1])

    # keep clouds above the horizon + thin them out right at the horizon
    mra = _new(nt, 'ShaderNodeMapRange', (-1040, -600))
    _set(mra, 'From Min', 5.0)
    _set(mra, 'From Max', 36.0)
    _set(mra, 'To Min', 0.0)
    _set(mra, 'To Max', 1.0)
    try:
        mra.clamp = True
    except Exception:
        ...  # optional: missing Blender API property is not an error
    nt.links.new(sep.outputs['Z'], mra.inputs['Value'])
    cfac = _new(nt, 'ShaderNodeMath', (-340, -260))
    cfac.operation = 'MULTIPLY'
    nt.links.new(cmul.outputs['Value'], cfac.inputs[0])
    nt.links.new(mra.outputs['Result'], cfac.inputs[1])

    # cloud colour: shaded blue-grey undersides to warm sunlit tops
    ccol = _ramp(nt, [(0.42, (0.48, 0.56, 0.68)), (0.62, (0.82, 0.82, 0.82)),
                      (0.80, (0.99, 0.97, 0.93))], (-560, -420))
    nt.links.new(n1.outputs['Fac'], ccol.inputs['Fac'])

    mix = _new(nt, 'ShaderNodeMixRGB', (-60, 180))
    mix.blend_type = 'MIX'
    nt.links.new(cfac.outputs['Value'], mix.inputs['Fac'])
    nt.links.new(sky.outputs['Color'], mix.inputs['Color1'])
    nt.links.new(ccol.outputs['Color'], mix.inputs['Color2'])

    em = _new(nt, 'ShaderNodeEmission', (180, 180))
    _set(em, 'Strength', 1.08)
    nt.links.new(mix.outputs['Color'], em.inputs['Color'])
    if out is not None:
        nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return m


def build_materials():
    M = {}
    M['stucco'] = _noise_mat('M White Stucco', (0.76, 0.74, 0.69), (0.90, 0.88, 0.83),
                             nscale=2.2, detail=5.0, rough=0.56, bump_scale=38.0, bump_strength=0.055)
    M['trav'] = _brick_mat('M Travertine', (0.48, 0.38, 0.25), (0.60, 0.50, 0.36), (0.25, 0.19, 0.13),
                           bw=1.25, rh=0.62, ms=0.012, rough=0.6, bump_strength=0.12, bump_scale=28.0)
    M['conc'] = _noise_mat('M Concrete', (0.42, 0.41, 0.39), (0.55, 0.54, 0.52),
                           nscale=1.8, detail=5.0, rough=0.72, bump_scale=24.0, bump_strength=0.16)
    M['slate'] = _brick_mat('M Slate Cladding', (0.040, 0.043, 0.048), (0.105, 0.10, 0.095),
                            (0.018, 0.018, 0.020), bw=0.85, rh=0.30, ms=0.014,
                            rough=0.5, bump_strength=0.22, bump_scale=18.0, rotate_x=True)
    M['anthracite'] = _principled('M Anthracite Metal', (0.028, 0.031, 0.036), metallic=0.8, rough=0.34)
    M['steel'] = _principled('M Brushed Steel', (0.74, 0.75, 0.78), metallic=1.0, rough=0.16)
    M['teak'] = _wave_mat('M Teak Timber', (0.16, 0.088, 0.042), (0.34, 0.205, 0.105),
                          wscale=6.5, distortion=5.5, direction='Y', rough=0.45, bump_strength=0.08)
    M['walnut'] = _wave_mat('M Walnut Timber', (0.085, 0.045, 0.024), (0.255, 0.135, 0.066),
                            wscale=7.0, distortion=6.0, direction='X', rough=0.42, bump_strength=0.09)
    M['oak'] = _wave_mat('M Oak Timber', (0.33, 0.205, 0.10), (0.55, 0.38, 0.205),
                         wscale=6.0, distortion=5.0, direction='Y', rough=0.46, bump_strength=0.09)
    M['glass'] = _glass_pbr('M Architectural Glass')
    M['water'] = _water_mat('M Pool Water')
    M['pooltile'] = _brick_mat('M Pool Mosaic', (0.012, 0.15, 0.19), (0.030, 0.27, 0.31),
                               (0.20, 0.40, 0.43), bw=0.25, rh=0.25, ms=0.014,
                               rough=0.22, bump_strength=0.10, bump_scale=55.0)
    M['pooltile_wall'] = _brick_mat('M Pool Mosaic Wall', (0.022, 0.21, 0.25), (0.045, 0.33, 0.37),
                                    (0.26, 0.47, 0.50), bw=0.25, rh=0.25, ms=0.014,
                                    rough=0.28, bump_strength=0.08, bump_scale=55.0, rotate_x=True)
    M['lawn'] = _grass_mat('M Lawn Grass Clean')
    M['leaf_dark'] = _noise_mat('M Foliage Deep', (0.012, 0.038, 0.012), (0.050, 0.105, 0.032),
                                nscale=1.5, detail=6.0, rough=0.78, bump_scale=5.5, bump_strength=0.22)
    M['leaf_mid'] = _noise_mat('M Foliage Mid', (0.026, 0.062, 0.020), (0.095, 0.155, 0.048),
                               nscale=1.4, detail=6.0, rough=0.78, bump_scale=5.5, bump_strength=0.22)
    M['leaf_light'] = _noise_mat('M Foliage Olive', (0.058, 0.098, 0.032), (0.175, 0.225, 0.080),
                                 nscale=1.3, detail=5.0, rough=0.74, bump_scale=5.5, bump_strength=0.20, sheen=0.15)
    M['leaf_olive'] = _noise_mat('M Foliage Olive Dry', (0.055, 0.080, 0.034), (0.145, 0.165, 0.062),
                                 nscale=1.1, detail=5.0, rough=0.80, bump_scale=4.5, bump_strength=0.18)
    M['cypress'] = _noise_mat('M Cypress Needles', (0.009, 0.028, 0.014), (0.044, 0.084, 0.032),
                              nscale=1.9, detail=6.0, rough=0.82, bump_scale=7.0, bump_strength=0.25)
    M['bark'] = _noise_mat('M Bark', (0.048, 0.036, 0.026), (0.13, 0.095, 0.065),
                           nscale=5.5, detail=6.0, rough=0.9, bump_scale=18.0, bump_strength=0.35)
    M['soil'] = _noise_mat('M Planter Soil', (0.030, 0.022, 0.016), (0.070, 0.050, 0.035),
                           nscale=10.0, detail=5.0, rough=0.95, bump_scale=35.0, bump_strength=0.22)
    M['mulch'] = _noise_mat('M Bark Mulch', (0.026, 0.019, 0.012), (0.085, 0.058, 0.034),
                            nscale=4.5, detail=5.0, rough=0.95, bump_scale=24.0, bump_strength=0.20)
    M['grass_orn'] = _noise_mat('M Ornamental Grass Gold', (0.15, 0.17, 0.052), (0.44, 0.39, 0.135),
                                nscale=1.6, detail=4.0, rough=0.82, bump_strength=0.0)
    M['grass_green'] = _noise_mat('M Ornamental Grass Green', (0.042, 0.098, 0.026), (0.155, 0.225, 0.072),
                                  nscale=1.6, detail=4.0, rough=0.82, bump_strength=0.0)
    M['lav_leaf'] = _noise_mat('M Lavender Foliage', (0.10, 0.145, 0.105), (0.24, 0.285, 0.21),
                                nscale=2.4, detail=4.0, rough=0.88, bump_scale=12.0, bump_strength=0.08)
    M['lav_stem'] = _principled('M Lavender Stem', (0.12, 0.185, 0.105), rough=0.80)
    M['lav_flower'] = _noise_mat('M Lavender Bloom', (0.105, 0.040, 0.26), (0.36, 0.20, 0.63),
                                 nscale=2.8, detail=3.0, rough=0.74, bump_strength=0.0, p0=0.25, p1=0.70)
    M['fabric'] = _noise_mat('M Sofa Boucle', (0.50, 0.46, 0.40), (0.69, 0.65, 0.58),
                             nscale=12.0, detail=4.0, rough=0.88, bump_scale=55.0, bump_strength=0.18, sheen=0.35)
    M['rug'] = _noise_mat('M Wool Rug', (0.38, 0.34, 0.27), (0.54, 0.49, 0.41),
                          nscale=18.0, detail=4.0, rough=0.9, bump_scale=80.0, bump_strength=0.25, sheen=0.3)
    M['curtain'] = _noise_mat('M Linen Curtain', (0.60, 0.56, 0.48), (0.78, 0.74, 0.66),
                              nscale=9.0, detail=4.0, rough=0.9, bump_scale=48.0, bump_strength=0.14, sheen=0.4)
    M['cushion_rust'] = _noise_mat('M Cushion Rust', (0.32, 0.085, 0.035), (0.54, 0.18, 0.075),
                                   nscale=14.0, detail=4.0, rough=0.88, bump_scale=60.0, bump_strength=0.16, sheen=0.3)
    M['cushion_olive'] = _noise_mat('M Cushion Olive', (0.12, 0.14, 0.05), (0.26, 0.28, 0.105),
                                    nscale=14.0, detail=4.0, rough=0.88, bump_scale=60.0, bump_strength=0.16, sheen=0.3)
    M['warm_wall'] = _noise_mat('M Warm Interior Plaster', (0.50, 0.42, 0.32), (0.72, 0.63, 0.50),
                                nscale=2.0, detail=5.0, rough=0.86, bump_scale=30.0, bump_strength=0.045)
    M['ceiling_white'] = _noise_mat('M Ceiling White', (0.68, 0.65, 0.58), (0.84, 0.81, 0.74),
                                    nscale=2.0, detail=4.0, rough=0.82, bump_strength=0.0)
    M['reveal'] = _principled('M Dark Reveal', (0.030, 0.036, 0.045), rough=0.55)
    M['emit_warm'] = _emission_mat('M Warm LED', (1.0, 0.58, 0.27), 3.2)
    M['emit_aqua'] = _emission_mat('M Aqua Pool LED', (0.08, 0.72, 0.86), 3.5)
    M['art_teal'] = _noise_mat('M Art Teal', (0.020, 0.15, 0.16), (0.065, 0.34, 0.34),
                               nscale=1.1, detail=3.0, rough=0.7, bump_strength=0.0)
    M['art_ochre'] = _noise_mat('M Art Ochre', (0.34, 0.18, 0.035), (0.62, 0.38, 0.10),
                                nscale=1.3, detail=3.0, rough=0.7, bump_strength=0.0)
    M['art_rust'] = _noise_mat('M Art Rust', (0.28, 0.06, 0.025), (0.55, 0.16, 0.06),
                               nscale=1.4, detail=3.0, rough=0.7, bump_strength=0.0)
    M['hill_wall'] = _haze_noise_mat('M Hill Village Stucco', (0.66, 0.58, 0.45), (0.86, 0.80, 0.67),
                                     0.35, (0.70, 0.60, 0.45), 0.035, rough=0.9)
    M['terracotta'] = _haze_noise_mat('M Terracotta Roof', (0.30, 0.10, 0.040), (0.55, 0.22, 0.08),
                                      0.45, (0.45, 0.18, 0.06), 0.05, rough=0.85)
    M['hill_dark'] = _principled('M Hill Window', (0.018, 0.022, 0.030), rough=0.25, metallic=0.2)
    M['ridge_meadow'] = _haze_noise_mat('M Ridge Meadow', (0.034, 0.066, 0.024), (0.085, 0.125, 0.045),
                                        0.030, (0.08, 0.12, 0.055), 0.10, rough=1.0)
    M['ridge_foothill'] = _haze_noise_mat('M Ridge Foothill', (0.040, 0.070, 0.055), (0.075, 0.110, 0.075),
                                          0.022, (0.19, 0.27, 0.30), 0.32, rough=1.0)
    M['ridge_mountain'] = _haze_noise_mat('M Ridge Mountain', (0.045, 0.075, 0.100), (0.085, 0.120, 0.150),
                                          0.014, (0.30, 0.40, 0.52), 0.62, rough=1.0)
    M['sky'] = _sky_mat('M Cloud Sky')
    return M


# ============================================================ mesh helpers
def add_fine_bevel(o, width=0.004, segments=2):
    """Pre-empt the wrapper's bbox-scaled bevel on thin parts (glass, slats, frames)."""
    try:
        mod = o.modifiers.new(name="FineBevel", type="BEVEL")
        mod.width = width
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(30.0)
    except Exception:
        ...  # optional: missing Blender API property is not an error


def add_box(name, b, mat, fine=False):
    x0, x1, y0, y1, z0, z1 = b
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0))
    o = bpy.context.active_object
    o.name = name
    o.data.name = name
    o.scale = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    o.data.materials.append(mat)
    if fine:
        add_fine_bevel(o)
    return o


def add_rbox(name, c, s, rot, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=c)
    o = bpy.context.active_object
    o.name = name
    o.data.name = name
    o.scale = s
    o.rotation_euler = tuple(math.radians(a) for a in rot)
    o.data.materials.append(mat)
    return o


def _bm_box(bm, b):
    x0, x1, y0, y1, z0, z1 = b
    vs = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in f])


def _finish_bm(bm, name, mats):
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    SCENE.collection.objects.link(o)
    if not isinstance(mats, (list, tuple)):
        mats = [mats]
    for m in mats:
        o.data.materials.append(m)
    return o


def add_joined(name, boxes, mat, fine=False):
    bm = bmesh.new()
    for b in boxes:
        _bm_box(bm, b)
    o = _finish_bm(bm, name, mat)
    if fine:
        add_fine_bevel(o)
    return o


def add_clusters(name, blobs, mat, subdiv=2, lump=0.06, seed=0):
    bm = bmesh.new()
    rnd = random.Random(seed)
    for (c, r) in blobs:
        res = bmesh.ops.create_icosphere(bm, subdivisions=int(subdiv), radius=1.0)
        ph1 = rnd.uniform(0.0, 6.2832)
        ph2 = rnd.uniform(0.0, 6.2832)
        ph3 = rnd.uniform(0.0, 6.2832)
        for v in res['verts']:
            x, y, z = v.co
            if lump > 0:
                k = 1.0 + lump * (0.55 * math.sin(3.1 * x + ph1) * math.cos(2.7 * y + ph2)
                                  + 0.45 * math.sin(4.3 * z + ph3))
            else:
                k = 1.0
            v.co = Vector((c[0] + x * r[0] * k, c[1] + y * r[1] * k, c[2] + z * r[2] * k))
    return _finish_bm(bm, name, mat)


def add_limbs(name, limbs, mat):
    bm = bmesh.new()
    for (p0, p1, r0, r1) in limbs:
        p0v = Vector(p0)
        p1v = Vector(p1)
        d = p1v - p0v
        L = d.length
        if L < 1e-5:
            continue
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized())
        M = Matrix.Translation((p0v + p1v) / 2.0) @ quat.to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10,
                              radius1=max(0.004, r0), radius2=max(0.003, r1), depth=L, matrix=M)
    return _finish_bm(bm, name, mat)


def _blade(bm, base, mid, tip, w0, w1, t0, t1, dirv, mat_index=0):
    d = Vector(dirv).normalized()
    p = Vector((-d.y, d.x, 0.0))
    q = Vector((d.x, d.y, 0.0))
    if p.length < 1e-5:
        p = Vector((1.0, 0.0, 0.0))
    ring0 = [base + p * (w0 / 2) + q * (t0 / 2), base - p * (w0 / 2) + q * (t0 / 2),
             base - p * (w0 / 2) - q * (t0 / 2), base + p * (w0 / 2) - q * (t0 / 2)]
    ring1 = [mid + p * (w1 / 2) + q * (t1 / 2), mid - p * (w1 / 2) + q * (t1 / 2),
             mid - p * (w1 / 2) - q * (t1 / 2), mid + p * (w1 / 2) - q * (t1 / 2)]
    v0 = [bm.verts.new(v) for v in ring0]
    v1 = [bm.verts.new(v) for v in ring1]
    vt = bm.verts.new(tip)
    faces = []
    for i in range(4):
        j = (i + 1) % 4
        faces.append(bm.faces.new((v0[i], v0[j], v1[j], v1[i])))
        faces.append(bm.faces.new((v1[i], v1[j], vt)))
    faces.append(bm.faces.new((v0[3], v0[2], v0[1], v0[0])))
    for f in faces:
        f.material_index = mat_index


def add_tuft(name, c, radius, height, count, seed, mat):
    rnd = random.Random(seed)
    bm = bmesh.new()
    cx, cy, cz = c
    for i in range(int(count)):
        ang = rnd.uniform(0.0, 6.2832)
        d = Vector((math.cos(ang), math.sin(ang), 0.0))
        r0 = radius * rnd.uniform(0.02, 0.22)
        rm = radius * rnd.uniform(0.42, 0.72)
        rt = radius * rnd.uniform(0.70, 1.15)
        hm = height * rnd.uniform(0.48, 0.66)
        ht = height * rnd.uniform(0.78, 1.08)
        base = Vector((cx, cy, cz - 0.03)) + d * r0
        mid = Vector((cx, cy, cz + hm)) + d * rm
        tip = Vector((cx, cy, cz + ht)) + d * rt
        w0 = rnd.uniform(0.030, 0.046)
        _blade(bm, base, mid, tip, w0, w0 * 0.78, 0.010, 0.006, d)
    return _finish_bm(bm, name, mat)


def add_spikes(name, c, radius, height, count, seed, mat_stem, mat_tip):
    rnd = random.Random(seed)
    bm = bmesh.new()
    cx, cy, cz = c
    for i in range(int(count)):
        ang = rnd.uniform(0.0, 6.2832)
        d = Vector((math.cos(ang), math.sin(ang), 0.0))
        r0 = radius * rnd.uniform(0.02, 0.28)
        rt = radius * rnd.uniform(0.38, 1.06)
        ht = height * rnd.uniform(0.70, 1.08)
        base = Vector((cx, cy, cz - 0.02)) + d * r0
        tip = Vector((cx, cy, cz + ht)) + d * rt
        mid = base.lerp(tip, 0.55)
        _blade(bm, base, mid, tip, 0.013, 0.009, 0.005, 0.004, d, 0)  # stem
        # violet flower spike at the stem tip
        n0 = len(bm.faces)
        fz = ht * 0.90
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in res['verts']:
            x, y, z = v.co
            v.co = Vector((tip.x + x * 0.033, tip.y + y * 0.033, tip.z + 0.055 + z * 0.105))
        bm.faces.ensure_lookup_table()
        for fi in range(n0, len(bm.faces)):
            bm.faces[fi].material_index = 1
    return _finish_bm(bm, name, [mat_stem, mat_tip])


def add_ridge(p, mat):
    x0, x1 = p["x0"], p["x1"]
    y0, depth, base_z = p["y"], p["depth"], p["base_z"]
    peaks = p["peaks"]
    nx = 78
    ys = [0.0, 0.34, 0.66, 0.87, 1.0]
    fs = [0.0, 0.30, 0.67, 0.90, 1.0]

    def height(x):
        h = 0.0
        for (cx, w, hh) in peaks:
            h += hh * math.exp(-((x - cx) / w) ** 2)
        if h > 1e-4:
            h *= 1.0 + 0.055 * math.sin(x * 0.31 + 1.7) + 0.03 * math.sin(x * 0.77 + 0.4)
        return max(0.0, h)

    bm = bmesh.new()
    grid = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        h = height(x)
        col = []
        for j, fy in enumerate(ys):
            col.append(bm.verts.new((x, y0 + fy * depth, base_z + h * fs[j])))
        grid.append(col)
    for i in range(nx):
        for j in range(len(ys) - 1):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    o = _finish_bm(bm, p["name"], mat)
    return o


def add_gables(name, roofs, mat):
    bm = bmesh.new()
    for (x0, x1, y0, y1, z0, z1) in roofs:
        ym = (y0 + y1) * 0.5
        v = [bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
             bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
             bm.verts.new((x0, ym, z1)), bm.verts.new((x1, ym, z1))]
        for f in ((0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)):
            bm.faces.new([v[i] for i in f])
    return _finish_bm(bm, name, mat)


def add_water(name, b, mat):
    x0, x1, y0, y1, z0, z1 = b
    nx, ny = 38, 18
    zm = (z0 + z1) * 0.5
    bm = bmesh.new()
    grid = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        col = []
        for j in range(ny + 1):
            y = y0 + (y1 - y0) * j / ny
            z = zm + 0.0045 * math.sin(x * 4.1 + y * 2.3) + 0.0030 * math.sin(y * 7.0 - x * 1.8) \
                + 0.0020 * math.sin(x * 9.3 + y * 3.1)
            col.append(bm.verts.new((x, y, z)))
        grid.append(col)
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    return _finish_bm(bm, name, mat)


def add_cyljoin(name, cyls, mat, fine=False):
    bm = bmesh.new()
    for (cx, cy, cz, r, d, ax) in cyls:
        if ax == 'Z':
            M = Matrix.Translation((cx, cy, cz))
        elif ax == 'Y':
            M = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(math.radians(90.0), 4, 'X')
        else:
            M = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(math.radians(90.0), 4, 'Y')
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=18,
                              radius1=r, radius2=r, depth=d, matrix=M)
    o = _finish_bm(bm, name, mat)
    if fine:
        add_fine_bevel(o, 0.003)
    return o


def add_sky(p, mat):
    r = p["radius"]
    depth = p["z1"] - p["z0"]
    zc = (p["z1"] + p["z0"]) / 2.0
    bpy.ops.mesh.primitive_cylinder_add(vertices=p["verts"], radius=r, depth=depth,
                                        end_fill_type='NOTHING', location=(0.0, 0.0, zc))
    o = bpy.context.active_object
    o.name = p["name"]
    o.data.name = p["name"]
    o.data.materials.append(mat)
    # flip normals inward so the sky is visible from inside the dome in any viewer
    try:
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.flip_normals()
        bpy.ops.object.mode_set(mode='OBJECT')
    except Exception:
        ...  # optional: missing Blender API property is not an error
    return o


# ============================================================ camera & lights
def setup_camera():
    cam = CAM
    cd = bpy.data.cameras.new('Villa Camera')
    cd.lens = cam["lens"]
    cd.sensor_width = cam["sensor"]
    cd.clip_start = 0.1
    cd.clip_end = 2500.0
    co = bpy.data.objects.new('Villa Camera', cd)
    co.location = cam["loc"]
    tgt = Vector(cam["target"])
    co.rotation_euler = (tgt - Vector(cam["loc"])).to_track_quat('-Z', 'Y').to_euler()
    SCENE.collection.objects.link(co)
    SCENE.camera = co
    return co


def setup_lights():
    for L in LIGHTS:
        ld = bpy.data.lights.new(L["name"], L["type"])
        ld.energy = L["energy"]
        ld.color = L["color"]
        try:
            ld.specular_factor = L.get("spec", 1.0)
        except Exception:
            ...  # optional: missing Blender API property is not an error
        if L["type"] == 'SUN':
            ld.angle = math.radians(L.get("angle_deg", 1.0))
            lo = bpy.data.objects.new(L["name"], ld)
            lo.location = (-L["dir"][0] * 30.0, -L["dir"][1] * 30.0, 40.0)
            lo.rotation_euler = Vector(L["dir"]).normalized().to_track_quat('-Z', 'Y').to_euler()
        elif L["type"] == 'AREA':
            ld.shape = 'SQUARE'
            ld.size = L.get("size", 5.0)
            lo = bpy.data.objects.new(L["name"], ld)
            lo.location = L["loc"]
            d = Vector(L["target"]) - Vector(L["loc"])
            lo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        else:
            try:
                ld.shadow_soft_size = L.get("radius", 0.1)
            except Exception:
                ...  # optional: missing Blender API property is not an error
            lo = bpy.data.objects.new(L["name"], ld)
            lo.location = L["loc"]
        SCENE.collection.objects.link(lo)


# ============================================================ build
def build_scene():
    global MATS
    MATS = build_materials()
    for p in build_parts():
        k = p["k"]
        mat = MATS[p["mat"]]
        fine = bool(p.get("fine", False))
        if k == "box":
            add_box(p["name"], p["b"], mat, fine)
        elif k == "joined":
            add_joined(p["name"], p["boxes"], mat, fine)
        elif k == "rbox":
            add_rbox(p["name"], p["c"], p["s"], p["rot"], mat)
        elif k == "clusters":
            add_clusters(p["name"], p["blobs"], mat, p.get("subdiv", 2), p.get("lump", 0.06), p.get("seed", 0))
        elif k == "limbs":
            add_limbs(p["name"], p["limbs"], mat)
        elif k == "tuft":
            add_tuft(p["name"], p["c"], p["radius"], p["height"], p["count"], p["seed"], mat)
        elif k == "spikes":
            add_spikes(p["name"], p["c"], p["radius"], p["height"], p["count"], p["seed"],
                       mat, MATS[p["mat_tip"]])
        elif k == "ridge":
            add_ridge(p, mat)
        elif k == "gables":
            add_gables(p["name"], p["roofs"], mat)
        elif k == "water":
            add_water(p["name"], p["b"], mat)
        elif k == "cyljoin":
            add_cyljoin(p["name"], p["cyls"], mat, fine)
        elif k == "sky":
            add_sky(p, mat)
        else:
            raise ValueError("Unknown part kind: %s" % k)
    setup_camera()
    setup_lights()
    bpy.context.view_layer.update()


def diagnostics():
    """Replicates the wrapper framing check on the REAL scene bounds."""
    from bpy_extras.object_utils import world_to_camera_view as w2c
    bpy.context.view_layer.update()
    items = []
    for o in SCENE.objects:
        if o.type != 'MESH':
            continue
        cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        d = max((a - b).length for a in cs for b in cs)
        items.append((d, o, cs))
    ds = sorted(x[0] for x in items)
    med = ds[len(ds) // 2]
    skip = ('floor', 'plane', 'ground', 'backdrop', 'cyclorama')
    keep = [(d, o, cs) for d, o, cs in items if d <= med * 5.0 and not any(w in o.name.lower() for w in skip)]
    xs, ys, bad = [], [], []
    for d, o, cs in keep:
        for c in cs:
            pr = w2c(SCENE, SCENE.camera, c)
            xs.append(pr.x)
            ys.append(pr.y)
            if pr.z <= 0 or pr.x < 0.03 or pr.x > 0.97 or pr.y < 0.03 or pr.y > 0.97:
                bad.append((o.name, round(pr.x, 3), round(pr.y, 3)))
    fill = max(max(xs) - min(xs), max(ys) - min(ys)) if xs else 0.0
    out = {
        "meshes": len(items), "materials": len(MATS),
        "res": [SCENE.render.resolution_x, SCENE.render.resolution_y],
        "median_diag": round(med, 2), "keep": len(keep), "fill": round(fill, 3),
        "needs_refit": bool(bad) or fill < 0.5, "bad": bad[:12],
    }
    print("VILLA_DIAG " + json.dumps(out))


build_scene()
diagnostics()

# Wrapper-defined finishing (idempotent; wrapper calls it again in its finally).
try:
    nexus_finish()  # noqa: F821  (defined by the Nexus wrapper)
except Exception as exc:
    print("VILLA_FINISH_NOTE", exc)

try:
    glb = os.path.join(os.getcwd(), "zamonaviy_villa.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', export_apply=True)
    print("VILLA_GLB", glb, os.path.getsize(glb) if os.path.isfile(glb) else -1)
except Exception as exc:
    print("VILLA_GLB_NOTE", exc)
