# Astroneers card-delivery models, built in Blender, exported as .glb for the site:
#   ufo.glb       - flying saucer that beams the old card up      (parts: hull, dome, lights, beamring)
#   vrocket.glb   - upright delivery rocket with a hinged hatch     (parts: hull, hatch, flame...)
#   blackhole.glb - black hole with a spinning accretion disk      (parts: core, disk, ring, glow)
# Writes to ~/Downloads/astroneers3d/
import bpy, bmesh, math, os

OUT = os.path.expanduser('~/Downloads/astroneers3d')
os.makedirs(OUT, exist_ok=True)

def reset():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)

def mat(name, hexc, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    h = hexc.lstrip('#')
    c = tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    lin = tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)
    b.inputs['Base Color'].default_value = lin
    b.inputs['Roughness'].default_value = 0.6
    if emit:
        b.inputs['Emission Color'].default_value = lin
        b.inputs['Emission Strength'].default_value = emit
    return m

def link(name, me, m):
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    me.materials.append(m)
    return ob

def lathe(name, prof, m, seg=48, smooth=True):
    """Spin a (radius, z) profile around Z; open ends with radius > 0 get capped."""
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
    for p in me.polygons: p.use_smooth = smooth
    return link(name, me, m)

def torus(name, R, r, m, seg=64, rseg=16, sy=1.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; ring = []
        for j in range(rseg):
            b = 2 * math.pi * j / rseg
            rr = R + r * math.cos(b)
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), r * math.sin(b) * sy)))
        rings.append(ring)
    for i in range(seg):
        for j in range(rseg):
            i2, j2 = (i + 1) % seg, (j + 1) % rseg
            bm.faces.new((rings[i][j], rings[i2][j], rings[i2][j2], rings[i][j2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return link(name, me, m)

def sphere(name, r, m, loc=(0, 0, 0), seg=32):
    prof = [(r * math.sin(math.pi * k / 16), -r * math.cos(math.pi * k / 16)) for k in range(17)]
    ob = lathe(name, prof, m, seg); ob.location = loc
    return ob

def export(fname):
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, fname), export_format='GLB', export_apply=True, export_yup=True)
    print('ASTRO OK', fname)

# ------------------------------------------------------------------ UFO
reset()
CREAM, RED, NAVY, GLASS, GOLD = mat('cream', '#f3eed2'), mat('red', '#e0313f'), mat('navy', '#0b1230'), mat('glass', '#9fd3ff'), mat('gold', '#f2c14e', 2.5)
lathe('hull', [(0.0, -0.32), (0.55, -0.3), (1.0, -0.16), (1.32, -0.02), (1.32, 0.04), (1.0, 0.16), (0.62, 0.24), (0.0, 0.26)], RED, 64)
torus('band', 1.33, 0.05, CREAM, 64, 10)
lathe('dome', [(0.62, 0.22), (0.6, 0.42), (0.5, 0.64), (0.32, 0.8), (0.0, 0.86)], GLASS, 48)
lathe('domebase', [(0.7, 0.2), (0.7, 0.3), (0.6, 0.3), (0.6, 0.2)], CREAM, 48)
lathe('belly', [(0.0, -0.46), (0.32, -0.46), (0.42, -0.3), (0.0, -0.3)], NAVY, 40)
lathe('beamring', [(0.0, -0.5), (0.24, -0.5), (0.24, -0.45), (0.0, -0.45)], GOLD, 32)
for k in range(8):  # running lights round the rim
    a = 2 * math.pi * k / 8
    sphere('light%d' % k, 0.09, GOLD, (1.12 * math.cos(a), 1.12 * math.sin(a), 0.12), 16)
sphere('shine', 0.1, mat('glint', '#ffffff', 1.5), (-0.22, -0.3, 0.68), 12)
export('ufo.glb')

# ------------------------------------------------------------------ upright delivery rocket
reset()
CREAM, RED, BLUE, NAVY, GOLD, CORE = (mat('cream', '#f3eed2'), mat('red', '#e0313f'), mat('blue', '#2f6fe4'),
                                     mat('navy', '#0b1230'), mat('gold', '#f2c14e', 2.0), mat('flamecore', '#fff6cf', 3.0))
hullp = [(0.0, -1.1), (0.46, -1.1), (0.56, -0.8), (0.62, -0.3), (0.62, 0.3), (0.55, 0.75), (0.42, 1.05)]
lathe('hull', hullp, CREAM)
lathe('nose', [(0.42, 1.05), (0.26, 1.32), (0.1, 1.48), (0.0, 1.52)], RED)
lathe('stripe', [(0.625, 0.42), (0.632, 0.5), (0.632, 0.6), (0.6, 0.66)], BLUE)
lathe('stripe2', [(0.6, -0.72), (0.635, -0.64), (0.635, -0.56), (0.62, -0.5)], RED)
lathe('nozzle', [(0.0, -1.05), (0.36, -1.05), (0.42, -1.28), (0.32, -1.28), (0.27, -1.12), (0.0, -1.12)], NAVY)
# porthole up top
for nm, prof, m in (('rim', [(0.27, 0), (0.27, 0.07), (0.19, 0.07), (0.19, 0)], CREAM), ('glass', [(0.0, 0.0), (0.19, 0.0), (0.17, 0.06), (0.0, 0.08)], BLUE)):
    o = lathe(nm, prof, m, 40); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, -0.56, 0.95 - 0.12)
# cargo hatch: a curved red door on the front, hinged on its left edge (object origin = hinge)
def hatch():
    me = bpy.data.meshes.new('hatch'); bm = bmesh.new()
    r, a0, a1, z0, z1, t = 0.64, math.radians(-118), math.radians(-62), -0.5, 0.25, 0.05
    hx, hy = r * math.cos(a0), r * math.sin(a0)
    cols = 8; outer = []; inner = []
    for i in range(cols + 1):
        a = a0 + (a1 - a0) * i / cols
        for z, lst, rr in ((z0, outer, r), (z1, outer, r), (z0, inner, r - t), (z1, inner, r - t)):
            pass
    vo = [[bm.verts.new((r * math.cos(a0 + (a1 - a0) * i / cols) - hx, r * math.sin(a0 + (a1 - a0) * i / cols) - hy, z)) for z in (z0, z1)] for i in range(cols + 1)]
    vi = [[bm.verts.new(((r - t) * math.cos(a0 + (a1 - a0) * i / cols) - hx, (r - t) * math.sin(a0 + (a1 - a0) * i / cols) - hy, z)) for z in (z0, z1)] for i in range(cols + 1)]
    for i in range(cols):
        bm.faces.new((vo[i][0], vo[i + 1][0], vo[i + 1][1], vo[i][1]))
        bm.faces.new((vi[i][1], vi[i + 1][1], vi[i + 1][0], vi[i][0]))
        bm.faces.new((vo[i][1], vo[i + 1][1], vi[i + 1][1], vi[i][1]))
        bm.faces.new((vi[i][0], vi[i + 1][0], vo[i + 1][0], vo[i][0]))
    bm.faces.new((vi[0][0], vo[0][0], vo[0][1], vi[0][1]))
    bm.faces.new((vo[cols][0], vi[cols][0], vi[cols][1], vo[cols][1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = link('hatch', me, RED); ob.location = (hx * 1.01, hy * 1.01, 0)
    # dark opening behind the door so the cargo bay reads as a hole once it swings open
    me2 = bpy.data.meshes.new('bay'); bm2 = bmesh.new(); rr = r - 0.005
    vv = [[bm2.verts.new((rr * math.cos(a0 + (a1 - a0) * i / cols), rr * math.sin(a0 + (a1 - a0) * i / cols), z)) for z in (z0 + 0.03, z1 - 0.03)] for i in range(cols + 1)]
    for i in range(cols): bm2.faces.new((vv[i][0], vv[i + 1][0], vv[i + 1][1], vv[i][1]))
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    bm2.to_mesh(me2); bm2.free(); link('bay', me2, NAVY)
    # little gold handle on the door
    hd = sphere('handle', 0.04, GOLD, (r * math.cos(math.radians(-70)) - hx, r * math.sin(math.radians(-70)) - hy - 0.03, -0.12), 10)
    hd.parent = ob
hatch()
def fin(angle):
    me = bpy.data.meshes.new('fin'); bm = bmesh.new()
    pts = [(0.55, -0.35), (1.02, -0.92), (1.04, -1.3), (0.46, -1.0)]; t = 0.06
    top = [bm.verts.new((x, t, z)) for x, z in pts]; bot = [bm.verts.new((x, -t, z)) for x, z in pts]
    bm.faces.new(top); bm.faces.new(bot[::-1])
    for i in range(4):
        j = (i + 1) % 4; bm.faces.new((top[i], top[j], bot[j], bot[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = link('fin', me, RED); bev = ob.modifiers.new('bev', 'BEVEL'); bev.width = 0.025; bev.segments = 2
    ob.rotation_euler = (0, 0, angle)
for k in range(4):
    fin(math.radians(45 + 90 * k))
lathe('flame', [(0.0, -1.25), (0.32, -1.25), (0.24, -1.62), (0.09, -1.95), (0.0, -2.05)], GOLD, 32)
lathe('flamecore', [(0.0, -1.22), (0.18, -1.22), (0.12, -1.5), (0.0, -1.7)], CORE, 24)
export('vrocket.glb')

# ------------------------------------------------------------------ black hole
reset()
CORE = mat('core', '#000000')
ORANGE, PINK, PURPLE, GOLD = mat('disk', '#f28c3c', 2.2), mat('diskpink', '#ff5fa2', 1.8), mat('diskpurple', '#b072ff', 1.6), mat('ring', '#ffd970', 3.0)
sphere('core', 0.62, CORE, (0, 0, 0), 48)
torus('ring', 0.7, 0.035, GOLD, 96, 10)             # photon ring hugging the hole
# accretion disk: flat rings, hot orange inside fading to purple, with dashed streaks so the spin reads
lathe('disk', [(0.78, 0.0), (1.25, 0.0), (1.25, 0.02), (0.78, 0.02)], ORANGE, 96)
lathe('disk2', [(1.25, 0.0), (1.65, 0.0), (1.65, 0.015), (1.25, 0.015)], PINK, 96)
lathe('disk3', [(1.65, 0.0), (2.0, 0.0), (2.0, 0.01), (1.65, 0.01)], PURPLE, 96)
for k in range(10):   # streaks riding on the disk
    a = 2 * math.pi * k / 10
    me = bpy.data.meshes.new('streak'); bm = bmesh.new(); seg = 8; vs = []
    for i in range(seg + 1):
        t = a + 0.5 * i / seg; rr = 1.05 + 0.65 * i / seg
        vs.append((bm.verts.new((rr * math.cos(t), rr * math.sin(t), 0.035)), bm.verts.new(((rr + 0.07) * math.cos(t), (rr + 0.07) * math.sin(t), 0.035))))
    for i in range(seg): bm.faces.new((vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1]))
    bm.to_mesh(me); bm.free(); o = link('streak', me, mat('streak%d' % k, '#fff6cf', 2.5)); o.name = 'diskstreak%d' % k
# tilt the whole thing so the disk is seen at an angle
for o in list(bpy.context.collection.objects):
    if o.name != 'core':
        o.rotation_euler = (math.radians(72), 0, 0)
export('blackhole.glb')
print('ASTRO ALL DONE')
