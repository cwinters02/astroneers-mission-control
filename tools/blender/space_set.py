# Astroneers header set, built in Blender, exported as .glb for the site:
#   ringplanet, moon, mars, earth, sun, station, asteroid, trophy
# Writes to ~/Downloads/astroneers3d/
import bpy, bmesh, math, os, random
from mathutils import Vector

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
    if m: me.materials.append(m)
    return ob

def lathe(name, prof, m, seg=48, smooth=True):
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

def sphere(name, r, m, loc=(0, 0, 0), seg=40, scale=(1, 1, 1)):
    n = max(8, seg // 2)
    prof = [(r * math.sin(math.pi * k / n), -r * math.cos(math.pi * k / n)) for k in range(n + 1)]
    ob = lathe(name, prof, m, seg); ob.location = loc; ob.scale = scale
    return ob

def torus(name, R, r, m, seg=96, rseg=12, sz=1.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        rings.append([bm.verts.new(((R + r * math.cos(2 * math.pi * j / rseg)) * math.cos(a), (R + r * math.cos(2 * math.pi * j / rseg)) * math.sin(a), r * math.sin(2 * math.pi * j / rseg) * sz)) for j in range(rseg)])
    for i in range(seg):
        for j in range(rseg):
            i2, j2 = (i + 1) % seg, (j + 1) % rseg
            bm.faces.new((rings[i][j], rings[i2][j], rings[i2][j2], rings[i][j2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return link(name, me, m)

def on_surface(name, R, lat, lon, size, m, depth=0.25, flat=0.35):
    """A flattened blob sitting on a sphere of radius R: craters, continents, spots."""
    d = Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)))
    ob = sphere(name, 1.0, m, tuple(d * (R - size * depth * 0.6)), 20, (size, size * 0.8, size * flat))
    ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return ob

def export(fname):
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, fname), export_format='GLB', export_apply=True, export_yup=True)
    print('ASTRO OK', fname)

random.seed(42)

# ringed planet (home page)
reset()
GOLD, GOLD2, CREAM = mat('gold', '#f2c14e'), mat('gold2', '#d9a436'), mat('cream', '#f3eed2')
sphere('planet', 1.0, GOLD, seg=56)
for z, w in ((0.42, 0.07), (-0.2, 0.09), (-0.55, 0.06)):   # bands
    r = math.sqrt(1 - z * z) + 0.004
    lathe('band', [(r, z - w), (r + 0.006, z), (r, z + w)], GOLD2, 56)
torus('ring', 1.75, 0.09, CREAM, 120, 10, 0.35)
torus('ring2', 1.48, 0.05, GOLD2, 120, 8, 0.35)
for o in bpy.context.collection.objects:
    o.rotation_euler = (math.radians(16), math.radians(-14), 0)
export('ringplanet.glb')

# moon
reset()
GREY, DARK = mat('moon', '#cfd4e2'), mat('crater', '#9aa3b5')
sphere('planet', 1.0, GREY, seg=56)
for k in range(11):
    on_surface('crater', 1.0, random.uniform(-1.1, 1.1), random.uniform(0, 2 * math.pi), random.uniform(0.12, 0.3), DARK, 0.15, 0.25)
export('moon.glb')

# mars
reset()
RUST, DUST, CAP = mat('mars', '#e0603a'), mat('dust', '#9e2f1c'), mat('cap', '#f3eed2')
sphere('planet', 1.0, RUST, seg=56)
for z, w in ((0.25, 0.06), (-0.15, 0.08), (-0.45, 0.05)):
    r = math.sqrt(1 - z * z) + 0.004
    lathe('band', [(r, z - w), (r + 0.006, z), (r, z + w)], DUST, 56)
for k in range(6):
    on_surface('spot', 1.0, random.uniform(-0.9, 0.9), random.uniform(0, 2 * math.pi), random.uniform(0.1, 0.22), DUST, 0.15, 0.25)
on_surface('cap', 1.0, math.radians(84), 0, 0.32, CAP, 0.2, 0.25)
export('mars.glb')

# earth
reset()
SEA, LAND, ICE = mat('sea', '#2f6fe4'), mat('land', '#4fb36b'), mat('ice', '#f3eed2')
sphere('planet', 1.0, SEA, seg=56)
for lat, lon, s in ((0.5, 0.3, 0.45), (0.2, 0.9, 0.3), (-0.4, 0.6, 0.35), (0.3, 2.5, 0.5), (-0.3, 2.9, 0.3), (0.6, 4.0, 0.4), (-0.5, 4.6, 0.38), (0.1, 5.4, 0.28)):
    on_surface('land', 1.0, lat, lon, s, LAND, 0.12, 0.22)
on_surface('ice', 1.0, math.radians(86), 0, 0.35, ICE, 0.2, 0.22)
torus('cloud', 1.08, 0.03, mat('cloud', '#ffffff'), 64, 6, 1).rotation_euler = (math.radians(70), 0, math.radians(20))
export('earth.glb')

# sun
reset()
SUN, CORE = mat('sun', '#f2c14e', 1.8), mat('suncore', '#ffd970', 2.4)
sphere('planet', 1.0, SUN, seg=56)
sphere('glow', 0.78, CORE, (0, -0.3, 0.15), 32)
for k in range(12):   # rays: cones pointing out round the face
    a = 2 * math.pi * k / 12
    ray = lathe('ray', [(0.14, 0), (0.0, 0.45)], mat('ray%d' % k, '#f2c14e', 1.8), 12)
    d = Vector((math.cos(a), 0, math.sin(a)))
    ray.rotation_mode = 'QUATERNION'; ray.rotation_quaternion = d.to_track_quat('Z', 'Y'); ray.location = tuple(d * 1.08)
export('sun.glb')

# space station
reset()
HULL, RED, PANEL, NAVY, GOLDE = mat('hull', '#f3eed2'), mat('red', '#e0313f'), mat('panel', '#2f6fe4'), mat('navy', '#0b1230'), mat('lamp', '#f2c14e', 2.5)
def box(name, size, loc, m):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    ob = link(name, me, m); ob.scale = size; ob.location = loc
    return ob
hub = lathe('hub', [(0.0, -0.55), (0.32, -0.55), (0.36, -0.45), (0.36, 0.45), (0.32, 0.55), (0.0, 0.55)], HULL, 40)
hub.rotation_euler = (0, math.radians(90), 0)
lathe('module', [(0.0, -0.3), (0.22, -0.3), (0.22, 0.3), (0.0, 0.3)], RED, 32).location = (0, 0, 0.55)
lathe('dish', [(0.0, 0.0), (0.26, 0.08), (0.28, 0.1)], HULL, 32).location = (0, 0, 0.9)
sphere('lamp', 0.06, GOLDE, (0, -0.37, 0), 12)
box('truss', (4.2, 0.08, 0.08), (0, 0, 0), NAVY)
for x in (-1.55, -0.85, 0.85, 1.55):
    for z in (0.42, -0.42):
        box('panel', (0.6, 0.04, 0.62), (x, 0, z), PANEL)
        box('panelline', (0.62, 0.05, 0.03), (x, 0, z), HULL)
        box('panelline', (0.03, 0.05, 0.64), (x, 0, z), HULL)
    box('mast', (0.05, 0.05, 1.5), (x, 0, 0), NAVY)
export('station.glb')

# asteroid: one lumpy rock, the site clones it
reset()
ROCK, PIT = mat('rock', '#8a7f72'), mat('pit', '#5f564c')
me = bpy.data.meshes.new('rock'); bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
for v in bm.verts:
    v.co *= 1 + random.uniform(-0.18, 0.18)
bm.to_mesh(me); bm.free()
rock = link('rock', me, ROCK); rock.scale = (1.0, 0.85, 0.8)
for k in range(4):
    on_surface('pit', 0.9, random.uniform(-0.8, 0.8), random.uniform(0, 2 * math.pi), random.uniform(0.15, 0.25), PIT, 0.15, 0.3).parent = rock
export('asteroid.glb')

# trophy cup
reset()
CUP, BASE, STAR = mat('cup', '#f2c14e'), mat('base', '#0b1230'), mat('star', '#f3eed2')
lathe('cup', [(0.0, 0.1), (0.25, 0.12), (0.5, 0.4), (0.72, 0.85), (0.8, 1.3), (0.84, 1.42), (0.76, 1.42), (0.7, 1.32), (0.0, 1.32)], CUP, 56)
lathe('stem', [(0.0, -0.4), (0.2, -0.4), (0.12, -0.1), (0.14, 0.12), (0.0, 0.12)], CUP, 32)
lathe('base', [(0.0, -0.85), (0.62, -0.85), (0.62, -0.62), (0.5, -0.5), (0.3, -0.4), (0.0, -0.4)], BASE, 40)
lathe('plate', [(0.625, -0.8), (0.632, -0.74), (0.632, -0.66), (0.625, -0.62)], CUP, 40)
for side in (-1, 1):
    h = torus('handle', 0.32, 0.06, CUP, 40, 10)
    h.rotation_euler = (math.radians(90), 0, 0); h.location = (side * 0.82, 0, 0.9); h.scale = (0.9, 1.25, 1)
# star emblem on the front
me = bpy.data.meshes.new('star'); bm = bmesh.new()
pts = [(0.22 * (1 if k % 2 == 0 else 0.45) * math.cos(math.pi / 2 + k * math.pi / 5), 0.22 * (1 if k % 2 == 0 else 0.45) * math.sin(math.pi / 2 + k * math.pi / 5)) for k in range(10)]
f = [bm.verts.new((x, 0, y)) for x, y in pts]; b = [bm.verts.new((x, 0.05, y)) for x, y in pts]
bm.faces.new(f); bm.faces.new(b[::-1])
for i in range(10):
    j = (i + 1) % 10; bm.faces.new((f[i], f[j], b[j], b[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
st = link('star', me, STAR); st.location = (0, -0.74, 0.85)
export('trophy.glb')
print('ASTRO ALL DONE')
