# Renders gold/silver/bronze medal images for the site (replaces the medal emoji)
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

def medal(tag, face_hex, rim_hex, x, tilt):
    FACE, RIM, STAR = mat('medal_' + tag, face_hex), mat('medalrim_' + tag, rim_hex), mat('medalstar_' + tag, '#fff6cf', 0.6)
    RED, NAVY = mat('ribbonred_' + tag, '#e0313f'), mat('ribbonnavy_' + tag, '#0b1230')
    grp = bpy.data.objects.new('medal_' + tag, None); bpy.context.collection.objects.link(grp)
    disc = lathe('disc', [(0, -0.07), (0.5, -0.07), (0.5, 0.07), (0, 0.07)], FACE, 48); disc.rotation_euler = (math.radians(90), 0, 0)
    rim = lathe('rim', [(0.5, -0.09), (0.58, -0.09), (0.58, 0.09), (0.5, 0.09)], RIM, 48); rim.rotation_euler = (math.radians(90), 0, 0)
    st = star4('star', 0.3, STAR, (0, -0.09, 0), 0.04)
    loop = lathe('loop', [(0.07, 0), (0.1, 0), (0.1, 0.12), (0.07, 0.12)], RIM, 16); loop.location = (0, 0, 0.56)
    r1 = ribbon('ribbon', (-0.35, 1.5), (-0.06, 0.66), 0.16, RED); r2 = ribbon('ribbon', (0.35, 1.5), (0.06, 0.66), 0.16, NAVY)
    for o in (disc, rim, st, loop, r1, r2): o.parent = grp
    grp.location = (x, 0, 0); grp.rotation_euler = (0, math.radians(tilt), 0)
    return grp

def medal(tag, face_hex, rim_hex, x, tilt):
    FACE, RIM, STAR = mat('medal_' + tag, face_hex), mat('medalrim_' + tag, rim_hex), mat('medalstar_' + tag, '#fff6cf', 0.6)
    RED, NAVY = mat('ribbonred_' + tag, '#e0313f'), mat('ribbonnavy_' + tag, '#0b1230')
    grp = bpy.data.objects.new('medal_' + tag, None); bpy.context.collection.objects.link(grp)
    disc = lathe('disc', [(0, -0.07), (0.5, -0.07), (0.5, 0.07), (0, 0.07)], FACE, 48); disc.rotation_euler = (math.radians(90), 0, 0)
    rim = lathe('rim', [(0.5, -0.09), (0.58, -0.09), (0.58, 0.09), (0.5, 0.09)], RIM, 48); rim.rotation_euler = (math.radians(90), 0, 0)
    st = star4('star', 0.3, STAR, (0, -0.09, 0), 0.04)
    loop = lathe('loop', [(0.07, 0), (0.1, 0), (0.1, 0.12), (0.07, 0.12)], RIM, 16); loop.location = (0, 0, 0.56)
    r1 = ribbon('ribbon', (-0.35, 1.5), (-0.06, 0.66), 0.16, RED); r2 = ribbon('ribbon', (0.35, 1.5), (0.06, 0.66), 0.16, NAVY)
    for o in (disc, rim, st, loop, r1, r2): o.parent = grp
    grp.location = (x, 0, 0); grp.rotation_euler = (0, math.radians(tilt), 0)
    return grp


# Render each medal alone, front-on, to a transparent PNG (used in place of the medal emoji on the site)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_object_outline = True; sh.object_outline_color = (0.043, 0.07, 0.19)
sh.show_cavity = False; sh.show_specular_highlight = True
sc.render.film_transparent = True; sc.render.resolution_x = 256; sc.render.resolution_y = 320; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'
for tag, face, rim in (('gold', '#f2c14e', '#a86f12'), ('silver', '#d6dbe6', '#7c8496'), ('bronze', '#d08a4e', '#7a4a20')):
    reset()
    for c in list(bpy.data.cameras): bpy.data.cameras.remove(c)
    g = medal(tag, face, rim, 0.0, 0); g.rotation_euler = (0, 0, math.radians(-14))
    cd = bpy.data.cameras.new('cam'); cd.type = 'ORTHO'; cd.ortho_scale = 2.35
    cam = bpy.data.objects.new('cam', cd); bpy.context.collection.objects.link(cam)
    cam.location = (0, -6, 0.42); cam.rotation_euler = (math.radians(90), 0, 0); sc.camera = cam
    sc.render.filepath = os.path.join(OUT, 'medal_%s.png' % tag)
    bpy.ops.render.render(write_still=True)
    print('ASTRO OK medal_%s.png' % tag)
print('ASTRO ALL DONE')
