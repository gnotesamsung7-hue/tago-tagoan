"""St. Gabriel campus props and landmarks for Matthew and Xian's Tago Tagoan.

Run:  python3 make_st_gabriel_props.py OUTDIR [model ...]
Builds each model in a fresh Blender scene and saves <name>.glb, <name>.blend
and preview PNGs (front, 3/4, top; light and dark).

Units: 1 Blender unit = 1 game tile (about 1 m). Z up, front faces -Y,
origin at the base centre of the footprint. Low-poly, Principled BSDF only.
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector

PAL = {  # Filipino public-school colours from Mark's photos + game accent
    'green': '#2e7d4f', 'green_dk': '#1f5a39', 'leaf': '#2f7a3a', 'leaf2': '#3f9147',
    'peach': '#f1c39b', 'cream': '#f3e6c4', 'mint': '#a8dcc0', 'teal': '#1f9e94',
    'blue': '#2d6cb5', 'blue_lt': '#4aa3df', 'wood': '#b98a55', 'wood_dk': '#7a5235',
    'bark': '#5a3e2b', 'steel': '#8a9aa6', 'steel_lt': '#c9d1d6', 'concrete': '#bdb6a8',
    'board': '#2f5a43', 'chalk': '#eef2ea', 'maroon': '#7b2d3b', 'gold': '#ffc857',
    'white': '#f4f4f2', 'orange': '#e8732c', 'soil': '#4a3424', 'block': '#9c968a',
    'tile_blue': '#1565c0', 'dark': '#22252a', 'red': '#c62828', 'red_dk': '#7f1d1d', 'glass': '#bfe6f2',
    'can1': '#e53935', 'can2': '#43a047', 'can3': '#1e88e5', 'can4': '#fdd835',
}


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]


_MATS = {}


def mat(key, rough=0.8, metal=0.0, emit=0.0, double=False):
    name = f'{key}{"_2s" if double else ""}'
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    col = srgb(PAL[key])
    b.inputs['Base Color'].default_value = col
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = col
        b.inputs['Emission Strength'].default_value = emit
    m.use_backface_culling = not double
    m.diffuse_color = col  # Workbench preview colour
    _MATS[name] = m
    return m


PARTS = []


def _add(obj, m):
    obj.data.materials.append(m)
    PARTS.append(obj)
    return obj


def box(sx, sy, sz, x=0, y=0, z=0, m='concrete', rz=0, rx=0, ry=0, **k):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + sz / 2), rotation=(rx, ry, rz))
    o = bpy.context.active_object
    o.scale = (sx, sy, sz)
    return _add(o, mat(m, **k))


def cyl(r, h, x=0, y=0, z=0, m='steel', v=8, r2=None, rx=0, ry=0, rz=0, **k):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=(x, y, z), rotation=(rx, ry, rz))
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=h, location=(x, y, z), rotation=(rx, ry, rz))
    o = bpy.context.active_object
    if rx == 0 and ry == 0:
        o.location.z = z + h / 2
    return _add(o, mat(m, **k))


def ico(r, x, y, z, m='leaf', sub=1, sz=1.0, sx=1.0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=(x, y, z))
    o = bpy.context.active_object
    o.scale = (sx, sx, sz)
    return _add(o, mat(m))


def torus(R, r, x, y, z, m='orange', rx=0, seg=16):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=seg, minor_segments=4,
                                     location=(x, y, z), rotation=(rx, 0, 0))
    return _add(bpy.context.active_object, mat(m))


def mesh_from(verts, faces, m, double=True, name='part'):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return _add(o, mat(m, double=double))


def text(body, size, x, y, z, m='white', rz=0, extrude=0.012):
    cu = bpy.data.curves.new('txt', 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.resolution_u = 2
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    o = bpy.data.objects.new('txt', cu)
    bpy.context.collection.objects.link(o)
    o.location = (x, y, z)
    o.rotation_euler = (math.pi / 2, 0, rz)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    t = bpy.data.objects.new('txtm', me)
    bpy.context.collection.objects.link(t)
    t.matrix_world = o.matrix_world.copy()
    bpy.data.objects.remove(o)
    me.materials.clear()
    return _add(t, mat(m))


def finish(name):
    """Join all parts into one object named after the model, apply transforms."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in PARTS:
        o.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(PARTS) > 1:
        bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    o.data.name = name
    # merge duplicate materials left over from joins
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.0005)
    bpy.ops.object.mode_set(mode='OBJECT')
    for p in o.data.polygons:
        p.use_smooth = False
    PARTS.clear()
    return o


# ------------------------------------------------------------------ models

def armchairs():
    """Two blue metal classroom armchairs side by side (2 x 1 tile footprint)."""
    for cx in (-0.5, 0.5):
        box(0.42, 0.40, 0.035, cx, -0.02, 0.30, 'blue', rough=0.45, metal=0.5)          # seat
        box(0.42, 0.035, 0.26, cx, 0.19, 0.36, 'blue', rough=0.45, metal=0.5, rx=-0.12)  # backrest
        for lx in (-0.18, 0.18):
            for ly in (-0.17, 0.17):
                cyl(0.016, 0.30, cx + lx, ly, 0, 'steel', v=6, metal=0.7, rough=0.35)
        cyl(0.016, 0.22, cx + 0.19, 0.17, 0.30, 'steel', v=6, metal=0.7, rough=0.35)    # back post R
        cyl(0.016, 0.22, cx - 0.19, 0.17, 0.30, 'steel', v=6, metal=0.7, rough=0.35)    # back post L
        box(0.16, 0.40, 0.025, cx + 0.28, -0.10, 0.50, 'wood', rough=0.6)              # writing tablet
        cyl(0.014, 0.20, cx + 0.25, 0.06, 0.30, 'steel', v=6, metal=0.7)                # tablet post
        box(0.40, 0.30, 0.015, cx, -0.02, 0.06, 'steel', metal=0.6)                     # book rack
    return finish('armchairs')


def blackboard():
    """Green chalkboard with wooden frame, mounted flat on a wall (back at y=0)."""
    W, H, z0 = 2.5, 0.9, 0.38
    box(W, 0.03, H, 0, -0.015, z0, 'board', rough=0.95)
    for z in (z0 - 0.03, z0 + H):
        box(W + 0.08, 0.05, 0.04, 0, -0.025, z, 'wood_dk', rough=0.6)
    for x in (-W / 2 - 0.02, W / 2 + 0.02):
        box(0.04, 0.05, H + 0.07, x, -0.025, z0 - 0.03, 'wood_dk', rough=0.6)
    box(W, 0.09, 0.03, 0, -0.06, z0 - 0.05, 'wood', rough=0.6)                         # chalk ledge
    for (x, z, w) in [(-0.8, 1.05, 0.55), (-0.85, 0.95, 0.42), (-0.75, 0.85, 0.6), (0.35, 1.05, 0.7),
                      (0.25, 0.9, 0.35), (0.6, 0.78, 0.5), (-0.2, 0.6, 0.9)]:
        box(w, 0.006, 0.018, x, -0.033, z, 'chalk', rough=1.0)
    box(0.07, 0.025, 0.02, 0.9, -0.08, z0 - 0.02, 'chalk')                               # chalk stick
    box(0.12, 0.05, 0.04, 1.0, -0.08, z0 - 0.02, 'dark')                                 # eraser
    return finish('blackboard')


def stand_fan():
    """Classroom stand fan with blue blades."""
    cyl(0.17, 0.035, 0, 0, 0, 'steel_lt', v=12, metal=0.3)
    cyl(0.018, 0.80, 0, 0, 0.03, 'steel_lt', v=6, metal=0.6)
    cyl(0.07, 0.14, 0, 0.02, 0.88, 'steel_lt', v=10, rx=math.pi / 2, metal=0.3)
    torus(0.23, 0.008, 0, -0.07, 0.88, 'steel', rx=math.pi / 2, seg=18)
    torus(0.23, 0.008, 0, -0.13, 0.88, 'steel', rx=math.pi / 2, seg=18)
    for i in range(8):
        a = i / 8 * math.pi * 2
        box(0.006, 0.07, 0.006, math.cos(a) * 0.23, -0.10, 0.88 + math.sin(a) * 0.23, 'steel')
    for i in range(3):
        a = i / 3 * math.pi * 2 + 0.3
        b = ico(0.1, math.cos(a) * 0.11, -0.10, 0.88 + math.sin(a) * 0.11, 'blue_lt', sub=1, sz=1.0, sx=1.0)
        b.scale = (0.85, 0.12, 0.42)
        b.rotation_euler = (0, -a, 0)
    cyl(0.035, 0.03, 0, -0.14, 0.88, 'blue_lt', v=10, rx=math.pi / 2)
    return finish('stand_fan')


def mango_tree():
    """Shady mango tree, low-poly canopy clusters (trunk fits one tile)."""
    cyl(0.16, 1.7, 0, 0, 0, 'bark', v=7, r2=0.10, rough=1.0)
    for (a, l) in [(0.6, 0.9), (2.5, 0.8), (4.3, 0.85)]:
        cyl(0.07, l, math.cos(a) * 0.25, math.sin(a) * 0.25, 1.55, 'bark', v=5, r2=0.04,
            rx=math.sin(a) * 0.7, ry=-math.cos(a) * 0.7)
    blobs = [(0, 0, 2.55, 1.05, 'leaf'), (0.75, 0.3, 2.25, 0.8, 'leaf2'), (-0.7, 0.4, 2.3, 0.78, 'leaf'),
             (0.2, -0.75, 2.25, 0.8, 'leaf2'), (-0.35, -0.55, 2.7, 0.7, 'leaf2'), (0.45, 0.65, 2.85, 0.6, 'leaf'),
             (-0.85, -0.3, 2.05, 0.6, 'leaf2'), (0.9, -0.45, 2.0, 0.55, 'leaf')]
    for (x, y, z, r, m) in blobs:
        ico(r, x, y, z, m, sub=1, sz=0.8)
    for i in range(5):  # a few hanging mangoes
        a = i * 1.3
        ico(0.06, math.cos(a) * 0.9, math.sin(a) * 0.9, 1.75, 'gold', sub=1, sz=1.4)
    return finish('mango_tree')


def covered_court():
    """B-23 covered court: steel columns, arched green roof, hoops, court lines.
    Footprint 15 x 17 tiles. Columns sit at tile centres x=+-7, y=-8..8 step 4."""
    xs, ys = (-7, 7), (-8, -4, 0, 4, 8)
    H0, rise, half = 3.0, 1.1, 7.6
    for x in xs:
        for y in ys:
            box(0.24, 0.24, H0, x, y, 0, 'steel', metal=0.5, rough=0.5)
        box(0.18, 16.6, 0.24, x, 0, H0 - 0.12, 'steel', metal=0.5, rough=0.5)        # eave beam
    def arch_z(x):
        return H0 + rise * math.cos(math.pi * x / (2 * half))
    n = 16
    verts, faces = [], []
    for i in range(n + 1):
        x = -half + 2 * half * i / n
        z = arch_z(x) + 0.02
        verts += [(x, -8.7, z), (x, 8.7, z)]
    for i in range(n):
        a = 2 * i
        faces.append((a, a + 2, a + 3, a + 1))
    mesh_from(verts, faces, 'green', name='roof')
    for i in range(0, n + 1, 2):                                                       # corrugation ribs
        x = -half + 2 * half * i / n
        box(0.05, 17.4, 0.03, x, 0, arch_z(x) + 0.02, 'green_dk')
    for y in ys:                                                                        # arched trusses
        for i in range(n):
            x0 = -half + 2 * half * i / n
            x1 = -half + 2 * half * (i + 1) / n
            z0, z1 = arch_z(x0) - 0.12, arch_z(x1) - 0.12
            L = math.hypot(x1 - x0, z1 - z0)
            box(L, 0.1, 0.1, (x0 + x1) / 2, y, (z0 + z1) / 2 - 0.05, 'steel', ry=-math.atan2(z1 - z0, x1 - x0), metal=0.5)
        box(14.0, 0.06, 0.06, 0, y, H0 - 0.1, 'steel', metal=0.5)                       # tie rod
    for s in (-1, 1):                                                                   # basketball hoops
        y = s * 7.7
        box(0.12, 0.12, 2.0, 0, y + s * 0.35, 0, 'steel', metal=0.5)
        box(1.0, 0.05, 0.62, 0, y, 1.85, 'white')
        box(0.36, 0.055, 0.26, 0, y, 1.95, 'orange')
        box(0.32, 0.06, 0.22, 0, y, 1.97, 'white')
        torus(0.17, 0.014, 0, y - s * 0.25, 1.95, 'orange', seg=14)
        box(0.05, 0.3, 0.03, 0, y - s * 0.1, 1.94, 'orange')
    L = 'white'
    def strip(x0, y0, x1, y1, w=0.06):
        L_ = math.hypot(x1 - x0, y1 - y0)
        box(L_ + w, w, 0.004, (x0 + x1) / 2, (y0 + y1) / 2, 0.01, L, rz=math.atan2(y1 - y0, x1 - x0))
    for (a, b, c, d) in [(-6.4, -7.9, 6.4, -7.9), (-6.4, 7.9, 6.4, 7.9), (-6.4, -7.9, -6.4, 7.9),
                         (6.4, -7.9, 6.4, 7.9), (-6.4, 0, 6.4, 0)]:
        strip(a, b, c, d)
    seg = 20
    for i in range(seg):
        a0, a1 = i / seg * 2 * math.pi, (i + 1) / seg * 2 * math.pi
        strip(math.cos(a0) * 1.6, math.sin(a0) * 1.6, math.cos(a1) * 1.6, math.sin(a1) * 1.6, 0.05)
    for s in (-1, 1):
        y0, y1 = s * 7.9, s * 5.0
        strip(-1.2, y0, -1.2, y1); strip(1.2, y0, 1.2, y1); strip(-1.2, y1, 1.2, y1)
    return finish('covered_court')


def school_stage():
    """B-27 stage with B-26 behind it: platform, peach walls, green roof, curtains, name banner.
    Footprint 10 x 6 tiles, front faces -Y toward the covered court."""
    box(10, 4.6, 0.45, 0, 0.5, 0, 'concrete', rough=0.9)                              # platform
    box(10.06, 0.08, 0.06, 0, -1.8, 0.42, 'wood_dk')                                  # front lip
    for i, (w, d) in enumerate([(2.2, 0.35), (2.2, 0.35), (2.2, 0.35)]):
        box(w, d, 0.15 * (3 - i), 0, -1.95 - 0.35 * (2 - i) + 0.0, 0, 'concrete')          # steps
    box(10, 0.25, 2.7, 0, 2.8, 0, 'peach')                                            # back wall
    for x in (-4.9, 4.9):
        box(0.25, 4.8, 2.7, x, 0.5, 0, 'peach')                                       # side walls
        box(0.3, 0.3, 2.75, x, -1.9, 0, 'cream')                                       # front pillars
    verts = [(-5.3, -2.3, 2.62), (5.3, -2.3, 2.62), (5.3, 3.2, 2.95), (-5.3, 3.2, 2.95)]
    mesh_from(verts, [(0, 1, 2, 3)], 'green', name='roof')
    box(10.2, 0.2, 0.38, 0, -1.95, 2.28, 'green_dk')                                  # proscenium beam
    for s in (-1, 1):
        for i in range(5):
            box(0.28, 0.16, 2.0, s * (4.55 - i * 0.22), -1.65 + (i % 2) * 0.06, 0.45, 'maroon', rough=0.95)
    box(5.4, 0.06, 0.62, 0, 2.64, 1.1, 'gold', rough=0.5)                              # banner
    text('ST. GABRIEL', 0.42, 0, 2.6, 1.42, 'maroon', rz=0)
    box(1.2, 0.5, 0.9, -3.0, 2.3, 0.45, 'wood')                                        # lectern & props
    box(0.5, 0.45, 0.95, 2.6, -0.6, 0.45, 'wood_dk')
    cyl(0.03, 1.9, 4.1, 1.8, 0.45, 'steel_lt', v=6)                                    # flag stand
    box(0.5, 0.02, 0.17, 4.36, 1.8, 2.05, 'blue')
    box(0.5, 0.02, 0.17, 4.36, 1.8, 1.88, 'maroon')
    return finish('school_stage')


def school_gate():
    """Main gate: cream pillars, green steel gate leaves and the school name arch (6 tiles wide)."""
    for x in (-2.75, 2.75):
        box(0.5, 0.5, 2.1, x, 0, 0, 'cream')
        box(0.62, 0.62, 0.12, x, 0, 2.1, 'green')
    box(5.0, 0.06, 0.07, 0, 0, 0.12, 'green', metal=0.4)
    box(5.0, 0.06, 0.07, 0, 0, 1.55, 'green', metal=0.4)
    box(5.0, 0.06, 0.05, 0, 0, 0.85, 'green', metal=0.4)
    for i in range(34):
        x = -2.45 + i * (4.9 / 33)
        box(0.03, 0.03, 1.5, x, 0, 0.12, 'green', metal=0.4)
        cyl(0.03, 0.1, x, 0, 1.62, 'green', v=4, r2=0.0)
    box(0.06, 0.08, 1.5, 0, 0, 0.12, 'green_dk')                                       # leaf seam
    box(5.9, 0.14, 0.55, 0, 0, 2.25, 'green')                                         # name board
    box(5.9, 0.16, 0.05, 0, 0, 2.8, 'gold')
    text('ST. GABRIEL SCHOOL', 0.3, 0, -0.08, 2.52, 'white', rz=0)
    text('ST. GABRIEL SCHOOL', 0.3, 0, 0.08, 2.52, 'white', rz=math.pi)
    return finish('school_gate')


def waiting_shed():
    """Waiting area shed: 8 x 2 tiles, posts, sloped green roof, long bench."""
    for x in (-3.8, -1.27, 1.27, 3.8):
        for y in (-0.85, 0.85):
            box(0.1, 0.1, 1.7 if y < 0 else 1.85, x, y, 0, 'steel', metal=0.4)
    verts = [(-4.1, -1.15, 1.68), (4.1, -1.15, 1.68), (4.1, 1.15, 1.88), (-4.1, 1.15, 1.88)]
    mesh_from(verts, [(0, 1, 2, 3)], 'green', name='roof')
    for i in range(9):
        x = -4.0 + i
        box(0.04, 2.35, 0.03, x, 0, 1.8, 'green_dk', rx=math.atan2(0.2, 2.3))
    box(7.4, 0.38, 0.05, 0, 0.45, 0.3, 'wood')                                        # bench seat
    box(7.4, 0.05, 0.25, 0, 0.66, 0.42, 'wood')                                       # backrest
    for x in (-3.4, -1.1, 1.1, 3.4):
        box(0.05, 0.32, 0.3, x, 0.45, 0, 'steel')
    return finish('waiting_shed')


def walkway_canopy():
    """Covered-walkway segment: 2 x 2 tiles, back edge against the classroom wall."""
    cyl(0.045, 1.33, -0.95, -0.9, 0, 'cream', v=8)
    verts = [(-1.0, -1.05, 1.3), (1.0, -1.05, 1.3), (1.0, 1.0, 1.47), (-1.0, 1.0, 1.47)]
    mesh_from(verts, [(0, 1, 2, 3)], 'green', name='roof')
    for x in (-0.75, -0.25, 0.25, 0.75):
        box(0.03, 2.05, 0.025, x, -0.02, 1.38, 'green_dk', rx=math.atan2(0.17, 2.05))
    box(2.0, 0.06, 0.1, 0, -1.03, 1.22, 'green_dk')                                    # fascia
    box(2.0, 0.08, 0.06, 0, 0.98, 1.4, 'steel')                                        # wall ledger
    return finish('walkway_canopy')


def garden_bed():
    """School garden plot: hollow-block planter (2 x 4 tiles) with rows of pechay."""
    for x in (-0.92, 0.92):
        box(0.16, 3.9, 0.3, x, 0, 0, 'block')
    for y in (-1.87, 1.87):
        box(1.84, 0.16, 0.3, 0, y, 0, 'block')
    box(1.7, 3.6, 0.24, 0, 0, 0, 'soil', rough=1.0)
    for row in range(6):
        y = -1.45 + row * 0.58
        for x in (-0.45, 0.45):
            for k in range(3):
                a = k * 2.1 + row
                leaf = ico(0.11, x + math.cos(a) * 0.07, y + math.sin(a) * 0.07, 0.32, 'leaf2' if k % 2 else 'leaf', sub=1, sz=1.6)
                leaf.scale = (0.6, 0.6, 1.5)
    cyl(0.015, 0.6, 0.0, -1.7, 0.24, 'wood_dk', v=4)
    box(0.36, 0.02, 0.2, 0.0, -1.7, 0.72, 'white')                                      # plant sign
    return finish('garden_bed')


def drinking_station():
    """B-24 drinking station: blue-tiled pedestal, steel trough, four faucets (2 x 1 tiles)."""
    box(1.9, 0.62, 0.62, 0, 0, 0, 'tile_blue', rough=0.4)
    box(1.95, 0.66, 0.05, 0, 0, 0.62, 'steel_lt', metal=0.7, rough=0.3)
    box(1.8, 0.5, 0.02, 0, -0.02, 0.655, 'steel', metal=0.8, rough=0.2)
    box(1.9, 0.08, 0.35, 0, 0.29, 0.67, 'white', rough=0.3)                            # back splash
    for i in range(4):
        x = -0.72 + i * 0.48
        cyl(0.025, 0.12, x, 0.22, 0.72, 'steel_lt', v=6, metal=0.8)
        box(0.03, 0.12, 0.025, x, 0.16, 0.82, 'steel_lt', metal=0.8)
        box(0.06, 0.02, 0.03, x, 0.23, 0.86, 'blue')
    return finish('drinking_station')


def vending_machine():
    """Fizz-O soda vending machine (1 x 1 tile, about 1.5 tall): lit window of cans, buttons, dispense bay."""
    box(0.9, 0.68, 1.5, 0, 0.02, 0.04, 'red', rough=0.45, metal=0.2)
    for x in (-0.38, 0.38):
        for y in (-0.25, 0.28):
            cyl(0.03, 0.05, x, y, 0, 'dark', v=6)
    box(0.58, 0.02, 0.86, -0.1, -0.335, 0.5, 'glass', rough=0.1, emit=0.9)          # lit back panel
    for x in (-0.4, 0.2):
        box(0.02, 0.1, 0.88, x, -0.38, 0.49, 'red_dk')                               # window frame
    cols = ['can1', 'can2', 'can3', 'can4']
    for r in range(4):
        for c in range(4):
            cyl(0.045, 0.13, -0.31 + c * 0.14, -0.39, 0.56 + r * 0.2, cols[(r + c) % 4], v=10, rough=0.3, metal=0.5)
        box(0.58, 0.1, 0.012, -0.1, -0.39, 0.545 + r * 0.2, 'steel_lt', metal=0.6)   # shelves
    box(0.16, 0.02, 0.5, 0.3, -0.33, 0.85, 'dark', rough=0.6)                       # button panel
    for i in range(5):
        cyl(0.022, 0.015, 0.3, -0.345, 1.25 - i * 0.085, 'gold' if i % 2 else 'white', v=10, rx=math.pi / 2, emit=0.3)
    box(0.05, 0.02, 0.09, 0.3, -0.34, 0.66, 'steel', metal=0.8)                      # coin slot
    box(0.6, 0.06, 0.2, -0.1, -0.33, 0.14, 'dark', rough=0.8)                        # dispense bay
    box(0.56, 0.03, 0.05, -0.1, -0.35, 0.33, 'red_dk')
    box(0.92, 0.7, 0.16, 0, 0.02, 1.44, 'white', rough=0.4)                          # top sign
    text('FIZZ-O', 0.11, 0, -0.335, 1.52, 'red')
    return finish('vending_machine')


MODELS = {f.__name__: f for f in [armchairs, blackboard, stand_fan, mango_tree, covered_court, school_stage,
                                    school_gate, waiting_shed, walkway_canopy, garden_bed, drinking_station, vending_machine]}


def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def previews(o, outdir, name):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'MATERIAL'
    sc.display.shading.show_shadows = True
    sc.display.shading.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = 800, 600
    sc.render.film_transparent = False
    dims = o.dimensions
    r = max(dims.x, dims.y, dims.z)
    ctr = Vector((0, 0, dims.z / 2))
    cam_data = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_data.lens = 40
    views = {'front': Vector((0, -1, 0.15)), 'three_quarter': Vector((0.8, -1, 0.65)), 'top': Vector((0, -0.0001, 1))}
    world = sc.world or bpy.data.worlds.new('w')
    sc.world = world
    for theme, bg in (('light', (0.93, 0.91, 0.86)), ('dark', (0.07, 0.05, 0.13))):
        sc.display.shading.background_type = 'VIEWPORT'
        sc.display.shading.background_color = bg
        for vn, d in views.items():
            d = d.normalized()
            cam.location = ctr + d * r * 1.9
            cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = os.path.join(outdir, 'previews', f'{name}_{vn}_{theme}.png')
            bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def build(name, outdir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()
    PARTS.clear()
    o = MODELS[name]()
    o.location = (0, 0, 0)
    bpy.ops.export_scene.gltf(filepath=os.path.join(outdir, f'{name}.glb'), export_format='GLB',
                              use_selection=False, export_apply=True, export_yup=True,
                              export_normals=False, export_texcoords=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, f'{name}.blend'))
    print(f'MODEL {name}: {tri_count(o)} triangles, {len(o.data.materials)} materials, '
          f'size {o.dimensions.x:.2f} x {o.dimensions.y:.2f} x {o.dimensions.z:.2f}')
    if os.environ.get('PREVIEWS', '1') == '1':
        previews(o, outdir, name)


if __name__ == '__main__':
    argv = sys.argv[1:]
    outdir = argv[0] if argv else '.'
    os.makedirs(os.path.join(outdir, 'previews'), exist_ok=True)
    for n in (argv[1:] or MODELS):
        build(n, outdir)
