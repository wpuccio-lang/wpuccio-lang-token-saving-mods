"""Export meshes + per-frame poses for the three.js recorder."""
import json, sys, numpy as np
from geom import part_mesh, pose, smooth

FPS = 24
jigs = json.load(open('jigs.json'))
only = sys.argv[1:] or None

def cam_at(keys, t):
    if t <= keys[0]['t']: k = keys[0]; return k['pos'], k['target']
    for a, b in zip(keys, keys[1:]):
        if a['t'] <= t <= b['t']:
            f = smooth((t - a['t']) / (b['t'] - a['t']))
            return ([a['pos'][i] + (b['pos'][i] - a['pos'][i]) * f for i in range(3)],
                    [a['target'][i] + (b['target'][i] - a['target'][i]) * f for i in range(3)])
    k = keys[-1]; return k['pos'], k['target']

for j in jigs:
    if not j['anim'] or (only and j['key'] not in only): continue
    an = j['anim']
    parts = []
    for p in j['parts']:
        m = part_mesh(p).to_mesh()
        v = np.round(np.array(m.vert_properties)[:, :3], 5)
        parts.append({'name': p['name'], 'color': p['color'], 'v': v.flatten().tolist(),
                      'f': np.array(m.tri_verts).flatten().tolist()})
    n = int(round(an['duration'] * FPS)) + 1
    frames = []
    for i in range(n):
        t = i / FPS
        ps = pose(an, t)
        fr = {'m': {}, 'h': []}
        for p in j['parts']:
            M, vis = ps.get(p['name'], (np.eye(4), True))
            if not vis: fr['h'].append(p['name'])
            if not np.allclose(M, np.eye(4)): fr['m'][p['name']] = np.round(M, 5).flatten().tolist()
        pos, tgt = cam_at(an['cam'], t)
        fr['cam'] = [pos, tgt]
        fr['cap'] = next((c[2] for c in an['captions'] if c[0] <= t < c[1]), an['captions'][-1][2])
        frames.append(fr)
    json.dump({'title': j['title'], 'parts': parts, 'frames': frames}, open(f"scene_{j['key']}.json", 'w'))
    print(j['key'], len(parts), 'parts', n, 'frames')
