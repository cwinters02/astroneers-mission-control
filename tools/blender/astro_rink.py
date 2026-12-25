# Astroneers set 3 (built in Blender, exported as .glb for the site):
#   astro, astro_cheer, astro_sad, astro_trophy, astro_lost (empty screens) - Astro rebuilt to match the club logo:
#     blue suit, big round black visor with the white glare, red pack, maroon trim, white gloves, cream stick, skates
#   attackzone - the attacking end of the rink the shot maps are drawn on (tools/blender/render_attackzone.cjs turns it into art/rink-*.webp)
# Runs in Blender's console like the others, or without Blender's window:
#   pip install bpy && ASTRO_OUT=models python3 tools/blender/astro_rink.py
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


if not globals().get('CRM'): CRM, NAVY, RED, GOLD = '#f3eed2', '#0b1230', '#e0313f', '#f2c14e'

def tube(name, pts, rad, m, seg=10):
    """Tube through pts with a radius per point (tapers to nothing at the ends)."""
    ctr = sum((Vector(p) for p in pts), Vector()) / len(pts); pts = [Vector(p) - ctr for p in pts]  # own centre, so the outline grows evenly
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []; q = None
    for i, p in enumerate(pts):
        a, b = Vector(pts[max(0, i - 1)]), Vector(pts[min(len(pts) - 1, i + 1)]); d = (b - a).normalized()
        q = d.to_track_quat('Z', 'Y') if q is None else (q @ Vector((0, 0, 1))).rotation_difference(d) @ q  # carry the frame along so it never flips
        rings.append([bm.verts.new(Vector(p) + q @ Vector((rad[i] * math.cos(2 * math.pi * k / seg), rad[i] * math.sin(2 * math.pi * k / seg), 0))) for k in range(seg)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = link(name, me, m); ob.location = ctr
    return ob

def bevelbox(name, sx, sy, sz, m, loc, bev=0.06):
    ob = box(name, sx, sy, sz, m, loc); md = ob.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = 3
    return ob

# ---------------------------------------------------------------- Astro, straight off the logo
def astro(pose, fname):
    reset()
    BLUE, DEEP, MAR, REDM = mat('suit', '#5fa3dc'), mat('suitdark', '#2f6fb0'), mat('maroon', '#8f3040'), mat('pack_red', RED)
    INK, WHITE, CREAM = mat('ink', '#0b1230'), mat('glovewhite', '#f7f5ea'), mat('cream', CRM)
    sad = pose == 'sad'; hz = 1.62 - (0.1 if sad else 0); hy = -0.1 - (0.08 if sad else 0); ps = []
    # helmet + visor
    ps.append(sphere('helmet', 0.7, BLUE, (0, hy, hz), 44))
    vz, vy = hz - (0.14 if sad else 0.02), hy - 0.36
    ps.append(sphere('visordark', 0.53, INK, (0, vy, vz), 40, (1, 0.72, 1)))
    def onv(a, r):  # a point on the visor's front, angle a, distance r from its middle
        return (r * math.cos(a), vy - 0.72 * math.sqrt(max(0, 0.53 ** 2 - r * r)) - 0.012, vz + r * math.sin(a))
    N = 18; A = [math.radians(118 + 128 * k / N) for k in range(N + 1)]
    ps.append(tube('visorshine', [onv(a, 0.385) for a in A], [0.012 + 0.058 * math.sin(math.pi * k / N) for k in range(N + 1)], mat('visorshine', '#ffffff', 2.0)))
    ps.append(sphere('visorshine', 0.062, mat('visorshine2', '#ffffff', 2.0), onv(math.radians(52), 0.27), 14, (1, 0.5, 1.2)))
    ps.append(sphere('visorshine', 0.036, mat('visorshine3', '#ffffff', 2.0), onv(math.radians(28), 0.3), 12, (1, 0.5, 1)))
    ps.append(bevelbox('helmetfin', 0.26, 0.5, 0.2, DEEP, (0, hy + 0.12, hz + 0.63)))
    for sx in (-1, 1):
        e = lathe('earcup', [(0, -0.06), (0.19, -0.06), (0.19, 0.06), (0, 0.06)], REDM, 24); e.location = (sx * 0.69, hy + 0.05, hz); e.rotation_euler = (0, math.radians(90), 0); ps.append(e)
    # collar, jersey, chest panel, pack
    c = lathe('collar', [(0.0, -0.09), (0.5, -0.09), (0.55, 0.0), (0.5, 0.09), (0.0, 0.09)], MAR, 36); c.location = (0, -0.04, 1.04); ps.append(c)
    t = lathe('jersey', [(0.0, -0.42), (0.52, -0.42), (0.6, -0.12), (0.6, 0.16), (0.48, 0.36), (0.0, 0.38)], BLUE, 40); t.location = (0, 0, 0.68); ps.append(t)
    h = lathe('hem', [(0.0, -0.05), (0.545, -0.05), (0.565, 0.05), (0.0, 0.05)], MAR, 40); h.location = (0, 0, 0.33); ps.append(h)
    ps.append(bevelbox('chestframe', 0.56, 0.1, 0.34, INK, (0, -0.56, 0.72), 0.05)); ps.append(bevelbox('chestpanel', 0.47, 0.1, 0.25, DEEP, (0, -0.585, 0.72), 0.04))
    ps.append(box('chestbar_light', 0.3, 0.03, 0.05, CREAM, (-0.03, -0.64, 0.76)))
    ps.append(bevelbox('airtank', 0.78, 0.34, 0.86, REDM, (0, 0.62, 0.86), 0.1)); ps.append(bevelbox('airtankcap', 0.5, 0.26, 0.2, MAR, (0, 0.62, 1.36), 0.06))
    # breezers, socks, skates
    b = lathe('breezers', [(0.0, -0.13), (0.5, -0.13), (0.54, 0.1), (0.0, 0.12)], INK, 40); b.location = (0, 0, 0.2); ps.append(b)
    for sx in (-1, 1):
        x = sx * 0.26
        if pose == 'lost': continue
        ps.append(rod('leg', (sx * 0.23, 0, 0.12), (x, 0, -0.3), 0.18, BLUE))
        s = lathe('sock', [(0, -0.045), (0.195, -0.045), (0.195, 0.045), (0, 0.045)], REDM, 24); s.location = (x, 0, -0.13); ps.append(s)
        ps.append(sphere('skateboot', 0.21, INK, (x, -0.07, -0.36), 20, (0.95, 1.45, 0.72)))
        ps.append(bevelbox('skateblade', 0.06, 0.62, 0.09, CREAM, (x, -0.08, -0.56), 0.02))
    SH = [(sx * 0.55, -0.02, 0.92) for sx in (-1, 1)]
    for sx in (-1, 1):
        ps.append(sphere('shoulder', 0.24, BLUE, SH[(sx + 1) // 2], 22)); ps.append(sphere('shoulderpatch', 0.1, INK, (sx * 0.73, -0.12, 0.98), 14, (0.6, 1, 1)))
    def arm(i, elbow, hand):
        ps.append(rod('arm', SH[i], elbow, 0.155, BLUE)); ps.append(sphere('elbow', 0.165, MAR, elbow, 18)); ps.append(rod('forearm', elbow, hand, 0.145, BLUE))
        d = (Vector(hand) - Vector(elbow)).normalized(); cu = Vector(hand) - d * 0.13
        ps.append(rod('cuff', tuple(cu - d * 0.05), tuple(cu + d * 0.05), 0.175, INK)); ps.append(sphere('glove', 0.2, WHITE, hand, 20, (1, 0.9, 0.95)))
    def stick(a, b, up):  # shaft a (butt) -> b (heel), then a blade bent toward `up`
        a, b, up = Vector(a), Vector(b), Vector(up).normalized(); d = (b - a).normalized()
        ps.append(rod('stickshaft', tuple(a), tuple(b), 0.058, CREAM)); ps.append(rod('stickgrip', tuple(a), tuple(a + d * 0.22), 0.07, INK))
        ps.append(tube('stickblade', [tuple(b - d * 0.02), tuple(b + d * 0.1 + up * 0.08), tuple(b + d * 0.14 + up * 0.46)], [0.06, 0.095, 0.085], CREAM, 12))
        ps.append(tube('sticktape', [tuple(b + d * 0.113 + up * 0.2), tuple(b + d * 0.13 + up * 0.38)], [0.105, 0.102], INK, 12))
    if pose == 'cheer':
        a, b = Vector((1.25, -0.2, 2.35)), Vector((-1.15, -0.2, 2.72)); stick(a, b, (0, 0, 1))
        for i, k in ((1, 0.17), (0, 0.8)):
            p = a.lerp(b, k); arm(i, ((-1, 1)[i] * 0.95, -0.12, 1.4), tuple(p))
        for k, (x, z) in enumerate(((-1.45, 2.1), (1.55, 2.85), (0.2, 3.05), (-0.65, 3.2), (1.5, 1.7))): ps.append(star4('cheerstar', 0.16, mat('cheerstar%d' % k, GOLD, 1.5), (x, -0.25, z), 0.04))
    elif pose == 'sad':
        arm(0, (-0.8, -0.08, 0.6), (-0.78, -0.2, 0.22)); arm(1, (0.8, -0.08, 0.62), (0.86, -0.25, 0.26))
        stick((0.72, -0.27, 0.62), (1.42, -0.27, -0.5), (1, 0, 0.12))
        CL = mat('cloud', '#8a93ad')
        for x, z, r in ((-0.28, 2.75, 0.26), (0.08, 2.86, 0.34), (0.42, 2.74, 0.25)): ps.append(sphere('raincloud', r, CL, (x, 0, z), 18))
        for k in range(5): ps.append(rod('rain', (-0.3 + k * 0.18, -0.05, 2.52 - (k % 2) * 0.05), (-0.35 + k * 0.18, -0.05, 2.36 - (k % 2) * 0.05), 0.026, mat('rain%d' % k, '#7ad7ff', 1.0)))
    elif pose == 'trophy':
        CUP = mat('cup', GOLD)
        for i, sx in ((0, -1), (1, 1)): arm(i, (sx * 0.95, -0.12, 1.45), (sx * 0.4, -0.15, 2.52))
        c = lathe('cup', [(0.0, 0.0), (0.12, 0.0), (0.08, 0.14), (0.1, 0.24), (0.42, 0.42), (0.5, 0.84), (0.0, 0.84)], CUP, 40); c.location = (0, -0.15, 2.62); ps.append(c)
        b = lathe('cupbase', [(0, -0.08), (0.3, -0.08), (0.3, 0.08), (0, 0.08)], INK, 32); b.location = (0, -0.15, 2.56); ps.append(b)
        for sx in (-1, 1): ps.append(tube('cuphandle', [(sx * 0.46, -0.15, 3.36), (sx * 0.72, -0.15, 3.28), (sx * 0.66, -0.15, 3.0), (sx * 0.36, -0.15, 2.94)], [0.045] * 4, CUP))
        ps.append(star4('cupstar_light', 0.17, mat('cupstar', '#fff6cf', 1.0), (0, -0.62, 3.2), 0.03))
    elif pose == 'lost':  # adrift: legs loose, one hand up waving, stick floating away, question mark
        for sx, foot in ((-1, (-0.55, 0.05, -0.38)), (1, (0.34, -0.1, -0.5))):
            hip = Vector((sx * 0.22, 0, 0.12)); f = Vector(foot); d = (f - hip).normalized(); out = Vector((d.z, 0, -d.x)) * (1 if sx < 0 else 1)
            ps.append(rod('leg', tuple(hip), foot, 0.18, BLUE)); q = hip.lerp(f, 0.62); ps.append(rod('sock', tuple(q - d * 0.045), tuple(q + d * 0.045), 0.195, REDM))
            b = sphere('skateboot', 0.21, INK, tuple(f + d * 0.05 + Vector((0, -0.07, 0))), 20, (0.95, 1.45, 0.72)); b.rotation_euler = (0, math.atan2(-d.x, -d.z), 0); ps.append(b)
            k = bevelbox('skateblade', 0.06, 0.62, 0.09, CREAM, tuple(f + d * 0.25 + Vector((0, -0.08, 0))), 0.02); k.rotation_euler = b.rotation_euler; ps.append(k)
        arm(0, (-0.95, -0.12, 0.72), (-1.22, -0.22, 0.36)); arm(1, (1.0, -0.1, 1.12), (1.2, -0.2, 1.62))
        stick((-1.75, -0.3, 1.75), (-1.25, -0.3, 0.95), (-1, 0, -0.35))
        Q = [(0.98 + 0.25 * math.cos(a), -0.2, 2.72 + 0.25 * math.sin(a)) for a in [math.radians(170 - 230 * k / 14) for k in range(15)]] + [(0.98, -0.2, 2.42), (0.98, -0.2, 2.3)]
        GQ = mat('question', GOLD, 1.0); ps.append(tube('question', Q, [0.075] * len(Q), GQ, 12)); ps.append(sphere('questiondot', 0.095, GQ, (0.98, -0.2, 2.1), 16))
    else:  # the logo pose: both gloves on the stick, blade up on his right
        a, b = Vector((1.2, -0.72, 0.12)), Vector((-1.1, -0.72, 0.72)); stick(a, b, (-0.15, 0, 1))
        for i, k in ((1, 0.27), (0, 0.66)): arm(i, ((-1, 1)[i] * 0.84, -0.3, 0.6), tuple(a.lerp(b, k)))
    grp = group('astro', ps); grp.rotation_euler = (math.radians(6 if pose == 'std' else 0), math.radians(-14 if pose == 'lost' else 0), math.radians(-14))
    export(fname)
for pose, f in (('std', 'astro.glb'), ('cheer', 'astro_cheer.glb'), ('sad', 'astro_sad.glb'), ('trophy', 'astro_trophy.glb'), ('lost', 'astro_lost.glb')): astro(pose, f)

# ---------------------------------------------------------------- attacking zone for the shot maps
# 1 unit = 100 of the shot map's own 340 x 304 grid; the net is on the camera's side (-Y), the blue line far away.
reset()
def P2(u, v): return ((u - 170) / 100, (152 - v) / 100)
def zone(name, u0, v0, u1, v1, r, z0, z1, m, seg=14):
    """Slab with the two end-board corners rounded and the neutral-zone side cut straight."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); pts = [(u0, v0), (u0, v1 - r)]
    pts += [(u0 + r - r * math.cos(math.pi / 2 * k / seg), v1 - r + r * math.sin(math.pi / 2 * k / seg)) for k in range(1, seg + 1)]
    pts += [(u1 - r + r * math.sin(math.pi / 2 * k / seg), v1 - r + r * math.cos(math.pi / 2 * k / seg)) for k in range(seg + 1)] + [(u1, v0)]
    pts = [P2(*p) for p in pts]; lo = [bm.verts.new((x, y, z0)) for x, y in pts]; hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(len(pts)): j = (i + 1) % len(pts); bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return link(name, me, m)
def wall(name, off0, off1, z0, z1, m, seg=14, r=58):
    """Boards: a strip that follows the ice edge, from off0 to off1 outside it."""
    def path(o):
        u0, u1, v1, rr = 4 - o, 336 + o, 300 + o, r + o; p = [(u0, 2), (u0, v1 - rr)]
        p += [(u0 + rr - rr * math.cos(math.pi / 2 * k / seg), v1 - rr + rr * math.sin(math.pi / 2 * k / seg)) for k in range(1, seg + 1)]
        p += [(u1 - rr + rr * math.sin(math.pi / 2 * k / seg), v1 - rr + rr * math.cos(math.pi / 2 * k / seg)) for k in range(seg + 1)] + [(u1, 2)]
        return [P2(*q) for q in p]
    A, B = path(off0), path(off1); me = bpy.data.meshes.new(name); bm = bmesh.new()
    a0, a1 = [bm.verts.new((*p, z0)) for p in A], [bm.verts.new((*p, z1)) for p in A]; b0, b1 = [bm.verts.new((*p, z0)) for p in B], [bm.verts.new((*p, z1)) for p in B]
    for i in range(len(A) - 1): bm.faces.new((a0[i], a0[i+1], a1[i+1], a1[i])); bm.faces.new((b0[i+1], b0[i], b1[i], b1[i+1])); bm.faces.new((a1[i], a1[i+1], b1[i+1], b1[i])); bm.faces.new((a0[i+1], a0[i], b0[i], b0[i+1]))
    for i in (0, -1): bm.faces.new((a0[i], a1[i], b1[i], b0[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return link(name, me, m)
ICE, INK, CREAM, BL, RL = mat('ice', '#eef6ff'), mat('boards', NAVY), mat('boardcap', CRM), mat('blueline', '#2f6fe4'), mat('redline', RED)
zone('slab', -4, 2, 344, 308, 64, -0.14, -0.01, INK); zone('ice_light', 4, 2, 336, 300, 58, -0.012, 0.0, ICE)
wall('boards', 0, 7, -0.02, 0.1, RL); wall('boardkick', -0.6, 0.4, -0.01, 0.035, mat('kick', GOLD)); wall('boardcap', -0.8, 8, 0.1, 0.125, CREAM)
def slab(name, u, v, w, d, m, z=0.004): return box(name, w / 100, d / 100, z, m, (*P2(u, v), z / 2))
def ringm(name, u, v, r, w, m, z=0.004, seg=56):
    o = lathe(name, [(r / 100 - w / 200, 0), (r / 100 + w / 200, 0), (r / 100 + w / 200, z), (r / 100 - w / 200, z), (r / 100 - w / 200, 0)], m, seg); o.location = (*P2(u, v), 0); return o
slab('line_light', 170, 43.5, 331, 7, BL); slab('line_light', 170, 264, 326, 2.6, RL)
def halfdisc(name, r0, r1, z, m, seg=36):  # half circle in front of the goal line
    me = bpy.data.meshes.new(name); bm = bmesh.new(); A = [math.pi * k / seg for k in range(seg + 1)]
    o = [bm.verts.new((r1 * math.cos(a), r1 * math.sin(a), z)) for a in A]; i = [bm.verts.new((r0 * math.cos(a), r0 * math.sin(a), z)) for a in A]
    for k in range(seg): bm.faces.new((i[k], o[k], o[k + 1], i[k + 1]))
    bm.to_mesh(me); bm.free(); ob = link(name, me, m); ob.location = (*P2(170, 263), 0); return ob
halfdisc('crease_light', 0.001, 0.29, 0.002, mat('crease', '#8fd0ff')); halfdisc('creaseline_light', 0.28, 0.302, 0.004, RL)
for u in (62, 278):
    ringm('circle_light', u, 132, 42, 2.4, RL); d = lathe('dot_light', [(0, 0), (0.05, 0), (0.05, 0.004), (0, 0.004)], RL, 24); d.location = (*P2(u, 132), 0)
    for sx in (-1, 1):
        for sy in (-1, 1): slab('hash_light', u + sx * 10, 132 + sy * 47, 2.2, 8, RL)
# net: red posts, bar and base, with a real mesh of thin cords
NR, NW = mat('netpost', RED), mat('netcord', '#ffffff', 1.0); H = 0.2; x0, x1 = -0.24, 0.24; yf = P2(0, 264)[1]; yb = P2(0, 281)[1]
for a, b in (((x0, yf, 0), (x0, yf, H)), ((x1, yf, 0), (x1, yf, H)), ((x0, yf, H), (x1, yf, H)), ((x0, yf, 0.01), (x0 + .03, yb, 0.01)), ((x1, yf, 0.01), (x1 - .03, yb, 0.01)), ((x0 + .03, yb, 0.01), (x1 - .03, yb, 0.01))): o = rod('goalpost', a, b, 0.02, NR)
for p in ((x0, yf, H), (x1, yf, H)): sphere('goalpost', 0.02, NR, p, 12)
for k in range(13):
    x = x0 + (x1 - x0) * k / 12; rod('netv', (x, yf, H), (x * 0.9, yb, 0.01), 0.0045, NW)
for k in range(1, 7):
    t = k / 7; rod('neth', (x0 + .03 * t, yf + (yb - yf) * t, H * (1 - t)), (x1 - .03 * t, yf + (yb - yf) * t, H * (1 - t)), 0.0045, NW)
export('attackzone.glb')
