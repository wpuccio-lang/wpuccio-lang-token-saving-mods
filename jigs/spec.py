"""Box jigs for the chopstick case line (Sashi, Inro, Kumiko).
One spec drives the Fusion build (real jigs + reference parts) and the three.js animations.
Units: inches. Planes: 'z' (u,v)=(x,y) extrude +z; 'y' (u,v)=(x,z) extrude +y; 'x' (u,v)=(y,z) extrude +x.
"""
import json, math

S2 = math.sqrt(2)
L, W, T = 10.5, 2.375, 5/16          # case footprint and wall
HX, HY = L/2, W/2

COL = dict(ply='#c9bc9c', maple='#9c6b3c', oak='#b8894f', ash='#f1e4c3', cherry='#a5542f',
           walnut='#5b3a27', steel='#a9aeb4', dark='#4d5258', brass='#c9a24a', table='#8d9297',
           alu='#c3c8cd', blue='#2e4d73', red='#a33a2c')

def rect(x0, y0, x1, y1): return {'poly': [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]}
def rrect(cx, cy, w, h, r): return {'rrect': [cx, cy, w, h, r]}
def circ(cx, cy, r): return {'circle': [cx, cy, r]}
def poly(pts): return {'poly': [list(p) for p in pts]}
def S(plane, off, depth, shape):
    if depth < 0: off, depth = off + depth, -depth
    return {'plane': plane, 'off': off, 'depth': depth, 'shape': shape}
def box(x0, y0, z0, x1, y1, z1): return S('z', z0, z1 - z0, rect(x0, y0, x1, y1))
def cyl_z(cx, cy, r, z0, z1): return S('z', z0, z1 - z0, circ(cx, cy, r))
def cyl_y(cx, cz, r, y0, y1): return S('y', y0, y1 - y0, circ(cx, cz, r))

def part(name, color, ops, ref=False, anim_only=False, fusion=True, xform=None, note=''):
    """ops: list of ('add'|'cut', solid). First must be add."""
    return dict(name=name, color=COL.get(color, color), ops=[[o, s] for o, s in ops], ref=ref,
                animOnly=anim_only, fusion=fusion and not anim_only, xform=xform, note=note)

def Rz(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [[c, -s, 0], [s, c, 0], [0, 0, 1]]
def Rx(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [[1, 0, 0], [0, c, -s], [0, s, c]]
def XF(m=None, t=(0, 0, 0)): return {'m': m or [[1, 0, 0], [0, 1, 0], [0, 0, 1]], 't': list(t)}

def offset_part(p, dx=0, dy=0, dz=0):
    """Return a copy translated (applied after any xform)."""
    q = json.loads(json.dumps(p))
    xf = q['xform'] or XF()
    xf['t'] = [xf['t'][0] + dx, xf['t'][1] + dy, xf['t'][2] + dz]
    q['xform'] = xf
    return q

# ---------- shared reference parts ----------
def sashi_case(prefix='Sashi'):
    """Sashi case in ash, upright, centred on the origin."""
    ps = []
    for sy, nm in ((1, 'back'), (-1, 'front')):
        y0, y1 = sorted((sy * (HY - T), sy * HY))
        rab = sorted((sy * (HY - T), sy * (HY - T + 1/8)))
        ps.append(part(f'{prefix} side, {nm}', 'ash', [('add', box(-HX, y0, 0, HX, y1, 1.5)),
                    ('cut', box(-HX - .1, rab[0], -.1, HX + .1, rab[1], .25))], ref=True))
    ps.append(part(f'{prefix} closed end', 'ash', [('add', box(-HX, -(HY - T), .25, -HX + T, HY - T, 1.5))], ref=True))
    ps.append(part(f'{prefix} open end', 'ash', [('add', box(HX - T, -(HY - T), .25, HX, HY - T, 1.25))], ref=True))
    ps.append(part(f'{prefix} bottom', 'ash', [('add', box(-HX, -(HY - T + 1/8), 0, HX, HY - T + 1/8, .25))], ref=True))
    return ps

def table_slab(x0, y0, x1, y1, cuts=()):
    return part('Saw / router table (for the animation)', 'table',
                [('add', box(x0, y0, -1.0, x1, y1, 0))] + [('cut', c) for c in cuts], anim_only=True)

def block_plane(name, x0, on_side=True, zsole=0.0, yc=0.0):
    """Block plane, 6 1/2 long, 2 wide sole. on_side: sole faces +y at y=-2 (shooting board)."""
    if on_side:
        sole = box(x0, -2.25, 0, x0 + 6.5, -2.0, 2.0)
        body = S('z', 0.2, 1.6, poly([(x0 + .3, -2.25), (x0 + 6.2, -2.25), (x0 + 5.2, -3.8), (x0 + 1.4, -4.0)]))
    else:
        sole = box(x0, yc - 1.0, zsole, x0 + 6.5, yc + 1.0, zsole + .25)
        body = S('y', yc - .8, 1.6, poly([(x0 + .3, zsole + .25), (x0 + 6.2, zsole + .25), (x0 + 5.2, zsole + 1.8), (x0 + 1.4, zsole + 2.0)]))
    return [part(name + ' sole', 'steel', [('add', sole)], anim_only=True),
            part(name + ' body', 'blue', [('add', body)], anim_only=True)]

def ease_keys(points):
    return [{'t': t, 'p': list(p), **({'a': a} if a is not None else {})} for t, p, a in points]

# =====================================================================
# 1. GLUE-UP SQUARING FRAME
# =====================================================================
def glueup():
    ps = []
    base = part('Base, 3/4 ply', 'ply', [('add', S('z', -0.719, 0.719, rrect(0.5, -0.5, 14, 5.5, .25)))] +
                [('cut', cyl_z(sx * HX, sy * HY, .25, -1, .1)) for sx in (-1, 1) for sy in (-1, 1)],
                note='Relief holes at the four case corners let squeeze-out drop free.')
    ps.append(base)
    ps.append(part('Fixed fence, back (long side)', 'oak', [('add', box(-5.0, HY, 0, 5.5, HY + .75, 1.25))]))
    ps.append(part('Fixed fence, end', 'oak', [('add', box(-6.0, -1.5, 0, -HX, HY - .25, 1.25))]))
    ps.append(part('Caul, front', 'maple', [('add', box(-4.75, -HY - .5, 0, 4.75, -HY, 1.25))]))
    ps.append(part('Caul, end', 'maple', [('add', box(HX, -1.0, 0, HX + .5, 1.0, 1.25))]))
    yc = -HY - .5                                   # front caul back face
    def ysl(x, xc): return yc - .875 + (x - (xc - 2)) / 8
    for i, xc in enumerate((-3.0, 3.0)):
        ps.append(part(f'Cleat, front {i+1}', 'oak', [('add', S('z', 0, .75, poly(
            [(xc - 2, -3.0), (xc + 2, -3.0), (xc + 2, ysl(xc + 2, xc)), (xc - 2, ysl(xc - 2, xc))])))]))
        ps.append(part(f'Wedge, front {i+1}', 'maple', [('add', S('z', 0, .75, poly(
            [(xc - 2.5, yc), (xc + 1.75, yc), (xc + 1.75, ysl(xc + 1.75, xc)), (xc - 2.5, ysl(xc - 2.5, xc))])))]))
    xe = HX + .5                                    # end caul back face
    def xsl(y): return xe + .875 - (y + 2) / 8
    ps.append(part('Cleat, end', 'oak', [('add', S('z', 0, .75, poly([(xsl(-2), -2), (7.25, -2), (7.25, 2), (xsl(2), 2)])))]))
    ps.append(part('Wedge, end', 'maple', [('add', S('z', 0, .75, poly([(xe, -2.5), (xe, 1.75), (xsl(1.75), 1.75), (xsl(-2.5), -2.5)])))]))
    case = sashi_case()
    ps += case
    # animation
    cn = [p['name'] for p in case]
    tracks = [
        {'parts': cn, 'keys': ease_keys([(0, (0, 0, 3), None), (0.6, (0, 0, 3), None), (2.6, (0, 0, 0), None)])},
        {'parts': ['Caul, front'], 'keys': ease_keys([(0, (0, -.125, 0), None), (3.6, (0, -.125, 0), None), (5.2, (0, 0, 0), None)])},
        {'parts': ['Wedge, front 1', 'Wedge, front 2'], 'keys': ease_keys([(0, (-1, -.125, 0), None), (3.6, (-1, -.125, 0), None), (5.2, (0, 0, 0), None)])},
        {'parts': ['Caul, end'], 'keys': ease_keys([(0, (.125, 0, 0), None), (5.8, (.125, 0, 0), None), (7.2, (0, 0, 0), None)])},
        {'parts': ['Wedge, end'], 'keys': ease_keys([(0, (.125, -1, 0), None), (5.8, (.125, -1, 0), None), (7.2, (0, 0, 0), None)])},
    ]
    anim = dict(duration=11, tracks=tracks,
                cam=[{'t': 0, 'pos': [-9, -14, 11], 'target': [0.5, -0.3, 0.4]}, {'t': 11, 'pos': [6, -15, 10], 'target': [0.5, -0.3, 0.4]}],
                captions=[[0, 2.8, 'Glue-up frame: one jig for all three cases (same 10 1/2 x 2 3/8 footprint)'],
                          [2.8, 5.5, 'Case against the two fixed fences, then tap the front wedges'],
                          [5.5, 8, 'Then the end wedge: every joint closes, the case is pulled square'],
                          [8, 11, 'Corner holes let squeeze-out fall clear. Check diagonals, wax the jig']])
    return dict(key='glueup', title='Glue-up squaring frame (all three cases)', parts=ps, anim=anim)

# =====================================================================
# 2. SHOOTING BOARD WITH DONKEY-EAR RAMP
# =====================================================================
def shooting_parts(anim_only=False, prefix=''):
    ps = [part(prefix + 'Base, 3/4 ply', 'ply', [('add', S('z', -0.75, 0.75, rrect(10, 0, 20, 9.25, .25)))], anim_only=anim_only),
          part(prefix + 'Bed, 3/4 ply', 'ply', [('add', box(0, -2.0, 0, 20, 4.625, .75))], anim_only=anim_only),
          part(prefix + 'Fence, 90 deg', 'oak', [('add', box(16, -2.0, .75, 17, 4.625, 2.25))], anim_only=anim_only)]
    return ps

def shooting():
    ps = shooting_parts()
    ps.append(part('Donkey-ear ramp, 45 deg (removable)', 'oak',
                   [('add', S('x', 12.75, 3.25, poly([(-1.96875, .75), (3.03125, .75), (3.03125, 5.75)])))],
                   note='5 in legs: carries 7 in of the 10 1/2 Inro side. Toe 1/32 short of the bed edge.'))
    # scene 1: Sashi end square
    end_piece = part('Workpiece: Sashi closed end (ash)', 'ash', [('add', box(14.75, -2.03, .75, 16, -.78, .75 + T))], ref=True, fusion=False)
    # scene 2: Inro side, pre-mitered, on the ramp
    Lm = 10.5
    prof = poly([(-0.03, 0), (Lm, 0), (Lm - T, T), (T - 0.03, T)])
    inro = part('Workpiece: Inro side (cherry)', 'cherry', [('add', S('x', 14.25, 1.75, prof))], ref=True,
                xform=XF(Rx(45), (0, -2.0, .75)))
    ps += [end_piece, inro]
    ps += block_plane('Block plane', 2.0)
    pl = ['Block plane sole', 'Block plane body']
    ramp = 'Donkey-ear ramp, 45 deg (removable)'
    tracks = [
        {'parts': [ramp], 'vis': [[0, False], [5.9, True]]},
        {'parts': [inro['name']], 'vis': [[0, False], [6.9, True]]},
        {'parts': [end_piece['name']], 'vis': [[0, True], [6.2, False]]},
        {'parts': [ramp], 'keys': ease_keys([(0, (0, 0, 6), None), (6.0, (0, 0, 6), None), (7.0, (0, 0, 0), None)])},
        {'parts': [end_piece['name']], 'keys': ease_keys([(0, (0, 0, 0), None), (5.6, (0, 0, 0), None), (6.2, (0, 4, 4), None)])},
        {'parts': [inro['name']], 'keys': ease_keys([(0, (0, 2, 9), None), (7.0, (0, 2, 9), None), (8.2, (0, 0, 0), None)])},
        {'parts': pl, 'keys': ease_keys([(0, (0, 0, 0), None), (0.8, (0, 0, 0), None), (2.4, (10.5, 0, 0), None), (3.0, (10.5, -.4, 0), None),
                                         (3.6, (0, -.4, 0), None), (3.9, (0, 0, 0), None), (5.2, (10.5, 0, 0), None),
                                         (8.6, (0, 0, 0), None), (10.2, (10.5, 0, 0), None), (10.8, (10.5, -.4, 0), None),
                                         (11.4, (0, -.4, 0), None), (11.7, (0, 0, 0), None), (13.0, (10.5, 0, 0), None)])},
    ]
    anim = dict(duration=14.5, tracks=tracks,
                cam=[{'t': 0, 'pos': [6, -13, 9], 'target': [13, -1, 1]}, {'t': 6.5, 'pos': [6, -21, 16], 'target': [13.5, 1, 3.8]},
                     {'t': 14.5, 'pos': [8, -20, 17], 'target': [14, 1.5, 4.2]}],
                captions=[[0, 6, 'Shooting board: plane on its side trues every end square and to exact length'],
                          [6, 9, 'Drop in the 45 deg donkey-ear ramp for the Inro miters'],
                          [9, 14.5, 'A few strokes and the miter is dead on: no gaps for the keys to hide']])
    return dict(key='shooting', title='Shooting board with 45 deg donkey-ear ramp', parts=ps, anim=anim)

# =====================================================================
# 3. KEYED-MITER SPLINE CRADLE (Inro)
# =====================================================================
ZT = 1.0          # V trough height above the saw table
YB = -1.5625      # back plate face: blade centre is 1 9/16 from it (lid key height)
def spline():
    ps = []
    kerf = box(-20, -1/16, -0.2, 20, 1/16, ZT + .25)
    ps.append(part('Carriage base, 1/2 ply', 'ply', [('add', box(-9.75, -2.875, 0, 4.5, 1.75, .5)), ('cut', kerf)],
                   note='Edge at y=-2 7/8 rides the rip fence. Kerf runs through it.'))
    vprof = poly([(-5.25, .5), (3, .5), (3, 3), (2, 3), (0, ZT), (-4.5, 5.5), (-5.25, 5.5)])
    ps.append(part('V cradle, 90 deg', 'oak', [('add', S('y', YB, 1.75 - YB, vprof)), ('cut', kerf)],
                   note='Trough 1 in above the table; blade set 1/4 in above the trough. Long wing carries the 10 1/2 side.'))
    ps.append(part('Back plate (case bottom stop)', 'ply', [('add', box(-5.25, YB - .75, .5, 3, YB, 5.5))]))
    ps.append(part('Handle', 'oak', [('add', box(-.5, YB - .75, 5.5, .5, YB, 6.75))]))
    ps.append(part('Blade guard block', 'oak', [('add', box(-9.75, -1.0, .5, -5.25, 1.0, 2.0)), ('cut', kerf)],
                   note='4 1/2 long: at the stop the whole exposed arc of a 10 in blade is inside the cradle and this block.'))
    def diamond(th):
        d = 1.5 / S2
        return S('y', YB, th, poly([(0, ZT), (d, ZT + d), (0, ZT + 2 * d), (-d, ZT + d)]))
    B1, B2 = (-6, 5.5, -1.0), (-3, 5.5, -1.0)       # parked on the table beside the carriage
    ps.append(part('Spacer 3/4 (middle key)', 'maple', [('add', diamond(.75))], xform=XF(None, B1)))
    ps.append(part('Spacer 1 1/8 (low key)', 'maple', [('add', diamond(1.125))], xform=XF(None, B2)))
    # Inro closed box, corner down in the V. local: a=long side, b=end, c=height
    M = [[-1 / S2, 1 / S2, 0], [0, 0, 1], [1 / S2, 1 / S2, 0]]
    k = 0.25 * S2 + 0.05
    def slot(h):  # local key slot at height h (centre), 1/8 thick, 1/4 deep
        return S('z', h - 1/16, 1/8, poly([(-.05, -.05), (k, -.05), (-.05, k)]))
    heights = [1.5625, 0.8125, 0.4375]
    names = []
    for v in range(4):
        ops = [('add', box(0, 0, 0, L, W, 1.75))] + [('cut', slot(h)) for h in heights[:v]]
        nm = f'Workpiece: Inro closed case (cherry), {v} slots'
        names.append(nm)
        ps.append(part(nm, 'cherry', ops, ref=True, fusion=(v == 0), xform=XF(M, (0, YB, ZT))))
    ps.append(table_slab(-14, -8, 14, 8, [box(-6, -.25, -1.1, 6, .25, .1)]))
    ps.append(part('Rip fence', 'alu', [('add', box(-14, -4.375, 0, 14, -2.875, 2.5))], anim_only=True))
    ps.append(part('Saw blade, 1/8 kerf', 'steel', [('add', S('y', -1/16, 1/8, circ(0, ZT + .25 - 5, 5)))], anim_only=True))
    carriage = ['Carriage base, 1/2 ply', 'V cradle, 90 deg', 'Back plate (case bottom stop)', 'Handle', 'Blade guard block']
    sp1, sp2 = 'Spacer 3/4 (middle key)', 'Spacer 1 1/8 (low key)'
    t1, t2, t3 = 1.6, 7.0, 12.8
    X0, X1 = -4.0, 6.5     # start clear of the blade; stop with the blade in the guard block
    xs = [(0, X0)]
    for t0 in (t1, t2, t3):
        xs += [(t0, X0), (t0 + 2.2, X1), (t0 + 2.6, X1), (t0 + 3.6, X0)]
    def follow(ta, tb, d=(0, 0, 0)):
        return [(t, (x + d[0], d[1], d[2]), None) for t, x in xs if ta <= t <= tb]
    tracks = [{'parts': carriage, 'keys': ease_keys([(t, (x, 0, 0), None) for t, x in xs])}]
    ck = [(0, (X0, 0, 4), None), (1.2, (X0, 0, 0), None)] + follow(t1, t1 + 3.6) + \
         [(5.4, (X0, 0, 0), None), (5.7, (X0, 0, 6), None), (6.3, (X0, .75, 6), None), (6.8, (X0, .75, 0), None)] + \
         follow(t2, t2 + 3.6, (0, .75, 0)) + \
         [(10.8, (X0, .75, 0), None), (11.1, (X0, .75, 6), None), (12.1, (X0, 1.125, 6), None), (12.6, (X0, 1.125, 0), None)] + \
         follow(t3, t3 + 3.6, (0, 1.125, 0))
    tracks.append({'parts': names, 'keys': ease_keys(ck)})
    def inV(B, xc): return (xc - B[0], -B[1], -B[2])
    def up(B, xc): return (xc - B[0], -B[1], -B[2] + 2.5)
    k1 = [(0, (0, 0, 0), None), (5.7, (0, 0, 0), None), (5.9, (0, 0, 3.5), None), (6.1, up(B1, X0), None), (6.3, inV(B1, X0), None)] + \
         [(t, inV(B1, x), None) for t, x in xs if t2 <= t <= t2 + 3.6] + \
         [(10.8, inV(B1, X0), None), (11.15, up(B1, X0), None), (11.35, (0, 0, 3.5), None), (11.5, (0, 0, 0), None)]
    k2 = [(0, (0, 0, 0), None), (11.5, (0, 0, 0), None), (11.7, (0, 0, 3.5), None), (11.9, up(B2, X0), None), (12.1, inV(B2, X0), None)] + \
         [(t, inV(B2, x), None) for t, x in xs if t3 <= t <= t3 + 3.6]
    tracks.append({'parts': [sp1], 'keys': ease_keys(k1)})
    tracks.append({'parts': [sp2], 'keys': ease_keys(k2)})
    cross = [t1 + 1.1, t2 + 1.1, t3 + 1.1]
    tracks += [{'parts': [names[0]], 'vis': [[0, True], [cross[0], False]]},
               {'parts': [names[1]], 'vis': [[0, False], [cross[0], True], [cross[1], False]]},
               {'parts': [names[2]], 'vis': [[0, False], [cross[1], True], [cross[2], False]]},
               {'parts': [names[3]], 'vis': [[0, False], [cross[2], True]]}]
    # finale: the finished Inro on the table beside the jig, 12 maple keys planed flush
    FX, FY = 1.0, 3.5
    kl = 0.25 * S2
    tri = {(0, 0): [(0, 0), (kl, 0), (0, kl)], (L, 0): [(L, 0), (L, kl), (L - kl, 0)],
           (L, W): [(L, W), (L - kl, W), (L, W - kl)], (0, W): [(0, W), (0, W - kl), (kl, W)]}
    fin_ops = [('add', box(FX, FY, 0, FX + L, FY + W, 1.75))]
    key_ops = []
    for c, pts in tri.items():
        P = [(FX + x, FY + y) for x, y in pts]
        for h in heights:
            fin_ops.append(('cut', S('z', h - 1/16, 1/8, poly(P))))
            key_ops.append(('add', S('z', h - 1/16, 1/8, poly(P))))
    ps.append(part('Finished Inro case (cherry)', 'cherry', fin_ops, anim_only=True))
    ps.append(part('Finished Inro keys (maple)', '#efe0bd', key_ops, anim_only=True))
    T4 = t3 + 3.8
    tracks.append({'parts': ['Finished Inro case (cherry)', 'Finished Inro keys (maple)'], 'vis': [[0, False], [T4, True]]})
    tracks.append({'parts': ['Saw blade, 1/8 kerf'], 'vis': [[0, True], [T4, False]]})   # blade lowered after the last cut
    anim = dict(duration=23.5, tracks=tracks,
                cam=[{'t': 0, 'pos': [-18, 17, 17], 'target': [-1, 0, 4.0]}, {'t': T4, 'pos': [-8.6, 20.7, 13.2], 'target': [.9, 0, 3.6]},
                     {'t': T4 + 2.4, 'pos': [11, 17, 10], 'target': [FX + L / 2, FY + W / 2, .9]},
                     {'t': 23.5, 'pos': [16, 14.5, 8.5], 'target': [FX + L / 2, FY + W / 2, .9]}],
                captions=[[0, 1.6, 'Keyed-miter cradle: the glued Inro case rides corner-down past the blade'],
                          [1.6, 5.5, 'Bottom against the back plate: top key slot (lid), 1/4 deep'],
                          [5.5, 10.9, 'Drop in the 3/4 spacer: middle slot'],
                          [10.9, T4, '1 1/8 spacer: low slot. Fence never moves, so all 12 slots match'],
                          [T4, 23.5, 'Finished: 12 maple keys glued in and planed flush on every corner']])
    return dict(key='spline', title='Keyed-miter spline cradle (Inro)', parts=ps, anim=anim)

# =====================================================================
# 4. BOX-JOINT SLED (Kumiko, 1/4 fingers)
# =====================================================================
YBIT = 1.25
def boxjoint():
    ps = []
    bitpath = box(-1/8, -.375, -0.1, 1/8, 2.1, .5 + 5/16)
    ps.append(part('Sled base, 1/2 ply', 'ply', [('add', box(-6, -3, 0, 6, 2, .5)), ('cut', bitpath)]))
    ps.append(part('Runner (miter slot), hardwood', 'oak', [('add', box(-4.875, -3, -.375, -4.125, 2, 0))]))
    ps.append(part('Fence, 3/4 ply', 'ply', [('add', box(-6, -.75, .5, 6, 0, 4.5)), ('cut', bitpath)],
                   note='Workpiece in front, fence behind: the bit exits into the fence, no tear-out.'))
    ps.append(part('Index key 1/4 x 5/16, hardwood', 'maple', [('add', box(.375, 0, .5, .625, .75, .5 + 5/16))]))
    ps.append(part('Handle block', 'oak', [('add', box(-5.6, -2.8, .5, -4.6, -1.0, 2.25))]))
    ps.append(part('Spacer stick 1/4 (end pieces)', 'maple', [('add', box(1/8, 0, .5, 3/8, T, 3.0))]))
    # Kumiko end, standing, edge at x=1/8 for the first (spacer) pass
    def kend(nslots):
        ops = [('add', box(-.875, 0, .5, .125, T, .5 + W))]
        if nslots >= 1: ops.append(('cut', box(-1/8, -.1, .4, 1/8, T + .1, .5 + T)))
        if nslots >= 2: ops.append(('cut', box(-.625, -.1, .4, -.375, T + .1, .5 + T)))
        return ops
    kn = [f'Workpiece: Kumiko end (walnut), {n} slots' for n in range(3)]
    for n in range(3):
        ps.append(part(kn[n], 'walnut', kend(n), ref=True, fusion=(n == 0)))
    ps.append(table_slab(-10, -6, 10, 6, [box(-4.9, -6.1, -.4, -4.1, 6.1, .1), cyl_z(0, YBIT, .6, -1.1, .1)]))
    ps.append(part('Router bit, 1/4 spiral', 'steel', [('add', cyl_z(0, YBIT, 1/8, -1.0, .5 + 5/16))], anim_only=True))
    sled = ['Sled base, 1/2 ply', 'Runner (miter slot), hardwood', 'Fence, 3/4 ply', 'Index key 1/4 x 5/16, hardwood', 'Handle block']
    sp = 'Spacer stick 1/4 (end pieces)'
    ys = [(0, 0), (1.8, 0), (3.6, 1.5), (4.0, 1.5), (5.0, 0), (7.6, 0), (9.4, 1.5), (9.8, 1.5), (10.8, 0)]
    tracks = [{'parts': sled, 'keys': ease_keys([(t, (0, y, 0), None) for t, y in ys])}]
    def yat(t):
        for (ta, ya), (tb, yb) in zip(ys, ys[1:]):
            if ta <= t <= tb: return ya + (yb - ya) * (t - ta) / (tb - ta) if tb > ta else yb
        return 0
    sk = [(0, (0, 0, 3), None), (0.4, (0, 0, 3), None), (1.4, (0, 0, 0), None)] + [(t, (0, y, 0), None) for t, y in ys if 1.4 < t <= 5.0] + \
         [(5.4, (0, 0, 3.2), None), (5.8, (2.0, 0, 3.2), None)]
    tracks.append({'parts': [sp], 'keys': ease_keys(sk)})
    tracks.append({'parts': [sp], 'vis': [[0, True], [6.0, False]]})
    pk = [(0, (0, 0, 3.5), None), (0.6, (0, 0, 3.5), None), (1.6, (0, 0, 0), None)] + [(t, (0, y, 0), None) for t, y in ys if 1.6 < t <= 5.0] + \
         [(5.9, (0, 0, .6), None), (6.5, (.5, 0, .6), None), (7.2, (.5, 0, 0), None)] + [(t, (.5, y, 0), None) for t, y in ys if t >= 7.6]
    tracks.append({'parts': kn, 'keys': ease_keys(pk)})
    c1, c2 = 1.8 + 1.8 * 1.25 / 1.5, 7.6 + 1.8 * 1.25 / 1.5
    tracks += [{'parts': [kn[0]], 'vis': [[0, True], [c1, False]]},
               {'parts': [kn[1]], 'vis': [[0, False], [c1, True], [c2, False]]},
               {'parts': [kn[2]], 'vis': [[0, False], [c2, True]]}]
    anim = dict(duration=12.5, tracks=tracks,
                cam=[{'t': 0, 'pos': [8, 12, 10], 'target': [0, 0.2, 1.2]}, {'t': 12.5, 'pos': [-7, 13, 9], 'target': [0, 0.2, 1.0]}],
                captions=[[0, 1.8, 'Box-joint sled: 1/4 in fingers for the Kumiko corners'],
                          [1.8, 5.2, 'End pieces start with the 1/4 spacer: first slot right at the edge'],
                          [5.2, 7.6, 'Drop the slot over the key: the next cut lands exactly 1/4 over'],
                          [7.6, 12.5, 'Sides start straight against the key. Bit 5/16 high = wall thickness']])
    return dict(key='boxjoint', title='Box-joint sled (Kumiko, 1/4 in fingers)', parts=ps, anim=anim)

# =====================================================================
# 5. PEG DRILLING CAPS (Sashi + Kumiko)
# =====================================================================
def pegs():
    ps = []
    cl = 1/128
    px = HX - 5/32
    ops = [('add', box(3.75, HY + cl, 0, HX, HY + cl + .75, 1.5)), ('add', box(3.75, -HY - cl - .75, 0, HX, -HY - cl, 1.5)),
           ('add', box(HX, -HY - cl - .75, 0, HX + .75, HY + cl + .75, 1.5))]
    ops += [('cut', cyl_y(px, z, 5/64, -3, 3)) for z in (.5, 1.0)]
    ps.append(part('Sashi peg cap (drops over either end)', 'maple', ops,
                   note='Holes 5/32 for 5/32 OD brass tube bushings (1/8 ID). Drill 11/16 into the case.'))
    for sy in (1, -1):
        for z in (.5, 1.0):
            y0 = HY + cl if sy > 0 else -HY - cl - .75
            ps.append(part(f'Brass bushing S{"+" if sy > 0 else "-"}{z}', 'brass',
                           [('add', cyl_y(px, z, 5/64, y0, y0 + .75)), ('cut', cyl_y(px, z, 1/16, y0 - .1, y0 + .85))]))
    ps += sashi_case()
    pegS = []
    for sy in (1, -1):
        for sx in (1, -1):
            for z in (.5, 1.0):
                nm = f'Sashi peg {sx:+d}{sy:+d} {z}'
                y0, y1 = (HY - 11/16, HY + 1/32) if sy > 0 else (-HY - 1/32, -HY + 11/16)
                ps.append(part(nm, 'ash', [('add', cyl_y(sx * px, z, 1/16, y0, y1))], ref=True, fusion=False))
                pegS.append(nm)
    # Kumiko, upside down, at y offset -6
    OY = -6.0
    kb = [part('Kumiko case, upside down (walnut)', 'walnut',
               [('add', box(-HX, OY - HY, 0, HX, OY + HY, 1.25)), ('cut', box(-HX + T, OY - HY + T, -.1, HX - T, OY + HY - T, 1.0))], ref=True)]
    ps += kb
    lip, c = .375, 1/128   # lips 2 25/64 apart: case + 1/64
    ops = [('add', box(3.25, OY - HY - lip, 1.25, HX + lip, OY + HY + lip, 1.75)),
           ('add', box(HX, OY - HY - lip, .75, HX + lip, OY + HY + lip, 1.25)),
           ('add', box(3.25, OY + HY + c, .75, HX + lip, OY + HY + lip, 1.25)),
           ('add', box(3.25, OY - HY - lip, .75, HX + lip, OY - HY - c, 1.25))]
    kx, ky = HX - 5/32, HY - 5/32
    ops += [('cut', cyl_z(kx, OY + sy * ky, 5/64, 1, 2)) for sy in (1, -1)]
    ps.append(part('Kumiko peg cap (sits on the bottom)', 'maple', ops,
                   note='Case upside down. Drill 1/2 deep: through the 1/4 bottom into the side finger.'))
    for sy in (1, -1):
        ps.append(part(f'Brass bushing K{sy:+d}', 'brass', [('add', cyl_z(kx, OY + sy * ky, 5/64, 1.25, 2.0)),
                                                         ('cut', cyl_z(kx, OY + sy * ky, 1/16, 1.15, 2.1))]))
    pegK = []
    for sx in (1, -1):
        for sy in (1, -1):
            nm = f'Kumiko peg {sx:+d}{sy:+d}'
            ps.append(part(nm, 'walnut', [('add', cyl_z(sx * kx, OY + sy * ky, 1/16, .75, 1.25 + 1/32))], ref=True, fusion=False))
            pegK.append(nm)
    # drill (animation)
    ps.append(part('Drill bit 1/8', 'dark', [('add', cyl_y(px, .5, 1/16, HY + cl + .75 - 0.0, HY + 4.0))], anim_only=True))
    ps.append(part('Drill chuck', 'steel', [('add', cyl_y(px, .5, .3, HY + 4.0, HY + 5.2))], anim_only=True))
    ps.append(part('Drill bit 1/8 (K)', 'dark', [('add', cyl_z(kx, OY + ky, 1/16, 1.75, 4.6))], anim_only=True))
    ps.append(part('Drill chuck (K)', 'steel', [('add', cyl_z(kx, OY + ky, .3, 4.6, 5.8))], anim_only=True))
    capS = ['Sashi peg cap (drops over either end)'] + [p['name'] for p in ps if p['name'].startswith('Brass bushing S')]
    capK = ['Kumiko peg cap (sits on the bottom)'] + [p['name'] for p in ps if p['name'].startswith('Brass bushing K')]
    drS, drK = ['Drill bit 1/8', 'Drill chuck'], ['Drill bit 1/8 (K)', 'Drill chuck (K)']
    dd = .75 + 11/16     # travel from cap face to full depth
    tracks = [
        {'parts': capS, 'keys': ease_keys([(0, (0, 0, 3), None), (.5, (0, 0, 3), None), (1.8, (0, 0, 0), None), (5.8, (0, 0, 0), None), (6.6, (0, 0, 3), None), (7.0, (0, 0, 30), None)])},
        {'parts': drS, 'keys': ease_keys([(0, (0, 2, 0), None), (2.0, (0, 1, 0), None), (2.8, (0, -dd, 0), None), (3.2, (0, 1, 0), None),
                                          (3.6, (0, 1, .5), None), (4.4, (0, -dd, .5), None), (4.8, (0, 2, .5), None), (5.4, (0, 2, 30), None)])},
        {'parts': pegS, 'vis': [[0, False], [6.6, True]]},
        {'parts': pegS, 'keys': ease_keys([(0, (0, 0, 0), None)])},
        {'parts': capK, 'keys': ease_keys([(0, (0, 0, 30), None), (8.0, (0, 0, 30), None), (8.1, (0, 0, 3), None), (9.2, (0, 0, 0), None), (12.6, (0, 0, 0), None), (13.4, (0, 0, 3), None), (13.6, (0, 0, 30), None)])},
        {'parts': drK, 'keys': ease_keys([(0, (0, 0, 30), None), (9.2, (0, 0, 30), None), (9.3, (0, 0, 1.5), None), (10.2, (0, 0, -1.0), None), (10.6, (0, 0, 1.0), None),
                                          (10.9, (0, -2 * ky, 1.0), None), (11.6, (0, -2 * ky, -1.0), None), (12.0, (0, -2 * ky, 2.0), None), (12.3, (0, 0, 30), None)])},
        {'parts': pegK, 'vis': [[0, False], [13.4, True]]},
    ]
    anim = dict(duration=15.5, tracks=tracks,
                cam=[{'t': 0, 'pos': [11, 8, 7], 'target': [4.6, 0, .7]}, {'t': 7, 'pos': [11, 7, 6], 'target': [4.6, -0.5, .7]},
                     {'t': 8.5, 'pos': [11, -1, 7], 'target': [4.6, -6, .9]}, {'t': 15.5, 'pos': [10, -1, 6.5], 'target': [4.6, -6, .9]}],
                captions=[[0, 2, 'Peg caps: every peg lands dead centre in the 5/16 end'],
                          [2, 6.5, 'Sashi: cap drops over the end, brass bushings guide a 1/8 bit, 11/16 deep'],
                          [6.5, 8.2, 'Flip the cap for the other end. Pegs in, flush-cut after an hour'],
                          [8.2, 15.5, 'Kumiko: case upside down, cap on the bottom, drill 1/2 into the side fingers']])
    return dict(key='pegs', title='Peg drilling caps (Sashi and Kumiko)', parts=ps, anim=anim)

# =====================================================================
# 6. KUMIKO LID CNC FIXTURE (op 1 / op 2, two-up)
# =====================================================================
C1 = (1.3925, 4.1775)      # op 1 rows (bottom up, flat pocket 1/8)
C2 = (-1.3925, -4.1775)    # op 2 rows (top up, island registers in the recess)
PIV = 6.005; ECC = 0.135
def lidfix():
    ps = []
    ops = [('add', S('z', -0.719, 0.719, rrect(0, 0, 15, 11.5, .25)))]
    for c in C1:
        ops.append(('cut', box(-5.255, c - 1.1925, -.125, 5.255, c + 1.1925, .1)))
        ops += [('cut', cyl_z(sx * 5.255, c + sy * 1.1925, 3/32, -.125, .1)) for sx in (-1, 1) for sy in (-1, 1)]
    for c in C2:
        ops.append(('cut', box(-5.27, c - 1.2075, -.25, 5.27, c + 1.2075, .1)))
        ops += [('cut', cyl_z(sx * 5.27, c + sy * 1.2075, 3/32, -.25, .1)) for sx in (-1, 1) for sy in (-1, 1)]
        ops.append(('add', S('z', -.25, .219, rrect(0, c, 9.9275, 1.8025, .09))))
    for c in C1 + C2:
        ops.append(('cut', cyl_z(PIV, c, 5/32, -1, .1)))
    ps.append(part('Fixture plate, 23/32 ply (15 x 11 1/2)', 'ply', ops,
                   note='Cut the pockets in place on the X-Carve and never move the plate: the pockets are then exact to the machine.'))
    cams = []
    for i, c in enumerate(C1 + C2):
        nm = f'Cam clamp {i+1}'
        ps.append(part(nm, 'oak', [('add', cyl_z(PIV - ECC, c, .625, 0, .5)), ('cut', cyl_z(PIV, c, .14, -.1, .6))]))
        ps.append(part(f'Cam bolt {i+1}', 'dark', [('add', cyl_z(PIV, c, .25, .5, .68))]))
        cams.append(nm)
    def lid_ops(v):
        o = [('add', box(-HX, -HY, 0, HX, HY, .625))]
        if v >= 1: o.append(('cut', S('z', -.1, .35, rrect(0, 0, 9.9375, 1.8125, 1/16))))
        if v >= 2:
            o.append(('cut', S('z', .625 - 7/32, .2, rrect(0, 0, 8.5, 1.25, 1/16))))
            o.append(('cut', S('z', .2, .6, rrect(0, 0, 8.25, 1.0, 1/16))))
        return o
    def flipped(c):   # op 1 pose: bottom up in a 1/8 pocket, pushed to -x
        return XF(Rx(180), (-.005, c, .5))
    def upright(c):   # op 2 pose: top up on the island
        return XF(None, (-.005, c, -.25))
    lids = {}
    for j, (c1, c2) in enumerate(zip(C1, C2)):
        L_ = 'AB'[j]
        for v in range(3):   # lids A,B travel op1 -> op2; base pose = op 2
            nm = f'Lid {L_} (walnut) v{v}'
            ps.append(part(nm, 'walnut', lid_ops(v), ref=True, fusion=(v == 2), xform=upright(c2)))
            lids.setdefault(L_, []).append(nm)
        L2 = 'CD'[j]
        for v in range(2):   # lids C,D: new blanks in op 1
            nm = f'Lid {L2} (walnut) v{v}'
            ps.append(part(nm, 'walnut', lid_ops(v), ref=True, fusion=(v == 1), xform=flipped(c1)))
            lids.setdefault(L2, []).append(nm)
    ps.append(part('Spindle, 1/8 bit', 'dark', [('add', cyl_z(0, 0, 1/16, .0, 1.2))], anim_only=True))
    ps.append(part('Spindle collet', 'steel', [('add', cyl_z(0, 0, .45, 1.2, 3.2))], anim_only=True))
    sp = ['Spindle, 1/8 bit', 'Spindle collet']
    tracks = []
    # A,B: start op1 pose (relative to op2 base): rotate 180 about x through lid centre, then move
    for j, L_ in enumerate('AB'):
        c1, c2 = C1[j], C2[j]
        piv = [0, c2, .0625]
        dy = c1 - c2
        tracks.append({'parts': lids[L_], 'pivot': piv, 'axis': [1, 0, 0], 'keys': ease_keys([
            (0, (0, dy, 3.125), 180), (.4 + .2 * j, (0, dy, 3.125), 180), (1.6 + .2 * j, (0, dy, .125), 180), (6.0, (0, dy, .125), 180),
            (6.6 + .3 * j, (0, dy, 1.6), 180), (7.6 + .3 * j, (0, dy / 2, 2.6 + 2.9 * j), 90), (8.4 + .3 * j, (0, 0, 1.2), 0), (8.9 + .3 * j, (0, 0, 0), 0)])})
        tracks.append({'parts': [lids[L_][0]], 'vis': [[0, True], [4.2, False]]})
        tracks.append({'parts': [lids[L_][1]], 'vis': [[0, False], [4.2, True], [11.8, False]]})
        tracks.append({'parts': [lids[L_][2]], 'vis': [[0, False], [11.8, True]]})
        L2 = 'CD'[j]
        tracks.append({'parts': lids[L2], 'keys': ease_keys([(0, (0, 0, 30), None), (8.8, (0, 0, 30), None), (8.9, (0, 0, 2.5), None), (9.8 + .2 * j, (0, 0, 0), None)])})
        tracks.append({'parts': [lids[L2][0]], 'vis': [[0, True], [13.2, False]]})
        tracks.append({'parts': [lids[L2][1]], 'vis': [[0, False], [13.2, True]]})
    for i, nm in enumerate(cams):
        c = (C1 + C2)[i]
        locked = [(0, (0, 0, 0), 180), (2.0, (0, 0, 0), 180), (2.6, (0, 0, 0), 0), (5.6, (0, 0, 0), 0), (6.2, (0, 0, 0), 180)]
        if i < 2: locked += [(10.2, (0, 0, 0), 180), (10.8, (0, 0, 0), 0)]
        else: locked += [(9.4, (0, 0, 0), 180), (10.0, (0, 0, 0), 0)]
        tracks.append({'parts': [nm], 'pivot': [PIV, c, 0], 'axis': [0, 0, 1], 'keys': ease_keys(locked)})
    tracks.append({'parts': sp, 'keys': ease_keys([(0, (0, 0, 8), None), (2.8, (0, 0, 8), None), (3.0, (-4.6, C1[0], .3), None),
                                                   (3.6, (4.6, C1[0], .3), None), (3.9, (4.6, C1[1], .3), None), (4.5, (-4.6, C1[1], .3), None), (5.0, (0, 0, 8), None),
                                                   (10.8, (0, 0, 8), None), (11.0, (-4.6, C2[0], .2), None), (11.5, (4.6, C2[0], .2), None),
                                                   (11.8, (4.6, C2[1], .2), None), (12.3, (-4.6, C2[1], .2), None), (12.6, (-4.6, C1[1], .3), None),
                                                   (13.1, (4.6, C1[1], .3), None), (13.4, (4.6, C1[0], .3), None), (13.9, (-4.6, C1[0], .3), None), (14.4, (0, 0, 8), None)])})
    anim = dict(duration=16, tracks=tracks,
                cam=[{'t': 0, 'pos': [9, -16, 15], 'target': [0, 0, 0]}, {'t': 16, 'pos': [-9, -16, 14], 'target': [0, 0, 0]}],
                captions=[[0, 2.8, 'Kumiko lid fixture for the X-Carve: blanks bottom-up in the Op 1 pockets'],
                          [2.8, 5.5, 'Op 1: the hidden underside recess'],
                          [5.5, 9.0, 'Flip each lid onto an Op 2 island: it locks into its own recess'],
                          [9.0, 13.8, 'Op 2: ledge and window, always centred. Op 1 runs on new blanks'],
                          [13.8, 16, 'Every run: two lids finished, two started. Corners squared by hand']])
    return dict(key='lidfix', title='Kumiko lid CNC fixture (Op 1 / Op 2)', parts=ps, anim=anim)

# =====================================================================
# 7. KUMIKO STRIP BOARD + ANGLE JIGS
# =====================================================================
def kumiko():
    ps = []
    g = [(-0.875, .25, 3/32, '3/32 (lattice thickness)'), (0, .25, 1/8, '1/8 (frame thickness)'), (.875, 5/32, 3/16, '3/16 (height, strips on edge)')]
    ops = [('add', box(0, -1.5, -.75, 14, 1.5, 0))]
    for y, w, d, _ in g:
        ops.append(('cut', box(-.1, y - w / 2, -d, 13.5, y + w / 2, .1)))
    ps.append(part('Strip thicknessing board, hard maple', 'maple', ops,
                   note='Grooves stop 1/2 in short of the end: that wall is the stop. Plane until the sole rides the board.'))
    cot = lambda a: 1 / math.tan(math.radians(a))
    A = poly([(-.75 * cot(30), -.75), (6 + .75 * cot(60), -.75), (6 - .75 * cot(60), .75), (.75 * cot(30), .75)])
    B = poly([(-.75, -.75), (6, -.75), (6, .75), (.75, .75)])
    ja = part('Angle jig A: 30 / 60 deg (3/32 strips)', 'maple', [('add', S('z', 0, .75, A)), ('cut', box(-3, -7/128, .75 - 3/16, 8, 7/128, .9))],
              xform=XF(None, (0, 3.5, -.75)))
    jb = part('Angle jig B: 45 / 90 deg (1/8 frame)', 'maple', [('add', S('z', 0, .75, B)), ('cut', box(-3, -9/128, .75 - 3/16, 8, 9/128, .9))],
              xform=XF(None, (0, 6.0, -.75)))
    # fence blocks: right-angle corner sits where the shooting-board fence meets the bed edge
    FA = poly([(0, 0), (3.5, 0), (0, 3.5 * math.tan(math.radians(30)))])
    FB = poly([(0, 0), (3.5, 0), (0, 3.5)])
    fa = part('Fence block A: 30 / 60 deg', 'maple', [('add', S('z', 0, .75, FA))], xform=XF(None, (8.0, 2.75, -.75)),
              note='Legs along the fence and the bed edge. One way up gives 30 deg, turned over gives 60 deg.')
    fb = part('Fence block B: 45 deg', 'maple', [('add', S('z', 0, .75, FB))], xform=XF(None, (12.0, 2.75, -.75)))
    ps += [fa, fb]
    ps += [ja, jb]
    # scene 1: strip in groove 1, proud then planed
    st = [part('Kumiko strip (maple), ripped', '#efe0bd', [('add', box(.5, -.875 - 3/32, -3/32, 12.5, -.875 + 3/32, 1/8))], ref=True, fusion=False),
          part('Kumiko strip (maple), planed', '#efe0bd', [('add', box(.5, -.875 - 3/32, -3/32, 12.5, -.875 + 3/32, 0))], ref=True)]
    ps += st
    pl = block_plane('Plane', 0, on_side=False, zsole=0, yc=-.875)
    ps += pl
    # scene 2 (animation only): angle jig A on a shooting board, at y = -14
    OY = -14
    JX = 16 - 3.5 - 1.5 + .02 / math.tan(math.radians(30))   # jig A against fence block A
    sb = [offset_part(p, 0, OY, 0) for p in shooting_parts(anim_only=True, prefix='SB ')]
    ps += sb
    jA2 = part('SB angle jig A', 'maple', [('add', S('z', 0, .75, A)), ('cut', box(-3, -7/128, .75 - 3/16, 8, 7/128, .9))],
               anim_only=True, xform=XF(Rz(150), (JX, OY - 2.0, .75)))
    ps.append(jA2)
    ps.append(part('SB fence block A', 'maple', [('add', S('z', .75, .75, poly([(12.5, OY - 1.98), (16, OY - 1.98),
                                                                              (16, OY - 1.98 + 3.5 * math.tan(math.radians(30)))])))],
                   anim_only=True))
    th = math.radians(30)
    yl, yh = -3/64, 3/64
    sq = box(-.12, yl, .75 - 3/16, 3.5, yh, .75)
    cutv = poly([(yl / math.tan(th), yl), (3.5, yl), (3.5, yh), (yh / math.tan(th), yh)])
    ps.append(part('SB strip, square end', '#efe0bd', [('add', sq)], anim_only=True, xform=XF(Rz(150), (JX, OY - 2.0, .75))))
    ps.append(part('SB strip, 30 deg end', '#efe0bd', [('add', S('z', .75 - 3/16, 3/16, cutv))], anim_only=True, xform=XF(Rz(150), (JX, OY - 2.0, .75))))
    ps += [offset_part(p, 0, OY, 0) for p in block_plane('SB plane', 2.0)]
    pln = [p['name'] for p in pl]
    sbp = ['SB plane sole', 'SB plane body']
    tracks = [
        {'parts': pln, 'keys': ease_keys([(0, (-2, 0, 3 / 32 + 1.5), None), (.8, (-1, 0, 3 / 32), None), (2.4, (9, 0, 3 / 32), None), (2.8, (9, 0, .6), None),
                                          (3.3, (-1, 0, .6), None), (3.6, (-1, 0, 0), None), (5.2, (9, 0, 0), None), (5.8, (9, 0, 4), None)])},
        {'parts': [st[0]['name']], 'vis': [[0, True], [4.4, False]]},
        {'parts': [st[1]['name']], 'vis': [[0, False], [4.4, True]]},
        {'parts': sbp, 'keys': ease_keys([(0, (0, 0, 0), None), (7.2, (0, 0, 0), None), (8.8, (10.5, 0, 0), None), (9.3, (10.5, -.4, 0), None),
                                          (9.8, (0, -.4, 0), None), (10.1, (0, 0, 0), None), (11.6, (10.5, 0, 0), None)])},
        {'parts': ['SB strip, square end'], 'vis': [[0, True], [8.2, False]]},
        {'parts': ['SB strip, 30 deg end'], 'vis': [[0, False], [8.2, True]]},
    ]
    anim = dict(duration=14, tracks=tracks,
                cam=[{'t': 0, 'pos': [1, -13, 10], 'target': [7, -.4, 0]}, {'t': 6.0, 'pos': [11, -13, 10], 'target': [7, -.4, 0]},
                     {'t': 6.9, 'pos': [3, OY - 15, 14], 'target': [10, OY - .8, .9]}, {'t': 14, 'pos': [13, OY - 15, 14], 'target': [10.5, OY - .8, .9]}],
                captions=[[0, 6.2, 'Kumiko strips: plane until the sole rides the board. Every strip identical'],
                          [6.2, 10.5, 'Angle jig against its fence block: the 30 deg face trims the strip end'],
                          [10.5, 14, 'Jig A: 30 and 60 deg (asanoha pieces). Jig B: 45 and 90 deg (frame)']])
    return dict(key='kumiko', title='Kumiko strip board and angle jigs', parts=ps, anim=anim)

# =====================================================================
# 8. SETUP BLOCKS
# =====================================================================
def setup():
    steps = [(1/8, '1/8'), (7/32, '7/32'), (1/4, '1/4'), (5/16, '5/16'), (3/8, '3/8'), (1/2, '1/2')]
    ops = []
    x = 0
    for h, _ in steps:
        ops.append(('add', box(x, 0, 0, x + .875, 1.25, h)))
        x += .875
    ps = [part('Setup block, hard maple (6 steps)', 'maple', ops,
               note='1/8 Sashi groove; 7/32 Inro liner reveal and Kumiko ledge; 1/4 rabbets and key depth; 5/16 finger height; 3/8; 1/2 Inro lid saw fence.')]
    return dict(key='setup', title='Setup blocks', parts=ps, anim=None,
                labels=[[.875 * i + .4375, .625, s] for i, (_, s) in enumerate(steps)], steps=[h for h, _ in steps])

# =====================================================================
# FINISHED PIECES (animation endings)
# =====================================================================
def fin_inro(cx, cy, pre='Fin Inro'):
    """Closed cherry Inro, 12 maple keys planed flush. Centred on (cx, cy), bottom at z=0."""
    x0, y0, kl = cx - HX, cy - HY, 0.25 * S2
    tri = [[(0, 0), (kl, 0), (0, kl)], [(L, 0), (L, kl), (L - kl, 0)], [(L, W), (L - kl, W), (L, W - kl)], [(0, W), (0, W - kl), (kl, W)]]
    case, keys = [('add', box(x0, y0, 0, x0 + L, y0 + W, 1.75))], []
    for pts in tri:
        P = poly([(x0 + x, y0 + y) for x, y in pts])
        for h in (1.5625, 0.8125, 0.4375):
            case.append(('cut', S('z', h - 1/16, 1/8, P))); keys.append(('add', S('z', h - 1/16, 1/8, P)))
    return [part(pre + ' case (cherry)', 'cherry', case, anim_only=True), part(pre + ' keys (maple)', '#efe0bd', keys, anim_only=True)]

def fin_sashi(cx, cy, pre='Fin Sashi'):
    """Ash Sashi with its sliding lid and eight walnut pegs."""
    ps = [offset_part(p, cx, cy, 0) for p in sashi_case(pre)]
    for p in ps: p['anim_only'], p['ref'], p['fusion'] = True, False, False
    ps.append(part(pre + ' lid (ash)', '#e6d3a8', [('add', box(cx - HX + T, cy - HY + T, 1.25, cx + HX, cy + HY - T, 1.5))], anim_only=True))
    pegs = []
    for sx in (1, -1):
        for sy in (1, -1):
            for z in (.5, 1.0):
                y0, y1 = sorted((cy + sy * (HY - .3), cy + sy * (HY + .004)))
                pegs.append(('add', cyl_y(cx + sx * (HX - 5/32), z, 1/16, y0, y1)))
    ps.append(part(pre + ' pegs (walnut)', 'walnut', pegs, anim_only=True))
    return ps

def fin_kumiko(cx, cy, pre='Fin Kumiko'):
    """Walnut Kumiko: 1/4 box joints (end pieces a shade darker), lid with window, ledge and a maple lattice."""
    H = 1.25
    bands = [(i * .25, (i + 1) * .25) for i in range(5)]
    side_ops, end_ops = [], []
    for sy in (1, -1):
        y0, y1 = sorted((cy + sy * (HY - T), cy + sy * HY))
        side_ops.append(('add', box(cx - HX, y0, 0, cx + HX, y1, H)))
        for sx in (1, -1):
            x0, x1 = sorted((cx + sx * (HX - T), cx + sx * HX))
            for i, (z0, z1) in enumerate(bands):
                if i % 2: side_ops.append(('cut', box(x0, y0, z0, x1, y1, z1))); end_ops.append(('add', box(x0, y0, z0, x1, y1, z1)))
    for sx in (1, -1):
        x0, x1 = sorted((cx + sx * (HX - T), cx + sx * HX))
        end_ops.append(('add', box(x0, cy - HY + T, 0, x1, cy + HY - T, H)))
    ps = [part(pre + ' sides (walnut)', '#6b4630', side_ops, anim_only=True),
          part(pre + ' ends (walnut)', '#3a2114', end_ops, anim_only=True),
          part(pre + ' bottom (walnut)', 'walnut', [('add', box(cx - HX + T, cy - HY + T, 0, cx + HX - T, cy + HY - T, .25))], anim_only=True)]
    zt = H + .375
    lid = [('add', box(cx - HX, cy - HY, H, cx + HX, cy + HY, zt)),
           ('cut', box(cx - 4.25, cy - .625, zt - 7/32, cx + 4.25, cy + .625, zt + .1)),
           ('cut', box(cx - 4.125, cy - .5, H - .1, cx + 4.125, cy + .5, zt + .1))]
    ps.append(part(pre + ' lid (walnut)', 'walnut', lid, anim_only=True))
    # lattice: border plus a triangle grid (the base of asanoha), 3/32 strips, 3/16 tall, on the ledge
    za, zb, w = zt - 7/32, zt - 1/32, 3/64
    lat = [('add', box(cx - 4.25, cy - .625, za, cx + 4.25, cy - .5, zb)), ('add', box(cx - 4.25, cy + .5, za, cx + 4.25, cy + .625, zb)),
           ('add', box(cx - 4.25, cy - .625, za, cx - 4.125, cy + .625, zb)), ('add', box(cx + 4.125, cy - .625, za, cx + 4.25, cy + .625, zb)),
           ('add', box(cx - 4.125, cy - w, za, cx + 4.125, cy + w, zb))]
    h, s = .5, .5 * 2 / math.sqrt(3)
    dx = h / math.tan(math.radians(60))
    k = -8
    while k * s <= 8.25:
        xc = -4.125 + k * s
        for sgn in (1, -1):
            a, b = (xc - sgn * dx, -h), (xc + sgn * dx, h)
            if min(a[0], b[0]) >= -4.125 and max(a[0], b[0]) <= 4.125:
                nx, ny = -(b[1] - a[1]), (b[0] - a[0]); n = math.hypot(nx, ny); nx, ny = nx / n * w, ny / n * w
                lat.append(('add', S('z', za, zb - za, poly([(cx + a[0] + nx, cy + a[1] + ny), (cx + b[0] + nx, cy + b[1] + ny),
                                                            (cx + b[0] - nx, cy + b[1] - ny), (cx + a[0] - nx, cy + a[1] - ny)]))))
        k += 1
    ps.append(part(pre + ' lattice (maple)', '#efe0bd', lat, anim_only=True))
    return ps

def smooth_(x): return x * x * (3 - 2 * x)
def cam_value(keys, t):
    if t <= keys[0]['t']: return keys[0]['pos'], keys[0]['target']
    for a, b in zip(keys, keys[1:]):
        if a['t'] <= t <= b['t']:
            f = smooth_((t - a['t']) / (b['t'] - a['t']))
            return ([a['pos'][i] + (b['pos'][i] - a['pos'][i]) * f for i in range(3)],
                    [a['target'][i] + (b['target'][i] - a['target'][i]) * f for i in range(3)])
    return keys[-1]['pos'], keys[-1]['target']

def add_finale(jig, pieces, caption, d=14.0, hold=6.5, lift=.55, zt=.9):
    """Cut to the finished piece(s): the jig fades out, the pieces appear on a display board and the camera turns around them."""
    an = jig['anim']
    T4 = an['duration'] - .4
    names = [p['name'] for p in jig['parts']]
    def off(p): return (p.get('xform') or {'t': [0, 0, 0]})['t']
    xs = [pt[0] + off(p)[0] for p in pieces for op in p['ops'] if op[1]['plane'] == 'z' for pt in (op[1]['shape'].get('poly') or [])]
    ys = [pt[1] + off(p)[1] for p in pieces for op in p['ops'] if op[1]['plane'] == 'z' for pt in (op[1]['shape'].get('poly') or [])]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    board = part('Fin display board', '#e2d8c4', [('add', S('z', -.5, .5, rrect(cx, cy, max(xs) - min(xs) + 3, max(ys) - min(ys) + 3, .3)))], anim_only=True)
    pieces = [board] + pieces
    seen = set()
    for tr in an['tracks']:
        if 'vis' in tr:
            tr['vis'] = [v for v in tr['vis'] if v[0] < T4] + [[T4, False]]; seen.update(tr['parts'])
    rest = [n for n in names if n not in seen]
    if rest: an['tracks'].append({'parts': rest, 'vis': [[0, True], [T4, False]]})
    an['tracks'].append({'parts': [p['name'] for p in pieces], 'vis': [[0, False], [T4, True]]})
    jig['parts'] += pieces
    D = T4 + hold
    pos, tgt = cam_value(an['cam'], T4)
    tg = [cx, cy, zt]
    an['cam'] = [k for k in an['cam'] if k['t'] < T4] + [{'t': T4, 'pos': pos, 'target': tgt},
        {'t': T4 + .05, 'pos': [cx - .5 * d, cy - .85 * d, lift * d], 'target': tg},
        {'t': D, 'pos': [cx + .5 * d, cy - .85 * d, (lift - .08) * d], 'target': tg}]
    an['captions'] = [[a, min(b, T4), c] for a, b, c in an['captions'] if a < T4] + [[T4, D, caption]]
    an['duration'] = D
    return jig

def finales(J):
    J = {j['key']: j for j in J}
    def at(key):   # centre the pieces on the last camera target
        t = J[key]['anim']['cam'][-1]['target']; return t[0], t[1]
    x, y = at('glueup')
    add_finale(J['glueup'], fin_sashi(x, y + 3.4) + fin_inro(x, y) + fin_kumiko(x, y - 3.4),
               'Finished: Sashi, Inro and Kumiko, all glued square in the same frame', d=21)
    x, y = at('shooting')
    add_finale(J['shooting'], fin_sashi(x, y + 1.8) + fin_inro(x, y - 1.8), 'Finished: square Sashi ends and tight Inro miters', d=20)
    x, y = at('boxjoint')
    add_finale(J['boxjoint'], fin_kumiko(x, y), 'Finished: the Kumiko, 1/4 in box joints at every corner', d=14)
    x, y = at('pegs')
    add_finale(J['pegs'], fin_sashi(x, y - 1.8) + fin_kumiko(x, y + 1.8),
               'Finished: walnut pegs centred in the Sashi ends (the Kumiko pegs sit underneath)', d=21)
    x, y = at('lidfix')
    add_finale(J['lidfix'], fin_kumiko(x, y), 'Finished: the Kumiko lid, window and ledge centred, lattice in place', d=12.5)
    x, y = at('kumiko')
    add_finale(J['kumiko'], fin_kumiko(x, y), 'Finished: the kumiko lattice set into the Kumiko lid', d=11, lift=.75, zt=1.4)

JIGS = [glueup(), shooting(), spline(), boxjoint(), pegs(), lidfix(), kumiko(), setup()]
finales(JIGS)

if __name__ == '__main__':
    json.dump(JIGS, open('jigs.json', 'w'))
    for j in JIGS:
        n = sum(1 for p in j['parts'] if p['fusion'])
        print(j['key'], len(j['parts']), 'parts,', n, 'for Fusion')
