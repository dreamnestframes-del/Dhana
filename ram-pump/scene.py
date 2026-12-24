"""Tamil ram-pump explainer, part 1. Everything is modelled in code and rendered with Blender (bpy, Cycles CPU).
usage: scene.py --frames a:b:step | --list 10,50  [--scale 100] [--samples 8] [--threads 0] [--out build/frames]
Units are metres. Stairs climb along +X, the river is on the -Y side, step k has its top at z=0.25k."""
import bpy,bmesh,json,math,os,argparse,random
from mathutils import Vector,Matrix,noise
ap=argparse.ArgumentParser()
ap.add_argument('--frames',default='0:0:1');ap.add_argument('--list');ap.add_argument('--out',default='build/frames')
ap.add_argument('--scale',type=int,default=100);ap.add_argument('--samples',type=int,default=8);ap.add_argument('--threads',type=int,default=0)
ap.add_argument('--backdrop',action='store_true');ap.add_argument('--labels',action='store_true')
A=ap.parse_args(); FPS=24
T=json.load(open('build/timing.json')); SH={s['id']:s for s in T['shots']}
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; random.seed(4); R=random.random
pi=math.pi; sin=math.sin; cos=math.cos
EXT=bpy.data.collections.new('ext');KIT=bpy.data.collections.new('kit');MOT=bpy.data.collections.new('motor');PER=bpy.data.collections.new('person')
for c in(EXT,KIT,MOT,PER): sc.collection.children.link(c)
col=EXT
def use(c):
    global col; col=c
def clamp(x,a=0,b=1): return max(a,min(b,x))
def lerp(a,b,t): return a+(b-a)*t
def sm(x,a=0,b=1): t=clamp((x-a)/(b-a)); return t*t*(3-2*t)
def lv(a,b,t): return Vector(a).lerp(Vector(b),t)

# ---------------------------------------------------------------- materials
def mat(name,c,rough=.5,metal=0,emit=0,bump=None,noise=None,alpha=1,coords='Object'):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    I=b.inputs; I['Base Color'].default_value=(*c,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Alpha'].default_value=alpha
    if emit: I['Emission Color'].default_value=(*c,1); I['Emission Strength'].default_value=emit
    tc=nt.nodes.new('ShaderNodeTexCoord')
    if bump:
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=bump[0]; n.inputs['Detail'].default_value=2.5
        bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump[1]; bp.inputs['Distance'].default_value=.05
        nt.links.new(tc.outputs[coords],n.inputs['Vector']); nt.links.new(n.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],I['Normal'])
    if noise:
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=noise[0]; n.inputs['Detail'].default_value=2.5
        nt.links.new(tc.outputs[coords],n.inputs['Vector']); r=nt.nodes.new('ShaderNodeValToRGB'); k=noise[1]; e=r.color_ramp.elements
        e[0].position=.32; e[1].position=.7; e[0].color=(*[x*(1-k) for x in c],1); e[1].color=(*[min(1,x*(1+k)) for x in c],1)
        nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],I['Base Color'])
    return m
def objrand(m,k=.35,island=False):
    """vary brightness per object"""
    nt=m.node_tree; b=nt.nodes['Principled BSDF']; o=nt.nodes.new('ShaderNodeNewGeometry' if island else 'ShaderNodeObjectInfo'); h=nt.nodes.new('ShaderNodeHueSaturation'); mr=nt.nodes.new('ShaderNodeMapRange')
    mr.inputs[3].default_value=1-k; mr.inputs[4].default_value=1+k; nt.links.new(o.outputs['Random Per Island' if island else 'Random'],mr.inputs[0]); nt.links.new(mr.outputs[0],h.inputs['Value'])
    src=b.inputs['Base Color']
    if src.is_linked: nt.links.new(src.links[0].from_socket,h.inputs['Color'])
    else: h.inputs['Color'].default_value=src.default_value
    nt.links.new(h.outputs[0],src); return m
M=dict(
 stone=objrand(mat('stone',(.25,.22,.19),.85,noise=(3,.4),bump=(9,.7)),.3), step=objrand(mat('step',(.36,.2,.12),.75,noise=(5,.35),bump=(14,.4)),.14),
 bark=mat('bark',(.13,.08,.05),.9,bump=(9,.8)), bamboo=mat('bamboo',(.42,.27,.1),.5,noise=(5,.25)),
 steel=mat('steel',(.62,.64,.66),.25,.95,noise=(6,.1)), dsteel=mat('dsteel',(.1,.11,.12),.4,.8), black=mat('black',(.015,.015,.017),.5),
 brass=mat('brass',(.78,.47,.13),.25,1,noise=(7,.18)), copper=mat('copper',(.72,.3,.14),.3,1),
 green=mat('green',(.02,.16,.1),.35,.2,noise=(4,.25)), motor=mat('motor',(.015,.1,.17),.38,.35,noise=(5,.2)), red=mat('red',(.6,.03,.02),.4),
 glow=mat('glow',(1,.72,.12),.5,0,2.2), num=mat('num',(1,.62,.05),.5,0,1.6), white=mat('white',(.8,.79,.75),.7),
 wall=mat('wall',(.72,.52,.3),.9,noise=(1.5,.12),bump=(20,.15)), wall2=mat('wall2',(.8,.74,.6),.9), roof=mat('roof',(.48,.14,.06),.8,noise=(3,.35)), wood=mat('wood',(.27,.12,.05),.5,noise=(4,.35)),
 lamp=mat('lamp',(1,.62,.25),.5,0,6), skin=mat('skin',(.33,.16,.09),.5), shirt=mat('shirt',(.06,.2,.42),.85,bump=(60,.12)), cloth=mat('cloth',(.78,.76,.7),.9,bump=(12,.3)),
 hair=mat('hair',(.012,.009,.008),.45,bump=(40,.8)), pot1=mat('pot1',(.85,.17,.02),.3), pot2=mat('pot2',(.02,.25,.5),.3),
 fluid=mat('fluid',(.02,.42,.5),.12,0,.42), foam=mat('foam',(.82,.93,.95),.5,0,.18), rubber=mat('rubber',(.02,.02,.022),.6),
 counter=mat('counter',(.045,.05,.055),.18,noise=(14,.5)), drop=mat('drop',(.6,.9,1),.05,0,.5), sari=mat('flower',(.95,.55,.04),.6), pink=mat('pink',(.75,.08,.3),.6))
def leafmat(name,c,k=.35):
    m=objrand(mat(name,c,.55),k,True); b=m.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value=0; return m
M['leaf']=leafmat('leaf',(.055,.16,.025)); M['leaf2']=leafmat('leaf2',(.1,.21,.03)); M['grass']=leafmat('grass',(.16,.27,.04),.4); M['palm']=leafmat('palm',(.09,.2,.03))
M['mount']=mat('mount',(.13,.24,.2),1)
def tube_mat():
    m=bpy.data.materials.new('tube'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new
    o=N('ShaderNodeOutputMaterial'); mx=N('ShaderNodeMixShader'); tr=N('ShaderNodeBsdfTransparent'); g=N('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.12
    f=N('ShaderNodeLayerWeight'); f.inputs[0].default_value=.35; tr.inputs[0].default_value=(.8,.92,.95,1)
    L(f.outputs['Facing'],mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(g.outputs[0],mx.inputs[2]); L(mx.outputs[0],o.inputs[0]); return m
M['tube']=tube_mat(); FLOW=[]
def water_mat(name,deep,shallow,scale,speed,stretch=(1,1,1),foamy=0,strength=.35):
    """opaque glossy water: ripples come from a moving noise bump, white streaks from a second noise"""
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; N=nt.nodes.new; L=nt.links.new; b=nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value=.07; b.inputs['Specular IOR Level'].default_value=.6
    g=N('ShaderNodeNewGeometry'); mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=stretch; L(g.outputs['Position'],mp.inputs[0]); FLOW.append((mp,speed))
    n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=2.5; n.inputs['Distortion'].default_value=.6; L(mp.outputs[0],n.inputs[0])
    bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=strength; bp.inputs['Distance'].default_value=.12; L(n.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    r=N('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.3; e[0].color=(*deep,1); e[1].position=.66; e[1].color=(*shallow,1)
    if foamy: x=e.new(foamy); x.color=(.75,.88,.88,1)
    L(n.outputs[0],r.inputs[0]); L(r.outputs[0],b.inputs['Base Color']); return m
M['river']=water_mat('river',(.004,.07,.075),(.02,.2,.19),1.1,(-1.1,.12,0),(.55,1.3,1),.74)
M['pool']=water_mat('pool',(.004,.09,.09),(.02,.2,.18),1.0,(-.12,-.18,0),(1,1,1),0,.2)
M['fall']=water_mat('fall',(.1,.42,.42),(.78,.92,.92),5,(0,0,3.2),(1.6,.35,.28),0,.5)
def ground_mat():
    m=mat('ground',(.1,.15,.035),.95,bump=(5,.6)); nt=m.node_tree; N=nt.nodes.new; L=nt.links.new; b=nt.nodes['Principled BSDF']
    g=N('ShaderNodeNewGeometry'); sp=N('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'],sp.inputs[0]); s2=N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'],s2.inputs[0])
    n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=.9; n.inputs['Detail'].default_value=4; L(g.outputs['Position'],n.inputs[0])
    gr=N('ShaderNodeValToRGB'); e=gr.color_ramp.elements; e[0].position=.36;e[0].color=(.07,.12,.022,1);e[1].position=.62;e[1].color=(.2,.25,.06,1); L(n.outputs[0],gr.inputs[0])
    rk=N('ShaderNodeValToRGB'); e=rk.color_ramp.elements; e[0].position=.35;e[0].color=(.13,.085,.05,1);e[1].position=.65;e[1].color=(.34,.26,.18,1); L(n.outputs[0],rk.inputs[0])
    a=N('ShaderNodeMapRange'); a.inputs[1].default_value=.72;a.inputs[2].default_value=.55; L(sp.outputs[2],a.inputs[0])
    w=N('ShaderNodeMapRange'); w.inputs[1].default_value=.22;w.inputs[2].default_value=.05; L(s2.outputs[2],w.inputs[0])
    mx=N('ShaderNodeMath'); mx.operation='MAXIMUM'; L(a.outputs[0],mx.inputs[0]); L(w.outputs[0],mx.inputs[1])
    c=N('ShaderNodeMixRGB'); L(mx.outputs[0],c.inputs[0]); L(gr.outputs[0],c.inputs[1]); L(rk.outputs[0],c.inputs[2]); L(c.outputs[0],b.inputs['Base Color']); return m
M['ground']=ground_mat()
def img_mat(name,path,emit):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; t=nt.nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(os.path.abspath(path)); b.inputs['Roughness'].default_value=.8
    if emit: nt.links.new(t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit; b.inputs['Base Color'].default_value=(0,0,0,1)
    else: nt.links.new(t.outputs[0],b.inputs['Base Color'])
    return m

# ---------------------------------------------------------------- mesh helpers
def link(me,m,parent=None,smooth=False):
    o=bpy.data.objects.new('o',me); col.objects.link(o)
    if m: me.materials.append(M[m])
    if smooth:
        for p in me.polygons: p.use_smooth=True
    if parent: o.parent=parent
    return o
def mesh(v,f,m,parent=None,smooth=False,fix=True):
    me=bpy.data.meshes.new('m'); me.from_pydata(v,[],f); me.update()
    if fix: b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(me); b.free()
    return link(me,m,parent,smooth)
def inst(o,loc,rot=(0,0,0),s=1):
    q=bpy.data.objects.new('i',o.data); col.objects.link(q); q.location=loc; q.rotation_euler=rot; q.scale=(s,s,s) if not hasattr(s,'__len__') else s; return q
def box(c,s,m,parent=None,bevel=0):
    x,y,z=[k/2 for k in s]
    o=mesh([(i*x,j*y,k*z) for i in(-1,1) for j in(-1,1) for k in(-1,1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,parent); o.location=c
    if bevel: q=o.modifiers.new('b','BEVEL'); q.width=bevel; q.segments=2
    return o
def cyl(a,b,r,m,parent=None,r2=None,n=28,caps=True):
    a,b=Vector(a),Vector(b); r2=r if r2 is None else r2; L=(b-a).length
    v=[(q*cos(2*pi*i/n),q*sin(2*pi*i/n),z) for z,q in((0,r),(L,r2)) for i in range(n)]; f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    if caps: f+=[tuple(range(n))[::-1],tuple(range(n,2*n))]
    o=mesh(v,f,m,parent)
    for p in o.data.polygons: p.use_smooth=len(p.vertices)==4
    o.location=a; o.rotation_mode='QUATERNION'; o.rotation_quaternion=(b-a).to_track_quat('Z','Y'); return o
def aim(o,a,b,L0):
    a,b=Vector(a),Vector(b); o.location=a; o.rotation_mode='QUATERNION'; o.rotation_quaternion=(b-a).to_track_quat('Z','Y'); o.scale=(1,1,(b-a).length/L0)
def lathe(prof,m,parent=None,n=48,sx=1,sy=1):
    v=[(r*cos(2*pi*i/n)*sx,r*sin(2*pi*i/n)*sy,z) for r,z in prof for i in range(n)]
    f=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(len(prof)-1) for i in range(n)]
    return mesh(v,f,m,parent,True)
def spline(p,k=6):
    out=[]
    for i in range(len(p)-1):
        q=[p[max(i-1,0)],p[i],p[i+1],p[min(i+2,len(p)-1)]]
        for j in range(k):
            t=j/k; out.append(tuple(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3) for a,b,c,d in zip(*q)))
    return out+[tuple(p[-1])]
def ball(c,r,m,parent=None,s=(1,1,1),sub=3):
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=sub,radius=r); me=bpy.data.meshes.new('b'); b.to_mesh(me); b.free()
    o=link(me,m,parent,True); o.location=c; o.scale=s; return o
def path(pts,r,m,res=8,parent=None):
    c=bpy.data.curves.new('p','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=res; c.use_fill_caps=True
    s=c.splines.new('POLY'); s.points.add(len(pts)-1)
    for p,q in zip(s.points,pts): p.co=(*q,1)
    s.use_smooth=True; o=bpy.data.objects.new('p',c); col.objects.link(o); c.materials.append(M[m]); o.parent=parent; return o
def setpath(o,pts):
    for p,q in zip(o.data.splines[0].points,pts): p.co=(*q,1)
    o.data.update_tag()
def torus(c,RR,r,m,axis=(0,0,1),parent=None,n=40,k=10):
    v=[((RR+r*cos(b))*cos(a),(RR+r*cos(b))*sin(a),r*sin(b)) for a in[2*pi*i/n for i in range(n)] for b in[2*pi*j/k for j in range(k)]]
    f=[(i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k) for i in range(n) for j in range(k)]
    o=mesh(v,f,m,parent,True); o.location=c; o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector(axis).to_track_quat('Z','Y'); return o
def text(s,size,m,loc,rot):
    c=bpy.data.curves.new('t','FONT'); c.body=s; c.size=size; c.align_x='CENTER'; c.extrude=.02; c.bevel_depth=.004
    o=bpy.data.objects.new('t',c); col.objects.link(o); c.materials.append(M[m]); o.location=loc; o.rotation_euler=rot; return o
def rock(seed,m='stone',flat=.7):
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=3,radius=.5)
    for v in b.verts:
        d=v.co.normalized(); k=1+.35*noise.noise(d*1.6+Vector((seed*7,0,0)))+.12*noise.noise(d*4+Vector((0,seed*5,0))); v.co=Vector((d.x,d.y,d.z*flat))*.5*k
    me=bpy.data.meshes.new('r'); b.to_mesh(me); b.free(); return link(me,m,None,True)
def brick(seed):
    """rounded, irregular building stone, unit size"""
    b=bmesh.new(); bmesh.ops.create_cube(b,size=1); bmesh.ops.subdivide_edges(b,edges=b.edges[:],cuts=5,use_grid_fill=True)
    for v in b.verts:
        p=v.co*2; q=Vector([math.copysign(abs(c)**1,c) for c in p]); l=(abs(q.x)**6+abs(q.y)**6+abs(q.z)**6)**(1/6)
        v.co=q/l*.5*(1+.13*noise.noise(p*1.1+Vector((seed*9,0,0)))+.05*noise.noise(p*3+Vector((0,seed*4,0))))
    me=bpy.data.meshes.new('k'); b.to_mesh(me); b.free(); return link(me,'stone',None,True)
HID=Vector((0,0,-500))
import numpy as np
def scatter(o,places,m):
    """merge many (loc,rotz,scale) copies of one quad mesh into a single static mesh"""
    if not places: return
    V=np.array([v.co for v in o.data.vertices],dtype='f4'); F=np.array([q.vertices[:] for q in o.data.polygons],dtype='i4'); P=np.array([(*l,r,k) for l,r,k in places],dtype='f4')
    c,q=np.cos(P[:,3:4]),np.sin(P[:,3:4]); X=(V[None,:,0]*c-V[None,:,1]*q)*P[:,4:5]+P[:,0:1]; Y=(V[None,:,0]*q+V[None,:,1]*c)*P[:,4:5]+P[:,1:2]; Z=V[None,:,2]*P[:,4:5]+P[:,2:3]
    co=np.stack([X,Y,Z],-1).reshape(-1,3); fa=(F[None]+np.arange(len(P))[:,None,None]*len(V)).reshape(-1,4)
    me=bpy.data.meshes.new('s'); me.vertices.add(len(co)); me.vertices.foreach_set('co',co.ravel()); me.loops.add(fa.size); me.loops.foreach_set('vertex_index',fa.ravel()); me.polygons.add(len(fa)); me.polygons.foreach_set('loop_start',np.arange(0,fa.size,4,dtype='i4')); me.update(calc_edges=True); return link(me,m)

# ---------------------------------------------------------------- exterior
RISE,RUN=.25,.4; NST=75; TOPX=NST*RUN; TOPZ=NST*RISE
def H(x,y):
    n=noise.noise(Vector((x*.35,y*.35,0)))*.5+noise.noise(Vector((x*1.1,y*1.1,3)))*.16
    up=RISE/RUN*clamp(x,0,TOPX)
    cor=sm(abs(y-.9),1.0,2.6)                              # flat corridor under the stairs
    z=(up-.2 if x>0 else .1)+cor*n*.55+max(0,y-2.4)*.16*sm(x,-3,3)
    y0=-1.2-.12*max(0,x); y1=y0-1.9-.55*max(0,x)           # river bank, receding uphill
    z=lerp(-.9,z,sm(y,y1,y0)) if x<TOPX+40 else z
    if x<-1.6 and y>-1:                                    # mound that holds the pool
        z=max(z,lerp(.1,2.55,sm(-x,1.7,3.3))+n*.2) if y>-.35 else lerp(z,max(z,lerp(.1,2.4,sm(-x,2.6,3.9))),sm(y,-1,-.35))
        inside=sm(-x,4,4.7)*sm(x,-11.3,-10.2)*sm(y,-.8,-.5)*(1-sm(y,9,11)); z=lerp(z,-.7,inside)
    if x<-10.2: z=max(z,lerp(-.7,3.2+n,sm(-x,10.2,13)*sm(y,-3.5,-.6)))
    if y<-11: z=lerp(-.9,1.6+n*2+max(0,-y-15)*.32,sm(-y+3*sin(x*.13),11.5,15.5))
    if y>9: z+=sm(y,9,30)*7*sm(-x,-4,8)
    return z
def grid(xs,ys):
    n=len(ys); v=[(x,y,H(x,y)) for x in xs for y in ys]; f=[(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1) for i in range(len(xs)-1) for j in range(n-1)]
    mesh(v,f,'ground',None,True,False)
def axis(a,b,c,d,fine,coarse):
    out=[];x=a
    while x<d: out.append(x); x+=fine if b<=x<c else coarse
    return out+[d]
grid(axis(-60,-13,8,75,.16,.8),axis(-40,-5,5,60,.16,.8))
# back mountains
for i,(x,y,s,h) in enumerate([(60,60,40,30),(95,15,45,34),(20,90,45,26),(-40,90,50,24),(110,70,60,46),(80,-45,45,22),(-105,-45,42,30),(-118,5,46,38),(-100,50,40,27)]):
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=5,radius=1)
    for v in b.verts: v.co*=1+.25*noise.noise(v.co*2+Vector((i*5,0,0)))+.08*noise.noise(v.co*7)
    me=bpy.data.meshes.new('mt'); b.to_mesh(me); b.free(); o=link(me,'mount',None,True); o.location=(x,y,-3); o.scale=(s,s,h)
mesh([(-90,-90,-.15),(90,-90,-.15),(90,-.5,-.15),(-90,-.5,-.15)],[(0,1,2,3)],'river')
pool=mesh([(-13,-.62,0),(-3.75,-.62,0),(-3.75,12,0),(-13,12,0)],[(0,1,2,3)],'pool')
# stairs
s0=box((0,0,0),(RUN+.06,1.8,.16),'step',None,.02); s0.location=HID; riser=box(HID,(.12,1.7,.3),'stone')
mesh([(x,y,x*.625+d) for y in(.03,1.77) for x,d in((0,-.3),(0,.05),(TOPX,.05),(TOPX,-.6))],[(0,1,2,3),(4,5,6,7),(1,2,6,5),(0,1,5,4)],'stone')
for k in range(1,NST+1):
    x=(k-1)*RUN+RUN/2; z=k*RISE; inst(s0,(x,.9,z-.08)); inst(riser,(x-.1,.9,z-.26)); inst(riser,(x+.08,.9,z-.26))
    if k%5==0:
        cyl((x,1.95,z-.4),(x,1.95,z+.85),.045,'bamboo',n=10)
cyl((0,1.95,.95),(TOPX,1.95,TOPZ+.75),.04,'bamboo',n=10); cyl((0,1.95,.55),(TOPX,1.95,TOPZ+.35),.03,'bamboo',n=10)
hl=box(HID,(RUN+.1,1.84,.05),'glow',None,.01)
LAB=None
# rocks
RK=[rock(i) for i in range(6)]
for r in RK: r.location=HID
for i in range(420):
    x=random.uniform(-13,14); y=-1.35-.14*max(0,x)-R()*(1.5+.4*max(0,x))
    if x<-3.4: y=-1.0-R()*1.0
    s=random.choice((.14,.2,.3,.45,.7)); inst(RK[i%6],(x,y,max(H(x,y),-.3)+.02),(R(),R(),R()*6),s)
for i in range(46): x=random.uniform(-4.2,-2.2); y=random.uniform(-1.1,.3); inst(RK[i%6],(x,y,H(x,y)),(R(),R(),R()*6),random.uniform(.2,.6))
# natural ledge and dam
BR=[brick(i) for i in range(6)]
for b in BR: b.location=HID
for i in range(34):
    x=-10.6+i*.21; inst(RK[i%6],(x,-.62+R()*.15,.02+R()*.12),(R(),R(),R()*6),(.6,.7,1.1))
DAM=[]
for row in range(9):
    x=-10.7-(row%2)*.3
    while x<-3.3:
        w=random.uniform(.5,.78)
        if not(row==8 and -8.0<x+w/2<-6.2): DAM.append((inst(BR[int(R()*6)],HID,(0,0,random.choice((0,pi))),(w*1.03,.62,.29)),Vector((x+w/2,-.72+R()*.05,.0+row*.27)),row+(x+10)/8*.8))
        x+=w
DAM.sort(key=lambda d:d[2])
def ribbon(x0,x1,prof,m,n=14):
    v=[(lerp(x0,x1,i/n),y+.03*sin(i*2.1),z) for y,z in prof for i in range(n+1)]; w=n+1
    return mesh(v,[(k*w+i,k*w+i+1,(k+1)*w+i+1,(k+1)*w+i) for k in range(len(prof)-1) for i in range(n)],m,None,True)
fall=ribbon(-8.0,-6.2,spline([(-.4,2.01),(-.8,2.01),(-1.12,1.9),(-1.3,1.5),(-1.4,.8),(-1.46,-.2)],5),'fall')
fall0=ribbon(-9.6,-4.6,spline([(-.4,.51),(-.75,.5),(-1.0,.38),(-1.18,.1),(-1.3,-.2)],5),'fall')
FO=[]
for i in range(60): FO.append((ball(HID,.09,'foam',None,(1,1,.6),2),R(),R(),R()))
# pipe
PA=[Vector(p) for p in((-5.4,.35,.24),(-4.6,-.35,.24),(-4.1,-1.15,.24),(-3.2,-1.12,.2),(-1.2,-.62,.13),(-.35,-.3,.12),(.1,-.22,.3))]
PA=[Vector(p) for p in spline(PA,8)]+[Vector((x,-.22,.3+(x-.1)*RISE/RUN)) for x in [.1+.4*i for i in range(1,75)]]
CUM=[0]
for a,b in zip(PA,PA[1:]): CUM.append(CUM[-1]+(b-a).length)
def pat(s):
    for i in range(len(PA)-1):
        if s<=CUM[i+1]: return PA[i].lerp(PA[i+1],(s-CUM[i])/(CUM[i+1]-CUM[i]))
    return PA[-1]
def s_at_z(z):
    for i in range(44,len(PA)-1):
        if PA[i+1].z>=z: return lerp(CUM[i],CUM[i+1],clamp((z-PA[i].z)/(PA[i+1].z-PA[i].z)))
    return CUM[-1]
tube=path(PA,.105,'tube'); fluid=path([PA[0]]*140,.08,'fluid'); men=torus(HID,.085,.03,'glow',n=24)
RG=[]
for s in [0.05]+[2.2+i*1.9 for i in range(24)]:
    a=pat(s); d=(pat(s+.05)-a).normalized(); RG.append(cyl(a-d*.06,a+d*.06,.135,'rubber'))
strain=cyl(PA[0]-Vector((.35,-.3,0)),PA[0],.16,'brass')
def pipe_hidden(h):
    for o in [tube,fluid,strain]+RG: o.hide_render=h
def set_fluid(s):
    s=max(s,.02); setpath(fluid,[pat(s*i/139) for i in range(140)]); men.location=pat(s); d=(pat(s+.05)-pat(s-.02)); men.rotation_quaternion=d.to_track_quat('Z','Y')
level=cyl((0,0,0),(1,0,0),.018,'glow',n=8)
# vegetation
def leafblob(m,n,blobs,sz):
    v=[];f=[]
    for i in range(n):
        c,r=random.choice(blobs); d=Vector((random.gauss(0,1),random.gauss(0,1),random.gauss(0,1))).normalized(); p=Vector(c)+d*r*(R()**.35)
        a=(d+Vector((R()-.5,R()-.5,R()-.5))*1.4).orthogonal().normalized(); b=d.cross(a).normalized(); a*=sz*(.6+R()*.8); b*=sz*.5
        k=len(v); v+=[p-a,p-b*.9+d*sz*.15,p+a,p+b*.9+d*sz*.15]; f.append((k,k+1,k+2,k+3))
    return mesh(v,f,m,None,False,False)
TR=[]
for t in range(3):
    bl=[((random.uniform(-1.3,1.3),random.uniform(-1.3,1.3),random.uniform(3.2,5.2)),random.uniform(.8,1.35)) for _ in range(9)]
    l=leafblob(('leaf','leaf2','leaf')[t],5200,bl,.17); k=cyl(HID,HID+Vector((0,0,3.8)),.2,'bark',None,.09,10); l.location=HID; TR.append((l,k))
def palm():
    v=[];f=[]
    for i in range(17):
        a=2*pi*i/17+R()*.3; el=random.uniform(-.1,1.0); L=random.uniform(2.1,2.7); pr=[]
        for j in range(15):
            t=j/14; r=L*t*cos(el*.6); z=sin(el)*L*t*.8-1.7*t*t; pr.append(Vector((r*cos(a),r*sin(a),z)))
        side=Vector((-sin(a),cos(a),0))
        for j in range(14):
            for q in(0,.5):
                p=pr[j].lerp(pr[j+1],q); ln=.62*sin(pi*clamp((j+q)/14*.9+.1))+.05
                for s in(-1,1):
                    d=(side*s+(pr[j+1]-pr[j]).normalized()*.6+Vector((0,0,-.45))).normalized()*ln; w=(pr[j+1]-pr[j]).normalized()*.035
                    k=len(v); v+=[p-w,p+w,p+d]; f.append((k,k+1,k+2))
    return mesh(v,f,'palm',None,False,False)
PL=palm(); PL.location=HID; PT=path(spline([(0,0,-.3),(.15,0,2),(.45,.1,4.4),(.95,.1,6.5)],5),.12,'bark',4); PT.location=HID
def tree(x,y,s,t=None):
    if t=='p':
        r=R()*6; i=inst(PT,(x,y,H(x,y)),(0,0,r),s); inst(PL,Vector((x,y,H(x,y)))+Matrix.Rotation(r,3,'Z')@Vector((.95,.1,6.5))*s,(0,0,R()*6),s*1.05)
    else:
        l,k=TR[t if t is not None else int(R()*3)]; r=R()*6; inst(l,(x,y,H(x,y)-.3),(0,0,r),s); inst(k,(x,y,H(x,y)-.3),(0,0,r),s)
for i in range(620):
    x=random.uniform(-58,75); y=random.uniform(-38,55)
    if -4.5<y<4.6 and x<TOPX+12: continue
    if H(x,y)<.9 or (x<0 and -11<y<9): continue
    if -14>x>-19 and y>0: continue
    if x<9 and -11<y<0: continue
    if TOPX-16<x<TOPX+11 and -13<y<10: continue
    if x>TOPX+11 and -14<y<14 and R()<.5: continue
    tree(x,y,random.uniform(.75,1.5),'p' if R()<.22 else None)
tree(1.5,5.4,1.0,1); tree(-1.2,4.6,.9,0); tree(4.2,6.6,1.0,'p'); tree(-12.6,2.4,1.1,'p'); tree(-3.3,10.5,1.2,2)
def tuft(m,n,h,rad):
    v=[];f=[]
    for i in range(n):
        a=R()*6.28; r=R()*rad; p=Vector((r*cos(a),r*sin(a),0)); d=Vector((random.gauss(0,.35),random.gauss(0,.35),1))*h*(.5+R()*.6); w=Vector((cos(a+1),sin(a+1),0))*.011; k=len(v)
        v+=[p-w,p+w,p+d*.6+w*.7,p+d+Vector((d.x,d.y,0))*.6]; f.append((k,k+1,k+2,k+3))
    return mesh(v,f,m,None,False,False)
TF=[tuft('grass',90,.26,.24),tuft('grass',70,.36,.2),tuft('leaf2',60,.2,.25)]
FL=[]
for m in('sari','pink'):
    g=[]
    for i in range(16): g.append(((random.uniform(-.2,.2),random.uniform(-.2,.2),.22+R()*.12),.03))
    FL.append(leafblob(m,130,g,.03))
BU=leafblob('leaf2',900,[((random.uniform(-.3,.3),random.uniform(-.3,.3),.2+R()*.2),.26) for _ in range(5)],.09)
for q in TF+FL+[BU]: q.location=HID
PLC={}
def put(k,l,sc_): PLC.setdefault(k,[]).append((l,R()*6.28,sc_))
for i in range(9000):
    near=i<6000; x=random.uniform(-4.2,9) if near else random.uniform(5,TOPX+4); y=random.uniform(-3.0,6) if near else random.uniform(-8,9); z=H(x,y)
    if -.45<y<2.05 and x>-.6 or z<.1: continue                     # stairs and pipe corridor stay clear
    if -.6<x<6 and -1.25<y<0: continue
    if x<0 and -1.5<y<.1 and R()<.75: continue
    if -1.9<x<0 and -.9<y<1.9: continue
    front=y<0; put(('t',i%3),(x,y,z-.02),random.uniform(.6,1.1)*(1 if near else 1.6)*(.6 if front and x<9 else 1))
    if i%24==0: put(('f',i//24%2),(x,y,z),1.1)
    if i%19==0 and (y>2.6 or (y<-2.2 and x>8)): put(('b',0),(x,y,z),random.uniform(.7,1.5)*(1 if near else 1.5))
for i in range(420):
    x=random.uniform(-14,40); y=random.uniform(6.5,34); z=H(x,y)
    if z>2.2: put(('b',0),(x,y,z-.1),random.uniform(1.5,3.6))
for (k,j),pl in PLC.items(): scatter({'t':TF,'f':FL,'b':[BU]}[k][j],pl,{'t':('grass','grass','leaf2'),'f':('sari','pink'),'b':('leaf2',)}[k][j])
# house and tank on the hill top
hx,hy,hz=TOPX+5,2.2,TOPZ-.1
h=bpy.data.objects.new('house',None); col.objects.link(h); h.location=(hx,hy,hz); h.rotation_euler=(0,0,-.25); h.scale=(1.25,)*3
box((0,0,-.6),(6.4,9.4,1.6),'stone',h); box((.4,0,1.6),(5,8,3),'wall',h)
def roof(cx,z,wx,wy,hh,th=.16):
    for s in(-1,1): mesh([(cx+s*wx,-wy,z),(cx+s*wx,wy,z),(cx,wy*.72,z+hh),(cx,-wy*.72,z+hh),(cx+s*wx,-wy,z-th),(cx+s*wx,wy,z-th),(cx,wy*.72,z+hh-th),(cx,-wy*.72,z+hh-th)],[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(0,3,7,4)],'roof',h)
    for s in(-1,1): mesh([(cx-wx,s*wy,z),(cx+wx,s*wy,z),(cx,s*wy*.72,z+hh)],[(0,1,2)],'roof',h)
roof(.4,3.0,3.5,5.0,2.1)
for i in range(6): cyl((-3,-4.2+i*1.68,.2),(-3,-4.2+i*1.68,2.85),.1,'wood',h,n=12)
box((-2.15,0,.95),(.1,1.1,2.1),'wood',h)
for y in(-2.6,2.6): box((-2.14,y,1.65),(.1,1.35,1.2),'wood',h); box((-2.2,y,1.65),(.06,1.1,.95),'lamp',h)
tk=(TOPX+2.2,-4.6,TOPZ)
for a in(-.7,.7):
    for b in(-.7,.7): cyl((tk[0]+a,tk[1]+b,tk[2]-2),(tk[0]+a,tk[1]+b,tk[2]+2.2),.09,'stone',n=8)
box((tk[0],tk[1],tk[2]+2.3),(1.9,1.9,.16),'stone'); o=lathe([(0,0),(.8,0),(.8,.1),(.76,.2),(.8,.3),(.76,.6),(.8,.7),(.76,1),(.8,1.1),(.78,1.35),(.35,1.6),(.35,1.72),(0,1.75)],'black'); o.location=(tk[0],tk[1],tk[2]+2.38)

# ---------------------------------------------------------------- electric motor
use(MOT); mr=bpy.data.objects.new('mr',None); col.objects.link(mr); mr.location=(-1.35,-.72,.62); mr.rotation_euler=(0,0,.12)
box((0,0,-.42),(1.5,.8,.14),'stone',mr,.03); box((.15,0,-.31),(.8,.5,.06),'dsteel',mr,.01)
cyl((-.18,0,0),(.52,0,0),.25,'motor',mr,n=48)
for i in range(30):
    a=2*pi*i/30
    if abs(cos(a-pi/2))>.985 and sin(a)>0: continue
    f=box((.17,.272*cos(a),.272*sin(a)),(.62,.012,.06),'motor',mr); f.rotation_euler=(a-pi/2,0,0)
for x in(-.2,.52): cyl((x,0,0),(x+.05,0,0),.31,'motor',mr,n=48)
cyl((.57,0,0),(.76,0,0),.3,'black',mr,.28,48,False); FAN=bpy.data.objects.new('fan',None); col.objects.link(FAN); FAN.parent=mr; FAN.location=(.7,0,0)
for i in range(7): b=box((0,.13*cos(i*2*pi/7),.13*sin(i*2*pi/7)),(.02,.2,.09),'copper',FAN); b.rotation_euler=(i*2*pi/7+.0,.5,0)
for r in(.08,.14,.2,.26): torus((.765,0,0),r,.006,'dsteel',(1,0,0),mr,k=6)
for i in range(6): a=i*pi/6; cyl((.765,.28*cos(a),.28*sin(a)),(.765,-.28*cos(a),-.28*sin(a)),.006,'dsteel',mr,n=6)
box((.15,0,.33),(.32,.2,.16),'motor',mr,.02); box((.15,0,.42),(.34,.22,.02),'dsteel',mr,.005)
o=lathe([(0,-.13),(.2,-.13),(.31,-.09),(.33,0),(.31,.09),(.2,.13),(0,.13)],'motor',mr); o.rotation_euler=(0,pi/2,0); o.location=(-.36,0,-.02)
for i in range(8): a=i*pi/4; o=ball((-.24,.27*cos(a),-.02+.27*sin(a)),.025,'steel',mr,sub=2)
cyl((-.36,0,.25),(-.36,0,.5),.1,'steel',mr); cyl((-.36,0,.28),(-.36,0,.34),.15,'brass',mr)
path(spline([(-.36,0,.48),(-.36,0,.68),(-.24,.03,.84),(0,.08,.86),(.5,.2,.8),(1.0,.36,.44),(1.45,.4,.34)],7),.095,'steel',parent=mr)
cyl((-.5,0,-.02),(-1.6,-.05,-.12),.1,'steel',mr); cyl((-.56,0,-.02),(-.48,0,-.02),.15,'brass',mr)
path(spline([(.2,-.1,.36),(.3,-.3,.3),(.4,-.5,-.2),(1.0,-.5,-.38),(2.0,.2,-.3)],7),.018,'red',4,mr)
cyl((-.36,-.32,.05),(-.36,-.37,.05),.1,'brass',mr); cyl((-.36,-.372,.05),(-.36,-.376,.05),.085,'white',mr); NED=box((0,0,.03),(.008,.004,.07),'red',None); 
piv=bpy.data.objects.new('piv',None); col.objects.link(piv); piv.parent=mr; piv.location=(-.36,-.38,.05); NED.parent=piv

# ---------------------------------------------------------------- person carrying two kudams (seen mostly from behind)
use(PER); KP=[(0,0),(.1,0),(.165,.05),(.195,.14),(.185,.23),(.13,.31),(.068,.35),(.058,.385),(.075,.42),(.1,.44),(.094,.445),(.066,.425),(.05,.38)]
PR=bpy.data.objects.new('pr',None); col.objects.link(PR)
def limb(r1,r2,L,m): return lathe([(0,-r1*.9),(r1*.7,-r1*.65),(r1,0),(lerp(r1,r2,.35)*1.06,L*.35),(r2,L),(r2*.7,L+r2*.65),(0,L+r2*.9)],m,PR,20)
def ls(o,a,b): aim(o,a,b,(Vector(b)-Vector(a)).length)
TOR=lathe(spline([(.0,.0),(.15,.0),(.165,.12),(.17,.25),(.2,.42),(.205,.5),(.15,.575),(.07,.61),(.06,.63)],4),'shirt',PR,36,.68,1.12)
NECK=limb(.055,.055,.12,'skin'); HEAD=ball((0,0,0),.112,'skin',PR,(1.05,.88,1.18),4); HAIR=ball((0,0,0),.121,'hair',PR,(1.02,.92,1.05),4)
EARS=[ball((0,0,0),.028,'skin',PR,(.7,.45,1.1),2) for _ in(0,1)]
UA=[limb(.062,.05,.27,'shirt') for _ in(0,1)]; FA=[limb(.043,.032,.26,'skin') for _ in(0,1)]; HN=[ball((0,0,0),.05,'skin',PR,(.9,.6,1.2),3) for _ in(0,1)]
TH=[limb(.09,.06,.42,'cloth') for _ in(0,1)]; SN=[limb(.058,.034,.42,'skin') for _ in(0,1)]; FT=[ball((0,0,0),.1,'skin',PR,(1.25,.46,.36),3) for _ in(0,1)]
def skirt():
    n=60;v=[];K=7
    for k in range(K):
        t=k/(K-1); r=lerp(.165,.235,t**.8)
        for i in range(n): a=2*pi*i/n; q=r*(1+.045*t*sin(a*14)+.02*t*sin(a*5)); v.append((q*cos(a)*.86,q*sin(a)*1.05,-.5*t))
    return mesh(v,[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(K-1) for i in range(n)],'cloth',PR,True)
SK=skirt(); SKV=[v.co.copy() for v in SK.data.vertices]; KU=[lathe(spline(KP,3),m,PR) for m in('pot1','pot2')]
def person(st):
    """st = number of steps climbed (float); feet land on successive steps"""
    k=math.floor(st); t=st-k; root=Vector((st*RUN+.02,.95,st*RISE)); PR.location=(0,0,0); feet=[None,None]
    base=lambda n:Vector(((n-1)*RUN+.2,0,n*RISE+.035)) if n>0 else Vector(((n-1)*RUN+.2,0,.13))
    for s in(0,1):
        side=(-1,1)[s]*.1
        n0=k if k%2==s else k-1
        if k%2==s: p=base(k+0)                               # support foot
        else:
            q=sm(t,.05,.85); p=base(k-1).lerp(base(k+1),q); p.z+=.16*sin(pi*q)
        feet[s]=p+Vector((0,.95+side,0))
    hip=Vector((lerp((k-1)*RUN+.12,k*RUN+.12,sm(t)),.95+.025*cos(pi*st),lerp(k*RISE,(k+1)*RISE,sm(t,.1,.95))+.74+.02*sin(2*pi*t)))
    lean=Matrix.Rotation(.2,3,'Y')@Matrix.Rotation(.05*sin(pi*st),3,'X')
    for s in(0,1):
        side=(-1,1)[s]; h=hip+Vector((0,side*.09,0)); f=feet[s]+Vector((-.04,0,.05)); d=f-h; L=min(d.length,.86); m=h+d*.5; b=math.sqrt(max(.43**2-(L/2)**2,.0004)); kn=m+Vector((-d.z,0,d.x)).normalized()*b*(1)
        if kn.x<m.x: kn=m-(kn-m)
        ls2(TH[s],h,kn,.42); ls2(SN[s],kn,f,.42); FT[s].location=feet[s]+Vector((.05,0,.02))
        sh=hip+lean@Vector((0,side*.215,.5)); hd=hip+Vector((.03,side*.34,-.0-.02))+Vector((.035*sin(pi*st*1+s*pi),0,0)); el=(sh+hd)/2+Vector((-.05,side*.03,0))
        ls2(UA[s],sh,el,.27); ls2(FA[s],el,hd,.26); HN[s].location=hd+Vector((.0,0,-.04)); KU[s].location=hd+Vector((.01,side*.045,-.47)); KU[s].rotation_euler=(side*.05,.05*sin(pi*st+s),st*.2)
    TOR.location=hip+Vector((0,0,-.05)); TOR.rotation_mode='QUATERNION'; TOR.rotation_quaternion=lean.to_quaternion()
    nk=hip+lean@Vector((0,0,.56)); hc=nk+Vector((.055,0,.2)); ls2(NECK,nk,hc-Vector((.01,0,.07)),.12); HEAD.location=hc; HAIR.location=hc+Vector((-.022,0,.026))
    for s in(0,1): EARS[s].location=hc+Vector((0,(-1,1)[s]*.1,-.01))
    SK.location=hip+Vector((0,0,.06)); a=(feet[0].x+feet[1].x)/2-hip.x; sp=abs(feet[0].x-feet[1].x)
    for v,c in zip(SK.data.vertices,SKV):
        u=-c.z/.5; v.co=(c.x*(1+u*sp*.95)+u*(a*.45+.05),c.y,c.z+u*u*.06*(1 if c.x>0 else 0))
    SK.data.update()
def ls2(o,a,b,L0): aim(o,a,b,L0)

# ---------------------------------------------------------------- kitchen (own space at y=300)
use(KIT); K=bpy.data.objects.new('K',None); col.objects.link(K); K.location=(0,300,0)
W,Z0,Z1=1.15,1.32,2.75
for c,s in(((-2.6,.1,1.7),(2.9,.2,3.6)),((2.6,.1,1.7),(2.9,.2,3.6)),((0,.1,.61),(2.3,.2,1.42)),((0,.1,3.2),(2.3,.2,.9))): box(c,s,'wall2',K)
for x in(-W,W): box((x,.02,(Z0+Z1)/2),(.12,.26,Z1-Z0+.12),'wood',K,.01)
for z in(Z0,Z1): box((0,.0,z),(2*W+.24,.34 if z==Z0 else .26,.1),'wood',K,.01)
for i in range(1,8): cyl((-W+i*2*W/8,.08,Z0),(-W+i*2*W/8,.08,Z1),.014,'black',K,n=10)
for z in(1.8,2.28): box((0,.08,z),(2*W,.02,.03),'black',K)
M['tile']=objrand(mat('tile',(.03,.2,.19),.15),.18); t0=box(HID,(.15,.02,.15),'tile',None,.008)
for i in range(-14,15):
    for j in range(3): q=inst(t0,(i*.156,-.01,.94+j*.156)); q.parent=K
box((0,-.5,.8),(5,1.1,.12),'counter',K,.02); box((0,-.45,.3),(5,.9,.9),'wood',K)
# tap
path(spline([(0,.0,1.24),(0,-.2,1.24),(0,-.3,1.27),(0,-.36,1.33),(0,-.44,1.35),(0,-.5,1.3),(0,-.51,1.2)],7),.032,'brass',parent=K); cyl((0,-.51,1.155),(0,-.51,1.21),.045,'brass',K); cyl((0,-.02,1.24),(0,-.06,1.24),.07,'brass',K)
cyl((0,-.2,1.24),(0,-.2,1.35),.03,'brass',K); path([(-.1,-.2,1.37),(.1,-.2,1.37)],.018,'red',parent=K); ball((.1,-.2,1.37),.026,'red',K); ball((-.1,-.2,1.37),.026,'red',K)
POT=lathe(spline(KP,4),'steel',K,64); POT.location=(0,-.51,.86); POT.scale=(.55,.55,.55)
KU2=[lathe(spline(KP,4),m,K,64) for m in('pot1','pot2')]
for o,p in zip(KU2,((-.27,-.72,.86),(.25,-.78,.86))): o.location=p; o.scale=(.72,.72,.72)
DR=ball((0,0,0),.012,'drop',K,(1,1,1.4),2)
PS=lathe([(0,0),(.09,0),(.12,.16),(.13,.16),(.13,.19),(.1,.19)],'roof',K); PS.location=(-.95,-.12,1.37); o=leafblob('leaf2',500,[((-.95,-.12,1.75),.15),((-.88,-.1,1.9),.1),((-1.0,-.14,1.88),.1)],.035); o.parent=K
# bulb and switch
cyl((.62,-.35,2.6),(.62,-.35,4),.008,'black',K,n=8); cyl((.62,-.35,2.5),(.62,-.35,2.6),.035,'black',K); BM=mat('bulb',(1,.72,.35),.3,0,14); M['bulb']=BM; ball((.62,-.35,2.42),.075,'bulb',K,(1,1,1.2),3)
if os.path.exists('build/backdrop.png') and not A.backdrop:
    M['bd']=img_mat('bd','build/backdrop.png',1.5); me=bpy.data.meshes.new('bd'); me.from_pydata([(-2.8,2.2,-.15),(2.8,2.2,-.15),(2.8,2.2,4.05),(-2.8,2.2,4.05)],[],[(0,1,2,3)]); u=me.uv_layers.new()
    for l,c in zip(u.data,((0,0),(1,0),(1,1),(0,1))): l.uv=c
    link(me,'bd',K)
M['bill']=img_mat('bill','build/bill.png',0); me=bpy.data.meshes.new('bill'); n=14
me.from_pydata([(i/n*.45-.225,.012*sin(i/n*pi)*(1+j/n),j/n*.6-.3) for j in range(n+1) for i in range(n+1)],[],[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)]); u=me.uv_layers.new()
for l in me.loops: v=me.vertices[l.vertex_index].co; u.data[l.index].uv=((v.x+.225)/.45,(v.z+.3)/.6)
BILL=link(me,'bill',K,True)
def lamp(kind,loc,e,size,c,rot=None,parent=None):
    d=bpy.data.lights.new('l',kind); d.energy=e; d.color=c
    if kind=='AREA': d.size=size
    elif kind=='POINT': d.shadow_soft_size=size
    o=bpy.data.objects.new('l',d); col.objects.link(o); o.location=loc; o.parent=parent
    if rot: o.rotation_euler=rot
    return o
LW=lamp('AREA',(0,.5,2.1),60,2,(.8,.9,1),(-pi/2,0,0),K); LB=lamp('POINT',(.62,-.36,2.3),45,.08,(1,.68,.36),None,K); LF=lamp('AREA',(-1.4,-2.6,2.6),40,1.5,(1,.86,.7),(math.radians(58),0,math.radians(-28)),K)

# ---------------------------------------------------------------- light, camera, render settings
use(EXT); sd=bpy.data.lights.new('sun','SUN'); sun=bpy.data.objects.new('sun',sd); sc.collection.objects.link(sun); sd.angle=.02
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; nt=wd.node_tree; bg=nt.nodes['Background']; N=nt.nodes.new; tc=N('ShaderNodeTexCoord'); sx=N('ShaderNodeSeparateXYZ'); rp=N('ShaderNodeValToRGB'); mx=N('ShaderNodeMixRGB'); cn=N('ShaderNodeTexNoise'); cr=N('ShaderNodeValToRGB'); mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,2.6)
L=nt.links.new; L(tc.outputs['Generated'],sx.inputs[0]); L(sx.outputs[2],rp.inputs[0]); L(tc.outputs['Generated'],mp.inputs[0]); L(mp.outputs[0],cn.inputs[0]); cn.inputs['Scale'].default_value=2.6; cn.inputs['Detail'].default_value=8
L(cn.outputs[0],cr.inputs[0]); cr.color_ramp.elements[0].position=.5; cr.color_ramp.elements[1].position=.72; L(cr.outputs[0],mx.inputs[0]); L(rp.outputs[0],mx.inputs[1]); L(mx.outputs[0],bg.inputs[0])
def sky(mode):
    e=rp.color_ramp.elements
    if mode=='day': e[0].color=(.62,.78,.86,1); e[1].color=(.1,.28,.62,1); mx.inputs[2].default_value=(.95,.96,.97,1); bg.inputs[1].default_value=.95; sd.energy=4.4; sd.color=(1,.9,.74); sun.rotation_euler=Vector((.62,-.5,.75)).to_track_quat('Z','Y').to_euler() if 0 else Vector((-.45,-.62,.75)).to_track_quat('Z','Y').to_euler()
    else: e[0].color=(.95,.5,.25,1); e[1].color=(.1,.16,.4,1); mx.inputs[2].default_value=(.95,.55,.4,1); bg.inputs[1].default_value=.55; sd.energy=2.6; sd.color=(1,.55,.28); sun.rotation_euler=Vector((-.75,-.45,.34)).to_track_quat('Z','Y').to_euler()
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam; cd.sensor_fit='VERTICAL'; cd.clip_end=400
def look(p,t,fov,f=None):
    p,t=Vector(p),Vector(t); cam.location=p; cam.rotation_euler=(t-p).to_track_quat('-Z','Y').to_euler(); cd.angle=math.radians(fov); cd.dof.use_dof=f is not None
    if f: cd.dof.aperture_fstop=f; cd.dof.focus_distance=(t-p).length
r=sc.render; r.engine='CYCLES'; r.resolution_x=720; r.resolution_y=1280; r.resolution_percentage=A.scale; r.use_persistent_data=True
if A.threads: r.threads_mode='FIXED'; r.threads=A.threads
c=sc.cycles; c.device='CPU'; c.samples=A.samples; c.use_adaptive_sampling=True; c.adaptive_threshold=.05; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=3; c.diffuse_bounces=2; c.glossy_bounces=2; c.transparent_max_bounces=6; c.transmission_bounces=2; c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=3
sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=.4; sc.view_settings.look='AgX - Medium High Contrast'; r.image_settings.file_format='PNG'

# ---------------------------------------------------------------- per-frame state
def show(ext=False,kit=False,mot=False,per=False): EXT.hide_render=not ext; KIT.hide_render=not kit; MOT.hide_render=not mot; PER.hide_render=not per; sun.hide_render=kit
def dam(p,z):
    """p: 0..1 stones laid; z: pool level"""
    n=len(DAM)
    for i,(o,t,_) in enumerate(DAM):
        q=clamp((p*1.12*n-i)/(n*.12)); o.location=t+Vector((0,0,1.4*(1-q)**2)) if q>0 else HID
    pool.location=(0,0,z); fall.location=(0,0,0) if p>=1 and z>1.96 else HID; fall0.location=(0,0,0) if p<=0 else HID
def spray(t,x0,x1,on,y=-1.45):
    for o,a,b,c in FO:
        if not on: o.location=HID; continue
        q=(t*1.6+a)%1; o.location=(lerp(x0,x1,b)+(c-.5)*.3*q,y-.1-q*.7*c,-.12+.5*sin(pi*q)*c*.6); o.scale=[(1-q*.7)*(.5+c)]*3
def lvl(k,z,s,a):
    """yellow level line from the pool to the water in the pipe, with the step number"""
    global LAB; LAB=None; hl.location=HID; aim(level,HID,HID+Vector((1,0,0)),1)
    if a<=0: return
    e=pat(s); p=Vector((-4.6,-1.2,z)); aim(level,p,p.lerp(Vector((e.x,-.42,z)),sm(a)),1)
    if a>.5: x=(k-1)*RUN+RUN/2; hl.location=(x,.9,z+.012); LAB=(k,(x,.6,z+.25),sm(a,.5,1))
def capt(sid,i): return SH[sid]['caps'][i][0]-SH[sid]['start']
XP=-2.6
def state(f):
    t=f/FPS; s=next((s for s in T['shots'] if s['start']<=t<s['end']),T['shots'][-1]); i=s['id']; u=t-s['start']; D=s['end']-s['start']; q=u/D
    for m,sp in FLOW: m.inputs['Location'].default_value=[k*t for k in sp]
    sky('day'); wb=1
    S2=s_at_z(.5); S8=s_at_z(2.0)
    if i in('kitchen','bill','dark'):
        show(kit=True); BILL.location=HID; bg.inputs[1].default_value=.25; LW.data.energy=60; LB.data.energy=0; LF.data.energy=75; BM.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=0
        for o in KU2: o.hide_render=i!='dark'
        o=lambda x,y,z:Vector((x,300+y,z))
        if i=='kitchen':
            k=1-sm(u,capt('kitchen',1)-.5,capt('kitchen',1)+.45); e=sm(q)          # window first, then down to the dry tap
            look(o(.18-.1*e,-2.5+.3*e,1.75-.2*(1-k)),o(0,-.2*(1-k),lerp(1.13,1.92,k)),lerp(33,46,k)); d=(u-capt('kitchen',1))/.55
            z=1.15-(.0 if d<0 else min(d,1)**2*.26); DR.location=(0,-.51,z) if d<1 else (0,0,-9); DR.scale=[sm(u,capt('kitchen',1)-.6,capt('kitchen',1))]*3
        elif i=='bill':
            k=sm(u,0,.35); look(o(0,-2.75+.2*q,1.75),o(0,0,1.75),43,3.2); cd.dof.focus_distance=1.1
            BILL.location=(0,-1.62-.0*q,lerp(1.0,1.74,k)); BILL.rotation_euler=(-.05,.05+.03*sin(u*2.2),.12-.08*q); LB.data.energy=45; BM.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=14; LF.data.energy=55
        else:
            off=u>.62; e=sm(u,.75,1.35); look(o(.3-.25*e,-2.7,2.0-.45*e),o(.35*(1-e),-.4,lerp(2.1,1.13,e)),lerp(34,36,e)); DR.location=(0,0,-9)
            LB.data.energy=0 if off else 60; BM.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=0 if off else 14; LW.data.energy=26 if off else 40; LF.data.energy=13 if off else 30; LF.data.color=(.5,.65,1) if off else (1,.86,.7); bg.inputs[1].default_value=.12
            bd=M.get('bd'); 
            if bd: bd.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.42
        if i!='dark':
            LF.data.color=(1,.86,.7)
            if 'bd' in M: M['bd'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.5
        return
    show(ext=True)
    if i=='climb':
        PER.hide_render=False; dam(0,.5); set_fluid(.02); men.location=HID; pipe_hidden(True); lvl(2,0,1,0); spray(t,-9,-5,True)
        c1=capt('climb',1)-.08
        if u<c1: st=4.2+u*1.7; person(st); x=st*RUN; look((x-3.0,-.15,x*.625+1.75),(x+.12,.95,x*.625+.82),40)
        else: st=5.6+u*1.7; person(st); e=(u-c1)/(D-c1); look((-3.6-.4*e,-2.2,1.5),(9.5,1.1,lerp(6.2,8.4,sm(e))),50)
        return
    pipe_hidden(False)
    if i=='pipe':
        dam(0,.5); spray(t,-9,-5,False); a=capt('pipe',1); b=capt('pipe',2); p=sm(u,.35,a+1.05); s=lerp(.02,S2,p)+.10*math.exp(-3*max(0,u-a-1.05))*sin(9*max(0,u-a-1.05)); set_fluid(s)
        w=sm(u,b-.55,b+.35); fr=pat(min(s+.3,S2)); near=lerp(0,1,sm(p,.0,1)); fx=XP+.25*math.log(1+math.exp(min(60,(fr.x-XP)/.25))); c1=Vector((fx+1.0,-5.2,2.7)); t1=Vector((fx+.1,-.55,.55))   # smooth start right of the ledge
        look(c1.lerp(Vector((5.2,-6.2,4.4)),w),t1.lerp(Vector((-.75,-.3,.85)),w),lerp(40,48,w)); lvl(2,.5,s,sm(u,b-.35,b+.35))
    elif i=='dam':
        b=capt('dam',1); p=clamp(u/(b-.05)); z=lerp(.5,2.0,sm(u,b-.35,b+.95)); dam(p,z); s=s_at_z(z); set_fluid(s); spray(t,-8,-6.2,u>b+1.0)
        e=sm(q); look(Vector((5.2,-6.4,4.9)).lerp(Vector((7.4,-6.9,6.2)),e),Vector((-3.4,-.4,.95)).lerp(Vector((-.5,-.1,1.35)),sm(u,b-.6,b+.6)),lerp(46,63,sm(q,.1,.85))); lvl(8,2.0,s,sm(u,b+.75,b+1.3))
    elif i=='motor':
        dam(1,2.0); spray(t,-8,-6.2,True); MOT.hide_render=False; lvl(2,0,1,0); FAN.rotation_euler=(t*31,0,0); mr.location=(-1.35,-.72,.62+.0035*sin(t*90)); piv.rotation_euler=(0,-1.2+2.1*sm(u,0,.8)+.05*sin(t*40),0)
        cut=1.45
        if u<cut: set_fluid(S8); e=u/cut; look((-.1+.25*e,-3.25,1.65),(-1.2,-.6,.78),38,5.6)
        else: e=(u-cut)/(D-cut); s=lerp(s_at_z(2.6),s_at_z(10.5),e**1.15); set_fluid(s); p=pat(s); look((p.x-3.4,-5.0-e,p.z+2.3),(p.x+.35,.2,p.z+.1),46)
    else:
        sky('eve'); dam(1,2.0); spray(t,-8,-6.2,True); set_fluid(S8); e=sm(q); lvl(8,2.0,S8,0)
        look(Vector((-5.2,-5.6,2.6)).lerp(Vector((-3.4,-4.6,3.0)),e),Vector((1.4,-.2,1.6)).lerp(Vector((16,1.2,10.4)),sm(u,.45,D-1.1)),lerp(46,42,e))
if any(x['id']=='cycle1' for x in T['shots']): exec(compile(open('rig.py').read(),'rig.py','exec'))
def render(p): r.filepath=os.path.abspath(p); bpy.ops.render.render(write_still=True)
if A.backdrop:
    state(int((SH['pipe']['start']+.05)*FPS)); show(ext=True); lvl(2,0,1,0); pipe_hidden(True); men.location=HID
    r.resolution_x,r.resolution_y=1280,960; look((14,-9,15),(-30,-7.5,1.5),50); render('build/backdrop.png'); raise SystemExit
if A.labels:                                                  # screen positions of the step labels for finish.py
    from bpy_extras.object_utils import world_to_camera_view as w2c
    out={}
    for f in range(int(T['total']*FPS)):
        LAB=None; state(f)
        if LAB: bpy.context.view_layer.update(); v=w2c(sc,cam,Vector(LAB[1])); out[f]=[LAB[0],round(v.x,4),round(1-v.y,4),round(LAB[2],3)]
    json.dump(out,open('build/labels.json','w')); raise SystemExit
os.makedirs(A.out,exist_ok=True)
if A.list: FR=[int(x) for x in A.list.split(',')]
else: a,b,s=map(int,A.frames.split(':')); FR=range(a,b,s)
import time
for f in FR:
    p=f'{A.out}/{f:04d}.png'
    if os.path.exists(p) and not A.list: continue
    t0=time.time(); state(f); t1=time.time(); bpy.context.view_layer.update(); t2=time.time(); render(p[:-4]+'_.png' if not A.list else p)
    if not A.list: os.replace(p[:-4]+'_.png',p)
    print('FRAME',f,round(t1-t0,2),round(t2-t1,2),round(time.time()-t0,2),flush=True)
