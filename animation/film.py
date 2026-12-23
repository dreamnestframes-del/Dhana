"""The 2:31 film: every shot is cut to the recorded voice. usage: film.py outdir (--list f,f | --frames a:b:step) [scale] [samples]"""
import sys,os,time
HERE=os.path.dirname(os.path.abspath(__file__)); OUTD=os.path.abspath(sys.argv[1])
DUR=150.6; FPS_=24; DAWN=116.75
if sys.argv[2]=='--list': FR=[int(float(x)) for x in sys.argv[3].split(',')]
else: a,b,c=map(int,sys.argv[3].split(':')); FR=list(range(a,min(b,int(DUR*FPS_)),c))
SC_=int(sys.argv[4]) if len(sys.argv)>4 else 100; SP_=int(sys.argv[5]) if len(sys.argv)>5 else 6
night=FR[0]/FPS_<DAWN
if (FR[-1]/FPS_<DAWN)!=night: sys.exit('split night and dawn frames into separate runs')
sys.argv=['night.py','cockpit' if night else 'skijump','x.png']; __file__=HERE+'/night.py'
exec(compile(open(__file__).read().split("if SHOT=='cockpit':")[0],'night.py','exec'))
def grp(fn):
    b=set(col.objects); fn(); return [o for o in col.objects if o not in b]
def hide(g,h):
    for o in g: o.hide_render=h
ENG=set(ENGINE); FL=set(JP['flame'])
JET=[jet]+list(jet.children_recursive)
PARK=[o for o in col.objects if o.name.startswith('parked')]
for p in PARK:
    for c in p.children:                    # parked aircraft keep their wings folded
        if c.name.startswith('fold'): c.rotation_euler=(math.radians(112)*(1 if c.location.y>0 else -1),0,0)
bow_=[p for p in PARK if 0<p.location.x<20]
hide([o for p in bow_ for o in[p]+list(p.children_recursive)],True)
for i in range(-14,16):                    # wider sea
    for j in range(-13,15):
        if -6<=i<8 and -5<=j<7: continue
        o=bpy.data.objects.new('tile',sea_me); col.objects.link(o); o.parent=SEA; o.location=(i*TILE,j*TILE,-19)
[k for k in M['flame'].node_tree.nodes if k.type=='EMISSION'][0].inputs[1].default_value=1.25 if night else 1.8
SHIP=bpy.data.objects.new('SHIP',None); col.objects.link(SHIP)
for o in list(col.objects):
    if o.parent is None and o not in(SHIP,jet,SEA,far,cam,sun,key): o.parent=SHIP
SHIPALL=list(SHIP.children_recursive)

# ---- extra materials
M['skin']=mat('skin',(.28,.14,.08),.6); M['vest']=mat('vest',(.75,.55,.03),.7); M['vestg']=mat('vestg',(.05,.45,.12),.7); M['vestr']=mat('vestr',(.6,.05,.04),.7); M['pants']=mat('pants',(.03,.04,.06),.8)
M['floor']=mat('floor',(.12,.135,.15),.16,0,noise=(.5,.25)); M['wall']=mat('wall',(.42,.45,.46),.5,.1); M['tube_l']=mat('tube_l',(.95,.97,1),.5,0,16)
M['asph']=mat('asph',(.03,.032,.036),.42,0,noise=(.6,.3)); M['land']=mat('land',(.045,.075,.035),.9,0,noise=(.012,.6)); M['brk']=mat('brk',(1,.02,.01),.4,0,2); M['headl']=mat('headl',(1,.93,.8),.4,0,25)
M['guide']=mat('guide',(.05,1,.4),.5,0,5); M['warn']=mat('warn',(1,.08,.03),.5,0,6); M['amber']=mat('amber',(1,.55,.06),.5,0,6); M['blk']=mat('blk',(.01,.012,.014),.5); M['wind']=mat('wind',(.85,.95,1),.5,0,1.6)
pm=bpy.data.materials.new('puff'); pm.use_nodes=True; nt=pm.node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new; M['puff']=pm
o1=N('ShaderNodeOutputMaterial'); mxp=N('ShaderNodeMixShader'); tp_=N('ShaderNodeBsdfTransparent'); df=N('ShaderNodeBsdfDiffuse'); df.inputs[0].default_value=(.75,.78,.82,1); lw=N('ShaderNodeLayerWeight'); mp_=N('ShaderNodeMapRange'); mp_.inputs[1].default_value=1; mp_.inputs[2].default_value=.25; mp_.inputs[4].default_value=.28
L(lw.outputs['Facing'],mp_.inputs[0]); L(mp_.outputs[0],mxp.inputs[0]); L(tp_.outputs[0],mxp.inputs[1]); L(df.outputs[0],mxp.inputs[2]); L(mxp.outputs[0],o1.inputs[0])

def ball(p,r,m,n=16):
    v=[(r*sin(a)*cos(b),r*sin(a)*sin(b),r*cos(a)) for a in[pi*(i+.02)/(n+.04) for i in range(n+1)] for b in[2*pi*j/(2*n) for j in range(2*n)]]
    f=[(i*2*n+j,i*2*n+(j+1)%(2*n),(i+1)*2*n+(j+1)%(2*n),(i+1)*2*n+j) for i in range(n) for j in range(2*n)]
    o=mesh('ball',v,f,m,None,True); o.location=p; return o
NL=ball((5.95,0,1.25),.13,'headl',8); NL.parent=jet; JET.append(NL)
def person(p,rot,vest='vest',wands=False,arm=.3):
    g=bpy.data.objects.new('man',None); col.objects.link(g); g.location=p; g.rotation_euler=(0,0,rot)
    for s in(-1,1):
        cyl((0,s*.11,0),(0,s*.1,.88),.085,'pants',g,n=14); cyl((.03,s*.11,0),(.14,s*.11,.05),.08,'tyre',g,n=10)
        e=(.32,s*.42,1.38+arm) if wands else (.12,s*.32,1.02); cyl((0,s*.24,1.42),e,.055,vest,g,n=12); q=ball(e,.065,'btn',8); q.parent=g
        if wands: cyl(e,(e[0]+.1,e[1]+s*.08,e[2]+.42),.025,'amber',g,n=8)
    loft([(0,0,0,.17,.12),(.3,0,0,.2,.13),(.6,0,0,.23,.14),(.7,0,0,.1,.08)],vest,g,n=20).rotation_euler=(0,-pi/2,0); g.children[-1].location=(0,0,.85)
    q=ball((0,0,1.7),.135,vest,10); q.parent=g; q=ball((.045,0,1.655),.118,'skin',10); q.parent=g; return g

# ---- sets
CREW=grp(lambda:[person((118,9,0),pi,'vest',True),person((112,-12,0),pi*.8,'vestg'),person((96,-14,0),pi*.4,'vestr')])
PUFF=[ball((0,0,0),1,'puff',12) for _ in range(22)]; PR=[(random.random(),random.random(),random.random()) for _ in PUFF]
def puffs(x,y,z,age,k=1):
    for o,(a,b,c) in zip(PUFF,PR):
        o.hide_render=age<=0 or age>2.2; r=(.25+age*(.9+a))*k; o.scale=(r*1.5,r,r*.8); o.location=(x-age*(2+7*a),y+(b-.5)*3*age,z+.25+c*age*1.1)
LX,LY=4,-42.5
def mk_lift():
    global PLAT; PLAT=bpy.data.objects.new('PLAT',None); col.objects.link(PLAT); PLAT.location=(LX,LY,0)
    box((0,0,-.45),(20,15,.9),'deck',PLAT,bevel=.05); box((0,-7.55,-.45),(20.1,.12,.95),'yellow',PLAT)
    for i in range(10): box((-9+i*2,-7.63,-.45),(.9,.06,.96),'blk',PLAT)
    for s in(-1,1): box((s*9.7,0,.02),(.3,15,.03),'yellow',PLAT)
    for i in range(11): bulb((-10+i*2,-7.7,.05),'La',.11).parent=PLAT
    for s in(-1,1): box((LX+s*10.6,-35.2,-7),(1,1.6,15),'dsteel',bevel=.08)
    # lit hangar opening in the ship's side
    box((LX,-34.35,-5.4),(19.6,.5,7.8),'blk'); box((LX,-34.62,-5.1),(18.6,.06,7),'wall')
    for z in(-2.2,): box((LX,-34.75,z),(17,.1,.22),'tube_l')
    for i in range(6): box((LX-7.5+i*3,-34.7,-5.4),(.2,.12,6.4),'trim')
LIFT=grp(mk_lift)
HO=Vector((3000,0,0))
def mk_hangar():
    H=HO; box(H+Vector((0,0,-.1)),(90,30,.2),'floor'); box(H+Vector((0,0,9.2)),(90,30,.3),'panel')
    for s in(-1,1):
        box(H+Vector((0,s*15,4.5)),(90,.4,9.4),'wall')
        for i in range(15): box(H+Vector((-42+i*6,s*14.6,4.5)),(.5,.7,9.2),'trim')
        for z,k in((2.2,'yellow'),(6.6,'steel'),(7.2,'red')): cyl(H+Vector((-44,s*14.2,z)),H+Vector((44,s*14.2,z)),.13,k,n=12)
        box(H+Vector((0,s*8.2,.01)),(90,.18,.02),'yellow')
    box(H+Vector((45,0,4.5)),(.4,30,9.4),'wall'); box(H+Vector((44.7,0,3.6)),(.2,17,7),'panel')
    for i in range(15): box(H+Vector((-42+i*6,0,8.75)),(.35,29,.6),'trim')
    for i in range(10):
        for y in(-7,7): box(H+Vector((-40+i*9,y,8.5)),(5,.35,.12),'tube_l')
    for i in range(4): spot(H+Vector((-30+i*20,0,8.3)),H+Vector((-30+i*20,0,0)),1500,170,(.93,.97,1),9)
    for i in range(5): box(H+Vector((-24+i*13,-12.6,.75)),(2.4,1.1,1.5),('red','btn','yellow')[i%3],bevel=.05)
    # fuel bowser with hose to the first jet
    box(H+Vector((-13,1.0,1.1)),(4,1.7,1.5),'yellow',bevel=.12); box(H+Vector((-13,1.0,.5)),(4.2,1.8,.3),'blk')
    for x in(-14.3,-11.7):
        for y in(.1,1.9): cyl(H+Vector((x,y-.12,.38)),H+Vector((x,y+.12,.38)),.38,'tyre',n=24)
    path([H+Vector(p) for p in smooth_rings([(-11,1.0,1.6,1,1),(-9.4,1.6,.3,1,1),(-7.6,3.2,.1,1,1),(-6.4,4.6,.7,1,1),(-6.2,5.4,1.7,1,1)],8) and [(q[0],q[1],q[2]) for q in smooth_rings([(-11,1.0,1.6,1,1),(-9.4,1.6,.3,1,1),(-7.6,3.2,.1,1,1),(-6.4,4.6,.7,1,1),(-6.2,5.4,1.7,1,1)],8)]],.09,'blk')
    def hj(x,y,rot):
        g=bpy.data.objects.new('hj',None); col.objects.link(g); g.location=H+Vector((x,y,0)); g.rotation_euler=(0,0,rot)
        def cp(o,par):
            if o.name.startswith('flame'): return
            c=o.copy(); col.objects.link(c); c.parent=par
            if o.name.startswith('fold'): c.rotation_euler=(math.radians(112)*(1 if o.location.y>0 else -1),0,0)
            for k in o.children: cp(k,c)
        for k in jet.children: cp(k,g)
    for x,y,r in((-6,8,2.75),(-6,-7.5,-2.75),(13,8,2.75),(13,-7.5,-2.75),(32,8,2.75),(32,-7.5,-2.75)): hj(x,y,r)
    for p,r,vv in((( -8.6,4.4,0),1.2,'vestr'),((-15,-3.6,0),-.9,'vestg'),((-10.5,-3.4,0),-1.6,'vest'),((5,3,0),2.2,'vestg'),((3.0,-3.3,0),-2.7,'vest'),((-13,3,0),.2,'vestr')): person(H+Vector(p),r,vv)
HANG=grp(mk_hangar)
CO=Vector((0,3000,0))
def mk_cars():
    global CARS; CARS=[]
    box(CO+Vector((0,0,-.1)),(900,60,.2),'asph')
    global DASH; DASH=bpy.data.objects.new('DASH',None); col.objects.link(DASH); DASH.location=CO
    for i in range(80):
        for k in range(8): box((-400+i*10,(k-4)*3.6,.012),(4,.16,.02),'white',DASH)
        if i%3==0:
            for s in(-1,1): cyl((-400+i*10,s*19,0),(-400+i*10,s*19,9),.12,'blk',DASH,n=8); box((-400+i*10,s*17.8,9),(.5,2.6,.15),'Lw',DASH)
    c0=bpy.data.objects.new('car',None); col.objects.link(c0)
    def mkcar(par,paint):
        loft(smooth_rings([(-2.1,0,.72,.72,.24),(-1.9,0,.7,.84,.36),(-.8,0,.68,.88,.38),(.8,0,.68,.88,.37),(1.8,0,.62,.84,.3),(2.12,0,.58,.68,.18)],4),paint,par,n=28,e=4)
        loft(smooth_rings([(-1.75,0,1.0,.66,.06),(-1.1,0,1.18,.68,.3),(0,0,1.2,.68,.33),(.55,0,1.15,.67,.26),(1.15,0,.96,.62,.05)],4),'glass',par,n=24,e=3.4); box((-.35,0,1.5),(1.3,1.16,.07),paint,par,bevel=.03)
        for x in(-1.28,1.32):
            for s in(-1,1): cyl((x,s*.68,.33),(x,s*.9,.33),.33,'tyre',par,n=20); cyl((x,s*.7,.33),(x,s*.91,.33),.2,'strut',par,n=12)
        for s in(-1,1): box((-2.1,s*.56,.86),(.08,.4,.13),'brk',par,bevel=.02); box((2.05,s*.54,.68),(.1,.34,.12),'headl',par,bevel=.02)
    M.update({f'p{i}':mat(f'p{i}',c,.22,.4) for i,c in enumerate(((.5,.03,.03),(.75,.76,.78),(.03,.09,.35),(.05,.05,.06),(.7,.35,.03)))})
    protos=[]
    for i in range(5): p=bpy.data.objects.new('proto',None); col.objects.link(p); mkcar(p,f'p{i}'); protos.append(p)
    for r in range(10):
        for k in range(7):
            g=bpy.data.objects.new('c',None); col.objects.link(g); j=random.uniform(-.6,.6)
            for o in protos[(r*3+k*2+r//2)%5].children: c=o.copy(); col.objects.link(c); c.parent=g
            CARS.append((g,-r*8.2+j,(k-3)*3.6))
    for p in protos:
        for o in list(p.children): bpy.data.objects.remove(o)
        bpy.data.objects.remove(p)
    bpy.data.objects.remove(c0)
    for i in range(3): spot(CO+Vector((-70+i*45,0,30)),CO+Vector((-70+i*45,0,0)),9000,150,(1,.8,.55),8)
CARG=grp(mk_cars) if night else []
def mk_land():
    v=[]; n=60
    for i in range(n+1): x=-2600+i*5200/n; v+=[(x,430+40*sin(i*.7)+25*sin(i*1.9),-8),(x,4200,-8)]
    mesh('land',v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(n)],'land'); box((0,850,-6),(3000,60,.5),'asph')
    for s in(-1,1): box((0,850+s*33,-5),(3000,5,.5),'Lw')
    for i in range(38): box((-1440+i*78,850,-5),(38,5,.5),'white')
    box((0,1010,-6),(1500,26,.5),'asph')
    for i in range(6): box((-250+i*100,1130,0),(70,80,14),'isl'); box((-250+i*100,1087,2),(60,4,8),'win')
    for i in range(500):
        a,b=random.uniform(-2300,2300),random.uniform(1250,2600); box((a,b,0),(9,9,6),'Lw' if i%4 else 'La')
LAND=grp(mk_land) if night else []
def mk_guides():
    a=math.radians(7); d=Vector((cos(a),sin(a),0)); n_=Vector((-sin(a),cos(a),0)); o=Vector((-92,-9,.3))
    global GL; GL=[path([o+n_*s*9,o+n_*s*9+d*205],.42,'guide') for s in(-1,1)]
    for i in range(9): c=o+d*(25+i*20); path([c+n_*4-d*4,c,c-n_*4-d*4],.5,'guide')
GUIDE=grp(mk_guides) if night else []
def mk_ramp():
    path([(x,0,ZR(x)+.35) for x in range(96,169,3)],.16,'amber')
RAMPG=grp(mk_ramp)
FLY=grp(lambda:path([(168+i*4,0,ZR(168)+.35+.22*i*4-.0010*(i*4)**2) for i in range(34)],.16,'guide'))
WIND=[cyl((0,0,0),(1,0,0),.022,'wind',n=6) for _ in range(46)]; WR=[(random.random(),random.uniform(-38,20),random.uniform(1.2,15),random.uniform(6,16)) for _ in WIND]
E=bpy.data.objects.new('eye',None); col.objects.link(E); cockpit(E); COCK=[E]+list(E.children_recursive)
JL=light('AREA',0,size=5); JL.rotation_mode='QUATERNION'
def jlight(off,e,c=(.75,.86,1)): JL.data.energy=e; JL.data.color=c; JL.location=jet.location+Vector(off); JL.rotation_quaternion=Vector(off).to_track_quat('Z','Y')
for m in bpy.data.materials: m.cycles.emission_sampling='NONE'
for m_ in('tube_l',): M[m_].cycles.emission_sampling='AUTO'

def down(x,y,h,fov,roll=0):
    cam.location=(x,y,h); cd.angle_y=math.radians(fov); cam.rotation_quaternion=Matrix(((0,1,0),(-1,0,0),(0,0,1))).to_quaternion()@Matrix.Rotation(math.radians(roll),3,'Z').to_quaternion()
def eye(x,y,z,roll=0,pitch=4,fov=64,dz=-.13):
    hide(COCK,False); hide(JET,True); E.location=(x,y,z); E.rotation_euler=(math.radians(roll),math.radians(pitch),0); bpy.context.view_layer.update(); mw=E.matrix_world
    cam.location=mw.translation; cd.angle_y=math.radians(fov); cam.rotation_quaternion=mw.to_quaternion()@Vector((-1,0,-dz)).to_track_quat('Z','Y')
    if roll: cam.rotation_quaternion=(mw.to_3x3()@Matrix(((0,-dz,-1),(-1,0,0),(0,1,-dz))).normalized()).to_quaternion()
def shot(n): 
    def d(fn): SHOTS.append((n,fn)); return fn
    return d
SHOTS=[]
X_=lambda h:h-HOOKX
# ===== P0: you are the pilot
@shot(0)
def s(t,u): eye(-620+30*t,0,62-3*t+.4*sin(t*1.3),2.5*sin(t*.9),4+.5*sin(t*1.1),lerp(70,62,u))
@shot(4.55)
def s(t,u): x=-330; set_jet(x,60+.5*sin(t),3,0,.12,t*24); jlight((8,14,9),2600); _look((x+lerp(28,19,u),lerp(25,30,u),lerp(68,64,u)),(x+.5,0,60.5),46)
@shot(7.95)
def s(t,u): eye(lerp(-680,-430,sm(t,0,3.2)),0,lerp(80,50,sm(t,0,3.2)),3*sin(t),4,lerp(64,46,sm(t,2.4,4.4)))
# ===== P1: a moving ship
@shot(12.4)
def s(t,u): set_jet(lerp(-190,-105,u),lerp(27,16,u),7,1,.3,t*24); jlight((-10,14,14),2200); _look(lv((-178,62,16),(-196,52,28),sm(u)),(-42,-11,4),lerp(50,54,u)); sc.view_settings.exposure=1.25
@shot(16.5)
def s(t,u): SHIP.rotation_euler=(math.radians(1.1*sin(t*2)),math.radians(2.4*sin(t*2.4-.6)),0); SHIP.location.z=1.5*sin(t*2.4); set_jet(-400); JL.data.energy=26000; JL.data.color=(.7,.85,1); JL.location=(215,75,25); JL.rotation_quaternion=(JL.location-Vector((145,5,-6))).to_track_quat('Z','Y'); _look((238,66,-9),(128,-4,-1),44); sc.view_settings.exposure=1.35
@shot(18.8)
def s(t,u): set_jet(-900); hide(LAND,False); k=sm(t,2.75,3.75); down(lerp(0,30,k),lerp(470,-6,k),math.exp(lerp(math.log(4300),math.log(400),k)),42); sun.data.energy=1.6; sc.view_settings.exposure=lerp(1.9,1.35,k); far_col((.006,.02,.034)); hide([SEA]+list(SEA.children),k<.55); jet.location.x=-3000
@shot(25.0)
def s(t,u): eye(-330+36*t,1.5*sin(t*2),33-3*t,4*sin(t*2.2),4,60)
# ===== P2: the landing light
def lens(t,b,cam0,tgt,fov): BALL.location.z=b; _look(cam0,tgt,fov); dof((Vector(cam0)-Vector((-28,16.3,1.5))).length,2.0)
@shot(26.9)
def s(t,u): set_jet(-900); lens(t,1.3,lv((-60,22,7),(-41.5,17.6,2.9),sm(u)),lv((0,2,3),(-28,16.0,1.9),sm(u)),46); cd.dof.use_dof=False
@shot(30.85)
def s(t,u):
    b=1.3+.05*sin(t*5)+2.0*sm(t,4.0,4.8)*(1-sm(t,6.7,7.4))-.95*sm(t,6.7,7.4); set_jet(-900); lens(t,b,(-38.5+.05*t,17.2,2.4),(-28,16.3,1.75),40)
# ===== P3: three, two, one
@shot(40.5)
def s(t,u): x=lerp(-150,-46,u); z=max(.0,(-x-40)*.075); set_jet(x,z,6,1,.1,t*24); jlight((-12,10,12),900); _look((x-24,3.4,z+6.4),(x+14,0,z+.4),52,shake=.05,f=t*24)
@shot(42.35)
def s(t,u): x=-26+38*min(t,1.4)*(1-.12*t)-8*sm(t,.3,1.4); z=max(0,.55-3.2*t); set_jet(x,z,lerp(6,2,sm(t,.1,.8)),1,.1,t*24); jlight((4,12,8),900); puffs(-17,1.8,0,t-.17); _look((x+10,17,1.6),(x+.3,0,1.9),50,shake=.06*(t<.7),f=t*24)
def rear(t,flame,hx,fov=52,p=2.5,cam_=(-6.4,5.2,1.6),miss=0):
    set_jet(X_(hx),0,p,1,flame,t*24)
    if miss: JP['hook'].rotation_euler=(0,math.radians(-20.5+miss),0)
    _look((hx+cam_[0],cam_[1],cam_[2]),(hx+1.2,0,1.2),fov)
@shot(43.62)
def s(t,u): x=-60+9*t; set_jet(x,0,1.5,1,.08,t*24); jlight((5,14,7),1000); _look((x+lerp(20,16,u),lerp(12,10,u),2.2),(x+1,0,2.2),48)
@shot(46.9)
def s(t,u): f=sm(t,1.1,1.9); rear(t,f,-34+6*t,lerp(50,56,f),2.5,(-lerp(7.5,9.5,f),4.6,1.9)); jlight((-13,4,5),500*(1+3*f),(1,.6,.3)); cam.location+=Vector((0,sin(t*61),sin(t*47)))*.02*f
# ===== P4: why full power
@shot(50.05)
def s(t,u): x=-70+16*t; set_jet(x,0,1.5,1,1,t*24); jlight((2,16,8),1200); _look((x-lerp(20,14,u),lerp(15,17,u),lerp(3,4.5,u)),(x,0,2.4),52)
@shot(52.62)
def s(t,u): x=-60+14*t; set_jet(x,0,1,1,.2,t*24); jlight((3,9,4),420); _look((x+1.2,6.6,.75),(x-1.6,1.8,.75),38); [w_ for w_ in()]; puffs(x-1.9,1.9,-.1,.25+.12*sin(t*9),.7)
@shot(55.85)
def s(t,u): rear(t,0,-32+3*t,46,2.5,lv((-4.5,4.6,1.5),(-3.2,3.6,.9),u)); set_spark((-32+3*t,0,.05),t>.6,t); cd.angle_y=math.radians(42)
@shot(58.15)
def s(t,u): hx=lerp(-15,-3.2,u); set_jet(X_(hx),0,2.5,1,0,t*24); jlight((-6,10,8),700); _look((hx-lerp(6,5,u),lerp(5.4,4.4,u),lerp(3.6,2.6,u)),(hx+lerp(5,3,u),-.2,.3),56); set_spark((hx,0,.05),True,t)
@shot(61.2)
def s(t,u): hx=lerp(-4.5,6,u); rear(t,.7,hx,54,2.5,(-5.8,5.2,1.6),5.5*math.exp(-((hx-.3)/1.5)**2)); set_spark((hx,0,.05),abs(hx)>1.0,t)
@shot(62.95)
def s(t,u): x=lerp(30,235,u**1.25); z=max(0,(x-85)/110)**1.5*26; set_jet(x,z,lerp(3,15,sm(x,70,125)),1-sm(u,.4,.7),1,t*24); jlight((-6,20,-4 if z>8 else 5),2200); _look((lerp(5,60,u),32,lerp(5,8,u)),(x-3,0,z+2),lerp(42,27,u))
@shot(66.05)
def s(t,u): hide(GUIDE,sm(t,.3,.4)<.5); set_jet(-900); down(38,-8,lerp(345,330,u),46); sun.data.energy=1.5; sc.view_settings.exposure=1.5; a=math.radians(7); d=max(0,t-1.4)*62; set_jet(-85+d*cos(a),max(0,d-190)*.2,0,1,1,t*24); jet.location.y=-8+d*sin(a); jet.rotation_euler.z=a
# ===== P5: caught, and how much energy that is
@shot(71.05)
def s(t,u): 
    hx=lerp(-6,0,t/.95) if t<.95 else (t-.95)*4.2; rear(t,0,hx,50,2.4*(1-sm(t,.95,2.4)),(-6.0,5.3,1.7)); machinery(hx+.05 if hx>0 else 0,0,0,False,True); set_spark((hx,0,.05),True,t); cam.location+=Vector((0,sin(t*70),sin(t*53)))*.05*math.exp(-max(0,t-.95)*3)*(t>.95)
@shot(72.75)
def s(t,u): h=4+7*t; set_jet(X_(h),0,0,1,0,t*24); machinery(h,0,0,False,True); jlight((4,14,9),1400); _look((-9.5,lerp(11,9.5,u),lerp(4.2,3.4,u)),(h*.55,0,.9),44); set_spark((h,0,.05),t<1.6,t)
@shot(75.6)
def s(t,u):
    tb=3.05; v=27.8; d=v*min(t,tb) if t<tb else v*tb+v*(t-tb)-.5*17*min(t-tb,1.635)**2-(0 if t-tb<1.635 else v*(t-tb-1.635)); 
    hide(CARG,False); hide(SHIPALL,True); hide([SEA]+list(SEA.children),True); set_jet(-900); br=sm(t,tb,tb+.12)
    M['brk'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=lerp(1.4,26,br)
    for g,x,y in CARS: g.location=CO+Vector((x+30,y,0)); g.rotation_euler=(0,math.radians(1.7*br*(t<tb+1.6)),0)
    DASH.location.x=-(d%30); k=sm(u,0,.75); _look(CO+lv((-52,5,4.5),(-88,0,34),k),CO+lv((10,0,1),(-8,0,0),k),46); sc.view_settings.exposure=.5
# ===== P6: where the energy goes
@shot(80.3)
def s(t,u): h=20+13*t; set_jet(X_(h),0,0,1,.3,t*24); machinery(h,0,0,False,True); jlight((6,16,9),1500); x=X_(h); _look((x+lerp(24,20,u),25,lerp(9,7,u)),(x-2,0,1.2),46)
def eng(h,k,ph): hide(ENG,False); set_jet(X_(h),0,0,1,.15,ph*24); machinery(h,k,ph*.9,True,False); key.data.energy=4600; key.data.color=(.55,.8,1); JL.data.energy=1600; JL.data.color=(1,.62,.36); JL.location=(-6,42,6); JL.rotation_quaternion=(JL.location-Vector((6,21.5,-8))).to_track_quat('Z','Y')
@shot(82.8)
def s(t,u): h=5+3*t; eng(h,.02+.03*t,t); k=sm(t,.2,2.1); _look(lv((-20,37,21),(-13,50,8),k),lv((9,3,.5),(9.6,17,-4.8),k),lerp(44,53,k))
@shot(85.4)
def s(t,u): h=13+3*t; eng(h,.1+.12*t,t+3); k=sm(u); _look(lv((-13,50,8),(3,45,-3),k),lv((9.6,17,-4.8),(12,21.5,-7.2),k),lerp(53,47,k))
@shot(88.2)
def s(t,u): h=21+2*t; eng(h,.4+.07*t,t*1.5+6); k=sm(u,0,.6); _look(lv((4.5,42,-5),(6,35.5,-8.5),k),lv((11,21.5,-8),(9.7,21.5,-10),k),lerp(46,40,k))
@shot(91.95)
def s(t,u): h=30+2*t; eng(h,.66+.09*t,t*1.5+12); _look(lv((1,46,-1),(-4,52,2),sm(u)),lv((10,21.5,-8),(9,18,-6),sm(u)),lerp(46,50,u))
@shot(95.8)
def s(t,u): tb=min(t/1.6,1); h=70+30*(1-(1-tb)**2); set_jet(X_(h),0,-1.2*(1-tb),1,0,t*24); machinery(h,0,0,False,True); jlight((12,14,9),1500); hide(CREW,False); x=X_(100); _look((x+lerp(24,17,u),lerp(24,18,u),lerp(6,4,u)),(x-2,0,1.6),44)
# ===== P7: clear the deck, fold, lift, hangar
@shot(98.05)
def s(t,u): x=100; set_jet(x,0,0,1-sm(t,.2,1.3),0,t*24); jlight((16,12,8),3400); hide(CREW,False); _look((x+lerp(24,21,u),lerp(9,6,u),2.6),(x-3,-.5,2.6),46)
@shot(100.0)
def s(t,u): x=lerp(-270,-165,u); z=(-x-40)*.078; set_jet(x,z,6,1,.2,t*24); jlight((24,-10,9),7000); _look((x+30,-6.5,z+1.4),(x,0,z+2.2),36)
@shot(102.15)
def s(t,u): a=-sm(u)*1.0; set_jet(96+11*t*cos(a*.5),0,0,0,0,t*24); jet.location.y=-9*u*u; jet.rotation_euler.z=a; hide(CREW,False); jlight((10,12,9),1500); _look((130,24,10),(104,-4,1.5),44)
@shot(104.35)
def s(t,u): x=20; set_jet(x,0,0,0,0,0); jet.location.y=-8; fold(112*sm(t,.75,2.35)); jlight((14,6,10),1900); _look((x+lerp(17,15,u),-8+lerp(7,4,u),lerp(4.8,5.4,u)),(x-1,-8,2.9),44)
@shot(106.85)
def s(t,u): k=sm(t,.7,3.6); hide(LIFT,False); PLAT.location.z=-8.2*k; set_jet(LX+.5,-8.2*k,0,0,0,0); jet.location.y=LY; fold(112); jlight((8,-26,14),9000); _look((LX+lerp(26,20,u),lerp(-82,-76,u),lerp(9,3,u)),(LX,-40,lerp(1.5,-3.6,k)),36); sc.view_settings.exposure=1.0
@shot(110.45)
def s(t,u):
    hide(SHIPALL,True); hide([SEA]+list(SEA.children),True); set_jet(-900); hide(HANG,False); H=HO; sc.view_settings.exposure=-.15
    if t<3.0: k=t/3; _look(H+lv((-40,-1.5,5.6),(-29,-.5,3.4),sm(k)),H+Vector((8,0,2.6)),54)
    elif t<4.2: k=(t-3)/1.2; _look(H+lv((3.6,2.9,2.3),(3.0,2.5,2.1),k),H+Vector((2.0,-3.8,1.75)),50); p_=H+Vector((1.75,-3.95,1.75)); set_spark((p_.x,-p_.y,p_.z),True,t)   # sparks live in the mirrored ship frame
    else: k=(t-4.2)/2.1; _look(H+lv((-5.4,-1.2,2.5),(-6.4,-1.0,2.3),k),H+Vector((-10.6,5.2,1.3)),54)
# ===== P8: morning, the ski jump
def dawnx(t): set_jet(-900)
@shot(116.75)
def s(t,u): set_jet(-60,0,0,0,.0,0); _look(lv((285,110,34),(262,96,28),u),(70,-8,0),44)
@shot(120.2)
def s(t,u): dawnx(t); hide(RAMPG,t<2.2); k=sm(u); _look(lv((250,64,-4),(214,70,5),k),lv((140,-8,-3),(140,-4,-1.5),k),lerp(40,42,u))
@shot(124.9)
def s(t,u): x=lerp(100,169,u**1.3); hide(RAMPG,False); place_ramp(x,.6,t); _look((156,80,17),(143,0,3),lerp(48,44,u))
@shot(127.45)
def s(t,u): x=lerp(166,262,u**1.05); hide(RAMPG,False); hide(FLY,False); place_ramp(x,1,t); _look((lerp(196,250,u),lerp(84,92,u),12),(lerp(170,x-7,sm(u,0,.3)),0,lerp(9,jet.location.z-1,sm(u,0,.4))),44)
@shot(131.0)
def s(t,u): set_jet(-60); wind(t); _look(lv((262,58,-3),(238,72,12),sm(u)),lv((130,-6,-4),(118,-8,0),sm(u)),46)
@shot(134.05)
def s(t,u): x=lerp(118,140,u); place_ramp(x,.5,t); wind(t); hide([o for o in WIND if o.location.y>-3],True); _look((x+23,9.5,ZR(x+23)+2.6),(x-1,0,ZR(x)+2.4),46)
# ===== P9: go
@shot(137.0)
def s(t,u): f=sm(t,1.0,1.6); set_jet(-40,0,0,0,f,t*24); _look((-40-lerp(15,13,u),lerp(3.6,3.0,u),lerp(1.9,1.5,u)),(-34,0,2.3),44); cam.location+=Vector((0,sin(t*61),sin(t*47)))*.025*f
@shot(139.25)
def s(t,u): x=lerp(10,92,u**1.4); set_jet(x,0,0,0,1,t*24); _look((x+lerp(17,21,u),7.5,1.4),(x-2,0,2.3),44,shake=.05,f=t*24)
@shot(140.55)
def s(t,u): x=lerp(100,170,u); place_ramp(x,1,t); _look((x-lerp(24,30,u),6.5,ZR(x)+5),(x+9,0,ZR(x)+lerp(2,5,u)),52,shake=.05,f=t*24)
@shot(142.0)
def s(t,u): x=171+62*t; place_ramp(x,1,t); p=jet.location; _look((228,58,14),(lerp(170,p.x-4,sm(t,0,.5)),0,p.z+1),lerp(42,30,u))
# ===== P10: outro
@shot(143.6)
def s(t,u): eye(150+50*t,0,60+5*t,-5*sin(t*.8),-5,66,-.05); hide(SHIPALL,True)
@shot(146.6)
def s(t,u): x=250+13*t; set_jet(x,48+2.2*t,8,0,.5,t*24); jet.rotation_euler.x=math.radians(-16*sm(u)); _look((x+lerp(28,44,u),lerp(12,17,u),48+2.2*t+lerp(4,15,u)),(x-4,-2,48+2.2*t-lerp(1,7,u)),52)
def place_ramp(x,fl,t):
    if x<=168: z=ZR(x); p=math.degrees(math.atan(2*6.2*max(0,x-112)/53**2))
    else: s_=x-168; z=ZR(168)+.247*s_-.00105*s_*s_ if s_<95 else ZR(168)+.247*95-.00105*9025+(s_-95)*.12; p=lerp(14,11,sm(s_,0,90))
    set_jet(x,z,p,0,fl,t*24)
def wind(t):
    for o,(a,y,z,L_) in zip(WIND,WR): o.hide_render=False; o.location=(260-((a*330+t*75)%330),y,z+(6 if 230>o.location.x>112 else 0)); o.scale=(L_,1,1)
FARB=M['farsea'].node_tree.nodes['Principled BSDF']; FAR0=tuple(FARB.inputs['Base Color'].default_value)[:3]
def far_col(c): FARB.inputs['Base Color'].default_value=(*c,1)
SHOTS.sort(key=lambda q:q[0]); STARTS=[q[0] for q in SHOTS]
def pose_t(t):
    i=max(k for k,s0 in enumerate(STARTS) if t>=s0-1e-6); t0=STARTS[i]; t1=STARTS[i+1] if i+1<len(STARTS) else DUR
    # defaults
    hide(SHIPALL,False); hide([o for p in bow_ for o in[p]+list(p.children_recursive)],True); hide(ENG,True); hide(JET,False); hide([SEA]+list(SEA.children),False)
    for g in(COCK,CREW,LIFT,HANG,CARG,LAND,GUIDE,RAMPG,FLY,WIND,PUFF): hide(g,True)
    far_col(FAR0); SHIP.rotation_euler=(0,0,0); SHIP.location=(0,0,0); set_jet(-900); fold(0); jet.location.y=0; BALL.location.z=1.3
    key.data.energy=0; JL.data.energy=0; cd.dof.use_dof=False; sc.view_settings.exposure=.95 if night else .65; finish_pose(); sc.view_settings.exposure=.95 if night else .65
    set_spark((0,0,0),False,0); W1.hide_render=WM.hide_render=False; machinery(0,0,0,False,True)
    for b in beads+drops: b.hide_render=True
    SEA.location.x=-((t*9)%TILE); seaV.inputs[1].default_value=(t*9,0,0); seaN.inputs['W'].default_value=t*.5; radar.rotation_euler=(0,0,t*1.5)
    SHOTS[i][1](t-t0,(t-t0)/(t1-t0)); return i
if __name__=='__main__':
    sc.render.resolution_x=576; sc.render.resolution_y=1024; sc.render.resolution_percentage=SC_; cy.samples=SP_; cy.max_bounces=3; cy.glossy_bounces=2; cy.diffuse_bounces=1
    cy.denoising_quality='FAST'; cy.denoising_prefilter='FAST'; sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.color_mode='RGB'; sc.render.image_settings.quality=96
    sc.render.threads_mode='FIXED'; sc.render.threads=int(os.environ.get('TH','1')); os.makedirs(OUTD,exist_ok=True)
    for f in FR:
        fn=f'{OUTD}/{f:05d}.jpg'
        if os.path.exists(fn) and os.path.getsize(fn)>1000: continue
        t0=time.time(); i=pose_t(f/FPS_); sc.render.filepath=fn; bpy.ops.render.render(write_still=True); print('FRAME',f,'shot',i,round(time.time()-t0,2),flush=True)
