# Renders site icons from the Blender models already exported to ~/Downloads/astroneers3d (replaces emoji on the site)
import bpy, os, math
from mathutils import Vector
OUT = os.path.expanduser('~/Downloads/astroneers3d'); ICO = os.path.join(OUT, 'icons'); os.makedirs(ICO, exist_ok=True)
JOBS = [('trophy', 'trophy', (0, 0, -20)), ('net', 'goalnet', (15, 0, -25)), ('rocket', 'rocket', (0, 0, 0)), ('ringplanet', 'planet', (0, 0, 0)),
        ('astro', 'astronaut', (0, 0, 0)), ('station', 'satellite', (10, 0, -20)), ('puck', 'puck', (0, 0, 0)), ('sheriff', 'sheriff', (0, 0, 0)),
        ('banner', 'banner', (0, 0, 0)), ('comet', 'comet', (0, 0, 0)), ('astro_cheer', 'cheer', (0, 0, 0)), ('astro_sad', 'sad', (0, 0, 0))]
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_object_outline = True; sh.object_outline_color = (0.043, 0.07, 0.19)
sh.show_cavity = False; sh.show_specular_highlight = True
sc.render.film_transparent = True; sc.render.resolution_x = 192; sc.render.resolution_y = 192; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Standard'
def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)
    for c in list(bpy.data.cameras): bpy.data.cameras.remove(c)
for src, name, rot in JOBS:
    p = os.path.join(OUT, src + '.glb')
    if not os.path.exists(p): print('ASTRO SKIP', src); continue
    clear(); bpy.ops.import_scene.gltf(filepath=p)
    for m in bpy.data.materials:   # workbench reads the viewport colour, so copy the base colour over
        if m.use_nodes and 'Principled BSDF' in m.node_tree.nodes:
            b = m.node_tree.nodes['Principled BSDF']; c = list(b.inputs['Base Color'].default_value)
            if b.inputs['Emission Strength'].default_value > 0: c = list(b.inputs['Emission Color'].default_value)
            m.diffuse_color = c
    roots = [o for o in bpy.context.scene.objects if o.parent is None]
    piv = bpy.data.objects.new('piv', None); bpy.context.collection.objects.link(piv)
    for o in roots: o.parent = piv
    piv.rotation_euler = tuple(math.radians(a) for a in rot); bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in bpy.context.scene.objects if o.type == 'MESH' for c in o.bound_box]
    lo = Vector((min(v.x for v in pts), min(v.y for v in pts), min(v.z for v in pts))); hi = Vector((max(v.x for v in pts), max(v.y for v in pts), max(v.z for v in pts)))
    ctr = (lo + hi) / 2; size = max(hi.x - lo.x, hi.z - lo.z)
    cd = bpy.data.cameras.new('cam'); cd.type = 'ORTHO'; cd.ortho_scale = size * 1.12
    cam = bpy.data.objects.new('cam', cd); bpy.context.collection.objects.link(cam)
    cam.location = (ctr.x, lo.y - 10, ctr.z); cam.rotation_euler = (math.radians(90), 0, 0); sc.camera = cam
    sc.render.filepath = os.path.join(ICO, name + '.png'); bpy.ops.render.render(write_still=True)
    print('ASTRO OK', name)
print('ASTRO ALL DONE')
