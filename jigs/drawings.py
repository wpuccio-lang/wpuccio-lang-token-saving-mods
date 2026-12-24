"""Printable shop drawings for the box jigs (sheets J2-J9), built from jigs.json.
Views are rendered from the same meshes Fusion was built from; dimensions use spec coordinates."""
import json, math, base64, io, subprocess, sys
import numpy as np
from fractions import Fraction
from PIL import Image, ImageFilter
from geom import part_mesh

DPI = 400
S2 = math.sqrt(2)
JIGS = {j['key']: j for j in json.load(open('jigs.json'))}
BASIS = {
    'top':   ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    'front': ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
    'back':  ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
    'right': ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
    'left':  ((0, -1, 0), (0, 0, 1), (-1, 0, 0)),
}
def iso_basis(d):
    d = np.array(d, float); d /= np.linalg.norm(d)
    r = np.cross((0, 0, 1), d); r /= np.linalg.norm(r)
    return tuple(r), tuple(np.cross(d, r)), tuple(d)

def frac(x, unit='"'):
    x = abs(x)
    f = Fraction(round(x * 64), 64)
    if abs(float(f) - x) > 0.003:
        return f'{x:.3f}{unit}'
    w, r = divmod(f, 1)
    w = int(w)
    if r == 0: return f'{w}{unit}'
    return (f'{w} ' if w else '') + f'{r.numerator}/{r.denominator}{unit}'

MESH = {}
def meshes(key, names=None, pred=None, refs=()):
    out = []
    for p in JIGS[key]['parts']:
        if p['name'] in refs: pass
        elif not p['fusion'] or p['ref']: continue
        if names and not any(n in p['name'] for n in names): continue
        if pred and not pred(p['name']): continue
        if p['name'] + key not in MESH:
            m = part_mesh(p).to_mesh()
            MESH[p['name'] + key] = (np.array(m.vert_properties)[:, :3], np.array(m.tri_verts))
        out.append(MESH[p['name'] + key])
    return out

class View:
    def __init__(self, sheet, key, kind, scale, X, Y, names=None, pred=None, hidden=True, crop=None, label=None, margin=0.06, ldy=.22, refs=()):
        self.sheet, self.scale, self.X, self.Y = sheet, scale, X, Y
        self.R, self.U, self.D = (BASIS[kind] if isinstance(kind, str) else iso_basis(kind))
        self.ms = meshes(key, names, pred, refs)
        P = np.vstack([m[0] for m in self.ms])
        u, v, w = P @ np.array(self.R), P @ np.array(self.U), P @ np.array(self.D)
        if crop:   # (u0, u1, v0, v1) in model units
            u0, u1, v0, v1 = crop
        else:
            u0, u1, v0, v1 = u.min(), u.max(), v.min(), v.max()
        self.uc, self.vc, self.wc = (u0 + u1) / 2, (v0 + v1) / 2, (w.min() + w.max()) / 2
        self.wIn = (u1 - u0) * scale + 2 * margin
        self.hIn = (v1 - v0) * scale + 2 * margin
        self.id = f'{sheet.num}_{len(sheet.views)}'
        self.hidden = hidden
        sheet.views.append(self)
        if label:
            sheet.text(X, Y + self.hIn / 2 + ldy, label, size=.085, bold=True, anchor='middle')
            sheet.labels = getattr(sheet, 'labels', []) + [sheet.boxes[-1]]

    def job(self):
        return {'id': self.id, 'meshes': [{'v': m[0].flatten().round(5).tolist(), 'f': m[1].flatten().tolist()} for m in self.ms],
                'view': {'right': self.R, 'up': self.U, 'dir': self.D, 'uc': self.uc, 'vc': self.vc, 'wc': self.wc,
                         'wIn': self.wIn, 'hIn': self.hIn, 'scale': self.scale, 'dpi': DPI, 'hidden': self.hidden}}

    def p(self, pt):
        pt = np.array(pt, float)
        return (self.X + (pt @ np.array(self.R) - self.uc) * self.scale, self.Y - (pt @ np.array(self.U) - self.vc) * self.scale)

class Sheet:
    def __init__(self, num, title, material, scale_note='AS NOTED'):
        self.num, self.title, self.material, self.scale_note = num, title, material, scale_note
        self.views, self.svg = [], []
    # --- primitives (paper inches) ---
    def line(self, x1, y1, x2, y2, w=.006, dash=None, color='black'):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.svg.append(f'<line x1="{x1:.4f}" y1="{y1:.4f}" x2="{x2:.4f}" y2="{y2:.4f}" stroke="{color}" stroke-width="{w}"{d}/>')
    def text(self, x, y, s, size=.085, bold=False, anchor='start', rot=None, color='black', italic=False):
        self.boxes = getattr(self, 'boxes', [])
        if not rot and s.strip():
            w = .52 * size * len(s)
            x0 = x - (w / 2 if anchor == 'middle' else w if anchor == 'end' else 0)
            self.boxes.append((x0, y - size * .75, x0 + w, y + size * .2, s))
        s = s.replace('&', '&amp;').replace('<', '&lt;')
        t = f' transform="rotate({rot} {x:.4f} {y:.4f})"' if rot else ''
        self.svg.append(f'<text x="{x:.4f}" y="{y:.4f}" font-size="{size}" text-anchor="{anchor}"'
                        f'{" font-weight=\"bold\"" if bold else ""}{" font-style=\"italic\"" if italic else ""} fill="{color}"{t}>{s}</text>')
    def arrow(self, x, y, dx, dy):
        n = math.hypot(dx, dy); dx, dy = dx / n, dy / n
        L, Wd = .075, .022
        self.svg.append(f'<polygon points="{x:.4f},{y:.4f} {x - dx*L - dy*Wd:.4f},{y - dy*L + dx*Wd:.4f} {x - dx*L + dy*Wd:.4f},{y - dy*L - dx*Wd:.4f}" fill="black"/>')
    def poly(self, pts, w=.008, fill='none', dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.svg.append(f'<polygon points="{" ".join(f"{x:.4f},{y:.4f}" for x, y in pts)}" fill="{fill}" stroke="black" stroke-width="{w}"{d}/>')

    # --- dimensions ---
    def dim(self, v, a, b, axis, off, text=None, tpos=None, at=None):
        """axis 'h': horizontal on paper, dim line at off (paper in) from the outer point (neg = up).
           axis 'v': vertical on paper, off neg = left. text overrides the measured value."""
        (x1, y1), (x2, y2) = v.p(a), v.p(b)
        if axis == 'h':
            y = at if at is not None else (min(y1, y2) if off < 0 else max(y1, y2)) + off
            for x, yy in ((x1, y1), (x2, y2)):
                s = 1 if y > yy else -1
                self.line(x, yy + s * .03, x, y + s * .05, w=.004)
            dist = abs(x2 - x1) / v.scale
            lab = text or frac(dist)
            xl, xr = sorted((x1, x2))
            self.line(xl, y, xr, y, w=.005)
            tw = .055 * len(lab)
            if xr - xl > .2:
                self.arrow(xl, y, -1, 0); self.arrow(xr, y, 1, 0)
            else:
                self.arrow(xl, y, 1, 0); self.arrow(xr, y, -1, 0)
                self.line(xl - .15, y, xr + .15, y, w=.005)
            tx = (xl + xr) / 2 if (tpos is None) else tpos
            if xr - xl < tw * .95 and tpos is None: tx = xr + .14 + tw / 2
            self.text(tx, y - .03, lab, size=.085, anchor='middle')
        else:
            x = at if at is not None else (min(x1, x2) if off < 0 else max(x1, x2)) + off
            for xx, yy in ((x1, y1), (x2, y2)):
                s = 1 if x > xx else -1
                self.line(xx + s * .03, yy, x + s * .05, yy, w=.004)
            dist = abs(y2 - y1) / v.scale
            lab = text or frac(dist)
            yt, yb = sorted((y1, y2))
            self.line(x, yt, x, yb, w=.005)
            if yb - yt > .2:
                self.arrow(x, yt, 0, -1); self.arrow(x, yb, 0, 1)
            else:
                self.arrow(x, yt, 0, 1); self.arrow(x, yb, 0, -1)
                self.line(x, yt - .15, x, yb + .15, w=.005)
            tw = .055 * len(lab)
            ty = (yt + yb) / 2 if tpos is None else tpos
            if yb - yt < tw * .95 and tpos is None: ty = yt - .14 - tw / 2
            self.text(x - .03, ty, lab, size=.085, anchor='middle', rot=-90)

    def note(self, v, pt, dx, dy, s, size=.08):
        x, y = v.p(pt) if v else pt
        tx, ty = x + dx, y + dy
        self.line(x, y, tx, ty, w=.004)
        self.svg.append(f'<circle cx="{x:.4f}" cy="{y:.4f}" r=".012" fill="black"/>')
        anchor = 'start' if dx >= 0 else 'end'
        self.line(tx, ty, tx + (.06 if dx >= 0 else -.06), ty, w=.004)
        lines = s.split('\n')
        for i, ln in enumerate(lines):
            self.text(tx + (.09 if dx >= 0 else -.09), ty + .03 + (i - (len(lines) - 1) / 2) * .12, ln, size=size, anchor=anchor)

    # --- right column ---
    def column(self, cut, notes):
        x0, x1, y = 6.9, 10.5, .78
        self.text(x0, y, 'CUT LIST (finished sizes, T × W × L)', size=.11, bold=True); y += .2
        for q, nm, sz in cut:
            self.text(x0, y, str(q), size=.085); self.text(x0 + .25, y, nm, size=.085); self.text(x1, y, sz, size=.085, anchor='end')
            y += .155
        y += .15
        self.text(x0, y, 'NOTES', size=.11, bold=True); y += .2
        for i, n in enumerate(notes, 1):
            words, line, first = n.split(), '', True
            for w_ in words:
                if len(line) + len(w_) + 1 > 58:
                    self.text(x0 + (0 if first else .18), y, (f'{i}. ' if first else '') + line, size=.085); y += .14; line, first = w_, False
                else:
                    line = (line + ' ' + w_).strip()
            self.text(x0 + (0 if first else .18), y, (f'{i}. ' if first else '') + line, size=.085); y += .17
        assert y < 6.95, f'{self.title}: notes run into the title block ({y:.2f})'

    def frame(self):
        s = ['<rect x="0.375" y="0.375" width="10.25" height="7.75" fill="none" stroke="black" stroke-width="0.03"/>',
             '<rect x="6.9" y="7.0" width="3.725" height="1.125" fill="none" stroke="black" stroke-width="0.02"/>',
             '<line x1="6.9" y1="7.42" x2="10.625" y2="7.42" stroke="black" stroke-width="0.006"/>',
             '<line x1="6.9" y1="7.78" x2="10.625" y2="7.78" stroke="black" stroke-width="0.006"/>',
             '<line x1="8.6" y1="7.78" x2="8.6" y2="8.125" stroke="black" stroke-width="0.006"/>',
             '<line x1="9.6" y1="7.78" x2="9.6" y2="8.125" stroke="black" stroke-width="0.006"/>']
        self.svg[:0] = s
        T = self.text
        T(6.98, 7.17, 'PROJECT', .06); T(6.98, 7.35, "Pa's Treasures", .15, True)
        T(9.3, 7.17, 'Chopstick case jigs', .075)
        T(6.98, 7.53, 'TITLE', .06); T(6.98, 7.70, self.title, .13 if len(self.title) < 34 else .11, True)
        T(6.98, 7.89, 'MATERIAL', .06); T(6.98, 8.05, self.material, min(.075, 1.58 / (.52 * len(self.material))))
        T(8.68, 7.89, 'SCALE · UNITS', .06); T(8.68, 8.05, f'{self.scale_note} · IN', .085)
        T(9.68, 7.89, 'DATE · SHEET', .06); T(9.68, 8.05, f'2026-12-23 · {self.num}', .075)

    def check(self):
        bad = []
        B = [b for b in getattr(self, 'boxes', [])]
        for b in B:
            if b[0] < .42 or b[2] > 10.58 or b[1] < .42 or b[3] > 8.08: bad.append(f'off page: {b[4]!r}')
            if b[2] > 6.85 and b[0] < 6.85 and b[1] < 7.0: bad.append(f'crosses column: {b[4]!r}')
        for i, a in enumerate(B):
            for b in B[i + 1:]:
                if a[0] < b[2] - .01 and b[0] < a[2] - .01 and a[1] < b[3] - .01 and b[1] < a[3] - .01:
                    bad.append(f'overlap: {a[4]!r} / {b[4]!r}')
        for v in self.views:
            vx0, vy0, vx1, vy1 = v.X - v.wIn / 2, v.Y - v.hIn / 2, v.X + v.wIn / 2, v.Y + v.hIn / 2
            if vx0 < .4 or vx1 > 6.85 or vy0 < .4 or vy1 > 8.1: bad.append(f'view {v.id} outside area ({vx0:.2f},{vy0:.2f},{vx1:.2f},{vy1:.2f})')
        for lb in getattr(self, 'labels', []):
            for v in self.views:
                m = .09
                if lb[0] < v.X + v.wIn / 2 - m and v.X - v.wIn / 2 + m < lb[2] and lb[1] < v.Y + v.hIn / 2 - m and v.Y - v.hIn / 2 + m < lb[3]:
                    bad.append(f'label {lb[4]!r} over view {v.id}')
        for x in bad: print(self.num, x)
        return bad

    def render_svg(self):
        imgs = []
        for v in self.views:
            im = Image.open(f'dviews/{v.id}.png').convert('L').filter(ImageFilter.MinFilter(3))
            a = im.point(lambda p: 255 - p)
            rgba = Image.merge('RGBA', (im.point(lambda p: 0), im.point(lambda p: 0), im.point(lambda p: 0), a))
            buf = io.BytesIO(); rgba.save(buf, 'PNG', optimize=True)
            b64 = base64.b64encode(buf.getvalue()).decode()
            imgs.append(f'<image x="{v.X - v.wIn/2:.4f}" y="{v.Y - v.hIn/2:.4f}" width="{v.wIn:.4f}" height="{v.hIn:.4f}" '
                        f'preserveAspectRatio="none" href="data:image/png;base64,{b64}"/>')
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="11in" height="8.5in" viewBox="0 0 11 8.5" '
                'font-family="Helvetica, Arial, sans-serif" style="page-break-after:always">'
                + ''.join(imgs) + ''.join(self.svg) + '</svg>')

SHEETS = []
def sheet(*a, **k):
    s = Sheet(*a, **k); SHEETS.append(s); return s

HX, HY, T = 5.25, 1.1875, 5/16

# =====================================================================
# J2 GLUE-UP SQUARING FRAME
# =====================================================================
s = sheet('J2', 'Glue-up squaring frame', 'Birch ply · oak · hard maple')
K = 'glueup'
top = View(s, K, 'top', 3/8, 3.55, 2.45, label='TOP VIEW · 3/8" = 1"', ldy=.64)
s.dim(top, (-6.5, 2.25, 0), (7.5, 2.25, 0), 'h', -.42)
s.dim(top, (-5.25, 1.1875, 0), (5.25, 1.1875, 0), 'h', -.2, text='10 1/2" relief holes')
s.dim(top, (7.5, -3.25, 0), (7.5, 2.25, 0), 'v', 0, at=top.X + top.wIn / 2 + .42)
s.dim(top, (5.5, 2.25, 0), (5.5, 1.1875, 0), 'v', 0, at=top.X + top.wIn / 2 + .18)
s.dim(top, (-5.25, -1.1875, 0), (-5.25, 1.1875, 0), 'v', -.68, text='2 3/8"')
for a, b in ((-6.5, -5.0), (-5.0, -1.0), (-1.0, 1.0), (1.0, 5.0)):
    s.dim(top, (a, -3.25, 0), (b, -3.25, 0), 'h', .2)
s.dim(top, (-6.5, -3.0, 0), (-5.25, -3.0, 0), 'h', .45, text='1 1/4"')
s.note(top, (5.25, -1.1875, 0), .45, .9, 'Ø1/2" relief hole at\neach case corner (4)')
fr = View(s, K, 'front', 3/8, 3.55, 4.8, label='FRONT VIEW · 3/8" = 1"')
s.dim(fr, (7.5, 0, -.719), (7.5, 0, 0), 'v', .2)
s.dim(fr, (-6.5, 0, 0), (-6.5, 0, 1.25), 'v', -.2)
det = View(s, K, 'top', 1/2, 2.0, 6.4, names=['front 1'], label='DETAIL · CLEAT + WEDGE · 1/2" = 1"', ldy=.42)
s.dim(det, (-5.0, -3.0, 0), (-1.0, -3.0, 0), 'h', .18)
s.dim(det, (-5.5, -1.6875, 0), (-1.25, -1.6875, 0), 'h', -.15)
s.dim(det, (-5.5, -1.6875, 0), (-5.5, -2.625, 0), 'v', -.12)
s.dim(det, (-1.25, -1.6875, 0), (-1.25, -2.094, 0), 'v', .5)
s.text(2.0, 7.35, 'Wedge and cleat faces slope 1 in 8 (7.1°). Same pair at the end.', .075, anchor='middle')
View(s, K, (1, -1.3, 1.1), .21, 5.2, 6.3, hidden=False, label='ISOMETRIC (not to scale)')
s.column([
    (1, 'Base, Baltic birch ply', '23/32 × 5 1/2 × 14'),
    (1, 'Back fence, oak', '3/4 × 1 1/4 × 10 1/2'),
    (1, 'End fence, oak', '3/4 × 1 1/4 × 2 7/16'),
    (1, 'Front caul, maple', '1/2 × 1 1/4 × 9 1/2'),
    (1, 'End caul, maple', '1/2 × 1 1/4 × 2'),
    (3, 'Cleats, oak (2 front, 1 end)', '3/4 × 1 1/8 × 4, sloped'),
    (3, 'Wedges, maple', '3/4 × 15/16 × 4 1/4, 1:8'),
    ('–', '#8 × 1 1/4 flat-head screws', 'about 14'),
], [
    'Fences and cleats are glued and screwed to the base from below (countersunk). Cauls and wedges stay loose.',
    'The back fence face is the case back; the end fence face is the closed end. Set them square to each other with a drafting square before the glue sets, then check with an engineer square on the first case.',
    'The four Ø1/2 relief holes sit under the case corners, so squeeze-out drops through instead of gluing the case to the jig.',
    'Wax the fences, cauls and base, or cover them with packing tape, so glue releases.',
    'Use: case against the back and end fences, caul on the front and open end, then tap the wedges in. Light taps only: the 1:8 slope multiplies force about 8 times.',
    'Fits all three cases (10 1/2 × 2 3/8). Measure the diagonals after wedging: equal within 1/64.',
    'The wedges take up about ±1/16 in case width. The Inrō (1 3/4 tall) stands above the 1 1/4 fences: keep it flat on the base; if the top edge opens, use 1 3/4 tall cauls.',
])

# =====================================================================
# J3 SHOOTING BOARD
# =====================================================================
s = sheet('J3', 'Shooting board, 45° donkey-ear ramp', 'Birch ply · quartersawn oak')
K = 'shooting'
top = View(s, K, 'top', 1/4, 3.35, 1.97, label='TOP VIEW · 1/4" = 1"', ldy=.33)
s.dim(top, (0, 4.625, 0), (20, 4.625, 0), 'h', -.22)
s.dim(top, (20, -4.625, 0), (20, 4.625, 0), 'v', .45)
s.dim(top, (20, -4.625, 0), (20, -2, 0), 'v', .2)
s.dim(top, (0, -4.625, 0), (16, -4.625, 0), 'h', .2)
s.dim(top, (16, -4.625, 0), (17, -4.625, 0), 'h', .2)
s.dim(top, (12.75, .75, 0), (16, .75, 0), 'h', -.62)
s.text(2.3, 2.97, 'Plane rides here, along the bed edge', .075, anchor='middle', italic=True)
fr = View(s, K, 'front', 1/4, 3.35, 4.6, label='FRONT VIEW · 1/4" = 1"', ldy=.14)
s.dim(fr, (20, 0, -.75), (20, 0, 0), 'v', .2, tpos=fr.p((20, 0, -.75))[1] + .2)
s.dim(fr, (20, 0, 0), (20, 0, .75), 'v', .45, tpos=fr.p((20, 0, .75))[1] - .2)
s.dim(fr, (17, 0, .75), (17, 0, 2.25), 'v', .2)
s.dim(fr, (12.75, 0, .75), (12.75, 0, 5.75), 'v', -.2, text='5"')
lv = View(s, K, 'left', 1/4, 2.6, 6.75, label='END VIEW FROM THE LEFT · 1/4" = 1"', ldy=.42)
s.dim(lv, (0, 3.03125, .75), (0, 3.03125, 5.75), 'v', -.2, text='5"')
s.dim(lv, (0, -1.96875, .75), (0, 3.03125, .75), 'h', -.15, at=lv.Y - lv.hIn / 2 - .12, text='5"')
s.dim(lv, (0, -4.625, -.75), (0, -2, -.75), 'h', .22)
s.note(lv, (0, .5, 3.22), .55, -.45, '45° ramp face,\n5" legs')
View(s, K, (1, -1.2, 1.0), .085, 5.55, 6.55, hidden=False, label='ISOMETRIC, INRŌ SIDE ON THE RAMP', refs=['Workpiece: Inro side (cherry)'])
s.column([
    (1, 'Base, Baltic birch ply', '3/4 × 9 1/4 × 20'),
    (1, 'Bed, Baltic birch ply', '3/4 × 6 5/8 × 20'),
    (1, 'Fence, quartersawn oak', '1 × 1 1/2 × 6 5/8'),
    (1, 'Ramp, oak or glued-up birch, 45°', '5 legs × 3 1/4'),
    ('–', '#8 × 1 1/4 screws, glue', ''),
], [
    'The bed edge is the plane track: joint it dead straight before gluing the bed to the base.',
    'Fence exactly 90° to the bed edge. Shoot a test piece, flip it and check against a square; shim or plane the fence until it is perfect.',
    'Fence: glue and screw from below, then cut a kerf into its front end by running the plane once.',
    'The ramp drops in against the fence for Inrō miters, with the long point (outside face) down. Its toe stops 1/32 short of the bed edge so the plane sole never hits it. The 5 in legs carry 7 in of the 10 1/2 side; press down near the cut.',
    'Two screws through the ramp into the bed, no glue, so it lifts out for square work.',
    'Wax the plane track and the plane sole. Keep the iron sharp and set fine.',
    'Use: Sashi and Kumiko ends square to length; Inrō sides and ends to a crisp 45°.',
    'Check the ramp face with a 45° drafting triangle before the first screw goes in.',
])

# =====================================================================
# J4 SPLINE CRADLE
# =====================================================================
s = sheet('J4', 'Keyed-miter spline cradle (Inrō)', 'Birch ply · oak · hard maple spacers')
K = 'spline'
core = lambda n: not n.startswith('Spacer')
bk = View(s, K, 'back', 1/4, 2.75, 1.95, pred=core, label='VIEW FROM THE BLADE SIDE · 1/4" = 1"', ldy=.5)
s.dim(bk, (4.5, 1.75, 0), (-9.75, 1.75, 0), 'h', .2)
s.dim(bk, (3, 1.75, 5.5), (-5.25, 1.75, 5.5), 'h', -.5)
s.dim(bk, (-9.75, 1.75, 0), (-9.75, 1.75, .5), 'v', .15)
s.dim(bk, (-9.75, 1.75, 0), (-9.75, 1.75, 2.0), 'v', .42)
s.dim(bk, (-5.25, 1.75, 2.0), (-9.75, 1.75, 2.0), 'h', -.15)
s.dim(bk, (-5.25, 1.75, 0), (-5.25, 1.75, 5.5), 'v', 0, at=bk.X + bk.wIn / 2 + .7)
s.dim(bk, (3, 1.75, 0), (3, 1.75, 3), 'v', -.22)
s.dim(bk, (4.5, 1.75, 0), (4.5, 1.75, 6.75), 'v', -.25)
s.dim(bk, (2, 1.75, 3), (3, 1.75, 3), 'h', -.15)
s.note(bk, (-1.5, 1.75, 2.5), .55, -.75, '90° V')
s.note(bk, (-7.5, 1.75, 1.2), -.05, 1.17, 'Blade guard block')
sd = View(s, K, 'right', 1/4, 6.05, 1.95, pred=core, label='SIDE VIEW · 1/4" = 1"', ldy=.85)
s.dim(sd, (0, -2.875, 0), (0, 1.75, 0), 'h', .2)
s.dim(sd, (0, -2.875, 0), (0, 0, 0), 'h', .48, text='2 7/8"')
s.text(sd.X - .1, sd.Y + sd.hIn / 2 + .62, 'fence to blade', .07, anchor='middle', italic=True)
s.dim(sd, (0, -2.3125, 6.75), (0, -1.5625, 6.75), 'h', -.2)
s.dim(sd, (0, -1.5625, 5.5), (0, 1.75, 5.5), 'h', -.2)
s.note(sd, (0, -2.875, .25), -.15, .55, 'Rides the rip fence')
tp = View(s, K, 'top', 1/4, 2.75, 4.75, pred=core, label='TOP VIEW · 1/4" = 1"', ldy=.45)
s.note(tp, (-3.0, 0, .5), .0001, .85, 'Kerf: cut through on the first pass')
sp = View(s, K, 'front', 3/8, 5.8, 4.85, names=['Spacer'], label='DIAMOND SPACERS · 3/8" = 1"')
s.text(5.8, 5.62, 'Square 1 1/2 × 1 1/2, stood on a corner.', .075, anchor='middle')
s.text(5.8, 5.75, '3/4 thick = middle key · 1 1/8 thick = low key', .075, anchor='middle')
View(s, K, (-1, 1.4, .9), .12, 3.4, 6.95, pred=core, hidden=False, label='ISOMETRIC, CASE IN THE V', ldy=.12,
     refs=['Workpiece: Inro closed case (cherry), 0 slots'])
s.column([
    (1, 'Carriage base, Baltic birch', '1/2 × 4 5/8 × 14 1/4'),
    (1, 'V cradle, glued-up birch or oak', '3 5/16 × 5 × 8 1/4'),
    (1, 'Back plate, Baltic birch', '3/4 × 5 × 8 1/4'),
    (1, 'Handle, oak', '3/4 × 1 × 1 1/4'),
    (1, 'Blade guard block, oak', '1 1/2 × 2 × 4 1/2'),
    (1, 'Spacer, maple (middle key)', '3/4 × 1 1/2 × 1 1/2'),
    (1, 'Spacer, maple (low key)', '1 1/8 × 1 1/2 × 1 1/2'),
    ('–', '#8 × 1 1/4 screws, glue', ''),
], [
    'Glue and screw the cradle and back plate to the base BEFORE the first cut: the kerf splits the base and cradle in two.',
    'V cradle: two 45° faces meeting 1 in above the table. The long face (4 1/2 out, 5 1/2 tall) carries the 10 1/2 side so the case sits on its own; the short face takes the end. Check with a 90° square in the V.',
    'Fence: 2 7/8 from the fence to the blade centre. Blade 1 1/4 above the table (1/4 into the case corner, for a 1/4 deep slot). Never move the fence between cuts.',
    'Case corner-down in the V, bottom against the back plate: cut = high key (1 9/16 from the bottom, in the lid).',
    'Add the 3/4 spacer behind the case: middle key (13/16). Use the 1 1/8 spacer: low key (7/16).',
    'Cut all four corners at one setting before changing spacers. Push with the handle until the blade is buried in the guard block (clamp a stop on the rip fence there; 4 1/2 long covers the whole exposed arc of a 10 in blade), lift the case off, return.',
    'Use a flat-top 1/8 rip blade for square-bottomed slots.',
])

# =====================================================================
# J5 BOX-JOINT SLED
# =====================================================================
s = sheet('J5', 'Box-joint sled, 1/4" fingers (Kumiko)', 'Birch ply · oak · hard maple key and spacer')
K = 'boxjoint'
tp = View(s, K, 'top', 3/8, 3.15, 1.95, label='TOP VIEW · 3/8" = 1"', ldy=.52)
s.dim(tp, (-6, 2, 0), (6, 2, 0), 'h', -.22)
s.dim(tp, (6, -3, 0), (6, 2, 0), 'v', .25)
s.dim(tp, (-4.5, -3, 0), (0, -3, 0), 'h', .25, text='4 1/2" (match your table)')
s.dim(tp, (-6, -.75, 0), (-6, 0, 0), 'v', -.2)
s.note(tp, (-4.5, -2.0, 0), 1.0, .3, 'Runner under the base')
bk = View(s, K, 'back', 3/8, 3.15, 4.6, pred=lambda n: 'Spacer' not in n, label='VIEW FROM THE WORKPIECE SIDE · 3/8" = 1"', ldy=.3)
s.dim(bk, (-6, 2, .5), (-6, 2, 4.5), 'v', .2)
s.dim(bk, (-4.125, 2, -.375), (-4.125, 2, 0), 'v', 0, at=bk.X + bk.wIn / 2 - .2, text='3/8"', tpos=bk.p((0, 0, -.375))[1] + .2)
s.dim(bk, (6, 2, 0), (6, 2, .5), 'v', -.2, tpos=bk.p((0, 0, .5))[1] - .22)
dt = View(s, K, 'back', 1.0, 2.6, 6.6, pred=lambda n: 'Spacer' not in n, crop=(-1.2, 1.2, .3, 1.2), label='DETAIL AT THE KEY · FULL SIZE', ldy=.42)
s.dim(dt, (.125, 2, .8125), (-.125, 2, .8125), 'h', -.35, text='1/4"')
s.dim(dt, (.375, 2, .8125), (.625, 2, .8125), 'h', -.35, text='1/4"')
s.dim(dt, (.125, 2, .5), (.375, 2, .5), 'h', .25, text='1/4"')
s.dim(dt, (.625, 2, .5), (.625, 2, .8125), 'v', -.3)
s.text(dt.p((0, 0, .8125))[0], dt.p((0, 0, .8125))[1] - .5, 'slot', .07, anchor='middle', italic=True)
s.text(dt.p((.5, 0, .8125))[0], dt.p((.5, 0, .8125))[1] - .5, 'key', .07, anchor='middle', italic=True)
s.note(dt, (-.12, 2, .8125), .75, -.2, 'Bit 5/16 above the sled\n= wall thickness')
s.column([
    (1, 'Sled base, Baltic birch', '1/2 × 5 × 12'),
    (1, 'Runner, oak (fit to miter slot)', '3/8 × 3/4 × 5'),
    (1, 'Fence, Baltic birch', '3/4 × 4 × 12'),
    (1, 'Index key, maple', '5/16 × 1/4 × 3/4'),
    (1, 'Handle block, oak', '1 3/4 × 1 × 1 13/16'),
    (1, 'Spacer stick, maple', '5/16 × 1/4 × 2 1/2'),
    ('–', '#8 screws, glue', ''),
], [
    'Runner first: plane it to slide in the miter slot with no play. Screw the base to it so the bit sits where the 4 1/2 dimension says; your table sets the real number.',
    'Fence square to the runner. Make the first cut through fence and base, then glue the key exactly 1/4 from that slot (use a 1/4 drill bit as a spacer).',
    'Bit: 1/4 straight or up-spiral, 5/16 above the sled base (check with the setup block 5/16 step).',
    'Workpiece in front of the fence, fence behind: the bit exits into the fence, so no tear-out on the walnut.',
    'Ends: first cut with the spacer stick between key and work (slot right at the edge). Sides: start against the key with no spacer. Then hop each new slot over the key.',
    'Make a test corner in poplar first. Too tight: shave the key side; too loose: new key.',
    'The 10 1/2 sides stand 6 1/2 above the 4 in fence: clamp each piece to the fence (toggle or spring clamp) for every cut. Mark the bottom edge on every piece and always register it on the key.',
])

# =====================================================================
# J6 PEG DRILLING CAPS
# =====================================================================
s = sheet('J6', 'Peg drilling caps (Sashi, Kumiko)', 'Hard maple · 5/32 OD × 1/8 ID brass tube bushings')
K = 'pegs'
SC = .65
st = View(s, K, 'top', SC, 1.85, 2.3, names=['Sashi', 'S+', 'S-'], label='SASHI CAP · TOP · 0.65 SCALE')
s.dim(st, (3.75, 1.945, 1.5), (6.0, 1.945, 1.5), 'h', -.2)
s.dim(st, (5.25, 1.945, 1.5), (6.0, 1.945, 1.5), 'h', -.45)
s.dim(st, (6.0, -1.945, 1.5), (6.0, 1.945, 1.5), 'v', .25)
s.dim(st, (4.0, -1.1953, 1.5), (4.0, 1.1953, 1.5), 'v', 0, at=st.X - st.wIn / 2 - .2, text='2 25/64"')
sf = View(s, K, 'front', SC, 1.85, 4.75, names=['Sashi', 'S+', 'S-'], label='SASHI CAP · FRONT · 0.65 SCALE')
s.dim(sf, (3.75, -2, 0), (3.75, -2, .5), 'v', -.2)
s.dim(sf, (3.75, -2, 0), (3.75, -2, 1.0), 'v', -.42)
s.dim(sf, (6, -2, 0), (6, -2, 1.5), 'v', .2)
OY = -6.0
kt = View(s, K, 'top', SC, 4.85, 2.3, names=['Kumiko', 'K+', 'K-'], label='KUMIKO CAP · TOP · 0.65 SCALE')
s.dim(kt, (3.25, OY + 1.5625, 1.75), (5.625, OY + 1.5625, 1.75), 'h', -.2)
s.dim(kt, (5.625, OY - 1.5625, 1.75), (5.625, OY + 1.5625, 1.75), 'v', .25)
s.dim(kt, (5.09375, OY - 1.03125, 1.75), (5.09375, OY + 1.03125, 1.75), 'v', 0, at=kt.X - kt.wIn / 2 - .2)
s.dim(kt, (3.25, OY - 1.1953125, 1.75), (3.25, OY + 1.1953125, 1.75), 'v', 0, at=kt.X - kt.wIn / 2 - .5, text='2 25/64" lips')
kf = View(s, K, 'front', SC, 4.85, 4.75, names=['Kumiko', 'K+', 'K-'], label='KUMIKO CAP · FRONT · 0.65 SCALE')
s.dim(kf, (5.625, OY, .75), (5.625, OY, 1.75), 'v', .2)
s.dim(kf, (3.25, OY, 1.25), (3.25, OY, 1.75), 'v', -.2)
s.dim(kf, (5.25, OY, .75), (5.625, OY, .75), 'h', 0, at=kf.Y - kf.hIn / 2 - .12)
View(s, K, (1, -1.3, 1.0), .28, 3.35, 6.65, pred=lambda n: True, hidden=False, label='ISOMETRIC', ldy=.15)
s.column([
    (1, 'Sashi cap, maple (U)', '1 1/2 tall, see views'),
    (1, 'Kumiko cap, maple (lipped plate)', '1 tall, see views'),
    (6, 'Brass tube, 5/32 OD × 1/8 ID', '3/4 long'),
    ('–', '1/8 brad-point drill', ''),
], [
    'Sashi cap: inside width 2 25/64 = case + 1/64. Holes 5/32 in from the inside end face, at 1/2 and 1 above the bottom.',
    'Drill the 5/32 bushing holes on the drill press with the cap clamped square; glue the brass tubes in flush with CA or epoxy.',
    'Sashi: the cap drops over either end of the glued case. Drill 1/8 × 11/16 deep through each bushing (tape flag on the bit): the hole crosses the end grain of the end piece. Four pegs per end.',
    'Kumiko: case upside down, cap on the bottom with the lips on the end and both sides. Holes 5/32 in from the end and side lips. Lips 2 25/64 apart (case + 1/64): push the cap against one side lip as you drill. Trim the finger ends flush first. Drill 1/8 × 1/2 deep through the 1/4 bottom into the side finger, then turn the cap end for end.',
    'Holes land in the centre of the 5/16 wall every time.',
])

# =====================================================================
# J7 KUMIKO LID FIXTURE
# =====================================================================
s = sheet('J7', 'Kumiko lid CNC fixture (Op 1 / Op 2)', '23/32 birch ply · oak cams')
K = 'lidfix'
tp = View(s, K, 'top', 3/8, 3.6, 2.95, label='TOP VIEW · 3/8" = 1"', ldy=.5)
s.dim(tp, (-7.5, 5.75, 0), (7.5, 5.75, 0), 'h', -.22)
s.dim(tp, (-7.5, -5.75, 0), (-7.5, 5.75, 0), 'v', -.2)
for c in (1.3925, 4.1775, -1.3925, -4.1775):
    s.dim(tp, (7.5, 0, 0), (7.5, c, 0), 'v', .18 + .2 * (abs(c) > 2), text=f'{abs(c):.4f}')
s.dim(tp, (0, -5.75, 0), (6.005, -5.75, 0), 'h', .2, text='6.005" cam pivot')
for c, t in ((4.1775, 'OP 1 · lid bottom up · 1/8 deep'), (1.3925, 'OP 1 · lid bottom up · 1/8 deep'),
             (-1.3925, 'OP 2 · lid top up on the island'), (-4.1775, 'OP 2 · lid top up on the island')):
    x, y = tp.p((0, c, 0))
    s.text(x, y + .03, t, .075, anchor='middle', color='#444')
# section through an Op 2 pocket, drawn 1:1
X0, Y0, sc = 1.1, 7.0, 1.0
def P(y, z): return (X0 + (y + 1.6) * sc, Y0 - z * sc)
s.text(2.7, 6.42, 'SECTION THROUGH AN OP 2 POCKET · FULL SIZE', .085, True, 'middle')
s.poly([P(-1.6, 0), P(-1.2075, 0), P(-1.2075, -.25), P(-.90125, -.25), P(-.90125, -.031), P(.90125, -.031), P(.90125, -.25),
        P(1.2075, -.25), P(1.2075, 0), P(1.6, 0), P(1.6, -.719), P(-1.6, -.719)], w=.01, fill='url(#hatch)')
s.poly([P(-1.1875, -.25), P(-.90625, -.25), P(-.90625, 0), P(.90625, 0), P(.90625, -.25), P(1.1875, -.25), P(1.1875, .375), P(-1.1875, .375)], w=.008, dash='.04 .025')
s.text(P(0, .2)[0], P(0, .2)[1], 'lid (phantom), top up', .07, anchor='middle', italic=True)
s.text(P(1.6, -.12)[0] + .1, P(1.6, -.12)[1] + .03, '1/4" pocket', .07)
s.text(P(1.6, -.45)[0] + .1, P(1.6, -.45)[1] + .03, '23/32" ply', .07)
s.svg.append(f'<rect x="{P(-1.05, -.53)[0]:.3f}" y="{P(-1.05, -.53)[1]:.3f}" width="2.1" height=".11" fill="white"/>')
s.text(P(0, -.6)[0], P(0, -.6)[1], 'island 0.219 tall, top 1/32 below the surface', .065, anchor='middle')
s.column([
    (1, 'Fixture plate, Baltic birch', '23/32 × 11 1/2 × 15'),
    (4, 'Cam clamps, oak, Ø1 1/4', '1/2 thick'),
    (4, '1/4-20 bolts + T-nuts or inserts', ''),
], [
    'Screw the plate to the spoilboard and cut every pocket, island and bolt hole IN PLACE (setup J7: 1/4 up-cut clears the pockets, then the 1/8 bit cleans the corners and bores the bolt holes). Never move the plate after that: the pockets are then exact to the machine.',
    'Op 1 pockets (2): 10.510 × 2.385 × 1/8 deep. Op 2 pockets (2): 10.540 × 2.415 × 1/4 deep, with an island 9.928 × 1.803 × 0.219 tall that fits the lid recess.',
    'Dog-bone corners (Ø3/16) let the square lid corners seat fully.',
    'Op 1 (bottom up): cut the lid recess 9 15/16 × 1 13/16 × 1/4 deep.',
    'Op 2 (top up): the island fits the recess just cut, so the window and ledge land exactly centred: ledge 8 1/2 × 1 1/4 × 7/32, window 8 1/4 × 1 through.',
    'Two lids per op each run: Op 1 on A and B; then flip them to Op 2 and load C and D in Op 1.',
    'Cams (Ø1 1/4, pivot 0.135 off-centre on a 1/4-20 bolt): turn to lock against the lid end; a snug quarter turn is enough.',
    'Window: leave a 0.01 skin, then cut the slug free with a knife (or clear it as a pocket). A loose slug cut straight through can catch the bit.',
    'Put a strip of double-sided tape under each lid as well as the cams.',
    'Toolpaths come from the Fusion model (Kumiko lid fixture component).',
])

# =====================================================================
# J8 KUMIKO STRIP BOARD AND ANGLE JIGS
# =====================================================================
s = sheet('J8', 'Kumiko strip board and angle jigs', 'Hard maple, quartersawn')
K = 'kumiko'
bd = View(s, K, 'top', 3/8, 3.4, 1.4, names=['thicknessing'], label='STRIP BOARD · TOP · 3/8" = 1"', ldy=.45)
s.dim(bd, (0, 1.5, 0), (14, 1.5, 0), 'h', -.2)
s.dim(bd, (13.5, -1.5, 0), (14, -1.5, 0), 'h', .2, text='1/2" stop')
s.dim(bd, (14, -1.5, 0), (14, 1.5, 0), 'v', .2)
be = View(s, K, 'left', 1.0, 2.6, 3.35, names=['thicknessing'], hidden=False, label='STRIP BOARD · END · FULL SIZE', ldy=.5)
for y, d_, lab in ((.875, 3/16, '5/32 × 3/16 deep'), (0, 1/8, '1/4 × 1/8 deep'), (-.875, 3/32, '1/4 × 3/32 deep')):
    x_, y_ = be.p((0, y, -d_))
    s.text(x_, be.Y + be.hIn / 2 + .17, lab, .07, anchor='middle')
    s.line(x_, y_, x_, be.Y + be.hIn / 2 + .07, w=.004)
s.dim(be, (0, .875, 0), (0, 0, 0), 'h', -.2)
s.dim(be, (0, 0, 0), (0, -.875, 0), 'h', -.2)
s.dim(be, (0, 1.5, -.75), (0, 1.5, 0), 'v', -.2)
ja = View(s, K, 'top', 1/2, 2.9, 5.1, names=['Angle jig A'], label='ANGLE JIG A · 30° / 60° · 1/2" = 1"', ldy=.3)
s.dim(ja, (0, 3.5, 0), (6, 3.5, 0), 'h', -.55, text='6" at the groove')
s.dim(ja, (6.433, 2.75, 0), (6.433, 4.25, 0), 'v', .2)
s.note(ja, (-.6, 3.1, 0), -.25, .25, '30°')
s.note(ja, (6.2, 3.1, 0), .25, .25, '60°')
jb = View(s, K, 'top', 1/2, 2.9, 6.65, names=['Angle jig B'], label='ANGLE JIG B · 45° / 90° · 1/2" = 1"', ldy=.3)
s.dim(jb, (0, 6.0, 0), (6, 6.0, 0), 'h', -.55, text='6" at the groove')
s.dim(jb, (6, 5.25, 0), (6, 6.75, 0), 'v', .2)
s.note(jb, (-.4, 5.6, 0), -.25, .25, '45°')
s.note(jb, (6, 5.6, 0), .25, .25, '90°')
s.text(5.75, 4.8, 'Groove A: 7/64 wide', .075, anchor='middle'); s.text(5.75, 4.93, '× 3/16 deep, centred', .075, anchor='middle')
s.text(5.75, 6.35, 'Groove B: 9/64 wide', .075, anchor='middle'); s.text(5.75, 6.48, '× 3/16 deep, centred', .075, anchor='middle')
fa = View(s, K, 'top', 1/4, 5.0, 3.2, names=['Fence block A'], hidden=False)
s.text(5.0, 2.82, 'A · 30° / 60°', .075, anchor='middle', italic=True)
s.text(5.62, 4.0, 'FENCE BLOCKS · 1/4" = 1"', .085, True, 'middle')
s.dim(fa, (8.0, 2.75, 0), (11.5, 2.75, 0), 'h', .18)
s.dim(fa, (8.0, 2.75, 0), (8.0, 4.7707, 0), 'v', -.18, text='2 1/32"')
fb = View(s, K, 'top', 1/4, 6.25, 3.05, names=['Fence block B'], hidden=False)
s.text(6.42, 2.55, 'B · 45°', .075, anchor='middle', italic=True)
s.dim(fb, (12.0, 2.75, 0), (15.5, 2.75, 0), 'h', .18)
s.column([
    (1, 'Strip thicknessing board, maple', '3/4 × 3 × 14'),
    (1, 'Angle jig A, maple', '3/4 × 1 1/2 × 7 3/4'),
    (1, 'Angle jig B, maple', '3/4 × 1 1/2 × 6 3/4'),
    (1, 'Fence block A, maple, 30-60-90', '3/4 × 2 1/32 × 3 1/2 legs'),
    (1, 'Fence block B, maple, 45-45-90', '3/4 × 3 1/2 × 3 1/2 legs'),
], [
    'Board grooves: 3/32 deep (lattice strips), 1/8 deep (frame), 3/16 deep (strips on edge). Each groove stops 1/2 in from the end: that wall is the planing stop.',
    'Cut the grooves on the X-Carve (setup J8, 1/8 bit, Z0 on the board top). The 1/16 radius left at each stopped end does not affect the stop. Flat bottoms matter more than width.',
    'Use: rip the strip a hair oversize, drop it in, plane until the sole rides on the board. Every strip comes out identical.',
    'Angle jigs: the strip lies in the groove and the jig rides the shooting board (sheet J3) like a workpiece. The 30° end trims asanoha pieces, the 60° end the mating cuts; jig B does the 45° frame corners and square ends.',
    'Grooves are the strip thickness + 1/64 (A 7/64 for 3/32 strips, B 9/64 for 1/8 frame) so the strip drops in. Cut them to fit a test strip.',
    'Fence blocks: right-angle corner where the shooting-board fence meets the bed, one leg on the fence, one along the bed edge (1/32 back). The jig bears on the long face. Block A one way up = 30°, turned over = 60°; block B = 45°. Jig B square end: straight against the fence.',
    'Saw the ends close first; the jig is for a final shaving only.',
    'Cut the jig and block angles on the table saw with a sled and check them against a drafting triangle before cutting the groove.',
    'Strip board wear: once at thickness the plane rides the board and slowly wears it. Never flatten it (that changes the depths); check the groove depths with calipers now and then.',
])

# =====================================================================
# J9 SETUP BLOCK
# =====================================================================
s = sheet('J9', 'Setup block, 6 steps', 'Hard maple', scale_note='FULL SIZE')
K = 'setup'
fv = View(s, K, 'front', 1.0, 3.4, 1.9, label='FRONT · FULL SIZE', ldy=.75)
for i, h in enumerate((1/8, 7/32, 1/4, 5/16, 3/8, 1/2)):
    x0, y0 = fv.p((.875 * i + .4375, 0, h))
    s.text(x0, y0 - .08, frac(h), .08, anchor='middle')
s.dim(fv, (0, 0, 0), (.875, 0, 0), 'h', .2)
s.dim(fv, (0, 0, 0), (5.25, 0, 0), 'h', .45)
tv = View(s, K, 'top', 1.0, 3.4, 3.85, label='TOP · FULL SIZE (labels engraved 0.02 deep)')
for i, h in enumerate((1/8, 7/32, 1/4, 5/16, 3/8, 1/2)):
    x0, y0 = tv.p((.875 * i + .4375, .625, h))
    s.text(x0, y0 + .05, frac(h).replace('"', ''), .14, anchor='middle', color='#555')
s.dim(tv, (5.25, 0, 0), (5.25, 1.25, 0), 'v', .2)
View(s, K, (1, -1.4, 1.2), .85, 3.4, 6.1, hidden=False, label='ISOMETRIC')
s.column([
    (1, 'Setup block, hard maple', '1/2 × 1 1/4 × 5 1/4'),
], [
    'Each step is 7/8 wide. Mill the blank to 5 1/4 x 1 1/4 x exactly 1/2 thick (check with calipers: the top step is the blank face). Tape it down and cut the steps and labels on the X-Carve (setup J9): Z0 on the blank top, 1/8 bit, then the 60 deg V-bit.',
    'Uses: 1/8 Sashi bottom groove · 7/32 Inrō liner reveal and Kumiko lid ledge · 1/4 rabbets and key depth · 5/16 finger height (box-joint bit) · 3/8 spare · 1/2 Inrō lid saw fence.',
    'Set the bit or blade by feel: lay the block over it and rock it; the cutter should just kiss the step.',
    'Check against calipers once a season. Keep it out of the sun and away from the glue bench.',
])

# =====================================================================
def build(out_html):
    job = [v.job() for sh in SHEETS for v in sh.views]
    json.dump(job, open('drawjob.json', 'w'))
    subprocess.run(['node', 'drawviews.js', 'drawjob.json'], check=True)
    pages = []
    for sh in SHEETS:
        sh.frame(); sh.check()
        pages.append(sh.render_svg())
    defs = ('<svg width="0" height="0" style="position:absolute"><defs><pattern id="hatch" patternUnits="userSpaceOnUse" width="0.06" '
            'height="0.06" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="0.06" stroke="black" stroke-width="0.006"/></pattern></defs></svg>')
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>Chopstick case jigs: shop drawings</title>'
            '<style>@page{size:11in 8.5in;margin:0}body{margin:0}svg{display:block}</style></head><body>' + defs + ''.join(pages) + '</body></html>')
    open(out_html, 'w').write(html)
    print('sheets', len(SHEETS), 'views', len(job))

if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else 'jig-shop-drawings.html')
