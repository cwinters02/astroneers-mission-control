# Astroneers header set, part 2 (built in Blender, exported as .glb for the site):
#   iceplanet     - Gordy's icy planet with frost bands and a little ice moon
#   galaxy        - spiral galaxy for the nebula scenes (Gumbo, Cards)
#   constellation - the hockey-stick-and-puck constellation (Club)
#   comet         - comet with a two-layer tail (Moose, Explore)
# Writes to ~/Downloads/astroneers3d/
import bpy, bmesh, math, os, random
from mathutils import Vector

OUT = os.path.expanduser('~/Downloads/astroneers3d')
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

# ---------------------------------------------------------------- icy planet
reset()
ICE, FROST, DEEP, MOON = mat('ice', '#bfe6ff'), mat('frost', '#e9f7ff'), mat('deepice', '#8fc8ee'), mat('icemoon', '#e9f7ff')
sphere('planet', 1.0, ICE, seg=56)
for z, w, m in ((0.5, 0.07, FROST), (0.15, 0.1, DEEP), (-0.25, 0.07, FROST), (-0.55, 0.06, DEEP)):
    r = math.sqrt(1 - z * z) + 0.004
    lathe('band', [(r, z - w), (r + 0.007, z), (r, z + w)], m, 56)
for k in range(7):
    on_surface('crack', 1.0, random.uniform(-1, 1), random.uniform(0, 6.28), random.uniform(0.1, 0.2), DEEP)
on_surface('cap', 1.0, math.radians(84), 0, 0.36, FROST, 0.2, 0.22)
sphere('moon', 0.24, MOON, (-1.45, -0.2, 0.75), 24)
export('iceplanet.glb')

# ---------------------------------------------------------------- spiral galaxy
reset()
CORE, GLOW = mat('core', '#fff6cf', 3.0), mat('coreglow', '#f2c14e', 2.0)
ARM = [mat('arm%d' % i, c, 2.2) for i, c in enumerate(('#ff5fa2', '#b072ff', '#7ad7ff', '#f3eed2'))]
sphere('core', 0.22, CORE, seg=24)
sphere('coreglow', 0.42, GLOW, seg=24, scale=(1, 1, 0.45))
lathe('disk', [(0.3, 0), (1.25, 0), (1.25, 0.02), (0.3, 0.02)], mat('disk', '#3a2a6e', 0.6), 64)
for arm in range(2):
    for k in range(46):
        t = k / 45; a = arm * math.pi + t * 3.6; rr = 0.3 + t * 1.05
        s = 0.11 * (1 - t * 0.6) + random.uniform(-0.015, 0.015)
        sphere('armblob', s, ARM[(k // 6 + arm) % 4], (rr * math.cos(a), rr * math.sin(a), random.uniform(-0.02, 0.02)), 12, (1.4, 1, 0.5))
for k in range(30):  # loose stars around it
    a = random.uniform(0, 6.28); rr = random.uniform(0.4, 1.5)
    sphere('dust', random.uniform(0.015, 0.035), ARM[3], (rr * math.cos(a), rr * math.sin(a), random.uniform(-0.05, 0.05)), 8)
# tilt the whole galaxy as one: parent everything to an empty
emp = bpy.data.objects.new('galaxy', None); bpy.context.collection.objects.link(emp)
for o in list(bpy.context.collection.objects):
    if o is not emp: o.rotation_euler = (0, 0, 0); o.parent = emp
emp.rotation_euler = (math.radians(68), 0, math.radians(-15))
export('galaxy.glb')

# ---------------------------------------------------------------- constellation (stick + puck)
reset()
CR, GD, LINE = mat('cream', '#f3eed2', 1.5), mat('gold', '#f2c14e', 1.8), mat('line', '#f3eed2', 0.8)
P = lambda px, py: ((px - 157) / 40.0, 0, -(py - 45) / 40.0)
stick = [(104, 24), (118, 40), (132, 56), (146, 70), (170, 72)]
blade = [(180, 18), (200, 30), (210, 52), (186, 44)]
for i, (x, y) in enumerate(stick + blade):
    star4('star', 0.17 if i % 2 == 0 else 0.12, GD if i % 2 else CR, P(x, y))
for path in (stick, blade + [blade[0]]):
    for a, b in zip(path, path[1:]):
        rod('link', P(*a), P(*b), 0.022, LINE)
puck = lathe('puck', [(0.0, -0.05), (0.2, -0.05), (0.2, 0.05), (0.0, 0.05)], mat('puck', '#0b1230'), 32)
puck.rotation_euler = (math.radians(90), 0, 0); puck.location = P(190, 68)
lathe('puckrim', [(0.2, -0.055), (0.225, -0.055), (0.225, 0.055), (0.2, 0.055)], CR, 32).rotation_euler = (math.radians(90), 0, 0)
bpy.data.objects['puckrim'].location = P(190, 68)
export('constellation.glb')

# ---------------------------------------------------------------- comet
reset()
HEAD, CORE2 = mat('head', '#c9f0ff'), mat('headglow', '#ffffff', 2.0)
TAIL1, TAIL2 = mat('tail', '#c9f0ff', 1.6), mat('tailcore', '#f3eed2', 2.4)
sphere('head', 0.32, HEAD, seg=32)
for k in range(5):
    on_surface('crater', 0.32, random.uniform(-1, 1), random.uniform(0, 6.28), 0.07, mat('pit%d' % k, '#8fc8ee'))
t1 = lathe('tail', [(0.36, 0), (0.3, 0.6), (0.18, 1.6), (0.0, 2.6)], TAIL1, 32)
t2 = lathe('tailcore', [(0.2, 0), (0.15, 0.6), (0.06, 1.5), (0.0, 2.0)], TAIL2, 24)
for t in (t1, t2):
    t.rotation_euler = (0, math.radians(-112), 0)   # tail trails off to the left and down
export('comet.glb')
print('ASTRO ALL DONE')
