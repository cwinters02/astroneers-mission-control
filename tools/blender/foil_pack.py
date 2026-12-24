# Astroneers Series 1 foil pack (art direction: ChatGPT's foil pack spec; model: this script).
# 1 unit wide, 1.52 tall, 0.075 deep when closed. Crimped heat seals top and bottom (0.085 of the height),
# tear line 0.10 from the top with a jagged edge. Parts are named for the site's opening animation:
#   pack_body_front, pack_body_back  (origin on the bottom seal line, so they tip apart to open the mouth)
#   top_seal_strip                   (front + back, origin at its right end, so it peels up and to the right)
#   bottom_seal
# Front/back artwork is painted onto the 'pack_front' / 'pack_back' materials by the site at runtime
# (UVs cover the whole face), using the site's own crest and fonts.
# Writes ~/Downloads/astroneers3d/foilpack.glb
import bpy, bmesh, math, os

OUT = os.path.expanduser('~/Downloads/astroneers3d')
os.makedirs(OUT, exist_ok=True)
if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
for m in list(bpy.data.materials): bpy.data.materials.remove(m)

def mat(name, hexc):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; h = hexc.lstrip('#')
    c = tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    b.inputs['Base Color'].default_value = tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)
    b.inputs['Roughness'].default_value = 0.35; b.inputs['Metallic'].default_value = 0.3
    return m
FRONT, BACK = mat('pack_front', '#0b1230'), mat('pack_back', '#0b1230')

W, H, D = 1.0, 1.52, 0.075
SB = 0.085 * H              # bottom seal top edge
ST = H - 0.085 * H          # top seal bottom edge
ZT = H - 0.10 * H           # tear line
COLS = 48
def zig(x):                 # jagged tear: small saw teeth plus a nick at the left end
    t = (x + 0.5) * 34
    return 0.010 * (abs((t % 2) - 1) * 2 - 1) + (0.02 if x < -0.44 else 0)

def depth(x, z):
    """Half-thickness of the pack at (x, z): a soft pillow in the body, flat crimped ribs in the seals."""
    u = (x + W / 2) / W
    if z < SB or z > ST:
        return 0.004 + 0.003 * abs(math.sin(z * 260))          # crimp ribs
    v = (z - SB) / (ST - SB)
    edge = math.sin(math.pi * u) ** 0.55                         # pinched at the side seams
    pil = math.sin(math.pi * v) ** 0.35
    return 0.004 + (D / 2) * edge * pil

def sheet(name, z0, z1, rows, side, m, bottom_zig=False, top_zig=False, origin=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    grid = []
    for r in range(rows + 1):
        row = []
        for c in range(COLS + 1):
            x = -W / 2 + W * c / COLS
            z = z0 + (z1 - z0) * r / rows
            if r == 0 and bottom_zig: z = z0 + zig(x)
            if r == rows and top_zig: z = z1 + zig(x)
            y = -depth(x, z) if side == 'front' else depth(x, z)
            row.append(bm.verts.new((x - origin[0], y - origin[1], z - origin[2])))
        grid.append(row)
    for r in range(rows):
        for c in range(COLS):
            q = (grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c])
            f = bm.faces.new(q if side == 'front' else q[::-1])
            for lp in f.loops:
                X, Y, Z = lp.vert.co.x + origin[0], 0, lp.vert.co.z + origin[2]
                u = (X + W / 2) / W
                lp[uv].uv = (u if side == 'front' else 1 - u, Z / H)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); me.materials.append(m)
    ob.location = origin
    return ob

def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); objs[0].name = name; objs[0].data.name = name
    return objs[0]

body_o = (0, 0, SB)
sheet('pack_body_front', SB, ZT, 40, 'front', FRONT, top_zig=True, origin=body_o)
sheet('pack_body_back', SB, ZT, 40, 'back', BACK, top_zig=True, origin=body_o)
strip_o = (W / 2, 0, ZT)
t1 = sheet('strip_f', ZT, H, 10, 'front', FRONT, bottom_zig=True, origin=strip_o)
t2 = sheet('strip_b', ZT, H, 10, 'back', BACK, bottom_zig=True, origin=strip_o)
join([t1, t2], 'top_seal_strip')
b1 = sheet('seal_f', 0, SB, 8, 'front', FRONT)
b2 = sheet('seal_b', 0, SB, 8, 'back', BACK)
join([b1, b2], 'bottom_seal')

# centre the whole pack on the origin for the site (keep each part's pivot)
for o in bpy.context.collection.objects:
    o.location.z -= H / 2

bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'foilpack.glb'), export_format='GLB', export_apply=True, export_yup=True)
print('ASTRO OK foilpack.glb')
