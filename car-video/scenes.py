"""3D காட்சிகள் (Blender Cycles).
python scenes.py <out_dir> <timing.json> still <shot> <t>        ஒரு சோதனைப் படம்
python scenes.py <out_dir> <timing.json> plan                    frame எண்ணிக்கை
python scenes.py <out_dir> <timing.json> render <worker> <n>     முழு render (n-ல் ஒரு பங்கு)
ஒரே நிலையில் உள்ள frame-கள் ஒருமுறை மட்டுமே render ஆகும்."""
import bpy, sys, json, math, os, hashlib, random
from math import pi, sin, cos, tau
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

FPS = 24
R = .5                                    # சக்கர ஆரம்
W0, W1 = 1.2, .76                         # சக்கரங்களின் x, y இடம்
D = bpy.data
clamp = lambda x, a=0., b=1.: max(a, min(b, x))
def ease(t, a, b):
    x = clamp((t-a)/(b-a)); return x*x*(3-2*x)
def drop(t, a, d=.7):
    """மேலிருந்து விழுந்து சிறிது துள்ளி நிற்கும் உயரம் 1->0"""
    x = (t-a)/d
    if x <= 0: return 1.
    if x < .6: return 1-(x/.6)**2
    if x < 1: y = (x-.6)/.4; return .06*4*y*(1-y)
    return 0.

# ---------------------------------------------------------------- materials
M = {}
def mat(name, col, rough=.5, metal=0., coat=0., trans=0., emit=0., noise=None, bump=0.):
    if name in M: return M[name]
    m = D.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = .04
    b.inputs['Transmission Weight'].default_value = trans
    if emit:
        b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    if noise:
        scale, col2, stretch = noise
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
        n = nt.nodes.new('ShaderNodeTexNoise'); r = nt.nodes.new('ShaderNodeValToRGB')
        mp.inputs['Scale'].default_value = stretch
        n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 4
        r.color_ramp.elements[0].position = .32; r.color_ramp.elements[1].position = .68
        r.color_ramp.elements[0].color = (*col, 1); r.color_ramp.elements[1].color = (*col2, 1)
        L = nt.links.new
        L(tc.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], n.inputs['Vector'])
        L(n.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Base Color'])
        if bump:
            bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .02
            L(n.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    M[name] = m; return m
def rubber(): return mat('rubber', (.018,.018,.02), .72)
def steel():  return mat('steel', (.72,.73,.75), .22, 1)
def dark():   return mat('dark', (.05,.055,.06), .45, .6)
def wood():   return mat('wood', (.50,.27,.11), .5, noise=(3,(.27,.12,.045),(.6,7,7)), bump=.25)
def wood2():  return mat('wood2', (.62,.40,.20), .55, noise=(3,(.40,.22,.09),(.6,7,7)), bump=.25)
def paint():  return mat('paint', (.72,.025,.02), .28, .15, 1)
def chrome(): return mat('chrome', (.9,.9,.92), .08, 1)
def glass():  return mat('glass', (.03,.05,.07), .03, 0, 1)
def orange(): return mat('orange', (.95,.32,.02), .35, 0, .5)
def blue():   return mat('blue', (.02,.16,.55), .3, 0, .7)
def yellow(): return mat('yellow', (.80,.36,.01), .35, 0, .5)
def brass():  return mat('brass', (.85,.55,.18), .25, 1)
def leather():return mat('leather', (.32,.12,.05), .5, noise=(40,(.25,.09,.035),(1,1,1)), bump=.2)

# ---------------------------------------------------------------- geometry
def fin(o, m, parent=None, bevel=0., smooth=True, seg=2):
    if m: o.data.materials.clear(); o.data.materials.append(m)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
        o.data.set_sharp_from_angle(angle=.7) if hasattr(o.data, 'set_sharp_from_angle') else None
    if parent: o.parent = parent
    return o
def empty(loc=(0,0,0), parent=None):
    o = D.objects.new('e', None); bpy.context.scene.collection.objects.link(o); o.location = loc; o.parent = parent; return o
def box(size, loc, m, parent=None, bevel=.02, rot=(0,0,0)):
    x,y,z = (s/2 for s in size)
    me = D.meshes.new('box')
    v = [(i*x,j*y,k*z) for i in(-1,1) for j in(-1,1) for k in(-1,1)]
    me.from_pydata(v, [], [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    o = D.objects.new('box', me); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    return fin(o, m, parent, bevel)
def cyl(r, h, loc, m, parent=None, axis='Z', bevel=.01, n=40, r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r if r2 is None else r2, depth=h)
    o = bpy.context.object
    if axis == 'Y': o.data.transform(Matrix.Rotation(pi/2, 4, 'X'))
    if axis == 'X': o.data.transform(Matrix.Rotation(pi/2, 4, 'Y'))
    o.location = loc; return fin(o, m, parent, bevel)
def torus(R_, r, loc, m, parent=None, axis='Y', wide=1., n=64, k=16):
    bpy.ops.mesh.primitive_torus_add(major_radius=R_, minor_radius=r, major_segments=n, minor_segments=k)
    o = bpy.context.object; o.data.transform(Matrix.Diagonal((1,1,wide,1)))
    if axis == 'Y': o.data.transform(Matrix.Rotation(pi/2, 4, 'X'))
    if axis == 'X': o.data.transform(Matrix.Rotation(pi/2, 4, 'Y'))
    o.location = loc; return fin(o, m, parent)
def ball(r, loc, m, parent=None, sc=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=32, ring_count=16)
    o = bpy.context.object; o.location = loc; o.scale = sc; return fin(o, m, parent)
def rod(a, b, r, m, parent=None):
    a, b = Vector(a), Vector(b); d = b-a
    o = cyl(r, d.length, (a+b)/2, m, parent, n=20, bevel=0)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y'); return o
def curve(pts, r, m, parent=None):
    c = D.curves.new('c', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 4
    s = c.splines.new('POLY'); s.points.add(len(pts)-1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    s.use_smooth = True
    o = D.objects.new('c', c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); o.parent = parent; return o
def extrude_xz(poly, y, m, parent=None, bevel=.05, top=1., seg=3):
    """பக்கவாட்டு வடிவத்தை அகலமாக இழுத்தல்; top<1 என்றால் மேலே குறுகும்"""
    zs = [p[1] for p in poly]; z0, z1 = min(zs), max(zs); n = len(poly)
    f = lambda z: y*(1+(top-1)*(z-z0)/(z1-z0))
    v = [(x,-f(z),z) for x,z in poly]+[(x,f(z),z) for x,z in poly]
    faces = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, i+n, (i+1)%n+n, (i+1)%n) for i in range(n)]
    me = D.meshes.new('x'); me.from_pydata(v, [], faces); me.validate()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = D.objects.new('x', me); bpy.context.scene.collection.objects.link(o)
    return fin(o, m, parent, bevel, seg=seg)

def wheel(loc=(0,0,0), parent=None, side=1):
    """tyre + 5 கம்பி rim; .rotation_euler.y சுற்றினால் உருளும்"""
    e = empty(loc, parent)
    torus(R-.13, .13, (0,0,0), rubber(), e, wide=1.05)
    cyl(R-.012, .17, (0,0,0), rubber(), e, 'Y', .02, 64)
    for i in range(40):
        a = tau*i/40
        for s in (-1, 1):
            box((.034,.085,.022), ((R-.004)*sin(a), s*.05, (R-.004)*cos(a)), rubber(), e, 0, (0, a, s*.35))
    torus(R-.215, .022, (0,side*.125,0), chrome(), e)
    cyl(R-.21, .1, (0,-side*.02,0), dark(), e, 'Y')
    for i in range(5):
        a = tau*i/5; box((.085,.05,.26), (.15*sin(a), side*.095, .15*cos(a)), steel(), e, .018, (0, a, 0))
    cyl(.085, .1, (0,side*.095,0), steel(), e, 'Y', .015)
    cyl(.04, .03, (0,side*.15,0), orange(), e, 'Y', .008)
    return e
def axle(x=0, parent=None):
    e = empty((x,0,R), parent)
    cyl(.045, 1.78, (0,0,0), steel(), e, 'Y')
    wheel((0,-W1,0), e, -1); wheel((0,W1,0), e, 1); return e

def studio(wall=(.20,.42,.46)):
    f = mat('floor', (.46,.43,.39), .38, noise=(1.3,(.36,.335,.30),(1,1,1)), bump=.04)
    box((60,60,.1), (0,0,-.05), f, bevel=0)
    # மென்மையான வளைந்த பின்னணி
    pts = [(9,0)]+[(9+3*sin(a*pi/16), 3-3*cos(a*pi/16)) for a in range(9)]+[(12,30)]
    me = D.meshes.new('bg'); v = [(x*60-30, y, z) for y,z in pts for x in (0,1)]
    me.from_pydata(v, [], [(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(pts)-1)])
    o = D.objects.new('bg', me); bpy.context.scene.collection.objects.link(o); o.rotation_euler.z = CAMYAW[0]
    fin(o, mat('wall', wall, .8))
    world('studio.exr', .55, 0)
    area((-4,-5,7), 5, 750, (1,.93,.84)); area((6,-1,5), 3, 260, (.75,.87,1)); area((2,6,6), 3, 300, (1,1,1))
CAMYAW = [0]
def world(hdr, strength, rot):
    w = D.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    p = os.path.join(bpy.utils.system_resource('DATAFILES'), 'studiolights', 'world', hdr)
    e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = D.images.load(p)
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value[2] = rot
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = strength
def area(loc, size, power, col):
    l = D.lights.new('a', 'AREA'); l.size = size; l.energy = power; l.color = col
    o = D.objects.new('a', l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
def camera(loc, target, lens=50):
    c = D.cameras.new('cam'); c.lens = lens; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36
    o = D.objects.new('cam', c); bpy.context.scene.collection.objects.link(o); o.location = loc
    d = Vector(target)-Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = o; CAMYAW[0] = math.atan2(d.y, d.x)-pi/2

# ---------------------------------------------------------------- கார் பாகங்கள்
def spring(h=.6, r=.16, th=.026, turns=6, loc=(0,0,0), m=None, parent=None):
    n = turns*20
    o = curve([(r*cos(tau*i/20), r*sin(tau*i/20), h*i/n) for i in range(n+1)], th, m or orange(), parent); o.location = loc; return o
def plank(parent=None, z=.66):
    e = empty((0,0,z), parent)
    for i in range(4): box((3.5,.29,.09), (0,-.45+.3*i,0), wood() if i%2 else wood2(), e, .012)
    for x in (-W0, W0): box((.22,1.2,.08), (x,0,-.085), dark(), e, .01)
    for x in (-W0, W0):
        for y in (-.45,-.15,.15,.45): cyl(.028,.02,(x,y,.05),steel(),e)
    return e
def engine(parent=None, loc=(0,0,0)):
    e = empty(loc, parent)
    al = mat('alu', (.55,.57,.6), .38, .9)
    box((.62,.5,.36), (0,0,.26), al, e, .03); box((.5,.4,.12), (0,0,.06), dark(), e, .03)
    box((.56,.34,.13), (0,0,.5), paint(), e, .035)
    for i in range(4):
        cyl(.03,.09,(-.19+.127*i,0,.6),steel(),e); cyl(.04,.025,(-.19+.127*i,0,.57),brass(),e)
        curve([(-.19+.127*i,-.24,.36),(-.19+.127*i,-.34,.34),(-.19+.127*i,-.38,.26),(-.19+.127*i,-.38,.16)], .03, brass(), e)
    for i in range(6): box((.6,.52,.012), (0,0,.13+.05*i), al, e, 0)
    cyl(.035,.72,(0,-.38,.14),brass(),e,'X')
    p = empty((.36,0,.24), e); cyl(.13,.05,(0,0,0),dark(),p,'X')
    for i in range(3): a=tau*i/3; box((.055,.045,.16),(.01,.06*sin(a),.06*cos(a)),steel(),p,.008,(-a,0,0))
    q = empty((.36,.1,.47), e); cyl(.07,.05,(0,0,0),steel(),q,'X')
    curve([(.37,-.135,.24),(.37,-.09,.12),(.37,.04,.115),(.37,.13,.2),(.37,.17,.45),(.37,.12,.54),(.37,.04,.5),(.37,-.135,.24)], .012, rubber(), e)
    e.name = 'engine'; return e, p
def seats(parent=None):
    e = empty((0,0,0), parent)
    for x, ys in ((-.02,(-.33,.33)),(-.85,(-.33,.33))):
        for y in ys:
            box((.5,.5,.16),(x,y,.86),leather(),e,.06); box((.15,.5,.55),(x-.27,y,1.15),leather(),e,.06,(0,-.18,0))
            box((.1,.24,.14),(x-.34,y,1.47),leather(),e,.04,(0,-.18,0))
    return e
def steering(parent=None):
    """ஸ்டீயரிங் வட்டு; நீள்அச்சில் சுற்றும்"""
    c = empty((.52,-.33,1.12), parent); c.rotation_euler = (0,-.95,0)
    s = empty((0,0,0), c)
    torus(.2,.022,(0,0,0),rubber(),s,'Z')
    for a in (0, tau/3, 2*tau/3): rod((0,0,-.02),(.2*cos(a),.2*sin(a),0),.014,steel(),s)
    cyl(.05,.04,(0,0,0),orange(),s)
    rod((.52,-.33,1.12),(1.02,-.33,.76),.024,steel(),parent)
    return s
def body(parent=None):
    e = empty((0,0,0), parent)
    ra, zc, zb = .54, R, .40
    def arch(cx):
        a0 = math.asin((zb-zc)/ra); return [(cx+ra*cos(a), zc+ra*sin(a)) for a in [a0+(pi-2*a0)*i/14 for i in range(15)]]
    low = [(-1.98,zb)]+arch(-W0)[::-1]+arch(W0)[::-1]+[(1.98,zb),(2.03,.62),(2.0,.92),(1.88,1.09),(1.0,1.16),(-1.75,1.17),(-1.98,1.04),(-2.03,.7)]
    extrude_xz(low, .86, paint(), e, .035, .93)
    cab = [(-1.62,1.09),(1.02,1.09),(.42,1.66),(.25,1.71),(-1.12,1.71),(-1.3,1.66)]
    extrude_xz(cab, .79, paint(), e, .06, .8)
    ang = math.atan2(.79*.2, .62)
    def side(poly):
        zs = [p[1] for p in poly]
        for s in (-1, 1):
            f = lambda z: s*(.79*(1-.2*(z-1.09)/.62)+.012)
            v = [(x,f(z),z) for x,z in poly]+[(x,f(z)-s*.03,z) for x,z in poly]; n=len(poly)
            me = D.meshes.new('w'); me.from_pydata(v,[],[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)])
            o = D.objects.new('w', me); bpy.context.scene.collection.objects.link(o); fin(o, glass(), e, 0, False)
    side([(-.28,1.16),(.78,1.16),(.33,1.6),(-.28,1.6)]); side([(-1.42,1.16),(-.38,1.16),(-.38,1.6),(-1.18,1.6)])
    def pane(p0, p1, y0, y1, off):          # முன், பின் கண்ணாடி
        d = Vector((p1[0]-p0[0],0,p1[1]-p0[1])); n = Vector((d.z,0,-d.x)).normalized()*off
        v = [Vector((p0[0],-y0,p0[1]))+n, Vector((p0[0],y0,p0[1]))+n, Vector((p1[0],y1,p1[1]))+n, Vector((p1[0],-y1,p1[1]))+n]
        me = D.meshes.new('p'); me.from_pydata(v,[],[(0,1,2,3)]); o = D.objects.new('p', me); bpy.context.scene.collection.objects.link(o); fin(o, glass(), e, 0, False)
    pane((.95,1.155),(.49,1.595),.70,.59,.012); pane((-1.585,1.155),(-1.34,1.595),.70,.59,-.012)
    white = mat('lamp', (1,.95,.82), .2, 0, 1, 0, 2.2); red = mat('tail', (.9,.02,.01), .2, 0, 1, 0, 1.2)
    for s in (-1, 1):
        cyl(.15,.1,(1.98,s*.56,.82),chrome(),e,'X',.02); cyl(.12,.03,(2.035,s*.56,.82),white,e,'X',.01)
        box((.05,.12,.2),(-2.0,s*.62,.86),red,e,.02)
        box((.07,.045,.045),(1.99,s*.62,.6),orange(),e,.012)
        for x in (-.33, .86): box((.012,.012,.62),(x,s*.858,.77),dark(),e,0,(s*-.09,0,0))
        box((.17,.03,.035),(-.18,s*.842,.98),chrome(),e,.012)
        ell = box((.12,.2,.13),(.74,s*.93,1.16),paint(),e,.045)
        box((1.2,.03,.035),(0,s*.862,.5),chrome(),e,.01)
    for i in range(5): box((.03,.72,.022),(2.02,0,.72+.05*i),chrome(),e,.006)
    for x in (2.05,-2.05): box((.1,1.66,.11),(x,0,.5),chrome(),e,.045)
    box((.02,.5,.12),(2.1,0,.52),mat('plate',(.95,.95,.92),.4),e,.005)
    return e
def chassis(seat=False, eng=True):
    """சக்கரம்+அச்சு+பலகை; wheels: உருட்டும் empties, front: திருப்பும் empties"""
    root = empty(); pl = plank(root); st = steering(root) if eng is not None else None
    rear = axle(-W0, root); fr = []; fw = []
    cyl(.04,1.5,(W0,0,R),steel(),root,'Y')
    for s in (-1, 1):
        k = empty((W0,s*W1,R), root); fr.append(k); fw.append(wheel((0,0,0), k, s))
        box((.3,.04,.04),(-.16,-s*.2,0),steel(),k,.01)
    tie = cyl(.024,1.1,(W0-.3,0,R),orange(),root,'Y')
    E, P = engine(root, (W0-.08,.0,.68)) if eng else (None, None)
    if E and seat: E.scale = (.62,.8,.55)
    S = seats(root) if seat else None
    return dict(root=root, plank=pl, st=st, rear=rear, fr=fr, fw=fw, tie=tie, eng=E, pul=P, seats=S)
def roll(c, x):
    a = x/R; c['rear'].rotation_euler.y = a
    for w in c['fw']: w.rotation_euler.y = a

def bicycle():
    root = empty(); F = blue(); r = .62; xr, xf = -.95, .95
    def bw(x, parent, z=r):
        e = empty((x,0,z), parent); torus(r-.035,.035,(0,0,0),rubber(),e); torus(r-.085,.02,(0,0,0),chrome(),e,k=8)
        for i in range(20):
            a=tau*i/20; rod((0,.03*(-1)**i,0),((r-.09)*sin(a),0,(r-.09)*cos(a)),.0045,steel(),e)
        cyl(.045,.12,(0,0,0),steel(),e,'Y'); return e
    rear = bw(xr, root)
    bb, seat, hd, hd2 = (-.1,0,.55), (-.38,0,1.32), (.62,0,1.38), (.67,0,1.2)
    for a,b in ((bb,seat),(seat,hd),(bb,hd2)): rod(a,b,.034,F,root)
    for s in (-1,1): rod(bb,(xr,s*.07,r),.018,F,root); rod((seat[0]+.03,0,1.24),(xr,s*.07,r),.016,F,root)
    rod(seat,(-.42,0,1.45),.024,steel(),root)
    box((.42,.2,.08),(-.42,0,1.49),leather(),root,.035); box((.2,.1,.07),(-.2,0,1.49),leather(),root,.03)
    # திரும்பும் முன் பகுதி: அச்சு சற்று சாய்வு
    ax = Vector((-.33,0,.86)).normalized(); st = empty(hd2, root); st.rotation_mode='QUATERNION'
    P = lambda p: tuple(Vector(p)-Vector(hd2))
    rod(P((.57,0,1.5)),P(hd2),.036,F,st)
    for s in (-1,1): rod(P((.7,s*.06,1.12)),P((xf,s*.06,r)),.02,F,st); rod(P((.7,s*.06,1.12)),P((.69,0,1.18)),.024,F,st)
    front = bw(0, st); front.location = P((xf,0,r))
    curve([P(p) for p in ((.38,-.33,1.52),(.52,-.3,1.56),(.6,-.12,1.54),(.57,0,1.52),(.6,.12,1.54),(.52,.3,1.56),(.38,.33,1.52))],.017,chrome(),st)
    for s in (-1,1): rod(P((.4,s*.325,1.525)),P((.24,s*.37,1.49)),.027,rubber(),st)
    crank = empty(bb, root); torus(.13,.014,(0,-.07,0),steel(),crank); 
    for i in range(6): a=tau*i/6; box((.022,.015,.13),(.065*sin(a),-.07,.065*cos(a)),steel(),crank,0,(0,a,0))
    for s in (-1,1):
        box((.03,.02,.24),(0,s*.1,-s*.12),steel(),crank,.006)
    ped = [empty((0,s*.17,-s*.24), crank) for s in (-1,1)]
    for p in ped: box((.13,.12,.035),(0,0,0),orange(),p,.01)
    for z in (.125,-.125): rod((bb[0],-.07,bb[2]+z),(xr,-.07,r+z*.45),.009,dark(),root)
    cyl(.058,.02,(xr,-.07,r),dark(),root,'Y')
    return dict(root=root,rear=rear,front=front,st=st,ax=ax,crank=crank,ped=ped)
def bike_set(b, pedal=0, steer=0):
    from mathutils import Quaternion
    b['crank'].rotation_euler.y = pedal
    for p in b['ped']: p.rotation_euler.y = -pedal
    b['rear'].rotation_euler.y = pedal*2; b['front'].rotation_euler.y = pedal*2
    b['st'].rotation_quaternion = Quaternion(b['ax'], steer)

def gear(n, r, th, m, loc, parent=None):
    e = empty(loc, parent); poly = []; h = .62*2*r/n
    for i in range(n):
        for da, rr in ((-.27,r-h),(-.13,r+h*.85),(.13,r+h*.85),(.27,r-h)): a=tau*(i+da)/n; poly.append((rr*sin(a),rr*cos(a)))
    o = extrude_xz(poly, th/2, m, e, .012, 1., 2)
    cyl(r*.68,th*1.12,(0,0,0),dark(),e,'Y'); cyl(r*.28,th*1.5,(0,0,0),steel(),e,'Y')
    for i in range(5): a=tau*i/5; box((r*.13,th*1.35,r*.5),(r*.45*sin(a),0,r*.45*cos(a)),m,e,.01,(0,a,0))
    ball(r*.085,(0,-th*.55,r*.79),mat('dot',(1,1,1),.3,emit=.6),e,(1,.4,1)); return e

def road():
    """1 வினாடிக்கு 4 மீ. மீண்டும் மீண்டும் வரும் சாலை"""
    grass = mat('grass',(.10,.20,.035),.9,noise=(6,(.05,.12,.02),(1,1,1)),bump=.5)
    box((160,160,.1),(0,0,-.09),grass,bevel=0)
    box((160,5.6,.1),(0,.9,-.05),mat('asph',(.055,.055,.06),.8),bevel=0)
    mv = empty(); w = mat('mark',(.85,.85,.8),.6)
    for i in range(-14,15): box((1.7,.13,.012),(i*4,2.0,.004),w,mv,0)
    for y in (-1.65,3.45): box((160,.1,.012),(0,y,.004),w,None,0)
    rnd = random.Random(4); leaf = [mat('leaf%d'%i,c,.8,noise=(9,(c[0]*.5,c[1]*.5,c[2]*.5),(1,1,1)),bump=.6) for i,c in enumerate(((.07,.20,.03),(.12,.26,.04)))]
    trunk = mat('trunk',(.16,.09,.05),.9); parts = [cyl(.13,2.2,(0,0,1.1),trunk,None,r2=.09)]
    for i in range(16):
        a=rnd.random()*tau; q=rnd.random()*.75
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=rnd.uniform(.4,.65)); o=bpy.context.object
        o.data.transform(Matrix.Translation((q*cos(a),q*sin(a),2.3+rnd.random()*1.35)))
        for v in o.data.vertices: v.co += v.normal*rnd.uniform(-.045,.045)
        o.data.materials.append(leaf[i%2]); parts.append(o)
        for f in o.data.polygons: f.use_smooth = True
    for i in range(-9,14):
        for y in (6.2,-5.5):
            if y < 0: continue
            for p in parts:
                c = D.objects.new('t',p.data); bpy.context.scene.collection.objects.link(c); c.parent=mv; c.location=(p.location.x+i*4,y,p.location.z); c.rotation_euler.z=0
        post = cyl(.05,.8,(i*4+2,4.1,.4),w,mv); box((.11,.11,.16),(i*4+2,4.1,.68),paint(),mv,.01)
    for p in parts: bpy.context.scene.collection.objects.unlink(p)
    world('forest.exr',.75,1.2)
    # ஒளி HDR-இலிருந்து; camera-வுக்கு மட்டும் தெளிவான வானம்
    nt=bpy.context.scene.world.node_tree; N=nt.nodes.new; L=nt.links.new
    g=N('ShaderNodeTexCoord'); x=N('ShaderNodeSeparateXYZ'); c=N('ShaderNodeValToRGB'); b=N('ShaderNodeBackground'); mx=N('ShaderNodeMixShader'); lp=N('ShaderNodeLightPath')
    c.color_ramp.elements[0].color=(.80,.90,1,1); c.color_ramp.elements[1].color=(.10,.32,.78,1); c.color_ramp.elements[1].position=.38
    L(g.outputs['Generated'],x.inputs[0]); L(x.outputs[2],c.inputs[0]); L(c.outputs[0],b.inputs[0])
    out=[n for n in nt.nodes if n.type=='OUTPUT_WORLD'][0]
    L(lp.outputs['Is Camera Ray'],mx.inputs[0]); L(nt.nodes['Background'].outputs[0],mx.inputs[1]); L(b.outputs[0],mx.inputs[2]); L(mx.outputs[0],out.inputs[0])
    l = D.lights.new('sun','SUN'); l.energy=4.2; l.angle=.02; l.color=(1,.92,.8); o=D.objects.new('sun',l); bpy.context.scene.collection.objects.link(o); o.rotation_euler=(.75,-.35,.4)
    return mv

# ---------------------------------------------------------------- காட்சிகள்
# ஒவ்வொன்றும்: build(b, T) -> update(t) -> {label anchor: உலக இடம்};  b = வாக்கியம் தொடங்கும் நேரங்கள்
def drive(cam):
    def build(b, T):
        camera(*cam); mv = road(); c = chassis(True, False); bd = body(c['root'])
        def up(t):
            k = (round(t*FPS)%24)/24; mv.location.x = -4*k; roll(c, k*6*tau/5*R)
            bd.location.z = .012*sin(tau*k); return {'car':(0,-.8,1.7)}
        return up
    return build
def s_box(b, T):
    camera((3.6,-6.2,2.3),(0,0,.75),48); studio((.42,.30,.22)); e = empty()
    for z in range(4): box((1.36,1.36,.31),(0,0,.17+.335*z),wood2() if z%2 else wood(),e,.012)
    for x in (-.64,.64):
        for y in (-.64,.64): box((.16,.16,1.36),(x*1.02,y*1.02,.69),wood(),e,.012)
    for y in (-.71,.71): box((.14,.05,1.65),(0,y,.69),wood2(),e,.01,(0,.75,0))
    def up(t):
        x = -.7
        for i in range(3): x += .32*ease(t,b[0]+.5+i*1.1,b[0]+.95+i*1.1)
        e.location.x = x; return {'push':(x-.75,-.7,.8),'fric':(x+.1,-.72,.02)}
    return up
def s_cyl(b, T):
    camera((3.6,-4.9,2.1),(-.1,0,.5),46); studio((.25,.36,.45)); e = empty((0,0,.42))
    p = mat('lpg',(.75,.05,.03),.35,.2,.5)
    cyl(.42,.75,(0,0,0),p,e,'Y',.02,64); 
    for s in (-1,1): ball(.42,(0,s*.375,0),p,e,(1,.5,1))
    torus(.423,.012,(0,0,0),p,e); torus(.27,.022,(0,-.72,0),p,e); torus(.3,.022,(0,.66,0),p,e)
    for i in range(4): a=tau*i/4+.4; box((.06,.2,.03),(.26*sin(a),-.62,.26*cos(a)),p,e,.005,(0,a,0))
    cyl(.05,.16,(0,-.64,0),brass(),e,'Y'); box((.1,.05,.3),(0,-.24,.41),mat('plate',(.95,.95,.92),.4),e,.01,(0,pi/2,0)); 
    def up(t):
        x = -1.25+1.75*ease(t,.3,4.6); e.location.x=x; e.rotation_euler.y=x/.42; return {'round':(x,-.55,.85)}
    return up
def s_wheel(b, T):
    camera((2.7,-4.4,1.8),(.0,0,.45),46); studio((.20,.42,.46)); g = empty(); w = wheel((0,0,0), g, -1)
    t1 = b[2]+.9 if len(b)>2 else 4
    def up(t):
        x = -1.5+1.7*(1-(1-clamp(t/(t1+1)))**1.7); f = clamp((t-t1)/1.15)
        ph = -(pi/2-.0)*f**2.4
        if t > t1+1.15: q=clamp((t-t1-1.15)/.3); ph += .09*4*q*(1-q)
        g.location = (x, 0, 0); g.rotation_euler = (ph+.03*sin(t*5)*clamp(t-1)*(1-f), 0, .35*f)
        w.location = (0, 0, R); w.rotation_euler.y = (x+1.5)/R
        g.location.z = .13*sin(-ph) if ph<0 else 0
        return {'tyre':tuple(g.matrix_world@Vector((0,-.1,R*1.75)))}
    return up
def s_axle(b, T):
    camera((4.6,-4.6,2.3),(0,0,.45),46); studio((.20,.42,.46)); g = empty((0,0,R))
    wheel((0,-W1,0),g,-1); wheel((0,W1,0),g,1); a = cyl(.05,1.9,(0,0,0),orange(),g,'Y')
    r0 = b[2]
    def up(t):
        a.location.y = -3.6*(1-ease(t,.5,2.4)); x = -.9*0+.9*ease(t,r0,r0+2)
        g.location.x = x-.3; g.rotation_euler.y = x/R; return {'axle':(x-.3,-.25,R+.05)}
    return up
def s_pin(b, T):
    camera((1.6,-3.6,2.5),(0,0,.2),50); studio((.42,.30,.22))
    cyl(1.0,.12,(0,0,.06),wood(),None,'Z',.03,72); d = mat('dough',(.86,.68,.42),.75,noise=(7,(.72,.50,.26),(1,1,1)),bump=.3)
    c = cyl(.66,.03,(0,0,.135),d,None,'Z',.012,64); e = empty((0,0,.27))
    w = mat('pinw',(.66,.40,.18),.4,noise=(3,(.36,.18,.07),(6,.7,6)),bump=.1); cyl(.115,1.25,(0,0,0),w,e,'Y',.03)
    for s in (-1,1): cyl(.05,.36,(0,s*.8,0),w,e,'Y',.02)
    def up(t):
        k=(round(t*FPS)%60)/60; x=.42*sin(tau*k); e.location.x=x; e.rotation_euler.y=x/.115
        c.scale=(1+.03*sin(tau*k)**2,1,1); return {'pin':(x,-.3,.38)}
    return up
def s_ramp(b, T):
    camera((7.0,-4.6,3.1),(-.75,0,.75),40); studio((.25,.36,.45)); L=3.2; th=.36
    r = box((L,2.1,.1),(0,0,0),wood(),None,.015); hx=-.6; r.rotation_euler.y=th
    top=Vector((hx-L*cos(th),0,L*sin(th))); r.location=((top.x+hx)/2-.05*sin(th),0,(top.z)/2-.05*cos(th)+.02)
    for y in (-.8,.8): box((.14,.14,top.z-.1),(top.x+.15,y,(top.z-.1)/2-.03),wood2(),None,.01)
    a = axle(0); s1=L-.35; t0=b[1]-1.4 if len(b)>1 else 1
    def up(t):
        u=max(0,t-t0); acc=1.55; te=math.sqrt(2*s1/acc); 
        if u<te: s=.5*acc*u*u; p=top+Vector((cos(th),0,-sin(th)))*(.35+s)+Vector((sin(th),0,cos(th)))*R
        else:
            v=acc*te*.93; q=min(u-te,1.7); run=v*q-v*q*q/3.4; s=s1+run*.62; p=Vector((hx+R*sin(th)*0+run*.62+.0,0,R))
        a.location=p; a.rotation_euler.y=s/R; return {'go':(p.x,-W1,p.z+.55)}
    return up
def s_plank(b, T):
    camera((6.4,-6.4,3.7),(0,0,.75),42); studio((.20,.42,.46)); root=empty(); A=[axle(x,root) for x in (-W0,W0)]; p=plank(root)
    crates=[]; rnd=random.Random(2)
    veg=[mat('tom',(.8,.06,.03),.25,0,.6),mat('oni',(.55,.15,.25),.35,0,.3),mat('lime',(.25,.5,.05),.35,0,.3)]
    for j,x in enumerate((-1.05,0,1.05)):
        e=empty((x,0,.71),root); crates.append(e)
        for s in (-1,1): box((.86,.04,.28),(0,s*.48,.16),wood2(),e,.008); box((.04,.96,.28),(s*.42,0,.16),wood2(),e,.008)
        box((.84,.94,.04),(0,0,.03),wood2(),e,0)
        for i in range(5):
            for k in range(6): ball(.085,(-.32+.16*i+rnd.uniform(-.02,.02),-.4+.16*k,.25+rnd.uniform(0,.06)),veg[j],e)
    tb=b[2]
    def up(t):
        p.location.z=.66+2.6*drop(t,.9,.9)
        for j,e in enumerate(crates): h=drop(t,tb+.25*j,.7); e.location.z=.71+(3.4*h if h<1 else 30)
        x=.7*ease(t,tb+1.5,tb+3.6); root.location.x=x-.4
        for a in A: a.rotation_euler.y=x/R
        return {'ch':(x-.4+.9,-.62,p.location.z),'load':(x-.4,-.2,1.05)}
    return up
def s_steer(b, T):
    camera((6.6,-4.3,4.0),(.1,0,.6),44); studio((.25,.36,.45)); c=chassis(False,False)
    def up(t):
        k=(round(max(0,t-b[1])*FPS)%72)/72; a=.5*sin(tau*k); c['st'].rotation_euler.z=a*3.2
        for f in c['fr']: f.rotation_euler.z=a
        c['tie'].location.y=-.3*sin(a); c['tie'].location.x=W0-.3*cos(a)
        return {'st':(.52,-.45,1.27),'fw':(W0+.2,-W1-.15,.8),'tie':(W0-.3,-.1,R)}
    return up
def s_bikesteer(b, T):
    camera((4.2,-3.7,2.2),(.2,0,.9),44); studio((.42,.30,.22)); k_=bicycle()
    def up(t):
        k=(round(t*FPS)%60)/60; bike_set(k_,0,.45*sin(tau*k)); return {'hb':(.45,-.3,1.56)}
    return up
def s_engine(b, T):
    camera((6.0,-4.6,3.2),(.3,0,.75),48); studio((.20,.42,.46)); c=chassis(False,True)
    def up(t):
        c['eng'].location.z=.7+2.7*drop(t,b[1]+.2,.9); return {'eng':(W0-.05,-.25,c['eng'].location.z+.5)}
    return up
def s_pedal(b, T):
    camera((2.6,-5.9,1.8),(0,0,.82),42); studio((.42,.30,.22)); k_=bicycle()
    def up(t):
        k=(round(t*FPS)%40)/40; bike_set(k_,tau*k); return {'ped':(-.1,-.15,.56),'rw':(-.95,-.05,1.0)}
    return up
def s_fuel(b, T):
    camera((2.6,-2.9,1.6),(0,-.05,.33),50); studio((.25,.36,.45)); box((1.5,1.0,.1),(0,0,.05),wood(),None,.02); e,p=engine(None,(.2,.05,.1))
    j=empty((-.55,-.12,.1)); y=mat('can',(.85,.5,.02),.4,0,.4); box((.3,.42,.5),(0,0,.26),y,j,.05); box((.05,.3,.045),(0,0,.59),y,j,.015)
    for s in (-1,1): box((.05,.05,.1),(0,s*.13,.54),y,j,.01)
    cyl(.045,.08,(0,-.17,.53),dark(),j); curve([(-.55,-.29,.65),(-.5,-.34,.78),(-.3,-.36,.8),(-.12,-.3,.7),(-.02,-.2,.52)],.022,rubber())
    def up(t):
        k=(round(t*FPS)%12)/12; p.rotation_euler.x=tau/3*k; e.location.z=.1+.004*sin(2*tau*k); return {'fuel':(-.55,-.33,.4),'eng':(.3,-.2,.62)}
    return up
def s_gear(b, T):
    camera((1.2,-5.9,1.9),(.0,0,1.1),46); studio((.25,.36,.45)); n1,n2=12,24; r1,r2=.4,.8
    box((2.7,.14,2.3),(0,.32,1.2),wood(),None,.03); box((2.8,.9,.12),(0,.2,.06),wood2(),None,.02)
    g1=gear(n1,r1,.2,orange(),(-.74,0,1.5)); d=r1+r2+.015; an=.42; g2=gear(n2,r2,.2,blue(),(-.74+d*cos(an),0,1.5-d*sin(an)))
    for g in (g1,g2): cyl(.06,.5,(g.location.x,.15,g.location.z),steel(),None,'Y')
    # பற்கள் சரியாகப் பொருந்தும் கோணம்
    phi=pi/2+an; ph2=((phi+pi)-(pi/n2)-0)%(tau/n2); ph1=phi%(tau/n1)
    def up(t):
        k=(round(t*FPS)%72)/72; g1.rotation_euler.y=ph1+2*tau*k; g2.rotation_euler.y=ph2-tau*k
        return {'small':(-.74,-.12,1.88),'big':(g2.location.x+.1,-.12,g2.location.z-.55)}
    return up
def s_brake(b, T):
    camera((2.7,-3.6,1.9),(0,0,.98),50); studio((.20,.42,.46)); h=empty((0,0,.95)); 
    ds=mat('disc',(.62,.62,.64),.28,1); cyl(.7,.07,(0,0,0),ds,h,'Y',.008,96); cyl(.36,.16,(0,-.04,0),dark(),h,'Y',.02,64)
    for i in range(5): a=tau*i/5; cyl(.035,.08,(.22*sin(a),-.13,.22*cos(a)),steel(),h,'Y',.008,6)
    cyl(.09,.12,(0,-.14,0),steel(),h,'Y')
    for i in range(20):
        a=tau*i/20
        for q in (.44,.53,.62): cyl(.017,.074,(q*sin(a+q),0,q*cos(a+q)),mat('hole',(.01,.01,.01),.9),h,'Y',0,12)
    cyl(.06,1.0,(0,.5,0),steel(),None,'Y'); box((.24,.3,.95),(0,.75,.48),dark(),None,.03); box((.9,1.2,.08),(0,.4,.04),dark(),None,.02)
    pads=[]
    for s in (-1,1):
        e=empty((.5,0,1.25)); e.rotation_euler.y=.73; pads.append(e)
        box((.44,.075,.27),(0,s*.0375,0),mat('pad',(.05,.045,.04),.95),e,.01); box((.46,.03,.29),(0,s*.09,0),orange(),e,.01); cyl(.07,.16,(0,s*.18,0),steel(),e,'Y')
    t0=b[1]+1.2; w0=2*tau/5*2.4
    def up(t):
        q=ease(t,t0,t0+.8)
        for s,e in zip((-1,1),pads): e.location.y=s*(.036+.13*(1-q))
        # t0+.6 வரை சமவேகம் (loop), பிறகு மெதுவாக நிற்கும்
        tb=t0+.6; per=tau/5; dur=1.7
        ang=w0*t if t<tb else w0*tb+w0*(min(t-tb,dur)-min(t-tb,dur)**2/(2*dur))
        f=round(min(t,tb)*FPS)
        if t<tb: ang=per*((f%5)/5)*1. if False else w0*t
        h.rotation_euler.y=ang%(tau/20*4); return {'disc':(-.42,-.05,1.3),'pad':tuple(pads[0].matrix_world@Vector((0,-.1,.12)))}
    return up
def s_spring(b, T):
    camera((3.0,-4.6,1.9),(0,0,.95),46); studio((.25,.36,.45)); g=empty((0,0,R)); w=wheel((0,0,0),g,-1)
    box((.12,.1,.5),(0,.3,.18),dark(),g,.02); cyl(.05,.5,(0,.2,0),steel(),g,'Y'); box((.5,.5,.06),(0,.3,.43),dark(),g,.02)
    sp=spring(.75,.19,.034,6); sp.location=(0,.3,0); cyl(.07,.85,(0,.3,1.45),chrome(),None)
    top=empty((0,0,0)); box((1.7,1.1,.12),(0,.25,1.78),wood(),top,.02); box((.8,.6,.32),(0,.25,2.0),paint(),top,.05)
    bm=empty(); bw=1.1
    for i in range(3): 
        pts=[(-bw/2+bw*j/16+i*3.6-3.6,-.001+.2*(.5-.5*cos(tau*j/16))) for j in range(17)]; extrude_xz(pts,.9,yellow(),bm,0)
    def up(t):
        k=(round(t*FPS)%48)/48; x=1.8-3.6*k; bm.location.x=x; hh=0
        for i in range(-1,3):
            u=-(x+i*3.6-3.6)
            for q in [j*.02-.4 for j in range(41)]:
                v=u+q
                if abs(v)<bw/2: hh=max(hh,.2*(.5+.5*cos(tau*v/bw))-(R-math.sqrt(R*R-q*q)))
        g.location.z=R+hh; w.rotation_euler.y=k*6*tau/5; y=.02*sin(tau*(k-.1)); top.location.z=y; z0=g.location.z+.46; sp.location.z=z0; sp.scale.z=(1.72+y-z0)/.75
        return {'spr':(.0,.1,1.32),'bump':(max(-1.2,min(1.2,x if abs(x)<1.3 else 1.2)),-.8,.1)}
    return up
def s_mattress(b, T):
    camera((3.1,-5.6,2.7),(0,0,.75),46); studio((.42,.30,.22)); box((2.5,1.7,.12),(0,0,.1),wood(),None,.03); S=[]
    for i in range(5):
        for j in range(3): S.append((spring(.5,.15,.018,5,(-.92+.46*i,-.52+.52*j,.17),steel()),-.92+.46*i,-.52+.52*j))
    n=36; me=D.meshes.new('m'); V=[]; F=[]
    for l in (0,1):
        for i in range(n+1):
            for j in range(n+1): V.append((-1.2+2.4*i/n,-.8+1.6*j/n,.67+.17*l))
    N=(n+1)**2; ix=lambda i,j,l:l*N+i*(n+1)+j
    for i in range(n):
        for j in range(n): F+=[(ix(i,j,1),ix(i+1,j,1),ix(i+1,j+1,1),ix(i,j+1,1)),(ix(i,j,0),ix(i,j+1,0),ix(i+1,j+1,0),ix(i+1,j,0))]
    for i in range(n): F+=[(ix(i,0,0),ix(i+1,0,0),ix(i+1,0,1),ix(i,0,1)),(ix(i,n,1),ix(i+1,n,1),ix(i+1,n,0),ix(i,n,0)),(ix(0,i,1),ix(0,i+1,1),ix(0,i+1,0),ix(0,i,0)),(ix(n,i,0),ix(n,i+1,0),ix(n,i+1,1),ix(n,i,1))]
    me.from_pydata(V,[],F); o=D.objects.new('m',me); bpy.context.scene.collection.objects.link(o); fin(o,mat('cloth',(.75,.78,.85),.9),None,.03); bl=ball(.33,(0,0,2),paint())
    def up(t):
        k=(round(t*FPS)%30)/30
        if k<.35: d=.24*sin(pi*k/.35); z=.84-d+.33
        else: u=(k-.35)/.65; d=0; z=.84+.33+.75*4*u*(1-u)
        f=lambda x,y:d*math.exp(-(x*x+y*y)/.22)
        for v,q in zip(me.vertices,V): v.co.z=q[2]-f(q[0],q[1])*(1 if q[2]>.7 else .95)
        me.update(); bl.location.z=z
        for s,x,y in S: s.scale.z=1-f(x,y)/.5
        return {'spr':(.46,-.6,.42),'_k':(k,0,0)}
    return up
def s_body(b, T):
    camera((7.0,-6.2,3.4),(0,0,.95),44); studio((.20,.42,.46)); c=chassis(True,True); bd=body(c['root'])
    t1=b[1]-1.6 if len(b)>1 else 2.4
    def up(t):
        c['seats'].location.z=3.2*drop(t,.3,.9); q=ease(t,t1,t1+1.9); bd.location.z=3.6*(1-q)
        return {'seat':(0,-.35,1.3),'body':(.3,-.86,.9)}
    return up
def s_final(b, T):
    camera((6.6,-6.2,4.1),(0,0,1.25),42); studio((.25,.36,.45)); c=chassis(True,True); bd=body(c['root'])
    t1=b[2]-1.1
    def up(t):
        q=1-ease(t,t1,t1+1.0); bd.location.z=1.75*q; c['eng'].location.z=.68
        return {'wh':(W0+.1,-W1-.14,.55),'ax':(-W0,-.45,.5),'ch':(-.35,-.6,.66),'st':(.52,-.4,1.25),'en':(W0,-.2,c['eng'].location.z+.5),'br':(W0+.1,-W1-.1,.35)}
    return up
# (பெயர், வசனப் பகுதி, தொடக்க வாக்கியம், build)
SHOTS=[('hero','hero',0,drive(((7.2,-6.4,2.3),(.05,.1,.95),44))),
 ('box','box',0,s_box),('cylinder','cylinder',0,s_cyl),('wheel','wheel',0,s_wheel),('axle','axle',0,s_axle),('pin','pin',0,s_pin),('ramp','ramp',0,s_ramp),
 ('plank','plank',0,s_plank),('steer','steer',0,s_steer),('bikesteer','steer',3,s_bikesteer),('engine','engine',0,s_engine),('pedal','engine',2,s_pedal),('fuel','engine',3,s_fuel),
 ('gear','gear',0,s_gear),('brake','brake',0,s_brake),('spring','spring',0,s_spring),('mattress','spring',2,s_mattress),('suspension','spring',3,s_spring),('body','body',0,s_body),
 ('final','final',0,s_final),('drive','final',2,drive(((7.9,-4.4,1.5),(.1,.1,1.0),44)))]

def spans(tm):
    out=[]
    for i,(n,s,k,f) in enumerate(SHOTS):
        nx=SHOTS[i+1] if i+1<len(SHOTS) and SHOTS[i+1][1]==s else None
        a=0 if k==0 else tm[s]['marks'][k]-.08; e=tm[s]['marks'][nx[2]]-.08 if nx else tm[s]['dur']+.35+(2.2 if n=='drive' else 0)
        out.append((n,f,[m-a for m in tm[s]['marks'][k:]],round((e-a)*FPS)))
    return out
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); M.clear(); s=bpy.context.scene; s.render.engine='CYCLES'
    s.render.resolution_x,s.render.resolution_y=RES; c=s.cycles; c.samples=SPP; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'
    c.denoising_quality='FAST'; c.max_bounces=3; c.diffuse_bounces=1; c.glossy_bounces=2; c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=4
    s.render.use_persistent_data=True; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - High Contrast'; s.view_settings.exposure=.12
    s.render.image_settings.file_format='PNG'; s.render.image_settings.compression=30
    if THREADS: s.render.threads_mode='FIXED'; s.render.threads=THREADS
RES=(720,1280); SPP=6; THREADS=0
def region(up,todo):
    """அசையும் பொருட்கள் (நிழலுடன்) திரையில் இருக்கும் பகுதி; முழுத் திரை என்றால் None"""
    s=bpy.context.scene; obs=[o for o in s.objects if o.type in('MESH','CURVE')]; seen={}; mv=set(); pts={}
    for h,i in todo:
        state(up,i/FPS)
        for o in obs:
            k=tuple(round(v,4) for r_ in o.matrix_world for v in r_)
            if seen.setdefault(o.name,k)!=k: mv.add(o.name)
            pts.setdefault(o.name,{})[k]=[o.matrix_world@Vector(c) for c in o.bound_box]
    X=[];Y=[]
    for n in mv:
        for c in pts[n].values():
            for v in c:
                for w in (v, Vector((v.x+.25,v.y+.25,0)), Vector((v.x-.2,v.y-.2,0))):   # நிழல் விளிம்பு
                    q=world_to_camera_view(s,s.camera,w); X.append(q.x); Y.append(q.y)
    if not X: return None
    b=[max(0,min(X)-.05),min(1,max(X)+.05),max(0,min(Y)-.03),min(1,max(Y)+.03)]
    return None if (b[1]-b[0])*(b[3]-b[2])>.85 else b
def state(up,t):
    a=up(t); bpy.context.view_layer.update(); a=up(t); s=bpy.context.scene
    h=hashlib.md5()
    for o in s.objects: h.update(str([round(v,4)+0. for r in o.matrix_world for v in r]).encode())
    k=a.pop('_k',None); h.update(str(k).encode()); an={}
    for n,p in a.items(): q=world_to_camera_view(s,s.camera,Vector(p)); an[n]=[round(q.x,4),round(1-q.y,4)]
    return h.hexdigest()[:16],an
if __name__=='__main__':
    out,tmf,mode=sys.argv[1:4]; tm=json.load(open(tmf)); os.makedirs(out,exist_ok=True)
    if mode=='still':
        RES=(360,640); SPP=10; THREADS=1
        for a in sys.argv[4:]:
            n,t=a.split('@'); sp=[x for x in spans(tm) if x[0]==n][0]; reset(); up=sp[1](sp[2],sp[3]/FPS); t=float(t)*sp[3]/FPS; _,an=state(up,t)
            bpy.context.scene.render.filepath=f'{out}/{n}_{a.split("@")[1]}.png'; bpy.ops.render.render(write_still=True)
    if mode=='plan':
        tot=0
        for n,f,b,N in spans(tm):
            if len(sys.argv)>4 and n not in sys.argv[4:]: continue
            reset(); up=f(b,N/FPS); fr=[state(up,i/FPS) for i in range(N)]; json.dump(fr,open(f'{out}/{n}.json','w')); u=len({x for x,_ in fr}); tot+=u; print(n,N,u,flush=True)
        print('unique',tot)
    if mode=='render':
        k,n=int(sys.argv[4]),int(sys.argv[5]); THREADS=max(1,4//n); jobs=spans(tm)
        for off in range(len(jobs)):
            nm,f,b,N=jobs[(off+k*len(jobs)//n)%len(jobs)]
            fr=json.load(open(f'{out}/{nm}.json')); os.makedirs(f'{out}/{nm}',exist_ok=True); first={}
            for i,(h,_) in enumerate(fr): first.setdefault(h,i)
            todo=[(h,i) for h,i in first.items() if not os.path.exists(f'{out}/{nm}/{h}.png')]
            if not todo: continue
            reset(); up=f(b,N/FPS); rd=bpy.context.scene.render
            bd=None if nm in('hero','drive','mattress') else region(up,list((h,i) for h,i in first.items())); base=next(iter(first))
            json.dump(dict(base=base,border=bd),open(f'{out}/{nm}.region.json','w'))
            for h,i in todo:
                p=f'{out}/{nm}/{h}.png'; lock=p+'.lock'
                try: os.close(os.open(lock,os.O_CREAT|os.O_EXCL))
                except FileExistsError: continue
                if os.path.exists(p): continue
                state(up,i/FPS); rd.use_border=rd.use_crop_to_border=bool(bd) and h!=base
                if bd: rd.border_min_x,rd.border_max_x,rd.border_min_y,rd.border_max_y=bd
                bpy.context.scene.render.filepath=p[:-4]+f'.w{k}.png'; bpy.ops.render.render(write_still=True); os.replace(p[:-4]+f'.w{k}.png',p)
            print('done',nm,flush=True)
