# Astroneers header rocket, built in Blender and exported as a .glb for the site.
# Run inside Blender: it clears the scene, builds the rocket and writes
# ~/Downloads/astroneers3d/rocket.glb
import bpy, bmesh, math, os
from mathutils import Vector

OUT = os.path.expanduser('~/Downloads/astroneers3d')
os.makedirs(OUT, exist_ok=True)

if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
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

CREAM, RED, BLUE, NAVY, GOLD, WHITE = (mat('cream', '#f3eed2'), mat('red', '#e0313f'), mat('blue', '#2f6fe4'),
                                       mat('navy', '#0b1230'), mat('gold', '#f2c14e', 2.0), mat('flamecore', '#fff6cf', 3.0))

def lathe(name, prof, m, seg=48):
    """Spin a (radius, z) profile around Z."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    rings = []
    for r, z in prof:
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    for ring, flip in ((rings[0], True), (rings[-1], False)):
        if ring[0].co.xy.length > 1e-4:
            f = bm.faces.new(ring[::-1] if flip else ring)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    me.materials.append(m)
    return ob

# hull: classic fat comic rocket, nose at the top (+Z)
hull = [(0.0, -1.05), (0.42, -1.05), (0.52, -0.8), (0.6, -0.3), (0.62, 0.1), (0.58, 0.5), (0.47, 0.85), (0.3, 1.12), (0.0, 1.3)]
body = lathe('body', hull[:7] + [(0.47 * 0.999, 0.85)], CREAM)
nose = lathe('nose', [(0.47, 0.85), (0.3, 1.12), (0.12, 1.26), (0.0, 1.3)], RED)
band = lathe('band', [(0.0, 0.0), (0.625, -0.62), (0.635, -0.5), (0.635, -0.42), (0.625, -0.3), (0.0, 0.0)][1:5], RED)
nozzle = lathe('nozzle', [(0.0, -1.0), (0.34, -1.0), (0.4, -1.22), (0.3, -1.22), (0.26, -1.08), (0.0, -1.08)], NAVY)

# porthole: blue glass with a cream rim, on the -Y face (front)
def porthole(z, r):
    rim = lathe('rim', [(r * 1.35, 0), (r * 1.35, 0.07), (r * 1.0, 0.07), (r * 1.0, 0.0)], CREAM, 40)
    glass = lathe('glass', [(0.0, 0.0), (r, 0.0), (r * 0.9, 0.06), (0.0, 0.08)], BLUE, 40)
    for o in (rim, glass):
        o.rotation_euler = (math.pi / 2, 0, 0)
        o.location = (0, -0.6, z)
    shine = lathe('shine', [(0.0, 0.0), (r * 0.28, 0.0), (r * 0.2, 0.02), (0.0, 0.03)], mat('glint', '#ffffff', 1.5), 20)
    shine.rotation_euler = (math.pi / 2, 0, 0); shine.location = (-r * 0.35, -0.68, z + r * 0.35)
porthole(0.32, 0.2)

# fins: three swept fins, red with navy edge
def fin(angle):
    me = bpy.data.meshes.new('fin'); bm = bmesh.new()
    pts = [(0.5, -0.25), (1.0, -0.85), (1.02, -1.25), (0.42, -0.95)]
    t = 0.06
    top = [bm.verts.new((x, t, z)) for x, z in pts]
    bot = [bm.verts.new((x, -t, z)) for x, z in pts]
    bm.faces.new(top); bm.faces.new(bot[::-1])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((top[i], top[j], bot[j], bot[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('fin', me); bpy.context.collection.objects.link(ob)
    me.materials.append(RED)
    bev = ob.modifiers.new('bev', 'BEVEL'); bev.width = 0.025; bev.segments = 2
    ob.rotation_euler = (0, 0, angle)
    return ob
for k in range(3):
    fin(math.radians(90 + 120 * k))

# flame: two nested cones under the nozzle
outer = lathe('flame', [(0.0, -1.2), (0.3, -1.2), (0.22, -1.55), (0.08, -1.85), (0.0, -1.95)], GOLD, 32)
inner = lathe('flamecore', [(0.0, -1.18), (0.17, -1.18), (0.11, -1.45), (0.0, -1.62)], WHITE, 24)

# name each part clearly for the site (flame parts get animated there)
for o in bpy.context.collection.objects:
    o.select_set(True)
bpy.context.view_layer.objects.active = body

path = os.path.join(OUT, 'rocket.glb')
bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=False, export_apply=True, export_yup=True)

# frame it in the viewport so it's visible in Blender too
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        with bpy.context.temp_override(area=area, region=[r for r in area.regions if r.type == 'WINDOW'][0]):
            bpy.ops.view3d.view_all()
print('ASTRO OK', path)
