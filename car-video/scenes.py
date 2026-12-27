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
        n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 1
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
    w = D.worlds.new('w'); bpy.context.scene.world = w; w.light_settings.distance = 6; w.use_nodes = True; nt = w.node_tree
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
    if bpy.context.scene.render.resolution_x == PIP: lens *= 1.45
    c = D.cameras.new('cam'); c.lens = lens; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36
    o = D.objects.new('cam', c); bpy.context.scene.collection.objects.link(o); o.location = loc
    d = Vector(target)-Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = o; CAMYAW[0] = math.atan2(d.y, d.x)-pi/2

# ---------------------------------------------------------------- கார் பாகங்கள்
def spring(h=.6, r=.16, th=.026, turns=6, loc=(0,0,0), m=None, parent=None):
    n = turns*20
    o = curve([(r*cos(tau*i/20), r*sin(tau*i/20), h*i/n) for i in range(n+1)], th, m or orange(), parent); o.location = loc; return o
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

# ---------------------------------------------------------------- உண்மையான கார் (Khronos CarConcept, CC-BY 4.0)
GLB=os.environ.get('CAR_GLB','assets/CarConcept.glb'); RR=.384; XF,XR,YW=1.485,-1.314,.978
def bsteel(): return mat('bsteel',(.045,.05,.058),.36,.75,.25)
def alloy(): return mat('alloy',(.50,.52,.55),.27,1)
def carpaint(): return mat('carpaint',(.50,.006,.010),.26,.35,1)
def load():
    """எல்லா பாகங்களையும் உலக இடத்துடன் தருகிறது (முன்பக்கம் -Y)"""
    old=set(D.objects); bpy.ops.import_scene.gltf(filepath=GLB); new=[o for o in D.objects if o not in old]; bpy.context.view_layer.update()
    for w in [o for o in new if o.name.startswith('Wheel') and o.type=='EMPTY']:
        w.rotation_mode='XYZ'; w.rotation_euler=(0,0,0)
    bpy.context.view_layer.update(); mw={o.name:o.matrix_world.copy() for o in new}
    rub=rubber(); pl=mat('plate',(.95,.95,.92),.4); sw={'Tireside':rub,'License':pl,'Paint 1 Carmine':carpaint(),'Rim1':alloy(),'Rim2':dark()}   # logo இல்லாத சொந்த materials
    for o in new:
        for sl in o.material_slots:
            if sl.material and sl.material.name in sw: sl.material=sw[sl.material.name]
    for o in new: o.parent=None; o.matrix_world=mw[o.name]
    P={o.name:o for o in new}
    for n in ('Engine','Axles','InteriorSteeringEmblem'):
        o=P.pop(n,None)
        if o: D.objects.remove(o)
    return P
def attach(o,parent,M4): o.parent=parent; o.matrix_parent_inverse=Matrix.Identity(4); o.matrix_basis=M4@o.matrix_basis
def rwheels(P):
    """சக்கர வார்ப்புரு -> mk(loc,parent,side) ; Y அச்சில் சுழலும்"""
    T=[P[n] for n in P if n.startswith('Mesh_93') or n in('WheelRearLRim','WheelRearLBrakeDisc')]; c=P['WheelRearL'].matrix_world.to_translation().copy()
    def mk(loc,parent=None,side=1):
        e=empty(loc,parent)
        for o in T:
            q=o.copy(); bpy.context.scene.collection.objects.link(q); q.hide_render=False; q.parent=e; q.matrix_basis=Matrix.Rotation(side*pi/2,4,'Z')@Matrix.Translation(-c)@o.matrix_world
        cyl(.05,.05,(0,side*.02,0),steel(),e,'Y'); return e
    mk.T=T; return mk
def only_wheels():
    P=load(); mk=rwheels(P); bpy.context.view_layer.update()
    class K: pass
    w=mk; keep=set(mk.T)
    for o in list(P.values()):
        if o not in keep: D.objects.remove(o)
        else: o.hide_render=True
    return w
def raxle(mk,x=0,parent=None,wheels=True,diff=True):
    e=empty((x,0,RR),parent); cyl(.038,1.72,(0,0,0),steel(),e,'Y')
    if diff: ball(.13,(0,0,0),alloy(),e,(1,.85,1))
    if diff: cyl(.135,.03,(0,0,0),bsteel(),e,'Y',.008)
    for i in range(8 if diff else 0): a=tau*i/8; cyl(.012,.05,(.115*sin(a),0,.115*cos(a)),steel(),e,'Y',0,6)
    for s in (-1,1): cyl(.055,.06,(0,s*.80,0),alloy(),e,'Y')
    W=[mk((0,s*YW,0),e,s) for s in (-1,1)] if wheels else []
    return e,W
SEAT=('InteriorSeats','InteriorDash','InteriorSteering'); UNDER=('BodyUnderside','InteriorFloor','InteriorMid','InteriorPedal')
def realcar(parent,steer_only=False):
    """பாகக் குழுக்கள்: under, seat, shell, glass, doorL, doorR, hood"""
    P=load(); mk=rwheels(P); PADS=[]
    pm=mat('caliper',(.75,.02,.01),.3,.2,.8)
    for n in ('WheelFrontRBrakePad','WheelRearRBrakePad','WheelFrontLBrakePad','WheelRearLBrakePad'):
        o=P.pop(n); c=P[n[:-8]].matrix_world.to_translation(); e=empty(); attach(o,e,Matrix.Rotation(pi/2,4,'Z')@Matrix.Translation(-c)); o.data.materials.clear(); o.data.materials.append(pm); PADS.append((n[5:11],e))
    G={k:empty((0,0,0),parent) for k in ('under','seat','shell','glass','doorL','doorR','hood','st')}; Z=Matrix.Rotation(pi/2,4,'Z')
    c0=Z@Vector((0,-.935,.655)); G['c0']=c0; G['st'].location=c0; G['st'].rotation_mode='QUATERNION'
    for n,o in list(P.items()):
        if o in mk.T: o.hide_render=True; continue
        if o.type!='MESH' or n.startswith(('Wheel','Mesh_')): D.objects.remove(o); continue
        if n.startswith('InteriorSteeringWheel'): attach(o,G['st'],Matrix.Translation(-c0)@Z); continue
        g='under' if n.startswith(UNDER) else 'seat' if n.startswith(SEAT) else 'doorL' if 'DoorL' in n else 'doorR' if 'DoorR' in n else 'hood' if n.startswith(('BodyHood','BodyHeadl')) else 'glass' if n.startswith(('BodyWindsh','BodyRoof')) else 'shell'
        if steer_only and not n.startswith(('InteriorSteeringCyl','InteriorSteeringHandle')): D.objects.remove(o); continue
        attach(o,G[g],Z)
    G['c']=rolling(mk,parent); G['pads']=PADS; return G
def steer_axis(): return Vector((-.32,0,.15)).normalized()
# ---------------------------------------------------------------- காட்சிகள்
# ஒவ்வொன்றும்: build(b, T) -> update(t) -> {label anchor: உலக இடம்};  b = வாக்கியம் தொடங்கும் நேரங்கள்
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
def frame(parent=None):
    """இரும்புச் சேஸிஸ்"""
    e=empty((0,0,0),parent); m=bsteel()
    for s in (-1,1):
        extrude_xz([(-2.0,.50),(-1.65,.50),(-1.0,.27),(.85,.27),(1.25,.46),(2.1,.46),(2.1,.58),(1.2,.58),(.8,.39),(-.95,.39),(-1.6,.62),(-2.0,.62)],.045,m,e,.012).location.y=s*.46
        for x in (XR,XF): box((.16,.12,.30),(x,s*.50,.66),m,e,.015)
        for x in [-.8+.2*i for i in range(8)]: cyl(.022,.012,(x,s*(.46+.046),.33),steel(),e,'Y',0,16)
    for x,z in ((-1.95,.56),(-1.55,.55),(-.75,.33),(0,.33),(.72,.33),(2.05,.52)): cyl(.05,.9,(x,0,z),m,e,'Y')
    for a,b_ in (((-.75,-.44,.33),(0,.44,.33)),((-.75,.44,.33),(0,-.44,.33))): rod(a,b_,.025,m,e)
    return e
class Springs:
    """நான்கு சக்கர ஸ்பிரிங்; சக்கர உயரத்துக்கேற்ப அமுங்கும்"""
    def __init__(self,parent):
        self.S=[]
        for x in (XF,XR):
            for s in (-1,1):
                e=empty((0,0,0),parent); e.rotation_mode='QUATERNION'; o=spring(1,.075,.014,7,(0,0,0),orange(),e)
                k=cyl(.026,1,(0,0,.5),chrome(),e); cyl(.045,.4,(0,0,.2),bsteel(),e); self.S.append((x,s,e,o))
    def pose(self,hf=0,hr=0,q=0,top=0):
        for i,(x,s,e,o) in enumerate(self.S):
            a=Vector((x,s*.70,RR+.03+(hf if x>0 else hr))); b=Vector((x,s*.55,.83+top)); d=b-a; w=q if not isinstance(q,(list,tuple)) else q[i]
            e.location=a+Vector((0,s*2.6*w,1.1*w)); e.rotation_quaternion=d.to_track_quat('Z','Y'); e.scale=(1,1,d.length)
def rolling(mk,parent):
    f=frame(parent); ra,_=raxle(mk,XR,parent); fr=[];fw=[]
    for s in (-1,1):
        k=empty((XF,s*YW,RR),parent); fr.append(k); fw.append(mk((0,0,0),k,s)); box((.10,.10,.12),(0,-s*.17,0),alloy(),k,.02); box((.2,.03,.03),(-.12,-s*.17,0),steel(),k,.008)
    tie=cyl(.02,1.56,(XF-.22,0,RR),orange(),parent,'Y')
    return dict(root=parent,frame=f,rear=ra,fr=fr,fw=fw,tie=tie,sp=Springs(parent))
def spin(c,a):
    c['rear'].rotation_euler.y=a
    for w in c['fw']: w.rotation_euler.y=a
def turn(G,a):
    from mathutils import Quaternion
    c=G['c']; G['st'].rotation_quaternion=Quaternion(steer_axis(),a*4.5)
    for f in c['fr']: f.rotation_euler.z=a
    c['tie'].location.y=.2*sin(a); c['tie'].location.x=XF-.22*cos(a)

# ---------------------------------------------------------------- ரோடு: வண்டி நடுவில், உலகம் பின்னால் ஓடும்
Q=tau*RR*2                              # 1 வினாடி = 24 frames = 2 சுற்று; அதே இடைவெளியில் காட்சி திரும்ப வரும்
def tree_mesh(seed):
    rnd=random.Random(seed); leaf=mat('leafA',(.085,.20,.03),.55,noise=(1.6,(.045,.12,.018),(1,1,1))); bark=mat('bark',(.13,.085,.055),.9,noise=(9,(.07,.045,.03),(1,1,.3)),bump=.6)
    V=[];F=[];parts=[]
    C=[(0,0,3.5,1.05)]+[(rnd.uniform(.6,1.15)*cos(a),rnd.uniform(.6,1.15)*sin(a),rnd.uniform(2.7,3.9),rnd.uniform(.6,.9)) for a in [tau*i/7+rnd.random()*.5 for i in range(7)]]
    for x,y,z,r in C:
        for i in range(1000):
            d=Vector((rnd.gauss(0,1),rnd.gauss(0,1),rnd.gauss(0,1))).normalized()*r*(rnd.random()**.35); c=Vector((x,y,z))+d*Vector((1,1,.8)).length/1.62
            u=Vector((rnd.gauss(0,1),rnd.gauss(0,1),rnd.gauss(0,1))).normalized(); w=u.orthogonal().normalized(); k=len(V); l=rnd.uniform(.07,.12)
            V+=[c-u*l,c+w*l*.5,c+u*l,c-w*l*.5]; F.append((k,k+1,k+2,k+3))
        parts.append(rod((0,0,1.5),(x*.8,y*.8,z),.045,bark))
    me=D.meshes.new('leaves'); me.from_pydata(V,[],F); o=D.objects.new('leaves',me); bpy.context.scene.collection.objects.link(o); me.materials.append(leaf)
    return [o]+parts+[cyl(.15,2.6,(0,0,1.2),bark,None,r2=.09)]
def road(bumps=False):
    """சாலை; இடப்பக்கப் போக்குவரத்து (இந்தியா)"""
    box((400,400,.1),(0,0,-.11),mat('ground',(.085,.15,.03),.95,noise=(1.2,(.13,.15,.05),(1,1,1)),bump=.3),bevel=0)
    mv=empty(); w=mat('mark',(.78,.78,.72),.65,noise=(9,(.6,.6,.56),(1,1,1)))
    # தார்ச்சாலை Q இடைவெளியில் ஒரே மாதிரி துண்டுகள்
    asph=mat('asph',(.050,.050,.054),.82,noise=(55,(.095,.094,.092),(1,1,1)),bump=.5); soil=mat('soil',(.24,.15,.085),.95,noise=(5,(.16,.10,.055),(1,1,1)),bump=.5)
    def rep(o,a,b):
        for i in range(a,b):
            c=D.objects.new('r',o.data); bpy.context.scene.collection.objects.link(c); c.parent=mv; c.matrix_basis=Matrix.Translation((i*Q,0,0))@o.matrix_basis
        bpy.context.scene.collection.objects.unlink(o)
    rep(box((Q+.002,6.6,.1),(0,-1.6,-.05),asph,bevel=0),-10,14); rep(box((Q+.002,8.6,.1),(0,-1.6,-.075),soil,bevel=0),-10,14)
    rep(box((2.0,.13,.008),(0,-1.6,.002),w,bevel=0),-10,14)
    for y in (1.5,-4.7): rep(box((Q+.002,.11,.008),(0,y,.002),w,bevel=0),-10,14)
    rnd=random.Random(5); V=[];F=[]                       # புல்
    for i in range(16000):
        x=rnd.uniform(-Q/2,Q/2); y=2.5+3.6*rnd.random()**1.5 if i%4 else -5.8-1.6*rnd.random(); h=rnd.uniform(.08,.26); a=rnd.random()*tau; d=.014; k=len(V); lx,ly=rnd.uniform(-.09,.09),rnd.uniform(-.09,.09)
        V+=[(x-d*cos(a),y-d*sin(a),-.05),(x+d*cos(a),y+d*sin(a),-.05),(x+lx,y+ly,h)]; F.append((k,k+1,k+2))
    me=D.meshes.new('grass'); me.from_pydata(V,[],F); g=D.objects.new('grass',me); bpy.context.scene.collection.objects.link(g); me.materials.append(mat('blade',(.13,.25,.035),.6,noise=(2,(.24,.27,.07),(1,1,1)))); rep(g,-7,9)
    for o in tree_mesh(3): o.location+=Vector((0,7.2,-.1)); rep(o,-9,14)
    for o in tree_mesh(8): o.location+=Vector((2.3,11.5,-.1)); rep(o,-10,18)
    rep(cyl(.055,.75,(1.2,2.15,.37),w),-6,10); rep(cyl(.058,.16,(1.2,2.15,.66),mat('refl',(.7,.03,.02),.4)),-6,10)
    hill=mat('hill',(.10,.17,.13),1,noise=(.6,(.15,.21,.14),(1,1,1)))
    for i in range(9): ball(1,(-130+34*i,95+12*(i%3),-4),hill,None,(34+6*(i%2),20,13+5*((i*7)%4)))
    if bumps:
        pts=[(-.42+.84*j/16,-.002+HB*(.5-.5*cos(tau*j/16))) for j in range(17)]; b=extrude_xz(pts,3.2,mat('bump',(.62,.40,.02),.7,noise=(30,(.45,.28,.02),(1,1,1)),bump=.3),None,0); b.location=(Q/2,-1.6,0); rep(b,-8,12)
    world('forest.exr',.62,1.2); nt=bpy.context.scene.world.node_tree; N=nt.nodes.new; L=nt.links.new
    g=N('ShaderNodeTexCoord'); x=N('ShaderNodeSeparateXYZ'); c=N('ShaderNodeValToRGB'); b=N('ShaderNodeBackground'); mx=N('ShaderNodeMixShader'); lp=N('ShaderNodeLightPath'); mp=N('ShaderNodeMapping'); n=N('ShaderNodeTexNoise'); cr=N('ShaderNodeValToRGB'); mc=N('ShaderNodeMix'); mc.data_type='RGBA'
    c.color_ramp.elements[0].color=(.72,.86,1,1); c.color_ramp.elements[1].color=(.08,.27,.72,1); c.color_ramp.elements[1].position=.42
    mp.inputs['Scale'].default_value=(1,1,3.2); n.inputs['Scale'].default_value=2.6; n.inputs['Detail'].default_value=6; cr.color_ramp.elements[0].position=.50; cr.color_ramp.elements[1].position=.72
    L(g.outputs['Generated'],x.inputs[0]); L(x.outputs[2],c.inputs[0]); L(g.outputs['Generated'],mp.inputs[0]); L(mp.outputs[0],n.inputs['Vector']); L(n.outputs[0],cr.inputs[0]); L(cr.outputs[0],mc.inputs[0]); L(c.outputs[0],mc.inputs[6]); mc.inputs[7].default_value=(1,1,1,1); L(mc.outputs[2],b.inputs[0]); b.inputs[1].default_value=.95
    out=[q for q in nt.nodes if q.type=='OUTPUT_WORLD'][0]; L(lp.outputs['Is Camera Ray'],mx.inputs[0]); L(nt.nodes['Background'].outputs[0],mx.inputs[1]); L(b.outputs[0],mx.inputs[2]); L(mx.outputs[0],out.inputs[0])
    l=D.lights.new('sun','SUN'); l.energy=4.6; l.angle=.012; l.color=(1,.91,.78); o=D.objects.new('sun',l); bpy.context.scene.collection.objects.link(o); o.rotation_euler=(.72,-.42,.3)
    return mv
HB=.13
def hgt(px,s):
    """சாலை மேடு: s தூரம் ஓடியபின் px இடத்தில் சக்கர உயரம்"""
    u=(px+s-Q/2+Q/2)%Q-Q/2; return HB*(.5+.5*cos(pi*u/.62)) if abs(u)<.62 else 0
fr24=lambda t: round(t*FPS)/FPS
def go(mv,s): mv.location.x=-(s%Q)

def r_drive(cam):
    def build(b,T):
        camera(*cam); mv=road(); root=empty(); G=realcar(root); G['c']['sp'].pose()
        def up(t):
            s=Q*fr24(t)%Q; go(mv,s); spin(G['c'],s/RR); z=.006*sin(tau*s/Q)
            for g in ('under','seat','shell','glass','doorL','doorR','hood'): G[g].location.z=z
            return {'car':(0,-.8,1.2)}
        return up
    return build
def slow(t,t1,d):
    """t1 வரை சம வேகம், பிறகு d நேரத்தில் நிற்கும்: ஓடிய தூரம்"""
    t=fr24(t); t1=fr24(t1)
    if t<t1: return Q*(t%1)
    u=min(t-t1,d); return Q*(t1%1)+Q*(u-u*u/(2*d))
def r_tyre(b,T):
    camera((2.5,-3.9,1.25),(.05,0,.42),50); mv=road(); mk=only_wheels(); g=empty(); w=mk((0,0,RR),g,-1); t1=b[2]+.7
    def up(t):
        s=slow(t,t1,1.7); go(mv,s); f=clamp((t-t1-.35)/1.2); ph=-(pi/2)*f**2.4+.07*sin(tau*fr24(t))*(1-f)
        if t>t1+1.55: q=clamp((t-t1-1.55)/.3); ph+=.08*4*q*(1-q)
        g.rotation_euler=(ph,0,.3*f+.05*cos(tau*fr24(t))*(1-f)); g.location=(0,0,.14*sin(max(0,-ph))); w.rotation_euler.y=(s/RR)
        bpy.context.view_layer.update(); return {'tyre':tuple(g.matrix_world@Vector((0,-.1,RR*1.85)))}
    return up
def r_axle(b,T):
    camera((4.6,-3.9,1.7),(.05,-.05,.42),50); mv=road(); mk=only_wheels(); a,W=raxle(mk)
    def up(t):
        s=Q*fr24(t)%Q; go(mv,s); a.rotation_euler.y=s/RR
        for q0,w,d in zip((-1,1),W,(0,.3)): q=1-ease(t,.5+d,1.9+d); w.location.y=q0*(YW+1.7*q)
        return {'axle':(0,-.42,RR+.03)}
    return up
CAM=((7.2,-6.2,2.8),(.38,-.1,.50),46)
def r_plank(b,T):
    camera(*CAM); mv=road(); mk=only_wheels(); a1,_=raxle(mk,XR); a2,_=raxle(mk,XF,diff=False); pl=empty(); f=frame()
    for i in range(4): box((3.7,.27,.07),(.08,-.42+.28*i,0),wood() if i%2 else wood2(),pl,.01)
    for x in (XR,XF): box((.14,1.1,.07),(x,0,-.055),wood2(),pl,.01)
    t2=b[1]+.3; t3=b[2]+1.0
    def up(t):
        s=Q*fr24(t)%Q; go(mv,s); a1.rotation_euler.y=a2.rotation_euler.y=s/RR; a2.location.x=XF+5*(1-ease(t,.3,1.7))
        q=drop(t,t2,.8); u=ease(t,t3,t3+.9); pl.location=(0,2.5*u,.515+2.9*q+3.4*u+(60 if u>=1 or q>=1 else 0)); f.location.z=3.4*(1-ease(t,t3+.5,t3+1.7))+(60 if t<t3+.5 else 0)
        return {'pl':(.4,-.55,.55),'ch':(.3,-.5,.33+f.location.z)}
    return up
def crate(parent):
    e=empty((0,0,0),parent)
    for z in range(3): box((.62,.62,.18),(0,0,.10+.2*z),wood2() if z%2 else wood(),e,.01)
    for x in (-.29,.29):
        for y in (-.29,.29): box((.08,.08,.62),(x*1.04,y*1.04,.31),wood(),e,.008)
    return e
def r_shake(spr):
    def build(b,T):
        camera((6.9,-6.1,2.35),(.38,-.1,.55),47); mv=road(True); mk=only_wheels(); root=empty(); c=rolling(mk,root); cr=crate(root); ti=b[0]+.9 if spr else 1e9
        parts=[c['frame'],cr]
        def up(t):
            s=Q*fr24(t)%Q; go(mv,s); spin(c,s/RR); hf,hr=hgt(XF,s),hgt(XR,s); A=1-ease(t,ti+1.0,ti+1.8); k=s/Q
            c['rear'].location.z=RR+hr
            for f in c['fr']: f.location.z=RR+hf
            c['tie'].location.z=RR+hf
            z0=(hf*(-XR)+hr*XF)/(XF-XR); pit=-math.atan2(hf-hr,XF-XR); jol=.045*sin(tau*3*k); c['frame'].location.z=A*(z0*1.35+.02*sin(tau*4*k))+(1-A)*.012*sin(tau*k); c['frame'].rotation_euler=(A*jol,A*pit*1.35,0)
            hop=abs(sin(tau*k))**.8; cr.location=(-.15+A*.03*sin(tau*2*k),0,.39+c['frame'].location.z+A*.15*hop); cr.rotation_euler=(A*(jol+.10*sin(tau*2*k)),A*(pit+.09*sin(tau*2*k+1)),A*.08*sin(tau*k))
            c['sp'].pose(hf,hr,[1-ease(t,ti+.12*i,ti+.8+.12*i) for i in range(4)] if spr else 40)
            return {'cr':(-.15,-.3,cr.location.z+.62),'spr':(XF,-.68,.62),'ty':(XF+.02,-YW-.14,RR+hf+.2)}
        return up
    return build
def rig(cam,eng=False,box_=False,tank=False,tilt=0):
    camera(*cam); mv=road(); root=empty(); G=realcar(root,True); G['c']['sp'].pose(); G['root']=root; G['cam']=bpy.context.scene.camera; G['cam0']=G['cam'].location.copy(); G['st'].scale=(1.3,)*3
    for o in G['st'].children: o.data.materials.clear(); o.data.materials.append(orange())
    if tilt:
        cm=G['cam']; T_=Matrix.Translation(Vector(cam[1])); cm.matrix_world=T_@Matrix.Rotation(tilt,4,'Y')@T_.inverted()@cm.matrix_basis
    G['col']=rod((1.17,0,.50),(XF-.22,0,RR+.02),.02,steel(),G['seat'])
    if eng: G['eng'],G['pul']=engine(root,(1.70,0,.36)); G['eng'].scale=(.9,1,.62)
    if box_: 
        g=empty((0,0,0),root); G['gb']=g; cyl(.17,.34,(1.18,0,.47),alloy(),g,'X',.02,r2=.11); cyl(.10,.34,(.86,0,.45),alloy(),g,'X',.015); cyl(.032,2.05,(-.3,0,.42),steel(),g,'X')
        for i in range(8): a=tau*i/8; cyl(.012,.03,(1.35,.15*sin(a),.47+.15*cos(a)),steel(),g,'X',0,6)
    if tank: G['tank']=empty((0,0,0),root); box((.55,.72,.24),(-1.0,0,.52),mat('tank',(.55,.03,.02),.3,.3,.7),G['tank'],.06); cyl(.05,.10,(-1.0,-.28,.67),chrome(),G['tank'])
    G['mv']=mv; return G
def barrier():
    e=empty(); rd=mat('bred',(.75,.03,.02),.45); wh=mat('bwh',(.9,.9,.88),.45)
    for s in (-1,1): box((.07,.07,1.1),(0,s*.95,.55),dark(),e,.01); box((.6,.09,.05),(0,s*.95,.03),dark(),e,.01)
    for z in (.45,.88):
        for i in range(8): box((.045,.29,.25),(-.05,-1.0+.286*i,z),rd if i%2 else wh,e,.004)
    for y in (-1.35,1.35):
        cyl(.17,.55,(-.4,y,.3),mat('cone',(.9,.20,.02),.5),e,r2=.03,bevel=0); cyl(.125,.1,(-.4,y,.34),wh,e,r2=.10,bevel=0); box((.42,.42,.04),(-.4,y,.02),mat('cone',(0,0,0)),e,.01)
    return e
BX=7.4
def r_block(b,T):
    G=rig(((-7.4,-4.0,4.1),(2.0,.1,.35),44)); ba=barrier(); G['seat'].location.z=G['st'].location.z=60; t1=b[1]+.15; d=1.9; end=Q*d/2
    def up(t):
        s=slow(t,t1,d); go(G['mv'],s); spin(G['c'],s/RR); u=clamp(fr24(t)-fr24(t1),0,d); x=BX+(end-Q*(u-u*u/(2*d)) if t>=t1-.01 else end+Q*(fr24(t1)-fr24(t)))
        ba.location.x=x if x<16 else 80; return {'ba':(ba.location.x,-.5,1.05) if x<16 else (BX,-.5,1.05),'fw':(XF,-YW-.14,.6)}
    return up
def r_steer(b,T):
    G=rig(((-7.4,-4.0,4.1),(2.0,.1,.35),44)); ba=barrier(); t1=b[1]+.2; c0=G['c0']; s0=(Q*fr24(0)); LX=7.2; DY=-3.0
    def path(s): x=clamp(s/LX); return DY*x*x*(3-2*x)
    def up(t):
        q=drop(t,.25,.9); G['seat'].location.z=2.8*q; G['st'].location=c0+Vector((0,0,2.8*q)); tt=max(0,fr24(t)-fr24(t1)); s=Q*(tt-.6+.6*math.exp(-tt/.6)) if tt<2.5 else Q*(tt-.6)
        y=path(s); tr=ease(tt,2.6,3.0); ph=tau*tt/2; amp=.32*tr
        yaw=math.atan((path(s+.1)-path(s-.1))/.2) if s>.1 else 0; cur=(path(s+.5+1.4)-2*path(s+1.4)+path(s-.5+1.4))/.25; a=clamp(cur*2.2,-.55,.55)
        if tt>2.6: y=DY+amp*sin(ph); yaw=math.atan(amp*cos(ph)*pi/Q); a=-amp*1.1*sin(ph)
        G['root'].location.y=y; G['root'].rotation_euler.z=yaw; turn(G,a); spin(G['c'],(s%Q)/RR); go(G['mv'],s); x=BX-s; ba.location.x=x if x>-14 else -80
        cy=.72*y; G['cam'].location.y=G['cam0'].y+cy; M_=Matrix.Translation((0,y,0))@Matrix.Rotation(yaw,4,'Z'); P=lambda *v: tuple(M_@Vector(v))
        return {'st':P(.95,-.17,.76),'fw':P(XF+.05,-YW-.12,.6),'tie':P(XF-.2,-.5,RR)}
    return up
def r_engine(b,T):
    G=rig(((7.0,-5.4,2.9),(.55,-.1,.48),46),True,True,True); t1=b[1]+.1; t3=b[3]-.5
    def up(t):
        s=Q*fr24(t)%Q; go(G['mv'],s); spin(G['c'],s/RR); q=drop(t,t1,.9); G['eng'].location.z=.36+(2.8*q if q<1 else 60); G['pul'].rotation_euler.x=2*tau*s/Q
        G['gb'].location.z=0 if t>1e8 else 60; G['tank'].location.z=2.8*drop(t,t3,.8)+(60 if t<=t3 else 0); return {'eng':(1.70,-.25,G['eng'].location.z+.38),'tank':(-1.0,-.30,.70),'rw':(XR,-YW-.14,.62)}
    return up
def r_gear(b,T):
    G=rig(((5.0,-4.7,3.7),(.85,-.05,.42),46),True,True,True,tilt=.17); t1=b[1]+.1
    def up(t):
        s=Q*fr24(t)%Q; go(G['mv'],s); spin(G['c'],s/RR); G['pul'].rotation_euler.x=2*tau*s/Q; q=1-ease(t,t1,t1+1.1); G['gb'].location=(0,-2.6*q,1.5*q+(60 if q>=1 else 0)); return {'gb':(1.0,-.12-2.6*q,.56+1.5*q)}
    return up
def r_brake(b,T):
    G=rig(((4.6,-4.0,1.35),(1.0,-.45,.45),52),True,True,True); t1=b[2]-.2; t2=b[4]-.9 if len(b)>4 else b[3]+1.5
    H={'FrontR':(G['c']['fr'][0],(0,0,0)),'FrontL':(G['c']['fr'][1],(0,0,0)),'RearRB':(G['root'],(XR,-YW,RR)),'RearLB':(G['root'],(XR,YW,RR))}
    for n,e in G['pads']:
        h=H[n]; e.parent=h[0]; e.location=h[1]
    base=[e.location.copy() for _,e in G['pads']]
    def up(t):
        s=slow(t,t2,1.6); go(G['mv'],s); spin(G['c'],s/RR); G['pul'].rotation_euler.x=2*tau*s/Q; q=1-ease(t,t1,t1+1)
        for (n,e),l in zip(G['pads'],base): e.location=l+Vector((0,(-2.2 if n.endswith(('R','RB')) and 'L' not in n else 2.2)*q,.9*q))
        n_=ease(t,t2,t2+.5)*(1-ease(t,t2+1.4,t2+1.9)); G['c']['frame'].rotation_euler.y=.018*n_
        return {'br':(XF,-YW-.12-2.2*q,RR+.12+.9*q)}
    return up
def shell_scene(cam):
    camera(*cam); mv=road(); root=empty(); G=realcar(root); G['c']['sp'].pose(); G['mv']=mv; e,p=engine(root,(1.70,0,.36)); e.scale=(.9,1,.62); G['eng']=e; return G
def r_body(b,T):
    G=shell_scene(((7.7,-6.6,3.0),(.42,-.05,.58),46)); s0=G['c0']; a=b[2]-.1
    def up(t):
        s=Q*fr24(t)%Q; go(G['mv'],s); spin(G['c'],s/RR); f=lambda a,d=.8:1-ease(t,a,a+d)
        G['under'].location.z=3.0*f(b[1]-1.3,.9); q=f(b[1]-.3,.9); G['seat'].location.z=3.0*q; G['st'].location=s0+Vector((0,0,3.0*q))
        G['shell'].location=(-4.6*f(a,.9),0,1.0*f(a,.9)); G['glass'].location.z=3.0*f(a+.9); G['doorL'].location.y=3.4*f(a+1.7); G['doorR'].location.y=-4.2*f(a+1.7); h=f(a+2.5); G['hood'].location=(2.2*h,0,2.6*h)
        return {'seat':(-.05,-.4,1.02),'body':(-1.3,-1.08,.75),'door':(.25,-1.1,.55),'glass':(.85,-.35,1.0)}
    return up
def r_final(b,T):
    G=shell_scene(((8.1,-7.1,3.6),(.38,-.05,.95),44)); t1=b[2]-1.0
    def up(t):
        s=Q*fr24(t)%Q; go(G['mv'],s); spin(G['c'],s/RR); q=1-ease(t,t1,t1+.95)
        G['shell'].location.z=1.15*q; G['glass'].location.z=1.5*q; G['hood'].location=(.2*q,0,1.15*q); G['doorL'].location=(0,.45*q,1.15*q); G['doorR'].location=(0,-.45*q,1.15*q); u=1-ease(t,t1+.1,t1+.5); G['under'].location.z=-1.6*0+60*(1 if u>0 else 0)
        return {'wh':(XF+.05,-YW-.14,.6),'ax':(XR,-.5,RR+.03),'ch':(-.35,-.5,.36),'sp':(XF,-.68,.66),'st':(.95,-.17,.8),'en':(1.7,-.2,.74),'br':(XR,-YW-.1,.42)}
    return up
def p_bike(kind):
    def build(b,T):
        camera(*(((4.2,-3.7,2.2),(.1,0,.86),44) if kind else ((2.6,-5.9,1.8),(0,0,.82),42))); studio((.42,.30,.22)); k_=bicycle()
        def up(t):
            n=48 if kind else 40; k=(round(t*FPS)%n)/n; bike_set(k_,0 if kind else tau*k,.45*sin(tau*k) if kind else 0); return {}
        return up
    return build
# ---------------------------------------------------------------- கூடுதல் காட்சிகள்: ஷாக் அப்சார்பர், ரேடியேட்டர், ஹெட்லைட், ஏர்பேக்
def glow(m,v): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=v
def haze(name,col,k,emit=False):
    """ஓரம் மங்கும் புகை / ஒளி"""
    if name in M: return M[name]
    m=D.materials.new(name); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links.new; out=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]
    lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; iv=N.new('ShaderNodeMath'); iv.operation='SUBTRACT'; iv.inputs[0].default_value=1; pw=N.new('ShaderNodeMath'); pw.operation='POWER'; pw.inputs[1].default_value=1.6; mu=N.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=k
    L(lw.outputs['Facing'],iv.inputs[1]); L(iv.outputs[0],pw.inputs[0]); L(pw.outputs[0],mu.inputs[0])
    t=N.new('ShaderNodeBsdfTransparent'); e=N.new('ShaderNodeEmission' if emit else 'ShaderNodeBsdfDiffuse'); e.inputs[0].default_value=(*col,1); mx=N.new('ShaderNodeMixShader')
    L(mu.outputs[0],mx.inputs[0]); L(t.outputs[0],mx.inputs[1]); L(e.outputs[0],mx.inputs[2]); L(mx.outputs[0],out.inputs[0]); M[name]=m; return m
def r_shock(b,T):
    camera((5.6,-5.0,2.0),(.66,-.12,.56),47); mv=road(True); mk=only_wheels(); root=empty(); c=rolling(mk,root); cr=crate(root); t1=b[1]-.15; SA=[]
    for x in (XF,XR):
        for q in (-1,1):
            e=empty((0,0,0),root); e.rotation_mode='QUATERNION'; low=empty((0,0,0),e); up_=empty((0,0,0),e); cyl(.062,.34,(0,0,.17),blue(),low); cyl(.066,.03,(0,0,.34),steel(),low); cyl(.026,.40,(0,0,-.20),chrome(),up_); cyl(.072,.05,(0,0,-.02),blue(),up_); SA.append((x,q,e,low,up_))
    def up(t):
        s=Q*fr24(t)%Q; go(mv,s); spin(c,s/RR); hf,hr=hgt(XF,s),hgt(XR,s); k=s/Q; A=1-ease(t,t1+.8,t1+1.7)
        c['rear'].location.z=RR+hr
        for f in c['fr']: f.location.z=RR+hf
        c['tie'].location.z=RR+hf
        z=A*(.17*abs(sin(tau*k))+.02)+(1-A)*.01*sin(tau*k); pit=A*.055*sin(tau*k+.6); c['frame'].location.z=z; c['frame'].rotation_euler=(A*.02*sin(tau*2*k),pit,0); c['sp'].pose(hf,hr,0,z)
        cr.location=(-.15,0,.39+z+A*.16*abs(sin(tau*k-.5))); cr.rotation_euler=(A*.07*sin(tau*k),pit+A*.06*sin(tau*k+1),A*.05*sin(tau*k))
        for i,(x,q,e,low,u_) in enumerate(SA):
            w=1-ease(t,t1+.1*i,t1+.8+.1*i); a=Vector((x-.17,q*.72,RR+.04+(hf if x>0 else hr))); d=Vector((x-.17,q*.56,.86+z))-a; e.location=a+Vector((0,q*2.8*w,1.2*w+(60 if w>=1 else 0))); e.rotation_quaternion=d.to_track_quat('Z','Y'); u_.location.z=d.length
        return {'cr':(-.15,-.3,cr.location.z+.62),'sa':(XF-.17,-.72-2.8*(1-ease(t,t1,t1+.8)),.72+1.2*(1-ease(t,t1,t1+.8)))}
    return up
def r_cool(b,T):
    G=rig(((5.6,-3.5,2.35),(1.55,-.08,.52),50),True,False,True); G['cam0']; t1=b[1]+.2; root=G['root']; hot=paint(); hot2=mat('alu',(0,0,0)); br=brass()
    for m in (hot,hot2,br): m.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(1,.10,.01,1)
    l=D.lights.new('hot','POINT'); l.color=(1,.16,.03); l.shadow_soft_size=.3; lo=D.objects.new('hot',l); bpy.context.scene.collection.objects.link(lo); lo.location=(1.7,-.1,1.05)
    R_=empty((2.17,0,0),root); core=mat('core',(.03,.035,.04),.5,.6); box((.07,.86,.44),(0,0,.60),core,R_,.01)
    for i in range(22): box((.09,.80,.006),(0,0,.40+.0190*i),alloy(),R_,0)
    for i in range(18): box((.085,.006,.42),(0,-.39+.0459*i,.60),alloy(),R_,0)
    for y in (-.46,.46): box((.12,.09,.50),(0,y,.60),blue(),R_,.02)
    box((.12,1.0,.07),(0,0,.86),blue(),R_,.02); cyl(.045,.05,(0,-.3,.915),steel(),R_)
    fan=empty((-.09,0,.60),R_); cyl(.05,.04,(0,0,0),dark(),fan,'X')
    for i in range(6): a=tau*i/6; box((.012,.07,.17),(0,.11*sin(a),.11*cos(a)),dark(),fan,.004,(-a,0,.0))
    for y,z0,z1 in ((-.36,.80,.66),(.36,.42,.50)): curve([(-.03,y,z0),(-.16,y,z0+.03),(-.26,y*.8,z1+.05),(-.34,y*.5,z1)],.032,mat('hose',(.02,.10,.40),.4),R_)
    pf=haze('steam',(.95,.95,.97),.62); P=[(ball(1,(0,0,0),pf,root),i/12,random.Random(i)) for i in range(12)]; P=[(o,p,r_.uniform(-.24,.24),r_.uniform(-.2,.2),r_.uniform(.8,1.25)) for o,p,r_ in P]
    def up(t):
        s=Q*fr24(t)%Q; k=s/Q; go(G['mv'],s); spin(G['c'],s/RR); G['pul'].rotation_euler.x=2*tau*k; fan.rotation_euler.x=2*tau*k; H=1-ease(t,t1+.7,t1+1.9); g=H*(.85+.15*sin(tau*k)); 
        glow(hot,2.6*g); glow(hot2,.55*g); glow(br,1.2*g); l.energy=70*g
        for o,p,x,y,z in P: u=(k+p)%1; o.location=(1.62+x-.75*u*u,y-.1*u,.98+z*.95*u); o.scale=(H*(.05+.20*u)*sin(pi*min(1,u*1.05)) +.0001,)*3
        G['tank'].location.z=0; q=drop(t,t1,.8); R_.location=(2.17+2.2*q,0,1.0*q+(60 if q>=1 else 0)); return {'eng':(1.70,-.2,.86),'rad':(2.2+2.2*q,-.2,.86+1.0*q),'_k':round(g,3)}
    return up
def r_light(b,T):
    G=shell_scene(((9.6,-5.0,2.0),(1.35,-.30,.50),44)); t1=b[1]+1.3; sc=bpy.context.scene; nt=sc.world.node_tree
    for n in nt.nodes:
        if n.type=='BACKGROUND':
            for l_ in list(n.inputs[0].links): nt.links.remove(l_)
            n.inputs[0].default_value=(.10,.17,.42,1); n.inputs[1].default_value=.30
    su=D.objects['sun']; su.data.energy=.75; su.data.color=(.45,.6,1); lm=mat('lampon',(1,1,1),.3); lm.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(1,.95,.82,1); S=[]
    beam=haze('beam',(1,.90,.66),.16,True); C=empty()
    for y in (-.72,.72):
        l=D.lights.new('h','SPOT'); l.spot_size=1.15; l.spot_blend=1; l.shadow_soft_size=.05; l.color=(1,.93,.78); o=D.objects.new('h',l); sc.collection.objects.link(o); o.location=(2.18,y,.66); o.rotation_euler=Vector((1,.03*(1 if y>0 else -1),-.085)).to_track_quat('-Z','Y').to_euler(); S.append(l)
        ball(.055,(2.10,y,.655),lm,C,(.6,1.6,.55)); cyl(.05,5,(4.65,y*1.12,.52),beam,C,'X',0,48,r2=.62)
    HL=[]
    for o in list(G['hood'].children)+list(G['shell'].children):
        for sl in o.material_slots:
            n=sl.material and sl.material.node_tree.nodes.get('Principled BSDF')
            if n and n.inputs['Emission Strength'].default_value>0 and max(n.inputs['Emission Color'].default_value[:3])>0 or (n and n.inputs['Emission Color'].is_linked): HL.append((n,n.inputs['Emission Strength'].default_value))
    def up(t):
        s=Q*fr24(t)%Q; go(G['mv'],s); spin(G['c'],s/RR); u=max(0,min(1,(fr24(t)-fr24(t1))*FPS/4)); u*=1 if not .5<u<.8 else .35
        for l in S: l.energy=1300*u
        for n,v in HL: n.inputs['Emission Strength'].default_value=v*3*u
        glow(lm,60*u); C.location.z=0 if u>0 else 60; return {'hl':(2.12,-.72,.66),'car':(0,-.8,1.2),'_k':u}
    return up
def dummy(parent):
    """crash-test பொம்மை: இடுப்பு origin"""
    y_=yellow(); k=dark(); H=empty((0,0,0),parent); T_=empty((0,0,0),H); ball(.17,(0,0,.02),y_,H,(1,1.05,.8))
    ball(.18,(0,0,.32),y_,T_,(.72,1.05,1.35)); cyl(.055,.12,(0,0,.58),k,T_); N_=empty((0,0,.62),T_); ball(.125,(.015,0,.11),y_,N_,(1.05,.88,1.15))
    for s in (-1,1):
        cyl(.045,.012,(.03,s*.108,.12),k,N_,'Y',0); ball(.07,(0,s*.22,.48),k,T_); rod((0,s*.23,.47),(.18,s*.25,.24),.045,y_,T_); ball(.05,(.18,s*.25,.24),k,T_); rod((.18,s*.25,.24),(.60,s*.15,.34),.038,y_,T_); ball(.05,(.62,s*.14,.35),y_,T_)
        rod((.02,s*.10,0),(.46,s*.12,.12),.07,y_,H); ball(.07,(.46,s*.12,.12),k,H); rod((.46,s*.12,.12),(.80,s*.12,-.16),.055,y_,H); ball(.07,(.84,s*.12,-.17),k,H,(1.5,.8,.7))
    return H,T_,N_
SX,SY,SZ=-.14,0,.50
def r_airbag(b,T):
    G=shell_scene(((3.3,-6.8,2.5),(1.02,-.02,.74),48)); G['shell'].location.z=G['glass'].location.z=G['doorL'].location.z=G['doorR'].location.z=G['hood'].location.z=60; ba=barrier(); t1=b[1]+.5; H,T_,N_=dummy(G['seat']); H.location=(SX,SY,SZ)
    bag=mat('bag',(.88,.88,.86),.75); B=ball(1,(0,0,0),bag,G['seat']); hub=Vector((.80,0,.70))
    def up(t):
        f0,f1=fr24(t),fr24(t1); u=max(0,f0-f1); s=Q*(f0%1) if u<=0 else Q*(f1%1); go(G['mv'],s); spin(G['c'],s/RR); d=2.5+(Q*(f1-f0) if f0<f1 else 0); ba.location.x=d if d<16 else 80
        sh=math.exp(-3*u)*sin(26*u) if u>0 else 0
        for g in ('under','seat'): G[g].location=(.05*sh,0,.012*sh); 
        lean=.72*ease(u,.05,.95)-.34*ease(u,1.05,2.0); T_.rotation_euler.y=lean+.01*sin(tau*f0); N_.rotation_euler.y=.35*ease(u,.1,.8)-.30*ease(u,.9,1.7); H.location.x=SX+.05*ease(u,.05,.7)
        i=ease(u,.30,.85); w=1+.05*math.exp(-3*max(0,u-.85))*sin(18*max(0,u-.85)); B.rotation_euler.y=.35; B.scale=(.21*i*w+1e-4,.36*i/w+1e-4,.35*i/w+1e-4); B.location=hub+Vector((-.22*i,0,.12*i)) if i>0 else Vector((0,0,60))
        return {'bag':(.63,-.2,.95),'dm':(SX+.1,-.1,SZ+.75),'ba':(min(d,15),-.6,.9)}
    return up
# (பெயர், வசனப் பகுதி, தொடக்க வாக்கியம், build)
SHOTS=[('hero','hero',0,r_drive(((7.7,-6.4,1.95),(.42,-.05,.60),46))),('tyre','tyre',0,r_tyre),('axle','axle',0,r_axle),('plank','plank',0,r_plank),('shake','shake',0,r_shake(False)),('spring','spring',0,r_shake(True)),
 ('block','block',0,r_block),('steer','steer',0,r_steer),('engine','engine',0,r_engine),('gear','gear',0,r_gear),('brake','brake',0,r_brake),('body','body',0,r_body),('final','final',0,r_final),('drive','final',2,r_drive(((8.7,-4.5,1.25),(.35,-.05,.62),46))),
 ('shock','shock',0,r_shock),('cool','cool',0,r_cool),('light','light',0,r_light),('airbag','airbag',0,r_airbag)]
# ஓரத்தில் வரும் அன்றாட உதாரணங்கள்
PIPS=[('p_pin','axle',2,s_pin),('p_mat','spring',2,s_mattress),('p_bar','steer',2,p_bike(1)),('p_ped','engine',2,p_bike(0)),('p_gear','gear',2,s_gear),('p_disc','brake',3,s_brake)]

def spans(tm):
    out=[]
    for i,(n,s,k,f) in enumerate(SHOTS):
        if s not in tm: continue
        nx=SHOTS[i+1] if i+1<len(SHOTS) and SHOTS[i+1][1]==s else None
        a=0 if k==0 else tm[s]['marks'][k]-.08; e=tm[s]['marks'][nx[2]]-.08 if nx else tm[s]['dur']+.3+(2.4 if n=='drive' else 0)
        out.append((n,f,[m-a for m in tm[s]['marks'][k:]],round((e-a)*FPS)))
    for n,s,k,f in PIPS:
        if s not in tm: continue
        a=tm[s]['marks'][k]; out.append((n,f,[0,-.9],round((tm[s]['dur']+.3-a)*FPS)))
    return out
def reset(name=''):
    pip=name.startswith('p_'); RZ=(PIP,PIP) if pip else RES
    bpy.ops.wm.read_factory_settings(use_empty=True); M.clear(); s=bpy.context.scene; s.render.engine='CYCLES'
    s.render.resolution_x,s.render.resolution_y=RZ; c=s.cycles; c.samples=SPP; c.use_adaptive_sampling=False; c.use_light_tree=False; c.use_fast_gi=True; c.fast_gi_method='REPLACE'; c.ao_bounces_render=1; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'
    c.denoising_quality='FAST'; c.max_bounces=3; c.diffuse_bounces=1; c.glossy_bounces=2; c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=4
    s.render.use_persistent_data=True; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - High Contrast'; s.view_settings.exposure=.12
    s.render.image_settings.file_format='PNG'; s.render.image_settings.compression=30
    if THREADS: s.render.threads_mode='FIXED'; s.render.threads=THREADS
PIP=400; RES=(720,1280); SPP=4; THREADS=0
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
        RES=(360,640); SPP=8; THREADS=1
        for a in sys.argv[4:]:
            n,t=a.split('@'); sp=[x for x in spans(tm) if x[0]==n][0]; reset(n); up=sp[1](sp[2],sp[3]/FPS); t=float(t)*sp[3]/FPS; _,an=state(up,t)
            bpy.context.scene.render.filepath=f'{out}/{n}_{a.split("@")[1]}.png'; bpy.ops.render.render(write_still=True)
    if mode=='plan':
        tot=0
        for n,f,b,N in spans(tm):
            if len(sys.argv)>4 and n not in sys.argv[4:]: continue
            reset(n if mode=='plan' else nm); up=f(b,N/FPS); fr=[state(up,i/FPS) for i in range(N)]; json.dump(fr,open(f'{out}/{n}.json','w')); u=len({x for x,_ in fr}); tot+=u; print(n,N,u,flush=True)
        print('unique',tot)
    if mode=='render':
        k,n=int(sys.argv[4]),int(sys.argv[5]); THREADS=max(1,4//n); jobs=spans(tm)
        for off in range(len(jobs)):
            nm,f,b,N=jobs[(off+k*len(jobs)//n)%len(jobs)]
            fr=json.load(open(f'{out}/{nm}.json')); os.makedirs(f'{out}/{nm}',exist_ok=True); first={}
            for i,(h,_) in enumerate(fr): first.setdefault(h,i)
            todo=[(h,i) for h,i in first.items() if not os.path.exists(f'{out}/{nm}/{h}.png')]
            if not todo: continue
            reset(n if mode=='plan' else nm); up=f(b,N/FPS); rd=bpy.context.scene.render
            bd=None if (not nm.startswith('p_') or nm=='p_mat') else region(up,list((h,i) for h,i in first.items())); base=next(iter(first))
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
