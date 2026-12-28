# Astroneers walk-out, realistic build: one jointed hockey player (skater and goalie kits), a jersey that is real simulated cloth,
# a head built on the MakeHuman base mesh (CC0), and the whole entrance animated by hand-written poses.
# Clips: "show" (tunnel walk, stride up ice, hockey stop, stick salute, root motion included) and "tap" (teammates in the tunnel).
# Run: ASTRO_OUT=models MH=/path/to/makehuman python3 tools/blender/skater.py  -> models/skater.glb + models/jersey.bin.  The page is walkout.js.
# MH needs base.obj, caucasian-male-young.target and universal-male-young-maxmuscle-averageweight.target from the makehuman repo (makehuman/data).
import bpy, math, os, sys, json, numpy as np
from mathutils import Matrix, Vector, Quaternion
OUT = os.environ.get('ASTRO_OUT', '/tmp/set'); MH = os.environ.get('MH', '/tmp/mh'); FPS = 30
bpy.ops.wm.read_factory_settings(use_empty=True)
# ------------------------------------------------ skeleton (Z up, he faces -Y, his left is +X). Legs hang straight, arms rest in an A so sleeves never touch the body
TH = math.radians(50); SX, SZ, UA, FA = .25, 1.475, .31, .272
AR = {'L': Matrix.Rotation(-TH, 3, 'Y'), 'R': Matrix.Rotation(TH, 3, 'Y')}
def ap(n, v): s = 1 if n == 'L' else -1; o = Vector((SX*s, 0, SZ)); return o + AR[n] @ (Vector(v) - o)  # hanging-arm space -> rest pose
GRIP = (-.028, 0, -.088); BETA = math.radians(28)  # where the shaft sits in his fist, from the wrist (x toward the outside), and how far it runs across the palm
J = {'root': (0, 0, 0), 'hips': (0, 0, 1.0), 'spine': (0, 0, 1.14), 'chest': (0, 0, 1.32), 'head': (0, .01, 1.565), 'stick': (.9, 0, 1.33)}
PAR = {'root': None, 'hips': 'root', 'spine': 'hips', 'chest': 'spine', 'head': 'chest', 'stick': 'root'}
for s, n in ((1, 'L'), (-1, 'R')):
    J.update({'arm' + n: (SX*s, 0, SZ), 'fore' + n: tuple(ap(n, (SX*s, 0, SZ - UA))), 'hand' + n: tuple(ap(n, (SX*s, 0, SZ - UA - FA))), 'thigh' + n: (.115*s, 0, 1.0), 'shin' + n: (.12*s, 0, .57), 'foot' + n: (.12*s, 0, .16)})
    PAR.update({'arm' + n: 'chest', 'fore' + n: 'arm' + n, 'hand' + n: 'fore' + n, 'thigh' + n: 'hips', 'shin' + n: 'thigh' + n, 'foot' + n: 'shin' + n})
LEN = dict(thigh=.43, shin=.41, arm=UA, fore=FA)
arm = bpy.data.objects.new('rig', bpy.data.armatures.new('rig')); bpy.context.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
for b, p in J.items():
    e = arm.data.edit_bones.new(b); e.head = p; e.tail = (p[0], p[1], p[2] + .1); e.roll = 0
    if PAR[b]: e.parent = arm.data.edit_bones[PAR[b]]
bpy.ops.object.mode_set(mode='OBJECT')
REST = {b: arm.data.bones[b].matrix_local.copy() for b in J}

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
# ------------------------------------------------ everything that isn't cloth. Colours carry a finish after the bar: the page turns that into roughness, sheen and weave
# club colours as they look in NHL 27 (Connor's screenshots, Dec 28, 2026): sky blue, crimson, warm cream; SRED is his brighter red stick
BLUE, DBLUE, RED, DRED, CREAM, INK, STEEL, WHITE, SRED = '#3268a4', '#244f82', '#961c22', '#7a141a', '#e6d3a0', '#0d1018', '#cfd6df', '#eef0ee', '#c81d25'
HD = -.085  # head and helmet sit this much lower than they were drawn
def moved(K, fn, i0): 
    for i in range(i0, len(K.v)): K.v[i] = tuple(fn(Vector(K.v[i])))
def legs(K, g):
    for s, n in ((1, 'L'), (-1, 'R')):
        T, C, B = 'thigh' + n, 'shin' + n, 'foot' + n
        loft(K, PANT(s, g), lambda z, a: (RED if g and abs((a - (0 if s > 0 else math.pi) + math.pi) % (2*math.pi) - math.pi) < .19 else ((BLUE if g else RED) if z > .682 else (DBLUE if g else DRED))) + '|nylon', lambda x, y, z: mix(T, 'hips', (z - .93)/.12), (.682,), n=30, seg=44, e=2.5, wob=.022)
        KB = [(0, .37, RED), (.37, .393, CREAM), (.393, .4, RED), (.4, .43, CREAM), (.43, .437, RED)]  # crimson from the shin down, two cream bands
        loft(K, [(.76, .12*s, .002, .088, .098), (.66, .121*s, -.006, .087, .1), (.6, .12*s, -.018, .083, .1), (.53, .12*s, -.014, .078, .09), (.43, .12*s, .012, .08, .092), (.3, .12*s, .008, .068, .076), (.2, .12*s, .006, .054, .062)], lambda z, a: band(z, KB, BLUE) + '|knit', lambda x, y, z: mix(C, T, (z - .52)/.12), [b for t in KB for b in t[:2]], n=34, seg=32, e=2.15, wob=.022)
        # skate: boot, toe cap, tendon guard, tongue, laces, holder, steel
        loft(K, [(.282, .12*s, .026, .043, .049), (.265, .12*s, .025, .044, .051), (.23, .12*s, .022, .044, .055), (.2, .12*s, .016, .043, .063), (.165, .12*s, .004, .044, .08), (.13, .12*s, -.012, .046, .098), (.098, .12*s, -.018, .044, .106), (.086, .12*s, -.018, .038, .1)], lambda z, a: ('#c9ced3' if .27 < z else '#e6e8e8') + '|boot', lambda x, y, z: mix(B, C, (z - .2)/.08), (.27,), n=26, seg=40, e=2.4)  # white boot; the page paints the dark sweep down each side
        blob(K, (.12*s, -.07 if g else -.095, .118), (.044, .055 if g else .08, .034), '#e6e8e8|boot', B, (2.5, 2.3), None, 26, 16); None if g else blob(K, (.12*s, -.142, .112), (.041, .044, .03), '#06070a|gloss', B, (2.4, 2.4), None, 24, 14)  # a goalie's toe sits behind the pad
        blob(K, (.12*s, .076, .262), (.02, .01, .05), '#e6e8e8|boot', C, (2.6, 2.4), Matrix.Rotation(.12, 3, 'X')); blob(K, (.12*s, -.04, .245), (.03, .012, .06), WHITE + '|knit', B, (2.6, 3), Matrix.Rotation(.3, 3, 'X'))
        for i in range(7): z = .262 - i*.0205; y = -.052 - (.0 if i < 2 else (i - 2)*.0185); pipe(K, [(.12*s - .034, y + .016, z - .004), (.12*s - .012, y - .005, z), (.12*s + .012, y - .005, z + .004), (.12*s + .034, y + .016, z)], .0042, WHITE + '|cloth', B, 6)
        for y0, l in ((-.115, .036), (.045, .036)): blob(K, (.12*s, y0, .066), (.017, l, .026), WHITE + '|plastic', B, (4, 3), None, 18, 10)
        blob(K, (.12*s, -.04, .047), (.012, .142, .011), WHITE + '|plastic', B, (6, 4), None, 20, 8); blob(K, (.12*s, -.043, .02), (.0022, .152, .02), '#4a5058|steel', B, (5, 6), None, 24, 8); blob(K, (.12*s, .03, .13), (.0455, .05, .009), '#aab2bb|boot', B, (3, 3), None, 20, 8)
    blob(K, (0, .008, .965), (.186*(1.05 if g else 1), .15*(1.05 if g else 1), .165), (BLUE if g else RED) + '|nylon', 'hips', (2.6, 2.3), None, 36, 18)
def fist(K, s, n, cuff=True, butt=False):
    """a hockey glove closed round the shaft: padded back of the hand, four fingers wrapped under it, thumb over the top"""
    H, F = 'hand' + n, 'fore' + n; i0 = len(K.v); wz = SZ - UA - FA; X = SX*s; col, dk, cr = BLUE + '|leather', DBLUE + '|leather', CREAM + '|leather'  # blue back, cream fingers, thumb and palm
    gv = Vector((0, -math.cos(BETA), -math.sin(BETA))); G = Vector((X + GRIP[0]*s, GRIP[1], wz + GRIP[2])); out = Vector((s, 0, 0)); dn = gv.cross(out)*s; dn = dn if dn.z < 0 else -dn
    P = lambda along, ang, r: G + gv*along + (out*math.cos(ang) + dn*math.sin(ang))*r  # ang 0 = outside (knuckles), 90 deg = under, 180 = palm side
    def seg(a0, ang, r, w, l, h, c):  # one padded block riding round the shaft
        an = math.radians(ang); y = gv; z = (out*math.cos(an) + dn*math.sin(an)); x = y.cross(z); blob(K, P(a0, an, r), (l, w, h), c, H, (4.6, 3.8), Matrix((x, y, z)).transposed(), 16, 10)
    for k in range(4):  # fingers: a soft core with three stiff blocks along the back of each
        a0 = -.048 + .0305*k; pts, rr = [], []
        for i in range(19): t = i/18; pts.append(P(a0, math.radians(-25 + 235*t), .0305 - .003*t)); rr.append((.0145 - .001*t)*(.6 if i in (0, 18) else 1))
        pipe(K, pts, rr, cr, H, 10); [seg(a0, q, .0355 - .001*j, .0152, .0195 - .0015*j, .0115, cr if j else col) for j, q in enumerate((0, 57, 112))]; seg(a0, 162, .0335, .0148, .016, .0095, cr)
    pts, rr = [], []
    for i in range(17): t = i/16; pts.append(P(.03 + .04*S(t*1.4), math.radians(268 - 118*t), .046 - .012*S(t*1.6))); rr.append(.0175*(.6 if i == 0 else .5 if i == 16 else 1 - .14*t))  # thumb: down the palm side and over the shaft, locking against the first finger
    pipe(K, pts, rr, cr, H, 10)
    # palm and the padded back
    blob(K, G + out*.0 - dn*.036 + gv*-.002, (.024, .044, .03), cr, H, (3, 3), None, 18, 12); R = Matrix.Rotation(-BETA, 3, 'X')
    for r, (z, h, w) in enumerate(((-.022, .0215, .05), (-.058, .0165, .052))):
        for k in range(3 if r == 0 else 4):
            m = 3 if r == 0 else 4; y = (k - (m - 1)/2)*(2*w/m); blob(K, Vector((X + .016*s, 0, wz + z)) + R @ Vector((0, y, 0)), (.029, w/m*.97, h*1.06), col, H, (4, 3.4), R, 16, 10)
    blob(K, (X - .002*s, .002, wz - .03), (.037, .05, .05), col, H, (3.2, 3), None, 18, 12)
    if butt: blob(K, G - gv*.064 + out*.004 - dn*.004, (.036, .02, .036), col, H, (2.8, 2.6), Matrix.Rotation(-BETA, 3, 'X'), 22, 14)  # heel of the glove closed over the butt end
    if cuff:  # flared cuff over the sleeve end
        cw = lambda x, y, z: mix(H, F, (z - wz + .012)/.04)
        loft(K, [(wz - .03, X, .0, .042, .052), (wz + .004, X, 0, .051, .06), (wz + .03, X, 0, .057, .065), (wz + .06, X, 0, .063, .071), (wz + .092, X, 0, .068, .076), (wz + .1, X, 0, .066, .073), (wz + .092, X, 0, .059, .066), (wz + .05, X, 0, .05, .057)][:6], lambda z, a: (RED if .03 < z - wz < .064 else BLUE) + '|leather', cw, (wz + .03, wz + .064), n=16, seg=26, e=2.7)
    hang(K, n, i0)
def openglove(K, h):
    """an empty hockey glove for the locker, back of the hand toward us and fingers down: a wide flared cuff, rolls of padding over the back, three stiff blocks along each finger, a big thumb. h: -1 left hand, 1 right hand (which side the thumb is on)"""
    H = 'chest'; col, dk, rd, cr, ink = BLUE + '|leather', DBLUE + '|leather', RED + '|leather', CREAM + '|leather', INK + '|leather'; RX = lambda a: Matrix.Rotation(a, 3, 'X'); RY = lambda a: Matrix.Rotation(a, 3, 'Y')
    box = lambda c, sz, co, R=None: blob(K, c, sz, co, H, (5, 4.2), R, 22, 14)
    # cuff: open at the top, with the lining showing, and three padded panels across the front
    loft(K, [(0, 0, .004, .092, .05), (-.012, 0, .003, .093, .051), (-.05, 0, .002, .082, .046), (-.09, 0, .002, .07, .039), (-.105, 0, .003, .066, .034)], lambda z, a: cr if z > -.012 else dk, lambda *_: {H: 1}, (-.012,), n=10, seg=48, e=3)
    loft(K, [(.001, 0, .004, .086, .044), (-.05, 0, .003, .074, .039), (-.1, 0, .003, .06, .03)], lambda *_: '#1a1d26|cloth', lambda *_: {H: 1}, n=6, seg=48, e=3)
    pipe(K, [(.09*math.copysign(abs(math.cos(a))**.667, math.cos(a)), .004 + .048*math.copysign(abs(math.sin(a))**.667, math.sin(a)), 0) for a in [2*math.pi*k/64 for k in range(65)]], .0052, cr, H, 10)
    for k, w in ((-1, .026), (0, .03), (1, .026)): box((k*.057, -.043 + .007*abs(k), -.05), (w*1.07, .015, .04), rd, RX(-.11) @ RY(k*.13) @ Matrix.Rotation(k*.22, 3, 'Z'))
    box((0, -.036, -.099), (.068, .014, .0075), cr, RX(-.1))
    # hand: dark body and palm behind, two rolls over the back and a row of knuckle pads
    blob(K, (0, .006, -.16), (.072, .03, .066), dk, H, (3.4, 3), None, 28, 18); blob(K, (0, .026, -.165), (.062, .018, .066), ink, H, (3, 3), None, 24, 14)
    for z, m, w in ((-.127, 2, .073), (-.163, 2, .075)):
        for k in range(m): x = (k - (m - 1)/2)*(2*w/m); box((x, -.027 + 1.6*x*x, z), (w/m*1.0, .017, .0185), col, Matrix.Rotation(x*3.2, 3, 'Z'))
    for k in range(4): x = (k - 1.5)*.0375; box((x, -.026 + 1.6*x*x, -.197), (.0188, .017, .017), col, Matrix.Rotation(x*3.2, 3, 'Z'))
    # fingers, first finger on the thumb side. They spread a little and curl away from us toward the tips
    for k, L in enumerate((.92, 1, .95, .8)):
        x = h*(1.5 - k)*.0375; sp = h*(1.5 - k)*.055; p = Vector((x, -.02 + 1.4*x*x, -.214)); a = .06; pts = [p + Vector((0, .008, .03))]
        for j, ln in enumerate((.0385*L, .034*L, .03*L)):
            d = Vector((math.sin(sp), math.sin(a)*math.cos(sp), -math.cos(a)*math.cos(sp))); c = p + d*ln*.5; box(c, (.0186 - .001*j, .0165 - .0012*j, ln*.525), cr, RY(-sp) @ RX(a)); pts.append(c + Vector((0, .009, 0))); p = p + d*ln; a += .2
        pipe(K, pts, [.0135, .0135, .013, .0115], ink, H, 12)
    # thumb: its own cuffed base, then two blocks angled out
    q = Vector((h*.07, -.012, -.125)); an = .5
    for ln, w, co in ((.046, .0215, col), (.042, .0205, cr), (.034, .0185, cr)): d = Vector((h*math.sin(an), -.06, -math.cos(an))).normalized(); box(q + d*ln*.5, (w, .019, ln*.54), co, RY(-h*an)); q = q + d*ln; an -= .2
def helmet(K, g, KC, KS):
    HH = lambda *_: {'head': 1}; i0, c0, s0 = len(K.v), len(KC.v), len(KS.v)
    if not g:
        B, D, N = BLUE + '|gloss', DBLUE + '|gloss', INK + '|rubber'
        def shell(z, a): return N if abs(abs(math.cos(a)) - .12) < .035 and z < 1.9 and math.sin(a) < 2 and False else B
        HP = [(1.7, 0, .03, .098, .1), (1.735, 0, .026, .106, .112), (1.765, 0, .018, .112, .122), (1.8, 0, .012, .116, .13), (1.84, 0, .009, .116, .133), (1.885, 0, .008, .109, .128), (1.925, 0, .009, .094, .112), (1.952, 0, .01, .068, .083), (1.966, 0, .011, .035, .045), (1.97, 0, .011, .01, .013)]; loft(K, HP, shell, HH, n=54, seg=72, e=2.25)
        def edge(a): return 1.735 + .118*S((1.5 - a)/.32)  # lower rim: high over the brow, down behind the ears
        q = [i for i, f in enumerate(K.f) if f[0] >= i0 and (lambda p: p[2] < edge(math.atan2(abs(p[0]), -(p[1] - .01))))(sum((Vector(K.v[i]) for i in f), Vector())/len(f))]; q = set(q); K.f, K.c = [f for i, f in enumerate(K.f) if i not in q], [c for i, c in enumerate(K.c) if i not in q]
        g0 = len(K.v); kk = [f for f in K.f if min(f) >= i0]; K.v += [(p[0]*.95, .01 + (p[1] - .01)*.95, 1.8 + (p[2] - 1.8)*.96) for p in K.v[i0:g0]]; K.w += [{'head': 1}]*(g0 - i0); K.f += [tuple(i - i0 + g0 for i in f)[::-1] for f in kk]; K.c += ['#0c0e14|rubber']*len(kk)  # padding
        def on(a, z, o=1.0): cx, cy, ex, ey = prof(HP, z); c, t = math.sin(a), math.cos(a); m = (abs(c)**2.25 + abs(t)**2.25)**(-1/2.25); return (cx + ex*o*c*m, cy - ey*o*t*m, z)
        pipe(K, [on(a, edge(abs(a)) + .001, .995) for a in [-math.pi + 2*math.pi*k/90 for k in range(91)]], .0048, D, 'head', 8)
        for zz, o in ((1.885, 1.004),): pipe(K, [on(a, zz + .012*math.cos(a), o) for a in [-math.pi + 2*math.pi*k/72 for k in range(73)]], .0042, D, 'head', 7)  # the step between the two shells
        for x, w in ((-.066, .01), (0, .035), (.066, .01)): blob(K, (x, .006, 1.944 - abs(x)*.42), (w, .095, .016), B, 'head', (2.6, 2.6), None, 20, 12)
        for s in (-1, 1):
            for i, (y, z, ry) in enumerate(((-.072, 1.872, .018), (-.02, 1.882, .02), (.036, 1.88, .02), (.088, 1.866, .016))): blob(K, ((.1035 if i in (1, 2) else .088)*s, y, z), (.0125, ry, .0075), N, 'head', (2.6, 2.6), Matrix.Rotation(-.35*s, 3, 'Y'), 14, 8)
            blob(K, (.112*s, .02, 1.768), (.014, .038, .05), B, 'head', (3, 2.6), None, 20, 14); blob(K, (.1255*s, .022, 1.765), (.004, .02, .026), N, 'head', (2, 2), None, 14, 8); blob(K, (.121*s, -.055, 1.822), (.006, .009, .009), STEEL + '|steel', 'head', (2, 2), None, 12, 8)
            pipe(K, [(.113*s, -.005, 1.735), (.088*s, -.035, 1.698), (.05*s, -.062, 1.676), (0, -.07, 1.67)], .0028, WHITE + '|plastic', 'head')
        for x in (-.034, .034): blob(K, (x, -.1175, 1.888), (.02, .012, .0065), N, 'head', (2.6, 2.6), Matrix.Rotation(-.3, 3, 'X'), 18, 8)
        # wire cage: his is red, bowed out from the face, closing under the chin
        rx, ry, cy = .118, .144, -.006; z0, z1 = 1.632, 1.862
        def W(a, z): u = (z - z0)/(z1 - z0); b = 1 - .30*max(0, .42 - u)**1.5*2.2 - .06*u*u; return (rx*math.sin(a)*(1 - .22*max(0, .35 - u)), cy - ry*math.cos(a)*b, z)
        zh = 1.762; H = z1 - zh; lo = lambda a: zh + .034*S((abs(a) - .75)/.6)  # half cage: brow to just under the nose, mouth and beard open, lower edge lifting toward the ears
        for i in range(1, 4): z = zh + H*i/4; L = 1.4; pipe(KC, [W(-L + 2*L*k/28, max(z, lo(-L + 2*L*k/28))) for k in range(29)], .0021, RED + '|gloss', 'head', 6)
        for i in range(8): a = -1.19 + 2.38*i/7; pipe(KC, [W(a, lo(a) + (z1 - lo(a))*k/7) for k in range(8)], .0021, RED + '|gloss', 'head', 6)
        pipe(KC, [W(-1.4 + 2.8*k/36, lo(-1.4 + 2.8*k/36)) for k in range(37)], .0036, RED + '|gloss', 'head', 8); pipe(KC, [W(-1.4 + 2.8*k/28, z1 + .002) for k in range(29)], .0036, RED + '|gloss', 'head', 8)
        for q in (-1.4, 1.4): pipe(KC, [W(q, lo(q) + (z1 - lo(q))*k/4) for k in range(5)], .0036, RED + '|gloss', 'head', 8); blob(KC, W(q*.97, z1 - .012), (.007, .012, .012), INK + '|rubber', 'head', (2.6, 2.6), None, 12, 8)
        # smoked full shield, for players whose faces we haven't been given
        vs, fs = [], []
        for i in range(19):
            z = z0 - .004 + (z1 + .008 - z0)*i/18
            for k in range(41): u = -1 + 2*k/40; lim = 1.42*(.55 + .45*S((z - z0)/.05)); p = W(u*lim, z); vs.append(tuple(Vector((p[0]*.985, p[1]*.985, p[2]))))
        for i in range(18):
            for k in range(40): fs.append((i*41 + k, i*41 + k + 1, (i + 1)*41 + k + 1, (i + 1)*41 + k))
        KS.add(vs, fs, ['#3c465c|visor']*len(fs), [{'head': 1}]*len(vs)); pipe(KS, [vs[k] for k in range(41)], .0045, INK + '|rubber', 'head', 8); pipe(KS, [vs[18*41 + k] for k in range(41)], .004, RED + '|gloss', 'head', 8)
        for e in (0, 40): pipe(KS, [vs[i*41 + e] for i in range(19)], .004, INK + '|rubber', 'head', 8)
    else:
        # goalie mask, after his own cards: vented shell, wide opening, chin that juts forward, cat-eye cage bolted on top
        P = [(1.592, 0, -.082, .02, .034), (1.602, 0, -.078, .04, .06), (1.622, 0, -.066, .061, .092), (1.652, 0, -.046, .083, .119), (1.69, 0, -.022, .104, .141), (1.725, 0, -.008, .117, .149), (1.77, 0, .0, .125, .15), (1.82, 0, .004, .129, .15), (1.875, 0, .007, .124, .144), (1.925, 0, .01, .104, .121), (1.955, 0, .011, .072, .085), (1.972, 0, .011, .036, .044), (1.977, 0, .011, .01, .013)]
        def on(a, z, o=1.0): cx, cy, ex, ey = prof(P, z); c, t = math.sin(a), math.cos(a); m = (abs(c)**2.2 + abs(t)**2.2)**(-1/2.2); return (cx + ex*o*c*m, cy - ey*o*t*m, z)
        A = 1.2; top = lambda a: 1.874 - .014*(a/A)**2; bot = lambda a: 1.726 + .048*(a/A)**2; mid = lambda a: (top(a) + bot(a))/2; hf = lambda a, k=1.0: (top(a) - bot(a))/2*k*max(0, 1 - abs(a/(A*k))**5)**(1/3)
        low = lambda a: 1.592 + .098*S((abs(a) - .75)/1.1) + .02*S((abs(a) - 2.1)/.9)  # open under the ears and at the neck
        k0 = len(K.f); loft(K, P, lambda z, a: '', HH, (), n=84, seg=120, e=2.2); f, c, V = K.f[:k0], K.c[:k0], K.v
        for q in K.f[k0:]:
            p = sum((Vector(V[i]) for i in q), Vector())/len(q); an = math.atan2(p[0], -(p[1] - .0)); 
            if (abs(an) < A and abs(p[2] - mid(an)) < hf(an)) or p[2] < low(an): continue
            f.append(q); c.append(CREAM + '|mask')
        K.f, K.c = f, c; g0 = len(K.v); K.v += [(p[0]*.955, .008 + (p[1] - .008)*.955, 1.79 + (p[2] - 1.79)*.97) for p in V[i0:g0]]; kk = [q for q in f if min(q) >= i0]; K.w += [{'head': 1}]*(g0 - i0); K.f += [tuple(i - i0 + g0 for i in q)[::-1] for q in kk]; K.c += ['#0c0e14|rubber']*len(kk)  # padding inside
        ring = lambda k, o, n=60: [on(A*k*math.sin(t), mid(A*k*math.sin(t)) + hf(A*k*math.sin(t), k)*(1 if math.cos(t) > 0 else -1), o) for t in [2*math.pi*i/n for i in range(n + 1)]]
        pipe(K, ring(1.0, .995, 100), .0052, CREAM + '|gloss', 'head', 8); pipe(K, [on(-math.pi + 2*math.pi*k/90, low(-math.pi + 2*math.pi*k/90) + .001, .99) for k in range(91)], .0045, INK + '|rubber', 'head', 7)
        for q in (-1, 1):
            for an, z, w, h, rot in ((.3, 1.938, .017, .0085, .5), (.86, 1.922, .017, .0085, .9), (.62, 1.9, .009, .02, .5), (1.5, 1.91, .018, .0085, .2), (2.2, 1.9, .016, .0085, 0), (.72, 1.668, .0075, .014, -.5), (1.42, 1.735, .007, .014, 0), (1.42, 1.77, .007, .012, 0)):
                c0_ = Vector(on(an*q, z, .985)); nrm = Vector((c0_.x, (c0_.y - .005), (z - 1.8)*(.9 if z > 1.85 else .25))).normalized(); X = Vector((0, 0, 1)).cross(nrm).normalized(); Y2 = nrm.cross(X); M3 = Matrix((X, Y2, nrm)).transposed() @ Matrix.Rotation(rot*q, 3, 'Z'); blob(K, c0_, (w, h, .0065), INK + '|rubber', 'head', (2.2, 2.2), M3, 16, 8)
            blob(K, on(.16*q, 1.892, 1.0), (.0065, .006, .0065), STEEL + '|steel', 'head', (2.2, 2.2), None, 12, 8); blob(K, on(.13*q, 1.712, 1.0), (.0065, .006, .0065), STEEL + '|steel', 'head', (2.2, 2.2), None, 12, 8)
            blob(K, on(1.27*q, 1.842, 1.0), (.006, .016, .008), INK + '|rubber', 'head', (3, 3), None, 12, 8); blob(K, on(1.2*q, 1.752, 1.01), (.007, .014, .009), INK + '|rubber', 'head', (3, 3), None, 12, 8)
        E = lambda a, z: on(a, z, 1.075 - .02*abs(a/A)**3); WC = WHITE + '|gloss'; bar = lambda pts, r=.0027: pipe(KC, [E(*q) for q in pts], r, WC, 'head', 7); L = lambda lo_, hi, n=28: [lo_ + (hi - lo_)*i/n for i in range(n + 1)]
        pipe(KC, ring(1.05, 1.05, 100), .0036, WC, 'head', 8); bar([(0, z) for z in L(1.722, 1.878, 12)]); bar([(a, 1.853 - .012*(a/A)**2) for a in L(-1.17, 1.17)])  # rim, centre post, brow bar
        bar([(a, 1.782 + .058*(abs(a)/1.12)**1.8) for a in L(-1.12, 1.12)], .003); bar([(a, 1.772 - .036*(abs(a)/.8)**2) for a in L(-.8, .8)], .003)  # the two sweeping curves that make the cat eyes
        for q in (-1, 1): bar([(q*(.5 + .1*i/6), 1.853 + .024*i/6) for i in range(7)]); bar([(q*(1.14 - .42*i/8), 1.8 - .062*i/8) for i in range(9)])
        blob(KS, (0, -.03, 1.77), (.092, .085, .1), '#020305|rubber', 'head', (2.2, 2.2), None, 26, 16)
    up = Vector((0, 0, HD)); moved(K, lambda p: p + up, i0); moved(KC, lambda p: p + up, c0); moved(KS, lambda p: p + up, s0)
def undershirt(K, dark):  # what shows inside the V of the jersey
    loft(K, [(1.4, 0, -.004, .13, .1), (1.46, 0, 0, .105, .09)] + ([(1.52, 0, .004, .074, .076), (1.56, 0, .008, .064, .068), (1.62, 0, .01, .06, .064)] if dark else [(1.5, 0, .004, .086, .08), (1.53, 0, .01, .081, .076), (1.56, 0, .012, .078, .072), (1.585, 0, .012, .074, .066)]), lambda z, a: '#0b0e16|cloth', lambda x, y, z: mix('chest', 'head', (z - 1.53)/.1), n=10, seg=28, e=2.1)
def stick(K, g):  # Moose's own sticks, from his in-game pictures (img/players): bright red skater stick with a blue band and a cream ring above the blade, white tape; goalie stick blue from the shaft through the heel. Cream tape on the grip and blade
    TP = '#ebe6da|tape'; TL = '#c2bcae|tape'; wrapped = lambda d, w=.021: TL if d % w < .0036 else TP
    x, y, z0 = J['stick']; lf = lambda P, c, w=None, cu=(), n=6, e=5: loft(K, [(z0 + p[0], x + p[1], y + p[2], p[3], p[4]) for p in P], lambda z, a: c(z - z0), lambda *_: {'stick': 1}, [z0 + q for q in cu], n=n, seg=16, e=e)
    def blade(L, h0, h1, lr, top, curve, th, tape):  # a real curved, tapered blade with a rounded toe
        LR = Matrix.Rotation(lr, 3, 'X'); vs, fs, cs = [], [], []; N, M = 90, 8
        for sd in (1, -1):
            for i in range(N + 1):
                d = L*i/N; h = (h0 + (h1 - h0)*S(d/L*1.3))*(1 if d < L - .035 else math.sqrt(max(.02, 1 - ((d - L + .035)/.037)**2))); mid = h1*.5*(1 if d < L - .035 else 1)
                for j in range(M + 1): v = (j/M - .5)*h; e = th*(1 - .55*d/L)*(.35 + .65*math.sqrt(max(0, 1 - (2*j/M - 1)**4))); vs.append(tuple(top + LR @ Vector((sd*e + curve*(d/L)**2.2, -d + .012, v - .0))))
            o = 0 if sd == 1 else (N + 1)*(M + 1)
            for i in range(N):
                for j in range(M): f = (o + i*(M + 1) + j, o + i*(M + 1) + j + 1, o + (i + 1)*(M + 1) + j + 1, o + (i + 1)*(M + 1) + j); fs.append(f if sd == -1 else f[::-1]); cs.append(tape(L*(i + .5)/N))
        o = (N + 1)*(M + 1)
        for j in (0, M):
            for i in range(N): f = (i*(M + 1) + j, (i + 1)*(M + 1) + j, o + (i + 1)*(M + 1) + j, o + i*(M + 1) + j); fs.append(f if j else f[::-1]); cs.append(tape(L*(i + .5)/N))
        for i in (0, N):
            for j in range(M): f = (i*(M + 1) + j, i*(M + 1) + j + 1, o + i*(M + 1) + j + 1, o + i*(M + 1) + j); fs.append(f if i == 0 else f[::-1]); cs.append(tape(L*i/N))
        K.add(vs, fs, cs, [{'stick': 1}]*len(vs))
    if not g:
        blob(K, (x, y, z0 + .052), (.0155, .0195, .016), TP, 'stick', (3, 3), None, 16, 10)
        lf([(.05, 0, 0, .0125, .017), (-.168, 0, 0, .0125, .017), (-.173, 0, 0, .0105, .015), (-1.22, 0, 0, .0105, .015), (-1.275, 0, -.006, .0095, .018)], lambda q: wrapped(q + 1, .018) if q > -.17 else band(q, [(-1.147, -1.127, CREAM), (-1.217, -1.16, DBLUE)], SRED) + '|comp', cu=(-.17, -1.127, -1.147, -1.16, -1.217), n=300)  # above the blade: red, blue band, red, cream ring
        blade(.315, .055, .074, .80, Vector((x, y - .006, z0 - 1.297)), -.03, .0052, lambda d: wrapped(d) if d > .012 else SRED + '|comp')
    else:
        blob(K, (x, y, z0 + .52), (.0155, .0195, .018), TP, 'stick', (3, 3), None, 16, 10); lf([(.52, 0, 0, .0125, .017), (.33, 0, 0, .0125, .017), (.325, 0, 0, .0105, .015), (-.02, 0, 0, .0115, .017), (-.075, 0, 0, .0125, .046), (-.12, 0, 0, .0125, .047), (-.74, 0, 0, .0125, .047)], lambda q: wrapped(q + 1, .018) if q > .328 else BLUE + '|comp', cu=(.328,), n=300)
        # paddle, heel and blade are one piece: a flat plate swept down the paddle, round the heel and out to the toe
        lie = .42; dr = Vector((0, -math.cos(lie), -math.sin(lie))); C = Vector((x, y, z0 - .866 + .012*math.tan(lie))); fi = math.pi/2 - lie; R_ = .062; T_ = R_*math.tan(fi/2); A0 = C + Vector((0, 0, T_)); o_ = A0 + Vector((0, -R_, 0)); path = [(A0 + Vector((0, 0, q)), Vector((0, 0, -1)), 0) for q in (z0 - .7395 - A0.z, .02)]
        for i in range(13): a = fi*i/12; path.append((o_ + Vector((0, R_*math.cos(a), -R_*math.sin(a))), Vector((0, -math.sin(a), -math.cos(a))), 0))
        LB = .4 - .012/math.cos(lie) - T_
        for i in range(1, 97): path.append((C + dr*(T_ + LB*i/96), dr, LB*i/96))
        vs, fs, cs = [], [], []; M = 12; n_ = len(path)
        for i, (p, d, l) in enumerate(path):
            wd = Vector((1, 0, 0)).cross(d); f = l/LB; hw = .047 + .0055*S(max(0, (i - 2)/12)); hw *= 1 if l < LB - .04 else math.sqrt(max(.03, 1 - ((l - LB + .04)/.0405)**2)); th = .0125 + (.0072 - .0125)*S((i - 2)/12) - .0034*f
            for k in range(2*M): a = 2*math.pi*k/(2*M); c_, s_ = math.cos(a), math.sin(a); vs.append(tuple(p + wd*hw*math.copysign(abs(c_)**.4, c_) + Vector((th*math.copysign(abs(s_)**(.4 + .15*S((i - 2)/12)), s_) + .02*f**2.2, 0, 0))))
        for i in range(n_ - 1):
            for k in range(2*M): fs.append((i*2*M + k, i*2*M + (k + 1) % (2*M), (i + 1)*2*M + (k + 1) % (2*M), (i + 1)*2*M + k)); cs.append(wrapped(path[i][2]) if path[i][2] > .012 else BLUE + '|comp')
        fs += [tuple(range(2*M))[::-1], tuple(range((n_ - 1)*2*M, n_*2*M))]; cs += [BLUE + '|comp', TP]; K.add(vs, fs, cs, [{'stick': 1}]*len(vs))
def goaliekit(K):
    for s, n in ((1, 'L'), (-1, 'R')):
        C, T, F_ = 'shin' + n, 'thigh' + n, 'foot' + n; x = .132*s; i0 = len(K.v)
        PB = [(.0, .165, BLUE), (.165, .178, CREAM), (.178, .37, BLUE), (.37, .42, CREAM), (.42, .5, RED), (.5, .55, CREAM), (.55, .95, BLUE)]
        # side profile of a real pad: bows forward at the knee, bends back up the thigh, pinches at the ankle, then the boot kicks out over the skate
        PP = [(.03, x, -.205, .1, .03), (.05, x, -.198, .119, .046), (.1, x, -.166, .128, .058), (.165, x, -.124, .127, .058), (.24, x, -.106, .13, .058), (.34, x, -.108, .137, .061), (.46, x, -.126, .144, .066), (.58, x, -.142, .148, .071), (.66, x, -.138, .147, .068), (.75, x, -.118, .142, .061), (.84, x, -.09, .134, .053), (.89, x, -.072, .122, .044), (.905, x, -.066, .098, .03)]
        W_ = lambda _x, _y, z: {F_: .6, C: .4} if z < .07 else {F_: .6*(1 - S((z - .07)/.12)), C: 1 - .6*(1 - S((z - .07)/.12))} if z < .19 else {C: 1 - .5*S((z - .6)/.2), T: .5*S((z - .6)/.2)}  # flexes at the ankle and above the knee
        wrap = lambda dx, z: .062*(abs(dx)/.145)**2.1*(1 if dx*s < 0 else 1.15)  # and it curves round the leg
        def pc(z, a, s=s): o = math.cos(a)*s; return (CREAM if o < -.9 or z > .885 or z < .045 or math.sin(a) > .55 else band(z, PB, BLUE)) + '|leather'
        loft(K, PP, pc, W_, [b for t in PB for b in t[:2]][1:-1] + [.885, .045], n=52, seg=72, e=3.6)
        for i in range(i0, len(K.v)): v = K.v[i]; K.v[i] = (v[0], v[1] + wrap(v[0] - x, v[2]), v[2])
        def on(dx, z, o=.0): _, cy, rx, ry = prof(PP, z); q = min(.999, abs(dx)/rx); return (x + dx, cy - ry*(1 - q**3.6)**(1/3.6) + wrap(dx, z) - o, z)
        def seam(pts, rr, c): P3 = [on(*p) for p in pts]; k0 = len(K.v); pipe(K, P3, rr, c + '|leather', C, 8); m = 8; [K.w.__setitem__(k0 + i*m + j, W_(0, 0, P3[i][2])) for i in range(len(P3)) for j in range(m)]
        L = lambda a0, a1, k: [a0 + (a1 - a0)*i/k for i in range(k + 1)]
        # raised outer roll in red, broken at the knee and the ankle the way the real ones are
        for z0, z1 in ((.06, .155), (.18, .56), (.575, .87)): zz = L(z0, z1, 14); seam([(.116*s*prof(PP, z)[2]/.14, z, .004) for z in zz], [.021*math.sin(math.pi*min(1, max(0, (i + .8)/(len(zz) + .6))))**.28 for i in range(len(zz))], RED)
        for dx in (-.075, -.03, .015, .06): [seam([(dx*s, z, -.001) for z in L(z0, z1, 10)], .0024, INK) for z0, z1 in ((.6, .85), (.2, .345), (.07, .15))]  # knee rolls, shin, boot
        for z in (.37, .42, .5, .55, .17): seam([(q*s, z, -.001) for q in L(-.115, .088, 16)], .0022, INK)
        for z in (.22, .36, .64): blob(K, (x, -.022, z), (.094, .082, .012), INK + '|leather', C, (3, 3), None, 20, 8)
    i0 = len(K.v); x, wz = SX, SZ - UA - FA; bx = Matrix.Rotation(-1.02, 3, 'X'); up = bx @ Vector((0, 0, 1)); o = Vector((x, GRIP[1], wz + GRIP[2] + .02)) + up*.075  # board on the back of his hand, running up along the shaft
    for dx, hw, hh, th, zz, c in ((.05, .108, .195, .02, 0, CREAM), (.066, .092, .178, .012, 0, BLUE), (.0705, .0925, .036, .0115, -.1, CREAM), (.0725, .0925, .024, .0115, -.1, RED)): blob(K, o + Vector((dx, 0, 0)) + up*zz, (th, hw, hh), c + '|leather', 'handL', (7, 7), bx, 36, 20)
    hang(K, 'L', i0)
    i0 = len(K.v); x = -SX; catcher(K, Vector((x + .03, -.012, wz - .012)), Vector((x, .0, wz))); hang(K, 'R', i0)
def catcher(K, O, W):
    """the catching glove: a thumb half and a fingers half, a laced web with a T strap between them, a leather palm, a rolled edge and a wide cuff.
    u runs across (thumb side negative), v from the wrist to the fingertips, d is how deep the pocket is there. The pocket opens toward +x"""
    H = 'handR'; C0 = (0, .15); P = [(-.076, .002), (-.118, .03), (-.163, .078), (-.186, .133), (-.178, .186), (-.142, .22), (-.1, .232), (-.058, .262), (.0, .3), (.056, .32), (.108, .312), (.147, .268), (.158, .2), (.15, .12), (.122, .045), (.078, .0), (0, -.008)]
    pol = sorted((math.atan2(v - C0[1], u - C0[0]), math.hypot(u - C0[0], v - C0[1])) for u, v in P); per = [(a - 2*math.pi, r) for a, r in pol[-3:]] + pol + [(a + 2*math.pi, r) for a, r in pol[:3]]
    def rad(a):
        a = (a + math.pi) % (2*math.pi) - math.pi; return prof(per, a)[0]
    LB = lambda v: .046 + .05*S((v - .09)/.16)  # half width of the web, opening toward the top
    WEB = .118; CW = -.024  # the web sits between thumb and first finger, so it is off centre
    top = lambda u: .235 + .42*(u + .1)  # the glove is taller on the fingers side
    def dep(u, v, k=1.0):
        a = math.atan2(v - C0[1], u - C0[0]); q = min(1, math.hypot(u - C0[0], v - C0[1])/rad(a)); base = .098*(1 - q**2.3)*(.42 + .58*S(v/.2)); web = S((LB(v) + .012 - abs(u - CW))/.024)*S((v - WEB + .012)/.024)
        fold = -.014*(1 - q**6)*(1 - web)*S((abs(u) - .05)/.03)  # the padded halves stand up from the pocket
        return base + fold + .012*web*(1 - q**4)
    at = lambda u, v, o=0: O + Vector((o - dep(u, v), u, -v)); tag = lambda u, v: 'web' if abs(u - CW) < LB(v) and v > WEB else 'palm' if v < WEB + .004 and abs(u) < .062 + .02*S((.1 - v)/.08) else 'thumb' if u < 0 else 'fing'
    N, M = 128, 36; vs, fs, cs = [], [], []; CI = dict(web=INK, palm=CREAM, thumb=BLUE, fing=BLUE)
    for sh in (0, 1):  # 0 = the shell on the outside, 1 = what the puck sees
        for i in range(M + 1):
            q = i/M
            for j in range(N): a = 2*math.pi*j/N - math.pi; r = rad(a)*q*.985; u, v = C0[0] + r*math.cos(a), C0[1] + r*math.sin(a); vs.append(tuple(at(u, v, 0 if sh else -.021*(1 - .5*q**8))))
        o_ = sh*(M + 1)*N
        for i in range(M):
            for j in range(N):
                a = 2*math.pi*(j + .5)/N - math.pi; r = rad(a)*(i + .5)/M; u, v = r*math.cos(a), C0[1] + r*math.sin(a); f = (o_ + i*N + j, o_ + i*N + (j + 1) % N, o_ + (i + 1)*N + (j + 1) % N, o_ + (i + 1)*N + j); fs.append(f if sh else f[::-1])
                g_ = tag(u, v); cs.append((CI[g_] if sh else (CREAM if g_ == 'web' or i > M - 4 else BLUE)) + '|leather')
    K.add(vs, fs, cs, [{H: 1}]*len(vs)); line = lambda pts, r, c, o=.003, n=6: pipe(K, [at(*inside(u, v), o) for u, v in pts], r, c, H, n)
    def inside(u, v, m=.94): q = math.hypot(u - C0[0], v - C0[1])/rad(math.atan2(v - C0[1], u - C0[0])); k = min(1, m/max(q, 1e-6)); return C0[0] + (u - C0[0])*k, C0[1] + (v - C0[1])*k  # nothing sticks out past the edge
    edge = [(C0[0] + rad(a)*.97*math.cos(a), C0[1] + rad(a)*.97*math.sin(a)) for a in [2*math.pi*k/84 - math.pi/2 for k in range(85)]]
    pipe(K, [at(u, v, .001) for u, v in edge], [.0095 if abs(u - CW) < .08 and v > .2 else .0155 if v > .03 else .012 for u, v in edge], CREAM + '|leather', H, 12)  # rolled edge, fat round the halves, thin over the web
    for sg in (-1, 1): line([(CW + sg*LB(v), v) for v in [WEB + ((.232 if sg < 0 else .3) - WEB)*k/16 for k in range(17)]], .0052, CREAM + '|leather', .004, 8)  # binding where the web is sewn to the halves
    PL = lambda v: .062 + .02*S((.1 - v)/.08)
    for sg in (-1, 1):
        line([(sg*PL(v), v) for v in [.02 + (WEB - .02)*k/14 for k in range(15)]], .0048, CREAM + '|leather', .0025, 8)  # piping where the palm meets the halves
        line([(CW + sg*LB(v), v) for v in [WEB + ((.232 if sg < 0 else .3) - WEB)*k/16 for k in range(17)]], .0062, CREAM + '|leather', -.0215, 8)
    line([(CW + (LB(WEB) + .004)*(k/8 - 1), WEB) for k in range(17)], .0062, CREAM + '|leather', -.0215, 8)
    line([(PL(WEB)*1.03*(k/8 - 1), WEB + .001) for k in range(17)], .0052, CREAM + '|leather', .004, 8)
    for k in range(9):
        v = WEB + .014 + k*.0165; vt = lambda t: v + .006*math.sin(t*1.2) + .03*k/8*(t/8 - 1); line([(CW + LB(vt(t))*(t/8 - 1), vt(t)) for t in range(17)], .0021, WHITE + '|cloth', .008)  # lacing
    for sg in (-1, 1):
        for k in (.36, .68): line([(CW + sg*LB(v)*k, v) for v in [WEB + (top(CW + sg*.09*k) + .018 - WEB)*q/14 for q in range(15)]], .0021, WHITE + '|cloth', .0105)
    for du in (-.0085, 0, .0085): line([(CW + du + .012*(k/16)**2, WEB - .012 + (.285 - WEB)*k/16) for k in range(17)], .0056, RED + '|leather', .0125, 8)  # the T: a strap up the middle, a bar across the top
    for dv in (0, .0085): line([(CW + .084*(k/9 - 1), top(CW + .084*(k/9 - 1)) + dv - .03) for k in range(19)], .0054, RED + '|leather', .0115, 8)
    for q in ([(.1, .06), (.118, .12), (.124, .19), (.11, .27)], [(-.106, .055), (-.138, .095), (-.15, .14), (-.138, .185)], [(-.045, .02), (-.034, .06), (-.044, .1)], [(.045, .02), (.03, .06), (.034, .1)]): line([prof([(i_, *p_) for i_, p_ in enumerate(q)], t*(len(q) - 1)/14) for t in range(15)], .0017, INK + '|leather', .0012, 5)  # stitching
    # cuff: a stiff wide board wrapped round the wrist, with a dark gap where the glove breaks
    blob(K, W + Vector((.002, 0, .004)), (.044, .066, .03), INK + '|leather', H, (3, 3), None, 24, 12)
    cw = [(-.012, .046, .088), (-.004, .053, .098), (.045, .056, .106), (.09, .06, .11), (.112, .062, .112), (.118, .057, .107)]; bandc = lambda z, a: (CREAM if z - W.z < .006 or z - W.z > .108 else RED if .07 < z - W.z < .09 else CREAM if .064 < z - W.z < .096 else BLUE) + '|leather'
    loft(K, [(W.z + z, W.x, W.y, rx, ry) for z, rx, ry in cw], bandc, lambda *_: {H: 1}, tuple(W.z + q for q in (.006, .064, .07, .09, .096, .108)), n=14, seg=40, e=3.6)
MATS = {}
def material(h):
    if h not in MATS:
        m = bpy.data.materials.new(h); m.use_nodes = True; r = [int(h[i:i + 2], 16)/255 for i in (1, 3, 5)]; r = [c/12.92 if c <= .04045 else ((c + .055)/1.055)**2.4 for c in r]; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*r, 1); MATS[h] = m
    return MATS[h]
def bake(K, name, col=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in K.v], [], K.f); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); L = sorted(set(K.c)); [me.materials.append(material(h)) for h in L]
    me.polygons.foreach_set('material_index', [L.index(c) for c in K.c]); me.polygons.foreach_set('use_smooth', [True]*len(K.f)); G = {}
    for i, w in enumerate(K.w):
        t = sum(w.values())
        for b, x in w.items():
            if b not in G: G[b] = o.vertex_groups.new(name=b)
            G[b].add([i], x/t, 'REPLACE')
    if col is not None:  # painted skin (sRGB colour in two UV sets: r,g / b,fur)
        u, u2 = me.uv_layers.new(name='UVMap'), me.uv_layers.new(name='UV2')
        for l in me.loops: c = col[l.vertex_index]; u.data[l.index].uv = (c[0], 1 - c[1]); u2.data[l.index].uv = (c[2], 1 - c[3])
    m = o.modifiers.new('a', 'ARMATURE'); m.object = arm; o.parent = arm; return o
def head():
    """his head: MakeHuman base mesh (CC0), lowered brow, painted skin, and where the beard, brows and hair grow"""
    V, F, g = [], [], None
    for l in open(os.path.join(MH, 'base.obj')):
        if l[:2] == 'v ': V.append([float(x) for x in l.split()[1:4]])
        elif l[:2] == 'g ': g = l.split()[1]
        elif l[:2] == 'f ' and g == 'body': F.append([int(p.split('/')[0]) - 1 for p in l.split()[1:]])
    V = np.array(V)
    for t in ('caucasian-male-young', 'universal-male-young-maxmuscle-averageweight'):
        for l in open(os.path.join(MH, t + '.target')):
            p = l.split()
            if len(p) == 4 and p[0].isdigit(): V[int(p[0])] += np.array([float(x) for x in p[1:]])
    F = [f for f in F if V[f][:, 1].min() > 5.5 and np.abs(V[f][:, 0]).max() < (.95 if V[f][:, 1].min() > 6.5 else .8)]; us = sorted({i for f in F for i in f}); ix = {u: i for i, u in enumerate(us)}; F = [tuple(ix[i] for i in f) for f in F]; v = V[us]
    x, y, z = v[:, 0].copy(), v[:, 1].copy(), v[:, 2].copy(); ax = np.abs(x); sm = lambda a, b, t: (lambda q: q*q*(3 - 2*q))(np.clip((t - a)/(b - a), 0, 1)); gs = lambda *q: np.exp(-sum(((p - c)/w)**2 for p, c, w in q))
    v[:, 1] -= .07*gs((ax, .16, .2), (y, 8.42, .13), (z, 1.6, .35)); v[:, 2] += .06*gs((ax, .3, .32), (y, 8.44, .1), (z, 1.55, .3)); v[:, 0] *= 1 + .05*gs((y, 7.35, .35), (z, .9, .6)); v[:, 2] += .05*gs((ax, 0, .3), (y, 7.15, .16), (z, 1.5, .3))  # stern brow, wider jaw
    k = sm(7.0, 6.35, y)*(1 - sm(.75, 1.05, z)*sm(6.3, 6.7, y)); nz = .12 - .1*k; rad = np.hypot(v[:, 0], v[:, 2] - nz); f = 1 - k*np.clip(1 - .7/np.maximum(rad, .01), 0, 1); v[:, 0] *= f; v[:, 2] = nz + (v[:, 2] - nz)*f; wd = 1 + .16*sm(7.35, 6.85, y)*(1 - sm(.95, 1.2, z)); v[:, 0] *= wd  # the neck stays inside the collar
    an = np.degrees(np.arctan2(ax, z - .4)); top = np.interp(an, [0, 14, 24, 38, 55, 72, 90, 110], [7.70, 7.71, 7.66, 7.62, 7.78, 8.08, 8.3, 8.3]); lip = gs((ax, 0, .25), (y, 7.49, .075), (z, 1.62, .2)); lip = np.clip(lip*1.6, 0, 1); beard = sm(-.03, .07, top - y)*sm(6.9, 7.12, y + .25*(z - .9))*sm(.5, .72, z)*(1 - sm(.35, .7, lip))
    brow = sm(.25, .62, gs((y - 8.405 - .1*np.sin(np.clip((ax - .1)/.5, 0, 1)*2.6), 0, .055), (ax, .33, .24), (z, 1.62, .3))); hair = sm(-.05, .1, y - np.interp(z, [-.6, 0, .3, .62, .95, 1.3], [6.95, 7.05, 7.5, 8.05, 8.75, 8.95]))*(1 - gs((ax, .87, .12), (y, 8., .33), (z, .55, .3)))
    c = np.tile(np.array([.80, .585, .47]), (len(v), 1)); red = np.clip(gs((ax, .42, .22), (y, 7.85, .2), (z, 1.35, .3))*.8 + gs((ax, 0, .15), (y, 7.88, .13), (z, 1.75, .15))*.9 + gs((ax, .87, .15), (y, 8., .3), (z, .5, .3))*.6, 0, 1)[:, None]; c = c*(1 - .3*red) + np.array([.78, .42, .34])*.3*red
    sh = np.clip(gs((ax, .3, .2), (y, 8.2, .1), (z, 1.55, .15))*.55, 0, 1)[:, None]; c = c*(1 - sh*.45); c = c*(1 - lip[:, None]*.75) + np.array([.62, .33, .29])*lip[:, None]*.75
    fur = np.maximum(np.maximum(beard, brow), hair*.98)[:, None]; H = np.array([.115, .075, .055]); c = c*(1 - .93*fur) + H*.93*fur; inside = (z < 1.45) & (ax < .3) & (y > 7.3) & (y < 7.7) & (z > .5); c[inside] = (.12, .04, .035)
    s, zc = .108, 1.945 + HD - .108*9.3; tr = lambda p: (p[0]*s, .0645 + .01 - p[2]*s, zc + p[1]*s); K = Kit(); K.add([tr(p) for p in v], F, ['#ffffff|skin']*len(F), [mix('chest', 'head', (p[1] - 6.2)/.8) for p in v]); bake(K, 'head_real', np.c_[np.clip(c, 0, 1), np.maximum(beard, .28*brow)])
    K = Kit()  # eyes: white, dark brown iris, pupil
    for q in (1, -1):
        o = Vector(tr((.293*q, 8.222, 1.304))); vs, fs, cs = [], [], []; R = .0345*1.08*1.0*.36*1.0; R = .0172
        for i in range(17):
            t = [0, .1, .2, .24, .3, .42, .5, .54, .62, .75, .9, 1.05, 1.2, 1.4, 1.6, 1.9, 2.3][i]
            for k in range(20): a = 2*math.pi*k/20; vs.append(tuple(o + Vector((math.sin(t)*math.cos(a), -math.cos(t), math.sin(t)*math.sin(a)))*R))
        for i in range(16):
            for k in range(20): fs.append((i*20 + k, (i + 1)*20 + k, (i + 1)*20 + (k + 1) % 20, i*20 + (k + 1) % 20)); cs.append(('#040303' if i < 2 else '#3a2114' if i < 6 else '#1d120c' if i < 7 else '#d9d3c9') + '|eye')
        K.add(vs, fs, cs, [{'head': 1}]*len(vs))
    bake(K, 'eyes_real')

# ------------------------------------------------ the jersey: one closed piece of cloth (body + sleeves), dropped over his pads and simulated through the whole entrance
def simple(name, v, f, w):  # a skinned helper mesh
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); G = {}
    for i, d in enumerate(w):
        t = sum(d.values())
        for b, x in d.items():
            if b not in G: G[b] = o.vertex_groups.new(name=b)
            G[b].add([i], x/t, 'REPLACE')
    return o
def hang(K, n, i0=0):  # move geometry written for a hanging arm into the A rest pose
    for i in range(i0, len(K.v)): K.v[i] = tuple(ap(n, K.v[i]))
AW = lambda n: (lambda x, y, z: mix('arm' + n, 'chest', (z - SZ + .01)/.1) if z > SZ - UA/2 else mix('hand' + n, 'fore' + n, (z - SZ + UA + FA + .005)/.03) if z < SZ - UA - FA + .05 else mix('fore' + n, 'arm' + n, (z - SZ + UA + .04)/.08))
def torsoW(x, y, z): return mix('hips', 'spine', (z - .96)/.16) if z < 1.13 else mix('spine', 'chest', (z - 1.13)/.18)
def pads(g):  # what the jersey hangs on: shoulder pads, elbow pads, pants
    K = Kit(); k = 1.12 if g else 1
    loft(K, [(.9, 0, .005, .19*k, .15*k), (1.05, 0, .005, .175*k, .135*k), (1.2, 0, .003, .19*k, .142*k), (1.33, 0, 0, .205*k, .16*k), (1.43, 0, .003, .2*k, .15*k), (1.5, 0, .012, .155*k, .115), (1.55, 0, .016, .085, .08), (1.6, 0, .016, .062, .064)], lambda z, a: '', torsoW, n=22, seg=28, e=2.5)
    for s, n in ((1, 'L'), (-1, 'R')):
        i0 = len(K.v); z = lambda d: SZ - d
        loft(K, [(z(-.05), (SX - .02)*s, .004, .03, .04), (z(-.035), (SX - .015)*s, .004, .068, .076), (z(0), SX*s, .002, .085*k, .094*k), (z(.06), SX*s, 0, .08*k, .086*k), (z(.14), SX*s, 0, .062*k, .066*k), (z(.24), SX*s, 0, .062*k, .066*k), (z(.3), SX*s, .006, .07*k, .074*k), (z(.37), SX*s, 0, .062*k, .064*k), (z(.47), SX*s, 0, .05*k, .052*k), (z(.545), SX*s, 0, .044, .046)], lambda z, a: '', AW(n), n=24, seg=18, e=2.1); hang(K, n, i0)
        loft(K, PANT(s, g), lambda z, a: '', lambda x, y, z, n=n: mix('thigh' + n, 'hips', (z - .93)/.12), n=12, seg=24, e=2.5)
    return simple('pads', K.v, K.f, K.w)
PANT = lambda s, g=0: [(1.06, .09*s, .01, .094, .116), (.98, .1*s, .014, .106, .134), (.88, .11*s, .012, .119, .147), (.77, .12*s, .005, .13, .15), (.69, .125*s, 0, .13, .144), (.655, .125*s, -.002, .121, .135)]
def on_sleeve(p):
    s, n = (1, 'L') if p[0] > 0 else (-1, 'R'); q = Vector(p) - Vector((SX*s, 0, SZ)); ax = AR[n] @ Vector((0, 0, -1)); d = q.dot(ax); return d > .07 and (q - d*ax).length < .15
def jersey(g):
    """union of a body tube and two sleeve tubes, turned into an even net of ~2 cm squares. Extra length at the neck, hem and cuffs is trimmed by the page"""
    k = 1.13 if g else 1; parts = []
    def tube(P, n=None, e=2.4):
        K = Kit(); loft(K, P, lambda z, a: '', lambda *_: {'chest': 1}, n=40, seg=48, e=e)
        if n: hang(K, n)
        me = bpy.data.meshes.new('t'); me.from_pydata(K.v, [], K.f); o = bpy.data.objects.new('t', me); bpy.context.collection.objects.link(o); parts.append(o)
    tube([(.7, 0, .008, .284*k, .232*k), (.85, 0, .008, .276*k, .222*k), (1.0, 0, .004, .262*k, .206*k), (1.2, 0, -.002, .254*k, .2*k), (1.34, 0, -.002, .256*k, .204*k), (1.43, 0, .002, .256*k, .188*k), (1.5, 0, .01, .23*k, .162), (1.54, 0, .013, .176, .132), (1.565, 0, .016, .116, .104), (1.58, 0, .018, .083, .083), (1.64, 0, .018, .078, .08)], e=2.5)
    for s, n in ((1, 'L'), (-1, 'R')):
        z = lambda d: SZ - d
        tube([(z(-.075), (SX - .03)*s, .004, .04, .05), (z(-.058), (SX - .02)*s, .004, .085, .095), (z(0), SX*s, .002, .112*k, .12*k), (z(.1), SX*s, 0, .117*k, .122*k), (z(.2), SX*s, 0, .108*k, .112*k), (z(.3), SX*s, .004, .108*k, .112*k), (z(.4), SX*s, 0, .092*k, .094*k), (z(.47), SX*s, 0, .069, .071), (z(.56), SX*s, 0, .052, .053)], n, 2.1)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = parts[0]
    o.data.remesh_voxel_size = VOX; o.data.remesh_voxel_adaptivity = 0; bpy.ops.object.voxel_remesh()
    v = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); F = [tuple(p.vertices) for p in o.data.polygons]
    E = np.array([e.vertices[:] for e in o.data.edges]); deg = np.bincount(E.ravel(), minlength=len(v))[:, None]
    for it in range(14):  # smooth out the steps, alternating in and out so it doesn't shrink
        a = np.zeros_like(v); np.add.at(a, E[:, 0], v[E[:, 1]]); np.add.at(a, E[:, 1], v[E[:, 0]]); v += (.55 if it % 2 == 0 else -.56)*(a/deg - v)
    al = np.array([[(Vector(p) - Vector((SX*s, 0, SZ))) @ (AR[n] @ Vector((0, 0, -1))) for p in v] for s, n in ((1, 'L'), (-1, 'R'))])
    keep = (v[:, 2] > .79) & (v[:, 2] < 1.618) & ~((al[0] > .545) & (v[:, 0] > .3)) & ~((al[1] > .545) & (v[:, 0] < -.3))
    F = [f for f in F if all(keep[i] for i in f)]; used = sorted({i for f in F for i in f}); ix = {u: i for i, u in enumerate(used)}; v = v[used]; al = al[:, used]; F = [tuple(ix[i] for i in f) for f in F]
    bpy.data.objects.remove(o); W = []; pin = np.zeros(len(v))
    for i, p in enumerate(v):
        s, n, d = (1, 'L', al[0][i]) if p[0] > 0 else (-1, 'R', al[1][i])
        if on_sleeve(p): W.append(AW(n)(0, 0, SZ - d)); pin[i] = S((d - .475)/.03)  # cuffs stay in the gloves
        else: W.append(torsoW(*p)); pin[i] = S((p[2] - 1.5)/.05)*S((.17 - math.hypot(p[0], p[1]))/.05)  # collar stays round the neck
    o = simple('jersey', v.tolist(), F, W); q = o.vertex_groups.new(name='pin'); [q.add([i], float(x), 'REPLACE') for i, x in enumerate(pin)]; return o, v, F
VOX = .021
BN = list(J); SLACK = .0
def colliders(g):
    """rounded, slightly flattened capsules: (bone, bone, from, to, radius, radius, depth/width)"""
    k = 1.12 if g else 1; C = [('hips', 'hips', (0, .008, .9), (0, .006, 1.03), .21*k, .204*k, .82), ('spine', 'spine', (0, 0, 1.08), (0, -.004, 1.2), .202*k, .2*k, .83), ('chest', 'chest', (0, -.006, 1.25), (0, -.006, 1.36), .202*k, .206*k, .88), ('chest', 'chest', (-.165, .004, 1.435), (.165, .004, 1.435), .118*k, .118*k, 1.18), ('chest', 'chest', (0, .016, 1.48), (0, .018, 1.6), .135, .074, .95)]
    for s, n in ((1, 'L'), (-1, 'R')):
        P = lambda d, y=0: tuple(ap(n, (SX*s, y, SZ - d)))
        C += [('arm' + n, 'arm' + n, P(-.012), P(.05), .094*k, .088*k, 1.1), ('arm' + n, 'arm' + n, P(.05), P(UA - .03), .082*k, .074*k, 1.06), ('fore' + n, 'fore' + n, P(UA - .02, .006), P(UA + .04, .004), .07*k, .066*k, 1.05), ('fore' + n, 'fore' + n, P(UA + .04), P(UA + FA - .02), .062*k, .044, 1.0)]
        C += [('thigh' + n, 'thigh' + n, (.108*s, .006, .9), (.121*s, 0, .7), .13*(1.05 if g else 1), .143*(1.05 if g else 1), 1.13)]
    return C
def solver():  # build the small C cloth solver next to this file on first use
    import subprocess, ctypes, tempfile; c = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cloth.c'); so = os.path.join(tempfile.gettempdir(), 'astro_cloth.so'); subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', so, c, '-lm']); return ctypes.CDLL(so)
def drape(g, Ms, G, wind):
    """run the cloth over the bone matrices Ms (tools/blender/cloth.c); returns the rest net, faces and every frame relative to the chest"""
    import ctypes; L = solver(); jr, v, F = jersey(g); N = len(v); gi = {q.index: q.name for q in jr.vertex_groups}; skb = np.zeros((N, 4), np.int32); skw = np.zeros((N, 4), np.float32); pin = np.zeros(N, np.float32)
    for i, p in enumerate(jr.data.vertices):
        k = 0
        for q in p.groups:
            nm = gi[q.group]
            if nm == 'pin': pin[i] = q.weight
            elif q.weight > 0: skb[i, k] = BN.index(nm); skw[i, k] = q.weight; k += 1
    bpy.data.objects.remove(jr); E = {}; add = lambda a, b, c: E.setdefault((min(a, b), max(a, b)), c); tri = []; nb = [set() for _ in range(N)]
    for f in F:
        for i in range(4): add(f[i], f[(i + 1) % 4], 0); nb[f[i]].add(f[(i + 1) % 4]); nb[f[(i + 1) % 4]].add(f[i])
        tri += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
    for f in F: add(f[0], f[2], 2e-6); add(f[1], f[3], 2e-6)
    for a in range(N):  # bending: every other knot along the thread
        for b in nb[a]:
            for c in nb[b]:
                if c != a:
                    d1, d2 = v[b] - v[a], v[c] - v[b]
                    if d1 @ d2 > .8*np.linalg.norm(d1)*np.linalg.norm(d2): add(a, c, 6e-6)
    rng = np.random.default_rng(1); con = np.array(list(E)); C = np.array(list(E.values()), np.float32); o = rng.permutation(len(con)); con = con[o].astype(np.int32); C = C[o]; Ln = np.linalg.norm(v[con[:, 0]] - v[con[:, 1]], axis=1).astype(np.float32)
    B = np.array([[np.array(m[b] @ REST[b].inverted())[:3] for b in BN] for m in Ms], np.float32); co = colliders(g); cb = np.array([(BN.index(c[0]), BN.index(c[1])) for c in co], np.int32); cg = np.array([[*c[2], *c[3], c[4], c[5], c[6]] for c in co], np.float32)
    sh = np.full(N, .0012, np.float32); on = np.array([on_sleeve(p) for p in v]); slv = (on | (v[:, 2] > 1.31)).astype(np.int32); b = ~on; sh[b] = .0008 + .001*np.clip((1.15 - v[b, 2])/.25, 0, 1); out = np.zeros((len(Ms), N, 3), np.float32); P = lambda a: np.ascontiguousarray(a).ctypes.data_as(ctypes.c_void_p); fl = ctypes.c_float; R = np.array(v, np.float32)
    for sd, n in ((1, 'L'), (-1, 'R')):  # sleeves are cut a little longer than his arms, so a bent elbow never hauls the body up
        ax = np.array(AR[n] @ Vector((0, 0, -1))); d = (R - np.array([SX*sd, 0, SZ])) @ ax; m = on & (R[:, 0]*sd > 0); R[m] -= np.outer(SLACK*np.clip(d[m]/.5, 0, 1), ax)
    R = np.ascontiguousarray(R, np.float32);  Ga = np.array(G, np.float32); Wa = np.array(wind, np.float32); T = np.array(tri, np.int32); B = np.ascontiguousarray(B)
    import time; t = time.time(); L.run(N, len(Ms), len(BN), len(co), len(con), P(R), P(B), P(con), P(Ln), P(C), P(skb), P(skw), P(pin), P(sh), P(slv), P(cb), P(cg), P(Ga), P(Wa), 24, fl(.007), fl(.017), fl(.1), fl(.3), fl(.8), P(T), len(T), P(out)); print('cloth', N, 'verts', len(Ms), 'frames', round(time.time() - t, 1), 's'); sys.stdout.flush()
    rel = []
    for f, m in enumerate(Ms): q = np.array((m['chest'] @ REST['chest'].inverted()).inverted()); rel.append(out[f] @ q[:3, :3].T + q[:3, 3])
    return v, F, np.array(rel, np.float32)
WARM, REL = 40, 24
def mixM(A, B, t):
    o = {}
    for b in A: la, qa, _ = A[b].decompose(); lb, qb, _ = B[b].decompose(); o[b] = Matrix.Translation(la.lerp(lb, t)) @ qa.slerp(qb, t).to_matrix().to_4x4()
    return o
def timeline(fr, t0, warm=True):
    """frames in his own moving space (no travel), with the pull he would feel as gravity"""
    N = len(fr); pos = np.array([r[1] if isinstance(r, tuple) else (0, 0) for r in fr], float); Ms = []
    for r in fr: Ms.append(world((r[0], (0, 0), r[2]) if isinstance(r, tuple) else r))
    v = np.gradient(pos, axis=0)*FPS; a = np.gradient(v, axis=0)*FPS; a = np.array([np.convolve(a[:, i], np.ones(5)/5, 'same') for i in (0, 1)]).T; return Ms, [(-.7*x[0], -.7*x[1], -9.81) for x in a], [(-w[0], -w[1], 0) for w in v]

# ------------------------------------------------ posing
V3 = lambda x, f, z: Vector((x, -f, z))  # his left, forward, up
def frame(d, front):  # turns a part that hangs down and faces forward so it points along d with its front toward `front`
    Z = -d.normalized(); Y = -(front - front.dot(Z)*Z); Y.normalize(); X = Y.cross(Z); return Matrix((X, Y, Z)).transposed()
def ik(a, c, l1, l2, pole):
    d = c - a; D = max(.05, min(d.length, (l1 + l2)*.998)); u = d.normalized(); x = (l1*l1 - l2*l2 + D*D)/(2*D); h = math.sqrt(max(0, l1*l1 - x*x)); p = (pole - pole.dot(u)*u).normalized(); m = a + u*x + p*h; return m, a + u*D
RX = lambda a: Matrix.Rotation(a, 3, 'X'); RY = lambda a: Matrix.Rotation(a, 3, 'Y'); RZ = lambda a: Matrix.Rotation(a, 3, 'Z')
def turn(f, d):  # goalie: blocker side of the hand faces up ice
    if turn.g > 0: f = f.normalized().lerp(V3(1, -.12, -.25).normalized(), .72*turn.g)
    return turn_(f, d)
def turn_(f, d):  # hand turned so its grip runs along the shaft (thumb side toward the blade) while the knuckles stay as close to the forearm line as they can
    e = f - f.dot(d)*d; e = e.normalized() if e.length > 1e-4 else Vector((0, 0, -1)); return frame(e*math.cos(BETA) + d*math.sin(BETA), d*math.cos(BETA) - e*math.sin(BETA))
def grab(sh, G, d, pole, s):  # reach so the fist closes round the shaft at G
    off = Vector((GRIP[0]*s, GRIP[1], GRIP[2])); wr = G.copy(); R = None
    for _ in range(12):
        el, w2 = ik(sh, wr, UA, FA, pole); R = turn((w2 - el).normalized(), d); wr = wr.lerp(G - R @ off, .7)
    el, w2 = ik(sh, wr, UA, FA, pole); return el, w2, R, w2 + R @ off
def solve(p):
    """p: local pose numbers -> {bone: 4x4 in armature space}. pitch leans forward, roll leans to his left, yaw turns to his left.
    The stick is placed first, then each hand is closed round it."""
    if GOALIE: p = dict(p, hz=p['hz'] - .035, fL=(p['fL'][0] + .055,) + tuple(p['fL'][1:]), fR=(p['fR'][0] - .055,) + tuple(p['fR'][1:]))
    M = {}; put = lambda b, pos, R: M.__setitem__(b, Matrix.Translation(pos) @ R.to_4x4() @ Matrix.Translation(-Vector(J[b])) @ REST[b])
    H = V3(p['hx'], p['hf'], p['hz']); Rh = RZ(p['hyaw']) @ RX(p['hpitch']) @ RY(p['hroll']); at = lambda b, o, par, R: o + R @ (Vector(J[b]) - Vector(J[par]))
    put('root', Vector((0, 0, 0)), Matrix.Identity(3)); put('hips', H, Rh)
    k = .5; Rs = RZ(p['hyaw']*(1 - k) + p['tyaw']*k) @ RX(p['hpitch']*(1 - k) + p['tpitch']*k) @ RY((p['hroll'] + p['troll'])*k); sp = at('spine', H, 'hips', Rh); put('spine', sp, Rs)
    Rc = RZ(p['tyaw']) @ RX(p['tpitch']) @ RY(p['troll']); ch = at('chest', sp, 'spine', Rs); put('chest', ch, Rc); Rn = RZ(p['nyaw']) @ RX(p['npitch']) @ RY(p['nroll']); put('head', at('head', ch, 'chest', Rc), Rn)
    for s, n in ((1, 'L'), (-1, 'R')):
        F = p['f' + n]; hip = at('thigh' + n, H, 'hips', Rh); Rf = RZ(F[3]) @ RY(F[5]) @ RX(F[4]); foot = V3(*F[:3]); ank = foot + Rf @ Vector((0, 0, .16)); fw = RZ(F[3]*.45 + p['hyaw']*.4) @ V3(p['kn']*s, 1, 0)
        kn, an = ik(hip, ank, LEN['thigh'], LEN['shin'], fw); put('thigh' + n, hip, frame(kn - hip, fw)); put('shin' + n, kn, frame(an - kn, fw)); put('foot' + n, an, Rf)
    # stick: top-hand grip point and which way the shaft runs
    LS = (.95 if GOALIE else 1.335); top = V3(*p['hL'][:3]); d = V3(*p['sd']).normalized(); turn.g = p['ice'] if GOALIE else 0; sf = V3(*p['sf'])
    if GOALIE:  # one hand, right where the shaft meets the paddle; blade flat on the ice in front of his skates, toe across to his right
        g = p['ice']; T = V3(-1, .2, 0).normalized(); top = top.lerp(V3(p['hx'] + .47 - .1*max(0, p['tpitch'] - .4), max(.43, p['hL'][1]*.8) + p['hf']*.3, .012 + LS*math.cos(.42)), g); d = d.lerp(T*math.sin(.42) + Vector((0, 0, -math.cos(.42))), g).normalized(); sf = sf.lerp(T, g)
    sh = {n: at('arm' + n, ch, 'chest', Rc) for n in 'LR'}
    pole = {n: Rc @ V3(.7*(1 if n == 'L' else -1)*p['h' + n][3], -.75, -.8) for n in 'LR'}
    shR0 = sh['R'].copy(); aim_ = (V3(*p['hL'][:3]) + d*p['gr'] - shR0).normalized(); sh['R'] = shR0 + (Rc @ (Rc.transposed() @ aim_))*.05*(0 if GOALIE else S(p['two']))  # shoulder blade slides forward
    w2h = 0 if GOALIE else S(p['two'])
    for _ in range(16):
        if w2h > 0:  # both hands on it, a forearm apart: the right shoulder rolls toward the stick, and the stick comes in until he can hold it properly
            gq = p['gr']
            while gq > .24 and (top + d*gq - sh['R']).length > UA + FA + .035: gq -= .01
            low_ = top + d*gq; v_ = low_ - sh['R']; ex = v_.length - (UA + FA + .035)
            if ex > 0: u_ = v_.normalized(); top = top - Vector((u_.x*.8, u_.y*.6, u_.z*1.0))*ex*w2h
        fl = Vector((d.x, d.y, 0))
        if p['ice'] > .01 and fl.length > .01:  # lean it so the blade just touches
            c = min(.985, max(.1, (top.z - .012)/LS)); g = fl.normalized()*math.sqrt(1 - c*c) + Vector((0, 0, -c)); d = d.lerp(g, p['ice']).normalized()
        el, wr, Rg, G = grab(sh['L'], top, d, pole['L'], 1); top = G  # if he can't reach, the stick comes to him
    put('armL', sh['L'], frame(el - sh['L'], -pole['L']) @ AR['L'].transposed()); put('foreL', el, frame(wr - el, -pole['L']) @ AR['L'].transposed()); put('handL', wr, Rg @ AR['L'].transposed())
    h = V3(*p['hR'][:3]); a = sh['R']
    if GOALIE: gl = p['gl']; Rg_ = RZ(p['tyaw']*.5); h = a + Rg_ @ V3(*gl[0:3]); pole['R'] = Rg_ @ V3(*gl[9:12])
    el, wr = ik(a, h, UA, FA, pole['R']); Rf = frame(Rg_ @ V3(*gl[3:6]), Rg_ @ V3(*gl[6:9])) if GOALIE else frame(wr - el, V3(.35, 1, -.2)); w = 0 if GOALIE else S(p['two'])
    if w > 0:
        def miss(gr): r = grab(a, top + d*gr, d, pole['R'], -1); return r, (r[3] - top - d*gr).length
        lo, hi = .16, p['gr']; (r2, ms), gr = miss(hi), hi
        if ms > .003:  # slide the lower hand up the shaft until he can really reach it
            for _ in range(9): gr = (lo + hi)/2; r2, ms = miss(gr); lo, hi = (gr, hi) if ms < .003 else (lo, gr)
        e2, w2, R2, G2 = r2
        solve.gr = gr; q = Rf.to_quaternion().slerp(R2.to_quaternion(), w); el, wr = ik(a, wr.lerp(w2, w), UA, FA, pole['R']); Rf = q.to_matrix(); solve.miss = ms if w > .99 else 0
    else: solve.miss = 0
    put('armR', a, frame(el - a, -pole['R']) @ AR['R'].transposed()); put('foreR', el, frame(wr - el, -pole['R']) @ AR['R'].transposed()); put('handR', wr, Rf @ AR['R'].transposed())
    put('stick', top, frame(d, sf)); return M

GOALIE = False
def lerp(a, b, t):
    if isinstance(a, (tuple, list)): return tuple(x + (y - x)*t for x, y in zip(a, b))
    return a + (b - a)*t
def blend(A, B, t): return {k: lerp(A[k], B[k], t) for k in A}
D0 = dict(hx=0, hf=0, hz=.98, hyaw=0, hpitch=0, hroll=0, tyaw=0, tpitch=.06, troll=0, nyaw=0, npitch=.0, nroll=0, two=0, gr=.5, ice=0, kn=.1)
def stand(t):  # tall, two hands on the stick, breathing
    b = math.sin(t*2.2); return dict(D0, hz=.915 + b*.003, hf=-.07, hpitch=.14, tyaw=.42, troll=-.17, tpitch=.48 + b*.012, npitch=.0, nyaw=.0, fL=(.17, .02, 0, .22, 0, 0), fR=(-.17, -.02, 0, -.22, 0, 0), hL=(.33, .16, .93 + b*.005, .8), hR=(-.36, .3, .98, 1), sd=(-.78, .6, -.9), sf=(-.78, .6, .2), two=1, gr=.33, ice=1)
def walk(ph):  # heavy walk on the rubber mat; one cycle = two steps
    a = 2*math.pi*ph; p = dict(D0, hz=.972 - .014*math.cos(2*a), hx=.022*math.sin(a), hroll=.05*math.sin(a), hyaw=.07*math.cos(a), tyaw=.32 - .06*math.cos(a), troll=-.12 - .03*math.sin(a), tpitch=.34, npitch=.02 + .02*math.cos(2*a))
    def foot(s, u):
        u %= 1
        if u < .6: v = u/.6; return (.1*s, .25 - .5*v, 0, .1*s, 0 if v < .8 else .5*(v - .8)*2, 0)
        v = (u - .6)/.4; return (.1*s, -.25 + .5*S(v), .1*math.sin(math.pi*v), .1*s, .4*(1 - v)*math.cos(v*2) - .12*math.sin(math.pi*v), 0)
    p['fL'], p['fR'] = foot(1, ph), foot(-1, ph + .5); w = math.cos(a)
    p.update(two=1, gr=.33, hL=(.33 + .01*w, .14 - .025*w, .95 + .012*math.cos(2*a), 1.1), hR=(-.33, .02 + .19*w, .9, .7), sd=(-.72 - .04*w, .66, -.55), sf=(-.72, .66, .2), ice=1 if GOALIE else 0); return p
def stride(ph, pw):  # forward stride, pw = how hard he pushes. Left foot pushes during the first half
    p = dict(D0); a = 2*math.pi*ph
    def foot(s, u):
        u %= 1
        if u < .52: v = u/.52; e = S(v)**1.25; return (s*(.03 + .45*e*pw), .17 - .66*e*pw, 0, s*(.12 + .62*e*pw), .1*e*e, -s*.16*e)
        v = (u - .52)/.48; e = S(v); return (s*((.03 + .45*pw)*(1 - e) + .03*e - .04*math.sin(math.pi*v)), (.17 - .66*pw)*(1 - e) + .17*e, .17*pw*math.sin(math.pi*min(1, v*1.08)), s*((.12 + .62*pw)*(1 - e) + .12*e), .55*pw*(1 - v)**1.4*math.sin(math.pi*min(1, v + .35)), 0)
    p['fL'], p['fR'] = foot(1, ph), foot(-1, ph + .5); q = math.sin(a)  # q>0 while the left pushes: weight goes over the right
    p.update(kn=.02, ice=1, hz=.79 + .17*(1 - pw) + .022*math.cos(2*a), hx=-.085*q*pw, hf=-.05*pw, hyaw=-.16*q*pw, hroll=-.07*q*pw, hpitch=.34*pw, tpitch=.12 + .66*pw, tyaw=.2*q*pw, troll=-.1*q*pw, npitch=.02 + .06*pw, nyaw=.03*q, nroll=-.02*q)
    # both hands stay on the stick and it swings side to side with the stride, blade ahead of him
    p['hR'] = (-.3 + .16*q*pw, .12 + .24*pw + .3*q*pw, .93 + .07*pw + .05*q*pw, 1); p['hL'] = (.32 + .05*q*pw, .15 + .15*pw - .05*q*pw, .93 - .03*pw + .015*q, .8); p.update(two=1, gr=.35, sd=(-.62 + .16*q*pw, .85, -.8), sf=(-.62 + .16*q*pw, .85, .2)); return p
def step(): p = stride(0, .3); p.update(fR=(-.06, .2, 0, -.05, 0, 0), fL=(.12, -.34, .12, .12, .55, 0), hz=.91, hx=-.04, hf=0, hyaw=0, hroll=-.03, hpitch=.12, tpitch=.34, tyaw=.3, troll=-.12, npitch=.06, nyaw=0, hL=(.33, .17, .95, .8), sd=(-.72, .66, -.6), sf=(-.72, .66, .2), ice=1 if GOALIE else 0); return p
def glide(): p = stride(0, .55); p.update(fL=(.15, .1, 0, .1, 0, 0), fR=(-.15, -.05, 0, -.1, 0, 0), hz=.86, hx=0, hroll=0, troll=0, tyaw=0, hyaw=0, tpitch=.42, hR=(-.32, .3, .98, 1), hL=(.28, .28, .92, .8), sd=(-.5, .85, -.8), sf=(-.5, .85, .2), two=1, gr=.37); return p
def stop():  # sideways to where he was going (that way is his right), sat back, both edges digging
    return dict(D0, hz=.7, hx=.2, hf=-.12, hroll=.3, hpitch=.34, hyaw=-.12, tyaw=-.2, tpitch=.6, troll=.02, nyaw=-1.0, npitch=.1, nroll=0, fL=(.02, -.1, 0, .05, 0, .42), fR=(-.36, .1, 0, -.02, 0, .42), hL=(.22, .3, .88, .8), hR=(-.3, .42, .8, 1), sd=(-.6, .75, -.8), sf=(-.6, .75, .2), two=1, gr=.37, ice=1, kn=.0)
def lift(t): p = stand(t); p.update(hL=(.42, .42, 1.3, .8), hR=(-.36, .16, .9, .9), sd=(.42, 1, .25), sf=(0, .3, 1), two=0, ice=0, tpitch=.1, hpitch=.05, npitch=-.08); return p
def salute(t):
    b = math.sin(t*5); p = stand(t); p.update(hL=(.38, .14, 1.9, .5), hR=(-.36, .16, .9, .9), two=0, ice=0, sd=(.1 + .06*b, .16, 1), sf=(-.3, 1, 0), tpitch=.02, hpitch=0, npitch=-.14, troll=-.05, nyaw=.12, hz=.97); return p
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
# the catching glove. Each pose: where the wrist is from his shoulder, which way the fingers point, which way the thumb points, which way the elbow hangs (his left, forward, up)
G90 = (-.19, .3, -.17, -.42, .32, .85, .78, .1, .6, -.55, -.35, -1)  # ready: elbow bent about 90 degrees, glove open to the shooter, fingers up
GLOW = (-.17, .29, -.23, -.5, .55, .62, .7, .1, .7, -.5, -.4, -1)  # the same, carried a little lower while he walks
GTOP = (-.13, .13, .53, -.12, .3, 1, 1, .12, .1, -1, .1, -.25)  # overhead, picking it out of the air
GOUT = (-.44, .24, .2, -.85, .35, .5, .5, .12, .9, -.7, -.3, -.8)  # on the way down, swung out wide
def keyed(K, t):  # smooth path through timed poses
    if t <= K[0][0]: return K[0][1]
    for i in range(len(K) - 1):
        if t < K[i + 1][0]:
            t0, a = K[i]; t1, b = K[i + 1]; pa = K[i - 1] if i else K[i]; nx = K[i + 2] if i + 2 < len(K) else K[i + 1]; h = t1 - t0; u = (t - t0)/h; u2, u3 = u*u, u*u*u
            m0 = [(y - x)/max(1e-6, t1 - pa[0]) for x, y in zip(pa[1], b)] if i else [0]*len(a); m1 = [(y - x)/max(1e-6, nx[0] - t0) for x, y in zip(a, nx[1])] if i + 2 < len(K) else [0]*len(a)
            return tuple((2*u3 - 3*u2 + 1)*x + (u3 - 2*u2 + u)*h*p + (3*u2 - 2*u3)*y + (u3 - u2)*h*q for x, y, p, q in zip(a, b, m0, m1))
    return K[-1][1]
def nudge(P, dx, df, dz, tip=0): return (P[0] + dx, P[1] + df, P[2] + dz, P[3] - tip, P[4], P[5]) + tuple(P[6:])
def glove(t, ph):  # the whole entrance: carried in the tunnel, one practice snag up the ice, then the big one on his name
    a = 2*math.pi*ph; k = S((t - T_ICE + .2)/.5)*(1 - S((t - T_STOP + .3)/.5)); w = .02*math.sin(a) if t < T_ICE else .035*math.sin(a)*k; q = T_STOP
    P = keyed([(0, GLOW), (T_ICE - .3, GLOW), (T_ICE + .35, G90), (3.75, G90), (4.12, GTOP), (4.22, GTOP), (4.5, GOUT), (4.85, G90), (q + .75, G90), (q + 1.22, GTOP), (q + 1.36, GTOP), (q + 1.68, GOUT), (q + 2.1, G90), (DUR, G90)], t)
    b = math.sin(t*2.2)*S((t - q - 1.9)/.6); return nudge(P, -.4*w, .5*w, w + .012*b, w + .05*b)
def show(f):
    t = f/FPS; y, ph = PATH[f]; ph2 = (ph - PATH[int((T_ICE + .3)*FPS)][1]) + .52
    p = walk(ph)
    if t > T_ICE - .24: p = blend(p, step(), S((t - T_ICE + .24)/.3))
    if t > T_ICE + .28: p = blend(p, stride(max(.5, ph2), .5 + .5*S((t - T_ICE - .28)/.8)), S((t - T_ICE - .28)/.34))
    if t > T_STOP - .5: p = blend(p, glide(), S((t - T_STOP + .5)/.34))
    turn = 0
    if t > T_STOP - .12: k = S((t - T_STOP + .12)/.3); p = blend(p, stop(), k); turn = 1.42*k
    if t > T_STOP + .95: k = S((t - T_STOP - .95)/.75); p = blend(p, stand(t), k); turn = 1.42*(1 - k)
    q = t - T_STOP
    if q > 1.75: p = blend(p, lift(t), S((q - 1.75)/.34))
    if q > 2.02: p = blend(p, salute(t), S((q - 2.02)/.36))
    if q > 3.4: p = blend(p, lift(t), S((q - 3.4)/.36))
    if q > 3.7: p = blend(p, stand(t), S((q - 3.7)/.42))
    if GOALIE: p = dict(p, gl=glove(t, ph))
    d = .02; hd = math.atan2(side(y - d) - side(y), d) if t < T_STOP else 0
    return p, (side(y), y), -(-hd) + turn, hd
def tap(f, n):
    a = 2*math.pi*f/n; p = stand(a*.9); p = dict(p, fL=(.17, .02, 0, .22, 0, 0), hf=-.02); k = max(0, math.sin(a*2)); p.update(hL=(.33, .16, .93 + .03*k, .8), ice=1 - .5*k, hz=.915 + .006*math.sin(a*2), tpitch=.46 + .008*math.sin(a), npitch=.05, nyaw=.45, tyaw=.42)
    if GOALIE: g_ = .5 - .5*math.cos(a); p['gl'] = nudge(G90, -.05*math.sin(a)*g_, .03*g_, .085*g_, .18*g_)  # keeps working the glove while he taps the stick
    return p
def world(r):
    p, pos, yaw = (r[0], r[1], r[2]) if isinstance(r, tuple) else (r, (0, 0), 0); W = Matrix.Translation((pos[0], pos[1], 0)) @ Matrix.Rotation(yaw, 4, 'Z'); return {b: W @ m for b, m in solve(p).items()}
def record(name, Ms):  # a clip from a list of bone matrices
    a = bpy.data.actions.new(name); arm.animation_data_create(); arm.animation_data.action = a; last = {}
    for b in arm.pose.bones: b.rotation_mode = 'QUATERNION'
    for f, M in enumerate(Ms):
        for b in J:
            pb = arm.pose.bones[b]; q = PAR[b]; L = (REST[b].inverted() @ M[b]) if not q else ((M[q] @ (REST[q].inverted() @ REST[b])).inverted() @ M[b]); lo, ro, _ = L.decompose()
            if b in last and last[b].dot(ro) < 0: ro = -ro
            last[b] = ro.copy(); pb.rotation_quaternion = ro; pb.location = lo; pb.keyframe_insert('rotation_quaternion', frame=f)
            if b in ('root', 'hips', 'stick', 'armR') or name == 'sim': pb.keyframe_insert('location', frame=f)
    return a

import struct, gzip
if os.environ.get('ASTRO_GEAR'):
    """the same gear as separate pieces, plus the jersey on a hanger, for the locker pictures (render_lockers.cjs). Run: ASTRO_GEAR=1 ASTRO_OUT=/tmp/gear python3 skater.py"""
    os.makedirs(OUT, exist_ok=True)
    def part(K, name, ok, un=None):  # keep the faces whose bones pass ok(); un: undo the arm's rest angle so gloves hang straight down
        q = Kit(); use = {}
        for f, c in zip(K.f, K.c):
            if all(ok(K.w[i]) for i in f) and not c.endswith('|nylon'):
                for i in f:
                    if i not in use: use[i] = len(q.v); q.v.append(K.v[i]); q.w.append(K.w[i])
                q.f.append(tuple(use[i] for i in f)); q.c.append(c)
        if un: sg = 1 if un == 'L' else -1; o = Vector((SX*sg, 0, SZ)); q.v = [tuple(o + AR[un].transposed() @ (Vector(v) - o)) for v in q.v]
        bake(q, name)
    has = lambda *n: (lambda w: any(k in n for k in w))
    for g, t in ((0, 's'), (1, 'g')):
        KH, KC, KS = Kit(), Kit(), Kit(); helmet(KH, g, KC, KS); bake(KH, 'helm_' + t); bake(KC, 'cage_' + t); bake(KS, 'mask_' + t); K = Kit(); stick(K, g); bake(K, 'stick_' + t)
        K = Kit(); legs(K, g); part(K, 'skateL_' + t, has('footL')); part(K, 'skateR_' + t, has('footR')); K = Kit(); fist(K, 1, 'L', True, not g); part(K, 'gloveL_' + t, has('handL', 'foreL'), 'L')
        if g: K = Kit(); goaliekit(K); part(K, 'padL', has('shinL', 'footL', 'thighL')); part(K, 'padR', has('shinR', 'footR', 'thighR')); part(K, 'blocker', has('handL', 'foreL'), 'L'); part(K, 'trapper', has('handR', 'foreR'), 'R')
        else: [(K := Kit(), openglove(K, h), bake(K, nm)) for h, nm in ((-1, 'openL'), (1, 'openR'))]
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'gear.glb'), export_format='GLB', export_skins=False, export_apply=False, export_yup=True, export_animations=False)
    def colliders(g): return [('chest', 'chest', (-.05, .01, 1.5), (-.225, .004, 1.445), .055, .05, 1), ('chest', 'chest', (.05, .01, 1.5), (.225, .004, 1.445), .055, .05, 1), ('chest', 'chest', (0, 0, 1.38), (0, 0, .85), .225, .235, .3), ('chest', 'chest', (0, .012, 1.48), (0, .018, 1.6), .09, .07, .95)]
    M0 = {b: REST[b].copy() for b in J}; M1 = {b: REST[b].copy() for b in J}
    for sg, n in ((1, 'L'), (-1, 'R')):
        o = Vector((SX*sg, 0, SZ)); R = Matrix.Translation(o) @ Matrix.Rotation(math.radians(31)*sg, 4, 'Y') @ Matrix.Translation(-o)
        for b in ('arm', 'fore', 'hand'): M1[b + n] = R @ REST[b + n]
    n = 90; v, F, P = drape(0, [mixM(M0, M1, S(i/30)) for i in range(n)], [(0, 0, -9.81)]*n, [(0, 0, 0)]*n)
    tri = np.array([(f[0], f[1], f[2]) for f in F] + [(f[0], f[2], f[3]) for f in F], np.uint16); N = len(v); b = np.array([N, len(tri), 1, 2], np.uint32).tobytes() + v.astype(np.float32).tobytes() + P[-1].astype(np.float32).tobytes() + np.zeros(2, np.float32).tobytes() + tri.tobytes() + np.zeros(N*3, np.int8).tobytes()
    open(os.path.join(OUT, 'jersey-hang.bin'), 'wb').write(b); print('GEAR OK'); sys.exit()
for g, t in ((0, 's'), (1, 'g')):
    K, KC, KS, KH = Kit(), Kit(), Kit(), Kit(); legs(K, g); helmet(KH, g, KC, KS); stick(K, g); fist(K, 1, 'L', True, not g)
    if g: goaliekit(K)
    else: fist(K, -1, 'R')
    bake(K, 'body_' + t); bake(KH, 'helm_' + t)
    if not g: blob(KC, (-.03, -.112, 1.66), (.021, .006, .0045), WHITE + '|plastic', 'head', (3, 2.6), Matrix.Rotation(.25, 3, 'Y') @ Matrix.Rotation(.45, 3, 'Z'), 18, 10)  # mouthguard hanging out of the corner of his mouth
    bake(KC, 'cage_' + t); bake(KS, 'mask_' + t)
K = Kit(); undershirt(K, 1); bake(K, 'neck_dark'); K = Kit(); undershirt(K, 0); bake(K, 'neck_real'); head()
def pack(name, P, k):
    """principal shapes of the moving cloth: mean + k shapes (8 bit) and one row of weights a frame"""
    n, N, _ = P.shape; X = P.reshape(n, -1).astype(np.float64); mu = X.mean(0); Y = X - mu; w, U = np.linalg.eigh(Y @ Y.T); o = np.argsort(-w)[:k]; U = U[:, o]; B = U.T @ Y; sc = np.abs(B).max(1); q = np.round(B/sc[:, None]*127).astype(np.int8); W = (U*sc/127).astype(np.float32); E = np.abs(mu + W @ q.astype(np.float64) - X).reshape(n, N, 3); print(name, 'shapes', k, 'error mm: mean', round(E.mean()*1000, 2), 'worst', round(E.max()*1000, 1)); return mu.astype(np.float32), q, W
out = {}; clips = {}
for g, t in ((0, 's'), (1, 'g')):
    GOALIE = bool(g); A, GA, WA = timeline([show(f) for f in range(int(DUR*FPS) + 1)], 0); T, GT, WT = timeline([tap(f, 48) for f in range(48)], 0); rest = {b: REST[b].copy() for b in J}; z, o = (0, 0, -9.81), (0, 0, 0); tail = REL + 48 + 48 + 12
    Ms = [mixM(rest, A[0], S(f/(WARM - 12))) for f in range(WARM)] + A + [mixM(A[-1], T[0], S(f/REL)) for f in range(REL)] + T + T + T[:12]
    v, F, P = drape(g, Ms, [z]*WARM + GA + [z]*tail, [o]*WARM + WA + [o]*tail); nA = len(A); sh = P[WARM:WARM + nA]; b0 = WARM + nA + REL + 48; tp = P[b0:b0 + 48].copy(); nx = P[b0 + 48:b0 + 60]
    for i in range(12): k = S((i + .5)/12); tp[i] = nx[i]*(1 - k) + tp[i]*k
    tri = np.array([(f[0], f[1], f[2]) for f in F] + [(f[0], f[2], f[3]) for f in F], np.uint16); out[t] = (v.astype(np.float32), tri, pack('show ' + t, sh[::2], 72), pack('tap ' + t, tp[::2], 10)); clips[t] = (A, T)
for t in 'sg':
    v, tri, sh, tp = out[t]
    for nm, (mu, q, W) in (('jersey-' + t, sh), ('jersey-tap-' + t, tp)): h = np.array([len(v), len(tri), q.shape[0], W.shape[0]], np.uint32); b = h.tobytes() + v.tobytes() + mu.tobytes() + W.tobytes() + tri.tobytes() + q.tobytes(); open(os.path.join(OUT, nm + '.bin'), 'wb').write(b); gzip.GzipFile(os.path.join(OUT, nm + '.bin.gz'), 'wb', 9, mtime=0).write(b); print(nm, len(b)//1024, 'KB ->', os.path.getsize(os.path.join(OUT, nm + '.bin.gz'))//1024)
def travel(ms, fr): return [{b: Matrix.Translation((r[1][0], r[1][1], 0)) @ m for b, m in M.items()} for M, r in zip(ms, fr)]
bpy.context.scene.render.fps = FPS
for t in 'sg':  # his own clip for each kit: the goalie's stick is shorter, so his hands ride lower
    GOALIE = t == 'g'; A, T = clips[t]
    for nm, ms in (('show_' + t, travel(A, [show(f) for f in range(len(A))])), ('tap_' + t, T + T[:1])): a = record(nm, ms); tr = arm.animation_data.nla_tracks.new(); tr.name = nm; tr.strips.new(nm, 0, a); arm.animation_data.action = None
[setattr(b, 'location', (0, 0, 0)) or setattr(b, 'rotation_quaternion', (1, 0, 0, 0)) for b in arm.pose.bones]
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'skater.glb'), export_format='GLB', export_animation_mode='NLA_TRACKS', export_skins=True, export_yup=True, export_force_sampling=True, export_optimize_animation_size=True, export_def_bones=False, export_texcoords=True, export_normals=True)
print('SKATER OK', sum(len(o.data.vertices) for o in bpy.data.objects if o.type == 'MESH'), os.path.getsize(os.path.join(OUT, 'skater.glb'))//1024, 'KB')

