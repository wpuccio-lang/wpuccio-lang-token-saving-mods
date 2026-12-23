"""Check 1: overlaps between parts at rest (Fusion pose) and through every animation."""
import json, sys, numpy as np
from geom import part_mesh, pose

TOOLS = ('blade', 'bit', 'plane', 'Plane', 'Drill', 'Spindle', 'spindle')
jigs = json.load(open('jigs.json'))
only = sys.argv[1:] or None

def vol(m): return m.volume()

def bbox_hit(a, b, tol=1e-4):
    (a0, a1), (b0, b1) = a, b
    return all(a0[i] < b1[i] - tol and b0[i] < a1[i] - tol for i in range(3))

for j in jigs:
    if only and j['key'] not in only: continue
    meshes = {p['name']: part_mesh(p) for p in j['parts']}
    parts = {p['name']: p for p in j['parts']}
    bad = []
    names = [p['name'] for p in j['parts'] if p['fusion']]
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ma, mb = meshes[a], meshes[b]
            if not bbox_hit(np.array(ma.bounding_box()).reshape(2, 3), np.array(mb.bounding_box()).reshape(2, 3)): continue
            v = vol(ma ^ mb)
            if v > 1e-4: bad.append((a, b, round(v, 4)))
    print(f"== {j['key']}: rest pose, {len(names)} Fusion parts: {'OK' if not bad else bad}")
    if not j['anim']: continue
    an = j['anim']
    hits = {}
    t = 0.0
    while t <= an['duration'] + 1e-9:
        ps = pose(an, t)
        cur = {}
        for nm, m in meshes.items():
            M, vis = ps.get(nm, (np.eye(4), True))
            if not vis: continue
            cur[nm] = m.transform(M[:3, :]) if not np.allclose(M, np.eye(4)) else m
        moving = {nm for nm in cur if nm in ps and not np.allclose(ps[nm][0], np.eye(4))}
        ns = list(cur)
        for i, a in enumerate(ns):
            for b in ns[i + 1:]:
                if t > 0 and a not in moving and b not in moving: continue
                ma, mb = cur[a], cur[b]
                if not bbox_hit(np.array(ma.bounding_box()).reshape(2, 3), np.array(mb.bounding_box()).reshape(2, 3)): continue
                v = vol(ma ^ mb)
                if v > 2e-4:
                    key = (a, b)
                    h = hits.setdefault(key, [t, t, 0])
                    h[1] = t; h[2] = max(h[2], v)
        t = round(t + 0.1, 3)
    print(f"   animation {an['duration']} s:")
    for (a, b), (t0, t1, v) in sorted(hits.items(), key=lambda kv: kv[1][0]):
        tool = any(k in a or k in b for k in TOOLS)
        print(f"   {'tool ' if tool else 'CLASH'} {t0:5.1f}-{t1:5.1f}s  {a}  <>  {b}  max {v:.4f} in3")
