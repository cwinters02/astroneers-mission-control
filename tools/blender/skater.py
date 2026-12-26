# Astroneers walk-out: one jointed hockey player, skater and goalie kits, plus the whole entrance animated by hand-written poses.
# Clips: "show" (tunnel walk, stride up ice, hockey stop, stick salute, root motion included) and "tap" (teammates in the tunnel).
# Run: ASTRO_OUT=models python3 tools/blender/skater.py   -> models/skater.glb     The page is walkout.js.
import bpy, math, os, numpy as np
from mathutils import Matrix, Vector, Quaternion
OUT = os.environ.get('ASTRO_OUT', '/tmp/set'); FPS = 30
BLUE, NAVY, RED, CREAM, INK, STEEL, SKIN, HAIR, SHADE, DBLUE = '#1d5cb8', '#14213f', '#d3222f', '#f3e7c6', '#151c30', '#c9d3e2', '#eab48c', '#33211a', '#131a30', '#174484'
bpy.ops.wm.read_factory_settings(use_empty=True)
# ------------------------------------------------ skeleton (Z up, he faces -Y, his left is +X), limbs hang straight down
J = {'root': (0, 0, 0), 'hips': (0, 0, 1.0), 'spine': (0, 0, 1.14), 'chest': (0, 0, 1.32), 'head': (0, .01, 1.63), 'stick': (.28, 0, .86)}
PAR = {'root': None, 'hips': 'root', 'spine': 'hips', 'chest': 'spine', 'head': 'chest', 'stick': 'root'}
for s, n in ((1, 'L'), (-1, 'R')):
    J.update({'arm' + n: (.24*s, 0, 1.5), 'fore' + n: (.27*s, 0, 1.21), 'hand' + n: (.28*s, 0, .93), 'thigh' + n: (.115*s, 0, 1.0), 'shin' + n: (.12*s, 0, .57), 'foot' + n: (.12*s, 0, .16)})
    PAR.update({'arm' + n: 'chest', 'fore' + n: 'arm' + n, 'hand' + n: 'fore' + n, 'thigh' + n: 'hips', 'shin' + n: 'thigh' + n, 'foot' + n: 'shin' + n})
LEN = dict(thigh=.43, shin=.41, arm=.29, fore=.28)
arm = bpy.data.objects.new('rig', bpy.data.armatures.new('rig')); bpy.context.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
for b, p in J.items():
    e = arm.data.edit_bones.new(b); e.head = p; e.tail = (p[0], p[1], p[2] + .1); e.roll = 0
    if PAR[b]: e.parent = arm.data.edit_bones[PAR[b]]
bpy.ops.object.mode_set(mode='OBJECT')
REST = {b: arm.data.bones[b].matrix_local.copy() for b in J}
# ------------------------------------------------ mesh pieces
def S(x): x = min(1, max(0, x)); return x*x*(3 - 2*x)
class Kit:
    def __init__(s): s.v, s.f, s.c, s.w, s.uv = [], [], [], [], {}
    def add(s, vs, fs, cols, ws):
        o = len(s.v); s.v += vs; s.f += [tuple(i + o for i in f) for f in fs]; s.c += cols; s.w += ws; return o
def prof(P, z):  # smooth curve through (z, a, b, ...) rows
    P = sorted(P); 
    if z <= P[0][0]: return P[0][1:]
    if z >= P[-1][0]: return P[-1][1:]
    for i in range(len(P) - 1):
        if P[i][0] <= z <= P[i + 1][0]:
            t = (z - P[i][0])/(P[i + 1][0] - P[i][0]); o = []
            for k in range(1, len(P[0])):
                p0, p1, p2, p3 = (P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]); h = p2[0] - p1[0]
                m1 = (p2[k] - p0[k])/(p2[0] - p0[0]); m2 = (p3[k] - p1[k])/(p3[0] - p1[0])
                o.append((2*t**3 - 3*t*t + 1)*p1[k] + (t**3 - 2*t*t + t)*h*m1 + (-2*t**3 + 3*t*t)*p2[k] + (t**3 - t*t)*h*m2)
            return tuple(o)
def loft(K, P, col, w, cuts=(), n=20, seg=26, e=2.4, wob=0):
    """tube standing on Z. P rows: z, cx, cy, rx, ry. col(z, angle) and w(x, y, z). cuts: heights where a colour changes"""
    z0, z1 = min(p[0] for p in P), max(p[0] for p in P); Z = sorted(set([z0 + (z1 - z0)*i/n for i in range(n + 1)] + [c for c in cuts if z0 < c < z1])); Z = [z for i, z in enumerate(Z) if i == 0 or z - Z[i - 1] > .0015 or z in cuts]
    vs, fs, cs, ws = [], [], [], []
    for z in Z:
        cx, cy, rx, ry = prof(P, z)
        for k in range(seg):
            a = 2*math.pi*k/seg; c, q = math.cos(a), math.sin(a); r = 1 + (wob*math.sin(a*3 + z*31)*math.sin(z*23 + a) if wob else 0)
            x, y = cx + rx*r*math.copysign(abs(c)**(2/e), c), cy + ry*r*math.copysign(abs(q)**(2/e), q); vs.append((x, y, z)); ws.append(w(x, y, z))
    for i in range(len(Z) - 1):
        for k in range(seg): fs.append((i*seg + k, i*seg + (k + 1) % seg, (i + 1)*seg + (k + 1) % seg, (i + 1)*seg + k)); cs.append(col((Z[i] + Z[i + 1])/2, 2*math.pi*(k + .5)/seg))
    for i, z in ((0, Z[0]), (len(Z) - 1, Z[-1])):
        cx, cy, _, _ = prof(P, z); j = len(vs); vs.append((cx, cy, z)); ws.append(w(cx, cy, z))
        for k in range(seg): t = (i*seg + (k + 1) % seg, i*seg + k, j); fs.append(t if i == 0 else t[::-1]); cs.append(col(z, 2*math.pi*(k + .5)/seg))
    K.add(vs, fs, cs, ws)
def blob(K, c, r, col, bone, e=(2, 2), rot=None, seg=18, rings=12):
    """rounded box to ball, by exponent"""
    vs, fs = [], []; R = rot or Matrix.Identity(3); pw = lambda v, q: math.copysign(abs(v)**(2/q), v)
    for i in range(rings + 1):
        t = -math.pi/2 + math.pi*i/rings
        for k in range(seg):
            a = 2*math.pi*k/seg; p = Vector((r[0]*pw(math.cos(t), e[1])*pw(math.cos(a), e[0]), r[1]*pw(math.cos(t), e[1])*pw(math.sin(a), e[0]), r[2]*pw(math.sin(t), e[1]))); vs.append(tuple(R @ p + Vector(c)))
    for i in range(rings):
        for k in range(seg): fs.append((i*seg + k, i*seg + (k + 1) % seg, (i + 1)*seg + (k + 1) % seg, (i + 1)*seg + k))
    K.add(vs, fs, [col]*len(fs), [{bone: 1} if isinstance(bone, str) else bone]*len(vs))
def pipe(K, pts, r, col, bone, seg=7):
    pts = [Vector(p) for p in pts]; vs, fs = [], []; q = None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); q = d.to_track_quat('Z', 'Y') if q is None else (q @ Vector((0, 0, 1))).rotation_difference(d) @ q; rr = r[i] if isinstance(r, (list, tuple)) else r
        for k in range(seg): vs.append(tuple(p + q @ Vector((rr*math.cos(2*math.pi*k/seg), rr*math.sin(2*math.pi*k/seg), 0))))
    for i in range(len(pts) - 1):
        for k in range(seg): fs.append((i*seg + k, i*seg + (k + 1) % seg, (i + 1)*seg + (k + 1) % seg, (i + 1)*seg + k))
    fs += [tuple(range(seg))[::-1], tuple(range((len(pts) - 1)*seg, len(pts)*seg))]; K.add(vs, fs, [col]*len(fs), [{bone: 1}]*len(vs))
def band(z, L, d):
    for a, b, c in L:
        if a <= z < b: return c
    return d
def mix(a, b, t): t = S(t); return {a: 1} if t <= 0 else {b: 1} if t >= 1 else {a: 1 - t, b: t}
def torsoW(x, y, z): return mix('hips', 'spine', (z - .96)/.16) if z < 1.13 else mix('spine', 'chest', (z - 1.13)/.18)
TS = 1.0
def torsoP(g): k = 1.13 if g else 1; return [(.785, 0, .012, .292*k, .222*k), (.86, 0, .012, .29*k, .22*k), (1.0, 0, .005, .262*k, .194*k), (1.2, 0, 0, .262*k, .188*k), (1.36, 0, 0, .28*k, .196*k), (1.46, 0, .005, .268*k, .182*k), (1.53, 0, .012, .2*k, .148), (1.585, 0, .014, .115, .108), (1.625, 0, .012, .092, .092)]
TB = [(.815, .845, CREAM), (.845, .915, RED), (.915, .945, CREAM), (1.405, 1.42, CREAM), (1.42, 1.6, RED), (1.6, 1.7, CREAM)]
def body(K, g):
    loft(K, torsoP(g), lambda z, a: band(z, TB, BLUE), torsoW, [b for t in TB for b in t[:2]], n=30, seg=34, e=2.7, wob=.012)
    for s, n in ((1, 'L'), (-1, 'R')):
        A, F, H, T, C, B = 'arm' + n, 'fore' + n, 'hand' + n, 'thigh' + n, 'shin' + n, 'foot' + n; k = 1.12 if g else 1
        SB = [(1.135, 1.16, CREAM), (1.16, 1.225, RED), (1.225, 1.25, CREAM), (1.425, 1.7, RED), (1.41, 1.425, CREAM)]
        loft(K, [(1.578, .19*s, .008, .035, .05), (1.565, .2*s, .006, .08, .085), (1.51, .235*s, .002, .11*k, .118*k), (1.43, .258*s, 0, .113*k, .12*k), (1.33, .27*s, 0, .106*k, .11*k), (1.21, .272*s, 0, .1*k, .104*k), (1.08, .276*s, 0, .092*k, .096*k), (.985, .28*s, 0, .08*k, .084*k), (.955, .28*s, 0, .074*k, .078*k)],
             lambda z, a: band(z, SB, BLUE), lambda x, y, z: mix(A, 'chest', (z - 1.5)/.11) if z > 1.4 else mix(F, A, (z - 1.13)/.16), [b for t in SB for b in t[:2]], n=26, seg=22, e=2.2, wob=.03)
        # pants: hips stay with the pelvis, legs with the thigh
        loft(K, [(1.05, .1*s, .01, .11, .13), (.98, .11*s, .01, .122, .142), (.88, .12*s, .008, .138, .154), (.77, .126*s, .004, .144, .158), (.675, .128*s, -.002, .138, .15), (.652, .128*s, -.002, .126, .138)],
             lambda z, a: CREAM if abs((a - (0 if s > 0 else math.pi) + math.pi) % (2*math.pi) - math.pi) < .17 else (RED if z > .682 else '#a3141f'), lambda x, y, z: mix(T, 'hips', (z - .93)/.12), (.682,), n=14, seg=30, e=2.5, wob=.018)
        KB = [(.31, .338, CREAM), (.338, .378, RED), (.378, .402, CREAM), (.402, .44, RED), (.44, .464, CREAM)]
        loft(K, [(.76, .122*s, .002, .092, .1), (.66, .122*s, -.008, .096, .11), (.585, .12*s, -.02, .094, .112), (.52, .12*s, -.012, .084, .098), (.42, .12*s, .006, .082, .088), (.3, .12*s, .004, .07, .074), (.2, .12*s, .004, .056, .064)],
             lambda z, a: band(z, KB, BLUE), lambda x, y, z: mix(C, T, (z - .52)/.12), [b for t in KB for b in t[:2]], n=20, seg=22, e=2.2, wob=.02)
        # skate
        loft(K, [(.315, .12*s, .012, .054, .066), (.25, .12*s, .01, .058, .076), (.18, .12*s, .004, .057, .088), (.12, .12*s, -.012, .054, .108), (.085, .12*s, -.02, .046, .112)], lambda z, a: CREAM if z > .3 else INK, lambda x, y, z: mix(B, C, (z - .23)/.09), (.3,), n=10, seg=18, e=2.5)
        blob(K, (.12*s, -.085, .122), (.05, .1, .046), INK, B, (2.6, 2.4)); blob(K, (.12*s, -.155, .115), (.044, .045, .036), '#2a3555', B, (2.4, 2.4))
        blob(K, (.12*s, -.058, .225), (.03, .02, .06), CREAM, B, (3, 3), Matrix.Rotation(.45, 3, 'X'))
        for i in range(4): blob(K, (.12*s, -.068 - i*.022, .205 - i*.02), (.034, .007, .006), CREAM, B, (3, 3), None, 10, 6)
        blob(K, (.12*s, -.12, .062), (.016, .042, .03), CREAM, B, (4, 4), None, 12, 8); blob(K, (.12*s, .04, .062), (.016, .042, .03), CREAM, B, (4, 4), None, 12, 8); blob(K, (.12*s, -.045, .046), (.014, .135, .011), CREAM, B, (6, 4), None, 14, 6)
        blob(K, (.12*s, -.045, .019), (.005, .15, .019), STEEL, B, (5, 5), None, 16, 6)
    blob(K, (0, .01, .97), (.215, .155, .16), RED, 'hips', (2.6, 2.4))
def glove(K, s, n):
    H = 'hand' + n; x = .28*s
    loft(K, [(.985, x, 0, .07, .076), (.94, x, 0, .072, .078), (.9, x, -.004, .06, .066)], lambda z, a: RED if z > .925 else BLUE, lambda *_: {H: 1}, (.925,), n=5, seg=16, e=3)
    blob(K, (x, -.006, .862), (.052, .062, .062), BLUE, H, (3.4, 3))
    for i in range(4):
        y = -.052 + i*.031; blob(K, (x - .006*s, y, .812), (.046, .0155, .034), BLUE, H, (3, 3), None, 10, 8); blob(K, (x + .03*s, y, .87), (.028, .0145, .036), DBLUE, H, (3, 3), None, 10, 8)
    blob(K, (x - .04*s, -.062, .85), (.019, .021, .046), BLUE, H, (2.6, 2.6), Matrix.Rotation(.5, 3, 'X'), 12, 8)
def cage(K, col, rx, ry, z0, z1, cy, r=.0052, nv=5, nh=4):
    P = lambda a, z: (rx*math.sin(a), cy - ry*math.cos(a)*(1 - .55*((z - (z0 + z1)/2)/(z1 - z0))**2), z); L = 1.18
    for i in range(nh): z = z0 + (z1 - z0)*i/(nh - 1); lim = L*(.78 if i == 0 else 1); pipe(K, [P(-lim + 2*lim*k/12, z) for k in range(13)], r*(1.3 if i in (0, nh - 1) else 1), col, 'head')
    for i in range(nv): a = -.72 + 1.44*i/(nv - 1); pipe(K, [P(a*(.72 + .28*min(1, k/3)), z0 + (z1 - z0)*k/8) for k in range(9)], r, col, 'head')
def headgear(K, g, KC, KS):
    HH = lambda *_: {'head': 1}
    if not g:
        loft(K, [(1.742, 0, .03, .1, .095), (1.775, 0, .018, .117, .125), (1.83, 0, .008, .121, .14), (1.89, 0, .006, .114, .134), (1.935, 0, .008, .09, .107), (1.962, 0, .01, .045, .056), (1.967, 0, .01, .012, .016)], lambda z, a: BLUE, HH, n=16, seg=28, e=2.3)
        for x in (-.052, 0, .052): blob(K, (x, .012, 1.94 - abs(x)*.35), (.013, .1, .018), DBLUE, 'head', (3, 3), None, 14, 8)
        for s in (-1, 1):
            blob(K, (.113*s, .012, 1.765), (.017, .043, .052), BLUE, 'head', (3, 3)); blob(K, (.126*s, .012, 1.765), (.006, .018, .022), INK, 'head', (2, 2), None, 12, 8)
            for i in range(3): blob(K, (.108*s, -.05 + i*.05, 1.872), (.012, .016, .007), INK, 'head', (3, 3), None, 10, 6)
            pipe(K, [(.112*s, -.01, 1.735), (.085*s, -.06, 1.665), (0, -.078, 1.648)], .006, CREAM, 'head')
        blob(K, (0, -.127, 1.835), (.098, .02, .016), DBLUE, 'head', (3, 3)); cage(KC, RED, .12, .142, 1.66, 1.815, -.012, .0042, 4, 4)
    else:
        MC = lambda z, a: RED if abs(math.sin(a)) < .45 and 1.69 < z < 1.79 else CREAM
        loft(K, [(1.625, 0, -.045, .045, .06), (1.655, 0, -.035, .078, .1), (1.71, 0, -.012, .11, .128), (1.79, 0, 0, .124, .143), (1.87, 0, .004, .12, .14), (1.93, 0, .008, .095, .112), (1.965, 0, .01, .048, .058), (1.971, 0, .01, .012, .016)], MC, HH, (1.69, 1.79), n=20, seg=32, e=2.3)
        blob(K, (0, -.105, 1.765), (.074, .05, .052), SHADE, 'head', (2.6, 2.6)); cage(KC, STEEL, .092, .068, 1.715, 1.82, -.092, .0045, 5, 4)
        blob(K, (0, -.118, 1.672), (.03, .014, .01), RED, 'head', (3, 3), None, 12, 6); [blob(K, (x, .012, 1.945), (.011, .085, .02), BLUE, 'head', (3, 3), None, 12, 8) for x in (-.04, .04)]
    if not g:
        for i in range(4):
            for s in (-1, 1): z = 1.66 + .155*i/3; pipe(KS, [(.124*math.sin(a)*s, -.012 - .142*math.cos(a), z) for a in (.95, 1.1, 1.25, 1.4)], .0042, RED, 'head')
    blob(K, (0, .015, 1.63), (.07, .072, .06), INK, {'head': .5, 'chest': .5}, (2, 2))
def face(K, real):
    c = SKIN if real else SHADE; blob(K, (0, -.012, 1.755), (.083, .098, .118), c, 'head', (2.2, 2.1), None, 22, 16)
    if not real: return
    loft(K, [(1.7, 0, .012, .066, .07), (1.63, 0, .012, .072, .076), (1.59, 0, .012, .078, .08)], lambda z, a: SKIN, lambda *_: {'head': .5, 'chest': .5}, n=3, seg=18)
    blob(K, (0, -.114, 1.752), (.014, .02, .026), '#c98f69', 'head', (2, 2), None, 12, 8)
    for s in (-1, 1):
        blob(K, (.033*s, -.1, 1.778), (.019, .012, .0095), '#fbf6ea', 'head', (2, 2), None, 12, 8); blob(K, (.032*s, -.109, 1.777), (.0085, .006, .009), INK, 'head', (2, 2), None, 10, 8)
        blob(K, (.034*s, -.106, 1.797), (.025, .011, .0065), HAIR, 'head', (3, 2.4), Matrix.Rotation(-.22*s, 3, 'Y'), 12, 8); blob(K, (.082*s, .004, 1.735), (.012, .04, .05), HAIR, 'head', (2, 2), None, 12, 8)
    blob(K, (0, .038, 1.735), (.09, .085, .085), HAIR, 'head', (2.3, 2.2)); blob(K, (0, -.05, 1.688), (.078, .072, .058), HAIR, 'head', (2.2, 2.2)); blob(K, (0, -.078, 1.65), (.05, .045, .046), HAIR, 'head', (2, 2)); blob(K, (0, -.112, 1.722), (.044, .014, .011), HAIR, 'head', (2.4, 2)); blob(K, (0, -.12, 1.7), (.024, .008, .0055), '#8f4a3c', 'head', (2, 2), None, 12, 6)
def sticks(K, g):
    x, y = .28, 0
    if not g:
        blob(K, (x, y, 1.0), (.015, .02, .03), CREAM, 'stick', (3, 3), None, 10, 6)
        loft(K, [(1.0, x, y, .0125, .017), (-.42, x, y, .0125, .017)], lambda z, a: CREAM if z > .7 else (CREAM if -.02 < z < .02 or .05 < z < .07 else RED), lambda *_: {'stick': 1}, (.7, .07, .05, .02, -.02), n=8, seg=10, e=4)
        pipe(K, [(x, y, -.4), (x, y - .035, -.47)], [.016, .017], RED, 'stick', 8); R = Matrix.Rotation(.12, 3, 'X')
        LR = Matrix.Rotation(.82, 3, 'X'); hl = Vector((x, y - .02, -.455)); bp = lambda d, h=0: hl + LR @ Vector((.004, -d, h - .012)); blob(K, bp(.13), (.0085, .155, .036), CREAM, 'stick', (6, 4), LR, 18, 8)
        for i in range(6): blob(K, bp(.035 + i*.042), (.0105, .003, .034), INK, 'stick', (6, 6), LR, 8, 6)
    else:
        blob(K, (x, y, 1.02), (.018, .022, .028), CREAM, 'stick', (3, 3), None, 10, 6); loft(K, [(1.0, x, y, .013, .018), (.72, x, y, .013, .018)], lambda z, a: CREAM, lambda *_: {'stick': 1}, n=3, seg=10, e=4)
        loft(K, [(.76, x, y, .013, .03), (.7, x, y, .015, .055), (.12, x, y, .015, .055), (.04, x, y - .015, .015, .06)], lambda z, a: CREAM if .4 < z < .44 else BLUE, lambda *_: {'stick': 1}, (.44, .4), n=8, seg=12, e=5)
        LR = Matrix.Rotation(.5, 3, 'X'); bp = lambda d: Vector((x, y - .01, .04)) + LR @ Vector((0, -d, -.01)); blob(K, bp(.16), (.013, .205, .055), CREAM, 'stick', (6, 4), LR, 18, 8); [blob(K, bp(.08 + i*.05), (.015, .003, .05), INK, 'stick', (6, 6), LR, 8, 6) for i in range(5)]
def goaliekit(K):
    for s, n in ((1, 'L'), (-1, 'R')):
        C, B = 'shin' + n, 'foot' + n; x = .13*s
        PB = [(.05, .16, BLUE), (.16, .18, CREAM), (.18, .36, BLUE), (.36, .41, CREAM), (.41, .5, RED), (.5, .55, CREAM), (.55, .86, BLUE)]
        def pc(z, a, s=s):
            o = math.cos(a)*s; return RED if o > .8 else CREAM if o < -.86 else CREAM if z > .835 or z < .075 else band(z, PB, BLUE)
        loft(K, [(.04, x, -.13, .115, .06), (.07, x, -.135, .15, .078), (.16, x, -.12, .158, .078), (.4, x, -.105, .155, .074), (.62, x, -.115, .16, .078), (.8, x, -.12, .155, .07), (.855, x, -.12, .13, .05)], pc, lambda *_: {C: 1}, [b for t in PB for b in t[:2]] + [.835, .075], n=16, seg=40, e=5)
        for i in (-1, 0, 1): [blob(K, (x + i*.055, -.19, z), (.004, .012, h), INK, C, (4, 4), None, 8, 6) for z, h in ((.7, .12), (.27, .08))]
    # blocker with the stick on his left, trapper on his right
    x = .28; blob(K, (x + .045, -.02, .93), (.026, .105, .19), CREAM, 'handL', (6, 6)); blob(K, (x + .058, -.02, .93), (.02, .083, .165), BLUE, 'handL', (6, 6)); blob(K, (x + .066, -.02, .9), (.018, .085, .032), RED, 'handL', (6, 6)); blob(K, (x, 0, .87), (.05, .06, .07), CREAM, 'handL', (3, 3))
    x = -.28; blob(K, (x, -.05, .83), (.06, .125, .135), CREAM, 'handR', (2.4, 2.4)); blob(K, (x + .03, -.06, .82), (.05, .095, .105), INK, 'handR', (2.2, 2.2)); blob(K, (x, .005, .96), (.082, .09, .07), CREAM, 'handR', (3.4, 3.4)); blob(K, (x, .005, .985), (.086, .094, .02), RED, 'handR', (3.4, 3.4))
    for i in range(5): pipe(K, [(x + .078, -.14 + i*.04, .74), (x + .086, -.13 + i*.034, .82), (x + .076, -.12 + i*.03, .9)], .0035, CREAM, 'handR', 5)
MATS = {}
def material(h):
    if h not in MATS: m = bpy.data.materials.new(h); m.use_nodes = True; r = [int(h[i:i + 2], 16)/255 for i in (1, 3, 5)]; r = [c/12.92 if c <= .04045 else ((c + .055)/1.055)**2.4 for c in r]; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*r, 1); MATS[h] = m
    return MATS[h]
def bake(K, name, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata(K.v, [], K.f); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); L = sorted(set(K.c)); [me.materials.append(material(h)) for h in L]
    me.polygons.foreach_set('material_index', [L.index(c) for c in K.c]); me.polygons.foreach_set('use_smooth', [True]*len(K.f))
    G = {}
    for i, w in enumerate(K.w):
        t = sum(w.values())
        for b, x in w.items(): G.setdefault(b, o.vertex_groups.new(name=b) if b not in G else G[b]).add([i], x/t, 'REPLACE')
    if uv:
        u = me.uv_layers.new(name='UV'); [setattr(u.data[l.index], 'uv', uv[l.vertex_index]) for l in me.loops]
    m = o.modifiers.new('a', 'ARMATURE'); m.object = arm; o.parent = arm; return o
def decal(name, g, back, x0, x1, z0, z1, off=.004, nx=16, nz=12):
    """curved patch hugging the jersey, for the name and number, the crest or a letter"""
    K = Kit(); uv = []; P = torsoP(g); e = 2.7
    for i in range(nz + 1):
        z = z0 + (z1 - z0)*i/nz; cx, cy, rx, ry = prof(P, z)
        for k in range(nx + 1):
            x = x0 + (x1 - x0)*k/nx; y = ry*max(0, 1 - abs(x/rx)**e)**(1/e)*1.012 + off; K.v.append((x, cy + (y if back else -y), z)); K.w.append(torsoW(x, 0, z)); uv.append(((1 - k/nx) if back else k/nx, i/nz))
    for i in range(nz):
        for k in range(nx): f = (i*(nx + 1) + k, i*(nx + 1) + k + 1, (i + 1)*(nx + 1) + k + 1, (i + 1)*(nx + 1) + k); K.f.append(f[::-1] if back else f); K.c.append('#ffffff')
    return bake(K, name, uv)
def pant(name):  # letter on the front of his left leg
    K = Kit(); uv = []
    for i in range(7):
        z = .7 + .12*i/6
        for j in range(7): x = .085 + .1*j/6; K.v.append((x, .004 - .157*max(0, 1 - abs((x - .125)/.143)**2.5)**.4 - .005, z)); K.w.append({'thighL': 1}); uv.append((j/6, i/6))
    for i in range(6):
        for j in range(6): K.f.append((i*7 + j, i*7 + j + 1, (i + 1)*7 + j + 1, (i + 1)*7 + j)); K.c.append('#ffffff')
    return bake(K, name, uv)
def mug(name):  # shell in front of the helmet, cage and beard that carries his own card art
    K = Kit(); uv = []; P = [(1.57, .05, .085), (1.6, .062, .108), (1.635, .09, .132), (1.665, .12, .154), (1.71, .13, .166), (1.78, .131, .163), (1.815, .13, .157), (1.86, .124, .148), (1.91, .108, .124), (1.95, .075, .078), (1.98, .04, .03)]
    for i in range(29):
        z = 1.575 + .4*i/28; rx, d = prof(P, z)
        for j in range(25): x = -.135 + .27*j/24; K.v.append((x, .0 - d*math.sqrt(max(0, 1 - (x/(rx*1.05))**2)), z)); K.w.append({'head': 1}); uv.append((j/24, i/28))
    for i in range(28):
        for j in range(24): K.f.append((i*25 + j, i*25 + j + 1, (i + 1)*25 + j + 1, (i + 1)*25 + j)); K.c.append('#ffffff')
    return bake(K, name, uv)
def sleeve(name, s, g):
    K = Kit(); uv = []; k = 1.12 if g else 1
    for i in range(7):
        z = 1.285 + .12*i/6
        for j in range(9):
            a = -.62 + 1.24*j/8; K.v.append((.27*s + s*(.114*k)*math.cos(a), -(.118*k)*math.sin(a)*s, z)); K.w.append({'arm' + ('L' if s > 0 else 'R'): 1}); uv.append((j/8 if s > 0 else 1 - j/8, i/6))
    for i in range(6):
        for j in range(8): f = (i*9 + j, i*9 + j + 1, (i + 1)*9 + j + 1, (i + 1)*9 + j); K.f.append(f[::-1]); K.c.append('#ffffff')
    return bake(K, name, uv)
for g, t in ((0, 's'), (1, 'g')):
    K, KC, KS = Kit(), Kit(), Kit(); body(K, g); headgear(K, g, KC, KS); (None if g else bake(KS, 'wire_' + t)); sticks(K, g); bake(KC, 'cage_' + t)
    if g: goaliekit(K)
    else: glove(K, 1, 'L'); glove(K, -1, 'R')
    bake(K, 'body_' + t); decal('back_' + t, g, 1, -.24, .24, .955, 1.415, .004, 24, 18); decal('crest_' + t, g, 0, -.24, .24, .955, 1.415, .004, 24, 18); decal('neck_' + t, g, 0, -.13, .13, 1.41, 1.605, .005, 16, 14); pant('pant_' + t); mug('mug_' + t); sleeve('numL_' + t, 1, g); sleeve('numR_' + t, -1, g)
for r, n in ((1, 'face_real'), (0, 'face_dark')): K = Kit(); face(K, r); bake(K, n)
# ------------------------------------------------ posing
V3 = lambda x, f, z: Vector((x, -f, z))  # his left, forward, up
def frame(d, front):  # turns a part that hangs down and faces forward so it points along d with its front toward `front`
    Z = -d.normalized(); Y = -(front - front.dot(Z)*Z); Y.normalize(); X = Y.cross(Z); return Matrix((X, Y, Z)).transposed()
def ik(a, c, l1, l2, pole):
    d = c - a; D = max(.05, min(d.length, (l1 + l2)*.999)); u = d.normalized(); x = (l1*l1 - l2*l2 + D*D)/(2*D); h = math.sqrt(max(0, l1*l1 - x*x)); p = (pole - pole.dot(u)*u).normalized(); m = a + u*x + p*h; return m, a + u*D
RX = lambda a: Matrix.Rotation(a, 3, 'X'); RY = lambda a: Matrix.Rotation(a, 3, 'Y'); RZ = lambda a: Matrix.Rotation(a, 3, 'Z')
def solve(p):
    """p: local pose numbers -> {bone: 4x4 in armature space}. pitch leans forward, roll leans to his left, yaw turns to his left"""
    M = {}; put = lambda b, pos, R: M.__setitem__(b, Matrix.Translation(pos) @ R.to_4x4() @ Matrix.Translation(-Vector(J[b])) @ REST[b])
    H = V3(p['hx'], p['hf'], p['hz']); Rh = RZ(p['hyaw']) @ RX(p['hpitch']) @ RY(p['hroll']); at = lambda b, o, par, R: o + R @ (Vector(J[b]) - Vector(J[par]))
    put('root', Vector((0, 0, 0)), Matrix.Identity(3)); put('hips', H, Rh)
    k = .5; Rs = RZ(p['hyaw']*(1 - k) + p['tyaw']*k) @ RX(p['hpitch']*(1 - k) + p['tpitch']*k) @ RY((p['hroll'] + p['troll'])*k); sp = at('spine', H, 'hips', Rh); put('spine', sp, Rs)
    Rc = RZ(p['tyaw']) @ RX(p['tpitch']) @ RY(p['troll']); ch = at('chest', sp, 'spine', Rs); put('chest', ch, Rc); Rn = RZ(p['nyaw']) @ RX(p['npitch']) @ RY(p['nroll']); put('head', at('head', ch, 'chest', Rc), Rn)
    for s, n in ((1, 'L'), (-1, 'R')):
        F = p['f' + n]; hip = at('thigh' + n, H, 'hips', Rh); Rf = RZ(F[3]) @ RY(F[5]) @ RX(F[4]); foot = V3(*F[:3]); ank = foot + Rf @ Vector((0, 0, .16)); fw = RZ(F[3]*.45 + p['hyaw']*.4) @ V3(p['kn']*s, 1, 0)
        kn, an = ik(hip, ank, LEN['thigh'], LEN['shin'], fw); put('thigh' + n, hip, frame(kn - hip, fw)); put('shin' + n, kn, frame(an - kn, fw)); put('foot' + n, an, Rf)
        sh = at('arm' + n, ch, 'chest', Rc); h = V3(*p['h' + n][:3]) if n == 'L' else V3(*p['hR'][:3]).lerp(top + dn*p['gr'] + Vector((0, 0, .04)), p['two']); w = p['h' + n][3]; pole = Rc @ V3(.5*s*w, -.75, -.8); el, wr = ik(sh, h, LEN['arm'], LEN['fore'], pole)
        put('arm' + n, sh, frame(el - sh, -pole)); Rfo = frame(wr - el, -pole); put('fore' + n, el, Rfo); 
        if n == 'L':
            d = V3(*p['sd']).normalized(); top = wr + (wr - el).normalized()*.07; fl = Vector((d.x, d.y, 0)); LS = 1.33 if not GOALIE else .92
            if p['ice'] > .01 and fl.length > .01:  # lean it so the blade just touches
                c = min(.985, max(.1, (top.z - .012)/LS)); g = fl.normalized()*math.sqrt(1 - c*c) + Vector((0, 0, -c)); d = d.lerp(g, p['ice']).normalized()
            dn = d; st = (top, frame(d, V3(*p['sf'])))
        put('hand' + n, wr, Rfo)
    put('stick', *st); return M
GOALIE = False
def lerp(a, b, t):
    if isinstance(a, (tuple, list)): return tuple(x + (y - x)*t for x, y in zip(a, b))
    return a + (b - a)*t
def blend(A, B, t): return {k: lerp(A[k], B[k], t) for k in A}
D0 = dict(hx=0, hf=0, hz=.98, hyaw=0, hpitch=0, hroll=0, tyaw=0, tpitch=.06, troll=0, nyaw=0, npitch=.0, nroll=0, two=0, gr=.5, ice=0, kn=.1)
def stand(t):  # tall, two hands on the stick, breathing
    b = math.sin(t*2.2); return dict(D0, hz=.965 + b*.003, hf=-.02, tpitch=.1 + b*.012, npitch=-.02, nyaw=.0, fL=(.17, .02, 0, .22, 0, 0), fR=(-.17, -.02, 0, -.22, 0, 0), hL=(.17, .25, 1.04 + b*.006, 1), hR=(-.16, .3, .86, 1), sd=(-.5, .62, -1), sf=(-.5, .62, .2), two=1, gr=.44, ice=1)
def walk(ph):  # heavy walk on the rubber mat; one cycle = two steps
    a = 2*math.pi*ph; p = dict(D0, hz=.972 - .014*math.cos(2*a), hx=.022*math.sin(a), hroll=.05*math.sin(a), hyaw=.07*math.cos(a), tyaw=-.09*math.cos(a), troll=-.04*math.sin(a), tpitch=.1, npitch=.02 + .02*math.cos(2*a))
    def foot(s, u):
        u %= 1
        if u < .6: v = u/.6; return (.1*s, .25 - .5*v, 0, .1*s, 0 if v < .8 else .5*(v - .8)*2, 0)
        v = (u - .6)/.4; return (.1*s, -.25 + .5*S(v), .1*math.sin(math.pi*v), .1*s, .4*(1 - v)*math.cos(v*2) - .12*math.sin(math.pi*v), 0)
    p['fL'], p['fR'] = foot(1, ph), foot(-1, ph + .5); w = math.cos(a)
    p.update(hL=(.27, .1 - .1*w, .93, .8), hR=(-.33, .02 + .19*w, .9, .7), sd=(-.12, .8, -.9), sf=(-.12, 1, .2), ice=1); return p
def stride(ph, pw):  # forward stride, pw = how hard he pushes. Left foot pushes during the first half
    p = dict(D0); a = 2*math.pi*ph
    def foot(s, u):
        u %= 1
        if u < .52: v = u/.52; e = S(v)**1.25; return (s*(.03 + .45*e*pw), .17 - .66*e*pw, 0, s*(.12 + .62*e*pw), .1*e*e, -s*.16*e)
        v = (u - .52)/.48; e = S(v); return (s*((.03 + .45*pw)*(1 - e) + .03*e - .04*math.sin(math.pi*v)), (.17 - .66*pw)*(1 - e) + .17*e, .17*pw*math.sin(math.pi*min(1, v*1.08)), s*((.12 + .62*pw)*(1 - e) + .12*e), .55*pw*(1 - v)**1.4*math.sin(math.pi*min(1, v + .35)), 0)
    p['fL'], p['fR'] = foot(1, ph), foot(-1, ph + .5); q = math.sin(a)  # q>0 while the left pushes: weight goes over the right
    p.update(kn=.02, ice=1, hz=.79 + .17*(1 - pw) + .022*math.cos(2*a), hx=-.085*q*pw, hf=-.05*pw, hyaw=-.16*q*pw, hroll=-.07*q*pw, hpitch=.34*pw, tpitch=.12 + .66*pw, tyaw=.2*q*pw, troll=-.1*q*pw, npitch=.02 + .06*pw, nyaw=.03*q, nroll=-.02*q)
    # arms swing side to side, across the body; stick stays in the left hand, blade ahead of him
    p['hR'] = (-.3 + .16*q*pw, .12 + .24*pw + .3*q*pw, .93 + .07*pw + .05*q*pw, 1); p['hL'] = (.33 + .1*q*pw, .24 + .24*pw - .2*q*pw, .94 + .04*pw - .04*q, 1); p.update(sd=(-.12 - .2*q*pw, .95, -.8), sf=(-.12 - .2*q*pw, 1, .2)); return p
def glide(): p = stride(0, .55); p.update(fL=(.15, .1, 0, .1, 0, 0), fR=(-.15, -.05, 0, -.1, 0, 0), hz=.86, hx=0, hroll=0, troll=0, tyaw=0, hyaw=0, tpitch=.42, hR=(-.32, .3, .98, 1), hL=(.33, .32, .95, 1), sd=(-.2, .95, -.8), sf=(-.2, 1, .2)); return p
def stop():  # sideways to where he was going (that way is his right), sat back, both edges digging
    return dict(D0, hz=.7, hx=.2, hf=-.12, hroll=.3, hpitch=.34, hyaw=-.12, tyaw=-.5, tpitch=.5, troll=.1, nyaw=-1.0, npitch=.1, nroll=0, fL=(.02, -.1, 0, .05, 0, .42), fR=(-.36, .1, 0, -.02, 0, .42), hL=(.3, .38, .82, 1), hR=(-.3, .42, .8, 1), sd=(-.75, .75, -.8), sf=(-.75, .75, .2), two=1, gr=.5, ice=1, kn=.0)
def lift(t): p = stand(t); p.update(hL=(.42, .42, 1.3, .8), hR=(-.33, .1, .92, .9), sd=(.42, 1, .25), sf=(0, .3, 1), two=0, ice=0, tpitch=.02, npitch=-.08); return p
def salute(t):
    b = math.sin(t*5); p = stand(t); p.update(hL=(.36, .1, 1.93, .5), hR=(-.33, .1, .92, .9), two=0, ice=0, sd=(.1 + .06*b, .16, 1), sf=(-.3, 1, 0), tpitch=-.06, npitch=-.16, troll=-.05, nyaw=.12, hz=.97); return p
DUR = 11.0; T_ICE, T_STOP = 2.45, 6.55
def speed(t):  # metres a second up the ice
    if t < T_ICE - .25: return 1.25
    if t < T_STOP: return 1.25 + 5.6*S((t - T_ICE + .25)/2.0)
    return 6.85*max(0, 1 - (t - T_STOP)/.62)**1.3
def path():
    y, ph, out = 2.75, .1, []; dt = 1/(FPS*8); t = 0
    for f in range(int(DUR*FPS) + 1):
        while t < f/FPS - 1e-9:
            v = speed(t); y -= v*dt; ph += dt*(1/1.12 if t < T_ICE - .1 else (1.22 if t < T_ICE + 1.3 else 1.0)); t += dt
        out.append((y, ph))
    return out
def side(y):  # a gentle S so he isn't on rails
    d = max(0, -y); return .95*math.sin(d*.27)*S(d/3)*(1 - S((d - 17)/5))
PATH = path()
def show(f):
    t = f/FPS; y, ph = PATH[f]; ph2 = (ph - PATH[int((T_ICE)*FPS)][1]) + .02
    p = walk(ph)
    if t > T_ICE - .22: p = blend(p, stride(ph2, .55 + .45*S((t - T_ICE)/.8)), S((t - T_ICE + .22)/.36))
    if t > T_STOP - .5: p = blend(p, glide(), S((t - T_STOP + .5)/.34))
    turn = 0
    if t > T_STOP - .12: k = S((t - T_STOP + .12)/.3); p = blend(p, stop(), k); turn = 1.42*k
    if t > T_STOP + .95: k = S((t - T_STOP - .95)/.75); p = blend(p, stand(t), k); turn = 1.42*(1 - k)
    q = t - T_STOP
    if q > 1.75: p = blend(p, lift(t), S((q - 1.75)/.34))
    if q > 2.02: p = blend(p, salute(t), S((q - 2.02)/.36))
    if q > 3.4: p = blend(p, lift(t), S((q - 3.4)/.36))
    if q > 3.7: p = blend(p, stand(t), S((q - 3.7)/.42))
    d = .02; hd = math.atan2(side(y - d) - side(y), d) if t < T_STOP else 0
    return p, (side(y), y), -(-hd) + turn, hd
def tap(f, n): a = 2*math.pi*f/n; p = stand(a*.9); k = max(0, math.sin(a*2)); p.update(hL=(.2, .28, 1.0 + .07*k, 1), ice=1 - .5*k, hz=.95 + .008*math.sin(a*2), tpitch=.16, nyaw=.45, npitch=.05, tyaw=.1); return p
def record(name, frames, fn):
    a = bpy.data.actions.new(name); arm.animation_data_create(); arm.animation_data.action = a; last = {}
    for b in arm.pose.bones: b.rotation_mode = 'QUATERNION'
    for f in range(frames + 1):
        r = fn(f); p, pos, yaw = (r[0], r[1], r[2]) if isinstance(r, tuple) else (r, (0, 0), 0); M = solve(p); W = Matrix.Translation((pos[0], pos[1], 0)) @ Matrix.Rotation(yaw, 4, 'Z')
        M = {b: W @ m for b, m in M.items()}
        for b in J:
            pb = arm.pose.bones[b]; q = PAR[b]; L = (REST[b].inverted() @ M[b]) if not q else ((M[q] @ (REST[q].inverted() @ REST[b])).inverted() @ M[b]); lo, ro, _ = L.decompose()
            if b in last and last[b].dot(ro) < 0: ro = -ro
            last[b] = ro.copy(); pb.rotation_quaternion = ro; pb.location = lo; pb.keyframe_insert('rotation_quaternion', frame=f)
            if b in ('root', 'hips', 'stick', 'spine', 'chest', 'head') or b[:4] in ('foot', 'hand', 'fore', 'shin') or b[:3] == 'arm' or b[:5] == 'thigh':
                if b in ('root', 'hips', 'stick'): pb.keyframe_insert('location', frame=f)
    tr = arm.animation_data.nla_tracks.new(); tr.name = name; tr.strips.new(name, 0, a); arm.animation_data.action = None
bpy.context.scene.render.fps = FPS
record('show', int(DUR*FPS), show); record('tap', 48, lambda f: tap(f, 48))
[setattr(b, 'location', (0, 0, 0)) or setattr(b, 'rotation_quaternion', (1, 0, 0, 0)) for b in arm.pose.bones]
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'skater.glb'), export_format='GLB', export_animation_mode='NLA_TRACKS', export_skins=True, export_yup=True, export_force_sampling=True, export_optimize_animation_size=True, export_def_bones=False, export_texcoords=True, export_normals=True)
print('SKATER OK', sum(len(o.data.vertices) for o in bpy.data.objects if o.type == 'MESH'), os.path.getsize(os.path.join(OUT, 'skater.glb'))//1024, 'KB', 'stop at', [round(v, 2) for v in (side(PATH[-1][0]), PATH[-1][0])], 'ice at', round(PATH[int(T_ICE*FPS)][0], 2))
