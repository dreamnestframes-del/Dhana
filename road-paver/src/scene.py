"""Original procedural road-paver film. Everything (machine, village, asphalt) is modelled in code.
usage: WORK=dir python scene.py START STEP [END] [--still t1,t2,...]"""
import bpy,bmesh,sys,os,math,time
import numpy as np
from mathutils import Matrix,Vector
import world as w
W=os.environ["WORK"]; HERE=os.path.dirname(os.path.abspath(__file__))
FONT=f"{W}/BarlowSemiCondensed-Bold.ttf"; FONT_TA=f"{W}/MuktaMalar-Bold.ttf"
RX=int(os.environ.get("RX",540)); RY=RX*16//9; SPP=int(os.environ.get("SPP",3))
rng=np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; col=sc.collection

# ============ materials
def mat(name,c,rough=.5,metal=0,c2=None,scale=6,bump=0,dirt=0,emit=None,coat=0,bscale=None,detail=3,lo=.4,hi=.6):
    m=bpy.data.materials.new(name); nt=m.node_tree; N=nt.nodes; L=nt.links; b=N["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*c,1); b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal; b.inputs["Coat Weight"].default_value=coat
    b.inputs["Coat Roughness"].default_value=.15
    out=None
    if c2 or bump or dirt: geo=N.new("ShaderNodeTexCoord")
    def noise(sc_,det=detail):
        n=N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=sc_; n.inputs["Detail"].default_value=det; L.new(geo.outputs["Object"],n.inputs["Vector"]); return n.outputs[0]
    def rmp(src,a,bb):
        r=N.new("ShaderNodeMapRange"); r.inputs[1].default_value=a; r.inputs[2].default_value=bb; L.new(src,r.inputs[0]); return r.outputs[0]
    def mix(f,a,bb):
        x=N.new("ShaderNodeMix"); x.data_type="RGBA"; L.new(f,x.inputs[0])
        for s,v in((6,a),(7,bb)):
            if isinstance(v,tuple): x.inputs[s].default_value=(*v,1)
            else: L.new(v,x.inputs[s])
        return x.outputs[2]
    cur=c
    if c2: cur=mix(rmp(noise(scale),lo,hi),c,c2)
    if dirt:
        f0=rmp(noise(17,5),.60-dirt*.12,.86-dirt*.1); mm=N.new('ShaderNodeMath'); mm.operation='MULTIPLY'; mm.inputs[1].default_value=.55; L.new(f0,mm.inputs[0]); f=mm.outputs[0]; cur=mix(f,cur,(.17,.115,.075))
        r=N.new("ShaderNodeMapRange"); r.inputs[3].default_value=rough; r.inputs[4].default_value=.9; L.new(f,r.inputs[0]); L.new(r.outputs[0],b.inputs["Roughness"])
    if not isinstance(cur,tuple): L.new(cur,b.inputs["Base Color"])
    if bump:
        bp=N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value=bump; bp.inputs["Distance"].default_value=.03; L.new(noise(bscale or scale*3),bp.inputs["Height"]); L.new(bp.outputs[0],b.inputs["Normal"])
    if emit: b.inputs["Emission Color"].default_value=(*emit[0],1); b.inputs["Emission Strength"].default_value=emit[1]
    return m
M=dict(
 body=mat("body",(.72,.125,.018),.34,dirt=.45,coat=.35), cream=mat("cream",(.78,.72,.58),.38,dirt=.4,coat=.25),
 teal=mat("teal",(.012,.20,.27),.34,dirt=.45,coat=.35), plate=mat("plate",(.012,.20,.27),.34,dirt=.45,coat=.35), cement=mat("cement",(.25,.245,.235),.5,c2=(.17,.168,.162),scale=5,bump=.35,bscale=30), dark=mat("dark",(.028,.03,.034),.55,dirt=.5),
 black=mat("black",(.012,.012,.013),.6), rubber=mat("rubber",(.022,.021,.02),.85,bump=.3,scale=10,dirt=.6),
 steel=mat("steel",(.56,.57,.58),.28,1,c2=(.30,.29,.28),scale=7), worn=mat("worn",(.30,.30,.31),.42,.8,dirt=.5),
 seat=mat("seat",(.035,.03,.028),.6), glass=mat("glass",(.03,.045,.05),.06,coat=1), red=mat("red",(.75,.015,.01),.35,emit=((1,.03,.01),.5)),
 lamp=mat("lamp",(1,.45,.05),.3,emit=((1,.4,.03),2.5)), hot=mat("hot",(.9,.15,.02),.5,emit=((1,.16,.015),1.7)),
 asphalt=mat("asphalt",(.021,.021,.023),.72,c2=(.055,.055,.058),scale=45,bump=.45,bscale=70,lo=.5,hi=.68),
 chunk=mat("chunk",(.014,.0135,.014),.48,c2=(.04,.037,.035),scale=9),
 warm=mat("warm",(.014,.0125,.012),.5,c2=(.42,.085,.012),scale=4.5,lo=.50,hi=.70),
 gravel=mat("gravel",(.40,.37,.33),.95,c2=(.27,.245,.215),scale=3,bump=.5,bscale=24),
 stone=mat("stone",(.47,.44,.40),.9,c2=(.25,.235,.22),scale=2.0),
 wood=mat("wood",(.25,.115,.045),.6,c2=(.12,.05,.02),scale=9), iron=mat("iron",(.02,.02,.022),.36,.6),
 batter=mat("batter",(.80,.70,.50),.42,c2=(.72,.52,.26),scale=8), ladle=mat("ladle",(.66,.66,.66),.2,1),
 brick=mat("brick",(.33,.10,.05),.9,c2=(.22,.07,.04),scale=8,bump=.4),
 trunk=mat("trunk",(.12,.095,.075),.95,c2=(.055,.045,.038),scale=5,bump=.5), frond=mat("frond",(.075,.155,.03),.55,c2=(.13,.19,.045),scale=2),
 leaf=mat("leaf",(.045,.115,.02),.6,c2=(.09,.17,.03),scale=1.5), grass=mat("grass",(.13,.20,.03),.75,c2=(.27,.235,.07),scale=.7),
 paddy=mat("paddy",(.10,.27,.025),.65,c2=(.20,.33,.045),scale=.35), wall=mat("wall",(.76,.70,.58),.8), wall2=mat("wall2",(.33,.52,.60),.8), tile=mat("tile",(.36,.10,.045),.85),
 white=mat("white",(.82,.82,.80),.4), cone=mat("cone",(.95,.18,.015),.45), maroon=mat("maroon",(.22,.018,.02),.35,coat=.4,dirt=.35), blue=mat("blue",(.02,.06,.25),.4),
 soilcut=mat("soilcut",(.30,.115,.05),.95,c2=(.17,.065,.03),scale=3.5,bump=.6,bscale=12), rope=mat("rope",(.4,.3,.16),.9),
)
# ghost (see-through) material, used when outer panels fade for the cutaway
def ground_mat():
    m=bpy.data.materials.new("ground"); nt=m.node_tree; N=nt.nodes; L=nt.links; b=N["Principled BSDF"]; b.inputs["Roughness"].default_value=.95; b.inputs["Specular IOR Level"].default_value=.2
    g=N.new("ShaderNodeNewGeometry"); s=N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Position"],s.inputs[0])
    def noise(sc_,d):
        n=N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=sc_; n.inputs["Detail"].default_value=d; L.new(g.outputs["Position"],n.inputs["Vector"]); return n.outputs[0]
    def math_(op,a,bb):
        n=N.new("ShaderNodeMath"); n.operation=op
        for i,v in enumerate((a,bb)):
            if v is None: continue
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: L.new(v,n.inputs[i])
        return n.outputs[0]
    def rmp(v,a,bb):
        r=N.new("ShaderNodeMapRange"); r.inputs[1].default_value=a; r.inputs[2].default_value=bb; L.new(v,r.inputs[0]); return r.outputs[0]
    def mix(f,a,bb):
        x=N.new("ShaderNodeMix"); x.data_type="RGBA"; L.new(f,x.inputs[0])
        for k,v in((6,a),(7,bb)):
            if isinstance(v,tuple): x.inputs[k].default_value=(*v,1)
            else: L.new(v,x.inputs[k])
        return x.outputs[2]
    n1=noise(1.3,5); n2=noise(16,4); n3=noise(.22,3)
    ay=math_("ABSOLUTE",s.outputs[1],None); d=math_("ADD",ay,math_("MULTIPLY",math_("SUBTRACT",n1,.5),1.5))
    grav=mix(rmp(n2,.35,.65),(.43,.395,.345),(.29,.26,.225)); soil=mix(rmp(n1,.35,.65),(.40,.155,.07),(.29,.105,.045)); soil=mix(rmp(n2,.5,.75),soil,(.46,.22,.12))
    gr=mix(rmp(n1,.35,.65),(.12,.17,.03),(.24,.19,.07)); far=mix(rmp(n3,.42,.58),(.10,.24,.03),(.30,.29,.07))
    c=mix(rmp(d,2.35,2.6),grav,soil); c=mix(rmp(d,4.9,5.9),c,gr); c=mix(rmp(ay,8,10),c,far)
    L.new(c,b.inputs["Base Color"]); bp=N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value=.55; bp.inputs["Distance"].default_value=.03; L.new(n2,bp.inputs["Height"]); L.new(bp.outputs[0],b.inputs["Normal"])
    return m
M["ground"]=ground_mat()

# ============ mesh helpers
def mesh(name,V,F,m,parent=None,smooth=False):
    me=bpy.data.meshes.new(name); V=np.asarray(V,np.float32)
    if isinstance(F,np.ndarray):
        k=F.shape[1]; me.vertices.add(len(V)); me.vertices.foreach_set("co",V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index",F.ravel().astype(np.int32))
        me.polygons.add(len(F)); me.polygons.foreach_set("loop_start",np.arange(0,F.size,k,dtype=np.int32)); me.update(calc_edges=True)
    else: me.from_pydata(V.tolist(),[],F)
    o=bpy.data.objects.new(name,me); col.objects.link(o)
    for x in (m if isinstance(m,(list,tuple)) else [m]): me.materials.append(M[x] if isinstance(x,str) else x)
    if smooth: me.shade_smooth()
    o.parent=parent; return o
def empty(name,loc=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,None); o.location=loc; col.objects.link(o); o.parent=parent; return o
def bev(o,r,seg=2):
    if r<=0: return o
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    E=[e for e in bm.edges if len(e.link_faces)==2 and e.calc_face_angle(0)>.6]
    bmesh.ops.bevel(bm,geom=E,offset=r,segments=seg,affect="EDGES",profile=.6,clamp_overlap=True); bm.to_mesh(o.data); bm.free()
    o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=.6); return o
def box(c,s,m,p=None,r=.02,rot=None):
    x,y,z=np.array(s)/2
    V=np.array([(a*x,b*y,d*z) for a in(-1,1) for b in(-1,1) for d in(-1,1)])
    o=bev(mesh("box",V,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,p),min(r,min(s)*.3)); o.location=c
    if rot: o.rotation_euler=rot
    return o
def prism(prof,y0,y1,m,p=None,r=.03):
    """extrude an (x,z) outline along y"""
    n=len(prof); V=[(x,y0,z) for x,z in prof]+[(x,y1,z) for x,z in prof]
    return bev(mesh("prism",V,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],m,p),r)
def cyl(a,b,r,m,p=None,n=20,r2=None,bv=0):
    a,b=Vector(a),Vector(b); d=b-a; q=d.to_track_quat("Z","Y"); r2=r if r2 is None else r2; L=d.length
    t=np.arange(n)*2*np.pi/n; V=np.r_[np.c_[r*np.cos(t),r*np.sin(t),0*t],np.c_[r2*np.cos(t),r2*np.sin(t),0*t+L]]
    o=mesh("cyl",V,[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m,p)
    if bv: bev(o,bv)
    else: o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=.6)
    o.location=a; o.rotation_mode="QUATERNION"; o.rotation_quaternion=q; return o
def tube(P,r,m,p=None,n=8,ry=None):
    P=np.asarray(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); up=np.array([0,1.,0]) if abs(T[0,1])<.9 else np.array([0,0,1.])
    A=np.cross(T,up); A/=np.linalg.norm(A,axis=1,keepdims=True); B=np.cross(T,A); t=np.arange(n)*2*np.pi/n
    V=(P[:,None]+A[:,None]*(r*np.cos(t))[None,:,None]+B[:,None]*((ry or r)*np.sin(t))[None,:,None]).reshape(-1,3)
    F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(P)-1) for j in range(n)]+[tuple(range(n-1,-1,-1)),tuple(range(len(V)-n,len(V)))]
    o=mesh("tube",V,F,m,p); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=.9); return o
def text(s,c,size,m,p,rot=(math.pi/2,0,0),ext=.004):
    cu=bpy.data.curves.new("t","FONT"); cu.body=s; cu.size=size; cu.extrude=ext; cu.align_x="CENTER"; cu.align_y="CENTER"; cu.font=FNT; cu.resolution_u=3
    o=bpy.data.objects.new("t",cu); col.objects.link(o); cu.materials.append(M[m]); o.location=c; o.rotation_euler=rot; o.parent=p; return o
FNT=bpy.data.fonts.load(FONT)
_ico=bpy.data.meshes.new("i"); _b=bmesh.new(); bmesh.ops.create_icosphere(_b,subdivisions=1,radius=1); _b.to_mesh(_ico)
IV=np.array([v.co[:] for v in _ico.vertices]); IF=np.array([p.vertices[:] for p in _ico.polygons])
def rocks(P,S,m,parent=None,flat=.7,name="rocks"):
    """merged irregular stones at P with radius S"""
    n=len(P); J=IV[None]*rng.uniform(.5,1.4,(n,12,1))*rng.uniform(.65,1.25,(n,1,3))*np.array([1,1,flat]); a=rng.uniform(0,6.28,n); ca,sa=np.cos(a)[:,None],np.sin(a)[:,None]
    V=np.stack([J[...,0]*ca-J[...,1]*sa,J[...,0]*sa+J[...,1]*ca,J[...,2]],-1)*np.asarray(S)[:,None,None]+np.asarray(P)[:,None]
    return mesh(name,V.reshape(-1,3),(IF[None]+12*np.arange(n)[:,None,None]).reshape(-1,3),m,parent)
def grid(X,Y,Z,m,parent=None,smooth=True,name="grid"):
    a,b=X.shape; I=np.arange(a*b).reshape(a,b); F=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4)
    return mesh(name,np.stack([X,Y,Z],-1).reshape(-1,3),F,m,parent,smooth)
_LAST={}
def sset(o,V):
    k=hash(np.asarray(V,np.float32).tobytes())
    if _LAST.get(o.name)==k: return
    _LAST[o.name]=k; o.data.vertices.foreach_set("co",np.asarray(V,np.float32).ravel()); o.data.update()
def vis(o,on):
    if o.name not in _TREE: _TREE[o.name]=[o]+list(o.children_recursive)
    for x in _TREE[o.name]: _WANT[x.name]=(x,not on)
_TREE={}; _WANT={}
def flush():      # touch only what changed: untouched objects keep their BVH
    for x,off in _WANT.values():
        if x.hide_render!=off: x.hide_render=off; x.hide_viewport=off
    _WANT.clear()

# ============ terrain
def gz(x,y):
    a=np.abs(y); k=np.clip((3.6-a)/1.2,0,1); k=k*k*(3-2*k)
    return w.h(x)*k-.03*(1-k)+.05*np.sin(x*.9+y*1.7)*np.clip((a-3)/2,0,1)
CUT=-w.HALF-.01; x0,x1=-32,104; cx=w.SEC_X
def terr(xa,xb,ya,yb,d=.13,dy=.13):
    X,Y=np.meshgrid(np.linspace(xa,xb,int((xb-xa)/d)+1),np.linspace(ya,yb,max(2,int((yb-ya)/dy)+1)),indexing="ij"); return grid(X,Y,gz(X,Y),"ground")
PL,PR=cx-7.5,cx+7.5
terr(x0,x1,CUT,9); terr(x0,PL,-9,CUT); terr(PR,x1,-9,CUT); G_near=terr(PL,PR,-9,CUT)
grid(*np.meshgrid([-220,260],[9,420],indexing="ij"),np.full((2,2),-.06),"ground"); grid(*np.meshgrid([-220,260],[-60,-9],indexing="ij"),np.full((2,2),-.06),"ground")
for xa,xb in((-220,x0),(x1,260)): grid(*np.meshgrid([xa,xb],[-9,9],indexing="ij"),np.full((2,2),-.04),"ground")
# cutaway pit
pit=empty("pit"); xs=np.linspace(PL,PR,140)
Z=np.linspace(0,1,8)[None]; top=w.h(xs)[:,None]-.11; grid(np.repeat(xs[:,None],8,1),np.full((140,8),CUT),top*(1-Z)+(-1.3)*Z,"soilcut",pit)
Z=np.linspace(0,1,3)[None]; top=w.h(xs)[:,None]; grid(np.repeat(xs[:,None],3,1),np.full((140,3),CUT-.004),top-.115*Z,"gravel",pit)
X,Y=np.meshgrid(np.linspace(PL,PR,60),np.linspace(-9,CUT,40),indexing="ij"); grid(X,Y,-1.0+.05*np.sin(X*2.1+Y)+.04*np.sin(Y*3.3)+np.clip(-4.0-Y,0,9)*.10,"soilcut",pit)
for X_ in(PL,PR): box((X_,(-9+CUT)/2,-.65),(.02,9+CUT,1.24),"soilcut",pit,0)
# stones
def scat(n,xa,xb,ya,yb,s0,s1,m="stone"):
    x=rng.uniform(xa,xb,n); y=rng.uniform(ya,yb,n); s=s0+(s1-s0)*rng.random(n)**3; return rocks(np.c_[x,y,gz(x,y)+s*.2],s,m)
scat(3400,-14,96,1.8,3.3,.012,.05); scat(5600,-14,96,-1.85,1.85,.008,.022)
scat(1500,-14,PL,-3.3,-1.9,.012,.055); scat(1500,PR,96,-3.3,-1.9,.012,.055); N_near=scat(700,PL,PR,-3.3,-1.95,.012,.055)
scat(900,-14,PL,-5,-3,.008,.03)
# blades
def blades(n,xa,xb,ya,yb,H,wd,m,rowy=0,lean=.35):
    x=rng.uniform(xa,xb,n); y=rng.uniform(ya,yb,n)
    if rowy: y=np.round(y/rowy)*rowy+rng.normal(0,rowy*.13,n)
    a=rng.uniform(0,6.28,n); H=H*rng.uniform(.5,1.25,n); l=rng.normal(0,lean,(n,2))*H[:,None]; z=gz(x,y)-.02; c,s=np.cos(a)*wd,np.sin(a)*wd
    V=np.stack([np.c_[x-c,y-s,z],np.c_[x+c,y+s,z],np.c_[x+c*.6+l[:,0]*.4,y+s*.6+l[:,1]*.4,z+H*.6],np.c_[x-c*.6+l[:,0]*.4,y-s*.6+l[:,1]*.4,z+H*.6],np.c_[x+l[:,0],y+l[:,1],z+H]],1).reshape(-1,3)
    I=np.arange(n)[:,None]*5; F=np.concatenate([I+[0,1,2],I+[0,2,3],I+[3,2,4]]); return mesh("blades",V,F,m)
blades(34000,-14,98,4.9,7.6,.20,.012,"grass"); blades(9000,-14,PL,-8.6,-5.2,.17,.010,"grass"); blades(9500,PR,96,-8.6,-5.2,.17,.010,"grass"); B_near=blades(4200,PL,PR,-8.6,-5.3,.16,.010,"grass")
blades(86000,-20,106,8,22,.62,.022,"paddy",.28); blades(30000,-30,95,22,48,.62,.05,"paddy",.5)
# bund
X,Y=np.meshgrid(np.linspace(-30,95,120),np.linspace(7,8.2,8),indexing="ij"); grid(X,Y,.22*np.sin((Y-7)/1.2*np.pi)-.03+.02*np.sin(X*3),"ground")
# palmyra palms
def palmyra(seed):
    r=np.random.default_rng(seed); V=[];F=[]
    for k in range(34):
        az=r.uniform(0,6.28); el=r.uniform(-.75,1.35); d=np.array([np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)]); s=np.cross(d,[0,0,1.]); s/=np.linalg.norm(s); nn=np.cross(s,d)
        st=r.uniform(.75,1.15); c=d*st; R=r.uniform(.8,1.05); nf=13; b=len(V); V+= [c-d*st*.95-s*.02,c-d*st*.95+s*.02,c]
        F.append((b,b+1,b+2)); 
        for i in range(nf):
            a0=(i/nf-.5)*4.3; a1=((i+1)/nf-.5)*4.3; am=(a0+a1)/2; q=len(V); dr=.18*R*(abs(am)/2)
            f=lambda a,rr,z=0:c+(d*np.cos(a)+s*np.sin(a))*rr+nn*z
            V+=[c,f(a0,R*.62,.05),f(am,R*(1+.08*r.random()),-dr),f(a1,R*.62,.05)]; F.append((q,q+1,q+2)); F.append((q,q+2,q+3))
    return V,F
CR=[mesh("crown",*palmyra(i),"frond") for i in range(3)]; TR=tube([(0,0,0),(.05,0,2.5),(.02,.03,5),(0,0,7.3)],.17,"trunk",n=10)
for o in CR+[TR]: o.location=(0,-300,0)
def inst(o,loc,sc_=1,rz=0):
    q=o.copy(); q.location=loc; q.scale=(sc_,)*3 if np.isscalar(sc_) else sc_; q.rotation_euler=(0,0,rz); col.objects.link(q); return q
for i in range(46):
    x=rng.uniform(-35,105); y=rng.uniform(24,62); k=rng.uniform(.75,1.2); inst(TR,(x,y,-.1),k); inst(CR[i%3],(x,y,7.35*k),k*1.25,rng.uniform(0,6))
for x,y in((-9,10.5),(3,12),(19,10),(33,11.5),(46,10.2),(61,12)):
    k=.8; inst(TR,(x,y,-.1),k); inst(CR[int(x)%3],(x,y,7.35*k),k*1.2,x)
# broad-leaf trees
def tree(seed):
    r=np.random.default_rng(seed); n=3600; c=r.normal(0,1,(9,3))*[1.3,1.3,.5]+[0,0,4.1]; P=c[r.integers(0,9,n)]; d=r.normal(0,1,(n,3)); d/=np.linalg.norm(d,axis=1,keepdims=True); P=P+d*(r.random((n,1))**.4)*[1.15,1.15,.8]
    a=r.normal(0,1,(n,3)); a/=np.linalg.norm(a,axis=1,keepdims=True); b=np.cross(a,r.normal(0,1,(n,3))); b/=np.linalg.norm(b,axis=1,keepdims=True); s=r.uniform(.09,.17,(n,1))
    V=np.stack([P-a*s,P+b*s*.5,P+a*s,P-b*s*.5],1).reshape(-1,3); return V,np.arange(4*n).reshape(n,4)
TT=[mesh("tree",*tree(i),"leaf") for i in range(2)]; TK=tube([(0,0,0),(.05,0,1.6),(-.05,.1,3.2),(.1,0,4.2)],.16,"trunk",n=8)
for o in TT+[TK]: o.location=(0,-300,0)
for i,(x,y) in enumerate([(-16,9.2),(11,9.5),(27,9.3),(41,9.4),(55,9.1),(70,9.6)]+[(rng.uniform(-50,120),rng.uniform(50,95)) for _ in range(34)]):
    k=rng.uniform(.85,1.25)*(1.5 if i>5 else .8); inst(TK,(x,y,-.1),k); inst(TT[i%2],(x,y,-.1),k,rng.uniform(0,6))
# houses
for x,y,m,s in((-22,52,"wall",1),(4,55,"wall2",1.1),(13,58,"wall",.9),(30,54,"wall",1.15),(44,57,"wall2",1),(62,53,"wall",1.1),(83,56,"wall",1)):
    box((x,y,1.5*s),(6*s,4*s,3.1*s),m,None,0); prism([(-3.5*s,3*s),(3.5*s,3*s),(2.7*s,4.5*s),(-2.7*s,4.5*s)],y-2.5*s,y+2.5*s,"tile",None,0).location=(x,0,0)
    for dx in(-1.6,1.6): box((x+dx*s,y-2.02*s,1.5*s),(.9*s,.08,1.1*s),"blue",None,0)
    box((x,y-2.02*s,1.1*s),(1*s,.1,2.1*s),"wood",None,0)
# hills with aerial haze
def hill(y,hh,c,seed):
    r=np.random.default_rng(seed); xs=np.linspace(-420,460,160); z=np.zeros(160)
    for k in range(1,9): z+=np.sin(xs*k*.0125+r.uniform(0,6.28))/k**1.05
    z=(z-z.min())/np.ptp(z)*hh+4; T=np.linspace(0,1,10)[None]
    Zs=z[:,None]*(1-T)**.9*(1+.10*np.sin(xs[:,None]*.13+T*9)*T)-1; m=mat(f"hill{y}",c,1,c2=tuple(np.array(c)*.82),scale=.03); return grid(np.repeat(xs[:,None],10,1),y-T*55+np.zeros((160,1)),Zs,m)
_far=[]
hill(330,62,(.21,.29,.37),3); hill(255,34,(.13,.20,.19),5)
h3=hill(300,58,(.20,.28,.36),11); h3.rotation_euler=(0,0,-math.pi/2); h3.location=(120,0,0); h4=hill(215,26,(.13,.20,.18),12); h4.rotation_euler=(0,0,-math.pi/2); h4.location=(100,0,0)
for i in range(44):   # far end of the road, both sides
    x=rng.uniform(104,250); sd=-1 if i%2 else 1; y=sd*rng.uniform(9,16 if i<16 else 75); k=rng.uniform(.8,1.25)
    if i%3: inst(TR,(x,y,-.1),k); inst(CR[i%3],(x,y,7.35*k),k*1.25,rng.uniform(0,6))
    else: inst(TK,(x,y,-.1),k); inst(TT[i%2],(x,y,-.1),k,rng.uniform(0,6))
blades(26000,70,190,7,40,.75,.06,"paddy",.6); blades(26000,68,190,-45,-8,.75,.06,"paddy",.6)
# wind turbines (southern Tamil Nadu skyline)
ROT=[]
for x,y,s in((-38,150,1),(2,165,1.05),(37,148,.95),(70,160,1.1),(112,150,1)):
    cyl((x,y,0),(x,y,34*s),.95*s,"white",None,12,.5*s); e=empty("rot",(x,y-1.8,34*s)); ROT.append(e); cyl((0,1.9,0),(0,-.5,0),.8*s,"white",e,10)
    for k in range(3):
        a=k*2.0944; o=mesh("bl",[(-.3,0,0),(.9,0,2),(.15,0,15.5),(-.25,0,15.5),(-.55,0,2)],[(0,1,2,3,4)],"white",e); o.rotation_euler=(0,a,0); o.scale=(s,)*3
# cones + board
def cone(x,y):
    e=empty("cone",(x,y,float(gz(np.array(x),np.array(y))))); box((0,0,.02),(.34,.34,.04),"black",e,.01); cyl((0,0,.04),(0,0,.56),.125,"cone",e,16,.03); cyl((0,0,.24),(0,0,.36),.083,"white",e,16,.058); return e
for i in range(28): cone(-11+i*4.1,3.55+.1*math.sin(i*3))
from PIL import Image,ImageDraw,ImageFont
def sign(fn,top,bot,bg,fg=(255,255,255)):
    im=Image.new("RGB",(1024,512),bg); d=ImageDraw.Draw(im); d.rounded_rectangle((14,14,1009,497),30,outline=fg,width=9)
    d.text((512,190),top,font=ImageFont.truetype(FONT,104),fill=fg,anchor="mm"); d.text((512,360),bot,font=ImageFont.truetype(FONT_TA,74),fill=(255,206,92),anchor="mm"); im.save(fn)
sign(f"{W}/sign.png","DREAM NEST FRAMES","சாலை பணி நடக்கிறது",(14,48,78))
im=bpy.data.images.load(f"{W}/sign.png"); ms=bpy.data.materials.new("sign"); tx=ms.node_tree.nodes.new("ShaderNodeTexImage"); tx.image=im; ms.node_tree.links.new(tx.outputs[0],ms.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
def board(x,y,s=1.,rz=0.):
    e=empty("board",(x,y,0)); e.rotation_euler=(0,0,rz)
    for dx in(-.8,.8): cyl((dx*s,.04,-.1),(dx*s,.04,1.9*s),.035,"steel",e,10)
    o=mesh("sg",[(-1.1*s,0,1.15*s),(1.1*s,0,1.15*s),(1.1*s,0,2.25*s),(-1.1*s,0,2.25*s)],[(0,1,2,3)],ms,e); uv=o.data.uv_layers.new()
    for l,c in zip(uv.data,((0,0),(1,0),(1,1),(0,1))): l.uv=c
    box((0,.03,1.7*s),(2.24*s,.04,1.14*s),"steel",e,.01)
for x in(1.5,15.5,24,37.5,50,58,70,84): board(x,4.6,1.,-.12)

# ============ the machine (own design: burnt-orange / cream / deep teal)
ROOT=empty("machine")
def grp(n): return empty(n,(0,0,0),ROOT)
CH,BO,DK,CA,HO,CV,AU,TW=[grp(n) for n in("chassis","bodyp","deck","canopy","hopper","conv","auger","tow")]
# tracks
TX0,TX1,TR_R=-1.25,1.35,.34; Ltr=2*(TX1-TX0)+2*np.pi*TR_R; NS=46
def loop(s):
    s=np.asarray(s)%Ltr; L=TX1-TX0; x=np.empty_like(s); z=np.empty_like(s); a=np.empty_like(s)
    m=s<L; x[m]=TX0+s[m]; z[m]=0; a[m]=0
    m=(s>=L)&(s<L+np.pi*TR_R); q=(s[m]-L)/TR_R; x[m]=TX1+TR_R*np.sin(q); z[m]=TR_R-TR_R*np.cos(q); a[m]=q
    m=(s>=L+np.pi*TR_R)&(s<2*L+np.pi*TR_R); x[m]=TX1-(s[m]-L-np.pi*TR_R); z[m]=2*TR_R; a[m]=np.pi
    m=s>=2*L+np.pi*TR_R; q=(s[m]-2*L-np.pi*TR_R)/TR_R; x[m]=TX0-TR_R*np.sin(q); z[m]=TR_R+TR_R*np.cos(q); a[m]=np.pi+q
    return x,z,a
SB=np.array([(a*.058,b*.19,c) for a in(-1,1) for b in(-1,1) for c in(-.035,.02)]+[(a*.016,b*.185,c) for a in(-1,1) for b in(-1,1) for c in(-.07,-.03)])
SF=np.array([(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); SF=np.r_[SF,SF+8]
def shoes(s0,y):
    x,z,a=loop(np.arange(NS)*Ltr/NS-s0); c,s=np.cos(a)[:,None],np.sin(a)[:,None]
    return np.stack([x[:,None]+SB[None,:,0]*c-SB[None,:,2]*s,np.full((NS,16),y)+SB[None,:,1],z[:,None]+.07+SB[None,:,0]*s+SB[None,:,2]*c],-1).reshape(-1,3)
TRK=[];WH=[]
for y in(-.98,.98):
    TRK.append((mesh("track",shoes(0,y),(SF[None]+16*np.arange(NS)[:,None,None]).reshape(-1,4),"worn",CH),y))
    sg=-1 if y<0 else 1
    for x in(TX0,TX1):
        e=empty("wh",(x,y,TR_R+.07),CH); WH.append(e); cyl((0,-.13,0),(0,.13,0),TR_R-.05,"dark" if x<0 else "steel",e,28,bv=.015); cyl((0,sg*.13,0),(0,sg*.17,0),.13,"steel",e,18,bv=.01)
        for k in range(8): a=k*np.pi/4; cyl((.2*np.cos(a),sg*.13,.2*np.sin(a)),(.2*np.cos(a),sg*.15,.2*np.sin(a)),.018,"steel",e,6)
    for x in np.linspace(-.85,.95,6): cyl((x,y-.12,.17),(x,y+.12,.17),.095,"dark",CH,16); cyl((x,y+sg*.12,.17),(x,y+sg*.15,.17),.045,"steel",CH,10)
    prism([(-1.1,.30),(1.2,.30),(1.05,.56),(-.9,.56)],y-.10,y+.10,"dark",CH)
box((.05,0,.62),(3.0,1.56,.16),"dark",CH); box((.05,-.70,.5),(2.9,.08,.34),"dark",CH); box((.05,.70,.5),(2.9,.08,.34),"dark",CH)
# body shell: two side pods + engine hood, louvres
for s in(-1,1):
    prism([(-1.55,.82),(.92,.82),(.98,1.02),(.98,1.52),(-.05,1.52),(-.2,1.40),(-1.62,1.40),(-1.66,1.05)],s*.66,s*1.16,"body",BO,.045)
    for k in range(7): box((.50,s*1.165,1.06+k*.055),(.62,.02,.026),"dark",BO,.006,(s*.35,0,0))
    box((.50,s*1.155,1.22),(.70,.012,.44),"black",BO,.01)
    box((-.72,s*1.163,1.13),(1.25,.012,.20),"cream",BO,.008)
    o=text("DN-9",(-.72,s*1.172,1.13),.15,"black",BO,(math.pi/2,0,0 if s<0 else math.pi))
    for x in(-1.45,-.1,.9): cyl((x,s*1.15,.9),(x,s*1.175,.9),.02,"steel",BO,8)
prism([(-.02,1.5),(.96,1.5),(.96,1.80),(.80,1.98),(.06,1.98),(-.02,1.9)],-1.08,1.08,"body",BO,.07)
for s in(-1,1):
    for k in range(5): box((.46,s*1.09,1.62+k*.055),(.56,.02,.026),"dark",BO,.006,(s*.35,0,0))
box((.5,0,1.99),(.5,1.2,.03),"dark",BO); cyl((.72,.62,1.95),(.72,.62,2.75),.055,"steel",BO,14); cyl((.72,.62,2.72),(.66,.62,2.86),.055,"steel",BO,14)
for s in(-1,1): cyl((.965,s*.86,1.72),(1.0,s*.86,1.72),.07,"glass",BO,16)
# deck
box((-.86,0,1.43),(1.62,2.28,.07),"worn",DK); box((-.16,0,1.72),(.20,1.7,.55),"dark",DK,.04,(0,-.25,0)); box((-.27,0,1.93),(.24,1.6,.05),"black",DK,.02,(0,.5,0))
for i in range(22): box((-.305+rng.uniform(-.03,.03),rng.uniform(-.72,.72),1.965),(.03,.03,.02),["red","lamp","white","teal"][i%4],DK,.004,(0,.5,0))
for s in(-1,1):
    y=s*.62; cyl((-1.05,y,1.46),(-1.05,y,1.68),.10,"black",DK,12); box((-1.05,y,1.76),(.46,.46,.13),"seat",DK,.05); box((-1.30,y,2.07),(.13,.44,.58),"seat",DK,.05,(0,-.14,0)); box((-1.37,y,2.43),(.09,.26,.16),"seat",DK,.04)
    for a in(-.25,.25): box((-1.05,y+a,1.90),(.34,.05,.05),"seat",DK,.02)
    tube([(-1.62,s*1.1,1.46),(-1.62,s*1.1,2.0),(-1.55,s*1.1,2.06),(-.5,s*1.1,2.06),(-.42,s*1.1,2.0),(-.42,s*1.1,1.46)],.022,"cream",DK)
cyl((-.42,.62,1.98),(-.52,.62,2.06),.02,"black",DK,8)
tube([(-.56+.0*t,.62+.15*np.cos(t),2.07+.15*np.sin(t)) for t in np.linspace(0,6.28,20)],.014,"black",DK)
# ladder / rear panel
box((-1.63,0,1.12),(.07,1.3,.5),"dark",DK); [cyl((-1.69,-.3,.95+k*.14),(-1.69,.3,.95+k*.14),.018,"steel",DK,8) for k in range(3)]
# canopy
prism([(-1.85,3.02),(.35,3.02),(.42,3.07),(.25,3.16),(-1.75,3.16),(-1.92,3.07)],-1.28,1.28,"cream",CA,.03); box((-.75,0,3.17),(1.5,1.8,.04),"cream",CA)
for x in(-1.55,.0):
    for s in(-1,1): cyl((x,s*1.08,1.45),(x,s*1.14,3.04),.035,"dark",CA,10)
for s in(-1,1): cyl((-1.7,s*1.05,3.16),(-1.7,s*1.05,3.27),.05,"lamp",CA,12); box((-1.82,s*.75,2.99),(.1,.2,.09),"white",CA,.02)
# hopper: flared wings
def wing(s):
    P=[(1.02,.70),(1.02,1.50),(1.5,1.56),(2.45,1.50),(2.92,1.18),(2.98,.70)]; yo=lambda z:s*(.98+(z-.70)*.42); n=len(P)
    V=[(x,yo(z),z) for x,z in P]+[(x,yo(z)-s*.05,z) for x,z in P]
    bev(mesh("wing",V,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],"body",HO),.012)
    tube([(x,yo(z)-s*.025,z) for x,z in P[1:]],.035,"cream",HO)
    for x in(1.12,2.78): tube([(x,yo(.72)+s*.012,.72),(x,yo(1.42)+s*.012,1.42)],.018,"body",HO)
wing(-1); wing(1); box((1.03,0,1.10),(.05,2.1,.84),"worn",HO); box((2.0,0,.66),(1.95,2.0,.06),"worn",HO)
ang=math.atan(.42)
for s in(-1,1): text("DREAM NEST",(1.95,s*(.98+.56*.42+.006),1.28),.20,"cream",HO,(math.pi/2+ang,0,0 if s<0 else math.pi)); text("FRAMES",(1.95,s*(.98+.33*.42+.006),1.04),.15,"cream",HO,(math.pi/2+ang,0,0 if s<0 else math.pi))
box((2.98,0,.50),(.16,1.9,.20),"dark",HO)
for s in(-1,1): cyl((3.13,s*.35,.50),(3.13,s*.95,.50),.10,"steel",HO,18,bv=.01); box((3.05,s*.65,.5),(.1,.7,.08),"dark",HO)
def mound(nx,ny,lx,ly,f,m,parent,chunks,cs,name):
    """heap surface + loose chunks. f(u,v) height"""
    U,V_=np.meshgrid(np.linspace(-1,1,nx),np.linspace(-1,1,ny),indexing="ij"); o=grid(U*lx,V_*ly,f(U,V_),m,parent,True,name)
    a,b=rng.uniform(-1,1,(2,chunks)); z=f(a,b); k=z>.005; c=rocks(np.c_[a*lx,b*ly,z][k],rng.uniform(.5,1,k.sum())*cs,"chunk" if m!="warm" else "warm",parent,.9); return o,c
bumpf=lambda U,V_:.03*np.sin(U*9+V_*4)+.02*np.sin(V_*13-U*5)
FILL=empty("fill",(1.98,0,.68),HO); mound(40,40,.92,1.0,lambda U,V_:.50-.20*U**2-.10*V_**2+bumpf(U,V_),"chunk",FILL,3000,.032,"fill")
# conveyor
for s in(-1,1): box((.55,s*.60,.64),(4.5,.05,.34),"worn",CV,.01)
box((.55,0,.64),(4.5,.06,.30),"worn",CV,.01); box((.55,0,.52),(4.5,1.16,.03),"steel",CV,.004)
NB=22; BL=4.5; SLAT=mesh("slat",np.zeros((NB*8,3)),(SF[None,:6]+8*np.arange(NB)[:,None,None]).reshape(-1,4),"teal",CV)
def slats(s):
    x=-1.7+(np.arange(NB)*BL/NB-s)%BL; B=np.array([(a*.03,b*.56,c) for a in(-1,1) for b in(-1,1) for c in(.535,.585)]); return (B[None]+np.stack([x,0*x,0*x],-1)[:,None]).reshape(-1,3)
NL=2600; lx=rng.uniform(0,BL,NL); ly=rng.uniform(-.55,.55,NL); lz=.63+.17*rng.random(NL)**.6*(1-.3*(ly/.55)**2)
LOAD=rocks(np.c_[0*lx,ly,lz],rng.uniform(.022,.05,NL),"chunk",CV,.9); _LV=np.empty(NL*36,np.float32); LOAD.data.vertices.foreach_get("co",_LV); _LV=_LV.reshape(NL,12,3)
def load(s,tail):   # tail: 0 empty belt -> 1 full
    x=-1.7+(lx-s)%BL; V=_LV.copy(); V[...,0]+=x[:,None]; V[x<-1.7+BL*(1-tail)]*=0; V[x<-1.7+BL*(1-tail),:,2]=-3; return V
# auger
AUX=-1.98; AUROT=empty("aur",(AUX,0,.47),AU)
cyl((0,-1.85,0),(0,1.85,0),.045,"steel",AUROT,12)
def helix(y0,y1,hand):
    t=np.linspace(0,1,int(abs(y1-y0)*90)); a=hand*t*abs(y1-y0)/.36*2*np.pi; y=y0+(y1-y0)*t; c,s=np.cos(a),np.sin(a)
    X=np.stack([.05*c,.19*c],1); Zz=np.stack([.05*s,.19*s],1); Y=np.stack([y,y],1); o=grid(X,Y,Zz,"steel",AUROT); m=o.modifiers.new("s","SOLIDIFY"); m.thickness=.014
helix(.1,1.84,1); helix(-.1,-1.84,1)
box((AUX,0,.47),(.14,.13,.36),"cream",AU); box((AUX+.16,0,.86),(.08,3.5,.12),"worn",AU)
for y in(-1.2,-.45,.45,1.2): box((AUX+.16,y,.72),(.05,.07,.3),"worn",AU)
cyl((AUX+.2,-.45,.9),(-1.55,-.45,1.1),.03,"steel",AU); cyl((AUX+.2,.45,.9),(-1.55,.45,1.1),.03,"steel",AU)
# ridge of mix in front of the screed; spread = half width reached
RG_U,RG_V=np.meshgrid(np.linspace(-1,1,15),np.linspace(-1,1,90),indexing="ij"); RIDGE=grid(RG_U,RG_V,RG_U*0,"chunk",None)
nrc=3200; rc=rng.uniform(-1,1,(2,nrc)); RCH=rocks(np.zeros((nrc,3)),rng.uniform(.014,.034,nrc),"chunk",None,.9); _RV=np.empty(nrc*36,np.float32); RCH.data.vertices.foreach_get("co",_RV); _RV=_RV.reshape(nrc,12,3)
def ridge(X,spread,hgt):
    def f(U,V):
        y=V*(w.HALF+.12); e=np.clip((spread-np.abs(y))/.35,0,1); e=e*e*(3-2*e); g=w.h(X-2.03+U*.34*(.4+.6*e)); H=hgt*(1+.9*np.exp(-(y/.5)**2)*(1-min(1,spread/w.HALF))*1.3)
        return X-2.03+U*.34*(.4+.6*e),y,g-.02+H*e*(1-np.abs(U)**2.4)*(1+.10*np.sin(y*7+1)+.06*np.sin(U*6+y*15))
    sset(RIDGE,np.stack(f(RG_U,RG_V),-1)); x,y,z=f(*rc); V=_RV+np.stack([x,y,z],-1)[:,None]; V[z<w.h(x)+.004]-=[0,0,3]; sset(RCH,V)
# tow group: origin at hinge. everything behind it is one rigid piece
HX,HY,HZ=w.HINGE; TW.location=(HX,0,HZ); q=lambda x,z:(x-HX,z-HZ)
ARMS=[];
for s in(-1,1):
    P=[(HX,HZ),(.35,.64),(-.1,.72),(-.6,.96),(-1.1,1.12),(-1.6,1.08),(-2.1,.84),(-2.55,.44)]; P=np.array(P); t=np.linspace(0,7,40); P=np.c_[np.interp(t,range(8),P[:,0]),np.interp(t,range(8),P[:,1])]
    for _ in range(3): P[1:-1]=(P[:-2]+2*P[1:-1]+P[2:])/4
    tube(np.c_[P[:,0]-HX,np.full(40,s*HY),P[:,1]-HZ],.085,"teal",TW,4,.05)
    cyl((0,s*(HY-.07),0),(0,s*(HY+.07),0),.13,"teal",TW,24,bv=.012); cyl((0,s*(HY-.16),0),(0,s*(HY+.11),0),.06,"steel",TW,18,bv=.008)
    box((HX,s*1.24,.82),(.15,.10,.46),"worn",CH,.02); box((HX,s*1.24,1.12),(.11,.09,.22),"steel",CH,.02)
SX0,SX1=-2.28,-2.98
def scr(x,z): return q(x,z)
prism([scr(a,b) for a,b in((SX0,.10),(SX0-.06,.0),(SX1,.0),(SX1,.035),(SX0+.02,.14))],-w.HALF,w.HALF,"steel",TW,.0)
LID=empty("lid",(0,0,0),TW)
prism([scr(a,b) for a,b in((SX0,.12),(SX1,.04),(SX1,.34),(SX1+.06,.40),(SX0,.40))],-w.HALF,w.HALF,"plate",TW,.018)
box((-2.63-HX,0,.415-HZ),(.66,3.7,.025),"worn",LID,.008); box((-3.10-HX,0,.20-HZ),(.26,3.7,.03),"worn",TW,.008)
for y in(-1.3,-.45,.45,1.3): tube([(-2.75-HX,y-.1,.43-HZ),(-2.75-HX,y-.1,.49-HZ),(-2.75-HX,y+.1,.49-HZ),(-2.75-HX,y+.1,.43-HZ)],.012,"steel",LID); box((-2.45-HX,y,.47-HZ),(.16,.22,.10),"cream",LID)
EP=[empty('ep',(0,0,0),TW) for _ in(0,1)]
for s in(-1,1):
    prism([scr(a,b) for a,b in((-2.05,.03),(-3.05,.03),(-3.05,.38),(-2.9,.50),(-2.2,.50),(-2.05,.36))],s*(w.HALF+.0),s*(w.HALF+.05),"plate",EP[(s+1)//2],.015); box((-2.55-HX,s*(w.HALF+.03),.02-HZ),(1.06,.09,.04),"steel",EP[(s+1)//2],.01)
    text("DNF",(-2.55-HX,s*(w.HALF+.056),.27-HZ),.17,"cream",EP[(s+1)//2],(math.pi/2,0,0 if s<0 else math.pi))
    tube([(-2.8-HX,s*1.6,.42-HZ),(-2.8-HX,s*1.6,1.0-HZ)],.02,"dark",TW); box((-2.8-HX,s*1.6,1.06-HZ),(.12,.30,.16),"cream",TW,.02,(0,-.5,0))
    for k in range(6): box((-2.86-HX,s*1.6-.1+.1*(k%3),(1.07+.05*(k//3))-HZ),(.03,.04,.03),["red","lamp","white"][k%3],TW,.004,(0,-.5,0))
    box((-3.24-HX,s*1.7,.20-HZ),(.02,.22,.035),"red",TW,.004)
BOLT=empty("bolts",(0,0,0),TW)
for s in(-1,1):
    box((-1.7-HX,s*(HY-.16),.97-HZ),(.9,.06,.20),"worn",BOLT,.01)
    for x in(-1.38,-1.55,-1.9,-2.05): cyl((x-HX,s*(HY-.2),.97-HZ),(x-HX,s*(HY+.13),.97-HZ),.05,"red",BOLT,6)
    for x in(.0,.0): cyl((x,s*(HY+.05),0),(x,s*(HY+.17),0),.10,"red",BOLT,6)
HEATER=empty("heat",(0,0,0),TW)
for x in(-2.42,-2.56,-2.70,-2.84): tube([(x-HX,-1.8,.425-HZ),(x-HX,1.8,.425-HZ)],.017,"hot",HEATER)
box((-2.63-HX,0,.402-HZ),(.62,3.7,.012),"black",HEATER,0)

# ============ fresh mat
MN=420
def matrows(y): return y
MY=np.r_[-w.HALF,-w.HALF,np.linspace(-w.HALF+.03,w.HALF-.03,9),w.HALF,w.HALF]
def matV(xs,top,lay0=None,tap=0):
    n=len(xs); V=np.empty((n,len(MY),3)); V[...,0]=xs[:,None]; V[...,1]=MY; V[...,2]=top[:,None]; V[:,[1,-2],2]-=.012; V[:,0,1]-=tap; V[:,-1,1]+=tap
    V[:,[0,-1],2]=(w.h(xs)-.03 if lay0 is None else lay0)[:,None]; return V
_X=np.linspace(-30,0,MN); MAT=grid(np.repeat(_X[:,None],len(MY),1),np.repeat(MY[None],MN,0),np.zeros((MN,len(MY))),"asphalt",None,True,"mat"); MAT.data.set_sharp_from_angle(angle=.7)
MAT2=grid(np.repeat(_X[:,None],len(MY),1),np.repeat(MY[None],MN,0),np.zeros((MN,len(MY))),"asphalt",None,True,"mat2"); MAT2.data.set_sharp_from_angle(angle=.7)
# cut face (big visible stones)
XC=np.linspace(PL,PR,170); _ZT=np.linspace(0,1,7); FACE=grid(np.repeat(XC[:,None],7,1),np.full((170,7),CUT-.006),np.zeros((170,7)),"asphalt",None)
nf=5200; fx=rng.uniform(PL,PR,nf); fu=rng.random(nf); FR=rocks(np.zeros((nf,3)),rng.uniform(.012,.034,nf),"chunk",None,1.); _FV=np.empty(nf*36,np.float32); FR.data.vertices.foreach_get("co",_FV); _FV=_FV.reshape(nf,12,3)

# ============ tipper lorry
LO=empty("lorry"); 
def wheel(x,y,p):
    e=empty("w",(x,y,.52),p); s=-1 if y<0 else 1; cyl((0,-.15,0),(0,.15,0),.52,"rubber",e,36,bv=.05); cyl((0,s*.10,0),(0,s*.155,0),.31,"cream",e,24,bv=.01); cyl((0,s*.15,0),(0,s*.20,0),.13,"maroon",e,16,bv=.01)
    for k in range(8): a=k*np.pi/4; cyl((.21*np.cos(a),s*.15,.21*np.sin(a)),(.21*np.cos(a),s*.18,.21*np.sin(a)),.025,"steel",e,6)
    for k in range(30):
        a=k*2*np.pi/30; box((.515*np.cos(a),0,.515*np.sin(a)),(.03,.29,.06),"rubber",e,0,(0,-a,0))
    return e
LW=[wheel(x,y,LO) for x in(.55,1.7,5.0) for y in(-1.0,1.0)]
for s in(-1,1): box((3.0,s*.42,.78),(5.6,.12,.2),"dark",LO); tube([(.55+.66*np.cos(a),s*1.0,.52+.66*np.sin(a)) for a in np.linspace(.2,2.9,12)],.02,"dark",LO,6,.17)
CB=empty("cab",(5.2,0,0),LO); prism([(-.75,.75),(.95,.75),(.98,1.5),(.80,2.45),(-.75,2.5)],-1.15,1.15,"maroon",CB,.07)
box((.93,0,1.95),(.06,1.95,.75),"glass",CB,.02,(0,-.18,0)); [box((.2,s*1.16,1.95),(.8,.03,.6),"glass",CB,.02) for s in(-1,1)]; box((0,0,2.62),(1.4,2.2,.22),"cream",CB,.05)
text("DNF",(.1,-1.17,1.25),.3,"cream",CB)
BED=empty("bed",(.35,0,1.02),LO); box((2.05,0,.06),(4.3,2.3,.10),"maroon",BED)
for s in(-1,1):
    box((2.05,s*1.14,.60),(4.3,.07,1.1),"maroon",BED,.015)
    for x in np.linspace(.15,3.95,7): box((x,s*1.19,.60),(.09,.06,1.08),"cream" if x<.2 or x>3.9 else "maroon",BED,.01)
    text("DREAM NEST FRAMES",(2.05,s*1.225,.62),.34,"cream",BED,(math.pi/2,0,0 if s<0 else math.pi))
box((4.18,0,.7),(.07,2.3,1.3),"maroon",BED); GATE=empty("gate",(-.1,0,1.12),BED); box((0,0,-.53),(.07,1.80,1.04),"cream",GATE); cyl((0,-1.15,0),(0,1.15,0),.045,"steel",GATE,10); 
BF=empty("bf",(2.0,0,.1),BED); mound(40,30,2.05,1.08,lambda U,V:.92-.15*U**2-.18*V**2+bumpf(U,V),"chunk",BF,3600,.04,"bf")
cyl((2.9,0,.85),(2.9,0,1.05),.1,"steel",LO)
NP=420; pu=rng.random((NP,4)); POUR=rocks(np.zeros((NP,3)),rng.uniform(.02,.05,NP),"chunk",None,.9); _PV=np.empty(NP*36,np.float32); POUR.data.vertices.foreach_get("co",_PV); _PV=_PV.reshape(NP,12,3)

# ============ roller
RO=empty("roller"); RD=[]
for x in(-1.35,1.35):
    e=empty("dr",(x,0,.62),RO); RD.append(e); cyl((0,-1.0,0),(0,1.0,0),.62,"steel",e,48,bv=.02); cyl((0,-1.01,0),(0,-1.03,0),.5,"dark",e,32); [cyl((.34*np.cos(a),-1.02,.34*np.sin(a)),(.34*np.cos(a),-1.05,.34*np.sin(a)),.07,"steel",e,12) for a in np.arange(6)*1.047]
    for s in(-1,1): prism([(x-.16,.5),(x+.16,.5),(x+.30,1.42),(x-.30,1.42)],s*1.06,s*1.15,"cream",RO,.02)
    box((x,0,1.45),(.9,2.3,.2),"cream",RO,.06)
prism([(-1.7,1.35),(1.7,1.35),(1.6,1.95),(.5,2.0),(.4,1.55),(-.6,1.55),(-.7,1.9),(-1.6,1.85)],-.85,.85,"teal",RO,.05); box((-.25,0,1.75),(.4,.44,.12),"seat",RO,.04); box((-.47,0,2.05),(.12,.44,.5),"seat",RO,.04)
for x in(-.75,.55):
    for s in(-1,1): cyl((x,s*.8,1.9),(x,s*.8,3.0),.03,"dark",RO,8)
box((-.1,0,3.03),(1.9,2.0,.08),"cream",RO,.03); text("DREAM NEST FRAMES",(.0,-.86,1.72),.19,"cream",RO)

# ============ cooking demo + heap
ST=empty("set",w.SET); 
for z in range(5):
    for k in range(4):
        for s in(-1,1): box((-.42+.28*k+(.07 if z%2 else 0),s*.34,.07+z*.145),(.265,.14,.13),"brick",ST,.012)
box((0,0,.78),(1.5,1.1,.05),"wood",ST,.01)
th=np.linspace(0,2*np.pi,72); 
def disc(rr,zz,m,p,loc):
    R,T=np.meshgrid(rr,th,indexing="ij"); return grid(R*np.cos(T),R*np.sin(T),np.repeat(np.asarray(zz)[:,None],72,1),m,p)
TAWA=disc([0,.2,.40,.46,.47,.44],[.83,.828,.832,.86,.87,.825],"iron",ST,0); tube([(.45,0,.85),(.62,0,.87),(.9,0,.90)],.022,"iron",ST)
br=np.linspace(0,1,46); BT=disc(br,br*0,"batter",ST,0)
LD=empty("ladle",(0,0,.845),ST); hs=np.linspace(.05,1,8)*np.pi/2; disc(.065*np.sin(hs),.065*(1-np.cos(hs)),"ladle",LD,0); tube([(.06,0,.065),(.12,0,.16),(.22,.05,.42),(.25,.06,.50)],.009,"ladle",LD)
LUMP,LC=mound(30,30,.13,.13,lambda U,V:np.clip(.05*(1-(U**2+V**2))+.006*np.sin(U*9)*np.cos(V*8),0,1),"batter",ST,0,.01,"lump"); 
LC.hide_render=True
HP=empty("heap",w.HEAP); HP_hot=empty("hh",(0,0,0),HP); HP_cold=empty("hc",(0,0,0),HP)
hf=lambda U,V:np.where(U**2+V**2<1,.60*(1-np.clip(U**2+V**2,0,1)**.8)+.03*np.sin(U*8+1)*np.cos(V*7),-.25)
mound(44,44,1.05,.95,hf,"warm",HP_hot,2600,.036,"hot"); mound(44,44,1.05,.95,hf,"chunk",HP_cold,2600,.036,"cold")
for m in("HP",): pass
warm=M["warm"].node_tree.nodes["Principled BSDF"]

# ---- shovel + hand-spread patch
SHV=empty("shovel"); cyl((0,-.05,.05),(0,-1.25,1.0),.022,"wood",SHV,10); cyl((-.10,-1.27,1.01),(.10,-1.27,1.01),.02,"wood",SHV,8)
_u,_v=np.meshgrid(np.linspace(-1,1,9),np.linspace(0,1,8),indexing="ij"); _o=grid(_u*.15*(1-.25*_v**3),_v*.34,.035*_u**2+.02*_v**2,"steel",SHV); _o.modifiers.new("s","SOLIDIFY").thickness=.006
SHL=empty("shl",(0,.17,.03),SHV); mound(16,16,.13,.14,lambda U,V:np.where(U**2+V**2<1,.10*(1-np.clip(U**2+V**2,0,1)),-.02),"chunk",SHL,160,.022,"sl")
PAT=empty("patch",w.HEAP+np.array([-1.75,-.05,.0])); mound(34,34,.85,.72,lambda U,V:np.where(U**2+V**2<1,.10*(1-np.clip(U**2+V**2,0,1)**3)+.035*np.sin(U*13+1)*np.cos(V*11),-.1),"chunk",PAT,900,.03,"pat")
# ---- mason's slab: wet cement, timber form, straight-edge
BS=empty("slab",w.BSET); BLX,BLY=1.75,.78
for s in(-1,1): box((0,s*(BLY+.03),.07),(2*BLX+.2,.05,.20),"wood",BS,.008); box((s*(BLX+.05),0,.07),(.05,2*BLY+.1,.20),"wood",BS,.008)
for s in(-1,1):
    for x in(-1.2,0,1.2): box((x,s*(BLY+.08),.06),(.05,.05,.30),"wood",BS,.006)
CU,CVv=np.meshgrid(np.linspace(-BLX,BLX,150),np.linspace(-BLY,BLY,60),indexing="ij"); CEM=grid(CU,CVv,CU*0+.15,"cement",BS)
_hump=.085*np.exp(-((CU-.15)**2+(CVv+.1)**2)/.05)+.075*np.exp(-((CU-1.05)**2+(CVv-.25)**2)/.06)-.085*np.exp(-((CU-.62)**2+(CVv+.25)**2)/.05)-.07*np.exp(-((CU+.45)**2+(CVv-.2)**2)/.05)+.07*np.exp(-((CU+.9)**2+(CVv+.15)**2)/.05)+.018*np.sin(CU*9+CVv*6)*np.cos(CVv*13)
PLK=empty("plank",(0,0,.155),BS); box((0,0,.07),(.06,2*BLY+.34,.14),"wood",PLK,.008)
for s in(-1,1): cyl((0,s*.45,.13),(-.16,s*.45,.42),.018,"wood",PLK,8); cyl((-.16,s*.45-.09,.42),(-.16,s*.45+.09,.42),.02,"wood",PLK,8)
# bag + bricks as set dressing
for i in range(7): box((-2.15+.0*(i%2),-.35+.24*(i%3),.06+.1*(i//3)),(.20,.22,.09),"brick",BS,.01)
def plankx(t): return -BLX+.15+(2*BLX-.30)*float(E((rel(t,"board")-1.6)/(S["board"][1]-S["board"][0]-2.0)))
def cement(px):
    k=np.clip((px-CU)/.10,0,1); front=np.exp(-((CU-px-.10)/.085)**2)*(CU>px-.02)*(.055+.03*np.sin(CVv*9+px*5))*min(1,max(0,(px+BLX-.15)*2.5)); return .155+1.5*_hump*(1-k)+front
# ---- rough, un-pressed bed left by the auger
LU,LV=np.meshgrid(np.linspace(0,1,70),np.linspace(-1,1,70),indexing="ij"); LBED=grid(LU,LV,LU*0,"chunk",None); nl=5200; lr=rng.uniform(0,1,(3,nl)); LBR=rocks(np.zeros((nl,3)),rng.uniform(.016,.042,nl),"chunk",None,.9); _LB=np.empty(nl*36,np.float32); LBR.data.vertices.foreach_get("co",_LB); _LB=_LB.reshape(nl,12,3)
def loosebed(xa,xb):
    def f(x,v):
        y=v*(w.HALF+.10); e=np.clip((1-np.abs(v))/.13,0,1); ed=np.clip((x-xa)/.3,0,1); return x,y,w.h(x)-.02+e*ed*(.36+.055*np.sin(x*5.1+y*2.2)+.05*np.sin(y*4.3-x*2.0)+.03*np.sin(x*11+y*7))
    sset(LBED,np.stack(f(xa+(xb-xa)*LU,LV),-1)); xr=xa+lr[0]*3.2; x,y,z=f(xr,lr[1]*2-1); V=_LB+np.stack([x,y,z],-1)[:,None]; V[(x>xb)|(z<w.h(x)+.01)]-=[0,0,4]; sset(LBR,V)
# ---- torn patches behind a cold plate
TEAR=[]; _c0=w.mx(w.SH["cold"][0])-3.0; _c1=w.mx(w.SH["cold"][1])-3.05
for i in range(13):
    x=_c0+.1+(_c1-_c0-.2)*((i*.618)%1); y=-1.45+2.9*((i*.414+.1)%1); e=empty("tear",(x,y,float(w.mat_top(x))+.004)); TEAR.append((e,x)); th0=np.linspace(0,6.283,26); q=rng.uniform(0,6,4); rr0=rng.uniform(.13,.27)*(1+.30*np.sin(th0*3+q[0])+.22*np.sin(th0*5+q[1]))
    V=[(0,0,0)]+[(r*1.25*math.cos(a),r*.8*math.sin(a),0) for r,a in zip(rr0,th0)]; mesh("tr",V,[(0,k,k+1) for k in range(1,26)],"gravel",e)
    a=rng.uniform(0,6.283,70); r=np.interp(a,th0,rr0)*rng.uniform(.85,1.2,70); rocks(np.c_[r*1.25*np.cos(a),r*.8*np.sin(a),0*a+.012],rng.uniform(.014,.036,70),"chunk",e,.8)
# ---- mixer drum for the teaser lorry
DRM=empty("drum",(.35,0,1.95),LO); DRM.rotation_euler=(0,.17,0); DSP=empty("dsp",(0,0,0),DRM)
_dz=np.array([0,.25,.9,1.7,2.5,3.1,3.45]); _dr=np.array([.50,.66,.98,1.12,1.0,.66,.40]); _s=np.linspace(0,3.45,40); _r=np.interp(_s,_dz,_dr)
for _ in range(3): _r[1:-1]=(_r[:-2]+2*_r[1:-1]+_r[2:])/4
_S,_T=np.meshgrid(_s,np.linspace(0,2*np.pi,49),indexing="ij"); _R=np.repeat(_r[:,None],49,1); grid(_S,_R*np.cos(_T),_R*np.sin(_T),"cream",DSP)
for o0 in(0,2.094,4.189): _a=_s/3.45*6.3+o0; tube(np.c_[_s,(_r+.005)*np.cos(_a),(_r+.005)*np.sin(_a)],.055,"body",DSP,6,.02)
mesh("dcap",[(0.0,.5*math.cos(a),.5*math.sin(a)) for a in np.arange(24)*.2618],[tuple(range(24))],"black",DSP)
for x in(.55,3.3):
    for s in(-1,1): cyl((x,s*.55,.85),(x+.1,s*.45,1.45),.06,"dark",DRM.parent,8).parent=DRM; 
CHU=empty("chute",(0,0,0),LO); tube([(.25,0,1.45),(-.15,0,1.15),(-.55,0,.95)],.20,"steel",CHU,8,.10); prism([(.0,2.75),(.35,2.55),(.30,2.2),(-.05,2.25)],-.35,.35,"maroon",CHU,.02)

# ============ steam cards
def steam_mat(seed):
    m=bpy.data.materials.new("steam"); nt=m.node_tree; N=nt.nodes; L=nt.links; N.clear(); o=N.new("ShaderNodeOutputMaterial"); mx=N.new("ShaderNodeMixShader"); tr=N.new("ShaderNodeBsdfTransparent"); em=N.new("ShaderNodeEmission"); em.inputs[0].default_value=(.92,.90,.86,1); em.inputs[1].default_value=.75
    tc=N.new("ShaderNodeTexCoord"); n=N.new("ShaderNodeTexNoise"); n.noise_dimensions="4D"; n.inputs["Scale"].default_value=2.6; n.inputs["Detail"].default_value=4; mp=N.new("ShaderNodeMapping"); L.new(tc.outputs["Object"],mp.inputs[0]); L.new(mp.outputs[0],n.inputs["Vector"])
    g=N.new("ShaderNodeTexGradient"); g.gradient_type="SPHERICAL"; L.new(tc.outputs["Object"],g.inputs[0]); r=N.new("ShaderNodeMapRange"); r.inputs[1].default_value=.46; r.inputs[2].default_value=.78; L.new(n.outputs[0],r.inputs[0])
    a=N.new("ShaderNodeMath"); a.operation="MULTIPLY"; L.new(r.outputs[0],a.inputs[0]); L.new(g.outputs[0],a.inputs[1]); b=N.new("ShaderNodeMath"); b.operation="MULTIPLY"; L.new(a.outputs[0],b.inputs[0]); L.new(b.outputs[0],mx.inputs[0]); L.new(tr.outputs[0],mx.inputs[1]); L.new(em.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs[0]); return m,mp,n,b
SM=[]
for i in range(5):
    m,mp,n,b=steam_mat(i); o=mesh("steam",[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[(0,1,2,3)],m); o.visible_shadow=False; o.visible_diffuse=False; o.visible_glossy=False; SM.append((o,mp,n,b))
def steam(i,pos,size,amt,t,cam):
    o,mp,n,b=SM[i]; on=amt>.01; vis(o,on)
    if not on: return
    d=Vector(cam)-Vector(pos); o.location=pos; o.rotation_euler=d.to_track_quat("Z","Y").to_euler(); o.scale=(size,size*1.1,1); mp.inputs[1].default_value=(0,-t*.45,0); n.inputs["W"].default_value=i*7+t*.25; b.inputs[1].default_value=amt

# ============ light, sky, camera
wd=bpy.data.worlds.new("w"); sc.world=wd; nt=wd.node_tree; N=nt.nodes; L=nt.links; bg=N["Background"]
sky=N.new("ShaderNodeTexSky"); sky.sky_type="MULTIPLE_SCATTERING"; sky.sun_disc=False; SEL=math.radians(33); SAZ=math.radians(212); sky.sun_elevation=SEL; sky.sun_rotation=SAZ; sky.aerosol_density=1.6
tc=N.new("ShaderNodeTexCoord"); sp=N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"],sp.inputs[0]); mp=N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(1,1,3.2); L.new(tc.outputs["Generated"],mp.inputs[0]); n=N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=3.1; n.inputs["Detail"].default_value=6; L.new(mp.outputs[0],n.inputs["Vector"])
r=N.new("ShaderNodeMapRange"); r.inputs[1].default_value=.50; r.inputs[2].default_value=.72; r.inputs[4].default_value=.85; L.new(n.outputs[0],r.inputs[0]); mxn=N.new("ShaderNodeMix"); mxn.data_type="RGBA"; L.new(r.outputs[0],mxn.inputs[0]); L.new(sky.outputs[0],mxn.inputs[6]); mxn.inputs[7].default_value=(5.2,4.9,4.6,1); L.new(mxn.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=float(os.environ.get("SKY",.16))
sl=bpy.data.lights.new("sun","SUN"); sl.energy=4.6; sl.angle=.012; sl.color=(1,.86,.69); so=bpy.data.objects.new("sun",sl); col.objects.link(so); so.rotation_euler=(-Vector((-.50*math.cos(SEL),-.86*math.cos(SEL),math.sin(SEL)))).to_track_quat("-Z","Y").to_euler()
cd=bpy.data.cameras.new("cam"); cam=bpy.data.objects.new("cam",cd); col.objects.link(cam); sc.camera=cam; cd.sensor_fit="HORIZONTAL"; cd.sensor_width=24; cd.clip_end=900; cd.clip_start=.05; cd.dof.use_dof=True; cd.dof.aperture_fstop=3.2

# ============ per-frame state
E=w.ease; S=w.SH; IX=w.ORDER.index
def rel(t,n): return t-S[n][0]
def near(c,names): return c in names
LSW=(S["layers"][0]+.9,S["layers"][1]-.5)                   # second-layer pass
def layx(t): e=(t-LSW[0])/(LSW[1]-LSW[0]); return cx-6.0+12.*min(1.35,max(-.1,e))      # screed edge during that pass
def rollx(t): return cx-7.0+max(0,t-S["roller"][0])*3.0
def sink(x,top,t): # roller: thick spots settle more
    th=top-w.h(x); done=np.clip((rollx(t)+1.35-x)/.35,0,1); return top-.20*th*done
NOTOW=("build","empty","truck","push","gap","conveyor","pile","auger","loose"); NOAUG=NOTOW[:7]
SETS=("dosa","mix","cool","manual"); CUTAWAY=("section","roller","layers")
SCX=w.mx(S["screed"][0])-2.98; LBX=w.mx(S["auger"][0])-2.35
_i=lambda m,k:next(n for n in M[m].node_tree.nodes if n.bl_idname=="ShaderNodeMix").inputs[k]
WARM_C=_i("warm",7); PLATE_C=_i("plate",6)
LVL2=float(w.mat_top(XC).mean())+.10
def drop(t,a,d=.55): return 1-float(E((t-a)/d))
def state(t):
    """transforms only -> keyframed for motion blur"""
    n=w.shot(t); i=IX(n); X=w.mx(t); z,p=w.pose(X)
    if n=="layers": X=layx(t)-w.SCREED_X; z=LVL2-.07; p=0.
    ROOT.location=(X,0,float(z)); ROOT.rotation_euler=(0,-math.atan(float(p)),0)
    o={k:np.zeros(3) for k in("CH","BO","DK","CA","HO","AU","CV","TW")}
    if n=="build":
        r=rel(t,n)
        for k,v,a in(("CH",(-5,0,0),1.0),("CV",(-5,0,0),1.0),("BO",(-1.5,0,3.5),1.5),("DK",(-1.5,0,3.5),1.9),("CA",(0,0,3.5),2.3)): o[k]+=np.array(v,float)*drop(r,a,.6)
    lift=float(E((t-S["conveyor"][0])/.7)*(1-E((t-S["pile"][0]+.35)/.6)))
    if lift: o["CA"]+=np.array([0,0,6.])*lift; o["DK"]+=np.array([0,0,5.])*lift; o["BO"]+=np.array([0,0,4.4])*lift
    if n=="auger": o["AU"]+=np.array([-.9,0,1.3])*drop(rel(t,n),.1,.6)
    if n=="screed": o["TW"]+=np.array([-1.6,0,2.6])*drop(rel(t,n),.15,.9)
    if n=="hinge": o["TW"]+=np.array([-.55,0,.0])*drop(rel(t,n),.5,.9)
    for k,g in dict(CH=CH,BO=BO,DK=DK,CA=CA,HO=HO,AU=AU,CV=CV).items(): g.location=o[k]
    zs=float(w.zrigid(X) if n in("bolted","board") else w.zfloat(X))
    if n=="layers": zs=LVL2
    hz=float(z+p*HX+HZ); ang=math.asin(max(-1,min(1,(hz-HZ-zs)/w.ARM)))       # plate height -> arm angle about the hinge
    TW.location=(HX+o["TW"][0],0,HZ+o["TW"][2]); TW.rotation_euler=(0,-ang+math.atan(float(p)),0)
    LID.location=(0,0,.95*w.win(t,S["hot"][0]+.25,S["hot"][0]+3.3,.55))
    for e in WH: e.rotation_euler=(0,X/TR_R,0)
    AUROT.rotation_euler=(0,-t*4.2,0)
    for k,e in enumerate(ROT): e.rotation_euler=(0,t*1.1+k,0)
    a=S["truck"][0]; cin=float(E((t-a+.9)/1.5)); cout=float(E((t-S["gap"][0]+.1)/1.3)); d=(1-cin)*9+cout*14
    lx_=X+3.13+.10+.52-.55+d
    if n in("teaser","end"): lx_=w.P1-6.5+rel(t,"teaser")*1.75
    zl=float(w.h(np.array([lx_+.5,lx_+1.7,lx_+5.])).mean()) if n not in("teaser","end") else float(w.mat_top(np.array([lx_+.5,lx_+1.7,lx_+5.])).mean())
    LO.location=(lx_,0,zl)
    for e in LW: e.rotation_euler=(0,lx_/.52,0)
    DSP.rotation_euler=(t*1.5,0,0)
    tip=w.win(t,a+.5,S["push"][1]+.1,1.1); BED.rotation_euler=(0,-.62*tip,0); GATE.rotation_euler=(0,1.05*tip,0)
    fl=float(E((t-a-1.3)/4.5))
    k={"hook":.85,"build":.08+.85*float(E((rel(t,"build")-2.6)/2.2)),"empty":.93-.87*float(E((rel(t,"empty")-.1)/2.6))}.get(n,.06+.94*fl if n in("truck","push") else .9)
    FILL.scale=(1,1,k); BF.scale=(1,1,1-.55*fl); BF.location=(2.0-.25*fl,0,.1)
    rx=rollx(t); RO.location=(rx,0,float(w.mat_top(rx))-.05)
    for e in RD: e.rotation_euler=(0,rx/.62,0)
    g=float(E(rel(t,"dosa")/.45+.3)); ST.scale=(max(g,.001),)*3; g2=float(E((rel(t,"mix")+.6)/.8)); HP.scale=(max(g2,.001),)*3
    r=rel(t,"dosa"); b=np.clip((r-1.5)/2.0,0,1); R=.04+.31*b; th_=b*2*np.pi*4.2; k=float(E((r-3.6)/.7))
    LD.location=Vector((R*.93*math.cos(th_),R*.93*math.sin(th_),.845+.35*(float(E((r-3.5)/.5))+1-float(E((r-1.0)/.5)))))+Vector((1.5*k,-.2*k,.3*k)); LD.rotation_euler=(0,0,th_*.15)
    # shovel strokes: dig -> carry -> tip -> back
    ph=(rel(t,"manual")/1.35)%1; A_=w.HEAP+np.array([-.80,-.35,.16]); B_=w.HEAP+np.array([-1.65+.35*math.sin(7*int(rel(t,"manual")/1.35)),-.45,.20])
    go=float(E((ph-.22)/.30)); bk=float(E((ph-.72)/.26)); m=go*(1-bk); P_=A_+(B_-A_)*m+np.array([.18*float(E(ph/.16)*(1-E((ph-.18)/.14))),.0,.32*math.sin(math.pi*m)]); SHV.location=P_
    SHV.rotation_euler=(-.1+.25*m,1.0*w.win(ph,.52,.80,.12),-1.05-.25*m); SHL.scale=(max(.001,float(E((ph-.10)/.1)*(1-E((ph-.58)/.1)))),)*3
    PAT.scale=(.35+.65*float(E(rel(t,"manual")/4.5)),)*2+(1,)
    PLK.location=(plankx(t),0,.155); PLK.rotation_euler=(.0,0,.05*math.sin(t*9)*float(.02<(plankx(t)+BLX-.15)/(2*BLX-.3)<.98))
    P,Q,F=w.camera(t); d=Vector(Q-P); cam.location=P; cam.rotation_euler=d.to_track_quat("-Z","Y").to_euler(); cd.lens=F; cd.dof.focus_distance=d.length
MOV=[ROOT,CH,BO,DK,CA,HO,AU,CV,TW,LID,AUROT,LO,BED,GATE,RO,LD,SHV,PLK,DSP,cam]+WH+LW+RD
def meshes(t):
    n=w.shot(t); i=IX(n); X=w.mx(t); X0=X; r=rel(t,n)
    if n=="layers": X=layx(t)-w.SCREED_X
    for o,y in TRK: sset(o,shoes(X,y))
    belt=n in("conveyor","pile","auger"); cs=t*.75; tail=1.
    if n=="conveyor": tail=float(E((r-.9)/2.6)*.95+.05)
    vis(ROOT,True)
    vis(LOAD,belt); vis(SLAT,belt)
    if belt: sset(SLAT,slats(cs)); sset(LOAD,load(cs,tail))
    # mix in front of the screed
    sp=w.HALF; hg=.34
    if n=="pile": sp=.02+.5*float(E(r/1.3)); hg=.05+.27*float(E(r/1.3))
    if n=="auger": sp=.52+(w.HALF+.2-.52)*float(E((r-.8)/2.8)); hg=.32
    rdg=n not in("build","empty","truck","push","gap","conveyor")+CUTAWAY[1:]
    if rdg: ridge(X,sp+(.45 if n=="float" else .16 if sp>=w.HALF else 0),hg)
    vis(RIDGE,rdg); vis(RCH,rdg)
    lb=n in("auger","loose","screed","cold","hot"); vis(LBED,lb); vis(LBR,lb)
    if lb: loosebed(LBX,max(LBX+.05,X-2.0) if n in("auger","loose") else SCX+.1)
    # mat
    sx=X+w.SCREED_X-.02; cut=n in CUTAWAY; lo=-44
    if n in("screed","cold","hot"): lo=SCX
    if n=="layers" or n=="roller": sx=w.mx(S["section"][1])+w.SCREED_X-.02+6
    if n in("teaser","end"): sx=w.P1+95
    xs=np.linspace(max(lo,sx-(24 if n not in("lapse","teaser","end") else 34 if n=="lapse" else 125)),max(lo+.01,sx),MN)
    vis(MAT,n not in NOTOW)
    mode="rigid" if n in("bolted","board") else "float"; x_b=w.mx(S["bolted"][0])-2.2
    top=w.mat_top(xs,mode,x_b)
    if n in("roller","layers"): top=sink(xs,top,t if n=="roller" else 1e3)
    if n=="float":                       # the mix being squeezed in under the raised front edge
        xs=np.r_[xs[:-40],np.linspace(xs[-41]+.01,X-2.27,40)]; top=w.mat_top(np.minimum(xs,sx),mode,x_b)+np.clip((xs-(X-2.66))/.38,0,1)*.10
    sset(MAT,matV(xs,top,None,0 if cut else .09))
    l2=n=="layers" and t>LSW[0]-.05; vis(MAT2,l2)
    if l2:
        x2=np.linspace(PL-4,max(PL-3.9,min(layx(t),PR+1)),MN); b0=sink(x2,w.mat_top(x2),1e3); sset(MAT2,matV(x2,.25*(b0-b0.mean())+LVL2,b0))
    vis(FACE,cut); vis(FR,cut); vis(pit,cut)
    for o in(G_near,N_near,B_near): vis(o,not cut)
    if cut:
        tp=w.mat_top(XC); tp=sink(XC,tp,t if n=="roller" else 1e3) if n!="section" else tp; g=w.h(XC); tp=np.where(XC<sx,tp,g)
        V=np.empty((170,7,3)); V[...,0]=XC[:,None]; V[...,1]=CUT-.006; V[...,2]=g[:,None]+(tp-g)[:,None]*_ZT; sset(FACE,V)
        z=np.interp(fx,XC,g); zt=np.interp(fx,XC,tp); V=_FV+np.stack([fx,np.full(nf,CUT-.004),z+.02+(zt-z-.035)*fu],-1)[:,None]; V[fx>sx-.03]-=[0,0,5]; sset(FR,V)
    # machine parts that have "arrived" so far
    if n=="build":
        for g,a in((CH,1.0),(CV,1.0),(BO,1.5),(DK,1.9),(CA,2.3)): vis(g,r>a)
        vis(LOAD,False); vis(SLAT,False)
    early=n=="conveyor" and .7<r and t<S["pile"][0]-.35
    for g in(CA,DK,BO): 
        if early: vis(g,False)
    if n in NOAUG: vis(AU,False)
    if n=="auger": vis(AU,r>.1)
    if n in NOTOW: vis(TW,False)
    vis(TW,False) if n=="screed" and r<.15 else None
    if n not in NOTOW:
        vis(BOLT,n in("bolted","board")); vis(HEATER,n=="hot"); vis(EP[0],n!="float")
    if not belt: vis(LOAD,False); vis(SLAT,False)
    if n in("teaser","end") or n=="roller" or (n=="layers" and not LSW[0]-.1<t<LSW[1]+.3): vis(ROOT,False); vis(RIDGE,False); vis(RCH,False)
    tz=n in("teaser","end"); lo_=n in("truck","push") or (n=="empty" and t>S["truck"][0]-.95) or (n=="gap" and r<1.6) or tz
    vis(LO,lo_)
    if lo_: vis(BED,not tz); vis(DRM,tz); vis(CHU,tz)
    vis(RO,n=="roller")
    st=n in SETS; vis(ST,n in("dosa","mix")); vis(HP,st and not(n=="dosa" and t<S["mix"][0]-.6)); vis(LC,False); vis(HP_cold,False); vis(LUMP,False)
    vis(SHV,n=="manual"); vis(PAT,n=="manual")
    if n=="manual": vis(SHL,True)
    hot=1-float(E((rel(t,"cool")-.3)/2.0)); WARM_C.default_value=(.04+.38*hot,.037+.048*hot,.035-.023*hot,1)
    ice=w.win(t,S["cold"][0]+.1,S["hot"][0]+.3,.5); PLATE_C.default_value=(.012+.22*ice,.20+.32*ice,.27+.50*ice,1)
    for e,x in TEAR: vis(e,n in("cold","hot") and x<sx-.28)
    vis(BS,n=="board" or n=="bolted" and t>S["board"][0]-.5)
    if n=="board": sset(CEM,np.stack([CU,CVv,cement(plankx(t))],-1))
    elif n=="bolted": sset(CEM,np.stack([CU,CVv,cement(-BLX+.15)],-1))
    if n=="dosa" or n=="mix":
        rd=rel(t,"dosa"); b=np.clip((rd-1.5)/2.0,0,1); R=.04+.34*b; rr=br[:,None]*R*(1+.02*np.sin(th*5)+.015*np.sin(th*11)); zz=.834+.016*(1-.55*b)*(1-br[:,None]**6)*(1+.35*np.sin(br[:,None]*R*190+th))
        sset(BT,np.stack([rr*np.cos(th),rr*np.sin(th),np.repeat(zz,1,1)*np.ones((1,72)) if rd>1.2 else 0*rr+.5],-1))
    # falling mix
    p1=n in("truck","push") and t>S["truck"][0]+1.1 and t<S["push"][1]-.5; p2=n=="build" and 2.5<r<4.9; vis(POUR,p1 or p2)
    if p1:
        a=(pu[:,0]+t*1.5)%1; lx0=LO.location.x+.25; V=_PV+np.stack([lx0-.15-1.0*a-.12*pu[:,2],(pu[:,1]-.5)*1.9,1.42-.15*a-.55*a*a+.15*pu[:,3]],-1)[:,None]; sset(POUR,V)
    if p2:
        a=(pu[:,0]+t*1.3)%1; V=_PV+np.stack([X+2.0+(pu[:,2]-.5)*1.1,(pu[:,1]-.5)*1.3,4.6-3.5*a*a+.2*pu[:,3]],-1)[:,None]; V[4.6-3.5*a*a>4.6-3.5*min(1,(r-2.5)/.6)**2+9*(r>3.1)+0]+=[0,0,0]; sset(POUR,V)
    # steam
    P,_,_=w.camera(t); O=(0,0,0,1,0); rear=lambda x,y,z,s,a:(X+x,y,z,s,a); sl_=[]
    if n in("hook","bolted","hinge","slow","reveal","lapse","float"): sl_=[rear(-2.2,-.9,1.0,1.0,.45),rear(-2.1,.7,1.05,1.1,.45),rear(-3.4,0,.7,1.1,.22),rear(1.9,0,1.5,.9,.3)]
    if n in("truck","push","gap"): sl_=[rear(2.0,-.3,1.5,1.0,.5),rear(2.9,.3,1.7,1.0,.4)]
    if n=="build": sl_=[rear(2.0,0,1.6,1.0,.55*float(E((r-2.8)/1)))]
    if n=="empty": sl_=[rear(2.0,0,1.5,1.0,.5*(1-float(E(r/2.5))))]
    if n in("conveyor","pile","auger","loose"): sl_=[rear(-2.0,0,1.0,1.0,.45),rear(0,0,1.1,.9,.35),rear(1.9,0,1.5,.8,.35),rear(-2.1,-1.1,.85,.7,.3)]
    if n in("screed","cold","hot"): sl_=[rear(-2.2,-1.1,.9,.8,.35),rear(-2.2,.7,.95,.9,.35),rear(-3.3,-.6,.6,.8,.25 if n!="cold" else .05)]
    if n=="section": sl_=[rear(-2.6,0,.9,1.1,.5)]
    if n=="dosa": sl_=[(SET[0],SET[1],1.15,.42,.6*w.win(t,S[n][0]+1.9,S[n][1]+1,1))]
    if n in("mix","cool"): sl_=[(HEAP[0]-.1,HEAP[1],.85,1.0,.95*hot*g2_(t)),(HEAP[0]+.35,HEAP[1]+.2,1.15,1.0,.8*hot*g2_(t))]
    for k,(a,b,c,s,m) in enumerate((sl_+[O]*5)[:5]): steam(k,(a,b,c),s,m,t,P)
SET,HEAP=w.SET,w.HEAP
def g2_(t): return float(E((rel(t,"mix")+.2)/.9))
# ============ render setup
sc.render.engine="CYCLES"; c=sc.cycles; c.samples=SPP; c.use_adaptive_sampling=True; c.adaptive_threshold=.06; c.adaptive_min_samples=3; c.use_denoising=True; c.denoiser="OPENIMAGEDENOISE"; c.denoising_quality="BALANCED"; c.denoising_prefilter="FAST"; c.denoising_input_passes="RGB_ALBEDO_NORMAL"
c.max_bounces=2; c.diffuse_bounces=1; c.glossy_bounces=1; c.transparent_max_bounces=8; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=3; c.use_fast_gi=True; c.fast_gi_method="REPLACE"; c.ao_bounces=1; c.ao_bounces_render=1; sc.world.light_settings.distance=6
sc.render.use_persistent_data=True; sc.render.resolution_x=RX; sc.render.resolution_y=RY; sc.render.resolution_percentage=100; sc.render.fps=w.FPS
sc.render.threads_mode="FIXED"; sc.render.threads=int(os.environ.get("THR",4))
sc.view_settings.view_transform="AgX"; sc.view_settings.look="AgX - Medium High Contrast"; sc.view_settings.exposure=float(os.environ.get("EXPO",.0))
sc.render.image_settings.file_format="PNG"; sc.render.image_settings.compression=30
MB=os.environ.get("MB","1")=="1"; sc.render.use_motion_blur=MB; sc.render.motion_blur_shutter=.45
def key(f):
    state(f/w.FPS)
    for o in MOV: 
        o.keyframe_insert("location",frame=f); o.keyframe_insert("rotation_euler",frame=f)
def frame(f,path):
    t=f/w.FPS
    if MB:
        for o in MOV: o.animation_data_clear()
        # stay inside the shot so cuts never smear
        fs=[g for g in(f-1,f+1) if 0<=g and (w.shot(g/w.FPS)==w.shot(t) or w.shot(max(t,g/w.FPS)) not in w.CUTS)]
        for g in fs+[f]: key(g)
        sc.frame_set(f); 
    state(t); meshes(t); flush(); sc.render.filepath=path; bpy.ops.render.render(write_still=True)
if __name__=="__main__":
    a=sys.argv
    if "--still" in a:
        for s in a[a.index("--still")+1].split(","):
            t0=time.time(); frame(int(float(s)*w.FPS),f"{W}/st/{float(s):06.2f}.png"); print("STILL",s,round(time.time()-t0,2),flush=True)
    else:
        st,step=int(a[1]),int(a[2]); en=int(a[3]) if len(a)>3 else w.NF
        for f in range(st,en,step):
            p=f"{W}/{os.environ.get('OUT','fr')}/{f:05d}.png"
            if os.path.exists(p): continue
            t0=time.time(); q=p[:-4]+f".part{st}.png"; frame(f,q); os.replace(q,p); print(f,round(time.time()-t0,2),flush=True)
