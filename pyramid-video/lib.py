"""Blender (bpy) helpers: numpy meshes, procedural materials, pyramids, people."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix
R = np.random.default_rng(7)
B = 115.0; H = 146.6                       # Great Pyramid: half base, original height (m)

# ---------------------------------------------------------------- scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new('W')
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_start = .02; cam.data.clip_end = 20000
    return sc

def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent: ob.parent = parent
    return ob

def empty(name='E', loc=(0, 0, 0)):
    o = link(bpy.data.objects.new(name, None)); o.location = loc; return o

def mesh(name, v, f, mat=None, col=None, smooth=False, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(v, float).tolist(), [], [list(map(int, x)) for x in f]); me.update()
    if col is not None:
        a = me.attributes.new('rnd', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(col, np.float32))
    if smooth: me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    if mat: me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), parent)

CV = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)])
CF = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])

def boxes(name, c, s, mat, wob=0., bevel=0., yaw=None, parent=None, M=None):
    c = np.asarray(c, float).reshape(-1, 3); s = np.broadcast_to(np.asarray(s, float), c.shape)
    n = len(c); v = CV[None]*s[:, None]
    if wob: v = v + R.uniform(-wob, wob, v.shape)
    if yaw is not None:
        a = np.asarray(yaw)[:, None]; x, y = v[..., 0].copy(), v[..., 1].copy()
        v[..., 0] = x*np.cos(a)-y*np.sin(a); v[..., 1] = x*np.sin(a)+y*np.cos(a)
    v = (v+c[:, None]).reshape(-1, 3)
    f = (CF[None]+np.arange(n)[:, None, None]*8).reshape(-1, 4)
    ob = mesh(name, v, f, mat, np.repeat(R.random(n), 8), parent=parent)
    if M is not None: ob.matrix_world = M
    if bevel:
        m = ob.modifiers.new('b', 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'NONE'
    return ob

def prism(name, poly, x0, x1, mat, parent=None):
    """extrude (y,z) polygon along x"""
    n = len(poly); v = [(x0, *p) for p in poly]+[(x1, *p) for p in poly]
    f = [list(range(n)), list(range(2*n-1, n-1, -1))]+[[i, i+n, (i+1) % n+n, (i+1) % n] for i in range(n)]
    ob = mesh(name, v, f, mat, parent=parent)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    return ob

def boolean(ob, cutters):
    for c in cutters:
        m = ob.modifiers.new('c', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = c; m.solver = 'EXACT'
        c.hide_render = True
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = me
    for c in cutters: bpy.data.objects.remove(c)

def light(kind, loc, e, color=(1, .62, .3), size=.1, parent=None, target=None, spot=1.2):
    l = bpy.data.lights.new(kind, kind); l.energy = e; l.color = color
    if kind == 'AREA': l.size = size
    elif kind == 'SUN': l.angle = size
    else: l.shadow_soft_size = size
    if kind == 'SPOT': l.spot_size = spot; l.spot_blend = .8
    o = link(bpy.data.objects.new(kind, l), parent); o.location = loc
    if target is not None: aim(o, target)
    return o

def aim(o, t):
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = (Vector(t)-Vector(o.location)).to_track_quat('-Z', 'Y')

# ---------------------------------------------------------------- materials
def mat(name, base=(.5, .4, .3), rough=.9, var=.25, dark=None, scale=1., bump=.4, fine=8., metal=0., spec=.3,
        speck=None, emit=0., brick=None, ripple=0., dist=.03, stain=.35):
    """layered stone/sand: per-block tint, large stains, fine grain, pits, optional brick joints / granite speckle"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; p = N.get('Principled BSDF')
    p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    p.inputs['Specular IOR Level'].default_value = spec
    if emit:
        p.inputs['Base Color'].default_value = (0, 0, 0, 1)
        p.inputs['Emission Color'].default_value = (*base, 1); p.inputs['Emission Strength'].default_value = emit; return m
    def node(t, **k):
        n = N.new(t)
        for a, b in k.items():
            if a in n.inputs: n.inputs[a].default_value = b
            else: setattr(n, a, b)
        return n
    def math_(op, a, b):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, x in enumerate((a, b)):
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L.new(x, n.inputs[i])
        return n.outputs[0]
    geo = node('ShaderNodeTexCoord').outputs['Object']
    def noise(s, d=5, r=.6):
        n = node('ShaderNodeTexNoise', Scale=s*scale, Detail=float(d), Roughness=r); L.new(geo, n.inputs['Vector']); return n.outputs[0]
    big, fin = noise(.35, 4), noise(fine, 6, .7)
    at = node('ShaderNodeAttribute', attribute_name='rnd').outputs['Fac']
    # value multiplier
    val = math_('ADD', 1-var/2-stain/2, math_('ADD', math_('MULTIPLY', at, var), math_('MULTIPLY', big, stain)))
    val = math_('ADD', val, math_('MULTIPLY', math_('SUBTRACT', fin, .5), .35))
    h = math_('ADD', math_('MULTIPLY', fin, .5), math_('MULTIPLY', noise(fine*.2, 4), 1.))
    if brick:
        # brick=(len, height): joints in object yz plane
        sx = node('ShaderNodeSeparateXYZ'); L.new(geo, sx.inputs[0]); cx = node('ShaderNodeCombineXYZ')
        L.new(sx.outputs[1], cx.inputs[0]); L.new(sx.outputs[2], cx.inputs[1])
        b = node('ShaderNodeTexBrick', Scale=1.0)
        b.inputs['Brick Width'].default_value, b.inputs['Row Height'].default_value = brick
        b.inputs['Mortar Size'].default_value = brick[1]*.045; b.inputs['Color1'].default_value = (1, 1, 1, 1)
        b.inputs['Color2'].default_value = (.6, .6, .6, 1); b.inputs['Mortar'].default_value = (.15, .15, .15, 1)
        L.new(cx.outputs[0], b.inputs['Vector']); val = math_('MULTIPLY', val, b.outputs['Color'])
        h = math_('ADD', h, math_('MULTIPLY', b.outputs['Fac'], -2.))
    if ripple:
        w = node('ShaderNodeTexWave', Scale=ripple, Distortion=6., Detail=3.); L.new(geo, w.inputs['Vector'])
        h = math_('ADD', h, math_('MULTIPLY', w.outputs['Fac'], .5))
    mix = node('ShaderNodeVectorMath', operation='SCALE'); mix.inputs[0].default_value = base; L.new(val, mix.inputs['Scale'])
    out = mix.outputs[0]
    if speck:
        v = node('ShaderNodeTexVoronoi', Scale=speck[0]); L.new(geo, v.inputs['Vector'])
        rp = node('ShaderNodeValToRGB'); L.new(v.outputs['Color'], rp.inputs[0]); rp.color_ramp.interpolation = 'CONSTANT'
        e = rp.color_ramp.elements; e[0].color = (.25, .2, .2, 1); e[1].position = .28; e[1].color = (1, 1, 1, 1)
        x = e.new(.72); x.color = (1.5, 1.3, 1.25, 1)
        mu = node('ShaderNodeVectorMath', operation='MULTIPLY'); L.new(out, mu.inputs[0]); L.new(rp.outputs[0], mu.inputs[1]); out = mu.outputs[0]
    L.new(out, p.inputs['Base Color'])
    bp = node('ShaderNodeBump', Strength=bump, Distance=dist); L.new(h, bp.inputs['Height']); L.new(bp.outputs[0], p.inputs['Normal'])
    return m

LIME = (.56, .43, .29)
def limestone(**k): return mat('lime', **{**dict(base=LIME, var=.45, bump=.7, fine=3., dist=.08), **k})
def limestone_in(**k): return mat('limein', **{**dict(base=(.52, .41, .29), var=.3, bump=.6, fine=9., dist=.02), **k})
def granite(**k): return mat('granite', **{**dict(base=(.36, .19, .145), rough=.45, var=.35, bump=.25, fine=14., dist=.006, speck=(70.,), spec=.5), **k})
def sand(**k): return mat('sand', **{**dict(base=(.60, .42, .25), var=0, bump=.5, fine=2.5, ripple=.35, dist=.12, stain=.25), **k})

def sky(elev, rot, strength=.12, sun=True, turb=1.5):
    w = bpy.context.scene.world; w.use_nodes = True; N = w.node_tree.nodes; bg = N.get('Background')
    if bg is None: bg = N.new('ShaderNodeBackground'); o = N.new('ShaderNodeOutputWorld'); w.node_tree.links.new(bg.outputs[0], o.inputs[0])
    s = N.new('ShaderNodeTexSky'); s.sky_type = 'MULTIPLE_SCATTERING'; s.sun_elevation = math.radians(elev); s.sun_rotation = math.radians(rot)
    s.sun_disc = False
    for a, b in (('aerosol_density', turb), ('dust_density', turb)):
        if hasattr(s, a): setattr(s, a, b)
    w.node_tree.links.new(s.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength

def flat_world(c, s=1.):
    w = bpy.context.scene.world; w.use_nodes = True; N = w.node_tree.nodes; bg = N.get('Background')
    if bg is None: bg = N.new('ShaderNodeBackground'); o = N.new('ShaderNodeOutputWorld'); w.node_tree.links.new(bg.outputs[0], o.inputs[0])
    bg.inputs[0].default_value = (*c, 1); bg.inputs[1].default_value = s

def sun(elev, az, e=4., color=(1, .8, .55), size=.01):
    """az: compass-like, direction the light comes FROM, degrees from +x ccw"""
    a, b = math.radians(az), math.radians(elev)
    d = Vector((math.cos(a)*math.cos(b), math.sin(a)*math.cos(b), math.sin(b)))
    o = light('SUN', (0, 0, 0), e, color, size); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y'); return o

# ---------------------------------------------------------------- pyramids / desert
def smooth_noise(x, y, seed=0, oct=5, f=1.):
    r = np.random.default_rng(seed); z = np.zeros_like(x); a = 1.
    for o in range(oct):
        for _ in range(4):
            th, ph = r.uniform(0, 6.283, 2); z += a*np.sin((x*np.cos(th)+y*np.sin(th))*f+ph+1.3*np.sin((x*np.sin(th)-y*np.cos(th))*f*.7+ph))/4
        f *= 2.03; a *= .5
    return z

def desert(size=15000, n=330, amp=9, flat=260, mat_=None, centers=((0, 0),)):
    u = np.linspace(-1, 1, n); g = np.sign(u)*np.abs(u)**2.6*size
    x, y = np.meshgrid(g, g, indexing='ij'); z = smooth_noise(x, y, 3, 4, 1/260.)*amp
    k = np.ones_like(x)
    for cx, cy in centers: k = np.minimum(k, np.clip((np.hypot(x-cx, y-cy)-flat*.6)/flat, 0, 1))
    z = z*k**2 - .3 + smooth_noise(x, y, 5, 3, 1/18.)*.35
    v = np.stack([x, y, z], -1).reshape(-1, 3); i = np.arange(n*n).reshape(n, n)
    f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    return mesh('desert', v, f, mat_ or sand(), smooth=True)

def pyramid(half=B, h=H, ch=1.45, bl=2.4, loc=(0, 0, 0), m=None, z0=0., z1=None, side=None, rough=.35, missing=.03, parent=None, skip=None, core=True):
    """stepped masonry shell of individual blocks; side='-x' / '+x' keeps a half"""
    n = int(h/ch); C = []; S = []
    for i in range(n):
        z = (i+.5)*ch
        if z < z0 or (z1 and z > z1): continue
        w = half*(1-(i+.35)/n); k = max(1, int(2*w/bl)); L = 2*w/k; q = -w+(np.arange(k)+.5)*L; D = 3.2
        for ax in (0, 1):
            for sg in (-1, 1):
                r = R.normal(0, rough, k)*.5-(R.random(k) < missing)*1.3
                p = np.zeros((k, 3)); p[:, ax] = sg*(w-D/2+r); p[:, 1-ax] = q; p[:, 2] = z
                s = np.zeros((k, 3)); s[:, ax] = D; s[:, 1-ax] = L*R.uniform(.93, .99, k); s[:, 2] = ch*R.uniform(.95, 1.02, k)
                C.append(p); S.append(s)
    C = np.concatenate(C); S = np.concatenate(S)
    if side:
        k = (C[:, 0] < -.2) if side == '-x' else (C[:, 0] > .2); C, S = C[k], S[k]
    if skip is not None: k = ~skip(C); C, S = C[k], S[k]
    ob = boxes('pyr', C, S, m or limestone(), wob=.07, parent=parent); ob.location = loc
    if core and not side:
        t = z1 or h*.985; a, b = half*(1-z0/h)-2.6, max(half*(1-t/h)-2.6, .05)
        v = [(x*a, y*a, z0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]+[(x*b, y*b, t-.1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        c = mesh('core', v, [[3, 2, 1, 0], [4, 5, 6, 7]]+[[i, (i+1) % 4, (i+1) % 4+4, i+4] for i in range(4)], m or limestone(), parent=parent); c.location = loc
    return ob

def smooth_pyr(half, h, loc, m, z0=0, z1=None):
    z1 = z1 or h; a, b = half*(1-z0/h), half*(1-z1/h)+1e-3
    v = [(x*a, y*a, z0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]+[(x*b, y*b, z1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    o = mesh('casing', v, [[3, 2, 1, 0], [4, 5, 6, 7]]+[[i, (i+1) % 4, (i+1) % 4+4, i+4] for i in range(4)], m); o.location = loc; return o

GIZA = ((-330, -340), (-560, -800))
def giza(detail=True):
    desert(centers=((0, 0), GIZA[0], GIZA[1])); L = limestone()
    pyramid(m=L)
    pyramid(107, 143, 1.9, 3.6, (*GIZA[0], 5), L); smooth_pyr(108.3, 144, (*GIZA[0], 5), mat('cas', base=(.62, .5, .36), bump=.8, fine=1.2, dist=.3, stain=.6), 112)
    pyramid(52, 65, 1.9, 3.4, (*GIZA[1], 3), L)
    for i in range(3): pyramid(23, 26, 1.5, 2.6, (165, -70+i*62, 0), L, rough=.9, missing=.12, z1=17+3*i)
    # mastabas & rubble
    c = [(x, y, 2) for x in np.arange(-330, -170, 40) for y in np.arange(-90, 130, 24)]
    boxes('mast', c, (28, 13, 5), L, wob=.6)
    k = 900; a = R.uniform(0, 6.28, k); r = 122+R.gamma(1.5, 14, k)
    sq = np.maximum(abs(np.cos(a)), abs(np.sin(a))); s = R.gamma(2, .35, (k, 1))*R.uniform(.6, 1.3, (k, 3))
    boxes('rub', np.c_[np.cos(a)/sq*r, np.sin(a)/sq*r, s[:, 0]*.2-.1], s, L, wob=.12, yaw=R.uniform(0, 6, k))

# ---------------------------------------------------------------- people
def _loft(p0, p1, r0, r1, n=12, k=6):
    p0, p1 = np.array(p0, float), np.array(p1, float); d = p1-p0; l = np.linalg.norm(d); d /= l+1e-9
    a = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(d, a); V = []; F = []
    prof = [(-r0*np.cos(t), r0*np.sin(t)) for t in np.linspace(.15, np.pi/2, k)]+[(l+r1*np.sin(t), r1*np.cos(t)) for t in np.linspace(0, np.pi/2-.15, k)]
    for z, r in prof:
        for t in np.arange(n)*2*np.pi/n: V.append(p0+d*z+r*(a*np.cos(t)+b*np.sin(t)))
    m = len(prof)
    for i in range(m-1):
        for j in range(n): F.append([i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j])
    F += [list(range(n))[::-1], [(m-1)*n+j for j in range(n)]]
    return V, F

def blob(name, parts, m, vox=.018):
    V, F = [], []
    for p in parts:
        v, f = _loft(*p); F += [[i+len(V) for i in q] for q in f]; V += v
    o = mesh(name, V, F, m, smooth=True)
    r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = vox; r.use_smooth_shade = True
    s = o.modifiers.new('s', 'SMOOTH'); s.iterations = 5; s.factor = .6
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); return me

_P = {}
def person_meshes(pose):
    if pose in _P: return _P[pose]
    skin = _P.setdefault('skin', mat('skin', base=(.23, .115, .065), rough=.5, var=0, bump=.05, stain=.1, spec=.4))
    cloth = _P.setdefault('cloth', mat('cloth', base=(.72, .66, .55), var=0, bump=.5, fine=12, dist=.01)); hair = _P.setdefault('hair', mat('hair', base=(.012, .01, .01), var=0, rough=.6))
    lean = {'pull': .55, 'push': .5, 'pour': .25, 'stand': .0, 'walk': .08}[pose]
    def up(x, y, z):  # rotate torso about hip (x forward)
        z -= .95; return (x*math.cos(lean)+z*math.sin(lean), y, .95-x*math.sin(lean)+z*math.cos(lean))
    T = [(up(0, -.07, 1.0), up(0, .07, 1.0), .125, .125), (up(0, 0, 1.02), up(0, 0, 1.18), .125, .13), (up(-.005, -.09, 1.32), up(-.005, .09, 1.32), .115, .115),
         (up(0, 0, 1.12), up(0, 0, 1.36), .13, .13), (up(0, -.17, 1.41), up(0, .17, 1.41), .062, .062), (up(0, 0, 1.42), up(.02, 0, 1.56), .055, .052)]
    hands = {'pull': [(.62, .06, 1.12), (.45, -.05, 1.1)], 'push': [(.62, .2, 1.3), (.62, -.2, 1.3)], 'pour': [(.5, .1, 1.05), (.5, -.1, 1.1)],
             'stand': [(.05, .27, .82), (.38, -.2, 1.35)], 'walk': [(.12, .25, .85), (-.1, -.25, .85)]}[pose]
    for sg, hd in zip((1, -1), hands):
        sh = np.array(up(0, sg*.2, 1.4)); hd = np.array(hd); el = (sh+hd)/2+np.array([-.08, sg*.09, -.09])
        T += [(sh, el, .056, .042), (el, hd, .042, .03), (hd, hd+(hd-el)*.22, .036, .026)]
    leg = [((0, 0, .0), (.015, 0, -.45), .085, .055), ((.015, 0, -.45), (-.01, 0, -.88), .058, .036), ((-.02, 0, -.91), (.15, 0, -.925), .036, .026)]
    kv, kf = [], []; n = 28
    for i, (z, rx, ry) in enumerate([(1.09, .142, .185), (.98, .165, .205), (.8, .19, .225), (.6, .24, .25), (.59, .22, .23)]):
        for j in range(n):
            t = 2*np.pi*j/n; w = 1+.035*np.sin(9*t)*(i > 1); kv.append(([.13, .05, 0, 0, 0][i]*math.sin(lean)+(rx+[.03, .045, .02, 0, 0][i]*math.sin(lean))*w*np.cos(t), ry*w*np.sin(t), z))
    for i in range(4):
        for j in range(n): kf.append([i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j])
    kf.append(list(range(n))[::-1])
    ko = mesh('kilt', kv, kf, cloth, smooth=True); km = ko.data; bpy.data.objects.remove(ko)
    hm = blob('hair', [(up(-.005, 0, 1.655), up(.008, 0, 1.70), .1, .099), (up(-.05, -.02, 1.57), up(-.03, 0, 1.67), .06, .09)], hair)
    H = [(up(.015, 0, 1.63), up(.025, 0, 1.69), .083, .092), (up(.06, 0, 1.59), up(.085, 0, 1.565), .05, .03), (up(.055, -.03, 1.61), up(.055, .03, 1.61), .042, .042),   # skull, jaw, cheeks
         (up(.112, 0, 1.655), up(.128, 0, 1.618), .009, .015), (up(.115, -.012, 1.613), up(.115, .012, 1.613), .009, .009), (up(.098, -.035, 1.672), up(.098, .035, 1.672), .015, .015),   # nose, nostrils, brow
         (up(.104, -.014, 1.586), up(.104, .014, 1.586), .009, .009), (up(.102, -.012, 1.575), up(.102, .012, 1.575), .009, .009), (up(.012, 0, 1.5), up(.03, 0, 1.6), .046, .046)]
    for sg in (1, -1): H.append((up(.012, sg*.09, 1.665), up(.02, sg*.09, 1.615), .017, .011))
    lip = _P.setdefault('lip', mat('lip', base=(.15, .055, .04), rough=.5, var=0)); eye = _P.setdefault('eye', mat('eye', base=(.55, .52, .47), rough=.25, var=0)); iris = _P.setdefault('iris', mat('iris', base=(.012, .007, .005), rough=.2, var=0))
    def raw(nm, ps, m):
        V, F = [], []
        for p in ps: v, f = _loft(*p, n=10, k=5); F += [[i+len(V) for i in q] for q in f]; V += v
        o = mesh(nm, V, F, m, smooth=True); d = o.data; bpy.data.objects.remove(o); return d
    face = [blob('head', H, skin, .007),
            raw('eye', [(up(.0915, sg*.027, 1.652), up(.0895, sg*.041, 1.651), .0106, .0086) for sg in (1, -1)], eye),
            raw('iris', [(up(.0945, sg*.034, 1.652), up(.0952, sg*.034, 1.652), .0062, .0062) for sg in (1, -1)], iris),
            raw('lid', [(up(.0925, sg*.024, 1.6605), up(.0895, sg*.045, 1.6595), .0062, .005) for sg in (1, -1)]+[(up(.092, sg*.024, 1.6435), up(.089, sg*.045, 1.6435), .005, .004) for sg in (1, -1)], skin),
            raw('brow', [(up(.1115-3.5*q*q, sg*(.014+q), 1.6755+.004*math.sin(q*90)), up(.1115-3.5*(q+.011)**2, sg*(.025+q), 1.6755+.004*math.sin((q+.011)*90)), .0040, .0036) for sg in (1, -1) for q in (0, .009, .018, .027)], hair),
            raw('lip', [(up(.107, -.012, 1.5845), up(.107, .012, 1.5845), .0062, .0062), (up(.1055, -.010, 1.577), up(.1055, .010, 1.577), .0066, .0066)], lip)]
    _P[pose] = (blob('torso', T, skin), blob('leg', leg, skin), km, hm, face); return _P[pose]

def person(pose='walk', loc=(0, 0, 0), yaw=0., parent=None, scale=1.):
    tm, lm, km, hm, face = person_meshes(pose); root = link(bpy.data.objects.new('P', None), parent); root.location = loc; root.rotation_euler[2] = yaw; root.scale = (scale,)*3
    for me in (tm, km, hm, *face): link(bpy.data.objects.new('p', me), root)
    legs = []
    for sg in (1, -1):
        l = link(bpy.data.objects.new('l', lm), root); l.location = (0, sg*.1, .95); legs.append(l)
    root['ph'] = float(R.uniform(0, 6.28)); return root, legs

def walk(p, t, f, speed=5.2, amp=.42):
    root, legs = p; a = math.sin(t*speed+root['ph'])*amp
    for l, s in zip(legs, (1, -1)): l.rotation_euler[1] = s*a; l.keyframe_insert('rotation_euler', frame=f)

def rope(pts, r=.02, m=None, parent=None):
    c = bpy.data.curves.new('rope', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; s = c.splines.new('POLY'); s.points.add(len(pts)-1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    if m: c.materials.append(m)
    return link(bpy.data.objects.new('rope', c), parent)

def palm(loc, h=9., m1=None, m2=None):
    k = 14; bx = R.uniform(-1, 1)
    pts = [(loc[0]+bx*(i/k)**2, loc[1], loc[2]+h*i/k) for i in range(k+1)]; rope(pts, .19, m1); top = np.array(pts[-1]); V = []; F = []
    for a in np.arange(22)*2.4:
        el = R.uniform(-.2, 1.1); L = R.uniform(2.6, 3.6); d = np.array([math.cos(a), math.sin(a), 0]); sd = np.array([-d[1], d[0], 0])
        for u in np.linspace(.1, 1, 22):
            p = top+d*L*u*math.cos(el*.6)+np.array([0, 0, L*(u*math.sin(el)-u*u*.95)]); ll = .75*math.sin(math.pi*min(1, u*.9+.12))
            for sg in (-1, 1):
                q = p+sd*sg*ll+d*.35*ll-np.array([0, 0, .28*ll]); i = len(V); V += [p, p+d*.09, q]; F.append([i, i+1, i+2])
    mesh('palm', V, F, m2)
