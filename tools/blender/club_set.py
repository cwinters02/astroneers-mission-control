# Astroneers set 4 (built in Blender, exported as .glb):
#   goalnet3      the net shot map            finalscup    Club Finals cup (live 3D on Home, logo added by the site)
#   div1..div10   Road to Div 1 planets       aw_*         one trophy per award
#   rafter, ban_* arena truss and banners     crime_*      Hall of Shame evidence
# Run:  pip install bpy && ASTRO_OUT=/tmp/set python3 tools/blender/club_set.py
# Then: tools/blender/render_set.cjs turns them into art/set/*.webp. Only finalscup.glb is loaded by the site itself.
import os
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'astro_rink.py')).read()
exec(_src[:_src.index('# ---------------------------------------------------------------- Astro, straight off')])  # shared helpers

INKC, REDC, LB, DB, MARC = '#0b1230', '#e0313f', '#5fa3dc', '#2f6fb0', '#8f3040'
def rot(o, x=0, y=0, z=0): o.rotation_mode = 'XYZ'; o.rotation_euler = tuple(math.radians(a) for a in (x, y, z)); return o
def turn(name, prof, m, loc=(0, 0, 0), seg=48):  # lathe with its origin in the middle, so the outline grows evenly
    zs = [p[1] for p in prof]; c = (min(zs) + max(zs)) / 2
    o = lathe(name, [(r, z - c) for r, z in prof], m, seg); o.location = (loc[0], loc[1], loc[2] + c); return o
def disc(name, r, h, m, loc=(0, 0, 0), seg=40): return turn(name, [(0, 0), (r, 0), (r, h), (0, h)], m, loc, seg)
def bar(name, a, b, r, m): return tube(name, [a, b], [r, r], m, 14)
def hoop(name, R, r, m, loc=(0, 0, 0), n=40, seg=10):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); V = [[bm.verts.new(((R + r * math.cos(2*math.pi*k/seg)) * math.cos(2*math.pi*i/n), (R + r * math.cos(2*math.pi*k/seg)) * math.sin(2*math.pi*i/n), r * math.sin(2*math.pi*k/seg))) for k in range(seg)] for i in range(n)]
    for i in range(n):
        for k in range(seg): bm.faces.new((V[i][k], V[(i+1) % n][k], V[(i+1) % n][(k+1) % seg], V[i][(k+1) % seg]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = link(name, me, m); o.location = loc; return o
def plate(name, pts, d, m, loc=(0, 0, 0)):  # flat shape in x,z pushed out to depth d
    me = bpy.data.meshes.new(name); bm = bmesh.new(); f = [bm.verts.new((x, -d/2, z)) for x, z in pts]; b = [bm.verts.new((x, d/2, z)) for x, z in pts]
    cx, cz = sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts); cf, cb = bm.verts.new((cx, -d/2, cz)), bm.verts.new((cx, d/2, cz))  # fans from the middle: stars aren't convex
    for i in range(len(pts)): j = (i+1) % len(pts); bm.faces.new((f[i], f[j], b[j], b[i])); bm.faces.new((cf, f[j], f[i])); bm.faces.new((cb, b[i], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = link(name, me, m); o.location = loc; return o
def star5(r, q=0.45): return [((r if k % 2 == 0 else r*q) * math.cos(math.pi/2 + k*math.pi/5), (r if k % 2 == 0 else r*q) * math.sin(math.pi/2 + k*math.pi/5)) for k in range(10)]
def words(body, size, m, loc, ext=0.03):
    cu = bpy.data.curves.new('words', 'FONT'); cu.body = body; cu.size = size; cu.extrude = ext; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    o = bpy.data.objects.new('words_light', cu); bpy.context.collection.objects.link(o); cu.materials.append(m); o.location = loc; rot(o, 90)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); n = link('words_light', me, None); n.matrix_world = o.matrix_world.copy(); n.location = loc; rot(n, 90)
    bpy.data.objects.remove(o); return n
def puck(loc=(0, 0, 0), r=0.42, h=0.2, name='puck'):
    INK = mat('puckink', '#1d2747'); return [disc(name, r, h, INK, loc), turn('puckband', [(r + .004, h*.32), (r + .012, h*.5), (r + .004, h*.68)], mat('puckcream', '#4a5a86'), loc)]
def hstick(a, b, up, G, T, r=0.055):  # straight stick, blade bent toward up
    a, b, up = Vector(a), Vector(b), Vector(up).normalized(); d = (b - a).normalized()
    return [bar('shaft', tuple(a), tuple(b), r, G), bar('grip', tuple(a), tuple(a + d*.24), r*1.25, T), tube('blade', [tuple(b - d*.02), tuple(b + d*.12 + up*.1), tuple(b + d*.16 + up*.52)], [r*1.05, r*1.7, r*1.5], G, 12), tube('bladetape', [tuple(b + d*.135 + up*.24), tuple(b + d*.15 + up*.42)], [r*1.85, r*1.8], T, 12)]

# ---------------------------------------------------------------- goal net, straight on. 1 unit = 100 of the map's 240 x 128 mouth
reset()
R, W = mat('post', REDC), mat('cord', '#ffffff', 1.0); X, Hh = 1.27, 1.35; T, B = 0.4, 0.95
arc = lambda sx: [(sx * (X - .16 + .16*math.sin(a)), 0, Hh - .16 + .16*math.cos(a)) for a in [math.pi/2*(1 - k/6) for k in range(7)]]
P = [(-X, 0, 0)] + arc(-1) + arc(1)[::-1] + [(X, 0, 0)]; tube('post', P, [0.075]*len(P), R, 16)
b = lambda x, t: (x, T + (B - T)*t, (Hh - .03)*(1 - t) + .02)
for x in (-X, X): tube('base', [(x, 0, .03), (x*.93, B, .03)], [.05, .05], R, 12)
tube('base', [(-X*.93, B, .03), (X*.93, B, .03)], [.05, .05], R, 12)
for k in range(25): x = -X + 2*X*k/24; tube('neth', [(x, 0, Hh), b(x*.97, 0), b(x*.93, 1)], [.008]*3, W, 5)
for k in range(15): t = k/14; tube('netv', [(-X*.97, *b(0, t)[1:]), (X*.97, *b(0, t)[1:])], [.008]*2, W, 5)
for sx in (-1, 1):
    for k in range(1, 9): t = k/9; tube('netv', [(sx*X, 0, Hh*(1 - t)), (sx*X*.96, *b(0, t)[1:])], [.008]*2, W, 5)
slabm = box('floor_light', 4.1, 2.5, .1, mat('ice', '#eef6ff'), (0, .15, -.055)); box('edge', 4.16, 2.56, .16, mat('edge', INKC), (0, .15, -.1))
halfm = bpy.data.meshes.new('crease'); bm = bmesh.new(); A = [math.pi*k/40 for k in range(41)]; c0 = bm.verts.new((0, 0, 0)); vs = [bm.verts.new((1.62*math.cos(a), -.98*math.sin(a), 0)) for a in A]
for i in range(40): bm.faces.new((c0, vs[i+1], vs[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(halfm); bm.free(); o = link('crease_light', halfm, mat('crease', '#8fd0ff')); o.location = (0, 0, .002)
E_ = [(1.62*math.cos(a), -.98*math.sin(a), .006) for a in A]; tube('creaseline_light', E_, [.018]*41, mat('creaseline', REDC), 6); box('goalline_light', 4.1, .05, .006, mat('gl', REDC), (0, 0, .004))
export('goalnet3.glb')

# ---------------------------------------------------------------- Club Finals cup (the site puts the logo on "decal")
reset()
G, GD, INK, CR, RR = mat('gold', GOLD), mat('golddark', '#c8902a'), mat('ink', INKC), mat('cream', CRM), mat('red', REDC)
turn('foot', [(0, 0), (.78, 0), (.78, .2), (.7, .26), (0, .26)], INK); turn('band', [(0, .26), (.64, .26), (.64, .36), (0, .36)], CR); turn('foot2', [(0, .36), (.6, .36), (.56, .62), (0, .62)], INK); turn('band', [(0, .62), (.52, .62), (.52, .7), (0, .7)], RR)
turn('stem', [(0, .7), (.4, .7), (.2, .84), (.13, 1.0), (.22, 1.1), (.13, 1.18), (0, 1.18)], GD)
turn('bowl', [(0, 1.15), (.2, 1.16), (.5, 1.3), (.76, 1.6), (.88, 2.0), (.9, 2.35), (.84, 2.35), (0, 2.2)], G, seg=56); turn('lip', [(.84, 2.3), (.97, 2.32), (.97, 2.44), (.84, 2.44), (.84, 2.3)], GD, seg=56)
for sx in (-1, 1): tube('ear', [(sx*.88, 0, 2.22), (sx*1.18, 0, 2.3), (sx*1.36, 0, 2.08), (sx*1.24, 0, 1.76), (sx*.98, 0, 1.6), (sx*.7, 0, 1.56)], [.075]*6, G, 12)
for f in (0,): rot(hoop('orbit', 1.3, .045, mat('orbit', '#7ad7ff', 1.0), (0, 0, 1.5), 64), 12, -14)
sphere('moonlet', .12, RR, (-1.12, -.62, 1.72), 18)
for k, s in enumerate((-1, 0, 1)): plate('star_light', star5(.2 + .1*(s == 0)), .07, mat('starlight%d' % k, '#fff6cf', 1.0), (s*.5, 0, 2.72 + .16*(s == 0)))
rot(disc('badge', .46, .06, INK, (0, -.93, 1.93)), 90); me = bpy.data.meshes.new('decal'); bm = bmesh.new(); uv = bm.loops.layers.uv.new(); q = [(-.4, -.4, 0, 1), (.4, -.4, 1, 1), (.4, .4, 1, 0), (-.4, .4, 0, 0)]
v = [bm.verts.new((x, 0, z)) for x, z, _, _ in q]; f = bm.faces.new(v)
for l, p in zip(f.loops, q): l[uv].uv = (p[2], 1 - p[3])
bm.to_mesh(me); bm.free(); o = link('decal_light', me, mat('decal', '#ffffff', 1.0)); o.location = (0, -1.0, 1.93)
export('finalscup.glb')

# ---------------------------------------------------------------- Road to Div 1: ten planets
def world(d, base, spots=(), bands=(), ringc=None, moon=None, crat=None, cap=None):
    reset(); random.seed(d*7); sphere('planet', 1, mat('planet', base), seg=52)
    for i, (z, h, c) in enumerate(bands):
        P = [(math.sqrt(max(0, 1.006**2 - zz*zz)), zz) for zz in (z - h, z - h/2, z, z + h/2, z + h)]; turn('streakband', P, mat('band%d' % i, c), seg=52)
    S = [mat('sp%d' % i, c) for i, c in enumerate(spots)]
    for k in range(9 if spots else 0): on_surface('streakspot', 1.0, random.uniform(-.9, .9), -math.pi/2 + (k/8 - .5)*2.4, random.uniform(.2, .42), S[k % len(S)], .1, .12)
    if crat:
        for k in range(8): on_surface('streakcr', 1.0, random.uniform(-.9, .95), -math.pi/2 + (k/7 - .5)*2.3, random.uniform(.1, .24), mat('cr%d' % k, crat), .1, .12)
    if cap: turn('streakcap', [(0, 1.012)] + [(1.008*math.sin(a), 1.008*math.cos(a)) for a in (.15, .3, .42)], mat('cap', cap), seg=40)
    if ringc: r = turn('ringplanet', [(1.3, -.02), (1.72, -.02), (1.72, .02), (1.3, .02), (1.3, -.02)], mat('ringc', ringc), seg=64); rot(r, 18, -20)
    if moon: sphere('moon', .2, mat('mooncol', moon), (1.2, -.3, .85), 20)
world(10, '#aeb6c6', crat='#858fa3'); export('div10.glb')
world(9, '#c9623c', spots=('#9e3f24', '#e08a5a')); export('div9.glb')
world(8, '#2fb3a0', spots=('#1d7a6c', '#7fe0c8')); export('div8.glb')
world(7, '#a9dcff', bands=((.3, .16, '#e9f7ff'), (-.35, .13, '#74b9ec')), cap='#ffffff'); export('div7.glb')
world(6, '#7a55e0', bands=((.25, .12, '#ff7ab8'), (-.3, .2, '#5836b4')), ringc='#f2c14e'); export('div6.glb')
world(5, '#4fb36b', spots=('#2f8f4c', '#a7e07d'), moon='#f3eed2'); export('div5.glb')
world(4, '#ff7a3c', spots=('#c2321f', '#ffd36b'), moon='#8f3040'); export('div4.glb')
world(3, '#ff8fc4', bands=((.45, .12, '#fff0da'), (.02, .16, '#e85a9c'), (-.5, .12, '#fff0da')), ringc='#b9d8ff'); export('div3.glb')
world(2, '#2f6fe4', spots=('#f7f5ea', '#4fb36b', '#f7f5ea'), ringc='#e0313f', moon='#f3eed2'); export('div2.glb')
world(1, '#f2c14e', bands=((.3, .13, '#ffe49a'), (-.32, .16, '#d99a2b')), ringc='#fff6cf'); plate('star_light', star5(.42), .1, mat('st', '#fff6cf', 1.0), (0, -1.05, .02)); export('div1.glb')

# ---------------------------------------------------------------- award trophies, all on the same stand
def stand():
    reset(); bevelbox('stand', 1.5, .95, .34, mat('ink', INKC), (0, 0, .17), .06); bevelbox('stand2', 1.2, .78, .16, mat('cream', CRM), (0, 0, .42), .04); bevelbox('nameplate', .7, .05, .17, mat('gold', GOLD), (0, -.49, .17), .02)
    return mat('g', GOLD), mat('gd', '#c8902a'), mat('i', INKC), mat('c', CRM), mat('r', REDC)
G, GD, INK, CR, RR = stand()  # Hart: Astro's helmet in gold
sphere('head', .68, G, (0, 0, 1.2), 44); sphere('visordark', .52, INK, (0, -.38, 1.2), 36, (1, .74, 1)); turn('neck', [(0, .5), (.5, .5), (.42, .68), (0, .68)], GD)
tube('visorshine', [(.36*math.cos(a), -.38 - .74*math.sqrt(.27 - .13) - .02, 1.2 + .36*math.sin(a)) for a in [math.radians(120 + 110*k/12) for k in range(13)]], [.012 + .045*math.sin(math.pi*k/12) for k in range(13)], mat('sh', '#ffffff', 1.0))
for sx in (-1, 1): rot(disc('ear', .18, .12, RR, (sx*.68, 0, 1.2)), 0, 90)
plate('star_light', star5(.24), .08, mat('s', '#fff6cf', 1.0), (0, 0, 2.08)); export('aw_hart.glb')
G, GD, INK, CR, RR = stand()  # Art Ross: a tower of pucks under a star
for k in range(3): puck((.03*(k % 2), 0, .52 + k*.27), .52 - .05*k, .24)
plate('star', star5(.52), .2, G, (0, 0, 1.86)); export('aw_ross.glb')
G, GD, INK, CR, RR = stand()  # Rocket Richard
turn('body', [(0, .95), (.26, .95), (.36, 1.3), (.34, 1.7), (.2, 2.1), (0, 2.32)], G); turn('nose', [(0, 2.36), (.09, 2.22), (.215, 2.06), (.0, 2.06)][::-1], RR)
for a in (0, 120, 240):
    f = plate('fin', [(.28, 1.4), (.7, .86), (.62, .72), (.24, 1.0)], .09, RR); rot(f, 0, 0, a + 180)
rot(disc('port', .15, .08, INK, (0, -.36, 1.62)), 90); rot(disc('portglass', .1, .05, mat('pg', '#7ad7ff', 1.0), (0, -.43, 1.62)), 90)
turn('flame', [(0, .5), (.12, .56), (.24, .8), (.2, .96), (0, .96)], mat('fl', '#ff8a3d', 1.0)); turn('flamein', [(0, .52), (.25, .5), (.32, .6), (0, .66)], mat('fl2', '#fff6cf', 1.0)); export('aw_rocket.glb')
G, GD, INK, CR, RR = stand()  # Playmaker: crossed sticks and the puck
hstick((-.72, -.06, 2.1), (.46, -.06, .72), (1, 0, .25), G, RR, .065); hstick((.72, .1, 2.1), (-.46, .1, .72), (-1, 0, .25), G, RR, .065)
rot(disc('puck', .33, .16, mat('pk', '#1d2747'), (0, -.18, 1.42)), 90); plate('star_light', star5(.2), .05, mat('s', '#fff6cf', 1.0), (0, -.37, 1.42)); export('aw_play.glb')
G, GD, INK, CR, RR = stand()  # Selke: a shield
sh = lambda k: [(x*k, 1.35 + z*k) for x, z in ((-.72, .72), (0, .86), (.72, .72), (.7, .05), (.5, -.45), (0, -.86), (-.5, -.45), (-.7, .05))]
plate('shield', sh(1), .2, G); plate('shieldin', sh(.8), .1, mat('b', DB), (0, -.12, 0)); hstick((-.36, -.24, 1.8), (.24, -.24, 1.02), (1, 0, .3), CR, INK, .05); rot(disc('puck', .15, .09, mat('pk', '#1d2747'), (-.24, -.22, 1.08)), 90); export('aw_selke.glb')
G, GD, INK, CR, RR = stand()  # Vezina: goalie mask
sphere('mask', .66, G, (0, 0, 1.32), 44, (.92, .9, 1.12)); sphere('face', .5, INK, (0, -.26, 1.3), 36, (.86, .74, .92))
def cage(x, z): return (x, -.26 - .37*math.sqrt(max(.02, 1 - (x/.43)**2 - ((z - 1.3)/.46)**2)) - .035, z)
for x in (-.24, 0, .24): Z = [1.3 + t*.44*math.sqrt(1 - (x/.43)**2) for t in [-.96 + 1.92*k/12 for k in range(13)]]; tube('cage', [cage(x, z) for z in Z], [.03]*13, CR, 8)
for z in (1.12, 1.32, 1.52): Xs = [t*.42*math.sqrt(1 - ((z - 1.3)/.46)**2) for t in [-.96 + 1.92*k/12 for k in range(13)]]; tube('cage', [cage(x, z) for x in Xs], [.03]*13, CR, 8)
plate('maskstripe', [(-.1, 0), (.1, 0), (.07, .34), (-.07, .34)], .1, RR, (0, -.36, 1.8)); turn('neck', [(0, .5), (.46, .5), (.4, .66), (0, .66)], GD); export('aw_vezina.glb')

# ---------------------------------------------------------------- arena truss: repeats every 4 units, the render keeps the middle one
reset(); ST, SD, LM = mat('steel', '#7d8aa8'), mat('steeldark', '#46526f'), mat('lamp', '#1b2440')
for z, y in ((.5, 0), (-.5, 0), (.5, .5), (-.5, .5)): bar('beam', (-7, y, z), (7, y, z), .085, ST if not y else SD)
for k in range(-7, 7): bar('brace', (k, 0, -.5 if k % 2 else .5), (k + 1, 0, .5 if k % 2 else -.5), .05, ST); bar('brace', (k, .5, .5 if k % 2 else -.5), (k + 1, .5, -.5 if k % 2 else .5), .04, SD)
for x in (-6, -4, -2, 0, 2, 4, 6):
    if x % 4: bevelbox('joint', .34, .2, 1.3, SD, (x, -.06, 0), .04); continue
    bar('hang', (x, -.1, -.5), (x, -.1, -.72), .05, SD); turn('lampcan', [(0, 0), (.36, 0), (.24, .4), (0, .4)], LM, (x, -.1, -1.1)); turn('lamp_light', [(0, -.05), (.31, -.03), (.31, .02), (0, .02)], mat('bulb', '#fff2c4', 2.0), (x, -.1, -1.1))
export('rafter.glb')
def banner(nm, col, trim):
    reset(); Wd, Ln = 1.0, 2.7
    def cloth(name, x0, x1, z0, tail, notch, m, off):
        me = bpy.data.meshes.new(name); bm = bmesh.new(); nx, nz = 48, 40; V = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0)*i/nx; low = tail + (notch - tail)*(1 - abs(x)/max(abs(x0), abs(x1))); V.append([])
            for j in range(nz + 1): t = j/nz; z = z0 + (low - z0)*t; V[-1].append(bm.verts.new((x, off + (.05 + .13*t)*math.sin(x*8.6 + .5 + t*.9), z)))
        for i in range(nx):
            for j in range(nz): bm.faces.new((V[i][j], V[i][j+1], V[i+1][j+1], V[i+1][j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        if me.polygons[0].normal.y > 0: me.flip_normals()
        for p in me.polygons: p.use_smooth = True
        return link(name, me, m)
    cloth('trim_light', -Wd, Wd, 0, -Ln*2, -Ln*2 + .72, mat('trim', trim), .03); cloth('cloth_light', -Wd + .09, Wd - .09, 0, -Ln*2 + .2, -Ln*2 + .86, mat('cloth', col), 0)
    bar('pole', (-1.12, -.02, .02), (1.12, -.02, .02), .075, mat('pole', '#c8902a'))
    for sx in (-1, 1): sphere('knob', .12, mat('knob', GOLD), (sx*1.16, -.02, .02), 18)
    export('ban_%s.glb' % nm)
for a in (('red', '#b3262f', CRM), ('navy', '#24477c', CRM), ('cream', '#efe8d2', REDC), ('gold', '#d9a531', CRM)): banner(*a)

# ---------------------------------------------------------------- Hall of Shame evidence
def goal(R, w=1.0, h=1.3):
    A = lambda sx: [(sx*(w - .14 + .14*math.sin(a)), 0, h - .14 + .14*math.cos(a)) for a in [math.pi/2*(1 - k/5) for k in range(6)]]; P = [(-w, 0, 0)] + A(-1) + A(1)[::-1] + [(w, 0, 0)]; return tube('post', P, [.085]*len(P), R, 14)
reset(); RB = mat('ribbon', REDC)  # giveaways: a gift-wrapped puck
disc('puck', 1, .52, mat('pk', '#2a3a6b')); box('wrap', .26, 2.04, .56, RB, (0, 0, .26)); box('wrap', 2.04, .26, .56, RB, (0, 0, .26))
for sx in (-1, 1): tube('bow', [(0, 0, .56), (sx*.3, -.05, .98), (sx*.72, -.1, 1.08), (sx*.78, -.12, .8), (sx*.4, -.06, .62), (0, 0, .56)], [.07, .11, .13, .13, .1, .07], RB, 12); tube('bowtail', [(0, -.05, .56), (sx*.3, -.5, .62), (sx*.45, -.9, .5)], [.07, .09, .08], RB, 10)
sphere('knot', .17, mat('knotg', GOLD), (0, -.04, .62), 18); export('crime_gift.glb')
reset(); goal(mat('p', REDC)); BR = [mat('b1', '#b5482f'), mat('b2', '#9a3a26'), mat('b3', '#cc6040')]; box('mortar', 1.88, .16, 1.2, mat('mo', '#e6dcc2'), (0, .06, .6))  # shots without scoring: bricked-up net
for r in range(5):
    for c in range(-3, 4):
        x = c*.47 + (.235 if r % 2 else 0); lo, hi = max(-.92, x - .215), min(.92, x + .215)
        if hi - lo > .08: bevelbox('brick', hi - lo, .2, .2, BR[(r*2 + c) % 3], ((lo + hi)/2, 0, .12 + r*.24), .02)
puck((-.55, -.75, 0), .26, .13); puck((.5, -.9, 0), .26, .13); puck((.05, -.6, 0), .26, .13); export('crime_wall.glb')
reset(); SV = mat('steel', '#c3cbdb'); SG = mat('steeld', '#8b96ae')  # penalty minutes: stick in handcuffs
hstick((.75, .1, 2.2), (-.45, .1, .15), (-1, 0, .35), mat('w', '#d9a05a'), mat('t', INKC), .1)
for x, z, a in ((-.62, 1.35, 20), (.72, .75, -15)): rot(hoop('cuff', .42, .085, SV, (x, -.12, z)), 78, a, 0); bevelbox('lockbox', .26, .24, .3, SG, (x + (.3 if x < 0 else -.3), -.14, z - .22 if x < 0 else z + .22), .04)
for k in range(3): t = (k + .5)/3; rot(hoop('chain', .1, .035, SG, (-.2 + .5*t, -.2, 1.12 - .16*t), 20, 8), 90 if k % 2 else 10, 60, 0)
export('crime_cuffs.glb')
reset(); GH = mat('ghost', '#f4f8ff'); INK = mat('i', INKC)  # missed passes: a ghost calling for the puck
me_ = turn('ghost', [(0, 2.05), (.3, 1.98), (.55, 1.75), (.66, 1.4), (.68, .9), (.74, .3), (0, .3)][::-1], GH, seg=48)
for k in range(7): a = 2*math.pi*k/7; sphere('hem', .22, GH, (.54*math.cos(a), .54*math.sin(a), .32), 16)
for sx in (-1, 1): sphere('eyedark', .12, INK, (sx*.22, -.6, 1.48), 16, (.8, .5, 1.3)); sphere('arm', .2, GH, (sx*.74, -.3, 1.08), 18, (1.2, 1, .9))
sphere('mouthdark', .11, INK, (0, -.66, 1.14), 14, (1, .5, 1.2)); hstick((.95, -.45, 1.85), (.62, -.5, .2), (1, 0, .1), mat('w', '#d9a05a'), INK, .06); puck((-.75, -.7, .02), .24, .12); export('crime_ghost.glb')
reset(); goal(mat('p', REDC), 1.05, 1.5); WD, WL = mat('wood', '#a5683a'), mat('woodl', '#c98a4a')  # goals against: the door is wide open
for sx in (-1, 1):
    g = bpy.data.objects.new('d', None); bpy.context.collection.objects.link(g); L = [bevelbox('door', .8, .1, 1.24, WD, (-sx*.42, 0, .68), .03)] + [bevelbox('panel', .58, .06, .44, WL, (-sx*.42, -.07, z), .02) for z in (.38, .97)] + [sphere('doorknob', .07, mat('kn', GOLD), (-sx*.74, -.12, .68), 14)]
    for o in L: o.parent = g
    g.location = (sx*1.0, -.05, 0); g.rotation_euler = (0, 0, math.radians(sx*118))
box('dark', 1.9, .05, 1.36, mat('dk', '#b9c6de'), (0, .3, .7)); bevelbox('mat', 1.1, .7, .06, mat('mt', '#8f3040'), (0, -.75, .0), .02)
for x, y, z in ((-.35, .05, .05), (.3, .1, .05), (-.02, 0, .2), (.05, -.75, .06), (-.62, .12, .05), (.62, .14, .05)): puck((x, y, z), .22, .12)
export('crime_door.glb')
reset(); CG = mat('cactus', '#3f9e57'); SD_ = mat('sand', '#e8c987')  # goal drought
turn('dune', [(0, .3), (.5, .26), (1.0, .12), (1.3, 0), (0, 0)][::-1], SD_, seg=48); tube('cactus', [(0, 0, .15), (0, 0, 1.0), (0, 0, 1.75), (0, 0, 2.0), (0, 0, 2.08)], [.26, .29, .27, .17, .03], CG, 18)
for sx, z in ((-1, .85), (1, 1.1)): tube('cactusarm', [(0, 0, z), (sx*.42, 0, z), (sx*.6, 0, z + .14), (sx*.62, 0, z + .5), (sx*.62, 0, z + .62)], [.14, .16, .16, .14, .03], CG, 14)
for k in range(8): z = .5 + k*.18; tube('spine_light', [(-.08 if k % 2 else .1, -.27, z), (-.02 if k % 2 else .16, -.36, z + .07)], [.018, .01], mat('sp', CRM, 1.0), 6)
sphere('bloom', .14, mat('bl', '#ff7ab8'), (0, -.02, 2.12), 16); rot(puck((.78, -.62, .1), .28, .15)[0], 28); export('crime_cactus.glb')
reset(); SN, SK = mat('stone', '#98a2b8'), mat('stoned', '#6d7890')  # worst loss
arc_ = [(.72*math.cos(a), 1.25 + .72*math.sin(a)) for a in [math.pi*k/16 for k in range(17)]]; plate('stone', [(.72, .1)] + arc_ + [(-.72, .1)], .36, SN); bevelbox('plinth', 1.8, .7, .22, SK, (0, 0, .11), .04)
words('RIP', .56, mat('wd', INKC), (0, -.2, 1.36)); bar('crackline_light', (-.4, -.2, .95), (.4, -.2, .95), .02, mat('ck', INKC)); hstick((.95, -.5, 1.55), (.62, -.55, .75), (1, 0, 0), mat('w', '#d9a05a'), mat('t', INKC), .07)[2].hide_set(False)
for o in list(bpy.data.objects):
    if o.name.startswith(('blade', 'bladetape')): bpy.data.objects.remove(o)
hstick((.3, -.75, .1), (-.75, -.75, .1), (0, -.3, .5), mat('w2', '#d9a05a'), mat('t2', INKC), .07); export('crime_rip.glb')
print('ASTRO ALL DONE')
