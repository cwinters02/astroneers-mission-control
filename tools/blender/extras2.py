# Astroneers extras, part 2 (built in Blender, exported as .glb for the site):
#   cardslab (faces painted at runtime), burst, puck, net, astro_cheer/sad/trophy, banner, rink,
#   planet_moose/flappy/gordy/gumbo, sheriff, jail
# Writes to ~/Downloads/astroneers3d/
import bpy, bmesh, math, os, random
from mathutils import Vector

OUT = os.environ.get('ASTRO_OUT') or os.path.expanduser('~/Downloads/astroneers3d')
os.makedirs(OUT, exist_ok=True)
random.seed(7)

def reset():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)

def mat(name, hexc, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; h = hexc.lstrip('#')
    c = tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    lin = tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)
    b.inputs['Base Color'].default_value = lin; b.inputs['Roughness'].default_value = 0.6
    if emit:
        b.inputs['Emission Color'].default_value = lin; b.inputs['Emission Strength'].default_value = emit
    return m

def link(name, me, m):
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if m: me.materials.append(m)
    return ob

def lathe(name, prof, m, seg=48):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for k in range(len(rings) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    if prof[0][0] > 1e-4: bm.faces.new(rings[0][::-1])
    if prof[-1][0] > 1e-4: bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return link(name, me, m)

def sphere(name, r, m, loc=(0, 0, 0), seg=40, scale=(1, 1, 1)):
    n = max(8, seg // 2)
    ob = lathe(name, [(r * math.sin(math.pi * k / n), -r * math.cos(math.pi * k / n)) for k in range(n + 1)], m, seg)
    ob.location = loc; ob.scale = scale
    return ob

def on_surface(name, R, lat, lon, size, m, depth=0.15, flat=0.25):
    d = Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)))
    ob = sphere(name, 1.0, m, tuple(d * (R - size * depth * 0.6)), 20, (size, size * 0.8, size * flat))
    ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return ob

def star4(name, r, m, loc, depth=0.08):
    """Chunky four-point star facing the camera (-Y), like the card stars."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); pts = []
    for k in range(8):
        a = math.pi / 2 + k * math.pi / 4; rr = r if k % 2 == 0 else r * 0.3
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    f = [bm.verts.new((x, -depth, y)) for x, y in pts]; b = [bm.verts.new((x, depth, y)) for x, y in pts]
    c1 = bm.verts.new((0, -depth * 1.8, 0)); c2 = bm.verts.new((0, depth * 1.8, 0))
    for i in range(8):
        j = (i + 1) % 8
        bm.faces.new((c1, f[j], f[i])); bm.faces.new((c2, b[i], b[j])); bm.faces.new((f[i], f[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = link(name, me, m); ob.location = loc
    return ob

def rod(name, a, b, r, m):
    a, b = Vector(a), Vector(b); d = b - a
    ob = lathe(name, [(r, 0), (r, d.length)], m, 10)
    ob.location = a; ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return ob

def export(fname):
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, fname), export_format='GLB', export_apply=True, export_yup=True)
    print('ASTRO OK', fname)


def box(name, sx, sy, sz, m, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bm.to_mesh(me); bm.free(); ob = link(name, me, m); ob.location = loc
    return ob

def ribbon(name, top, bot, w, m, depth=0.03):
    """Flat tapered ribbon strip from top point to bottom point, facing -Y."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    (x1, z1), (x2, z2) = top, bot
    q = [(x1 - w, z1), (x1 + w, z1), (x2 + w * 0.8, z2), (x2 - w * 0.8, z2)]
    f = [bm.verts.new((x, -depth, z)) for x, z in q]; b = [bm.verts.new((x, depth, z)) for x, z in q]
    bm.faces.new(f[::-1]); bm.faces.new(b)
    for i in range(4):
        j = (i + 1) % 4; bm.faces.new((f[i], f[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return link(name, me, m)


def uvplane(name, w, h, y, m, flip=False):
    """Camera-facing (-Y) quad with 0..1 UVs, for faces painted at runtime."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    P = [(-w/2, -h/2, 0, 0), (w/2, -h/2, 1, 0), (w/2, h/2, 1, 1), (-w/2, h/2, 0, 1)]
    vs = [bm.verts.new((x, y, z)) for x, z, _, _ in P]
    f = bm.faces.new(vs if flip else vs[::-1])
    for lp in f.loops:
        i = vs.index(lp.vert); u, v = P[i][2], P[i][3]
        lp[uv].uv = (1 - u if flip else u, v)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    return link(name, me, m)

def group(name, objs):
    g = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(g)
    for o in objs: o.parent = g
    return g

def text_mesh(name, body, size, m, loc, ext=0.03):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.extrude = ext
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(ob)
    ob.rotation_euler = (math.radians(90), 0, 0); ob.location = loc
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    mo = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(mo)
    mo.matrix_world = ob.matrix_world.copy(); me.materials.clear(); me.materials.append(m)
    bpy.data.objects.remove(ob, do_unlink=True)
    return mo

CRM, NAVY, RED, GOLD = '#f3eed2', '#0b1230', '#e0313f', '#f2c14e'

# ---------------------------------------------------------------- 3D card (faces painted with the pulled card at runtime)
reset()
EDGE = mat('cardedge', GOLD)
box('cardedge', 1.0, 0.06, 1.36, EDGE)
uvplane('cardface_front', 0.96, 1.32, -0.032, mat('cardface_front', '#ffffff'))
uvplane('cardface_back', 0.96, 1.32, 0.032, mat('cardface_back', '#24386e'), flip=True)
export('cardslab.glb')

# ---------------------------------------------------------------- star + confetti burst (pieces fly out from the middle on the site)
reset()
cols = [mat('conf%d' % i, c) for i, c in enumerate((GOLD, RED, '#7ad7ff', CRM, '#ff5fa2', '#b072ff'))]
bits = []
for k in range(26):
    a = random.uniform(0, 6.28); r = random.uniform(0.25, 1.0)
    loc = (r * math.cos(a), 0, r * math.sin(a))
    if k % 3 == 0:
        bits.append(star4('burststar', random.uniform(0.1, 0.18), cols[k % 2 and 3 or 0], loc, 0.03))
    else:
        b = box('conf', random.uniform(0.06, 0.1), 0.015, random.uniform(0.12, 0.2), cols[k % 6], loc)
        b.rotation_euler = (random.uniform(0, 3), random.uniform(0, 3), random.uniform(0, 3)); bits.append(b)
group('burst', bits)
export('burst.glb')

# ---------------------------------------------------------------- puck
reset()
lathe('puck', [(0, -0.25), (0.75, -0.25), (0.8, -0.2), (0.8, 0.2), (0.75, 0.25), (0, 0.25)], mat('puck', '#141a33'), 48)
lathe('puckrim', [(0.8, -0.08), (0.815, -0.08), (0.815, 0.08), (0.8, 0.08)], mat('puckstripe', '#3a4466'), 48)
for o in bpy.context.collection.objects: o.rotation_euler = (math.radians(70), 0, 0)
export('puck.glb')

# ---------------------------------------------------------------- hockey net with a goal light
reset()
POST, NET, LIGHT, BASE = mat('netpost', RED), mat('netmesh', '#e8eef7'), mat('goallight', '#ff3b3b', 3.0), mat('netbase', CRM)
W, H, D = 1.8, 1.2, 0.9
for x in (-W / 2, W / 2): rod('post', (x, 0, 0), (x, 0, H), 0.05, POST)
rod('crossbar', (-W / 2, 0, H), (W / 2, 0, H), 0.05, POST)
for x in (-W / 2, W / 2): rod('side', (x, 0, 0), (x * 0.85, D, 0), 0.035, POST); rod('top', (x, 0, H), (x * 0.85, D * 0.6, H * 0.85), 0.03, POST)
rod('backbar', (-W * 0.425, D, 0), (W * 0.425, D, 0), 0.035, POST)
for k in range(1, 9):
    x = -W / 2 + W * k / 9; rod('netv', (x, 0.02, H), (x * 0.86, D * 0.9, 0.02), 0.012, NET)
for k in range(1, 6):
    z = H * k / 6; rod('neth', (-W / 2 + 0.02, D * (1 - z / H) * 0.85, z), (W / 2 - 0.02, D * (1 - z / H) * 0.85, z), 0.012, NET)
lathe('goallight', [(0, 0), (0.16, 0), (0.16, 0.22), (0.1, 0.3), (0, 0.3)], LIGHT, 24).location = (0, 0.3, H + 0.06)
lathe('lightbase', [(0, -0.04), (0.2, -0.04), (0.2, 0.02), (0, 0.02)], BASE, 24).location = (0, 0.3, H + 0.06)
lathe('crease', [(0, 0), (0.95, 0), (0.95, 0.01), (0, 0.01)], mat('crease', '#7ad7ff'), 32).location = (0, -0.25, -0.02)
export('net.glb')

# ---------------------------------------------------------------- Astro poses
def astro(pose, fname):
    reset()
    SUIT, JRED, JNAVY, CREAM = mat('suit', CRM), mat('jersey', RED), mat('jerseynavy', NAVY), mat('cream', CRM)
    GLASS, VRIM, BOOT = mat('visorglass', '#24386e', 0.3), mat('visorrim', GOLD), mat('boot', '#2b2a4a')
    STICK = mat('stick', '#c98a4a')
    hz, hx, hy = 1.55, 0.0, 0.0
    if pose == 'sad': hz, hy = 1.45, -0.12
    ps = [sphere('helmet', 0.62, SUIT, (hx, hy, hz), 40)]
    vy = hy - 0.24 - (0.04 if pose == 'sad' else 0); vz = hz - (0.12 if pose == 'sad' else 0)
    ps.append(sphere('visorglass', 0.5, GLASS, (hx, vy, vz), 32, (1, 0.62, 0.78)))
    vr = lathe('visorrim', [(0.47, -0.03), (0.53, -0.03), (0.53, 0.03), (0.47, 0.03)], VRIM, 40)
    vr.location = (hx, vy - 0.18, vz); vr.rotation_euler = (math.radians(90 - (20 if pose == 'sad' else 0)), 0, 0); vr.scale = (1, 0.78, 1); ps.append(vr)
    ps.append(sphere('visorshine', 0.09, mat('visorshine', '#ffffff', 2.0), (hx - 0.2, vy - 0.32, vz + 0.2), 12, (1, 0.5, 1.4)))
    ps.append(lathe('jersey', [(0.0, 0.3), (0.5, 0.3), (0.58, 0.6), (0.6, 0.95), (0.5, 1.15), (0.0, 1.18)], JRED, 40))
    for z in (0.42, 0.52): ps.append(lathe('stripe', [(0.53, z - 0.03), (0.545, z), (0.53, z + 0.03)], JNAVY, 40))
    ps.append(box('number', 0.34, 0.02, 0.3, CREAM, (0, -0.6, 0.78)))
    ps.append(lathe('pants', [(0.0, 0.12), (0.5, 0.12), (0.52, 0.34), (0.0, 0.36)], JNAVY, 40))
    for sx in (-1, 1):
        ps.append(rod('leg', (sx * 0.22, 0, 0.35), (sx * 0.26, 0, -0.15), 0.17, SUIT))
        ps.append(sphere('boot', 0.2, BOOT, (sx * 0.27, -0.06, -0.24), 16, (1, 1.35, 0.6)))
    if pose == 'cheer':   # both arms up, stick raised overhead
        G = [(-0.95, -0.1, 1.85), (0.95, -0.1, 1.85)]
        for sx, g in zip((-1, 1), G): ps.append(rod('arm', (sx * 0.52, 0, 1.02), g, 0.14, JRED)); ps.append(sphere('glove', 0.17, JNAVY, g, 16))
        ps.append(rod('stickshaft', (-1.2, -0.15, 1.95), (1.4, -0.15, 2.15), 0.045, STICK))
        ps.append(box('blade', 0.12, 0.05, 0.45, STICK, (1.45, -0.15, 2.35)))
        for k in range(5): ps.append(star4('cheerstar', 0.12, mat('cheerstar%d' % k, GOLD, 1.5), (random.uniform(-1.3, 1.3), -0.3, random.uniform(2.3, 2.8)), 0.03))
    elif pose == 'sad':   # arms hanging, stick dragging on the ice
        for sx in (-1, 1): ps.append(rod('arm', (sx * 0.52, 0, 1.0), (sx * 0.62, -0.05, 0.35), 0.14, JRED)); ps.append(sphere('glove', 0.17, JNAVY, (sx * 0.64, -0.06, 0.28), 16))
        ps.append(rod('stickshaft', (0.64, -0.1, 0.3), (1.5, -0.2, -0.32), 0.045, STICK))
        ps.append(box('blade', 0.48, 0.05, 0.12, STICK, (1.72, -0.2, -0.32)))
        ps.append(sphere('raincloud', 0.28, mat('cloud', '#8a93ad'), (0.2, 0, 2.6), 16, (1.6, 1, 0.8)))
        for k in range(4): ps.append(rod('rain', (-0.15 + k * 0.17, -0.05, 2.35), (-0.2 + k * 0.17, -0.05, 2.15), 0.02, mat('rain%d' % k, '#7ad7ff', 1.0)))
    else:   # trophy over the head
        for sx in (-1, 1): ps.append(rod('arm', (sx * 0.52, 0, 1.02), (sx * 0.3, -0.1, 2.25), 0.14, JRED)); ps.append(sphere('glove', 0.17, JNAVY, (sx * 0.28, -0.1, 2.3), 16))
        CUP = mat('cup', GOLD)
        ps.append(lathe('cup', [(0.0, 2.35), (0.12, 2.35), (0.08, 2.5), (0.1, 2.6), (0.42, 2.75), (0.48, 3.15), (0.0, 3.15)], CUP, 40))
        for sx in (-1, 1): ps.append(rod('cuphandle', (sx * 0.44, -0.0, 3.05), (sx * 0.62, 0, 2.85), 0.04, CUP))
        ps.append(lathe('cupbase', [(0, 2.25), (0.26, 2.25), (0.26, 2.37), (0, 2.37)], mat('cupbase', NAVY), 32))
    grp = group('astro', ps); grp.rotation_euler = (0, 0, math.radians(-12))
    export(fname)

astro('cheer', 'astro_cheer.glb'); astro('sad', 'astro_sad.glb'); astro('trophy', 'astro_trophy.glb')

# ---------------------------------------------------------------- championship banner for the rafters
reset()
CLOTH, TRIM, TXT = mat('cloth', NAVY), mat('trim', GOLD), mat('bannertext', CRM)
rod('bannerpole', (-0.75, 0, 1.0), (0.75, 0, 1.0), 0.04, TRIM)
me = bpy.data.meshes.new('cloth'); bm = bmesh.new()
pts = [(-0.65, 0.96), (0.65, 0.96), (0.65, -0.7), (0, -1.0), (-0.65, -0.7)]
f = [bm.verts.new((x, -0.02, z)) for x, z in pts]; b = [bm.verts.new((x, 0.02, z)) for x, z in pts]
bm.faces.new(f[::-1]); bm.faces.new(b)
for i in range(5):
    j = (i + 1) % 5; bm.faces.new((f[i], f[j], b[j], b[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); link('cloth', me, CLOTH)
for a, c in zip(pts, pts[1:] + pts[:1]):
    if a[1] > 0.9 and c[1] > 0.9: continue
    rod('trimedge', (a[0] * 0.96, -0.03, a[1]), (c[0] * 0.96, -0.03, c[1]), 0.025, TRIM)
star4('bannerstar', 0.22, mat('bannerstar', GOLD, 0.8), (0, -0.05, 0.55), 0.03)
text_mesh('bannertext', 'CLUB', 0.3, TXT, (0, -0.05, 0.12))
text_mesh('bannertext2', 'CHAMPS', 0.26, TXT, (0, -0.05, -0.22))
lathe('cord', [(0.012, 0), (0.012, 0.3)], TRIM, 8).location = (0, 0, 1.0)
export('banner.glb')

# ---------------------------------------------------------------- mini rink (tilted on the site)
reset()
ICE, BOARDS, BLUEL, REDL = mat('rinkice', '#eef6ff'), mat('boards', NAVY), mat('blueline', '#2f6fe4'), mat('redline', RED)
def rrect(name, w, d, r, z0, z1, m, seg=10):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); pts = []
    for cx, cy, a0 in ((w/2 - r, d/2 - r, 0), (-w/2 + r, d/2 - r, 90), (-w/2 + r, -d/2 + r, 180), (w/2 - r, -d/2 + r, 270)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]; hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return link(name, me, m)
rrect('boards', 2.1, 1.0, 0.32, -0.06, 0.08, BOARDS)
rrect('rinkice', 2.0, 0.9, 0.28, -0.05, 0.085, ICE)
for x in (-0.33, 0.33): box('blueline', 0.035, 0.9, 0.01, BLUEL, (x, 0, 0.09))
box('redline', 0.03, 0.9, 0.01, REDL, (0, 0, 0.09))
for x in (-0.82, 0.82):
    box('goalline', 0.015, 0.8, 0.01, REDL, (x, 0, 0.09))
    lathe('crease', [(0, 0.088), (0.1, 0.088), (0.1, 0.095), (0, 0.095)], mat('creaseblue%d' % (x > 0), '#7ad7ff'), 20).location = (x - 0.08 * (1 if x > 0 else -1), 0, 0)
lathe('centercircle', [(0.13, 0.088), (0.15, 0.088), (0.15, 0.096), (0.13, 0.096)], BLUEL, 32)
p = lathe('rinkpuck', [(0, 0.09), (0.04, 0.09), (0.04, 0.12), (0, 0.12)], mat('rinkpuck', '#141a33'), 16); p.location = (0.45, 0.15, 0)
export('rink.glb')

# ---------------------------------------------------------------- one planet per player
def planet(fname, base, accents, ring=None, moon=None, spots=8, storm=None):
    reset()
    B = mat('planet', base); A = [mat('acc%d' % i, c) for i, c in enumerate(accents)]
    sphere('planet', 1.0, B, seg=56)
    for i, (z, w) in enumerate(((0.55, 0.08), (0.2, 0.1), (-0.2, 0.07), (-0.55, 0.09))):
        r = math.sqrt(1 - z * z) + 0.004
        lathe('band', [(r, z - w), (r + 0.007, z), (r, z + w)], A[i % len(A)], 56)
    for k in range(spots):
        on_surface('spot', 1.0, random.uniform(-1.1, 1.1), random.uniform(0, 6.28), random.uniform(0.1, 0.22), A[k % len(A)])
    if storm: on_surface('storm', 1.0, -0.3, -1.4, 0.3, mat('storm', storm), 0.15, 0.2)
    if ring:
        rg = lathe('ring', [(1.35, -0.01), (1.85, -0.01), (1.85, 0.01), (1.35, 0.01)], mat('ringband', ring), 64); rg.rotation_euler = (math.radians(72), math.radians(-14), 0)
    if moon: sphere('moon', 0.22, mat('moon', moon), (1.5, -0.3, 0.8), 24)
    export(fname)

planet('planet_moose.glb', '#ff7a3c', ['#c2321f', '#ffd36b', '#8a1f14'], moon='#f3eed2', spots=10)             # molten lava world
planet('planet_flappy.glb', '#8a5cff', ['#ff5fa2', '#c9b3ff', '#4b2ea8'], ring='#f2c14e', storm='#ffd36b')      # ringed gas giant
planet('planet_gordy.glb', '#2fb3a0', ['#1d7a6c', '#bfe6ff', '#7ad7ff'], moon='#bfe6ff', spots=9)              # ocean world
planet('planet_gumbo.glb', '#ff8fc4', ['#fff6cf', '#ff5fa2', '#b072ff'], ring='#7ad7ff', moon='#ffd36b')        # candy planet

# ---------------------------------------------------------------- Hall of Shame props: sheriff star + jail door
reset()
SG = mat('sheriff', GOLD); me = bpy.data.meshes.new('sheriffstar'); bm = bmesh.new(); pts = []
for k in range(12):
    a = math.pi / 2 + k * math.pi / 6; rr = 1.0 if k % 2 == 0 else 0.55; pts.append((rr * math.cos(a), rr * math.sin(a)))
f = [bm.verts.new((x, -0.08, y)) for x, y in pts]; b = [bm.verts.new((x, 0.08, y)) for x, y in pts]
bm.faces.new(f[::-1]); bm.faces.new(b)
for i in range(12):
    j = (i + 1) % 12; bm.faces.new((f[i], f[j], b[j], b[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); link('sheriffstar', me, SG)
for k in range(6):
    a = math.pi / 2 + k * math.pi / 3; sphere('tipball', 0.1, SG, (math.cos(a) * 1.02, 0, math.sin(a) * 1.02), 12)
# middle disc: no automatic outline (it flickered against the star's face), a solid dark ring instead. "ring" and "light" in the name turn the outline off
for nm, r0, z, col in (('badgering', 0.43, 0.1, NAVY), ('badgecenter_light', 0.36, 0.14, '#c8902a')):
    c = lathe(nm, [(0, -z), (r0, -z), (r0, z), (0, z)], mat(nm, col), 40); c.rotation_euler = (math.radians(90), 0, 0)
star4('badgemark_light', 0.24, mat('badgemark', CRM), (0, -0.17, 0), 0.02)
export('sheriff.glb')

reset()
IRON, LOCK = mat('iron', '#5b6377'), mat('lock', GOLD)
for k in range(7):
    x = -0.9 + k * 0.3; rod('bar', (x, 0, -1.1), (x, 0, 1.1), 0.05, IRON)
for z in (-1.1, 0.0, 1.1): rod('crossbar', (-1.0, 0, z), (1.0, 0, z), 0.06, IRON)
box('lockbox', 0.3, 0.16, 0.36, LOCK, (0.62, -0.1, 0.0))
lathe('keyhole', [(0, 0), (0.05, 0), (0.05, 0.02), (0, 0.02)], mat('keyhole', NAVY), 12).location = (0.62, -0.2, 0.02)
bpy.data.objects['keyhole'].rotation_euler = (math.radians(90), 0, 0)
export('jail.glb')
print('ASTRO ALL DONE')
