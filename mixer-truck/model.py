"""Concrete mixer truck, workshop and building site, modelled in code with bpy.
Units metres. Truck front = +X, up = +Z, ground z = 0."""
import bpy, math, random, os
import numpy as np
from mathutils import Vector, Matrix, Euler
pi=math.pi
rnd=random.Random(7)

# ---------------------------------------------------------------- materials
M={}
def nodes(name):
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; b=nt.nodes.get('Principled BSDF'); M[name]=m
    return m,nt,b
def mat(name,col,rough=.5,metal=0,noise=0,bump=0,nscale=6,coat=0,emit=None,estr=0):
    m,nt,b=nodes(name)
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    if coat: b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.06
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=estr
    if noise or bump:
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=nscale; n.inputs['Detail'].default_value=5
        tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],n.inputs['Vector'])
        if noise:
            r=nt.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value=.3; r.inputs['From Max'].default_value=.7
            r.inputs['To Min'].default_value=max(0.03,rough-noise); r.inputs['To Max'].default_value=min(1,rough+noise)
            nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Roughness'])
            mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'
            mx.inputs[6].default_value=(*[c*(1-noise*.9) for c in col],1); mx.inputs[7].default_value=(*[min(1,c*(1+noise*.5)) for c in col],1)
            nt.links.new(n.outputs[0],mx.inputs[0]); nt.links.new(mx.outputs[2],b.inputs['Base Color'])
        if bump:
            bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.02
            nt.links.new(n.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
    return m
def math_(nt,op,a,b=None,c=None):
    n=nt.nodes.new('ShaderNodeMath'); n.operation=op
    for i,v in enumerate((a,b,c)):
        if v is None: continue
        if isinstance(v,(int,float)): n.inputs[i].default_value=v
        else: nt.links.new(v,n.inputs[i])
    return n.outputs[0]
WIPES=[]
def paint(name,col,stripe=None,cut=False,primer=(.30,.31,.32)):
    """primer -> glossy paint, painted where world x > wipe value. cut: remove camera-side half (world y<c)"""
    m,nt,b=nodes(name); L=nt.links.new
    geo=nt.nodes.new('ShaderNodeNewGeometry'); sep=nt.nodes.new('ShaderNodeSeparateXYZ'); L(geo.outputs['Position'],sep.inputs[0])
    n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=5; L(geo.outputs['Position'],n.inputs['Vector'])
    w=nt.nodes.new('ShaderNodeValue'); w.outputs[0].default_value=100; WIPES.append(w)
    d=math_(nt,'SUBTRACT',sep.outputs[0],w.outputs[0]); d=math_(nt,'ADD',d,math_(nt,'MULTIPLY',n.outputs[0],.5))
    f=nt.nodes.new('ShaderNodeClamp'); L(math_(nt,'MULTIPLY',d,5),f.inputs[0]); f=f.outputs[0]
    src=nt.nodes.new('ShaderNodeRGB'); src.outputs[0].default_value=(*col,1); csock=src.outputs[0]
    if stripe:
        uv=nt.nodes.new('ShaderNodeTexCoord'); su=nt.nodes.new('ShaderNodeSeparateXYZ'); L(uv.outputs['UV'],su.inputs[0])
        p=math_(nt,'FRACT',math_(nt,'ADD',math_(nt,'MULTIPLY',su.outputs[0],2),math_(nt,'MULTIPLY',su.outputs[1],-.62)))
        s=math_(nt,'LESS_THAN',p,.3)
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; L(s,mx.inputs[0]); L(csock,mx.inputs[6]); mx.inputs[7].default_value=(*stripe,1); csock=mx.outputs[2]
    mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; L(f,mx.inputs[0]); mx.inputs[6].default_value=(*primer,1); L(csock,mx.inputs[7]); L(mx.outputs[2],b.inputs['Base Color'])
    r=nt.nodes.new('ShaderNodeMapRange'); L(f,r.inputs[0]); r.inputs['To Min'].default_value=.62; r.inputs['To Max'].default_value=.27; L(r.outputs[0],b.inputs['Roughness'])
    L(f,b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value=.05
    if cut: add_cut(m,cut)
    return m
def add_cut(m,c):
    nt=m.node_tree; L=nt.links.new; out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); b=nt.nodes['Principled BSDF']
    geo=nt.nodes.new('ShaderNodeNewGeometry'); sep=nt.nodes.new('ShaderNodeSeparateXYZ'); L(geo.outputs['Position'],sep.inputs[0])
    t=nt.nodes.new('ShaderNodeBsdfTransparent'); mx=nt.nodes.new('ShaderNodeMixShader')
    L(math_(nt,'LESS_THAN',sep.outputs[1],c),mx.inputs[0]); L(b.outputs[0],mx.inputs[1]); L(t.outputs[0],mx.inputs[2]); L(mx.outputs[0],out.inputs['Surface'])

ORANGE=(.80,.115,.006); WHITE=(.82,.82,.80)
def materials():
    mat('frame',(.035,.037,.042),.42,.3,.12,nscale=3); mat('steel',(.50,.51,.53),.36,1,.14,nscale=5)
    mat('dsteel',(.16,.165,.175),.42,.9,.14,nscale=8); mat('iron',(.12,.125,.13),.6,.7,.15,.25,nscale=18)
    mat('chrome',(.85,.86,.88),.08,1); mat('rim',(.72,.73,.75),.3,.9,.08)
    mat('rubber',(.018,.018,.019),.78,0,.12,.15,nscale=25); mat('black',(.02,.02,.022),.45,0,.05)
    mat('engine',(.05,.16,.20),.42,.35,.12,.1,nscale=9); mat('alu',(.62,.63,.64),.42,.9,.12,nscale=10)
    mat('copper',(.75,.33,.15),.35,1,.1); mat('red',(.55,.02,.015),.35,0,0,coat=.5)
    mat('lred',(.5,.01,.01),.15,0,coat=1,emit=(1,.03,.02),estr=1.2); mat('lamber',(.9,.3,.01),.15,0,coat=1,emit=(1,.35,.02),estr=1)
    mat('head',(.9,.92,.95),.08,.2,coat=1,emit=(1,.96,.88),estr=2.0)
    mat('seat',(.05,.055,.07),.8,0,.1,.2,nscale=40); mat('tank',(.10,.30,.55),.3,0,.05,coat=.6)
    mat('yellow',(.85,.50,.02),.4,0,.12,coat=.3); mat('cable',(.10,.10,.11),.4,.9)
    mat('plate',(.85,.85,.82),.4)
    mat('spark',(1,.6,.2),.5,emit=(1,.55,.18),estr=60); [setattr(M[k].cycles,'emission_sampling','NONE') for k in('spark','lred','lamber','head')]; mat('wood',(.36,.21,.10),.75,0,.35,.3,nscale=7)
    mat('blue',(.03,.10,.30),.4,0,.1,coat=.3); mat('green',(.04,.20,.10),.45,0,.1,coat=.3)
    mat('conc',(.215,.21,.198),.32,0,.18,.9,nscale=16); mat('peb',(.27,.255,.235),.45,0,.2,nscale=5)
    mat('drycon',(.46,.45,.43),.88,0,.2,.35,nscale=4); mat('blade',(.42,.40,.38),.38,1,.2,nscale=6)
    paint('cabpaint',ORANGE); paint('drumpaint',WHITE,stripe=ORANGE); paint('bodypaint',WHITE); paint('orpaint',ORANGE)
    paint('drumcut',WHITE,stripe=ORANGE,cut=-.02); mat('bladecut',(.74,.50,.26),.34,.85,.04,nscale=6); add_cut(M['bladecut'],-.2)
    m,nt,b=nodes('glass'); b.inputs['Base Color'].default_value=(.75,.84,.85,1); b.inputs['Roughness'].default_value=.02
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    # thin architectural glass: cheap and clean at low sample counts
    t=nt.nodes.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(.80,.87,.88,1); g=nt.nodes.new('ShaderNodeBsdfAnisotropic') if False else nt.nodes.new('ShaderNodeBsdfGlossy')
    g.inputs['Roughness'].default_value=.03; fr=nt.nodes.new('ShaderNodeFresnel'); fr.inputs[0].default_value=1.6; mx=nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fr.outputs[0],mx.inputs[0]); nt.links.new(t.outputs[0],mx.inputs[1]); nt.links.new(g.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],out.inputs['Surface'])
def set_wipe(v):
    for w in WIPES: w.outputs[0].default_value=v

# ---------------------------------------------------------------- geometry helpers
COL=[None]
def link(o,parent=None):
    COL[0].objects.link(o)
    if parent is not None: o.parent=parent
    return o
def empty(name,loc=(0,0,0),parent=None,rot=(0,0,0)):
    o=bpy.data.objects.new(name,None); o.location=loc; o.rotation_euler=rot; return link(o,parent)
def mesh(name,v,f,m,parent=None,loc=(0,0,0),rot=(0,0,0),smooth=40,bevel=0,solid=0,uv=None,seg=3):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,p)) for p in v],[],f)
    if uv is not None:
        l=me.uv_layers.new(name='UV'); l.data.foreach_set('uv',np.array(uv,dtype=np.float32).ravel())
    if m: me.materials.append(M[m] if isinstance(m,str) else m)
    me.validate(); o=bpy.data.objects.new(name,me); o.location=loc; o.rotation_euler=rot; link(o,parent)
    if solid: x=o.modifiers.new('s','SOLIDIFY'); x.thickness=solid; x.offset=0
    if bevel: x=o.modifiers.new('b','BEVEL'); x.width=bevel; x.segments=seg; x.limit_method='ANGLE'; x.angle_limit=.6
    if solid or bevel: bake(o)
    if smooth: sm(o,smooth)
    return o
def sm(o,a=40): o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(a))
def bake(o):
    dg=bpy.context.evaluated_depsgraph_get(); dg.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me
def boolean(o,cutters,op='DIFFERENCE'):
    import bmesh
    for x in [o]+list(cutters):
        b=bmesh.new(); b.from_mesh(x.data); bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-5); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(x.data); b.free()
    for c in cutters:
        x=o.modifiers.new('x','BOOLEAN'); x.object=c; x.operation=op; x.solver='EXACT'; bake(o)
    for c in cutters: bpy.data.objects.remove(c)
def box(size,loc,m,parent=None,bevel=.01,rot=(0,0,0)):
    x,y,z=[s/2 for s in size]
    v=[(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)]
    f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    return mesh('box',v,f,m,parent,loc,rot,bevel=min(bevel,min(size)*.45),seg=2)
def prism(prof,width,m,parent=None,loc=(0,0,0),axis='Y',bevel=0,rot=(0,0,0),seg=3):
    """extrude 2D profile. axis Y: profile in XZ; axis X: profile in YZ; axis Z: XY"""
    n=len(prof); h=width/2
    mp={'Y':lambda a,b,c:(a,c,b),'X':lambda a,b,c:(c,a,b),'Z':lambda a,b,c:(a,b,c)}[axis]
    v=[mp(a,b,-h) for a,b in prof]+[mp(a,b,h) for a,b in prof]
    f=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    o=mesh('prism',v,f,m,parent,loc,rot,smooth=0)
    import bmesh; b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(o.data); b.free()
    if bevel: x=o.modifiers.new('b','BEVEL'); x.width=bevel; x.segments=seg; x.limit_method='ANGLE'; x.angle_limit=.5; bake(o)
    sm(o); return o
def lathe(prof,m,parent=None,loc=(0,0,0),axis='Z',seg=48,a0=0,a1=2*pi,rot=(0,0,0),solid=0,smooth=35,rmod=None,flip=1):
    """prof: list of (r,z). axis picks the revolution axis."""
    full=abs(a1-a0-2*pi)<1e-6; n=len(prof); cols=seg if full else seg+1; v=[];f=[];uv=[]
    mp={'Z':lambda x,y,z:(x,y,z),'Y':lambda x,y,z:(x,flip*z,y),'X':lambda x,y,z:(flip*z,x,y)}[axis]
    for k in range(cols):
        a=a0+(a1-a0)*k/seg
        for i,(r,z) in enumerate(prof):
            if rmod: r=rmod(i,k,r)
            v.append(mp(r*math.cos(a),r*math.sin(a),z))
    for k in range(seg):
        k2=(k+1)%cols; u0=(a0+(a1-a0)*k/seg)/(2*pi); u1=(a0+(a1-a0)*(k+1)/seg)/(2*pi)
        for i in range(n-1):
            f.append((k*n+i,k2*n+i,k2*n+i+1,k*n+i+1)); uv+=[(u0,prof[i][1]),(u1,prof[i][1]),(u1,prof[i+1][1]),(u0,prof[i+1][1])]
    return mesh('lathe',v,f,m,parent,loc,rot,solid=solid,smooth=smooth,uv=uv)
def cyl(r,l,loc,m,parent=None,axis='Z',seg=32,bev=.008,rot=(0,0,0)):
    h=l/2; b=min(bev,r*.4,l*.3)
    return lathe([(1e-4,-h),(r-b,-h),(r,-h+b),(r,h-b),(r-b,h),(1e-4,h)],m,parent,loc,axis,seg,rot=rot,smooth=50)
def rod(a,b,r,m,parent=None,seg=14):
    a,b=Vector(a),Vector(b); d=b-a; o=cyl(r,d.length,(a+b)/2,m,parent,seg=seg,bev=.002)
    o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); return o
def tube(pts,r,m,parent=None,res=8,cyclic=False):
    c=bpy.data.curves.new('tube','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=4; c.resolution_u=res; c.use_fill_caps=True
    s=c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1); s.use_cyclic_u=cyclic
    for p,q in zip(s.bezier_points,pts): p.co=q; p.handle_left_type=p.handle_right_type='AUTO'
    c.materials.append(M[m]); o=bpy.data.objects.new('tube',c); link(o,parent)
    bake(o) if False else None
    return o
def rrect(w,h,r,n=5):
    p=[]
    for cx,cy,a in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,pi/2),(-w/2+r,-h/2+r,pi),(w/2-r,-h/2+r,1.5*pi)):
        for i in range(n+1): t=a+pi/2*i/n; p.append((cx+r*math.cos(t),cy+r*math.sin(t)))
    return p
def bolts(pts,axis,r,parent,m='steel'):
    for p in pts: cyl(r,r*1.1,p,m,parent,axis,seg=6,bev=.002)

# ---------------------------------------------------------------- truck
AX=[2.95,-1.2,-2.55]; WR=.52
DX,DZ=1.30,2.05; TILT=math.radians(12)
def dpt(s,down=0,y=0):
    """world point at drum axis position s, offset"""
    d=Vector((-math.cos(TILT),0,math.sin(TILT))); dn=Vector((-math.sin(TILT),0,-math.cos(TILT)))
    return Vector((DX,0,DZ))+d*s+dn*down+Vector((0,y,0))
PROF=[(0,.40),(.03,.58),(.10,.68),(1.12,1.12),(1.25,1.155),(1.38,1.165),(2.25,1.165),(2.40,1.15),(2.55,1.11),(4.45,.60),(4.58,.575),(4.64,.60)]
def rad(s): return float(np.interp(s,[p[0] for p in PROF],[p[1] for p in PROF]))

def wheel(name,loc,parent,side,front):
    e=empty(name,loc,parent); R=WR; w=.29
    tp=[(.29,-w*.42),(.33,-w*.5),(.42,-w*.53),(.485,-w*.49),(R-.004,-w*.42)]
    for g in(-.22,0,.22): tp+=[(R,w*(g-.07)),(R-.022,w*(g-.05)),(R-.022,w*(g+.05)),(R,w*(g+.07))]
    tp+=[(R-.004,w*.42),(.485,w*.49),(.42,w*.53),(.33,w*.5),(.29,w*.42)]
    nt=len(tp)
    rm=lambda i,k,r: r-.016 if (i in(3,4,5,nt-4,nt-5,nt-6) and k%4==0) else r
    lathe(tp,'rubber',e,axis='Y',seg=200,flip=side,rmod=rm,smooth=28)
    lathe([(.30,-w*.44),(.31,-w*.47),(.285,-w*.4),(.265,-w*.2),(.265,w*.25),(.285,w*.42),(.312,w*.49),(.305,w*.45)],'rim',e,axis='Y',seg=64,flip=side)
    z=.085 if front else -.035
    lathe([(.27,z-.03),(.25,z-.005),(.20,z+.0),(.165,z+(.045 if front else -.0)),(.10,z+(.05 if front else 0)),(.0001,z+.05)],'rim',e,axis='Y',seg=64,flip=side)
    for i in range(10):
        a=2*pi*i/10; o=cyl(.021,.012,(.226*math.cos(a),side*(z-.004+.002),.226*math.sin(a)),'black',e,'Y',seg=16,bev=.001)
        a+=pi/10; hz=z+(.05 if front else .008); cyl(.0125,.03,(.135*math.cos(a),side*hz,.135*math.sin(a)),'chrome',e,'Y',seg=6,bev=.002)
    l=.05 if front else .16
    lathe([(.095,z),(.092,z+l),(.075,z+l+.02),(1e-4,z+l+.025)],'dsteel',e,axis='Y',seg=32,flip=side)
    return e

def leaf(parent,x,y,half,z,n=7):
    for i in range(n):
        L=half*(1-i*.115); t=.014; N=10; top=[];bot=[]
        for k in range(N+1):
            q=-L+2*L*k/N; zz=z+.13*(q/half)**2-i*(t+.002); top.append((x+q,zz)); bot.append((x+q,zz-t))
        prism(top+bot[::-1],.085,'dsteel',parent,(0,y,0))
    for s in(-.06,.06):
        tube([(x+s,y-.055,z+.03),(x+s,y-.055,z-.17)],.010,'steel',parent); tube([(x+s,y+.055,z+.03),(x+s,y+.055,z-.17)],.010,'steel',parent)
    box((.2,.13,.03),(x,y,z+.03),'iron',parent,.005)
    for s in(-1,1): cyl(.035,.11,(x+s*half,y,z+.125),'steel',parent,'Y',seg=20); box((.09,.05,.16),(x+s*half,y,z+.2),'iron',parent,.01)

def truck():
    T=empty('truck'); P={'root':T}
    # chassis -------------------------------------------------
    for nm,sd in(('railL',1),('railR',-1)):
        e=empty(nm,(0,0,0),T); P[nm]=e; h=.13; t=.009
        prof=[(0,-h),(-.085,-h),(-.085,-h+t),(-t,-h+t),(-t,h-t),(-.085,h-t),(-.085,h),(0,h)]
        o=prism([(a*sd,b) for a,b in prof],7.55,'frame',e,(.175,sd*.44,.95),axis='X',bevel=.004,seg=2)
        bolts([(-3.4+.21*i,sd*.445,.95+(.07 if i%2 else -.07)) for i in range(35)],'Y',.011,e)
    for i,x in enumerate((-3.5,-2.9,-1.88,-.6,.45,1.3,2.0,3.85)):
        e=empty(f'cross{i}',(x,0,.95),T); P[f'cross{i}']=e
        prism([(-.05,-.09),(.05,-.09),(.05,-.08),(-.04,-.08),(-.04,.08),(.05,.08),(.05,.09),(-.05,.09)],.858,'frame',e,bevel=.003,seg=2)
        for s in(-1,1): box((.16,.01,.2),(0,s*.424,0),'dsteel',e,.003); bolts([(a,s*.418,b) for a in(-.06,.06) for b in(-.07,.07)],'Y',.012,e)
    # axles ---------------------------------------------------
    for i,x in enumerate(AX):
        e=empty(f'axle{i}',(0,0,0),T); P[f'axle{i}']=e
        if i==0:
            prism([(-.95,.03),(-.6,-.04),(.6,-.04),(.95,.03),(.95,.11),(.6,.05),(-.6,.05),(-.95,.11)],.10,'iron',e,(x,0,WR-.02),axis='X',bevel=.012)
            for s in(-1,1): cyl(.05,.26,(x,s*.93,WR+.02),'steel',e); cyl(.075,.2,(x,s*1.0,WR),'dsteel',e,'Y'); leaf(e,x,s*.44,.72,.63+.02)
            tube([(x-.2,-.9,.5),(x-.2,.9,.5)],.02,'steel',e)
        else:
            cyl(.075,1.9,(x,0,WR),'iron',e,'Y')
            lathe([(1e-4,-.2),(.1,-.2),(.17,-.14),(.225,-.05),(.235,.02),(.2,.11),(.12,.15),(1e-4,.15)],'iron',e,(x,0,WR),'X',40)
            cyl(.08,.18,(x+.25,0,WR+.04),'iron',e,'X')
            bolts([(x+.10,.21*math.cos(a),WR+.21*math.sin(a)) for a in np.linspace(0,2*pi,13)[:-1]],'X',.012,e)
            for s in(-1,1): cyl(.19,.1,(x,s*.70,WR),'dsteel',e,'Y'); leaf(e,x,s*.50,.52,.69)
            for s in(-1,1): cyl(.07,.16,(x-.22,s*.3,WR+.12),'black',e,'X')
        for s in(-1,1): rod((x+.12,s*.38,.6),(x+.2,s*.40,1.0),.028,'yellow',e); rod((x+.12,s*.38,.55),(x+.16,s*.39,.8),.018,'chrome',e)
    # wheels --------------------------------------------------
    k=0
    for i,x in enumerate(AX):
        for s in(-1,1):
            for y in((1.06,) if i==0 else (.77,1.09)):
                P[f'wheel{k}']=wheel(f'wheel{k}',(x,s*y,WR),T,s if (i==0 or y>1) else -s,i==0); P[f'wheel{k}']['side']=s; k+=1
    # engine --------------------------------------------------
    e=empty('engine',(0,0,0),T); P['engine']=e
    box((1.05,.46,.42),(2.75,0,1.08),'engine',e,.03); box((1.02,.34,.20),(2.75,0,1.36),'alu',e,.02); box((.98,.24,.10),(2.75,0,1.49),'engine',e,.035)
    box((.8,.3,.2),(2.72,0,.80),'black',e,.04)
    for i in range(6):
        x=2.35+.16*i; cyl(.032,.05,(x,0,1.555),'alu',e); tube([(x,.02,1.5),(x,-.16,1.52),(x,-.26,1.35)],.010,'steel',e)
        tube([(x,.17,1.36),(x,.27,1.38),(x-.02,.31,1.32)],.026,'iron',e)
        box((.012,.47,.36),(x+.08,0,1.08),'engine',e,.004)
    tube([(2.33,.31,1.32),(3.13,.31,1.32)],.042,'iron',e)
    lathe([(.05,-.09),(.13,-.08),(.15,-.03),(.13,.02),(.06,.05),(.06,.1)],'iron',e,(2.6,.36,1.52),'X',32); lathe([(.05,.0),(.12,.01),(.14,.05),(.12,.1),(.06,.12),(.055,.18)],'alu',e,(2.7,.36,1.52),'X',32)
    tube([(2.6,.36,1.42),(2.6,.32,1.36)],.04,'iron',e)
    for z,r,y in((1.1,.13,0),(1.35,.07,-.1),(.95,.06,.14),(1.3,.055,.14)): lathe([(1e-4,0),(r,0),(r,.012),(r-.015,.022),(r,.034),(r,.046),(1e-4,.046)],'dsteel',e,(3.28,y,z),'X',36)
    tube([(3.305,.13,1.1),(3.305,-.02,.9),(3.305,-.13,1.1),(3.305,-.16,1.37),(3.305,.0,1.37),(3.305,.18,1.33)],.012,'rubber',e,cyclic=True)
    for i in range(9): a=2*pi*i/9; box((.02,.09,.27),(3.42,-.17*math.sin(a),1.12+.17*math.cos(a)),'black',e,.005,rot=(a,.0,.45))
    cyl(.05,.12,(3.40,0,1.12),'black',e,'X')
    box((.07,.86,.78),(3.62,0,1.22),'black',e,.01); 
    for i in range(24): box((.075,.8,.008),(3.622,0,.87+i*.03),'alu',e,.001)
    tube([(3.6,-.3,1.6),(3.4,-.25,1.66),(3.2,-.1,1.5)],.032,'rubber',e); tube([(3.6,.3,.88),(3.4,.28,.85),(3.2,.15,.95)],.032,'rubber',e)
    for i in range(2): cyl(.055,.2,(2.5+.2*i,-.31,1.05),'plate' if i else 'yellow',e)
    box((.22,.14,.14),(3.0,-.3,1.0),'alu',e,.03)
    # gearbox + shafts
    g=empty('gearbox',(0,0,0),T); P['gearbox']=g
    lathe([(1e-4,0),(.24,0),(.25,-.06),(.19,-.2),(.17,-.24),(.175,-.62),(.12,-.70),(.08,-.72),(.08,-.8),(1e-4,-.8)],'alu',g,(2.22,0,1.02),'X',40)
    for i in range(8): a=2*pi*i/8; box((.36,.012,.03),(1.8,.18*math.cos(a),1.02+.18*math.sin(a)),'alu',g,.003,rot=(a,0,0))
    rod((1.45,0,1.0),(AX[1]+.36,0,.60),.05,'steel',g,24); rod((AX[1]-.18,0,.55),(AX[2]+.34,0,.56),.045,'steel',g,24)
    for p in((1.4,0,.99),(AX[1]+.38,0,.6),(AX[1]-.2,0,.55),(AX[2]+.36,0,.56)): cyl(.075,.1,p,'iron',g,'X')
    # exhaust, fuel, battery (side equipment)
    q=empty('side',(0,0,0),T); P['side']=q
    cyl(.30,1.05,(.95,-.86,.80),'alu',q,'X',48,.03)
    for d in(-.3,.3): lathe([(.306,-.03),(.312,-.03),(.312,.03),(.306,.03)],'dsteel',q,(.95+d,-.86,.80),'X',48)
    cyl(.06,.05,(1.2,-.86,1.11),'black',q)
    box((.65,.5,.46),(1.05,.82,.82),'black',q,.03); box((.60,.02,.38),(1.05,1.08,.82),'dsteel',q,.008)
    for i in range(2): cyl(.13,.75,(.15,.62+.28*i,.80),'frame',q,'X',32,.05)
    for s in(-1,1):
        for z in(.55,.80): box((1.0 if s>0 else .95,.03,.11),(-.05 if s<0 else -.05,s*1.17,z),'alu',q,.01)
    # fenders
    fe=empty('fender',(0,0,0),T); P['fender']=fe
    for s in(-1,1):
        pts=[]; R=.63
        for a in np.linspace(math.radians(5),math.radians(90),10): pts.append((AX[1]+R*math.cos(a),WR+R*math.sin(a)))
        for a in np.linspace(math.radians(90),math.radians(175),10): pts.append((AX[2]+R*math.cos(a),WR+R*math.sin(a)))
        prism(pts+[( (x-AX[1])*.975+AX[1] if x>AX[1] else ((x-AX[2])*.975+AX[2] if x<AX[2] else x),z-.014) for x,z in pts[::-1]],.66,'bodypaint',fe,(0,s*.95,0),bevel=.004,seg=1)
        box((.02,.6,.38),(AX[2]-.66,s*.95,.42),'rubber',fe,.004)
    # rear lights / bumper
    box((.10,2.3,.13),(-3.62,0,.70),'frame',fe,.012)
    for s in(-1,1):
        box((.07,.1,.18),(-3.6,s*.40,.8),'frame',fe,.01)
        for j,mm in enumerate(('lred','lamber','lred')): box((.03,.12,.09),(-3.68,s*(.70+.14*j),.70),mm,fe,.012)
    box((.015,.5,.11),(-3.68,0,.70),'plate',fe,.004)
    # cab -----------------------------------------------------
    P['cab']=cab(T)
    # stands --------------------------------------------------
    fs=empty('fstand',(0,0,0),T); P['fstand']=fs
    for s in(-1,1):
        box((.62,.09,.05),(1.42,s*.42,1.105),'orpaint',fs,.008)
        prism([(1.14,1.13),(1.70,1.13),(1.62,1.80),(1.40,1.80)],.02,'orpaint',fs,(0,s*.40,0),bevel=.004,seg=1)
        for x in(1.15,1.69): rod((x,s*.41,1.13),(1.42+(x-1.42)*.4,s*.40,1.8),.03,'orpaint',fs)
        bolts([(1.2+.11*i,s*.42,1.14) for i in range(5)],'Z',.014,fs)
    box((.30,.86,.05),(1.51,0,1.80),'orpaint',fs,.008); box((.10,.6,.35),(1.45,0,1.5),'orpaint',fs,.01)
    mo=empty('motor',(DX,0,DZ),T,(0,-(pi/2-TILT),0)); P['motor']=mo
    lathe([(1e-4,.0),(.36,.0),(.36,-.05),(.29,-.07),(.29,-.24),(.24,-.28),(.24,-.38),(.15,-.42),(.15,-.60),(.12,-.64),(1e-4,-.64)],'engine',mo,seg=48)
    bolts([(.325*math.cos(a),.325*math.sin(a),-.06) for a in np.linspace(0,2*pi,17)[:-1]],'Z',.018,mo)
    for i in range(14): a=2*pi*i/14; box((.03,.012,.15),(.295*math.cos(a),.295*math.sin(a),-.155),'engine',mo,.003,rot=(0,0,a))
    for s in(-1,1): tube([(-.05,s*.13,-.5),(-.25,s*.25,-.45),(-.55,s*.3,-.35),(-.95,s*.28,-.45)],.024,'rubber',mo); cyl(.036,.06,(-.05,s*.14,-.5),'chrome',mo,'Y')
    rs=empty('rstand',(0,0,0),T); P['rstand']=rs
    c=dpt(3.85,.84+.02); zt=c.z-.26; xt=c.x
    for s in(-1,1):
        box((.75,.10,.05),(xt,s*.42,1.105),'orpaint',rs,.008)
        for x in(-.32,.32): rod((xt+x,s*.42,1.12),(xt+x*.35,s*.55,zt),.045,'orpaint',rs)
        prism([(xt-.25,1.13),(xt+.25,1.13),(xt+.10,zt),(xt-.10,zt)],.016,'orpaint',rs,(0,s*.47,0),rot=(0,0,0))
        bolts([(xt-.3+.12*i,s*.42,1.14) for i in range(6)],'Z',.014,rs)
    box((.30,1.35,.08),(xt,0,zt),'orpaint',rs,.012); rod((xt,-.42,1.2),(xt,.5,zt),.03,'orpaint',rs); rod((xt,.42,1.2),(xt,-.5,zt),.03,'orpaint',rs)
    # roller pair, in drum frame (local -X = down)
    for n,s in(('rollL',1),('rollR',-1)):
        a=math.radians(33); R=.84+.13
        f=empty(n+'f',(DX,0,DZ),T,(0,-(pi/2-TILT),0)); P[n+'f']=f
        r=empty(n,(-R*math.cos(a),s*R*math.sin(a),3.85),f); P[n]=r
        lathe([(1e-4,-.09),(.12,-.09),(.13,-.08),(.13,.08),(.12,.09),(1e-4,.09)],'steel',r,seg=40)
        for i in range(5): b=2*pi*i/5; cyl(.018,.2,(.075*math.cos(b),.075*math.sin(b),0),'dsteel',r)
        cyl(.04,.34,(-R*math.cos(a),s*R*math.sin(a),3.85),'dsteel',f)
        for d in(-.13,.13): box((.26,.10,.05),(-R*math.cos(a)-.06,s*R*math.sin(a),3.85+d),'orpaint',f,.01)
    # drum ----------------------------------------------------
    dt=empty('drumtilt',(DX,0,DZ),T,(0,-(pi/2-TILT),0)); P['drum']=dt
    ds=empty('drumspin',(0,0,0),dt); P['spin']=ds
    pr=[(r,s) for s,r in PROF]; fine=[]
    for (r0,s0),(r1,s1) in zip(pr,pr[1:]):
        k=max(1,int((s1-s0)/.12)); fine+=[(r0+(r1-r0)*j/k,s0+(s1-s0)*j/k) for j in range(k)]
    fine.append(pr[-1])
    P['shells']=[]
    for n,a in(('shellA',0),('shellB',pi)):
        e=empty(n,(0,0,0),ds); P[n]=e
        P['shells'].append(lathe(fine,'drumpaint',e,seg=64,a0=a,a1=a+pi,solid=.022,smooth=30)); me=P['shells'][-1].data; me.materials.append(M['blade'])
        for q in me.polygons: q.material_index=int(q.normal.x*q.center.x+q.normal.y*q.center.y<-1e-4)
        P['shells'].append(lathe([(.565,3.77),(.78,3.77),(.84,3.79),(.84,3.91),(.78,3.93),(.57,3.93)],'steel',e,seg=64,a0=a,a1=a+pi))
        for s0 in(1.24,2.42): P['shells'].append(lathe([(rad(s0)+.010,s0-.02),(rad(s0)+.019,s0),(rad(s0)+.010,s0+.02)],'drumpaint',e,seg=64,a0=a,a1=a+pi))
    fp=lathe([(1e-4,-.005),(.36,-.005),(.42,.01),(.42,.03),(1e-4,.03)],'dsteel',ds,seg=48); P['fplate']=fp
    # manhole
    mh=P['mh']=empty('mh',(0,0,0),P['shellA']); s=1.8
    lathe([(1e-4,.03),(.17,.03),(.20,.022),(.20,-.01)],'bodypaint',mh,(0,1.165,s),'Y',36); 
    bolts([(.17*math.cos(a),1.20,s+.17*math.sin(a)) for a in np.linspace(0,2*pi,9)[:-1]],'Y',.014,mh)
    P['blades']=blades(ds,'blade')
    # hopper & chute ------------------------------------------
    h=empty('hopper',(0,0,0),T); P['hopper']=h
    def ring(cx,cz,w,d): return [(cx+a*w/2,b*d/2,cz) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
    v=ring(-3.72,3.98,1.0,1.15)+ring(-3.66,3.62,.85,.95)+ring(-3.36,3.20,.42,.52)+ring(-3.22,3.02,.36,.46)
    f=[(k*4+i,k*4+(i+1)%4,k*4+4+(i+1)%4,k*4+4+i) for k in range(3) for i in range(4)]
    mesh('hopper',v,f,'orpaint',h,solid=.014,smooth=0)
    for a,b in zip(v[:4],v[1:4]+v[:1]): rod(a,b,.022,'orpaint',h)
    for s in(-1,1):
        rod((-3.45,s*.44,1.0),(-3.52,s*.66,3.1),.038,'orpaint',h); rod((-3.52,s*.66,3.1),(-3.74,s*.52,3.68),.03,'orpaint',h); rod((-3.5,s*.62,2.7),(-2.55,s*.5,2.0),.028,'orpaint',h)
    rod((-3.52,-.66,3.1),(-3.52,-.45,3.1),.03,'orpaint',h); rod((-3.52,.66,3.1),(-3.52,.45,3.1),.03,'orpaint',h)
    ch=empty('chute',(0,0,0),T); P['chute']=ch
    # collector V below the mouth
    v=ring(-3.42,2.60,.55,1.15)+ring(-3.55,2.18,.30,.40); mesh('coll',v,[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4) if i!=1],'orpaint',ch,solid=.014,smooth=0)
    sw=empty('swing',(-3.55,0,2.12),ch,(0,0,math.radians(18))); P['swing']=sw   # +: tail moves to -Y (camera)
    L=1.95; sl=math.radians(29); N=14; v=[];f=[]
    for j in range(2):
        for i in range(N+1):
            a=pi*1.0*i/N; r=.215-.02*j; y=-r*math.cos(a)*1.0; z=-r*math.sin(a); d=(.16-L*j)
            v.append((d*math.cos(sl)+z*math.sin(sl)*-1*-1*0+ (z*-math.sin(sl)),y,d*math.sin(sl)+z*math.cos(sl)))
    f=[(i,i+1,N+2+i,N+1+i) for i in range(N)]; mesh('chute',v,f,'orpaint',sw,solid=.014,smooth=50)
    for d in(.1,-.6,-1.25,-1.9):
        tube([((d)*math.cos(sl)+.23*math.sin(a)*math.sin(sl),-.23*math.cos(a),d*math.sin(sl)-.23*math.sin(a)*math.cos(sl)) for a in np.linspace(0,pi,9)],.013,'orpaint',sw)
    for s in(-1,1): rod((.14*math.cos(sl),s*.215,.14*math.sin(sl)),(-L*math.cos(sl),s*.205,-L*math.sin(sl)),.014,'orpaint',sw)
    rod((.06,0,-.95),(-1.0,0,-.80),.03,'chrome',sw); rod((.06,0,-.95),(-.5,0,-.87),.045,'orpaint',sw); cyl(.05,1.0,(.08,0,-.65),'dsteel',sw)
    # tank, ladder --------------------------------------------
    w=empty('tank',(0,0,0),T); P['tank']=w
    cyl(.25,1.75,(1.72,0,2.98),'tank',w,'Y',56,.05)
    for s in(-.5,.5): lathe([(.252,-.03),(.262,-.03),(.262,.03),(.252,.03)],'steel',w,(1.72,s,2.98),'Y',48); rod((1.72,s,2.74),(1.6,s*.8,1.82),.028,'orpaint',w); box((.3,.07,.04),(1.72,s,2.73),'orpaint',w,.008)
    cyl(.05,.05,(1.72,.3,3.24),'black',w); tube([(1.72,-.7,2.74),(1.75,-.75,2.4),(1.7,-.7,1.6),(1.4,-.55,1.25)],.018,'blue',w); cyl(.018,.4,(1.985,-.75,2.98),'glass',w)
    ld=empty('ladder',(0,0,0),T); P['ladder']=ld
    for x in(-3.55,-3.18): rod((x,-1.02,.72),(x,-1.0,3.0),.02,'orpaint',ld); tube([(x,-1.0,3.0),(x,-.98,3.75),(x,-.75,3.85)],.018,'orpaint',ld)
    for i in range(9): rod((-3.55,-1.02,.85+.27*i),(-3.18,-1.02,.85+.27*i),.015,'steel',ld)
    box((.55,.34,.03),(-3.37,-.80,2.98),'dsteel',ld,.005)
    for z in(1.6,2.9): rod((-3.5,-1.0,z),(-3.5,-.60,z),.018,'orpaint',ld)
    rod((-3.5,-1.0,1.0),(-3.45,-.45,1.0),.022,'orpaint',ld)
    return P

def blades(parent,m):
    v=[];f=[];N=220; TURN=3.0
    for b in range(2):
        o=len(v)
        for i in range(N+1):
            s=.15+(4.42-.15)*i/N; a=2*pi*TURN*i/N+b*pi; R=rad(s)-.014; q=R*(.50 if s<3.4 else .50+.1*(s-3.4))
            q=max(q,R-.52)
            for r in(R,q+.02,q): v.append((r*math.cos(a),r*math.sin(a),s+(.03 if r==q else 0)))
        for i in range(N):
            for j in range(2): k=o+i*3+j; f.append((k,k+1,k+4,k+3))
    return mesh('blades',v,f,m,parent,solid=.016,smooth=50)

def cab(T):
    e=empty('cab',(0,0,0),T); W=2.36
    prof=[(2.16,.98),(2.16,2.80),(2.32,2.98),(3.50,3.02),(3.72,2.94),(4.10,1.98),(4.17,1.80),(4.20,.98)]
    body=prism(prof,W,'cabpaint',e,bevel=.055,seg=4)
    inn=[(2.22,1.2),(2.22,2.78),(2.34,2.92),(3.48,2.95),(3.66,2.88),(4.03,1.96),(4.10,1.78),(4.12,1.2)]
    cut=[prism(inn,W-.12,None,None,bevel=.02,seg=2)]
    # wheel arches
    for s in(-1,1): cut.append(cyl(.66,.55,(AX[0],s*1.05,WR),None,None,'Y',64)); 
    cut.append(box((3,.9,.6),(3,0,.9),None,None,0)) # frame/engine tunnel
    # windows: side, front, rear
    sw=[(2.95,1.98),(2.95,2.76),(3.55,2.78),(3.90,1.98)]
    cut.append(prism(sw,3,None,None,bevel=.05,seg=4))
    n=Vector((.93,0,.37)).normalized(); mid=Vector((3.915,0,2.46))
    fw=prism(rrect(2.04,.80,.10),.35,None,None,axis='Z'); R=Matrix((Vector((0,1,0)),Vector((-n.z,0,n.x)),n)).transposed(); fw.matrix_world=Matrix.Translation(mid)@R.to_4x4(); cut.append(fw)
    cut.append(prism([(-.7,2.0),(.7,2.0),(.7,2.6),(-.7,2.6)],.4,None,None,(2.15,0,0),axis='X',bevel=.05))
    # door seam grooves
    door=[(2.80,1.24),(2.80,2.86),(3.60,2.88),(3.99,1.95),(4.0,1.62),(3.70,1.24)]
    for s in(-1,1):
        a=prism(door,.06,None,None,(0,s*W/2,0),bevel=.05); c=Vector((3.35,0,2.0)); 
        b=prism([(c.x+(x-c.x)*.982,c.z+(z-c.z)*.99) for x,z in door],.2,None,None,(0,s*W/2,0),bevel=.05); boolean(a,[b]); cut.append(a)
    bpy.context.view_layer.update(); boolean(body,cut); sm(body,35)
    # glass
    for s in(-1,1): prism([(x+(3.3-x)*-.01,z) for x,z in sw],.008,'glass',e,(0,s*(W/2-.03),0))
    g=prism(rrect(2.06,.82,.1),.008,'glass',e,axis='Z'); g.matrix_basis=Matrix.Translation(mid-n*.03)@R.to_4x4()
    g=prism([(-.7,2.0),(.7,2.0),(.7,2.6),(-.7,2.6)],.008,'glass',e,(2.19,0,0),axis='X')
    # seals
    def seal(pts,r=.013): tube(pts,r,'rubber',e,cyclic=True,res=3)
    seal([mid+R@Vector((x,y,.012)) for x,y in rrect(2.04,.80,.1)],.014)
    # front face: grille panel, slats, lamps, bumper
    box((.05,1.75,.60),(4.185,0,1.40),'black',e,.03)
    for i in range(5): box((.05,1.62,.05),(4.215,0,1.20+.10*i),'cabpaint' if i in(1,3) else 'chrome',e,.014)
    box((.03,2.0,.16),(4.175,0,1.86),'black',e,.02)
    b=prism([(3.72,.44),(4.27,.44),(4.33,.52),(4.33,.94),(4.27,1.0),(3.72,1.0)],W+.04,'cabpaint',e,bevel=.03)
    arch=[cyl(.70,.5,(AX[0],s*1.05,WR),None,None,'Y',64) for s in(-1,1)]+[box((.6,1.7,.7),(3.85,0,.75),None,None,0)]
    bpy.context.view_layer.update(); boolean(b,arch); sm(b,35)
    box((.03,1.0,.16),(4.33,0,.60),'black',e,.01); box((.012,.5,.11),(4.345,0,.78),'plate',e,.003)
    for s in(-1,1):
        box((.05,.42,.21),(4.325,s*.88,.76),'black',e,.03)
        for y in(.80,.96): lathe([(1e-4,.0),(.05,.002),(.068,.014),(.076,.02),(.082,.012),(.082,-.01)],'chrome',e,(4.345,s*y,.77),'X',32); lathe([(1e-4,.026),(.035,.022),(.062,.012)],'head',e,(4.350,s*y,.77),'X',32)
        box((.04,.09,.13),(4.33,s*1.13,.77),'lamber',e,.015)
        # steps, handles, mirrors
        for z in(.55,.84): box((.40,.10,.04),(3.86 if False else 2.32+.0,s*1.13,z),'dsteel',e,.008)
        box((.34,.06,.55),(2.32,s*1.08,.72),'black',e,.01)
        tube([(2.72,s*1.20,1.45),(2.70,s*1.25,1.52),(2.70,s*1.25,2.3),(2.72,s*1.20,2.38)],.014,'chrome',e)
        box((.17,.035,.045),(2.93,s*1.19,1.78),'black',e,.012)
        tube([(3.78,s*1.17,2.72),(3.98,s*1.36,2.74),(4.0,s*1.40,2.5)],.014,'black',e); tube([(3.95,s*1.17,2.05),(4.02,s*1.36,2.02),(4.0,s*1.40,2.2)],.014,'black',e)
        box((.10,.21,.42),(4.0,s*1.40,2.42),'black',e,.035); box((.004,.17,.36),(3.949,s*1.40,2.43),'chrome',e,.001)
        # wheel-arch lip
        tube([(AX[0]+.665*math.cos(a),s*1.185,WR+.665*math.sin(a)) for a in np.linspace(math.radians(42),math.radians(138),12)],.018,'black',e)
        # wipers
        a0=mid+R@Vector((s*.15,-.40,.03)); a1=mid+R@Vector((s*.15+.55,-.12,.03)); rod(a0,a1,.008,'black',e); rod(a1+Vector((0,-.28,-.05)),a1+Vector((0,.22,.05)),.009,'rubber',e)
    # sun visor, roof beacons, air horns
    prism([(3.70,2.98),(3.98,2.93),(3.99,2.955),(3.71,3.01)],2.1,'black',e,bevel=.006)
    for s in(-1,1):
        cyl(.075,.03,(3.15,s*.85,3.02),'black',e); lathe([(.062,.0),(.062,.09),(.045,.12),(1e-4,.125)],'lamber',e,(3.15,s*.85,3.035),seg=28)
        lathe([(.02,-.35),(.022,.0),(.05,.13),(.07,.17)],'chrome',e,(3.25,s*.22,3.09),'X',28)
    for y in(-.6,-.3,0,.3,.6): box((.05,.10,.03),(3.62,y,3.01),'lamber',e,.01)
    # interior
    box((1.8,2.2,.04),(3.15,0,1.235),'black',e,0); box((1.0,.7,.38),(2.85,0,1.42),'black',e,.06)
    prism([(3.72,1.5),(3.70,1.88),(3.78,1.96),(4.04,1.93),(4.1,1.5)],2.2,'black',e,bevel=.03)
    for s in(-1,1):
        box((.52,.52,.16),(2.85,s*.62,1.60),'seat',e,.05); box((.15,.50,.70),(2.60,s*.62,1.98),'seat',e,.055,rot=(0,-.15,0)); box((.11,.28,.20),(2.53,s*.62,2.43),'seat',e,.045,rot=(0,-.15,0)); box((.4,.4,.3),(2.85,s*.62,1.38),'black',e,.02)
    st=empty('st',(3.52,-.62,2.02),e,(0,-.75,0)); tube([(.225*math.cos(a),.225*math.sin(a),0) for a in np.linspace(0,2*pi,13)[:-1]],.017,'black',st,cyclic=True); cyl(.05,.04,(0,0,-.01),'black',st)
    for a in(0,2.1,4.2): rod((0,0,-.01),(.22*math.cos(a),.22*math.sin(a),0),.013,'dsteel',st)
    rod((3.52,-.62,2.02),(3.8,-.62,1.7),.03,'black',e)
    return e

# ---------------------------------------------------------------- crane rig
def rig(name,anchors,apex):
    e=empty(name); 
    for a in anchors: rod(a,apex,.014,'cable',e); cyl(.03,.05,a,'yellow',e,'Y')
    x,y,z=apex
    tube([(x,y,z+.02),(x+.09,y,z-.02),(x+.07,y,z+.12),(x,y,z+.17),(x,y,z+.25)],.028,'steel',e)
    box((.22,.30,.42),(x,y,z+.45),'yellow',e,.04)
    for s in(-1,1): cyl(.17,.04,(x,y+s*.13,z+.50),'dsteel',e,'Y'); rod((x,y+s*.06,z+.6),(x,y+s*.06,z+12),.011,'cable',e)
    return e

# ---------------------------------------------------------------- workshop
def light(kind,loc,target,energy,size=1,col=(1,1,1),sy=None):
    l=bpy.data.lights.new('l',kind); l.energy=energy; l.color=col
    if kind=='AREA': l.shape='RECTANGLE'; l.size=size; l.size_y=sy or size
    elif kind=='SUN': l.angle=size
    else: l.shadow_soft_size=size
    o=bpy.data.objects.new('l',l); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); link(o); o.visible_camera=False; return o
def floor_mat():
    m,nt,b=nodes('floor'); L=nt.links.new; tc=nt.nodes.new('ShaderNodeNewGeometry')
    a=nt.nodes.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value=.55; a.inputs['Detail'].default_value=8; a.inputs['Roughness'].default_value=.65; L(tc.outputs['Position'],a.inputs['Vector'])
    c=nt.nodes.new('ShaderNodeValToRGB'); c.color_ramp.elements[0].position=.32; c.color_ramp.elements[1].position=.7; c.color_ramp.elements[0].color=(.05,.051,.054,1); c.color_ramp.elements[1].color=(.155,.153,.148,1); L(a.outputs[0],c.inputs[0])
    sep=nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Position'],sep.inputs[0])
    j=[]
    for k in(0,1): j.append(math_(nt,'LESS_THAN',math_(nt,'ABSOLUTE',math_(nt,'SUBTRACT',math_(nt,'FRACT',math_(nt,'ADD',math_(nt,'DIVIDE',sep.outputs[k],4),.37)),.5)),.0022))
    jj=math_(nt,'MAXIMUM',*j); mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; L(jj,mx.inputs[0]); L(c.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(.03,.03,.03,1); L(mx.outputs[2],b.inputs['Base Color'])
    r=nt.nodes.new('ShaderNodeMapRange'); L(a.outputs[0],r.inputs[0]); r.inputs['From Min'].default_value=.3; r.inputs['From Max'].default_value=.7; r.inputs['To Min'].default_value=.18; r.inputs['To Max'].default_value=.5; L(r.outputs[0],b.inputs['Roughness'])
def wall_mat():
    m,nt,b=nodes('wall'); L=nt.links.new; tc=nt.nodes.new('ShaderNodeNewGeometry'); sep=nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Position'],sep.inputs[0])
    h=math_(nt,'SINE',math_(nt,'MULTIPLY',math_(nt,'ADD',sep.outputs[0],sep.outputs[1]),24)); bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value=.03; L(h,bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    b.inputs['Base Color'].default_value=(.13,.175,.21,1); b.inputs['Roughness'].default_value=.45; b.inputs['Metallic'].default_value=.3
def workshop():
    floor_mat(); wall_mat(); mat('lamp',(1,1,1),.5,emit=(1,.97,.92),estr=9); mat('window',(.8,.9,1),.3,emit=(.70,.85,1),estr=2.6)
    for k in('lamp','window'): M[k].cycles.emission_sampling='NONE'
    mat('block',(.21,.22,.225),.85,0,.15,.3,nscale=5)
    box((50,50,.1),(0,0,-.05),'floor',None,0)
    H=8.5; X0,X1,Y1=-14,15,9
    box((X1-X0,.15,H-1.6),((X0+X1)/2,Y1,1.6+(H-1.6)/2),'wall',None,0); box((X1-X0,.25,1.6),((X0+X1)/2,Y1,.8),'block',None,.01)
    for sx in(X0,X1): box((.15,30,H-1.6),(sx,-6,1.6+(H-1.6)/2),'wall',None,0); box((.25,30,1.6),(sx,-6,.8),'block',None,.01)
    mat('roof',(.10,.11,.125),.7); box((X1-X0,30,.1),((X0+X1)/2,-6,H+.6),'roof',None,0)
    for i in range(6):
        x=X0+2.4+4.9*i
        box((3.0,.06,1.1),(x+1,Y1-.10,5.6),'window',None,0)
        for d in(-1.5,-.5,.5,1.5): box((.05,.08,1.15),(x+1+d,Y1-.12,5.6),'frame',None,0)
        for z in(5.03,5.6,6.17): box((3.05,.08,.05),(x+1,Y1-.12,z),'frame',None,0)
    for i in range(7):
        x=X0+.4+4.75*i
        for d,sz in((0,(.03,.30,H)),(-.15,(.28,.03,H)),(.15,(.28,.03,H))): box(sz,(x,Y1-.32+d,H/2),'blue',None,0)
        # roof truss
        for z in(H-.1,H+.4): box((.10,20,.08),(x,-1,z),'blue',None,0)
        for j in range(12): rod((x,8-1.6*j,H-.1),(x,7.2-1.6*j,H+.4),.025,'blue'); rod((x,7.2-1.6*j,H+.4),(x,6.4-1.6*j,H-.1),.025,'blue')
    for x in(-9,-4,1,6,11):
        for y in(-4,0.5,5): box((2.6,.30,.06),(x,y,H-.45),'lamp',None,0); box((2.7,.38,.08),(x,y,H-.38),'plate',None,0)
    for y in(8.2,): box((29,.25,.4),(.5,y,7.4),'yellow',None,.01)
    # floor markings
    for y in(-2.4,2.4): box((12,.10,.004),(.3,y,.002),'yellow',None,0)
    for x in(-5.7,6.3): box((.10,4.698,.004),(x,0,.002),'yellow',None,0)
    # racks
    for rx in(-9.5,-5.5,6.6):
        for x in(-1.2,1.2):
            for y in(7.2,8.1): box((.07,.07,2.9),(rx+x,y,1.45),'blue',None,.004)
        for z in(.35,1.25,2.15,2.85):
            box((2.5,1.0,.05),(rx,7.65,z),'yellow' if z<2.8 else 'dsteel',None,.004)
            if z<2.8:
                x=-1.05
                while x<.95:
                    w=rnd.uniform(.25,.5); h=rnd.uniform(.22,.6); box((w,rnd.uniform(.4,.7),h),(rx+x+w/2,7.6,z+.03+h/2),rnd.choice(['wood','red','green','dsteel','black','alu','blue','wood']),None,.02); x+=w+rnd.uniform(.03,.12)
    for i,(x,y) in enumerate(((-2.8,7.7),(-2.1,7.9),(-2.4,7.1),(9.3,7.8),(10,7.5))): cyl(.29,.88,(x,y,.44),['blue','red','green','blue','yellow'][i],None,seg=40,bev=.02); [lathe([(.29,-.02),(.305,0),(.29,.02)],['blue','red','green','blue','yellow'][i],None,(x,y,z),seg=40) for z in(.3,.58)]
    # tool chests + bench
    for x in(1.2,3.6):
        box((1.1,.6,1.0),(x,7.9,.62),'red',None,.02)
        for i in range(5): box((1.0,.02,.15),(x,7.59,.26+.18*i),'red',None,.008); box((.7,.03,.02),(x,7.57,.31+.18*i),'chrome',None,.004)
    # tyre stacks
    for x,n in((11.6,4),(12.7,3),(-12,4)):
        for i in range(n): lathe([(.29,-.12),(.42,-.15),(.5,-.12),(.52,-.05),(.5,-.03),(.52,0),(.5,.03),(.52,.05),(.5,.12),(.42,.15),(.29,.12),(.29,-.12)],'rubber',None,(x+rnd.uniform(-.04,.04),6.8,.155+.3*i),seg=60)
    light('AREA',(5,-7,7.3),(1,0,1),900,5,(1,.96,.90)); light('AREA',(-6,-6,7.3),(-1,0,1),650,4,(.88,.94,1)); light('AREA',(0,4,7.6),(0,0,1),700,6,(1,.98,.95),3)
    light('AREA',(9,-1,3.5),(3,0,1.5),260,3,(1,.93,.85))
    w=bpy.context.scene.world; nt=w.node_tree; bg=nt.nodes['Background']; bg.inputs[0].default_value=(.55,.63,.72,1); bg.inputs[1].default_value=.28

# ---------------------------------------------------------------- building site
def dirt_mat():
    m,nt,b=nodes('dirt'); L=nt.links.new; g=nt.nodes.new('ShaderNodeNewGeometry')
    a=nt.nodes.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value=.35; a.inputs['Detail'].default_value=12; a.inputs['Roughness'].default_value=.7; L(g.outputs['Position'],a.inputs['Vector'])
    c=nt.nodes.new('ShaderNodeValToRGB'); e=c.color_ramp.elements; e[0].position=.3; e[1].position=.72; e[0].color=(.13,.075,.04,1); e[1].color=(.36,.24,.14,1); L(a.outputs[0],c.inputs[0]); L(c.outputs[0],b.inputs['Base Color'])
    n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=7; n.inputs['Detail'].default_value=8; L(g.outputs['Position'],n.inputs['Vector'])
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.8; bp.inputs['Distance'].default_value=.05; L(n.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal']); b.inputs['Roughness'].default_value=.95
def grid_ground(m,size,n,amp,flat):
    xs=np.linspace(-size,size,n); v=[];f=[]; r=np.random.RandomState(3); ph=r.rand(12)*6; k=r.rand(12,2)*1.6-.8
    for y in xs:
        for x in xs:
            z=sum(math.sin(k[i,0]*x*.9+k[i,1]*y*.9+ph[i]) for i in range(12))/12*amp; v.append((x,y,z*flat(x,y)-.02))
    f=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(n-1) for i in range(n-1)]
    return mesh('ground',v,f,m,smooth=180)
def frame_building(x,y,nx,ny,fl,sx=4.5,sy=4.5,fh=3.2,walls=0):
    for k in range(1,fl+1):
        box((nx*sx+.8,ny*sy+.8,.20),(x+nx*sx/2,y+ny*sy/2,k*fh),'drycon',None,.01)
        for i in range(nx+1): box((.28,ny*sy+.4,.3),(x+i*sx,y+ny*sy/2,k*fh-.22),'drycon',None,.008)
    for k in range(fl+1):
        for i in range(nx+1):
            for j in range(ny+1):
                top=k==fl; h=1.1 if top else fh
                if not top: box((.36,.36,h),(x+i*sx,y+j*sy,k*fh+h/2),'drycon',None,.012)
                else:
                    for a,b in((-1,-1),(1,1),(-1,1),(1,-1)): rod((x+i*sx+a*.12,y+j*sy+b*.12,k*fh),(x+i*sx+a*.12+rnd.uniform(-.05,.05),y+j*sy+b*.12,k*fh+rnd.uniform(.8,1.2)),.013,'rust',None,6)
                if walls and j==0 and i<nx and k<fl and rnd.random()<walls: box((sx-.4,.2,rnd.choice([1.0,fh-.4,fh-.4])),(x+i*sx+sx/2,y,k*fh+(fh-.4)/2),'brick',None,0)
def site():
    dirt_mat(); mat('rust',(.28,.10,.04),.75,.6,.25,nscale=20); mat('asphalt',(.055,.055,.058),.85,0,.2,.5,nscale=30); mat('leaf',(.05,.13,.025),.7,0,.3,nscale=2); mat('sand',(.55,.40,.22),.95,0,.15,.4,nscale=9); mat('gravel',(.28,.27,.26),.9,0,.25,1,nscale=9)
    m,nt,b=nodes('brick'); br=nt.nodes.new('ShaderNodeTexBrick'); g=nt.nodes.new('ShaderNodeNewGeometry'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(pi/2,0,0); nt.links.new(g.outputs['Position'],mp.inputs[0]); nt.links.new(mp.outputs[0],br.inputs[0]); br.inputs['Scale'].default_value=2.4
    br.inputs['Color1'].default_value=(.42,.13,.06,1); br.inputs['Color2'].default_value=(.32,.09,.045,1); br.inputs['Mortar'].default_value=(.4,.38,.35,1); nt.links.new(br.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.9
    grid_ground('dirt',70,150,.7,lambda x,y: min(1,max(0,(abs(y)-5)/9)) )
    box((160,6.4,.04),(0,0,.0),'asphalt',None,0)
    for i in range(-24,25): box((1.6,.14,.004),(i*3.2,3.0 if False else 2.75,.0225),'plate',None,0)
    frame_building(-13,11,4,2,4,walls=.35); frame_building(12,17,3,2,6,walls=.5); frame_building(-38,18,3,2,3,walls=.6)
    # scaffolding on the first building
    for i in range(9):
        x=-13+2.25*i
        for y in(9.4,10.2): rod((x,y,0),(x,y,13.2),.028,'steel',None,8)
        for k in range(1,7): rod((x,9.4,2.1*k),(x,10.2,2.1*k),.022,'steel',None,8)
    for k in range(1,7):
        for y in(9.4,10.2): rod((-13,y,2.1*k),(5,y,2.1*k),.022,'steel',None,8)
        if k%2==0: box((18,.7,.05),(-4,9.8,2.1*k),'wood',None,0)
    # tower crane
    cx,cy=8,26; H=34
    for a in(-.8,.8):
        for b_ in(-.8,.8): rod((cx+a,cy+b_,0),(cx+a,cy+b_,H),.09,'yellow',None,8)
    for k in range(17):
        z=2*k
        for a in(-.8,.8): rod((cx-.8,cy+a,z),(cx+.8,cy+a,z+2),.05,'yellow',None,6); rod((cx+a,cy-.8,z),(cx+a,cy+.8,z+2),.05,'yellow',None,6)
    rod((cx+10,cy,H),(cx-30,cy,H),.12,'yellow',None,8); rod((cx+10,cy,H+1.4),(cx-30,cy,H+1.0),.09,'yellow',None,8)
    for k in range(26): rod((cx+9-1.5*k,cy,H),(cx+8.25-1.5*k,cy,H+1.2),.05,'yellow',None,6); rod((cx+8.25-1.5*k,cy,H+1.2),(cx+7.5-1.5*k,cy,H),.05,'yellow',None,6)
    box((2.5,1.2,1.8),(cx+9,cy,H-.9),'drycon',None,.03); rod((cx,cy,H),(cx,cy,H+6),.15,'yellow',None,8); rod((cx,cy,H+6),(cx-22,cy,H+1),.04,'cable',None,6); rod((cx,cy,H+6),(cx+9,cy,H+1),.04,'cable',None,6); rod((cx-18,cy,H),(cx-18,cy,H-14),.03,'cable',None,6)
    # heaps
    r=np.random.RandomState(1)
    for (x,y,R,h,mm) in((8.5,8.0,2.4,1.5,'sand'),(13,7.5,2.1,1.2,'gravel'),(-19,8,2.6,1.6,'sand')):
        prof=[(R*q,h*(1-q)**1.15) for q in np.linspace(1,0.001,16)]
        o=lathe(prof,mm,None,(x,y,-.05),seg=60,rmod=lambda i,k,rr:rr*(1+.05*math.sin(k*.9+i)+.03*math.sin(k*2.3-i*.7)),smooth=180)
    for i in range(12): box((.62,.40,.15),(4.4+.66*(i%3),7.4,.08+.155*(i//3)),'plate',None,.05)
    for i in range(7): box((3.4,.18,.05),(-8.0+rnd.uniform(-.1,.1),7.0+.02*i,.05+.055*i),'wood',None,.004,rot=(0,0,rnd.uniform(-.03,.03)))
    for i in range(14): rod((1.0+rnd.uniform(-.1,.1),6.6+.05*i,.05),(-4.5,6.7+.05*i,.05+rnd.uniform(0,.04)),.014,'rust',None,6)
    for x in(-6.8,6.5): lathe([(.2,0),(.2,.03),(.14,.035),(.03,.62),(1e-4,.62)],'orangep',None,(x,4.0,0),seg=28) if 'orangep' in M else None
    # distant blocks + trees
    mat('far',(.42,.44,.47),.9,0,.1)
    for i in range(26): h=rnd.uniform(8,30); box((rnd.uniform(8,16),10,h),(-110+9*i,rnd.uniform(75,120),h/2),'far',None,0)
    ico=[]
    for i in range(26):
        x=rnd.uniform(-60,60); y=rnd.uniform(38,62); h=rnd.uniform(3,6); rod((x,y,0),(x,y,h),.18,'wood',None,8)
        for j in range(7): tree_blob((x+rnd.uniform(-1.6,1.6),y+rnd.uniform(-1.5,1.5),h+rnd.uniform(-.4,2.2)),rnd.uniform(1.0,1.9))
    w=bpy.context.scene.world; nt=w.node_tree; bg=nt.nodes['Background']; sky=nt.nodes.new('ShaderNodeTexSky')
    types=[i.identifier for i in sky.bl_rna.properties['sky_type'].enum_items]; sky.sky_type='MULTIPLE_SCATTERING' if 'MULTIPLE_SCATTERING' in types else types[-1]
    sky.sun_disc=False; sky.sun_elevation=math.radians(32); sky.sun_rotation=math.radians(160); nt.links.new(sky.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.16
    light('SUN',(6,-12,12),(0,0,0),3.6,.012,(1,.90,.76))
BL=[]
def tree_blob(loc,r):
    if not BL:
        import bmesh; b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=4,radius=1); q=random.Random(5)
        for v in b.verts: v.co*=1+q.uniform(-.13,.13)
        me=bpy.data.meshes.new('blob'); b.to_mesh(me); b.free(); me.materials.append(M['leaf']); BL.append(me)
    o=bpy.data.objects.new('leaf',BL[0]); o.location=loc; o.scale=(r,r,r*.8); o.rotation_euler=(rnd.random()*6,0,rnd.random()*6); link(o)

# ---------------------------------------------------------------- dynamic things
class Sparks:
    def __init__(s,n=90):
        s.o=[]; s.n=n; r=random.Random(2); me=None
        for i in range(n):
            o=cyl(.0028,1,(0,0,0),'spark',None,seg=5,bev=.0001) if me is None else link(bpy.data.objects.new('sp',me)); me=o.data; s.o.append(o); o.visible_shadow=False
        s.p=[(r.random(),r.uniform(0,2*pi),r.uniform(.4,2.6),r.uniform(.3,2.6),r.uniform(.35,.6)) for _ in range(n)]
        s.l=light('POINT',(0,0,0),(0,0,-1),0,.04,(.65,.8,1))
    def set(s,t,src,on):
        q=random.Random(int(t*24)); s.l.location=Vector(src)+Vector((0,-.12,.08)); s.l.data.energy=on*q.uniform(20,130)
        for o,(ph,a,vh,vz,life) in zip(s.o,s.p):
            x=(t/life+ph)%1*life; v=Vector((vh*math.cos(a),vh*math.sin(a),vz-9.8*x)); p=Vector(src)+Vector((vh*math.cos(a)*x,vh*math.sin(a)*x,vz*x-4.9*x*x))
            vis=on and p.z>.005; o.hide_render=not vis
            if vis: o.location=p; o.rotation_euler=v.to_track_quat('Z','Y').to_euler(); k=(1-x/life)**.5; o.scale=(k,k,.012+.022*v.length)
class Flow:
    """ribbon of wet concrete swept along a path with travelling lumps"""
    def __init__(s,path,width,height,n=170,m=20,m_='conc',pebbles=130,h_=None):
        s.n,s.m=n,m; P=np.array(path,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; s.L=float(d[-1]); s.s=np.linspace(0,s.L,n)
        s.P=np.stack([np.interp(s.s,d,P[:,i]) for i in range(3)],1)
        for _ in range(6): s.P[1:-1]=(s.P[:-2]+2*s.P[1:-1]+s.P[2:])/4
        t=np.gradient(s.P,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; h=np.array([-math.sin(math.radians(18)),1,0.]);h=np.cross([0,0,1],[-math.cos(math.radians(18)),-math.sin(math.radians(18)),0]);h=h/np.linalg.norm(h) if h_ is None else np.array(h_,float)
        s.h=np.repeat(h[None],n,0); s.u=np.cross(s.h,t); s.u*=np.sign(s.u[:,2:3]+1e-9) if False else 1
        s.w=np.interp(s.s/s.L,*width); s.t=np.interp(s.s/s.L,*height)
        f=[(i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j) for i in range(n-1) for j in range(m)]
        s.o=mesh('flow',np.zeros((n*m,3)),f,'conc',smooth=180) if False else None
        me=bpy.data.meshes.new('flow'); me.from_pydata([tuple(p) for p in s.verts(0,1).reshape(-1,3)],[],f+[tuple(range(m))]); me.materials.append(M[m_]); s.o=link(bpy.data.objects.new('flow',me)); me.shade_smooth()
        r=random.Random(4); s.peb=[]
        import bmesh; b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=2,radius=1); [setattr(v,'co',v.co*r.uniform(.8,1.15)) for v in b.verts]; pm=bpy.data.meshes.new('peb'); b.to_mesh(pm); b.free(); pm.materials.append(M['peb']); pm.shade_smooth(); s.pm=pm
        for i in range(pebbles): o=link(bpy.data.objects.new('peb',pm)); s.peb.append((o,r.random(),r.uniform(-.8,.8),r.uniform(.010,.022),r.uniform(0,6)))
    def verts(s,t,front):
        a=np.linspace(0,2*pi,s.m,endpoint=False); S=s.s[:,None]-1.15*t; A=a[None]
        nz=.5*np.sin(S*21+3*np.sin(A))+.35*np.sin(S*37+2.1*A*1+1)+.3*np.sin(S*61-3*A)
        end=np.clip((front*s.L-s.s)/.12,0,1)[:,None]**.5
        w=s.w[:,None]*(1+.13*nz)*end; h=s.t[:,None]*(1+.28*nz)*end
        return s.P[:,None]+s.h[:,None]*(np.cos(A)*w)[...,None]+s.u[:,None]*(np.sin(A)*h)[...,None]
    def set(s,t,front):
        s.o.hide_render=front<=0; v=s.verts(t,max(front,.001)); s.o.data.vertices.foreach_set('co',v.astype(np.float32).ravel()); s.o.data.update()
        for o,ph,side,r,a in s.peb:
            q=(ph+t*1.15/s.L)%1; o.hide_render=bool(q>front-.01 or front<=0)
            i=min(s.n-1,int(q*s.n)); c=(1-side*side)**.5; o.location=Vector(s.P[i]+s.h[i]*side*s.w[i]+s.u[i]*c*s.t[i]*1.02); o.scale=(r,r*.8,r*.9); o.rotation_euler=(a+q*20,a,0)
def pile(R=1.0):
    """unit heap of concrete, scale in z/xy to grow"""
    v=[];f=[];n=26;m=72; q=np.random.RandomState(8).rand(10)*6
    for i in range(n):
        r=i/(n-1)
        for j in range(m):
            a=2*pi*j/m; rr=r*(1+.10*math.sin(3*a+1)+.06*math.sin(7*a)); z=max(0,(1-r**1.7))*(1+.06*math.sin(9*r*math.cos(a)*3+q[0])*math.sin(8*r*math.sin(a)*3+q[1]))+.035*math.sin(r*22+3*a)*(1-r)
            v.append((rr*math.cos(a),rr*math.sin(a),z))
    f=[(i*m+j,(i+1)*m+j,(i+1)*m+(j+1)%m,i*m+(j+1)%m) for i in range(n-1) for j in range(m)]
    return mesh('pile',v,f,'conc',smooth=180)
def drum_concrete(level=2.42):
    """concrete body inside the drum, cut open at y=0"""
    pr=[(1e-4,.05)]+[(rad(s)-.03,s) for s in np.linspace(.05,4.4,50)]+[(1e-4,4.4)]
    o=lathe(pr,'conc',None,(DX,0,DZ),seg=96,rot=(0,-(pi/2-TILT),0),smooth=60)
    n,m=90,34; v=[]
    xs=np.linspace(-3.6,1.6,n); ys=np.linspace(.0,1.5,m)
    def top(x,y): return level+.05*math.sin(5*x+1.1)*math.cos(3*y)+.022*math.sin(13*x+5*y)+.016*math.sin(23*x-9*y)+.05*(x+1)*.5
    v=[(x,y,top(x,y)) for x in xs for y in ys]+[(x,y,.5) for x in xs for y in ys]; N=n*m
    f=[(i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1) for i in range(n-1) for j in range(m-1)]; f+=[tuple(N+k for k in q[::-1]) for q in f]
    f+=[(i*m,N+i*m,N+(i+1)*m,(i+1)*m) for i in range(n-1)]+[(i*m+m-1,(i+1)*m+m-1,N+(i+1)*m+m-1,N+i*m+m-1) for i in range(n-1)]
    f+=[(j,j+1,N+j+1,N+j) for j in range(m-1)]+[((n-1)*m+j,N+(n-1)*m+j,N+(n-1)*m+j+1,(n-1)*m+j+1) for j in range(m-1)]
    b=mesh('cutb',v,f,None,smooth=0); bpy.context.view_layer.update()
    import bmesh; q=bmesh.new(); q.from_mesh(b.data); bmesh.ops.recalc_face_normals(q,faces=q.faces); q.to_mesh(b.data); q.free()
    q=bmesh.new(); q.from_mesh(o.data); bmesh.ops.remove_doubles(q,verts=q.verts,dist=.0005); bmesh.ops.recalc_face_normals(q,faces=q.faces); q.to_mesh(o.data); q.free()
    boolean(o,[b],'INTERSECT'); sm(o,45)
    # replace the cut face (long n-gon, triangulates badly) by a clean strip
    q=bmesh.new(); q.from_mesh(o.data); bmesh.ops.delete(q,geom=[f for f in q.faces if f.normal.y<-.99 and abs(f.calc_center_median().y)<1e-3],context='FACES'); q.to_mesh(o.data); q.free()
    low=[dpt(.05,d) for d in(-rad(.05),rad(.05)-.03)]+[dpt(s,rad(s)-.03) for s in np.linspace(.08,4.4,60)]
    lx=[p.x for p in low][::-1]; lz=[p.z for p in low][::-1]; X=np.linspace(lx[0],lx[-1],240); v=[];f=[]; K=24
    for x in X:
        a=float(np.interp(x,lx,lz)); t=max(a,top(x,0)); v+=[(x,0,a+(t-a)*k/K) for k in range(K+1)]
    for i in range(len(X)-1):
        for k in range(K): c=i*(K+1)+k; f.append((c,c+K+1,c+K+2,c+1))
    mesh('cutface',v,f,'conc',smooth=0)
    return o,top,(lambda x:float(np.interp(x,lx,lz)))
