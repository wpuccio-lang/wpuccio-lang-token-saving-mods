"""Build one jig from fusion_jigs.json into the active Fusion design (Chopstick Jig file).
Run through the Fusion MCP script tool; KEY is filled in before sending."""
import adsk.core, adsk.fusion, json, os

KEY = None
DATA = os.path.join(os.environ['TEMP'], 'claude-fmcp', 'fusion_jigs.json')
IN = 2.54
APPEAR = {'#c9bc9c': 'Oak - Semigloss', '#b8894f': 'Oak', '#9c6b3c': '3D Maple - Semigloss',
          '#f1e4c3': '3D Ash - Unfinished', '#a5542f': '3D Cherry - Unfinished', '#5b3a27': 'Walnut',
          '#c9a24a': 'Brass - Matte', '#a9aeb4': 'Steel - Satin', '#4d5258': 'Steel - Satin',
          '#efe0bd': '3D Maple - Semigloss'}
AXIS = {'z': (0, 0, 1), 'y': (0, 1, 0), 'x': (1, 0, 0)}

def P(x, y, z): return adsk.core.Point3D.create(x * IN, y * IN, z * IN)

def world(plane, u, v):
    return {'z': (u, v, 0), 'y': (u, 0, v), 'x': (0, u, v)}[plane]

def sketch_shape(comp, s):
    plane = {'z': comp.xYConstructionPlane, 'y': comp.xZConstructionPlane, 'x': comp.yZConstructionPlane}[s['plane']]
    sk = comp.sketches.add(plane)
    sk.isComputeDeferred = True
    toS = lambda u, v: sk.modelToSketchSpace(P(*world(s['plane'], u, v)))
    sh = s['shape']
    lines = sk.sketchCurves.sketchLines
    if 'poly' in sh:
        pts = [toS(*p) for p in sh['poly']]
        first = lines.addByTwoPoints(pts[0], pts[1])
        prev = first
        for q in pts[2:]:
            prev = lines.addByTwoPoints(prev.endSketchPoint, q)
        lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)
    elif 'circle' in sh:
        cx, cy, r = sh['circle']
        sk.sketchCurves.sketchCircles.addByCenterRadius(toS(cx, cy), r * IN)
    else:
        cx, cy, w, h, r = sh['rrect']
        rl = lines.addTwoPointRectangle(toS(cx - w / 2, cy - h / 2), toS(cx + w / 2, cy + h / 2))
        ls = [rl.item(i) for i in range(rl.count)]
        for i in range(4):
            a, b = ls[i], ls[(i + 1) % 4]
            sk.sketchCurves.sketchArcs.addFillet(a, a.endSketchPoint.geometry, b, b.startSketchPoint.geometry, r * IN)
    sk.isComputeDeferred = False
    sk.isVisible = False
    return sk

def extrude(comp, s, op, bodies):
    sk = sketch_shape(comp, s)
    prof = sk.profiles.item(0)
    n = sk.xDirection.crossProduct(sk.yDirection)
    a = AXIS[s['plane']]
    sgn = 1 if (n.x * a[0] + n.y * a[1] + n.z * a[2]) > 0 else -1
    ext = comp.features.extrudeFeatures
    opmap = {'new': adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
             'add': adsk.fusion.FeatureOperations.JoinFeatureOperation,
             'cut': adsk.fusion.FeatureOperations.CutFeatureOperation}
    inp = ext.createInput(prof, opmap[op])
    if abs(s['off']) > 1e-9:
        inp.startExtent = adsk.fusion.OffsetStartDefinition.create(adsk.core.ValueInput.createByReal(s['off'] * IN * sgn))
    d = adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByReal(s['depth'] * IN))
    inp.setOneSideExtent(d, adsk.fusion.ExtentDirections.PositiveExtentDirection if sgn > 0 else adsk.fusion.ExtentDirections.NegativeExtentDirection)
    if op != 'new':
        inp.participantBodies = bodies
    f = ext.add(inp)
    return [f.bodies.item(i) for i in range(f.bodies.count)]

def build_part(comp, p):
    bodies = []
    for i, (op, s) in enumerate(p['ops']):
        res = extrude(comp, s, 'new' if i == 0 else op, bodies)
        if i == 0 or op == 'add':
            bodies = res if i == 0 else res
        else:
            bodies = res if res else bodies
    xf = p.get('xform')
    if xf:
        M, t = xf['m'], xf['t']
        mat = adsk.core.Matrix3D.create()
        vx = adsk.core.Vector3D.create(M[0][0], M[1][0], M[2][0]); vx.normalize()
        vy = adsk.core.Vector3D.create(M[0][1], M[1][1], M[2][1])
        vz = vx.crossProduct(vy); vz.normalize()
        vy = vz.crossProduct(vx); vy.normalize()
        # MoveFeature works in world space: shift so the move happens in the jig's own frame
        a = AT
        R = [[vx.x, vy.x, vz.x], [vx.y, vy.y, vz.y], [vx.z, vy.z, vz.z]]
        tw = [t[i] + a[i] - sum(R[i][k] * a[k] for k in range(3)) for i in range(3)]
        mat.setWithCoordinateSystem(P(*tw), vx, vy, vz)
        coll = adsk.core.ObjectCollection.create()
        for b in bodies: coll.add(b)
        mi = comp.features.moveFeatures.createInput2(coll)
        mi.defineAsFreeMove(mat)
        comp.features.moveFeatures.add(mi)
    for k, b in enumerate(bodies):
        b.name = p['name'] if len(bodies) == 1 else f"{p['name']} ({k + 1})"
    return bodies

def run(_context):
    app = adsk.core.Application.get()
    doc = app.activeDocument
    assert doc.name == 'Chopstick Jig', doc.name
    des = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
    root = des.rootComponent
    lib = app.materialLibraries.itemByName('Fusion Appearance Library')
    jig = [j for j in json.load(open(DATA)) if j['key'] == KEY][0]
    global AT
    AT = jig['at']
    for o in root.occurrences:
        assert o.component.name != jig['title'], 'already built: ' + jig['title']
    m = adsk.core.Matrix3D.create()
    m.translation = adsk.core.Vector3D.create(*[v * IN for v in jig['at']])
    occ = root.occurrences.addNewComponent(m)
    comp = occ.component
    comp.name = jig['title']
    notes = [f"{p['name']}: {p['note']}" for p in jig['parts'] if p.get('note')]
    comp.description = 'Pa\'s Treasures chopstick case jig. ' + ' '.join(notes)
    ref = None
    if any(p['ref'] for p in jig['parts']):
        rocc = comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        ref = rocc.component
        ref.name = jig['title'] + ' - workpieces (reference, not built)'
    cache = {}
    def appear(hexc):
        nm = APPEAR.get(hexc)
        if not nm: return None
        if nm not in cache:
            a = des.appearances.itemByName(nm)
            cache[nm] = a if a else des.appearances.addByCopy(lib.appearances.itemByName(nm), nm)
        return cache[nm]
    made = []
    for p in jig['parts']:
        c = ref if p['ref'] else comp
        bodies = build_part(c, p)
        a = appear(p['color'])
        for b in bodies:
            if a: b.appearance = a
            made.append(b)
    if KEY == 'setup':
        blk = made[0]
        for (x, y, text), h in zip(jig['labels'], jig['steps']):
            pi = comp.constructionPlanes.createInput()
            pi.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(h * IN))
            pl = comp.constructionPlanes.add(pi)
            pl.isLightBulbOn = False
            sk = comp.sketches.add(pl)
            ti = sk.sketchTexts.createInput2(text, 0.2 * IN)
            ti.setAsMultiLine(sk.modelToSketchSpace(P(x - .42, y - .3, h)), sk.modelToSketchSpace(P(x + .42, y + .3, h)),
                              adsk.core.HorizontalAlignments.CenterHorizontalAlignment, adsk.core.VerticalAlignments.MiddleVerticalAlignment, 0)
            st = sk.sketchTexts.add(ti)
            ei = comp.features.extrudeFeatures.createInput(st, adsk.fusion.FeatureOperations.CutFeatureOperation)
            ei.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByReal(0.02 * IN)),
                                adsk.fusion.ExtentDirections.NegativeExtentDirection)
            ei.participantBodies = [blk]
            comp.features.extrudeFeatures.add(ei)
            sk.isVisible = False
    # report: body boxes in the jig's own frame (component space, inches)
    for b in made:
        bb = b.boundingBox
        lo = [round(v / IN, 3) for v in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z)]
        hi = [round(v / IN, 3) for v in (bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)]
        print('BODY', b.name, lo, hi, round(b.volume / IN ** 3, 4))
    print('TIMELINE', des.timeline.count)
