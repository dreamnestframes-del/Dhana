"""Aircraft-carrier arrested landing, built and rendered entirely in code with Blender (bpy).
usage: scene.py timing.json outdir --frames a:b:step [--scale 100] [--samples 12] [--threads 4]
Units are metres. The jet moves along +X, the camera side of the ship is -Y."""
import bpy,bmesh,json,math,os,sys,argparse,random
from mathutils import Vector,Matrix
ap=argparse.ArgumentParser()
ap.add_argument('timing');ap.add_argument('out');ap.add_argument('--frames',default='0:0:1')
ap.add_argument('--list');ap.add_argument('--scale',type=int,default=100)
ap.add_argument('--samples',type=int,default=5);ap.add_argument('--threads',type=int,default=0)
A=ap.parse_args(); FPS=24
T=json.load(open(A.timing)); SH={s['id']:s for s in T['shots']}
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; col=sc.collection; random.seed(4)
pi=math.pi; sin=math.sin; cos=math.cos
def clamp(x,a=0,b=1): return max(a,min(b,x))
def lerp(a,b,t): return a+(b-a)*t
def sm(x,a=0,b=1): t=clamp((x-a)/(b-a)); return t*t*(3-2*t)
def lv(a,b,t): return Vector(a).lerp(Vector(b),t)

# ---------- materials
def mat(name,c,rough=.5,metal=0,emit=0,alpha=1,bump=None,trans=0,noise=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal; b.inputs['Alpha'].default_value=alpha
    b.inputs['Transmission Weight'].default_value=trans
    if emit: b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=emit
    if bump or noise:
        tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise')
        nt.links.new(tc.outputs['Object'],n.inputs['Vector'])
        n.inputs['Scale'].default_value=(bump or noise)[0]; n.inputs['Detail'].default_value=5
        if bump:
            bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump[1]; bp.inputs['Distance'].default_value=.05
            nt.links.new(n.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
        if noise:
            r=nt.nodes.new('ShaderNodeValToRGB'); k=noise[1]
            r.color_ramp.elements[0].position=.35; r.color_ramp.elements[1].position=.68
            r.color_ramp.elements[0].color=(*[x*(1-k) for x in c],1); r.color_ramp.elements[1].color=(*[min(1,x*(1+k)) for x in c],1)
            nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color'])
    return m
M=dict(
 body=mat('body',(.33,.37,.42),.42,.15,noise=(.7,.13)), dark=mat('dark',(.05,.055,.065),.5,.3),
 trim=mat('trim',(.2,.23,.27),.45,.2), nozzle=mat('nozzle',(.16,.13,.12),.35,.9),
 glass=mat('glass',(.03,.05,.07),.05,.6), tyre=mat('tyre',(.012,.012,.014),.8),
 strut=mat('strut',(.75,.77,.8),.3,.5), glow=mat('glow',(1,.28,.05),.5,0,7), core=mat('core',(1,.75,.4),.5,0,14),
 deck=mat('deck',(.035,.04,.05),.75,0,noise=(.16,.4),bump=(6,.5)), white=mat('white',(.75,.75,.72),.6),
 yellow=mat('yellow',(.85,.5,.04),.6), red=mat('red',(.6,.05,.04),.6),
 hull=mat('hull',(.075,.1,.14),.55,.2,noise=(.2,.25)), panel=mat('panel',(.12,.16,.21),.5,.3),
 isl=mat('isl',(.3,.34,.39),.55,.1), win=mat('win',(.02,.04,.06),.1,.5),
 steel=mat('steel',(.5,.53,.57),.28,.9), dsteel=mat('dsteel',(.17,.19,.22),.35,.8),
 orange=mat('orange',(.9,.36,.04),.4,.2), wire=mat('wire',(.95,.12,.06),.4,0,.9), bead=mat('bead',(1,.82,.45),.4,0,7),
 fluid=mat('fluid',(.004,.2,.34),.12,0,.22), drop=mat('drop',(.45,.95,1),.3,0,4),
 saff=mat('saff',(.95,.3,.03),.5), green=mat('green',(.02,.3,.06),.5), blue=mat('blue',(.02,.05,.35),.5),
 hookm=mat('hookm',(.9,.9,.88),.35,.3), spark=mat('spark',(1,.6,.2),.5,0,25), foam=mat('foam',(.7,.78,.8),.8))
def thin_glass():
    m=bpy.data.materials.new('tube'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new('ShaderNodeOutputMaterial'); mx=nt.nodes.new('ShaderNodeMixShader'); tr=nt.nodes.new('ShaderNodeBsdfTransparent')
    g=nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.08
    f=nt.nodes.new('ShaderNodeLayerWeight'); f.inputs[0].default_value=.25
    tr.inputs[0].default_value=(.86,.96,1,1)
    nt.links.new(f.outputs['Facing'],mx.inputs[0]); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(g.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],o.inputs[0]); return m
M['tube']=thin_glass()
def flame_mat():
    m=bpy.data.materials.new('flame'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new
    o=N('ShaderNodeOutputMaterial'); a=N('ShaderNodeAddShader'); t=N('ShaderNodeBsdfTransparent'); e=N('ShaderNodeEmission')
    tc=N('ShaderNodeTexCoord'); sp=N('ShaderNodeSeparateXYZ'); r=N('ShaderNodeValToRGB'); mr=N('ShaderNodeMapRange')
    mr.inputs[1].default_value=-6; mr.inputs[2].default_value=0
    r.color_ramp.elements[0].color=(0,0,0,1); r.color_ramp.elements[1].color=(1,.55,.25,1)
    x=r.color_ramp.elements.new(.55); x.color=(.35,.09,.03,1)
    e.inputs[1].default_value=2.2
    L(tc.outputs['Object'],sp.inputs[0]); L(sp.outputs[0],mr.inputs[0]); L(mr.outputs[0],r.inputs[0]); L(r.outputs[0],e.inputs[0])
    L(t.outputs[0],a.inputs[0]); L(e.outputs[0],a.inputs[1]); L(a.outputs[0],o.inputs[0]); return m
M['flame']=flame_mat()

# ---------- mesh helpers
def link(me,name,m,parent=None,smooth=False):
    o=bpy.data.objects.new(name,me); col.objects.link(o)
    if m: me.materials.append(M[m])
    if smooth:
        for p in me.polygons: p.use_smooth=True
    if parent: o.parent=parent
    return o
def mesh(name,v,f,m,parent=None,smooth=False):
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.update()
    b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(me); b.free()
    return link(me,name,m,parent,smooth)
def box(c,s,m,parent=None,bevel=0,name='box'):
    x,y,z=[k/2 for k in s]
    o=mesh(name,[(i*x,j*y,k*z) for i in(-1,1) for j in(-1,1) for k in(-1,1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,parent)
    o.location=c
    if bevel: q=o.modifiers.new('b','BEVEL'); q.width=bevel; q.segments=2
    return o
def cyl(a,b,r,m,parent=None,r2=None,n=32,caps=True,name='cyl',smooth=True):
    """cylinder/cone between points a and b"""
    a,b=Vector(a),Vector(b); r2=r if r2 is None else r2; L=(b-a).length
    v=[(rr*cos(2*pi*i/n),rr*sin(2*pi*i/n),z) for z,rr in((0,r),(L,r2)) for i in range(n)]
    f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    if caps: f+=[tuple(range(n))[::-1],tuple(range(n,2*n))]
    o=mesh(name,v,f,m,parent)
    if smooth:
        for p in o.data.polygons: p.use_smooth=len(p.vertices)==4
    o.location=a; o.rotation_mode='QUATERNION'; o.rotation_quaternion=(b-a).to_track_quat('Z','Y'); return o
def aim(o,a,b,L0):
    a,b=Vector(a),Vector(b); o.location=a; o.rotation_quaternion=(b-a).to_track_quat('Z','Y'); o.scale=(1,1,(b-a).length/L0)
def loft(rings,m,parent=None,n=36,name='loft',e=2.3,caps=True,thick=0):
    """rings: (x,y,z,halfw,halfh)"""
    v=[];f=[]
    for x,y,z,w,h in rings:
        for i in range(n):
            t=2*pi*i/n; c,s=cos(t),sin(t)
            v.append((x,y+w*math.copysign(abs(c)**(2/e),c),z+h*math.copysign(abs(s)**(2/e),s)))
    for k in range(len(rings)-1):
        for i in range(n): f.append((k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i))
    if caps: f+=[tuple(range(n)),tuple(range(len(v)-n,len(v)))]
    o=mesh(name,v,f,m,parent)
    for p in o.data.polygons: p.use_smooth=len(p.vertices)==4
    return o
def smooth_rings(r,k=5):
    out=[]
    for i in range(len(r)-1):
        p0,p1,p2,p3=r[max(i-1,0)],r[i],r[i+1],r[min(i+2,len(r)-1)]
        for j in range(k):
            t=j/k
            q=[.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3) for a,b,c,d in zip(p0,p1,p2,p3)]
            q[3]=max(q[3],.02);q[4]=max(q[4],.02); out.append(q)
    return out+[r[-1]]
def wing(rle,rte,tle,tte,th,m,parent,tth=.05,name='wing'):
    """aerofoil slab between root and tip chords; thickness direction is perpendicular to the planform"""
    rle,rte,tle,tte=map(Vector,(rle,rte,tle,tte)); nrm=(rte-rle).cross(tle-rle).normalized()
    pr=[(0,0),(.04,.45),(.2,.9),(.45,1),(.75,.6),(1,.06)]; loop=pr+[(a,-b) for a,b in pr[1:]][::-1]
    v=[l.lerp(t,a)+nrm*b*h/2 for l,t,h in((rle,rte,th),(tle,tte,tth)) for a,b in loop]; n=len(loop)
    o=mesh(name,[tuple(x) for x in v],[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n)),tuple(range(n,2*n))],m,parent)
    for p in o.data.polygons: p.use_smooth=len(p.vertices)==4
    return o
def text(s,size,m,parent,mtx,name='txt'):
    c=bpy.data.curves.new(name,'FONT'); c.body=s; c.size=size; c.align_x='CENTER'; c.align_y='CENTER'; c.extrude=.004
    o=bpy.data.objects.new(name,c); col.objects.link(o); c.materials.append(M[m]); o.parent=parent; o.matrix_local=mtx; return o
def path(pts,r,m,name='path',res=6):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=res
    s=c.splines.new('POLY'); s.points.add(len(pts)-1)
    for p,q in zip(s.points,pts): p.co=(*q,1)
    o=bpy.data.objects.new(name,c); col.objects.link(o)
    if m: c.materials.append(M[m])
    return o
def setpath(o,pts):
    for p,q in zip(o.data.splines[0].points,pts): p.co=(*q,1)
    o.data.update_tag()
def along(pts,s):
    for a,b in zip(pts,pts[1:]):
        L=(Vector(b)-Vector(a)).length
        if s<=L: return lv(a,b,s/max(L,1e-6))
        s-=L
    return Vector(pts[-1])
def plen(pts): return sum((Vector(b)-Vector(a)).length for a,b in zip(pts,pts[1:]))
def torus(c,R,r,m,axis,parent=None,n=40,k=12):
    v=[((R+r*cos(b))*cos(a),(R+r*cos(b))*sin(a),r*sin(b)) for a in[2*pi*i/n for i in range(n)] for b in[2*pi*j/k for j in range(k)]]
    f=[(i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k) for i in range(n) for j in range(k)]
    o=mesh('torus',v,f,m,parent,True); o.location=c; o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector(axis).to_track_quat('Z','Y'); return o

# ---------- the jet (origin on the ground below the main wheels)
def build_jet():
    R=bpy.data.objects.new('jet',None); col.objects.link(R); R.rotation_mode='XYZ'; P={}
    loft(smooth_rings([(9.6,0,2.05,.03,.03),(9,0,2.08,.17,.16),(7.8,0,2.15,.42,.4),(6.2,0,2.25,.62,.62),(4.6,0,2.3,.78,.72),(2.6,0,2.3,1.0,.7),(0,0,2.25,1.35,.62),(-3,0,2.2,1.3,.55),(-6,0,2.15,.85,.35),(-7.6,0,2.15,.4,.12)]),'body',R)
    loft([(9.6,0,2.05,.025,.025),(10.9,0,2.03,.01,.01)],'dark',R,n=8)
    loft(smooth_rings([(7.95,0,2.36,.1,.05),(7.2,0,2.62,.36,.32),(6.1,0,2.78,.48,.52),(4.8,0,2.8,.46,.46),(3.2,0,2.75,.3,.2),(2,0,2.7,.1,.06)]),'glass',R,e=2)
    loft([(6.0,0,2.79,.5,.535),(5.88,0,2.79,.5,.535)],'body',R,e=2)
    loft(smooth_rings([(4.2,0,2.7,.5,.3),(2,0,2.7,.62,.24),(-1,0,2.6,.6,.2),(-4,0,2.45,.4,.1)]),'body',R)
    for s in(-1,1):
        loft(smooth_rings([(3.4,s*1.32,1.95,.5,.52),(1.5,s*1.3,1.95,.6,.6),(-1,s*1.1,2,.72,.68),(-4,s*.98,2.05,.76,.74),(-6.4,s*.95,2.05,.72,.72)]),'body',R,e=2.6)
        loft([(3.42,s*1.32,1.95,.43,.45),(3.3,s*1.32,1.95,.43,.45)],'tyre',R,e=2.6)
        # nozzle: petals, burner disc, rings
        n=loft([(-6.4,s*.95,2.05,.7,.7),(-7.1,s*.95,2.05,.68,.68),(-7.9,s*.95,2.05,.55,.55)],'nozzle',R,caps=False,e=2)
        q=n.modifiers.new('s','SOLIDIFY'); q.thickness=.07
        for i in range(16):
            a=2*pi*i/16; cyl((-6.5,s*.95+.71*cos(a),2.05+.71*sin(a)),(-7.88,s*.95+.565*cos(a),2.05+.565*sin(a)),.03,'dark',R,n=6)
        torus((-6.45,s*.95,2.05),.71,.05,'steel',(1,0,0),R)
        cyl((-6.75,s*.95,2.05),(-6.8,s*.95,2.05),.62,'glow',R)
        for r in(.18,.34,.5): torus((-6.86,s*.95,2.05),r,.02,'nozzle',(1,0,0),R,k=6)
        cyl((-6.8,s*.95,2.05),(-6.84,s*.95,2.05),.12,'core',R)
        fl=loft([(0,0,0,.46,.46),(-1.5,0,0,.42,.42),(-3.5,0,0,.25,.25),(-6,0,0,.03,.03)],'flame',R,caps=False,e=2,name='flame'); fl.location=(-7.7,s*.95,2.05); P.setdefault('flame',[]).append(fl)
        # wings, strakes, tails
        wing((6,s*.62,2.4),(1,s*.62,2.4),(1.9,s*1.75,2.3),(1,s*1.75,2.3),.14,'body',R)
        # main wing in two panels, the outer one on a fold hinge
        fd=bpy.data.objects.new('fold',None); col.objects.link(fd); fd.parent=R; fd.location=(0,s*3.9,2.2); P.setdefault('fold',[]).append((fd,s))
        def outer(o): o.parent=fd; o.location=Vector(o.location)-Vector((0,s*3.9,2.2)); return o
        wing((2,s*1.4,2.25),(-4.3,s*1.4,2.25),(-.445,s*3.9,2.196),(-4.354,s*3.9,2.196),.34,'body',R,.2)
        outer(wing((-.445,s*3.9,2.196),(-4.354,s*3.9,2.196),(-2.5,s*6,2.15),(-4.4,s*6,2.15),.2,'body',R,.08))
        wing((-3.4,s*2.2,2.235),(-4.75,s*2.2,2.225),(-3.57,s*3.8,2.2),(-4.7,s*3.8,2.195),.1,'trim',R,.08)
        outer(wing((-3.6,s*4,2.2),(-4.7,s*4,2.195),(-3.75,s*5.3,2.17),(-4.65,s*5.3,2.165),.08,'trim',R))
        wing((-4.8,s*1.68,2.05),(-7.5,s*1.68,2.05),(-7.1,s*4.1,2.0),(-8.4,s*4.1,2.0),.2,'body',R)
        fr=[Vector(p) for p in((-3.2,s*1.42,2.55),(-6.5,s*1.42,2.55),(-5.7,s*2.35,5.7),(-7.3,s*2.35,5.7))]
        wing(*fr,.24,'body',R)
        # flag stripes and NAVY on both fin faces
        U=Vector((1,0,0)); V=(fr[2]-fr[0]); V.x=0; V.normalize(); N=U.cross(V)
        def pt(u,w): return Vector((u,s*1.42,2.55))+V*w
        def off(w,k=1): return lerp(.12,.025,w/3.28)*k+.004
        for face in(-1,1):
            for i,k in enumerate(('green','white','saff')):
                c=pt(-6.05,2.32+i*.2)+N*face*(off(2.32+i*.2)-.004)
                o=box((0,0,0),(.95,.2,.02),k,R); o.matrix_local=Matrix.Translation(c)@Matrix((U,V,N)).transposed().to_4x4()
            o=cyl((0,0,-.015),(0,0,.015),.075,'blue',R,n=20); o.matrix_local=Matrix.Translation(pt(-6.05,2.52)+N*face*(off(2.52)-.002))@Matrix((U,V,N)).transposed().to_4x4()
            # text reads left-to-right seen from its own side
            u=U*face; n2=u.cross(V); text('NAVY',.62,'dark',R,Matrix.Translation(pt(-5.6,1.35)+N*face*off(1.35,1.05))@Matrix((u,V,n2)).transposed().to_4x4())
        # main gear
        cyl((-1.4,s*1.7,1.7),(-1.5,s*1.9,.5),.1,'strut',R); cyl((-.5,s*1.5,1.7),(-1.45,s*1.85,.7),.055,'strut',R)
        cyl((-1.5,s*1.78,.48),(-1.5,s*2.14,.48),.48,'tyre',R); cyl((-1.5,s*1.76,.48),(-1.5,s*2.16,.48),.24,'strut',R)
        box((-1.0,s*2.05,1.35),(1.5,.05,.7),'body',R)
        outer(cyl((-4.4,s*6,2.15),(-2.2,s*6,2.15),.06,'trim',R))
        b=outer(cyl((-2.6,s*6.05,2.15),(-2.9,s*6.05,2.15),.08,'glow' if s>0 else 'drop',R))
    text('NAVY',.55,'dark',R,Matrix.Translation((3.6,-1.0,2.42))@Matrix.Rotation(pi/2,4,'X'))
    cyl((5.6,0,1.8),(5.75,0,.4),.08,'strut',R)
    for s in(-1,1): cyl((5.75,s*.08,.36),(5.75,s*.27,.36),.36,'tyre',R); cyl((5.75,s*.07,.36),(5.75,s*.285,.36),.17,'strut',R)
    # tail hook: arm on a pivot
    hk=bpy.data.objects.new('hook',None); col.objects.link(hk); hk.parent=R; hk.location=(-5.2,0,1.45)
    for i in range(6): cyl((-3.4*i/6,0,0),(-3.4*(i+1)/6,0,0),.085,'hookm' if i%2 else 'dark',hk,n=16)
    path_=path([(-3.35,0,.02),(-3.6,0,-.04),(-3.72,0,.05),(-3.72,0,.2),(-3.6,0,.28)],.1,'steel'); path_.parent=hk
    P['hook']=hk; return R,P
jet,JP=build_jet()
HOOKX=-5.2-3.6*cos(math.radians(23)) # jet-local x of the hook throat when lowered
def set_jet(x,z=0,pitch=0,hook=0,flame=0,fr=0):
    jet.location=(x,0,z); jet.rotation_euler=(0,-math.radians(pitch),0)
    JP['hook'].rotation_euler=(0,math.radians(-lerp(-3,23-(pitch if z<=0 else 0),hook)),0)
    for f in JP['flame']:
        f.hide_render=flame<=.01; k=flame*(1+.08*sin(fr*2.1)+.05*sin(fr*5.3)); f.scale=(max(k,.01),.9+.1*flame,.9+.1*flame)
def fold(a):
    for f,s in JP['fold']: f.rotation_euler=(math.radians(a)*s,0,0)
def tip():
    return Matrix.LocRotScale(jet.location,jet.rotation_euler,None)@Matrix.LocRotScale(JP['hook'].location,JP['hook'].rotation_euler,None)@Vector((-3.62,0,.1))
def parked(x,y,rot):
    g=bpy.data.objects.new('parked',None); col.objects.link(g); g.location=(x,y,0); g.rotation_euler=(0,0,rot)
    def cp(o,par):
        if o.name.startswith('flame'): return
        c=o.copy(); col.objects.link(c); c.parent=par
        for k in o.children: cp(k,c)
    for k in jet.children: cp(k,g)
set_jet(0)

# ---------- the ship
X0,X1,YC,YF=-95,165,-17,34   # stern, bow, camera-side edge, far edge
def outline(grow,z0,z1,m,bow=26):
    pts=[(X0,YC-grow),(X1-bow,YC-grow),(X1,-6),(X1,18),(X1-bow,YF+grow),(X0,YF+grow)]; n=len(pts)
    return mesh('hull',[(x,y,z) for z in(z1,) for x,y in pts]+[(lerp(35,x,.93 if z0<-3 else 1),lerp(8,y,.8 if z0<-3 else 1),z0) for x,y in pts],
      [tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m)
outline(0,-1.2,0,'deck'); outline(.15,-1.0,-.12,'panel')
mesh('side',[(X0,YC+.5,-1.2),(X1-26,YC+.5,-1.2),(X1-26,YC+.5,-19),(X0,YC+.5,-19)],[(0,1,2,3)],'hull')
outline(-1,-19,-1.2,'hull')
box((X0+.3,(YC+.5+YF-1)/2,-10),(.5,YF-1-YC-.5,17.7),'hull'); box((X1-26.3,(YC+10)/2,-10),(.5,10-YC-1,17.7),'hull')
for i in range(24):
    x=X0+5+i*9.2
    box((x,YC+.35,-9.5),(.35,.5,17),'panel')
for z in(-5.5,-10.5,-15): box(((X0+X1-26)/2,YC+.3,z),(X1-26-X0,.4,.3),'panel')
def stripe(x,y,l,w,m,rot=0): o=box((x,y,.012),(l,w,.02),m); o.rotation_euler=(0,0,rot)
for y in(-12.5,12.5): stripe(35,y,X1-X0-28,.28,'white')
for i in range(36):
    x=X0+6+i*6.8; stripe(x,0,3.6,.32,'yellow')
    if x<X1-30: stripe(x,-14.6,3.4,.38,'red'); stripe(x,14.6,3.4,.38,'red')
stripe(35,17,X1-X0-60,.2,'yellow')
for i in range(20):
    for y in(-9,-4.5,4.5,9): cyl((X0+4+i*12,y,.0),(X0+4+i*12,y,.03),.16,'steel',n=12)
for i in range(1,18):
    box((X0+i*13,4,.004),(.06,50,.01),'tyre')
# deck-edge catwalk rail
for i in range(56): cyl((X0+3+i*4.1,YF-.5,0),(X0+3+i*4.1,YF-.5,1.1),.04,'steel',n=6)
cyl((X0+3,YF-.5,1.1),(X1-30,YF-.5,1.1),.04,'steel',n=6)
# island
def island(x,y):
    box((x,y,4),(30,8,8),'isl',bevel=.25); box((x-1,y,9.6),(24,7.4,3.4),'isl',bevel=.25); box((x+2,y-.2,12.8),(17,8.6,3),'isl',bevel=.25); box((x+1,y,15.6),(10,6,2.8),'isl',bevel=.25)
    box((x+2,y-.2,13.1),(17.15,8.75,1.0),'win'); box((x+1,y,15.9),(10.15,6.15,.8),'win')
    for z,l in((3,28),(6,28)):
        for i in range(10): box((x-13+i*2.9,y-4.02,z),(1,.08,.7),'win')
    for z in(8.1,11.4,14.4): box((x,y,z),(31-z,9.4,.18),'trim')
    text('R 27',3,'white',None,Matrix.Translation((x-9,y-4.06,4.6))@Matrix.Rotation(pi/2,4,'X'))
    cyl((x+1,y,17),(x+1,y,29),.5,'isl',r2=.18); cyl((x-5,y,11),(x-5,y,20),1.1,'trim',r2=.9)
    for z,w in((20,6),(23,4.4),(26,2.6)): box((x+1,y,z),(.25,w,.25),'trim')
    o=box((x+1,y,22),(.5,5,1.7),'panel',bevel=.1); global radar; radar=o
    cyl((x+7,y,14.3),(x+7,y,16.4),.3,'trim'); q=loft([(-1.2,0,0,.3,.3),(-.8,0,0,1.0,1.0),(0,0,0,1.35,1.35),(.8,0,0,1.0,1.0),(1.2,0,0,.3,.3)],'white',e=2); q.location=(x+7,y,17.5)
island(48,27)
for x,y,r in((-55,24,-.9),(-40,24,-.9),(-25,24,-.9),(8,26,-.9),(84,25,-.9),(99,25,-.9)): parked(x,y,r)
# extra arresting wires
for x in(-12,12): path([(x,-14,.1),(x,14,.1)],.055,'dsteel')
for x in(-12,0,12):
    for y in(-14.2,14.2): box((x,y,.12),(1.1,.7,.24),'dsteel',bevel=.06)

# ---------- arresting engine (explanatory, not to scale)
YM=-21.5; _before=set(col.objects)
def pulley(c,r,axis='Y'):
    g=bpy.data.objects.new('pulley',None); col.objects.link(g); g.location=c
    ax=Vector((0,1,0)) if axis=='Y' else Vector((1,0,0))
    for s in(-1,1): torus(ax*.2*s,r,.13,'steel',ax,g)
    cyl(-ax*.15,ax*.15,r-.05,'dsteel',g,n=40); cyl(-ax*.4,ax*.4,r*.28,'steel',g); 
    p,q=(Vector((1,0,0)),Vector((0,0,1))) if axis=='Y' else (Vector((0,1,0)),Vector((0,0,1)))
    for i in range(6):
        d=p*cos(i*pi/3)*r*.62+q*sin(i*pi/3)*r*.62; cyl(d-ax*.2,d+ax*.2,r*.17,'tyre',g,n=16)
    return g
pA=pulley((0,YM+1.5,-.9),1.0,'X'); pB=pulley((0,YM,-8),1.35,'Y')
box((0,YM+2.8,-2.2),(2.6,4,.35),'panel',bevel=.06); 
for s in(-1,1): box((s*.75,YM+1.5,-1.5),(.18,1.1,1.5),'steel',bevel=.04)
box((0,YM+2.3,-8),(.7,3.6,.7),'dsteel',bevel=.08)
CX0,CX1,CZ,CR=8,21,-7.0,2.0      # main cylinder
AX0,AX1,AZ,AR=6,17,-13.2,1.45    # accumulator
def tank(x0,x1,z,r):
    cyl((x0,YM,z),(x1,YM,z),r,'tube',caps=False,n=64)
    for x in(x0,x1): cyl((x-.25,YM,z),(x+.25,YM,z),r+.22,'steel',n=48); torus((x,YM,z),r+.2,.09,'orange',(1,0,0))
    for x in(x0,x1):
        for i in range(10):
            a=2*pi*i/10; cyl((x-.36,YM+(r+.05)*cos(a),z+(r+.05)*sin(a)),(x+.36,YM+(r+.05)*cos(a),z+(r+.05)*sin(a)),.09,'dsteel',n=8)
        box((x,YM+3,z),(.4,4.5,r*1.5),'panel',bevel=.05)
tank(CX0,CX1,CZ,CR); tank(AX0,AX1,AZ,AR)
def slug(r,m,name): return cyl((0,0,0),(1,0,0),r,m,n=48,name=name)
fl1=slug(CR-.07,'fluid','fl1'); fl2=slug(AR-.07,'fluid','fl2'); rod=slug(.28,'steel','rod')
pis=cyl((-.35,0,0),(.35,0,0),CR-.04,'orange',n=48); pis2=cyl((-.22,0,0),(.22,0,0),AR-.04,'orange',n=48)
bub=[]
for i in range(26):
    b=bpy.data.objects.new('bub',None); s=torus((0,0,0),.001,.05,'drop',(0,0,1),n=8,k=6); bub.append((s,random.random(),random.uniform(0,2*pi),random.uniform(.93,.97)))
    bpy.data.objects.remove(b)
PX=CX0+1.4; PIPE=[(PX,YM-.4,CZ-CR+.2),(PX,YM-.4,CZ-CR-.9),(PX,YM-.4,AZ+AR+.7),(PX,YM-.4,AZ+AR-.2)]
path(PIPE,.42,'tube'); pipeflu=path(PIPE,.13,'fluid')
VZ=(CZ-CR+AZ+AR)/2; box((PX,YM-.4,VZ),(1.5,1.3,.8),'orange',bevel=.12); cyl((PX,YM-1,VZ),(PX,YM-1.7,VZ),.14,'steel'); wheel=torus((PX,YM-1.75,VZ),.55,.1,'red',(0,1,0))
for a in(0,pi/2): cyl((PX-.5*cos(a),YM-1.75,VZ-.5*sin(a)),(PX+.5*cos(a),YM-1.75,VZ+.5*sin(a)),.06,'red')
drops=[torus((0,0,0),.03,.1,'drop',(0,0,1),n=12,k=8) for _ in range(14)]
W1=path([(0,0,0)]*3,.075,'wire','W1'); WM=path([(0,0,0)]*26,.13,'wire','WM'); beads=[torus((0,0,0),.02,.17,'bead',(0,0,1),n=10,k=8) for _ in range(16)]
def machinery(h,k,flow,beadon,thin):
    """h: hook x past the wire (0 = at rest), k: piston stroke 0..1, flow: travelled phase"""
    tp=tip(); apex=(tp.x,0,max(tp.z,.08)) if h>0 else (0,0,.1)
    setpath(W1,[apex,(0,14,.18),(0,14.2,.18)])
    p=[apex,(0,-14.2,.18),(0,YM+1.6,.12)]
    p+=[(0,YM+1.5-1.0*sin(a),-.9+1.0*cos(a)) for a in[pi/2*i/8 for i in range(9)]]
    rx=lerp(6.4,1.9,k)                               # rod end, pulled towards the pulley
    p+=[(0,YM+.45,-3),(-.9,YM+.05,-6.9)]
    p+=[(1.35*cos(a),YM,-8+1.35*sin(a)) for a in[pi*.86+ (pi*1.62-pi*.86)*i/9 for i in range(10)]]
    p+=[(rx,YM,CZ)]
    p+=[p[-1]]*(26-len(p)); setpath(WM,p)
    r=.04 if thin else .13; WM.data.bevel_depth=r; W1.data.bevel_depth=r
    L=plen(p)
    for i,b in enumerate(beads):
        b.hide_render=not beadon; s=(i*L/16+(-flow*7)%(L/16)); b.location=along(p,min(s,L))
    px=lerp(CX1-1.2,CX0+3.6,k)
    aim(rod,(rx,YM,CZ),(px,YM,CZ),1); aim(fl1,(CX0+.26,YM,CZ),(px-.35,YM,CZ),1); pis.location=(px,YM,CZ)
    ax=lerp(AX0+4.2,AX1-3,k); aim(fl2,(AX0+.26,YM,AZ),(ax-.22,YM,AZ),1); pis2.location=(ax,YM,AZ)
    for s,u,a,rr in bub:
        x=CX0+.5+((u*9-flow*1.5)%1)*(px-CX0-1.1); s.location=(x,YM+CR*rr*cos(a),CZ+CR*rr*sin(a))
    Lp=plen(PIPE)
    for i,d in enumerate(drops):
        d.hide_render=not beadon; d.location=along(PIPE,((i/14+flow*.55)%1)*Lp)
    pA.rotation_euler=(flow*2,0,0); pB.rotation_euler=(0,-flow*1.6,0)

ENGINE=[o for o in col.objects if o not in _before and o.name not in('W1','WM')]
# ---------- sea, sky, light
bpy.ops.mesh.primitive_plane_add(size=1); src=bpy.context.object; TILE=90
oc=src.modifiers.new('o','OCEAN'); oc.geometry_mode='GENERATE'; oc.resolution=oc.viewport_resolution=14; oc.spatial_size=TILE; oc.size=1
oc.wave_scale=1.7; oc.choppiness=1.1; oc.wind_velocity=11; oc.use_normals=False; oc.time=3
sea_me=bpy.data.meshes.new_from_object(src.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(src)
for p in sea_me.polygons: p.use_smooth=True
SEA=bpy.data.objects.new('SEA',None); col.objects.link(SEA)
for i in range(-6,8):
    for j in range(-5,7): o=bpy.data.objects.new('tile',sea_me); col.objects.link(o); o.parent=SEA; o.location=(i*TILE,j*TILE,-19)
sm_=mat('sea',(.006,.035,.055),.12,0); M['sea']=sm_; sea_me.materials.clear(); sea_me.materials.append(sm_)
nt=sm_.node_tree; tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=.55; n.inputs['Detail'].default_value=6
bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.55; bp.inputs['Distance'].default_value=.6
n.noise_dimensions='4D'; geo=nt.nodes.new('ShaderNodeNewGeometry'); vs=nt.nodes.new('ShaderNodeVectorMath'); seaN,seaV=n,vs; nt.links.new(geo.outputs['Position'],vs.inputs[0]); nt.links.new(vs.outputs[0],n.inputs['Vector']); nt.links.new(n.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal'])
M['farsea']=mat('farsea',(.05,.075,.12),.9)
far=mesh('far',[(-9e3,-9e3,-24),(9e3,-9e3,-24),(9e3,9e3,-24),(-9e3,9e3,-24)],[(0,1,2,3)],'farsea')
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; N=nt.nodes.new; L=nt.links.new; bg=nt.nodes['Background']
tc=N('ShaderNodeTexCoord'); sp=N('ShaderNodeSeparateXYZ'); r=N('ShaderNodeValToRGB'); L(tc.outputs['Generated'],sp.inputs[0]); L(sp.outputs[2],r.inputs[0])
e=r.color_ramp.elements; e[0].position=0; e[0].color=(.95,.5,.24,1); e[1].position=.75; e[1].color=(.05,.12,.27,1)
for p_,c in((.07,(.8,.47,.32,1)),(.2,(.33,.36,.45,1)),(.4,(.12,.22,.4,1))): x=e.new(p_); x.color=c
mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.6,1.6,6); cn=N('ShaderNodeTexNoise'); cn.inputs['Scale'].default_value=1.5; cn.inputs['Detail'].default_value=7
L(tc.outputs['Generated'],mp.inputs[0]); L(mp.outputs[0],cn.inputs['Vector'])
cr=N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=.5; cr.color_ramp.elements[1].position=.72; L(cn.outputs[0],cr.inputs[0])
mx=N('ShaderNodeMixRGB'); mx.inputs[2].default_value=(.95,.66,.5,1); mu=N('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=.6
L(cr.outputs[0],mu.inputs[0]); L(mu.outputs[0],mx.inputs[0]); L(r.outputs[0],mx.inputs[1]); L(mx.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.75
def light(kind,e,rot=(0,0,0),loc=(0,0,0),c=(1,1,1),size=1):
    l=bpy.data.lights.new('l',kind); l.energy=e; l.color=c; o=bpy.data.objects.new('l',l); col.objects.link(o); o.location=loc; o.rotation_euler=rot
    if kind=='SUN': l.angle=size
    else: l.shape='DISK'; l.size=size
    return o
sunv=Vector((.75,-.45,.5)); sun=light('SUN',4.2,c=(1,.8,.6),size=.03); sun.rotation_mode='QUATERNION'; sun.rotation_quaternion=sunv.to_track_quat('Z','Y')
key=light('AREA',2600,loc=(6,YM-16,2),c=(.8,.9,1),size=10); key.rotation_mode='QUATERNION'; key.rotation_quaternion=(key.location-Vector((9,YM,-9))).to_track_quat('Z','Y')
sparks=[torus((0,0,0),.005,.022,'spark',(0,0,1),n=6,k=5) for _ in range(40)]; SP=[(random.uniform(-1,.2),random.uniform(-.6,.6),random.uniform(.2,1),random.random()) for _ in sparks]
def set_spark(pos,on,t):
    for o,(a,b,c,ph) in zip(sparks,SP):
        o.hide_render=not on; u=(t*3+ph)%1; o.location=Vector(pos)+Vector((a*4*u,b*3*u,c*1.6*u-1.4*u*u+.03)); 

# ---------- camera and shots
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); col.objects.link(cam); sc.camera=cam; cam.rotation_mode='QUATERNION'; cd.sensor_fit='VERTICAL'; cd.clip_end=2e4; cd.clip_start=.05
def look(p,t,fov,roll=0,shake=0,f=0):
    p,t=Vector(p),Vector(t)
    if shake: p+=Vector((sin(f*1.9),sin(f*2.7+1),sin(f*3.3+2)))*shake
    cam.location=p; q=(p-t).to_track_quat('Z','Y'); cam.rotation_quaternion=q; cd.angle_y=math.radians(fov)
def pose(f):
    t=f/FPS; s=next((x for x in T['shots'] if t<x['end']),T['shots'][-1]); d=s['end']-s['start']; u=(t-s['start'])/d; tt=t-s['start']; i=s['id']
    sun.data.energy=4.2; key.data.energy=2600 if i in('cutaway','piston') else 0
    for o in ENGINE: o.hide_render=i not in('cutaway','piston')
    set_spark((0,0,0),False,0); machinery(0,0,0,False,True)
    if i=='approach':
        x=lerp(-215,-34,u); alt=max(0,(-x-22)*.085); set_jet(x,alt,6,1,0,f)
        k=sm(u,0,1); look((x-lerp(27,21,k),lerp(-6,-2.5,k),alt+lerp(7.5,5.2,k)),(x+16,lerp(-1,0,k),alt+lerp(.5,1.2,k)),lerp(50,54,k),shake=.03,f=f)
    elif i=='hook':
        # slow motion: hook reaches the wire at 62% of the shot
        hx=lerp(-9,0,u/.62) if u<.62 else (u-.62)/.38*5.5
        set_jet(hx-HOOKX,0,2.2*(1-sm(u,.62,1)),1,0,f); machinery(hx+.05 if hx>0 else 0,0,0,False,True)
        set_spark((hx,0,.05),hx>-6,tt)
        k=sm(u,0,.9); look((hx-lerp(6.2,5.2,k),-lerp(3.2,5.4,k),lerp(1.0,1.9,k)),(hx+1.2,lerp(.2,-.1,k),lerp(1.25,.75,k)),lerp(54,50,k))
    elif i=='cutaway':
        h=lerp(5,17,u**.8); set_jet(h-HOOKX,0,0,1,0,f); machinery(h,lerp(0,.3,u),tt*.9,True,False)
        k=sm(u,.12,.75); look(lv((-20,-37,21),(-13,-49,9),k),lv((9,-4,.5),(9.6,-17,-4.6),k),lerp(44,52,k))
    elif i=='piston':
        h=lerp(17,34,u); set_jet(h-HOOKX,0,0,1,0,f); machinery(h,lerp(.05,1,sm(u,.02,.97)),tt*.9,True,False)
        k=sm(u,.0,.3); k2=sm(u,.36,.58); k3=sm(u,.7,.95)
        p=lv(lv((3,-45,-1.5),(5,-44,-3.5),k),(5.5,-34.5,-8.6),k2); q=lv(lv((8.5,YM,-6.6),(10.5,YM,-7.4),k),(9.8,YM,-10),k2)
        look(lv(p,(-1,-50,-2.5),k3),lv(q,(8.5,YM,-8),k3),lerp(lerp(48,44,k2),46,k3))
    elif i=='stop':
        # real time: 67 m/s to rest in 3 s is 100 m
        tb=min(tt/2.75*3,3); h=66.7*tb-11.1*tb*tb; set_jet(h-HOOKX,0,-1.2*(1-tb/3),1,0,f); machinery(h,0,0,False,True)
        k=u; look((h-HOOKX+lerp(27,20,k),-lerp(29,25,k),lerp(12,8,k)),(h-HOOKX+.5,0,lerp(1.2,1.6,k)),48,shake=.05*(1-tb/3),f=f)
    elif i=='bolter':
        v=62; tl=1.5; xs=-70; T1=d*.36
        if tt<T1:   # hook skips over the wires, slow motion
            hx=lerp(-7,5,tt/T1); set_jet(hx-HOOKX,0,2.5,1,.35*sm(tt/T1),f); JP['hook'].rotation_euler=(0,math.radians(-20.5+5*math.exp(-((hx-.3)/1.4)**2)),0)
            set_spark((hx,0,.05),abs(hx)>1.0,tt); k=tt/T1; look((hx-lerp(6.5,5.5,k),-5.2,1.6),(hx+1.2,0,1.1),52)
        else:
            a=(tt-T1)/(d-T1); x=lerp(45,215,a**1.15); z=max(0,(x-105)/110)**1.6*24; set_jet(x,z,lerp(3,15,sm(x,85,130)),1-sm(a,.3,.6),1,f)
            look((lerp(20,70,a),-26,lerp(5,7,a)),(x-3,0,z+2),lerp(42,19,a),shake=.02,f=f)
    else:
        set_jet(100,0,0,0,0,f); W1.hide_render=WM.hide_render=True; a=lerp(-.4,-.2,sm(u,-.2,1.2)); R=lerp(265,300,u); look((30+R*cos(a),R*sin(a),lerp(46,70,u)),(50,6,-4),46)
    SEA.location.x=-((t*9)%TILE); seaV.inputs[1].default_value=(t*9,0,0); seaN.inputs['W'].default_value=t*.5; radar.rotation_euler=(0,0,t*1.5)
sc.render.engine='CYCLES'; cy=sc.cycles; cy.samples=A.samples; cy.use_adaptive_sampling=False; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'
cy.max_bounces=int(3); cy.diffuse_bounces=2; cy.glossy_bounces=2; cy.transparent_max_bounces=10; cy.transmission_bounces=2; cy.sample_clamp_indirect=3; cy.caustics_reflective=False; cy.caustics_refractive=False
for m in bpy.data.materials:
    m.cycles.emission_sampling='NONE'
cy.denoising_quality='FAST'; cy.denoising_prefilter='FAST'; cy.use_denoising=True
sc.render.use_persistent_data=True
if A.threads: sc.render.threads_mode='FIXED'; sc.render.threads=A.threads
sc.render.resolution_x=576; sc.render.resolution_y=1024; sc.render.resolution_percentage=A.scale; sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.35
sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=96
os.makedirs(A.out,exist_ok=True)
if A.list: fr=[int(x) for x in A.list.split(',')]
else: a,b,c=map(int,A.frames.split(':')); fr=range(a,b,c)
import time
for f in fr:
    fn=os.path.join(os.path.abspath(A.out),f'{f:05d}.jpg')
    if os.path.exists(fn) and os.path.getsize(fn)>1000: continue
    t0=time.time(); pose(f); sc.render.filepath=fn; bpy.ops.render.render(write_still=True); print('FRAME',f,round(time.time()-t0,2),flush=True)
