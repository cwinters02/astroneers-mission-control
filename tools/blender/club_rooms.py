# Astroneers set 5 (Blender): trophy room alcove, player locker pieces.
#   niche      lit alcove one trophy stands in       lockerframe   locker front (see-through middle)
#   jersey     club jersey on a hanger, back view    helmet, gmask, skates, gloves, pads, stick   gear
# Run:  pip install bpy && ASTRO_OUT=/tmp/set python3 tools/blender/club_rooms.py, then render_set.cjs
import os
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'club_set.py')).read()
_src = _src.replace('os.path.abspath(__file__)', repr(os.path.abspath(__file__)))
exec(_src[:_src.index('# ---------------------------------------------------------------- goal net')])

# ---- alcove: 2.0 wide x 2.2 tall
reset(); WD, WL, BK = mat('wood', '#7a4526'), mat('woodl', '#a5683a'), mat('back', '#22335f')
box('back_light', 2.0, .1, 2.3, BK, (0, .75, 1.1))
plate('beam_light', [(-.22, 2.1), (.22, 2.1), (.86, .1), (-.86, .1)], .02, mat('beam', '#3b5590', 1.0), (0, .66, 0)); plate('beam2_light', [(-.14, 2.1), (.14, 2.1), (.5, .1), (-.5, .1)], .02, mat('beam2', '#5a78b8', 1.0), (0, .63, 0))
for sx in (-1, 1): bevelbox('side', .16, 1.0, 2.36, WD, (sx*1.0, .3, 1.1), .03)
bevelbox('topb', 2.16, 1.0, .16, WD, (0, .3, 2.24), .03); bevelbox('shelf', 2.2, 1.24, .17, WL, (0, .2, 0), .04); box('shelfedge_light', 2.2, .03, .05, mat('brass', GOLD), (0, -.43, .02))
turn('lampcan', [(0, 0), (.2, 0), (.14, .14), (0, .14)], mat('ink', INKC), (0, .2, 2.02)); turn('bulb_light', [(0, -.03), (.16, -.02), (.16, .02), (0, .02)], mat('bulb', '#fff2c4', 2.0), (0, .2, 2.02))
export('niche.glb')

# ---- locker front: 3.0 wide x 3.7 tall, open in the middle
reset(); ST, SD, RR, CR = mat('steel', '#2f5a96'), mat('steeld', '#1d3a68'), mat('red', REDC), mat('cream', CRM)
for sx in (-1, 1):
    bevelbox('post', .2, .5, 3.7, ST, (sx*1.5, 0, 1.85), .04); bevelbox('postin', .07, .4, 3.5, SD, (sx*1.38, .05, 1.85), .02)
    for z in (.7, 2.9): bevelbox('hinge', .12, .1, .3, mat('hin', '#aab4cc'), (sx*1.5, -.28, z), .02)
bevelbox('head', 3.24, .56, .5, ST, (0, 0, 3.72), .05); bevelbox('sign', 2.3, .1, .36, CR, (0, -.3, 3.72), .04); bevelbox('signin_light', 2.16, .1, .25, mat('navy', INKC), (0, -.33, 3.72), .03)
bevelbox('headtrim', 3.3, .6, .08, RR, (0, 0, 3.46), .02)
bevelbox('bench', 3.5, 1.0, .2, mat('wood', '#c98a4a'), (0, -.25, .02), .05); box('benchline', 3.3, .02, .03, mat('wd', '#8a5428'), (0, -.76, .04))
bevelbox('shelfl', 2.8, .5, .09, ST, (0, .1, 2.72), .02); box('shelftrim_light', 2.8, .02, .035, mat('br', GOLD), (0, -.16, 2.72))
export('lockerframe.glb')

# ---- jersey, back view (numbers go on in the page)
reset(); JB, JR, JC, JN = mat('jb', '#2f6fb0'), mat('jr', REDC), mat('jc', CRM), mat('jn', INKC)
plate('torso', [(-.62, .02), (.62, .02), (.66, .8), (.62, 1.5), (.36, 1.72), (-.36, 1.72), (-.62, 1.5), (-.66, .8)], .26, JB)
for sx in (-1, 1):
    plate('sleeve', [(sx*x, z) for x, z in ((.5, 1.62), (.74, 1.5), (1.12, .72), (.84, .56), (.58, 1.05))], .24, JB); plate('cuff', [(sx*x, z) for x, z in ((1.04, .89), (1.12, .72), (.84, .56), (.745, .74))], .27, JR); plate('cuffc_light', [(sx*x, z) for x, z in ((.995, .985), (1.04, .89), (.745, .74), (.7, .83))], .275, JC)
plate('hem', [(-.625, .02), (.625, .02), (.635, .2), (-.635, .2)], .29, JR); plate('hemc_light', [(-.635, .2), (.635, .2), (.645, .31), (-.645, .31)], .295, JC); plate('yoke', [(-.62, 1.48), (.62, 1.48), (.36, 1.725), (-.36, 1.725)], .28, JR); plate('yokec_light', [(-.622, 1.42), (.622, 1.42), (.62, 1.48), (-.62, 1.48)], .285, JC)
plate('collar', [(-.24, 1.66), (.24, 1.66), (.2, 1.78), (-.2, 1.78)], .2, JN)
tube('hanger', [(0, .0, 1.76), (0, 0, 1.98), (.09, 0, 2.08), (.03, 0, 2.18), (-.07, 0, 2.14)], [.028]*5, mat('hg', '#aab4cc'), 10); export('jersey.glb')

# ---- gear
reset(); HB = mat('hb', '#5fa3dc'); INK = mat('ink', INKC); CR = mat('c', CRM); RR = mat('r', REDC)
sphere('shell', .6, HB, (0, .05, .62), 40, (.94, 1.08, .94)); box('cut', 1.4, 1.5, .5, mat('no', '#0b1230'), (0, 0, -.2)).hide_set(True); bpy.data.objects.remove(bpy.data.objects['cut'])
sphere('facehole', .46, INK, (0, -.3, .44), 32, (.9, .86, .9)); plate('stripe', [(-.09, 0), (.09, 0), (.09, .4), (-.09, .4)], .2, RR, (0, -.4, .8))
for x in (-.22, 0, .22): tube('cagebar', [(x, -.62, .72), (x*1.05, -.76, .46), (x*.9, -.64, .18)], [.024]*3, CR, 8)
for z in (.3, .5, .68): tube('cagebar', [(-.38, -.5, z), (-.2, -.72, z), (0, -.76, z), (.2, -.72, z), (.38, -.5, z)], [.024]*5, CR, 8)
for sx in (-1, 1): rot(disc('earpiece', .14, .08, CR, (sx*.56, 0, .5)), 0, 90)
export('helmet.glb')
reset(); G = mat('g', CRM); INK = mat('ink', INKC); RR = mat('r', REDC); HB = mat('hb', '#2f6fb0')
sphere('mask', .62, G, (0, 0, .66), 44, (.92, .95, 1.1)); sphere('face', .47, INK, (0, -.25, .64), 32, (.86, .8, .84))
for sx in (-1, 1): plate('flash', [(sx*x, z) for x, z in ((.16, 1.2), (.44, 1.0), (.5, .74), (.3, .98))], .2, HB, (0, -.36, 0)); plate('flashr', [(sx*x, z) for x, z in ((.2, .2), (.42, .34), (.46, .1), (.3, .06))], .2, RR, (0, -.38, 0))
for x in (-.2, 0, .2): tube('cagebar', [(x, -.56, .98), (x*1.05, -.68, .64), (x*.9, -.56, .32)], [.026]*3, G, 8)
for z in (.46, .64, .82): tube('cagebar', [(-.36, -.46, z), (-.18, -.63, z), (0, -.68, z), (.18, -.63, z), (.36, -.46, z)], [.026]*5, G, 8)
export('gmask.glb')
reset(); INK = mat('ink', '#1d2747'); CR = mat('c', CRM); RR = mat('r', REDC); SV = mat('s', '#c3cbdb')
for dx, dy in ((-.34, 0), (.34, -.1)):
    bevelbox('bootfoot', .34, .92, .3, INK, (dx, dy, .4), .1); bevelbox('bootleg', .34, .42, .62, INK, (dx, dy + .24, .72), .1); bevelbox('tongue', .22, .12, .4, RR, (dx, dy - .02, .86), .05); bevelbox('holder', .16, .8, .14, CR, (dx, dy, .2), .03); bevelbox('blade', .05, .96, .1, SV, (dx, dy, .1), .02)
    for k in range(3): box('lace_light', .24, .03, .035, CR, (dx, dy - .1 - k*.09, .56 + .0*k))
export('skates.glb')
reset(); W_ = mat('w', CRM); RR = mat('r', REDC); HB = mat('hb', '#2f6fb0'); INK = mat('ink', INKC)
for sx in (-1, 1):
    bevelbox('pad', .52, .26, 1.7, W_, (sx*.32, 0, .9), .1); bevelbox('padtop', .54, .3, .3, HB, (sx*.32, -.02, 1.55), .06); bevelbox('padknee', .54, .3, .3, RR, (sx*.32, -.02, 1.02), .06); bevelbox('padtoe', .54, .34, .24, HB, (sx*.32, -.03, .14), .06)
export('pads.glb')
reset(); [None for _ in hstick((0, 0, 3.1), (0, 0, .2), (-1, 0, .05), mat('w', '#f3eed2'), mat('t', INKC), .055)]; export('stick.glb')
print('ASTRO ALL DONE')

# ---- championship rings (one stone colour per cup) and the empty ring box
import math as _m
for nm, gem, gl in (('blue', '#2f6fe4', '#7fb2ff'), ('red', '#d92f3c', '#ff8a8f'), ('cream', '#e9f2ff', '#ffffff')):
    reset(); G, GD, GM, GL, DI = mat('gold', '#e6b23c'), mat('goldd', '#a8741c'), mat('gem', gem), mat('gemlt', gl, 1.0), mat('dia', '#eef4ff')
    hoop = [(_m.sin(a)*.62, .12, .52 - _m.cos(a)*.62) for a in [i*_m.tau/40 for i in range(41)]]
    tube('band', hoop, [.12]*41, G, 12)
    plate('shoulder', [(-.62, .72), (.62, .72), (.5, 1.28), (-.5, 1.28)], .3, GD, (0, .05, 0))
    oct_ = lambda r, k=8, o=_m.pi/8: [(_m.cos(o + i*_m.tau/k)*r, 1.05 + _m.sin(o + i*_m.tau/k)*r) for i in range(k)]
    plate('crown', oct_(.62), .3, G, (0, -.12, 0)); plate('bezel', oct_(.5), .34, GD, (0, -.15, 0)); plate('stone', oct_(.45), .38, GM, (0, -.17, 0))
    star = [(_m.sin(i*_m.pi/5)*(.3 if i % 2 == 0 else .13), 1.05 + _m.cos(i*_m.pi/5)*(.3 if i % 2 == 0 else .13)) for i in range(10)]
    plate('star_light', star, .42, mat('starg', '#f7d774', 1.0), (0, -.19, 0))
    for i in range(12):
        a = i*_m.tau/12; sphere('dia_light', .05, DI, (_m.cos(a)*.555, -.3, 1.05 + _m.sin(a)*.555), 12)
    plate('facet_light', [(-.36, 1.2), (-.18, 1.38), (-.12, 1.32), (-.3, 1.14)], .43, GL, (0, -.19, 0))
    export('ring_%s.glb' % nm)
reset(); BX, VL, VD = mat('bx', '#1d2f66'), mat('vel', '#b52733'), mat('veld', '#7c1822')
bevelbox('base', 1.7, 1.1, .55, BX, (0, 0, .28), .08); bevelbox('cush', 1.46, .9, .2, VL, (0, -.02, .56), .08); bevelbox('slot', .8, .16, .1, VD, (0, -.05, .66), .03)
bevelbox('lid', 1.7, .3, 1.15, BX, (0, .62, 1.05), .08); bevelbox('lidin', 1.46, .1, .92, VL, (0, .43, 1.05), .06); box('trim_light', 1.72, .03, .05, mat('g', GOLD), (0, -.56, .5))
export('ringbox.glb')
