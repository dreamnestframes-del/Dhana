"""All 20 shots. Each builder returns cam(u)->(loc,target,lens) plus optional anim(t,frame)."""
from lib import *
def ss(u): u = min(1, max(0, u)); return u*u*(3-2*u)
def lerp(a, b, u): return tuple(x+(y-x)*u for x, y in zip(a, b))
def path(*k):
    """k: (loc,target,lens) list, smooth Catmull-Rom through them"""
    P = [np.array([*a, *b, c], float) for a, b, c in k]
    def f(u):
        x = min(.99999, max(0, u))*(len(P)-1); i = int(x); w = x-i
        p0, p1, p2, p3 = P[max(0, i-1)], P[i], P[i+1], P[min(len(P)-1, i+2)]
        r = .5*(2*p1+(p2-p0)*w+(2*p0-5*p1+4*p2-p3)*w*w+(3*p1-p0-3*p2+p3)*w**3)
        return tuple(r[:3]), tuple(r[3:6]), float(r[6])
    return f
def kf(o, f, loc=None, rot=None, scale=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if scale is not None: o.scale = scale; o.keyframe_insert('scale', frame=f)

# ---------------------------------------------------------------- exteriors
def s01(D):
    giza(); sky(5, 60, .1); sun(7, 25, 5, (1, .58, .3), .012)
    return dict(cam=path(((420, -330, 9), (0, 0, 52), 34), ((330, -345, 34), (-20, -20, 50), 34), ((235, -330, 75), (-40, -20, 48), 32)), haze=(1100, (.93, .68, .47)), K=3)

def s02(D):
    giza(); sky(28, 60, .11); sun(30, -112, 5, (1, .82, .6), .01)
    p = [person('stand', (138, -112, 0), 2.6), person('stand', (139.5, -110.5, 0), 2.9)]
    return dict(exposure=-0.55, cam=path(((144, -119, 1.7), (100, -62, 24), 24), ((139, -108, 13), (60, -20, 62), 22), ((158, -92, 62), (5, 0, 100), 24)), haze=(1800, (.82, .75, .66)), K=4)

def s03(D):
    w = mat('white', base=(.80, .76, .67), rough=.28, var=.06, bump=.12, fine=.6, dist=.05, stain=.1, spec=.5); g = mat('gold', base=(1., .62, .18), rough=.38, metal=.55, var=0, bump=.05, stain=.1)
    desert(centers=((0, 0), GIZA[0])); smooth_pyr(B, H, (0, 0, 0), w, 0, 130); smooth_pyr(B, H, (0, 0, .05), g, 130, H)
    smooth_pyr(107, 143, (*GIZA[0], 5), w, 0, 136); smooth_pyr(107, 143, (*GIZA[0], 5.05), g, 136, 143)
    L = limestone(base=(.7, .6, .45), var=.2)
    for i in range(3): smooth_pyr(23, 29, (165, -70+i*62, 0), w)
    # enclosure wall, mortuary temple, causeway
    c = []; 
    for q in np.arange(-128, 129, 4): c += [(q, 128, 3), (q, -128, 3), (-128, q, 3)] + ([(128, q, 3)] if abs(q) > 26 else [])
    boxes('wall', c, (4.1, 4.1, 6), L, wob=.05)
    boxes('temple', [(150, 0, 4.5), (150, 27, 4), (150, -27, 4), (250, 5, 1.6), (250, -5, 1.6), (134, 0, 7)], [(24, 40, 9), (34, 6, 8), (34, 6, 8), (170, 1.4, 5), (170, 1.4, 5), (6, 22, 12)], L, wob=.05)
    boxes('cols', [(163+0*i, -18+i*4, 4) for i in range(10)], (1.6, 1.6, 8), L)
    t, l = mat('trunk', base=(.2, .13, .08), scale=2), mat('leaf', base=(.07, .13, .03), var=0, rough=.6)
    for i in range(16): palm((R.uniform(180, 330), R.choice([-1, 1])*R.uniform(16, 50), 0), R.uniform(8, 13), t, l)
    ps = [person('walk', (185+i*5, R.uniform(-2.5, 2.5), 0), math.pi) for i in range(12)]
    def an(t, f):
        for i, p in enumerate(ps): kf(p[0], f, loc=(185+i*5-1.2*t, p[0].location[1], 0)); walk(p, t, f)
    sky(38, 60, .08); sun(30, 12, 5, (1, .8, .55), .009)
    return dict(exposure=-0.45, cam=path(((330, -150, 14), (30, 0, 52), 28), ((292, -210, 45), (10, 0, 58), 28), ((215, -265, 85), (0, 0, 62), 28)), anim=an, haze=(2600, (.80, .82, .82)), K=4)

def s04(D):
    desert(); L = limestone(); pyramid(m=L, z1=7.5, core=False, rough=.15, missing=0)
    boxes('top', [(0, 0, 3.6)], (224, 224, 7.2), L)
    flat_world((.006, .011, .028)); sun(35, 150, .12, (.55, .68, 1), .02)
    # star dome rotating about celestial pole (30 deg above north = +y)
    piv = empty(); piv.rotation_mode = 'QUATERNION'; ax = Vector((0, math.cos(math.radians(30)), math.sin(math.radians(30))))
    n = 3400; d = R.normal(size=(n, 3)); band = R.random(n) < .5; nb = np.array([.5, -.45, .74]); nb /= np.linalg.norm(nb)
    d[band] -= (d[band]@nb)[:, None]*nb*.86; d /= np.linalg.norm(d, axis=1)[:, None]; s = 3.2*(1+R.pareto(2.6, n))[:, None]; s = np.minimum(s, 22)
    P = d*6000; a = np.cross(d, [0, .1, 1.]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(d, a)
    V = np.stack([P+a*s, P+b*s, P-a*s, P-b*s], 1).reshape(-1, 3); mesh('stars', V, np.arange(4*n).reshape(-1, 4), mat('st', base=(.8, .88, 1), emit=9.), parent=piv)
    # faint arcs around the pole
    e1 = Vector((1, 0, 0)); e2 = ax.cross(e1); tr = mat('tr', base=(.35, .55, 1), emit=.55)
    for i in range(26):
        r = .05+i*.028+R.uniform(0, .02); a0 = R.uniform(0, 6.28); pts = []
        for q in np.linspace(a0, a0+R.uniform(.9, 2.2), 40): pts.append(tuple((ax*math.cos(r)+(e1*math.cos(q)+e2*math.sin(q))*math.sin(r))*5900))
        rope(pts, 1.8, tr, piv)
    # sight line to the pole + base axis
    rope([(118, -20, 9.6), tuple(ax*5000)], .035, mat('ln', base=(1, .55, .15), emit=6.)); rope([(118, -112, 7.45), (118, 112, 7.45)], .05, mat('ln2', base=(1, .5, .12), emit=4.))
    W = mat('wood', base=(.25, .14, .07), scale=2)
    boxes('merkhet', [(116, -20, 8.2), (116, -14, 8.6)], [(.12, .12, 1.9), (.1, .1, 2.8)], W); boxes('mb', [(116, -14, 9.95)], (.1, 1.2, .1), W)
    person('stand', (115.2, -22, 7.25), 1.2); person('stand', (113.6, -19, 7.25), .6)
    for y in (-28, -8, 14, 40, 70): 
        boxes('t', [(112, y, 7.9)], (.1, .1, 1.5), W); light('POINT', (112, y, 9.), 420, (1, .45, .14), .15); o = mesh('fl', *_loft_np((112, y, 8.65), (112, y, 9.0), .13, .03), mat('fire', base=(1, .4, .08), emit=30.))
    def an(t, f): piv.rotation_quaternion = __import__('mathutils').Quaternion(ax, .010*t); piv.keyframe_insert('rotation_quaternion', frame=f)
    return dict(cam=path(((121.5, -34, 8.9), (113.5, -10, 10.2), 24), ((121.5, -33, 9.0), (113, 10, 18), 22), ((120, -31, 9.2), (110, 20, 30), 20)), anim=an, K=3, exposure=.6)
from lib import _loft
def _loft_np(a, b, r, q): return _loft(a, b, r, q)

def s05(D):
    sky(7, 60, .12); sun(9, 62, 4.5, (1, .6, .32), .012)
    wm = bpy.data.materials.new('water'); wm.use_nodes = True; nt = wm.node_tree; p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (.015, .035, .035, 1); p.inputs['Roughness'].default_value = .07
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); nz = nt.nodes.new('ShaderNodeTexNoise'); bp = nt.nodes.new('ShaderNodeBump'); mp.inputs['Scale'].default_value = (.5, 1.5, 1)
    nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = .9; nz.inputs['Detail'].default_value = 4; bp.inputs['Distance'].default_value = .16; bp.inputs['Strength'].default_value = .55
    nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], nz.inputs['Vector']); nt.links.new(nz.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], p.inputs['Normal'])
    mesh('water', [(-4000, -4000, 0), (4000, -4000, 0), (4000, 4000, 0), (-4000, 4000, 0)], [[0, 1, 2, 3]], wm)
    # far bank
    x, y = np.meshgrid(np.linspace(-1500, 1500, 260), np.linspace(70, 700, 60), indexing='ij'); z = np.clip((y-75-12*smooth_noise(x, y*0, 2, 3, .012))/14, -1, 1.2)+np.clip((y-130)/90, 0, 1)*(6+9*smooth_noise(x, y, 4, 4, .013))
    i = np.arange(260*60).reshape(260, 60); mesh('bank', np.stack([x, y, z], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), sand(), smooth=True)
    t, l = mat('trunk', base=(.2, .13, .08), scale=2), mat('leaf', base=(.07, .14, .03), var=0, rough=.6)
    for i in range(46): palm((R.uniform(-170, 190), R.uniform(97, 128), 1.), R.uniform(8, 14), t, l)
    # reeds
    k = 5000; rx = R.uniform(-260, 260, k); ry = 78+12*smooth_noise(rx, rx*0, 2, 3, .012)+R.uniform(0, 7, k); h = R.uniform(1.2, 3, k); V = np.stack([np.c_[rx-.05, ry, 0*h], np.c_[rx+.05, ry, 0*h], np.c_[rx+R.uniform(-.5, .5, k), ry, h]], 1).reshape(-1, 3)
    mesh('reed', V, np.arange(3*k).reshape(-1, 3), l)
    smooth_pyr(115, 100, (-420, 1500, 0), limestone(base=(.7, .6, .45)))
    boat = empty('boat'); W = mat('wood', base=(.33, .19, .095), var=.3, scale=1.5, bump=.6, fine=7, dist=.03)
    nu, nv = 40, 15; V = []; F = []
    for r_ in (1., .93):
        for a in np.linspace(-1, 1, nu):
            wd = 3.1*(1-abs(a)**2.6)**.6*r_+.05; sh = 1.5+2.6*abs(a)**3.2; dp = (-.9+4.7*abs(a)**4)*r_
            for b in np.linspace(-1, 1, nv): V.append((a*13, wd*math.sin(b*math.pi/2), sh+(dp-sh)*max(0, math.cos(b*math.pi/2))**.6))
    for q in range(2):
        for a in range(nu-1):
            for b in range(nv-1): j = q*nu*nv+a*nv+b; F.append([j, j+1, j+nv+1, j+nv])
    for a in range(nu-1):
        for b in (0, nv-1): j = a*nv+b; F.append([j, j+nv, j+nv+nu*nv, j+nu*nv])
    mesh('hull', V, F, W, smooth=True, parent=boat)
    boxes('deck', [(x, 0, .95) for x in np.arange(-9, 9.1, .42)], [(.39, 5.6*(1-abs(x/13)**2.6)**.6, .12) for x in np.arange(-9, 9.1, .42)], W, wob=.01, parent=boat)
    G = granite(); boxes('cargo', [(-3.6, 0, 1.85), (0, 0, 1.95), (3.4, 0, 1.8)], [(2.6, 2.3, 1.7), (3.2, 2.5, 1.9), (2.3, 2.1, 1.6)], G, wob=.05, bevel=.05, parent=boat)
    rope([(6.2, 0, .9), (6.2, 0, 11.5)], .16, W, boat); rope([(6.2, -4.6, 10.6), (6.2, 4.6, 10.6)], .1, W, boat); rope([(6.2, -4.3, 3.6), (6.2, 4.3, 3.6)], .09, W, boat)
    V = []; F = []; m_ = 24
    for i in range(m_+1):
        for j in range(m_+1): u, v = i/m_, j/m_; V.append((6.35+1.3*math.sin(math.pi*u)*math.sin(math.pi*v)**.7, (v-.5)*(8.6+.5*u), 3.6+7*u))
    for i in range(m_):
        for j in range(m_): a = i*(m_+1)+j; F.append([a, a+1, a+m_+2, a+m_+1])
    sm = mat('sail', base=(.78, .68, .5), var=0, bump=.3, fine=3, stain=.4); mesh('sail', V, F, sm, smooth=True, parent=boat)
    rm = mat('rope', base=(.4, .3, .17), var=0)
    for e in ((12.6, 0, 3.6), (-12.4, 0, 3.6), (1, 2.9, 1.6), (1, -2.9, 1.6)): rope([(6.2, 0, 11.3), e], .025, rm, boat)
    for z in (1.2, 2.2): rope([(-5.1, -1.35, z), (5, -1.35, z)], .03, rm, boat)
    oars = []
    for i in range(5):
        for sg in (-1, 1):
            px = -8.2+i*.95 if i < 3 else 7.6+(i-3)*1.; w = 2.9*(1-abs(px/13)**2.6)**.6
            person('pull', (px, sg*(w-.75), 1.02), math.pi if 0 else 0, boat, .98)
            o = empty('oar', (px+.7, sg*(w-.1), 1.95)); o.parent = boat; rope([(0, -sg*.7, .3), (0, sg*3.4, -1.9)], .035, W, o); boxes('bl', [(0, sg*3.5, -1.95)], (.3, .9, .06), W, parent=o); oars.append((o, sg))
    person('stand', (10.2, 0, 1.6), 0, boat); person('stand', (-10.6, .2, 1.7), 0, boat)
    def an(t, f):
        kf(boat, f, loc=(-14+1.7*t, 0, .06*math.sin(t*.9)), rot=(.018*math.sin(t*.8), .01*math.sin(t*1.1), 0))
        for o, sg in oars: kf(o, f, rot=(sg*.16*math.sin(t*2.2+1.4), 0, sg*.35*math.cos(t*2.2)))
        nz.inputs['W'].default_value = t*.22; nz.inputs['W'].keyframe_insert('default_value', frame=f)
    return dict(exposure=0.1, cam=path(((6, -27, 3.2), (-9, 0, 4), 28), ((14, -23, 3.6), (0, 0, 3.6), 28), ((26, -19, 5.5), (9, 0, 3.6), 30)), anim=an, haze=(1100, (.95, .72, .5)), K=5)

def s06(D):
    S = sand(ripple=1.2, fine=9., dist=.035, scale=1.); x, y = np.meshgrid(np.linspace(-45, 75, 420), np.linspace(-40, 40, 300), indexing='ij')
    z = smooth_noise(x, y, 5, 4, .25)*.09*np.clip((abs(y)-1.8)/3, 0, 1)+np.clip((y-14)/20, 0, 1)*(2+1.5*smooth_noise(x, y, 8, 3, .12)); i = np.arange(420*300).reshape(420, 300)
    mesh('g', np.stack([x, y, z], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), S, smooth=True)
    d = desert(amp=12, flat=60); d.location.z = -.8
    pyramid(m=limestone(), z1=52, loc=(60, 330, 0), core=True)
    sky(20, 60, .11); sun(24, -125, 5, (1, .78, .52), .01)
    wet = mat('wet', base=(.23, .15, .085), rough=.55, var=0, bump=.4, fine=9., dist=.02, spec=.6, stain=.4)
    k = 60; V = [(-30, sg*(1.6+.12*math.sin(j)), .10) for j, sg in ((0, -1), (1, 1))]
    V = []; F = []
    k = 300
    for j in range(k+1): xx = -34+j*.12; V += [(xx, -1.5-.1*math.sin(j*.31)-.06*math.sin(j*.83), .018), (xx, 1.5+.1*math.sin(j*.27)+.06*math.sin(j*.71), .018)]
    for j in range(k): F.append([2*j, 2*j+2, 2*j+3, 2*j+1])
    wt = mesh('wet', V, F, wet)
    rig = empty('sled'); W = mat('wood', base=(.33, .19, .095), var=.3, scale=1.5, bump=.6, fine=7, dist=.03); rm = mat('rope', base=(.42, .32, .19), var=0)
    boxes('sl', [(0, -.8, .25), (0, .8, .25)]+[(q, 0, .45) for q in (-1.5, -.75, 0, .75, 1.5)]+[(2.35, -.8, .42), (2.35, .8, .42)], [(4.3, .22, .3)]*2+[(.2, 2, .14)]*5+[(.6, .22, .3)]*2, W, wob=.015, bevel=.02, parent=rig)
    boxes('blk', [(0, 0, 1.22)], (2.6, 1.7, 1.4), limestone(base=(.68, .55, .39), scale=1.5, bump=.9), wob=.05, bevel=.05, parent=rig)
    for q in (-.7, .7): rope([(q, -.95, .5), (q, -.9, 1.96), (q, .9, 1.96), (q, .95, .5)], .03, rm, rig)
    ps = []
    for r_ in (-.62, .62):
        for i in range(8): ps.append(person('pull', (4.4+i*1.25, r_+.0, .05), 0, rig, R.uniform(.95, 1.04)))
        rope([(2.4, r_, .5), (4.6, r_+.05*np.sign(r_), 1.08), (14.6, r_+.05*np.sign(r_), 1.12)], .028, rm, rig)
    for q in (-.5, .5): ps.append(person('push', (-2.05, q, .05), 0, rig))
    wp = person('pour', (3.05, -1.75, .05), 1.35, rig); ps.append(wp); ps.append(person('walk', (1, -3.1, .05), 0, rig)); ps.append(person('walk', (6, 2.6, .05), 0, rig))
    jar = mesh('jar', *_loft((3.13, -1.32, 1.15), (3.16, -1.08, 1.06), .15, .1), mat('clay', base=(.42, .17, .08), var=0), smooth=True, parent=rig)
    wm = mat('wtr', base=(.75, .85, .9), rough=.05, var=0, bump=0, spec=1.); drops = [mesh('d', *_loft((0, 0, 0), (0, 0, .05), .018, .012, 6, 3), wm, smooth=True, parent=rig) for _ in range(46)]
    def an(t, f):
        X = -9+.62*t; kf(rig, f, loc=(X, 0, 0)); kf(wt, f, loc=(X+.7, 0, 0))
        for p in ps: walk(p, t, f, 3.4, .36)
        for j, d_ in enumerate(drops):
            q = (t*1.7+j/len(drops)) % 1; T = q*.46; kf(d_, f, loc=(3.17+.05*math.sin(j*7), -1.0+.55*T+.05*math.cos(j*5), 1.05-4.9*T*T))
    return dict(exposure=-0.45, cam=path(((-1, -8.2, 1.5), (-4, 0, 1.0), 28), ((-1.6, -5.9, 1.15), (-3.4, 0, .9), 30), ((3.5, -7, 2.2), (-.4, 0, 1.0), 28), ((12.5, -6.5, 3.2), (2, 0, .9), 28)), anim=an, haze=(700, (.88, .72, .54)), K=6)

def s07(D):
    desert(centers=((0, 0), (260, 0))); L = limestone(base=(.62, .49, .33)); T = 58
    pyramid(m=L, z1=T, core=False, rough=.2, missing=.02); w = B*(1-T/H)-1; 
    n = int(2*w/2.4); g = (np.arange(n)+.5)*2.4-w; gx, gy = np.meshgrid(g, g); keep = ~((gx > 20) & (abs(gy) < 20) & (R.random(gx.shape) < .35))
    boxes('deck', np.c_[gx[keep], gy[keep], np.full(keep.sum(), T-.2)+R.normal(0, .1, keep.sum())], (2.3, 2.3, 1.45), L, wob=.06)
    mesh('floor', [(-w, -w, T-1.2), (w, -w, T-1.2), (w, w, T-1.2), (-w, w, T-1.2)], [[0, 1, 2, 3]], L)
    # straight ramp on +x face
    x0, x1 = 400., w-2; M = mat('mud', base=(.44, .30, .18), var=.1, bump=.8, fine=2., dist=.12); hw = 9
    prof = [(x0, 0), (x1, T+.2)]; V = [(x0, -hw, 0), (x0, hw, 0), (x1, hw, T+.3), (x1, -hw, T+.3), (x1, -hw-16, 0), (x1, hw+16, 0)]
    mesh('ramp', V, [[0, 1, 2, 3], [0, 3, 4], [1, 5, 2], [3, 2, 5, 4]], M)
    ang = math.atan2(T+.3, x0-x1); W = mat('wood', base=(.3, .18, .09)); rm = mat('rope', base=(.42, .32, .19), var=0)
    q = np.arange(x1+4, x0, 3.2); boxes('logs', [(a, -4+0, (x0-a)*math.tan(ang)+.05) for a in q]+[(a, 4, (x0-a)*math.tan(ang)+.05) for a in q], (.3, 5.6, .22), W)
    gangs = []
    for i in range(13):
        g_ = empty('gang'); ln = -4 if i % 2 else 4; s_ = x1+8+i*24
        boxes('b', [(0, 0, 1.15)], (2.3, 1.6, 1.4), L, wob=.05, parent=g_); boxes('s', [(0, -.7, .25), (0, .7, .25)], (3.2, .2, .3), W, parent=g_)
        pp = [person('pull', (3.4+j*1.25, r_, 0), 0, g_) for j in range(6) for r_ in (-.6, .6)]+[person('push', (-1.9, 0, 0), 0, g_)]
        for r_ in (-.6, .6): rope([(1.6, r_, .4), (10, r_, 1.12)], .03, rm, g_)
        gangs.append((g_, ln, s_, pp))
    # gang at camera end, workers on deck and base
    for i in range(70): person(['stand', 'push', 'walk', 'pour'][i % 4], (R.uniform(-w+4, w-4), R.uniform(-w+4, w-4), T+.5), R.uniform(0, 6.3))
    for i in range(60): a = R.uniform(150, 400); person(['stand', 'walk'][i % 2], (a, R.choice([-1, 1])*R.uniform(30, 75), 0), R.uniform(0, 6.3))
    boxes('stack', [(R.uniform(150, 390), R.choice([-1, 1])*R.uniform(34, 80), .7+1.4*(j % 2)) for j in range(260)], (2.3, 1.7, 1.4), L, wob=.06, yaw=R.uniform(0, 3, 260))
    boxes('huts', [(R.uniform(200, 420), R.uniform(95, 190), 1.6) for j in range(46)], (7, 6, 3.4), M, wob=.2, yaw=R.uniform(-.2, .2, 46))
    sky(24, 60, .12); sun(24, -118, 5, (1, .74, .47), .01)
    def an(t, f):
        for g_, ln, s_, pp in gangs:
            a = s_-.75*t; kf(g_, f, loc=(a, ln, (x0-a)*math.tan(ang)+.2), rot=(0, ang, math.pi))
            for p in pp: walk(p, t, f, 3.6, .34)
    zz = lambda a: (x0-a)*math.tan(ang)
    return dict(exposure=-0.55, cam=path(((338, -17, zz(338)+6), (285, 0, zz(285)+3), 26), ((300, -38, 34), (190, 0, 34), 26), ((255, -120, 72), (70, 0, 40), 26), ((215, -190, 118), (40, 0, 38), 26)), anim=an, haze=(1300, (.9, .74, .56)), K=5)

# ---------------------------------------------------------------- cutaway model
TA = math.tan(math.radians(26.5)); W_ = 1.5
def band(a, b, t=W_):
    d = np.array(b, float)-a; d /= np.linalg.norm(d); n = np.array([-d[1], d[0]])*t
    return [tuple(np.array(a)-n), tuple(np.array(b)-n), tuple(np.array(b)+n), tuple(np.array(a)+n)]
ENT = (102.5, 17.); DB = (9., 17-(102.5-9)*TA*1.0); JN = (76., 17-(102.5-76)*TA); GS = (41.7, JN[1]+(76-41.7)*TA); GE = (-2., GS[1]+43.7*TA)
KZ = GE[1]+1.
SH = dict(desc=band(ENT, DB), sub=[(9.5, DB[1]-1.5), (-9, DB[1]-3), (-9, DB[1]+4), (9.5, DB[1]+4)], asc=band(JN, GS),
    qp=band((GS[0]+1, GS[1]), (0, GS[1])), queen=[(3.5, GS[1]-1.5), (-3.5, GS[1]-1.5), (-3.5, GS[1]+5), (0, GS[1]+8), (3.5, GS[1]+5)],
    gal=[(GS[0], GS[1]-1.5), (GE[0], GE[1]-1.5), (GE[0], GE[1]+7.5), (GS[0], GS[1]+7.5)], kp=band((GE[0]+1, KZ), (-8, KZ), 1.1),
    king=[(-7, KZ-1.2), (-17, KZ-1.2), (-17, KZ+6), (-7, KZ+6)])
for i in range(5): SH['r%d' % i] = [(-7.4, KZ+7.2+i*2.7), (-16.6, KZ+7.2+i*2.7), (-16.6, KZ+9+i*2.7), (-7.4, KZ+9+i*2.7)] if i < 4 else [(-7.4, KZ+18), (-16.6, KZ+18), (-12, KZ+23.5)]
VOID = band((38, GS[1]+27), (4, GS[1]+27+34*TA), 3.6); CORR = band((99.5, 24.2), (90.5, 24.2), 1.3)
SHAFT = [((-7, KZ+1.5), (-7+0, KZ+1.5))]
def fy(z): return B*(1-z/H)

def cutaway(front=False, warm=7., glow=True, extra=(), shafts=True):
    L = limestone(); sec = mat('sec', base=(.44, .29, .17), var=0, bump=.9, fine=1.1, dist=.12, brick=(3.1, 1.45), stain=.35); rock = mat('rock', base=(.40, .28, .18), var=0, bump=1., fine=.6, dist=.5, stain=.6)
    pyramid(m=L, side='-x', ch=1.45)
    s = prism('sec', [(B-2.2, 0), (-B+2.2, 0), (0, H-2.5)], -7, 0, sec); r = prism('rock', [(-260, .0), (260, .0), (260, -90), (-260, -90)], -9, 0.05, rock)
    sh = dict(SH, **dict(extra)); cut = [prism('c', p, -5.2, 3, None) for p in sh.values()]; import copy
    cut2 = [prism('c', sh[k], -5.2, 3, None) for k in ('desc', 'sub', 'asc')]
    boolean(s, cut); boolean(r, cut2)
    hot = {}
    for k, p in sh.items():
        big = k in ('king', 'queen', 'gal', 'sub'); m = mat('gl'+k, base=(1, .40, .09), emit=(.9 if big else 1.5)*warm/7); m.use_fake_user = True
        prism('g'+k, p, -5.3, -5.05, m); hot[k] = m
    def pt(y, z, e): light('POINT', (-2.2, y, z), e, (1, .55, .22), .5)
    pt(-12, KZ+3, 900); pt(0, GS[1]+2, 700); pt(0, DB[1]+1, 900)
    for q in (.1, .35, .6, .85): pt(GS[0]+(GE[0]-GS[0])*q, GS[1]+(GE[1]-GS[1])*q+3, 500)
    boxes('sarc', [(-3.2, -14.2, KZ-.4)], (2.4, 1.6, 1.5), granite(base=(.2, .09, .07)))
    if shafts:
        sm = mat('shf', base=(1, .48, .14), emit=1.3)
        def to_face(y0, z0, ang, sg, full=1.):  # shaft from chamber to the face
            t = math.tan(math.radians(ang)); y = y0
            while abs(y) < fy(z0+abs(y-y0)*t): y += sg*.25
            y = y0+(y-y0)*full; return [(.03, y0, z0), (.03, y, z0+abs(y-y0)*t)]
        for a in ((-7, KZ+1.5, 32.5, 1), (-17, KZ+1.5, 45, -1), (3.5, GS[1]+2, 39, 1, .72), (-3.5, GS[1]+2, 39.6, -1, .72)): rope(to_face(*a), .28, sm)
    d = desert(amp=9, flat=300); me = d.data; import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > -1 and abs(v.co.y) < 1e9], context='VERTS'); bm.to_mesh(me); bm.free()
    fr = None
    if front:
        g = desert(amp=9, flat=300); bm = bmesh.new(); bm.from_mesh(g.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x < -90], context='VERTS')
        for v in bm.verts: v.co.x = max(v.co.x, .3)
        bm.to_mesh(g.data); bm.free(); fr = (pyramid(m=L, side='+x', ch=1.45), g)
    return fr, hot

def cut_light(warm=False):
    sky(30, 60, .055); sun(38, -32, 3.2, (1, .82, .6), .02); light('AREA', (260, -120, 160), 2.2e5, (.55, .7, 1), 120, target=(0, 0, 40))

def s08(D):
    desert(); L = limestone(); A = pyramid(m=limestone(base=(.66, .40, .20)), z1=30.4, core=True); top = empty(); pyramid(m=limestone(base=(.62, .49, .34)), z0=30.4, parent=top)
    mesh('b', [(x*90, y*90, 30.2) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [[0, 1, 2, 3]], limestone(base=(.66, .40, .20)))
    sky(30, 60, .1); sun(34, 14, 5, (1, .8, .56), .01)
    # downward load arrows
    am = mat('ar', base=(1, .35, .08), emit=7.); ars = []
    for i in range(3): ars.append(1)
    up = lambda t: 26*(ss((t-3.)/2.2)-ss((t-9.6)/1.6))
    def an(t, f): kf(top, f, loc=(0, 0, up(t)))
    return dict(exposure=-0.5, cam=path(((250, -205, 58), (0, 0, 58), 27), ((285, -130, 62), (0, 0, 64), 27), ((300, -40, 50), (0, 0, 60), 27)), anim=an, haze=(1600, (.88, .76, .6)), K=4,
        labels=[('50%', (95, -95, 14), 3.6, 10.2), ('50%', (40, -40, 92), 5., 10.2)])

def s09(D):
    fr, hot = cutaway(front=True, warm=15.); cut_light()
    def an(t, f):
        q = ss((t-1.)/3.4); kf(fr[0], f, loc=(0, 0, 420*q**1.5)); kf(fr[1], f, loc=(0, 0, -130*q))
    return dict(exposure=-.3, cam=path(((360, -70, 70), (0, 0, 52), 27), ((330, -10, 62), (0, 0, 46), 27), ((262, 0, 44), (0, 6, 32), 28), ((190, 25, 34), (0, 14, 22), 28), ((120, 80, 26), (0, 84, 12), 28)), anim=an, haze=(1500, (.80, .72, .62)), K=4,
        labels=[('ராஜாவின் அறை', (0, -12, KZ+9), 5., 9.2), ('ராணியின் அறை', (0, -2, GS[1]+3), 6.4, 9.6), ('மர்ம அறை', (0, 0, DB[1]+8), 8., 11.)])

def s18(D):
    fr, hot = cutaway(extra=(('void', VOID),), warm=4.); flat_world((.012, .02, .045)); sun(40, -30, .55, (.55, .7, 1), .03); light('AREA', (240, -60, 150), 1.5e5, (.4, .55, 1), 90, target=(0, 20, 50))
    vm = hot['void'].node_tree.nodes['Principled BSDF']; vm.inputs['Emission Color'].default_value = (.12, .6, 1, 1); c = np.mean(VOID, 0)
    vl = light('POINT', (4, *c), 0, (.15, .6, 1), 2.)
    mm = mat('mu', base=(.35, .75, 1), emit=7.); rays = []
    for i in range(70):
        th = R.normal(0, .32); d = Vector((0, math.sin(th), -math.cos(th))); o = mesh('mu', *_loft((0, 0, 0), tuple(-d*R.uniform(6, 13)), .17, .03, 6, 3), mm); rays.append((o, d, R.uniform(-75, 95), R.uniform(0, 1), R.uniform(1.5, 9)))
    def an(t, f):
        for o, d, y, ph, x in rays:
            q = (t*.30+ph) % 1; kf(o, f, loc=tuple(Vector((x, y, 60))+d*(-120+240*q)))
        p = ss((t-6.5)/2.)*(.8+.2*math.sin(t*3)); vm.inputs['Emission Strength'].default_value = .03+1.1*p; vm.inputs['Emission Strength'].keyframe_insert('default_value', frame=f); vl.data.energy = 2600*p; vl.data.keyframe_insert('energy', frame=f)
    return dict(cam=path(((250, -70, 95), (0, 5, 55), 28), ((205, -10, 75), (0, 12, 50), 28), ((120, 25, 62), (0, 20, 56), 28), ((78, 30, 58), (0, 21, 57), 28)), anim=an, K=5,
        labels=[('?', (0, c[0], c[1]), 9.2, 30)])

# ---------------------------------------------------------------- interiors
def rows(a, b, step): n = max(1, round((b-a)/step)); return a+(np.arange(n)+.5)*(b-a)/n, (b-a)/n
def wall(name, m, axis, pos, u0, u1, z0, z1, bl, bh, d=.5, bevel=.012, wob=.006, parent=None, jit=.012):
    """masonry wall. axis: normal axis (0/1); pos: inner-face coordinate, sign of d = outward direction"""
    zs, hz = rows(z0, z1, bh); C = []; S = []
    for i, z in enumerate(zs):
        us, l = rows(u0, u1, bl*R.uniform(.8, 1.2)); us = us+(0 if i % 2 else 0)
        for u in us:
            c = [0, 0, z]; s = [0, 0, hz-.004]; c[axis] = pos+d/2+R.normal(0, jit); s[axis] = abs(d); c[1-axis] = u; s[1-axis] = l-.004; C.append(c); S.append(s)
    return boxes(name, C, S, m, wob=wob, bevel=bevel, parent=parent)
def slabs(name, m, x0, x1, y0, y1, z, t, step, axis=1, **k):
    us, l = rows(*((y0, y1) if axis else (x0, x1)), step); C = [((x0+x1)/2, u, z) if axis else (u, (y0+y1)/2, z) for u in us]; S = [(x1-x0, l-.005, t) if axis else (l-.005, y1-y0, t) for u in us]
    return boxes(name, C, S, m, **{**dict(wob=.006, bevel=.012), **k})

def torch(e=60, parent=None, loc=(0, 0, 0), color=(1, .56, .24)): return light('POINT', loc, e, color, .06, parent)

def s10(D):
    M = limestone_in(); piv = empty('piv'); piv.rotation_euler[0] = math.radians(-26.5); L = 70; w, h = .53, .62
    for sg in (-1, 1): wall('w', M, 0, sg*w, -2, L, -h, h, 1.3, .62, d=sg*.5, parent=piv, jit=.018, wob=.012, bevel=.02)
    slabs('f', M, -w-.3, w+.3, -2, L, -h-.25, .5, 1.5, parent=piv, wob=.014, bevel=.02); slabs('c', M, -w-.3, w+.3, -2, L, h+.25, .5, 1.7, parent=piv, wob=.014, bevel=.02)
    W = mat('wood', base=(.3, .18, .09)); slabs('st', W, -.32, .32, -2, L, -h+.02, .035, .55, parent=piv)
    flat_world((0, 0, 0)); t1 = torch(11, piv, (0, 0, 0)); sp = light('SPOT', (0, 0, 0), 420, (1, .66, .36), .05, piv, (0, 1, 0), 1.0)
    end = light('AREA', (0, 62, 0), 14, (1, .5, .2), 1., piv)
    v = 17/D; M4 = Matrix.Rotation(math.radians(-26.5), 4, 'X')
    pos = lambda t: 1+v*t+1.2*ss(t/3)
    def an(t, f):
        y = pos(t); kf(t1, f, loc=(.12, y+1.5, .25)); sp.location = (.2, y+.1, .2); sp.keyframe_insert('location', frame=f)
    def cam(u):
        t = u*D; y = pos(t); return tuple(M4@Vector((.05*math.sin(t*1.9), y, .12+.03*abs(math.sin(t*2.6))))), tuple(M4@Vector((.10*math.sin(t*.8), y+4, -.05))), 20
    return dict(exposure=0.1, cam=cam, anim=an, K=12, spp=8)

def rough_box(name, x0, x1, y0, y1, z0, z1, m, amp=.35, res=.14, seed=1, floor_amp=None):
    """rock-cut room (inward displaced)"""
    F = []; V = []
    def face(o, u, v, n, a):
        nu, nv = int(np.linalg.norm(u)/res)+1, int(np.linalg.norm(v)/res)+1; o, u, v, n = map(lambda q: np.array(q, float), (o, u, v, n)); s, t = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij')
        P = o+u*s[..., None]+v*t[..., None]; q = P@np.array([1., .9, .5]); r_ = P@np.array([-.6, 1., 1.1]); d = smooth_noise(q, r_, seed, 6, 1.0); d = d+.5*np.floor(d*3)/3
        P = P+n*(d*a)[..., None]; k = len(V); V.extend(P.reshape(-1, 3).tolist()); i = np.arange(nu*nv).reshape(nu, nv)+k; F.extend(np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4).tolist())
    X, Y, Z = x1-x0, y1-y0, z1-z0; e = amp*1.2; fa = floor_amp or amp
    face((x0-e, y0-e, z0), (X+2*e, 0, 0), (0, Y+2*e, 0), (0, 0, 1), fa); face((x0-e, y0-e, z1), (X+2*e, 0, 0), (0, Y+2*e, 0), (0, 0, 1), amp*.45)
    face((x0, y0-e, z0-e), (0, Y+2*e, 0), (0, 0, Z+2*e), (1, 0, 0), amp); face((x1, y0-e, z0-e), (0, Y+2*e, 0), (0, 0, Z+2*e), (1, 0, 0), amp)
    face((x0-e, y0, z0-e), (X+2*e, 0, 0), (0, 0, Z+2*e), (0, 1, 0), amp); face((x0-e, y1, z0-e), (X+2*e, 0, 0), (0, 0, Z+2*e), (0, 1, 0), amp)
    return mesh(name, V, F, m, smooth=False)

def s11(D):
    M = mat('rk', base=(.42, .31, .21), var=0, bump=1., fine=5., dist=.05, stain=.5); r = rough_box('room', -7, 7, -4.1, 4.1, 0, 3.6, M, .42, .11, 4, .5)
    boxes('ridge', [(-5.6+i*.9, 2.5+.4*math.sin(i*2), .5+.25*math.sin(i*1.7)) for i in range(7)], [(.8, 2.8, 1.5+.4*math.sin(i)) for i in range(7)], M, wob=.22, bevel=.08)
    k = 260
    s = R.gamma(2, .07, (k, 1))*R.uniform(.6, 1.4, (k, 3)); boxes('rb', np.c_[R.uniform(-6.6, 6.6, k), R.uniform(-3.9, 3.9, k), np.full(k, .32)], s, M, wob=.03, yaw=R.uniform(0, 6, k), bevel=.01)
    # dark square doorway at far wall
    boxes('door', [(-6.75, 0, 1.2)], (.8, .85, 1.0), mat('blk', base=(.003, .003, .003), var=0))
    flat_world((0, 0, 0)); a = torch(170, None, (4, -1, 2)); torch(95, None, (-4.6, -.6, 1.6), (1, .48, .18)); torch(45, None, (2.3, -.5, .55), (1, .35, .1)); light('AREA', (0, 0, 3), 26, (.45, .6, 1), 3)
    p = person('stand', (-3.2, -1.7, .35), .8)
    def an(t, f): kf(a, f, loc=(4.6-.35*t, -1.8+.1*t, 2.0))
    return dict(cam=path(((5.9, 1.6, 1.9), (-2, -.6, 1.3), 21), ((4.6, .2, 1.75), (-3, -.3, 1.25), 21), ((2.4, 1.9, 1.8), (-4, -1.4, 1.2), 22)), anim=an, K=2, spp=10)

def gallery():
    piv = empty('piv'); piv.rotation_euler[0] = math.radians(26.3); M = limestone_in(base=(.55, .43, .30)); L = 46.7; w0 = 1.03; H0 = 2.2
    for sg in (-1, 1):
        wall('low', M, 0, sg*w0, 0, L, 0, H0, 1.7, 1.1, d=sg*.6, parent=piv)
        for i in range(7): wall('c%d' % i, M, 0, sg*(w0-.0775*(i+1)), 0, L, H0+i*.86, H0+(i+1)*.86, 1.9, .86, d=sg*.8, parent=piv, bevel=.018)
        slabs('bench', M, *sorted((sg*.52, sg*1.3)), 0, L, .27, .54, 1.5, parent=piv, wob=.012, bevel=.02)
    slabs('fl', M, -.6, .6, 0, L, -.1, .2, 1.4, parent=piv, wob=.012); slabs('cl', M, -.7, .7, 0, L, H0+7*.86+.2, .4, 1.3, parent=piv)
    W = mat('wood', base=(.3, .18, .09)); slabs('st', W, -.42, .42, 0, L, .02, .04, .5, parent=piv)
    boxes('end', [(0, L+.4, 1.9+3.4)], (3, .8, 6.8), M, parent=piv); boxes('step', [(0, L+.2, .4)], (3, 1.8, 1.7), M, parent=piv, bevel=.03); boxes('back', [(0, -.6, 5)], (3, .8, 8), M, parent=piv)
    return piv, L

def s12(D):
    piv, L = gallery(); flat_world((0, 0, 0)); Rm = Matrix.Rotation(math.radians(26.3), 4, 'X')
    for y in np.arange(3, L, 5.2):
        for sg in (-1, 1): light('POINT', (sg*.8, y, .75), 26, (1, .56, .24), .05, piv)
    person('stand', (.72, 22, .55), 2.5, piv).__class__; torch(60, piv, (0, L-1.5, 5))
    def cam(u):
        y = 2+17*ss(u*.92+.04); z = 1.35+1.5*ss(u); return tuple(Rm@Vector((0.12*math.sin(u*5), y, z))), tuple(Rm@Vector((0, y+9, 2.6+2.0*math.sin(u*3.1)))), 19
    return dict(exposure=0.45, cam=cam, K=2, spp=10)

def king(robbed=True):
    G = granite(); X, Y, Z = 10.47, 5.23, 5.84
    for sg in (-1, 1): wall('a', G, 1, sg*Y/2, -X/2, X/2, 0, Z, 1.9, Z/5, d=sg*.6, bevel=.012)
    for sg in (-1, 1): wall('b', G, 0, sg*X/2, -Y/2, Y/2, 0, Z, 1.7, Z/5, d=sg*.6, bevel=.012)
    slabs('f', G, -X/2, X/2, -Y/2, Y/2, -.2, .4, 1.3, 0, bevel=.012); slabs('c', G, -X/2-.4, X/2+.4, -Y/2-.4, Y/2+.4, Z+.6, 1.2, 1.2, 0, bevel=.02)
    boxes('door', [(4.4, Y/2-.02, .56)], (1.05, .12, 1.12), mat('blk', base=(.002, .002, .002), var=0)); boxes('sh', [(1.7, Y/2-.01, 1.0), (1.7, -Y/2+.01, 1.0)], (.2, .06, .2), mat('blk2', base=(.002, .002, .002), var=0))
    # sarcophagus: hollow box 2.28 x .98 x 1.05, broken corner
    D_ = granite(base=(.17, .085, .07), rough=.32); l, w, h, t = 2.28, .98, 1.05, .15; n = 40; V = []; F = []
    def tub():
        import bmesh
        o = boxes('sar', [(0, 0, h/2)], (l, w, h), D_); c = boxes('ci', [(0, 0, h/2+t)], (l-2*t, w-2*t, h), D_); d = blob('bk', [((l/2+.02, -w/2-.02, h+.04), (l/2+.04, -w/2-.04, h-.12), .27, .16), ((l/2-.3, -w/2-.03, h+.1), (l/2, -w/2, h), .16, .2)], D_, .03); do = link(bpy.data.objects.new('bk', d))
        boolean(o, [c, do]); m = o.modifiers.new('b', 'BEVEL'); m.width = .012; m.segments = 2; return o
    o = tub(); o.location = (-3.3, 0, 0); o.rotation_euler[2] = math.pi/2; flat_world((0, 0, 0)); return X, Y, Z

def dust_floor(n=140, x=5, y=2.5, m=None):
    s = R.gamma(1.6, .025, (n, 1))*R.uniform(.6, 1.4, (n, 3)); boxes('rb', np.c_[R.uniform(-x, x, n), R.uniform(-y, y, n), s[:, 2]*.4], s, m or granite(), wob=.008, yaw=R.uniform(0, 6, n))

def s13(D):
    king(); dust_floor(); torch(150, None, (3.9, 1.7, 1.7)); torch(85, None, (-4.5, -1.9, .5)); torch(60, None, (-4.5, 1.9, .5)); light('AREA', (0, 0, 5.6), 30, (.6, .7, 1), 3)
    person('stand', (-1.6, 1.6, 0), 3.6)
    return dict(exposure=0.6, cam=path(((4.9, 2.1, 1.0), (-2, 0, 1.7), 20), ((3.9, .8, 1.6), (-3, -.1, 2.2), 20), ((1.6, -.6, 1.7), (-3.3, 0, 1.4), 22)), K=2, spp=10)

def s14(D):
    king(); dust_floor(); torch(95, None, (-1.6, 1.8, 2.3)); torch(55, None, (-4.7, -2.0, .8)); a = torch(30, None, (-3.3, 0, 1.9)); light('AREA', (0, 0, 5.6), 25, (.6, .7, 1), 3)
    def cam(u): th = -1.15+2.3*ss(u*.94+.03); r = 3.0-.7*u; return (-3.3+r*math.cos(th), r*math.sin(th)*.72, 1.35+1.1*u), (-3.3, 0, .72), 25
    return dict(exposure=0.55, cam=cam, K=4, spp=9, labels=[('98 செ.மீ', (-3.3, -1.16, 1.13), 2., 6.5)])

def s16(D):
    king(); dust_floor(); torch(26, None, (-4.75, 1.9, 1.6)); a = torch(26, None, (-3.0, .5, 1.9)); light('AREA', (0, 0, 5.6), 34, (.35, .5, 1), 3)
    return dict(exposure=0.75, cam=path(((-.6, -1.3, 2.1), (-3.3, .1, .9), 24), ((-2., -.7, 2.3), (-3.3, .05, .7), 24), ((-2.75, -.12, 2.35), (-3.3, .02, .3), 22)), K=2, spp=10)

def s15(D):
    """sectional model of the relieving chambers with flowing load"""
    G = granite(base=(.42, .21, .16)); L = limestone_in(base=(.5, .39, .27), scale=.6); hw = 2.62; T = 7.; flat_world((.004, .005, .009))
    # view along x; section spans y; chamber depth -T..0
    z = 5.84; C = []; S = []
    slabs('f', G, -T, .0, -hw-2, hw+2, -.35, .7, 1.3, 0)
    for sg in (-1, 1): wall('w', G, 1, sg*hw, -T, 0, 0, z+13, 1.4, 1.17, d=sg*1.6)
    wall('bk', G, 0, -T, -hw, hw, 0, z+13, 1.3, 1.17, d=-.6); zc = z
    for i in range(5):
        slabs('b%d' % i, G, -T, .15, -hw-1.2, hw+1.2, zc+.7, 1.4, 1.25, 0, wob=.03, bevel=.04); light('POINT', (-1.8, 0, zc+2.0), 55, (1, .55, .24), .1); zc += 2.45
    # gable
    for sg in (-1, 1):
        for i in range(5):
            x = -T+.75+i*1.42; o = boxes('g', [(0, 0, 0)], (1.38, 5.6, 1.5), L, wob=.03, bevel=.04); o.location = (x, sg*2.0, zc+2.1); o.rotation_euler[0] = -sg*math.radians(33)
    zt = zc+4.6
    # surrounding core blocks
    C = []; S = []
    for iz in range(26):
        zz = .6+iz*1.35
        off = 5.35+(iz % 2)*.0; low = zz < zc+.6
        for y in ([sg*(off+j*2.3) for sg in (-1, 1) for j in range(6)] if low else np.arange(-17, 17.1, 2.3)+(iz % 2)*1.1):
            if zz >= zc+.6 and zz < zt+1.2-abs(y)*.62 +.9: continue
            C.append((-3.6, y, zz)); S.append((7.2+R.normal(0, .25), 2.25, 1.32))
    boxes('core', C, S, L, wob=.05, bevel=.05)
    light('POINT', (-2.2, 0, 3.4), 260, (1, .58, .27), .1); light('AREA', (16, -12, 26), 3800, (1, .78, .55), 6, target=(0, 0, 13)); light('AREA', (14, 16, 8), 900, (.45, .6, 1), 8, target=(0, 0, 11))
    boxes('sar', [(-3, -1.4, .52)], (2.28, .98, 1.05), granite(base=(.17, .085, .07)))
    am = mat('ar', base=(1, .28, .05), emit=11.); arr = []
    def arrow():
        V, F = [], []
        for p in ((((0, 0, -.55), (0, 0, .5), .1, .1)), ((0, 0, .5), (0, 0, .95), .34, .02)): v, f = _loft(*p); F += [[i+len(V) for i in q] for q in f]; V += v
        o = mesh('ar', V, F, am, smooth=True); o.visible_diffuse = o.visible_glossy = o.visible_shadow = False; return o
    lanes = [(-2.4, .7), (-1.0, .3), (1.0, .3), (2.4, .7), (-3.8, .1), (3.8, .1)]
    for y0, ph in lanes:
        for j in range(3): arr.append((arrow(), y0, (ph+j/3) % 1))
    def pos(y0, q):
        sg = np.sign(y0); a = np.array([y0, zt+13]); b = np.array([y0, zt+1.8-abs(y0)*.62]); c = np.array([sg*7.4, zt+1.8-7.4*.62-1.2]); d = np.array([sg*8.4, 1.]); P = [a, b, c, d]; l = [np.linalg.norm(P[i+1]-P[i]) for i in range(3)]; s = q*sum(l)
        for i in range(3):
            if s <= l[i] or i == 2: return P[i]+(P[i+1]-P[i])*s/l[i]
            s -= l[i]
    def an(t, f):
        for o, y0, ph in arr:
            q = (t*.10+ph) % 1; p = pos(y0, q); d = pos(y0, min(1, q+.03))-pos(y0, max(0, q-.03)); k = max(.001, min(1, q*10, (1-q)*10)); kf(o, f, loc=(.55, p[0], p[1]), rot=(-math.atan2(d[0], d[1]), 0, 0), scale=(k,)*3)
    return dict(cam=path(((11, -5, 4), (-2, 0, 3.4), 24), ((17, -5, 11), (-2, 0, 10), 24), ((24, -4, 17), (-2, 0, 15), 26), ((25, 5, 18), (-2, 0, 15), 26)), anim=an, K=6, spp=9)

def s17(D):
    M = limestone_in(base=(.58, .47, .34), scale=5., dist=.004); w = .105; L = 5.
    for sg in (-1, 1): wall('w', M, 0, sg*w, -1, L, -w, w, .9, .21, d=sg*.1, bevel=.002, wob=.002, jit=.002)
    slabs('f', M, -.2, .2, -1, L, -w-.05, .1, .8, wob=.002, bevel=.002); slabs('c', M, -.2, .2, -1, L, w+.05, .1, .7, wob=.002, bevel=.002)
    boxes('door', [(0, L-.05, 0)], (.206, .06, .206), limestone_in(base=(.70, .60, .46), scale=8., dist=.002), bevel=.004)
    cu = mat('cu', base=(.72, .30, .14), metal=1., rough=.35, var=0, scale=30., dist=.001, bump=.3); gr = mat('pat', base=(.12, .35, .26), rough=.8, var=0)
    for sg in (-1, 1): rope([(sg*.035, L-.07, .03), (sg*.035, L-.10, .028), (sg*.036, L-.105, .012), (sg*.036, L-.107, -.022)], .0042, cu); mesh('seal', *_loft((sg*.035, L-.081, .03), (sg*.035, L-.085, .03), .011, .009), gr, smooth=True)
    k = 120; s = R.gamma(1.6, .0022, (k, 1))*R.uniform(.6, 1.4, (k, 3)); boxes('rb', np.c_[R.uniform(-.1, .1, k), R.uniform(0, L, k), np.full(k, -w+.002)], s, M, wob=.0008, yaw=R.uniform(0, 6, k))
    bot = empty('bot'); al = mat('al', base=(.55, .56, .58), metal=1., rough=.3, var=0, bump=.05); bk = mat('rub', base=(.02, .02, .02), var=0, rough=.7); red = mat('led', base=(1, .06, .03), emit=14.)
    boxes('bd', [(0, 0, -.045), (0, .07, -.02), (0, .1, .012)], [(.09, .26, .03), (.07, .1, .03), (.045, .05, .04)], al, bevel=.004, parent=bot)
    boxes('tr', [(sg*.062, 0, -.065) for sg in (-1, 1)], (.026, .28, .055), bk, bevel=.012, parent=bot); boxes('tu', [(sg*.062, 0, .085) for sg in (-1, 1)], (.02, .2, .025), bk, bevel=.008, parent=bot); boxes('arm', [(sg*.05, y, .02) for sg in (-1, 1) for y in (-.05, .05)], (.008, .012, .12), al, parent=bot)
    boxes('led', [(-.025, -.131, -.04), (.025, -.131, -.04)], (.008, .004, .006), red, parent=bot); rope([(0, -.13, -.045), (.01, -.5, -.1), (-.01, -3, -.1)], .005, bk, bot)
    light('SPOT', (0, .16, .03), 9, (.92, .96, 1), .008, bot, (0, 1.2, -.01), 1.9); light('POINT', (0, -.45, .07), .28, (1, .75, .5), .02, bot); flat_world((0, 0, 0))
    Y = lambda t: 1.9+2.05*ss(t/(D*.72))
    CUT = round(D*.52*4)/4; sp = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SPOT'][0]
    def an(t, f): kf(bot, f, loc=(.0015*math.sin(t*3), Y(t), 0)); sp.data.energy = 9 if t < CUT else 3.4; sp.data.keyframe_insert('energy', frame=f)
    def cam(u):
        t = u*D
        if t < CUT: return (.028, Y(t)-.62, .075), (0, Y(t)+.4, -.02), 19
        y = Y(t)+.24+.12*ss((t-CUT)/(D-CUT)); return (.012*math.sin(t*.9), y, .012), (.004*math.sin(t*1.3), y+1, 0), 21
    return dict(cam=cam, anim=an, K=12, spp=7, cuts=[CUT])

def s19(D):
    M = limestone_in(base=(.55, .43, .30), bump=1., dist=.04); L = 9.; w = 1.05; h = 1.35
    for sg in (-1, 1): wall('w', M, 0, sg*w, -1, L, 0, h, 1.3, .68, d=sg*.6, wob=.03, bevel=.03, jit=.05)
    slabs('f', M, -w-.4, w+.4, -1, L, -.25, .5, 1.2, wob=.04, bevel=.03, jit=0) if 0 else slabs('f', M, -w-.4, w+.4, -1, L, -.25, .5, 1.2, wob=.04, bevel=.03)
    for sg in (-1, 1):
        for i in range(8):
            o = boxes('ch', [(0, 0, 0)], (1.95, 1.2, .5), M, wob=.03, bevel=.035); o.location = (sg*.62, -.4+i*1.24, h+.72); o.rotation_euler[1] = sg*math.radians(43)
    boxes('end', [(0, L+.2, 1.2)], (3, .6, 3), M, wob=.04); k = 420; s = R.gamma(1.6, .035, (k, 1))*R.uniform(.6, 1.4, (k, 3)); boxes('rb', np.c_[R.uniform(-1, 1, k), R.uniform(0, L, k), np.full(k, .02)], s, M, wob=.015, yaw=R.uniform(0, 6, k))
    flat_world((0, 0, 0)); a = light('SPOT', (0, 0, 1.), 330, (.95, .97, 1), .03, None, (0, 5, .9), 1.5); b = light('POINT', (0, 0, 1), 9, (.8, .9, 1), .05); light('POINT', (.4, L-.8, .4), 5, (1, .45, .15), .05)
    def cam(u): y = -.2+4.6*ss(u*.9+.05); return (.28*math.sin(u*4), y, .85+.2*u), (.2*math.sin(u*3+1), y+3.5, .95+.25*math.sin(u*4)), 19
    def an(t, f):
        l, tg, _ = cam(t/D); kf(b, f, loc=(l[0]+.15, l[1]+.6, l[2]+.2)); a.location = (l[0]+.12, l[1], l[2]+.1); aim(a, tg); a.keyframe_insert('location', frame=f); a.keyframe_insert('rotation_quaternion', frame=f)
    return dict(cam=cam, anim=an, K=3, spp=10)

def s20(D):
    giza(); sky(1.5, 100, .10, turb=2.5); sun(4, 190, 1.6, (1, .42, .2), .02); sun(40, -60, .28, (.5, .65, 1), .05)
    door = mat('dr', base=(1, .55, .2), emit=26.); y = -fy(17)-.6; boxes('d', [(0, y, 17)], (3, 1.2, 3.4), door); light('SPOT', (0, y-1, 18), 5e4, (1, .55, .22), .5, target=(0, y-40, 0), spot=1.4); light('POINT', (0, y-3.5, 18), 9000, (1, .52, .2), .5)
    p = person('stand', (10, -176, 0), 1.75); person('stand', (12, -175, 0), 1.6)
    return dict(cam=path(((8, -181.5, 1.9), (2, -100, 22), 24), ((30, -215, 10), (0, -60, 40), 24), ((85, -330, 50), (-30, 0, 58), 26), ((130, -430, 95), (-60, 0, 62), 26)), haze=(900, (.52, .34, .34)), K=4)
