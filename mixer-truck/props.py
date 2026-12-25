"""Everyday-life analogy props on a kitchen table: tea, bowls, screw, washing machine, bottle, bicycle gears."""
import bpy, math, random
import numpy as np
from mathutils import Vector
import model as m
from model import mat,box,lathe,cyl,rod,tube,prism,mesh,boolean,link,empty,light,nodes,math_,M,sm,rrect,pi

def clear(name,tint,refl=1.5):
    """tinted see-through material without refraction (clean at low sample counts)"""
    mt,nt,b=nodes(name); out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    t=nt.nodes.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(*tint,1); g=nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.04
    f=nt.nodes.new('ShaderNodeLayerWeight'); f.inputs[0].default_value=.22; x=nt.nodes.new('ShaderNodeMixShader'); L=nt.links.new
    L(math_(nt,'MULTIPLY',f.outputs[0],.8),x.inputs[0]); L(t.outputs[0],x.inputs[1]); L(g.outputs[0],x.inputs[2]); L(x.outputs[0],out.inputs['Surface']); return mt

def table():
    mat('cream',(.62,.55,.43),.5,0,.06,nscale=1.5); mat('lamp',(1,1,1),.5,emit=(1,.9,.72),estr=6); M['lamp'].cycles.emission_sampling='NONE'
    mat('leaf',(.05,.16,.03),.5,0,.2,nscale=4); mat('pot',(.55,.20,.09),.7,0,.1); mat('white',(.80,.80,.78),.25,0,.03,coat=.5); mat('navy',(.03,.06,.14),.4); mat('teal',(.03,.22,.22),.35,0,.06,coat=.5)
    mt,nt,b=nodes('table'); L=nt.links.new; tc=nt.nodes.new('ShaderNodeNewGeometry'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.35,4.5,1); L(tc.outputs['Position'],mp.inputs[0])
    n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.6; n.inputs['Detail'].default_value=9; n.inputs['Distortion'].default_value=.6; L(mp.outputs[0],n.inputs['Vector'])
    c=nt.nodes.new('ShaderNodeValToRGB'); e=c.color_ramp.elements; e[0].position=.33; e[1].position=.68; e[0].color=(.10,.040,.014,1); e[1].color=(.36,.17,.065,1); L(n.outputs[0],c.inputs[0])
    s=nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Position'],s.inputs[0]); ln=math_(nt,'LESS_THAN',math_(nt,'FRACT',math_(nt,'DIVIDE',s.outputs[1],1.15)),.012)
    x=nt.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; L(ln,x.inputs[0]); L(c.outputs[0],x.inputs[6]); x.inputs[7].default_value=(.02,.008,.003,1); L(x.outputs[2],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.33; b.inputs['Coat Weight'].default_value=.3
    box((18,18,.3),(0,-2.8,-.15),'table',None,.04)
    # wall with tiles, shelf, window, plant
    mt,nt,b=nodes('tiles'); L=nt.links.new; g=nt.nodes.new('ShaderNodeNewGeometry'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(pi/2,0,0); L(g.outputs['Position'],mp.inputs[0]); br=nt.nodes.new('ShaderNodeTexBrick'); L(mp.outputs[0],br.inputs[0])
    br.offset=0; br.inputs['Scale'].default_value=1; br.inputs['Brick Width'].default_value=.9; br.inputs['Row Height'].default_value=.9; br.inputs['Mortar Size'].default_value=.018
    br.inputs['Color1'].default_value=(.24,.40,.40,1); br.inputs['Color2'].default_value=(.29,.45,.44,1); br.inputs['Mortar'].default_value=(.5,.5,.47,1); L(br.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.22
    box((30,.2,5.2),(0,7.1,1.0),'tiles',None,0); box((30,.2,10),(0,7.12,8.6),'cream',None,0); box((30,.3,.12),(0,7.0,3.62),'white',None,.02)
    mt=mat('sky',(.8,.9,1),.3,emit=(.95,.97,1),estr=2.2); mt.cycles.emission_sampling='NONE'
    box((3.0,.06,3.4),(3.6,6.98,6.6),'sky',None,0)
    for x in(2.05,3.6,5.15): box((.13,.16,3.6),(x,6.93,6.6),'white',None,.02)
    for z in(4.85,6.6,8.35): box((3.2,.16,.13),(3.6,6.93,z),'white',None,.02)
    box((4.6,.9,.12),(-3.0,6.6,5.0),'wood',None,.02)
    for i,(k,h) in enumerate((('copper',.8),('white',1.0),('red',.65),('teal',.9),('yellow',.7))): cyl(.28,h,(-4.6+.72*i,6.6,5.06+h/2),k,None,seg=32,bev=.05); cyl(.2,.1,(-4.6+.72*i,6.6,5.1+h),'dsteel',None,seg=32)
    # plant, softly out of the way
    lathe([(1e-4,0),(.38,0),(.5,.75),(.54,.75),(.54,.85),(.46,.85),(1e-4,.7)],'pot',None,(-4.4,5.2,0))
    r=random.Random(3)
    for i in range(26):
        a=r.uniform(0,2*pi); l=r.uniform(.7,1.5); h=r.uniform(.6,1.7); p=[Vector((-4.4,5.2,.8)),Vector((-4.4+.45*l*math.cos(a),5.2+.45*l*math.sin(a),.8+h)),Vector((-4.4+l*math.cos(a),5.2+l*math.sin(a),.8+h*.75))]
        n=Vector((-math.sin(a),math.cos(a),0))*.13; mesh('leaf',[p[0],p[1]+n,p[2],p[1]-n],[(0,1,2,3)],'leaf',smooth=0)
    light('AREA',(-4.5,-4,6.5),(0,0,.8),520,3.2,(1,.93,.83)); light('AREA',(5,-3.2,4.5),(0,0,1),210,3,(.85,.93,1)); light('AREA',(1.5,4.5,6),(0,0,1),240,2.5,(1,.95,.88))
    bg=bpy.context.scene.world.node_tree.nodes['Background']; bg.inputs[0].default_value=(.75,.78,.82,1); bg.inputs[1].default_value=.35

def stone_mesh(name,mt,seed=1):
    import bmesh; r=random.Random(seed); b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=2,radius=1)
    for v in b.verts: v.co*=r.uniform(.78,1.12)
    me=bpy.data.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(M[mt]); me.shade_smooth(); me.set_sharp_from_angle(angle=.5); return me
def inst(me,loc=(0,0,0),s=1,parent=None,rot=(0,0,0)):
    o=bpy.data.objects.new('i',me); o.location=loc; o.scale=(s,)*3 if isinstance(s,(int,float)) else s; o.rotation_euler=rot; return link(o,parent)

# ------------------------------------------------------------ mix bowls
def bowl(loc,r,h,mt='steel'):
    e=empty('bowl',loc); lathe([(1e-4,0),(r*.6,0),(r*.86,h*.35),(r*.97,h*.8),(r,h),(r*1.05,h+.015),(r*1.05,h+.03),(r*.99,h+.03),(r*.94,h*.8),(r*.83,h*.38),(r*.55,.03),(1e-4,.03)],mt,e,seg=72); return e
def bowls():
    mat('cement',(.30,.31,.32),.95,0,.08,.25,nscale=12); mat('sandy',(.62,.42,.20),.95,0,.15,.5,nscale=30); mat('stone',(.16,.165,.18),.75,0,.3,.3,nscale=3); clear('water',(.45,.75,.92))
    mat('wblue',(.10,.45,.72),.12,0,coat=.3,emit=(.05,.35,.65),estr=.25); B=[]
    P=[(-1.12,-.75),(1.12,-.75),(-1.12,1.9),(1.12,1.9)]
    for k,(x,y) in enumerate(P):
        b=bowl((x,y,0),.62,.42); heap=empty('heap',(0,0,.19),b)
        if k<2: o=m.pile(); o.data.materials[0]=M[('cement','sandy')[k]]; o.parent=heap; o.scale=(.46,.46,.42)
        elif k==2:
            r=random.Random(5); me=[stone_mesh('st%d'%q,'stone',q) for q in range(4)]
            for i in range(150): a=r.uniform(0,2*pi); q=r.random()**.5*.47; inst(me[i%4],(q*math.cos(a),q*math.sin(a),.02+(.47-q)*r.uniform(.2,.8)),r.uniform(.05,.085),heap,(r.random()*6,r.random()*6,0))
        else: cyl(.47,.02,(0,0,.02),'wblue',heap,seg=64)
        B.append((b,heap))
    big=bowl((0,.55,0),.80,.55); c=m.pile(); c.location=(0,.55,.26); return B,big,c

# ------------------------------------------------------------ tea
def tea():
    clear('tglass',(.93,.95,.95)); clear('teal_',(.95,.66,.30)); mat('sugar',(.93,.93,.92),.35,emit=(1,1,1),estr=.7); M['sugar'].cycles.emission_sampling='NONE'; e=empty('tea')
    lathe([(1e-4,.0),(.50,.0),(.54,.05),(.60,.8),(.70,1.9),(.735,1.9),(.735,1.93),(.70,1.95),(.665,1.9),(.57,.82),(.50,.13),(1e-4,.12)],'tglass',e,seg=80)
    lathe([(1e-4,.14),(.49,.14),(.555,.82),(.625,1.55),(1e-4,1.55)],'teal_',e,seg=80)
    lathe([(1e-4,.0),(.62,.0),(.95,.10),(1.05,.16),(1.03,.18),(.9,.13),(.6,.04),(1e-4,.04)],'white',None,(0,0,-.0),seg=80); e.location=(0,0,.045)
    r=random.Random(2); g=[]; me=bpy.data.meshes.new('cube'); q=.5; me.from_pydata([(a*q,b*q,c*q) for a in(-1,1) for b in(-1,1) for c in(-1,1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); me.materials.append(M['sugar'])
    for i in range(420):
        a=r.uniform(0,2*pi); d=r.random()**.5; g.append((inst(me,rot=(r.random()*3,r.random()*3,r.random()*3)),a,d,r.random(),r.uniform(.034,.054),r.random()))
    s=empty('spoon'); rod((0,0,.12),(0,0,2.55),.030,'chrome',s,20); o=lathe([(1e-4,-.05),(.10,-.045),(.17,-.0),(.175,.01),(.10,-.025),(1e-4,-.03)],'chrome',s,(0,0,0),seg=40); o.rotation_euler=(pi/2-.2,0,0); o.scale=(1,1.35,1); cyl(.055,.25,(0,0,2.6),'chrome',s,seg=20,bev=.03)
    for x,y,rr in((-1.75,.9,.2),(-1.45,1.25,.4),(-1.95,1.35,1.0)): box((.30,.30,.30),(x,y,.15),'sugar',None,.03,rot=(0,0,rr))
    return e,g,s

# ------------------------------------------------------------ screw
def screw():
    R,H,p,L=.17,.085,.24,2.0; n=int(L/p*48)+1; k=48; v=[];f=[]
    zs=np.linspace(-L,0,int(L/p*14)+1)
    for z in zs:
        tip=min(1,(z+L)/.42+.02)
        for j in range(k):
            a=2*pi*j/k; q=(z/p-a/(2*pi))%1; h=H*max(0,1-abs(q-.5)/.27)*(1 if z<-.42 else max(0,1-(z+.42)/.1)); r=(R*(tip**.75)+h*min(1,tip*1.6)); v.append((r*math.cos(a),r*math.sin(a),z))
    N=len(zs); f=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(N-1) for j in range(k)]
    e=empty('screw'); mesh('thread',v,f,'steel',e,smooth=50)
    hd=lathe([(R,-.001),(.24,.02),(.40,.16),(.40,.20),(.34,.245),(.2,.27),(1e-4,.28)],'steel',e,seg=64)
    c=[box((.40,.075,.3),(0,0,.32),None,None,0),box((.075,.40,.3),(0,0,.32),None,None,0)]; bpy.context.view_layer.update(); boolean(hd,c); sm(hd,35)
    d=empty('driver',(0,0,.18),e); rod((0,0,0),(0,0,1.25),.055,'chrome',d,24); lathe([(.06,1.2),(.13,1.24),(.17,1.4),(.15,1.55),(.20,1.8),(.21,2.3),(.17,2.55),(1e-4,2.6)],'red',d,seg=10,smooth=60)
    # wood block, front half cut away
    mt,nt,b=nodes('pine'); g=nt.nodes.new('ShaderNodeNewGeometry'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.5,3,5); nt.links.new(g.outputs['Position'],mp.inputs[0]); t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=2; t.inputs['Detail'].default_value=7; nt.links.new(mp.outputs[0],t.inputs[0])
    cr=nt.nodes.new('ShaderNodeValToRGB'); q=cr.color_ramp.elements; q[0].position=.35; q[1].position=.65; q[0].color=(.42,.22,.08,1); q[1].color=(.72,.46,.22,1); nt.links.new(t.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.6
    n=[(.205*math.cos(q),.205*math.sin(q)) for q in np.linspace(pi,0,24)]
    prism([(-1.3,0)]+n+[(1.3,0),(1.3,1.3),(-1.3,1.3)],1.6,'pine',None,(0,0,.95),axis='Z'); box((2.6,1.3,.16),(0,.65,.075),'pine',None,0)
    return e,p

# ------------------------------------------------------------ washing machine
def washer():
    e=empty('washer'); mat('holes',(.30,.31,.33),.35,.9); b=box((2.7,2.2,3.5),(0,1.1,1.80),'white',e,.10); c=cyl(1.02,1.9,(0,.75,1.62),None,None,'Y',96); bpy.context.view_layer.update(); boolean(b,[c]); sm(b,35)
    tube([(1.06*math.cos(a),-.02,1.62+1.06*math.sin(a)) for a in np.linspace(0,2*pi,33)[:-1]],.075,'chrome',e,cyclic=True)
    d=empty('wdrum',(0,.05,1.62),e); lathe([(1.0,0),(1.0,1.45),(1e-4,1.45)],'holes',d,axis='Y',seg=96)
    for i in range(20):
        for j in range(4): a=2*pi*(i+.5*(j%2))/20; cyl(.035,.01,(.992*math.cos(a),.25+.3*j,.992*math.sin(a)),'black',d,'X',seg=10,bev=.001,rot=(0,-a,0))
    for i in range(3): a=2*pi*i/3; prism([(.99*math.cos(a-.22),.99*math.sin(a-.22)),(.99*math.cos(a+.22),.99*math.sin(a+.22)),(.74*math.cos(a+.05),.74*math.sin(a+.05)),(.74*math.cos(a-.05),.74*math.sin(a-.05))],1.35,'teal',d,(0,.70,0),bevel=.03)
    clear('door',(.93,.96,.97)); lathe([(1.0,-.03),(.7,-.10),(.3,-.14),(1e-4,-.15)],'door',e,(0,0,1.62),'Y',64)
    box((2.5,.05,.45),(0,-.01,3.22),'navy',e,.02); cyl(.15,.12,(.0,-.06,3.22),'chrome',e,'Y',40,.02); mt=mat('disp',(0,0,0),.2,emit=(.2,.9,1),estr=2); box((.6,.02,.2),(.75,-.04,3.22),'disp',e,.01)
    for i in range(3): cyl(.05,.04,(-1.0+.2*i,-.04,3.22),'white',e,'Y',20)
    cl=[]; r=random.Random(9)
    for i in range(11):
        n=f'cloth{i}'; mat(n,[(.70,.05,.05),(.05,.20,.60),(.85,.60,.05),(.06,.42,.18),(.80,.80,.80),(.55,.10,.45),(.9,.35,.08)][i%7],.9,0,.1,.5,nscale=14)
        import bmesh; bb=bmesh.new(); bmesh.ops.create_icosphere(bb,subdivisions=5,radius=1); ph=[r.uniform(0,6) for _ in range(6)]
        for v in bb.verts: c=v.co; v.co=c*(1+.20*math.sin(4*c.x+ph[0]+2*math.sin(3*c.z+ph[3]))+.14*math.sin(7*c.y+ph[1]+2*c.x)+.09*math.sin(11*c.z+ph[2]+3*c.y))
        me=bpy.data.meshes.new(n); bb.to_mesh(me); bb.free(); me.materials.append(M[n]); me.shade_smooth(); cl.append((inst(me,s=(r.uniform(.20,.30),r.uniform(.18,.26),r.uniform(.13,.19)),parent=e),r.random(),r.uniform(.30,1.05),r.uniform(.60,.80),r.uniform(0,6)))
    return e,d,cl
def tumble(ph,R,cx,cz,a1=.80):
    """closed path: ride the wall up the right side, then fall back. returns x,z"""
    a0=-1.75; u=ph%1
    if u<.66: a=a0+(a1-a0)*u/.66; return cx+R*math.cos(a),cz+R*math.sin(a),1
    t=(u-.66)/.34; x0,z0=R*math.cos(a1),R*math.sin(a1); x1,z1=R*math.cos(a0),R*math.sin(a0); return cx+x0+(x1-x0)*(t**.85),cz+z0+.30*R*t*1.6*(1-t)*1.2+(z1-z0)*t*t,0

# ------------------------------------------------------------ drum slice
def slice_(cz):
    d=empty('slice',(0,0,cz)); w=.8
    lathe([(1.13,-w/2),(1.17,-w/2),(1.17,w/2),(1.13,w/2)],'bodypaint',d,axis='Y',seg=128,smooth=30); 
    for y in(-w/2,): lathe([(1.12,y),(1.12,y-.03),(1.20,y-.03),(1.20,y+.02)],'orpaint',d,axis='Y',seg=128)
    lathe([(1.128,w/2),(1e-4,w/2+.01)],'dsteel',d,axis='Y',seg=128)
    v=[];f=[]; N=30
    for b in range(4):
        o=len(v)
        for i in range(N+1):
            a=b*pi/2+.42*i/N; y=-w/2+.02+(w-.04)*i/N
            for r in(1.128,.72,.66): v.append((r*math.cos(a+(.07 if r==.66 else 0)),y,r*math.sin(a+(.07 if r==.66 else 0))))
        for i in range(N):
            for j in(0,1): k=o+i*3+j; f.append((k,k+1,k+4,k+3))
    mesh('paddles',v,f,'copper',d,solid=.035,smooth=50)
    # leaning concrete body
    tl=.42; P=[]; h=.36
    lim=math.acos(h/1.115)
    for a in np.linspace(-pi/2+tl-lim,-pi/2+tl+lim,60): P.append((1.115*math.cos(a),cz+1.115*math.sin(a)))
    n=50; A,B=np.array(P[-1]),np.array(P[0]); q=np.array([-math.sin(tl),math.cos(tl)])
    P+=[tuple(A+(B-A)*i/n+q*(.035*math.sin(i*.9)+.022*math.sin(i*2.1+1))*math.sin(pi*i/n)) for i in range(1,n)]
    c=prism(P,w-.06,'conc',None,(0,.0,0)); r=random.Random(6); mat('stone',(.10,.105,.12),.65,0,.25,nscale=3); me=[stone_mesh('cs%d'%i,'stone' if i%2 else 'conc',i+20) for i in range(4)]
    ck=[(inst(me[i%4]),r.random(),r.uniform(.60,1.03),r.uniform(-.38,.30),r.uniform(.030,.085),r.uniform(0,6)) for i in range(210)]
    for s in(-1,1): x=s*.62; z=cz-math.sqrt(1.30**2-.62**2); cyl(.12,.5,(x,0,z),'steel',None,'Y',40); prism([(x-.28,0),(x+.28,0),(x+.10,z),(x-.10,z)],.4,'orpaint',None,(0,0,0),bevel=.02)
    return d,ck

# ------------------------------------------------------------ bottle
BP=[(0,.30),(.04,.42),(.10,.46),(1.9,.46),(2.05,.44),(2.45,.20),(2.52,.17),(2.75,.17)]
def bottle():
    clear('pet',(.90,.95,.97)); clear('h2o',(.38,.72,.92)); mat('surf',(.10,.42,.62),.05,0,coat=1); mat('drop',(.12,.45,.65),.03,0,coat=1); mat('book',(.55,.05,.04),.5,0,.05); mat('page',(.8,.76,.65),.8)
    e=empty('bottle'); xs=[p[0] for p in BP]; rs=[p[1] for p in BP]; s=np.linspace(0,2.75,90); r=np.interp(s,xs,rs); r=np.where((s>.4)&(s<1.7),r+.010*np.sin(s*28),r)
    lathe([(1e-4,0)]+list(zip(r,s)),'pet',e,axis='X',seg=72); lathe([(.17,2.52),(.215,2.53),(.215,2.57),(.17,2.58)],'pet',e,axis='X',seg=48)
    for z in(2.63,2.70): lathe([(.172,z-.015),(.188,z),(.172,z+.015)],'pet',e,axis='X',seg=48)
    w=lathe([(1e-4,.02)]+[(max(.01,q-.018),k) for q,k in zip(r,s)][1:]+[(1e-4,2.75)],'h2o',e,axis='X',seg=72)
    nt=M['h2o'].node_tree; L=nt.links.new; out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); old=out.inputs[0].links[0].from_socket
    lv=nt.nodes.new('ShaderNodeValue'); g=nt.nodes.new('ShaderNodeNewGeometry'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); L(g.outputs['Position'],sp.inputs[0]); t=nt.nodes.new('ShaderNodeBsdfTransparent'); x=nt.nodes.new('ShaderNodeMixShader'); L(math_(nt,'GREATER_THAN',sp.outputs[2],lv.outputs[0]),x.inputs[0]); L(old,x.inputs[1]); L(t.outputs[0],x.inputs[2]); L(x.outputs[0],out.inputs[0])
    S=np.linspace(0,2.74,140); me=bpy.data.meshes.new('surf'); me.from_pydata([(0,0,0)]*280,[],[(2*i,2*i+2,2*i+3,2*i+1) for i in range(139)]); me.materials.append(M['surf']); sf=link(bpy.data.objects.new('surf',me))
    def set_(tilt,base,level):
        """axis passes (-1.35,0,base); mouth up by tilt"""
        e.location=(-1.35,0,base); e.rotation_euler=(0,-tilt,0); lv.outputs[0].default_value=level
        # horizontal plane z=level cuts the axisymmetric bottle: point = axis(s)+perp
        v=np.zeros((280,3)); ct,st=math.cos(tilt),math.sin(tilt); U=np.linspace(-.5,3.0,140)/max(ct,.1)
        q=(level-base)     # line in the axial plane z=level, param x
        X=np.linspace(-1.9,1.75,140); s_=(X+1.35)*ct+q*st; d=-(X+1.35)*st+q*ct; R=np.interp(s_,xs,rs,left=0,right=0)-.02; hw=np.sqrt(np.maximum(0,R*R-d*d))
        v[0::2]=np.stack([X,-hw,0*X+level],1); v[1::2]=np.stack([X,hw,0*X+level],1); me.vertices.foreach_set('co',v.astype(np.float32).ravel()); me.update()
    bk=empty('books'); 
    for i,(k,z) in enumerate((('book',.12),('navy',.36))): box((1.0,1.5,.22),(0,0,z),k,bk,.02); box((.96,1.46,.17),(-.035,-.03,z),'page',bk,.004)
    pd=cyl(1,.012,(0,0,.008),'drop',None,seg=80,bev=.004); return e,set_,bk,pd

# ------------------------------------------------------------ gears
def sprocket(T,r,mt,parent,arms=5):
    pts=[]; 
    for i in range(T):
        a=2*pi*i/T; w=2*pi/T
        for d,q in((-.30,-.055),(-.10,.055),(.10,.055),(.30,-.055)): pts.append(((r+q)*math.cos(a+d*w),(r+q)*math.sin(a+d*w)))
    o=prism(pts,.07,mt,parent,bevel=.006,seg=1); c=[]
    for i in range(arms):
        a=2*pi*i/arms; ri,ro=r*.30,r*.78; h=.50 if r>.5 else .42; q=[(ri*math.cos(a-h*.7),ri*math.sin(a-h*.7))]+[(ro*math.cos(a+x),ro*math.sin(a+x)) for x in np.linspace(-h,h,7)]+[(ri*math.cos(a+h*.7),ri*math.sin(a+h*.7))]; c.append(prism(q,.4,None,None,bevel=.02))
    bpy.context.view_layer.update()
    for x in c: x.parent=parent
    bpy.context.view_layer.update(); boolean(o,c); sm(o,35); cyl(r*.2,.16,(0,0,0),'dsteel',parent,'Y',40); return o
def gears():
    """small driver at the bottom, big driven wheel on top, chain between"""
    z1,z2,T1,T2=.95,2.95,12,36; pitch=.155; r1,r2=T1*pitch/2/pi,T2*pitch/2/pi; a=empty('g1',(0,0,z1)); b=empty('g2',(0,0,z2)); sprocket(T1,r1,'red',a,4); sprocket(T2,r2,'yellow',b,6)
    for i in range(1): rod((0,-.10,0),(0,-.10,-.62),.05,'chrome',a); box((.42,.42,.10),(0,-.30,-.62),'black',a,.02); cyl(.04,.3,(0,-.15,-.62),'steel',a,'Y')
    box((.22,.12,3.3),(0,.24,1.70),'teal',None,.03); box((1.8,1.0,.10),(0,.20,.05),'teal',None,.03)
    for z in(z1,z2): cyl(.05,.5,(0,.08,z),'steel',None,'Y')
    # chain centre line: arc big, tangent, arc small, tangent
    D=z2-z1; g=math.asin((r2-r1)/D); pts=[]
    for q in np.linspace(-g,pi+g,60): pts.append((r2*math.cos(q),z2+r2*math.sin(q)))
    for q in np.linspace(pi+g,2*pi-g,30): pts.append((r1*math.cos(q),z1+r1*math.sin(q)))
    pts.append(pts[0]); P=np.array(pts); s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; n=int(round(s[-1]/pitch/2))*2; K=[]
    at=lambda u:(np.interp(u%s[-1],s,P[:,0]),np.interp(u%s[-1],s,P[:,1]))
    lk=[]
    for w in(.035,.052):
        o=prism([(x,y) for x,y in rrect(pitch+.075,.085,.042)],.012,'steel',None,(0,-w,0)); o2=prism(rrect(pitch+.075,.085,.042),.012,'steel',None,(0,w,0)); lk.append((o.data,o2.data)); bpy.data.objects.remove(o); bpy.data.objects.remove(o2)
    pin=cyl(.026,.13,(0,0,0),'chrome',None,'Y',14); pm=pin.data; bpy.data.objects.remove(pin)
    for i in range(n):
        e=empty('lk'); w=(.035,.052)[i%2]; x=inst(lk[i%2][0],(0,-w,0),1,e); y=inst(lk[i%2][1],(0,w,0),1,e); inst(pm,(-pitch/2,0,0),1,e); K.append(e)
    def set_(d):
        a.rotation_euler=(0,-d/r1,0); b.rotation_euler=(0,-d/r2,0)
        for i,e in enumerate(K): p,q=at(i*s[-1]/n+d),at((i+1)*s[-1]/n+d); e.location=((p[0]+q[0])/2,0,(p[1]+q[1])/2); e.rotation_euler=(0,-math.atan2(q[1]-p[1],q[0]-p[0]),0)
    return set_,(z1,z2,r1,r2)
