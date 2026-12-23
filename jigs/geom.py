"""Shared geometry: spec solids -> manifold3d meshes, and animation poses."""
import math, json
import numpy as np
from manifold3d import Manifold, CrossSection

def shape_pts(sh, nseg=48):
    if 'poly' in sh:
        return [tuple(p) for p in sh['poly']]
    if 'circle' in sh:
        cx, cy, r = sh['circle']
        return [(cx + r * math.cos(2 * math.pi * i / nseg), cy + r * math.sin(2 * math.pi * i / nseg)) for i in range(nseg)]
    cx, cy, w, h, r = sh['rrect']
    pts = []
    for (qx, qy, a0) in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(9):
            a = math.radians(a0 + 90 * i / 8)
            pts.append((cx + qx + r * math.cos(a), cy + qy + r * math.sin(a)))
    return pts

def ccw(pts):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return pts if a > 0 else pts[::-1]

# local (u,v,w) -> world, all proper rotations
PLANE_M = {'z': [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
           'y': [[1, 0, 0], [0, 0, -1], [0, 1, 0]],
           'x': [[0, 0, 1], [1, 0, 0], [0, 1, 0]]}

def solid_mesh(s):
    cs = CrossSection([ccw(shape_pts(s['shape']))])
    m = Manifold.extrude(cs, s['depth'])
    R = PLANE_M[s['plane']]
    if s['plane'] == 'z': t = [0, 0, s['off']]
    elif s['plane'] == 'y': t = [0, s['off'] + s['depth'], 0]
    else: t = [s['off'], 0, 0]
    A = [R[0] + [t[0]], R[1] + [t[1]], R[2] + [t[2]]]
    return m.transform(np.array(A, dtype=float))

def part_mesh(p):
    m = None
    for op, s in p['ops']:
        sm = solid_mesh(s)
        if op == 'add': m = sm if m is None else m + sm
        else: m = m - sm
    xf = p.get('xform')
    if xf:
        M, t = xf['m'], xf['t']
        m = m.transform(np.array([M[0] + [t[0]], M[1] + [t[1]], M[2] + [t[2]]], dtype=float))
    return m

def smooth(f): return f * f * (3 - 2 * f)

def rot_axis(ax, deg):
    ax = np.array(ax, float); ax /= np.linalg.norm(ax)
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    x, y, z = ax
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])

def interp(keys, t):
    if t <= keys[0]['t']: k = keys[0]; return k['p'], k.get('a', 0)
    for a, b in zip(keys, keys[1:]):
        if a['t'] <= t <= b['t']:
            f = 0 if b['t'] == a['t'] else smooth((t - a['t']) / (b['t'] - a['t']))
            p = [a['p'][i] + (b['p'][i] - a['p'][i]) * f for i in range(3)]
            ang = a.get('a', 0) + (b.get('a', 0) - a.get('a', 0)) * f
            return p, ang
    k = keys[-1]; return k['p'], k.get('a', 0)

def pose(anim, t):
    """name -> (4x4 matrix, visible)"""
    out = {}
    for tr in anim['tracks']:
        for nm in tr['parts']:
            M, vis = out.get(nm, (np.eye(4), True))
            if 'keys' in tr:
                p, ang = interp(tr['keys'], t)
                T = np.eye(4); T[:3, 3] = p
                if 'axis' in tr and ang:
                    R = np.eye(4); R[:3, :3] = rot_axis(tr['axis'], ang)
                    pv = np.array(tr['pivot'])
                    P = np.eye(4); P[:3, 3] = pv
                    Pi = np.eye(4); Pi[:3, 3] = -pv
                    T = T @ P @ R @ Pi
                M = T
            if 'vis' in tr:
                v = True
                for tt, vv in tr['vis']:
                    if tt <= t: v = vv
                vis = v
            out[nm] = (M, vis)
    return out
