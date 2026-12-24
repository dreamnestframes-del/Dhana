# close-up pump rig, bus, 48 pots and the second half of the story. exec'd inside scene.py (shares its globals)
import beats as B
RY=600
def newcol(n): c=bpy.data.collections.new(n); sc.collection.children.link(c); return c
ENV,RIG,POTS,BUS,XTR=[newcol(n) for n in('env','rig','pots','bus','xtr')]
def root(n): o=bpy.data.objects.new(n,None); col.objects.link(o); o.location=(0,RY,0); return o
def rl(x,y,z): return Vector((x,RY+y,z))
def hide(on,*os):
    for o in os: o.hide_render=on
# ---- surroundings: gravel bank, rocks, plants, blurred valley behind
use(ENV); E0=root('E0')
n=46; v=[]
for j in range(n):
    for i in range(n):
        x=-9+18*i/(n-1); y=-5+13*j/(n-1); v.append((x,y,.12*noise.noise(Vector((x*.7,y*.7,2)))+.05*noise.noise(Vector((x*2.3,y*2.3,5)))+max(0,y-1.2)*.1))
M['bank']=mat('bank',(.2,.16,.08),.95,noise=(1.3,.5),bump=(7,.7)); mesh(v,[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(n-1) for i in range(n-1)],'bank',E0,True)
rs=random.Random(11)
for i in range(90):
    x=rs.uniform(-6,6); y=rs.choice((rs.uniform(-3.4,-1.1),rs.uniform(1,5.5)))
    q=inst(RK[i%6],(x,y,max(0,y-1.2)*.1),(rs.random(),rs.random(),rs.random()*6),rs.choice((.12,.18,.3,.5,.8))*(1 if y>0 else .5)); q.parent=E0
for i in range(170):
    x=rs.uniform(-5,5); y=rs.uniform(1.0,5.5) if i%5 else rs.uniform(-3.2,-1.6); q=inst((TF+FL)[i%5],(x,y,max(0,y-1.2)*.1),(0,0,rs.random()*6),rs.uniform(1,2)*(1 if y>0 else .6)); q.parent=E0
for i in range(26): q=inst(BU,(-6+12*i/25,rs.uniform(4,6.5),.2),(0,0,rs.random()*6),rs.uniform(1.6,3)); q.parent=E0
if 'bd' in M:
    M['bd2']=img_mat('bd2','build/backdrop.png',1.0); me=bpy.data.meshes.new('b2'); me.from_pydata([(-11,8.5,-3.5),(11,8.5,-3.5),(11,8.5,13),(-11,8.5,13)],[],[(0,1,2,3)]); u_=me.uv_layers.new()
    for l,c_ in zip(u_.data,((0,0),(1,0),(1,1),(0,1))): l.uv=c_
    BD2=link(me,'bd2',E0); BD2.visible_shadow=False
# ---- pump
use(RIG); G=root('G'); PZ=1.0; HX,VX=-.56,.58                    # hole / flap column, waste valve column
M['pf']=mat('pf',(.02,.42,.5),.12,0,.42); PF=M['pf'].node_tree.nodes['Principled BSDF']; M['air']=mat('air',(.8,.93,.97),.9)
def pcol(p):
    p=sm(p,.1,.4)*(.75+.25*p)
    c_=[lerp(a,b,p) for a,b in zip((.02,.42,.5),(1,.12,.005))]; PF.inputs['Base Color'].default_value=(*c_,1); PF.inputs['Emission Color'].default_value=(*c_,1); PF.inputs['Emission Strength'].default_value=lerp(.42,1.5,p)
def half(r,m,par,n=20):
    """unit-high half cylinder of water, flat side to the camera: a cutaway"""
    v=[];f=[]
    for z in(0,1):
        for i in range(n+1): a=pi*i/n; v.append((r*cos(a),r*sin(a)*.95+.02,z))
    w=n+1; f=[(i,i+1,w+i+1,w+i) for i in range(n)]+[(0,w,2*w-1,n)]+[tuple(range(w))[::-1],tuple(range(w,2*w))]; return mesh(v,f,m,par)
MAIN=cyl((-9,0,PZ),(VX+.35,0,PZ),.3,'tube',G); MF=cyl((-9,0,PZ),(VX+.35,0,PZ),.262,'pf',G)
for x in(-4.5,-2.9,-1.35,.0): cyl((x-.05,0,PZ),(x+.05,0,PZ),.34,'rubber',G)
for x in(-3.4,-1.0,.25): box((x,0,.33),(.34,.62,.7),'stone',G,.03)
CAP=[cyl((VX+.33,0,PZ),(VX+.42,0,PZ),.37,'steel',G)]+[ball((VX+.43,.3*cos(a),PZ+.3*sin(a)),.03,'dsteel',G,sub=2) for a in[i*pi/4 for i in range(8)]]
BE=[(ball((0,0,0),.026,'foam',G,(2.6,.5,.75),2),rs.random(),rs.uniform(-.9,.75)) for _ in range(46)]    # foam streaks that show the speed
HOLE=torus((HX,0,PZ+.3),.09,.028,'glow',(0,0,1),G); JET=path([(HX,0,PZ+.2+.1*i) for i in range(30)],.05,'fall',4,G); JB=[(ball((0,0,-9),.05,'foam',G,sub=2),rs.random(),rs.random()*6.28,rs.random()) for _ in range(46)]
# hand valve at the end of the pipe
HV=[cyl((VX+.35,0,PZ),(VX+.72,0,PZ),.36,'brass',G),cyl((VX+.72,0,PZ),(VX+1.0,0,PZ),.27,'brass',G),cyl((VX+.53,0,PZ+.3),(VX+.53,0,PZ+.5),.07,'steel',G)]
LV=bpy.data.objects.new('lv',None); col.objects.link(LV); LV.parent=G; LV.location=(VX+.53,0,PZ+.5); HV+=[box((-.33,0,0),(.8,.12,.05),'red',LV,.02),cyl((-.06,0,-.04),(-.06,0,.06),.1,'red',LV)]
OUT=path(spline([(VX+.95,0,PZ),(VX+1.5,-.05,PZ-.05),(VX+2.1,-.1,PZ-.4),(VX+2.6,-.15,-.1)],8),.24,'fall',6,G)
# standing waste valve with the iron disk
WV=[cyl((VX,0,PZ+.2),(VX,0,PZ+1.15),.36,'tube',G),torus((VX,0,PZ+1.15),.31,.06,'brass',parent=G),torus((VX,0,PZ+.32),.36,.04,'brass',parent=G)]
WF=half(.33,'pf',G); WF.location=(VX,0,PZ+.2); DK=bpy.data.objects.new('dk',None); col.objects.link(DK); DK.parent=G
DKO=[cyl((0,0,-.035),(0,0,.035),.27,'steel',DK),cyl((0,0,0),(0,0,1.02),.03,'steel',DK),torus((0,0,.036),.2,.012,'red',parent=DK)]
WB=[torus((VX,0,PZ+1.0),.3,.03,'brass',parent=G)]
WG=[cyl((0,0,-.055),(0,0,.055),r_,'copper',G) for r_ in(.2,.17,.14)]
SP=[path(spline([(VX+sx_*.12,sy_*.1,PZ+1.1),(VX+sx_*.32,sy_*.3,PZ+1.36),(VX+sx_*.62,sy_*.62,PZ+1.05),(VX+sx_*.8,sy_*.85,.0)],7),.07,'fall',4,G) for sx_,sy_ in((1,.25),(.75,-.65),(.35,.9),(-.45,.95),(1,.7))]
SB=[(ball((0,0,-9),.035,'foam',G,sub=2),rs.random(),rs.uniform(-1.2,1.4),rs.random()) for _ in range(40)]
# riser, flap chamber, delivery pipe
RS=[cyl((HX,0,PZ+.2),(HX,0,PZ+.45),.14,'tube',G),torus((HX,0,PZ+.32),.15,.035,'brass',parent=G)]; RSF=cyl((HX,0,PZ+.2),(HX,0,PZ+.46),.12,'pf',G)
FC=[cyl((HX,0,PZ+.45),(HX,0,PZ+1.0),.3,'tube',G),torus((HX,0,PZ+.45),.27,.05,'brass',parent=G),torus((HX,0,PZ+1.0),.27,.05,'brass',parent=G)]; FF=half(.27,'fluid',G); FF.location=(HX,0,PZ+.45)
FP=bpy.data.objects.new('fp',None); col.objects.link(FP); FP.parent=G; FP.location=(HX-.21,-.06,PZ+.54); FPO=[cyl((.2,0,-.022),(.2,0,.022),.19,'red',FP),cyl((0,-.12,0),(0,.12,0),.03,'steel',FP)]
def dpath(pts): 
    p=[Vector(q) for q in spline(pts,10)]; cu=[0]
    for a,b in zip(p,p[1:]): cu.append(cu[-1]+(b-a).length)
    def f(s):
        s=clamp(s,0,cu[-1])
        for i in range(len(p)-1):
            if s<=cu[i+1]: return p[i].lerp(p[i+1],(s-cu[i])/max(1e-6,cu[i+1]-cu[i]))
        return p[-1]
    return p,f,cu[-1]
D1,d1,L1=dpath([(HX,0,PZ+1.0),(HX,.02,PZ+2.0),(HX-.05,.1,PZ+3.0),(HX+.1,.6,PZ+4.6),(HX+.5,1.5,PZ+7)])
D2,d2,L2=dpath([(HX-.33,0,PZ+1.13),(HX-.5,0,PZ+1.17),(HX-.62,.02,PZ+1.45),(HX-.62,.06,PZ+2.4),(HX-.5,.2,PZ+3.4),(HX+.1,.8,PZ+5),(HX+.6,1.6,PZ+7)])
DP1=[path(D1,.13,'tube',parent=G)]; DP2=[path(D2,.12,'tube',parent=G)]; DF1=path([D1[0]]*50,.1,'fluid',parent=G); DF2=path([D2[0]]*50,.09,'fluid',parent=G)
DB=[(ball((0,0,0),.02,'foam',G,(.7,.5,2.2),2),(i+rs.random()*.6)/22,rs.uniform(-.7,.7)) for i in range(22)]
# air chamber
AC=[lathe([(.36,0),(.38,.05),(.38,.95),(.35,1.15),(.26,1.3),(.12,1.38),(0,1.4)],'tube',G),torus((0,0,0),.36,.055,'brass',parent=G),torus((0,0,.62),.385,.03,'brass',parent=G)]; ACF=half(.35,'fluid',G)
for o in AC+[ACF]: o.location=(HX,0,PZ+1.02)
AR=[(ball((0,0,-9),.02,'air',G,sub=2),rs.uniform(-.27,.27),rs.random(),rs.random()*6.28) for _ in range(26)]
# gauge
GA=bpy.data.objects.new('ga',None); col.objects.link(GA); GA.parent=G; GA.location=(.03,-.36,PZ+.62); GO=[cyl((0,.06,0),(0,-.03,0),.21,'brass',GA),cyl((0,-.031,0),(0,-.036,0),.18,'white',GA),cyl((0,.02,-.2),(0,.3,-.42),.035,'brass',GA)]
GO+=[box((.15*sin(a),-.04,.15*cos(a)),(.012,.006,.035),'black' if a<.6 else 'red',GA) for a in[-2.1+i*.525 for i in range(9)]]
for o,a in zip(GO[3:],[-2.1+i*.525 for i in range(9)]): o.rotation_euler=(0,a,0)
ND=box((0,0,.06),(.018,.006,.17),'red',None); NP=bpy.data.objects.new('np',None); col.objects.link(NP); NP.parent=GA; NP.location=(0,-.046,0); ND.parent=NP
RINGS=[torus((0,0,PZ),.33,.03,'glow',(1,0,0),G) for _ in range(3)]
def flowdist(q,u,dt=1/60):
    """distance the water has moved by time u when its speed is q(time)"""
    return sum(q(i*dt)*dt for i in range(int(u/dt)))*2.6
def pump(kind='hand',q=0,dist=0,p=0,shut=0,flap=0,disk=None,w=0,riser=None,dome=None,air=.5,ddist=0,t=0,hole=0,jet=0,gauge=True,rings=None):
    """kind hand|disk ; q flow 0..1 ; p pressure 0..1 ; shut hand lever 0..1 ; disk 0 low..1 seated ; w number of weights on (float) ; riser None|height of the water ; dome None|0..1 dropped in"""
    pcol(p); hide(kind!='hand',*HV,OUT); hide(kind!='disk',*WV,WF,*DKO,*WB,*CAP,*SP); hide(not gauge,*GO,ND); NP.rotation_euler=(0,-2.0+3.9*clamp(p+.03*sin(t*60)*p),0)
    L=VX+.35+3.2
    for o,a,z in BE: x=(a*L+dist)%L; o.location=(-3.2+x,-.262*math.sqrt(max(.05,1-z*z))-.004,PZ+.262*z); o.scale=(1+2.6*q,.5,.75)
    LV.rotation_euler=(0,0,shut*pi/2*1.0); OUT.data.bevel_depth=.24*max(.001,q) if kind=='hand' else .001; OUT.hide_render=kind!='hand' or q<.03
    hide(hole<=0,HOLE); HOLE.scale=(1+.25*sin(t*9)*(hole<1),)*3; hide(jet<=.02,JET); setpath(JET,[(HX+.02*sin(i+t*20)*i/30,.02*cos(i*1.3+t*17)*i/30,PZ+.2+jet*2.9*i/29) for i in range(30)]) if jet>.02 else None
    for o,a,b,c_ in JB:
        k=(t*1.5+a)%1; o.location=(HX+cos(b)*k*.55*(.3+c_),sin(b)*k*.5,PZ+.25+jet*3.1*(1-(1-min(1,k*1.7))**2)-3.2*max(0,k-.6)**2) if jet>.1 else (0,0,-9)
    if disk is not None:
        z=PZ+lerp(.42,.93,disk); DK.location=(VX,0,z); WF.scale=(1,1,.86)
        for i,o in enumerate(WG): k=clamp(w-i); o.location=(VX,0,z+.9+i*.115+(1-k)*1.6); o.hide_render=k<=0 or kind!='disk'
        sq=q*(1-disk)*(1 if kind=='disk' else 0)
        for i,o in enumerate(SP): o.data.bevel_depth=max(.001,.085*sq*(1+.12*sin(t*13+i))); o.hide_render=sq<.04
        for o,a,b,c_ in SB: k=(t*1.7+a)%1; o.location=(VX+.9*b*k,.6*(c_-.4)*k,PZ+1.2+sq*1.5*k-2.4*k*k) if sq>.25 and k<.97 else (0,0,-9)
    else: hide(True,*WG); [setattr(o,'location',(0,0,-9)) for o,*_ in SB]
    if kind!='disk': hide(True,*WG)
    on=riser is not None; hide(not on,*RS,RSF,*FC,FF,*FPO); d=dome is not None and dome>0
    hide(not on or d,*DP1,DF1); hide(not d,*DP2,DF2,*AC,ACF)
    if flap is None: hide(True,*FPO)
    else: FP.rotation_euler=(0,-1.15*flap,0)
    if on:
        FF.scale=(1,1,.55*clamp((riser+.55)/.55,.02,1)); P_,F_,L_,O_=(D2,d2,L2,DF2) if d else (D1,d1,L1,DF1); h=clamp(riser,.0,L_); O_.hide_render=h<=.02; setpath(O_,[F_(h*i/49) for i in range(50)])
        for o,a,z in DB:
            s=(a*L_+ddist)%L_; o.hide_render=s>h-.05; a0,a1=F_(s),F_(min(L_,s+.05)); r_=.1 if not d else .09; o.location=a0+Vector((r_*z,-r_*math.sqrt(1-z*z)-.003,0)); o.rotation_mode='QUATERNION'; o.rotation_quaternion=(a1-a0).to_track_quat('Z','Y')
    else: hide(True,*[o for o,*_ in DB])
    if d:
        dz=PZ+1.02+(1-dome)*2.4
        for o in AC: o.location=(HX,0,dz)
        ACF.location=(HX,0,dz); ACF.scale=(1,1,lerp(.25,.75,air)*dome+.01); top=lerp(.25,.75,air)
        for o,x,a,b in AR: o.location=(HX+x+.03*sin(t*2+b),-.02,dz+top+.05+(1.25-top)*(.05+.85*a)*(1-abs(x)*.5)); o.hide_render=False
    else: hide(True,*[o for o,*_ in AR])
    for i,o in enumerate(RINGS):
        if rings is None: o.hide_render=True
        else: k=rings-i*.09; o.hide_render=not 0<k<1; o.location=(lerp(VX+.3,-4,clamp(k)),0,PZ)
def cyc(x):
    """state of the pump for phase x (see beats.tau)"""
    q=(x/.5)**1.25 if x<.5 else 1-sm(x,.5,.6); dk=sm(x,.5,.6)*(1-sm(x,.85,.95)); p=sm(x,.585,.62)*(1-.55*sm(x,.63,.76))*(1-sm(x,.76,.8)); fl=sm(x,.6,.65)*(1-sm(x,.75,.8)); return dict(q=q,disk=dk,p=p,flap=fl)
def beats_run(t,**k):
    x=B.tau(t); s=cyc(x); T0=t-.0
    n=math.floor(t); adv=sum(cyc(B.tau(t-i/40))['q'] for i in range(40))*0
    d=RUNQ[min(len(RUNQ)-1,int(t*60))]; dd=RUNF[min(len(RUNF)-1,int(t*60))]; pump('disk',dist=d[0] if 0 else d,ddist=dd*(1 if not k.get('dome') else 0)+(t*.75 if k.get('dome') else 0),t=t,**{**s,**k}); return x,s
RUNQ=[0]; RUNF=[0]
for i in range(int(T['total']*60)+2): z_=cyc(B.tau(i/60)); RUNQ.append(RUNQ[-1]+z_['q']*2.6/60); RUNF.append(RUNF[-1]+z_['flap']*2.2/60)
# ---- 48 full pots
use(POTS); P0=root('P0'); PB=[lathe(spline(KP,3),m,P0,32) for m in('pot1','pot2','steel')]; PW=cyl((0,0,0),(0,0,.01),.055,'fluid',P0); hide(True,*PB,PW); P48=[]
for j in range(8):
    for i in range(6):
        a=inst(PB[(i+j*2)%3],HID); a.parent=P0; a.hide_render=False; b=inst(PW,HID); b.parent=P0; b.hide_render=False; P48.append((a,b,Vector(((i-2.5)*.43+(j%2-.5)*.1,(7-j)*-.42+1.8,.06))))
# ---- bus for the braking comparison
use(BUS); U0=root('U0'); M['road']=mat('road',(.05,.05,.055),.9,bump=(30,.3)); box((0,.3,.1),(40,3.6,.1),'road',U0)
UL=[box((-20+i*1.6,-.9,.16),(.8,.1,.01),'white',U0) for i in range(26)]
U=bpy.data.objects.new('U',None); col.objects.link(U); U.parent=U0
box((0,0,.85),(3.5,1.2,.7),'red',U,.06); box((0,0,.98),(3.54,1.22,.1),'white',U,.01); box((0,0,2.05),(3.5,1.2,.14),'red',U,.05); box((0,.58,1.6),(3.4,.04,.8),'wall2',U)
for x in(-1.7,-.86,0,.86,1.7): box((x,-.56,1.6),(.08,.06,.86),'red',U)
box((1.72,0,1.6),(.03,1.1,.8),'tube',U); ball((1.76,-.4,.8),.09,'lamp',U,(.5,1,1)); box((1.78,0,.6),(.08,1.2,.14),'steel',U,.02)
WH=[]
for x in(-1.1,1.1):
    w_=bpy.data.objects.new('w',None); col.objects.link(w_); w_.parent=U; w_.location=(x,-.55,.48); WH.append(w_); cyl((0,-.1,0),(0,.1,0),.33,'rubber',w_); cyl((0,-.12,0),(0,-.09,0),.17,'steel',w_)
    for i in range(5): ball((.1*cos(i*1.256),-.12,.1*sin(i*1.256)),.022,'dsteel',w_,sub=2)
PS_=[]
for i,(x,m_) in enumerate(((-1.28,'shirt'),(-.43,'sari'),(.43,'green'),(1.28,'cloth'))):
    p_=bpy.data.objects.new('p',None); col.objects.link(p_); p_.parent=U; p_.location=(x-.05,-.2,1.12); PS_.append(p_)
    lathe(spline([(0,0),(.16,0),(.18,.15),(.2,.32),(.13,.42),(.05,.46),(.05,.5)],4),m_,p_,28,.75,1.1); ball((0,0,.6),.125,'skin',p_,(1,.9,1.15)); ball((-.03,0,.64),.13,'hair',p_,(1,.95,1.0))
    ball((.115,-.05,.62),.014,'white',p_,sub=2); ball((.127,-.05,.62),.007,'black',p_,sub=2); box((-.2,0,.2),(.08,.5,.75),'motor',U,.03).location=(x-.3,-.1,1.4)
# ---- extra exterior pieces: short pipe with hand valve, 50 litre cubes
use(XTR); tubeS=path(PA[:42],.105,'tube'); fluS=path(PA[:42],.08,'fluid'); vS=PA[41]; dS=(PA[41]-PA[40]).normalized()
XV=[tubeS,fluS,cyl(vS-dS*.05,vS+dS*.22,.15,'brass'),box(vS+dS*.1+Vector((0,0,.24)),(.07,.42,.04),'red'),cyl(vS+dS*.1,vS+dS*.1+Vector((0,0,.24)),.03,'steel')]
JX=PA[30].copy(); XJ=path([JX+Vector((0,0,.1*i)) for i in range(30)],.05,'fall',4); XB=[(ball(HID,.06,'foam',sub=2),rs.random(),rs.random()*6.28,rs.random()) for _ in range(60)]
WR=[torus(HID,.17,.045,'glow') for _ in range(3)]; M['cube']=mat('cube',(.03,.4,.6),.08,0,.35); q0=box(HID,(.3,.3,.3),'cube',None,.03); CB=[inst(q0,HID) for _ in range(50)]; ONE=box(HID,(.5,.5,.5),'cube',None,.05); OG=torus(HID,.48,.03,'glow')
# ---- kitchen tap stream
use(KIT); STR=path([(0,-.51,1.16-.03*i) for i in range(11)],.02,'fall',4,K); STB=[(ball((0,0,-9),.008,'drop',K,sub=2),rs.random(),rs.random()*6.28) for _ in range(16)]
def kitchen(night=0):
    show(kit=True); BILL.location=HID; hide(True,*KU2); DR.location=(0,0,-9); bg.inputs[1].default_value=lerp(.25,.07,night); LW.data.energy=lerp(60,38,night); LW.data.color=lv((.8,.9,1),(.35,.5,1),night); LB.data.energy=0; LF.data.energy=lerp(75,26,night); LF.data.color=lv((1,.86,.7),(.4,.55,1),night)
    BM.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=0
    if 'bd' in M: M['bd'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=lerp(1.5,.3,night)
def stream(a,t,bot=.87,pot=True):
    POT.scale=(.36,)*3 if pot else (.55,)*3; POT.location=(0,-.51,.86); b=1.0 if pot else bot; STR.hide_render=a<.04; STR.data.bevel_depth=.02*max(a,.01); setpath(STR,[(.0015*sin(i+t*30),-.51,lerp(1.16,b,i/10)) for i in range(11)])
    for o,k,r_ in STB: q=(t*2.2+k)%1; o.location=(cos(r_)*q*.09,-.51+sin(r_)*q*.09,b+.03+.07*sin(pi*q)) if a>.1 else (0,0,-9)
def cams(v,t0=0):
    pass
def rlook(p,t,f,d=None): look(rl(*p),rl(*t),f,d)
def only(*cs):
    for c_ in(ENV,RIG,POTS,BUS,XTR): c_.hide_render=c_ not in cs
W0=((.0,-7.2,2.3),(-.02,0,1.45),44)                               # whole pump
def mixcam(a,b,q): return [lv(a[0],b[0],q),lv(a[1],b[1],q),lerp(a[2],b[2],q)]
state1=state
def state(f):
    t=f/FPS; s=next((s for s in T['shots'] if s['start']<=t<s['end']),T['shots'][-1]); i=s['id']; t0=s['start']; u=t-t0; D=s['end']-t0; q=u/D; e=sm(q)
    only(); STR.hide_render=True; [setattr(o,'location',(0,0,-9)) for o,*_ in STB]; POT.scale=(.55,)*3; POT.rotation_euler=(0,0,0); LW.data.color=(.8,.9,1); hide(True,*OG_ALL)
    if i in FIRST: return state1(f)
    global LAB; LAB=None
    for m,sp in FLOW: m.inputs['Location'].default_value=[k*t for k in sp]
    sky('day'); C=lambda k:B.c(i,k); Q=lambda k,x:B.at(i,k,x)
    def rig(*more): show(); sun.hide_render=False; only(ENV,RIG,*more)
    def ext(z=2.0): show(ext=True); only(XTR); dam(1,z); spray(t,-8,-6.2,True); set_fluid(s_at_z(2.0)); pipe_hidden(False); lvl(2,0,1,0)
    if i=='valve':
        rig(); a=sm(t,C(1)-.35,C(1)+.5); d=u*2.6; pump('hand',q=1,dist=d,t=t,hole=clamp((t-C(1))/.3),gauge=False)
        rlook(*mixcam(((2.2,-5.2,2.2),(1.0,0,.75),40),((-.3,-4.6,3.0),(-.45,0,1.0),36),a))
    elif i=='slam':
        x=B.SLAM
        if t<C(1)-.12:
            rig(); qf=lambda w:1-sm(w+t0,x-.12,x); j=sm(t,x,x+.18)*(1-.25*sm(t,x+.5,x+1.2)); sh=.03*math.exp(-9*max(0,t-x))*sin(t*70) if t>x else 0
            pump('hand',q=qf(u),dist=flowdist(qf,u),p=sm(t,x-.03,x+.06)*(1-.4*sm(t,x+.2,x+1)),shut=sm(t,x-.14,x),hole=1,jet=j,t=t); rlook((.3+sh,-6.6,2.2+sh),(.35,0,1.45+sh),44)
        else:
            ext(); pipe_hidden(True); men.location=HID; only(XTR); hide(False,*XV); XJ.hide_render=False; w=t-C(1)+.12; h=3.3*sm(w,-.2,.35)*(1-.07*sin(t*5)); setpath(XJ,[JX+Vector((.05*sin(k+t*15)*k/30,.05*cos(k+t*13)*k/30,h*k/29)) for k in range(30)])
            for o,a,b,c_ in XB: k=(t*1.1+a)%1; o.location=JX+Vector((cos(b)*k*.9*(.3+c_),sin(b)*k*.8,h*(1-(1-min(1,k*1.8))**2)-3.6*max(0,k-.5)**2)); o.hide_render=False
            x8=7.5*RUN; hl.location=(x8,.9,2.012); LAB=(8,(x8,.6,2.25),sm(t,Q(1,.35),Q(1,.5))); k=sm(t,Q(1,.25),Q(1,.5)); aim(level,(x8,-.1,2.0),Vector((x8,-.1,2.0)).lerp(Vector((JX.x,JX.y,2.0)),k+.001),1); look((3.5+.4*e,-8.4,3.6),(-.05,-.1,1.35),58)
    elif i=='why':
        x=B.WHY
        if t<C(2)-.1:
            rig(); qf=lambda w:1-sm(w+t0,x-.12,x+.0)*1.0; p=sm(t,C(1)+.1,Q(1,.75))*.9+.1*sm(t,x,x+.1); a=sm(t,C(1)-.3,C(1)+.5)
            pump('hand',q=qf(u),dist=flowdist(qf,u)+.12*sin((t-x)*24)*math.exp(-3*max(0,t-x))*(t>x),p=p,shut=sm(t,x-.14,x),t=t); rlook(*mixcam(((-.9,-5.2,1.9),(-.35,0,.9),38),((.5,-4.4,1.8),(.4,0,1.05),38),a))
        else:
            show(); sun.hide_render=False; only(ENV,BUS); b=B.BRAKE; w=t-b; v=1-sm(t,b,b+.45); X=(t-C(2))*4.5 if w<0 else (b-C(2))*4.5+4.5*(min(w,.45)-min(w,.45)**2/.9)
            for k,o in enumerate(UL): o.location.x=-20+k*1.6-X%1.6
            ln=(sm(t,b,b+.28)-.75*sm(t,b+.55,b+1.1))*.75; U.rotation_euler=(0,.045*(sm(t,b,b+.25)-sm(t,b+.5,b+.8)),0); U.location=(0,0,.012*sin(t*40)*v)
            for k,o in enumerate(PS_): o.rotation_euler=(0,ln*(1+.1*sin(k*2))+.03*sin(t*9+k)*v,0)
            for o in WH: o.rotation_euler=(0,X/.33,0)
            rlook((.8,-8.4,2.0),(.05,0,1.0),47)
    elif i=='wave':
        if t<C(1)-.1:
            ext(); only(XTR); hide(True,*XV); XJ.hide_render=True; k=clamp((t-B.PULSE[0])/(B.PULSE[1]-B.PULSE[0])); s0=s_at_z(1.0)
            for n_,o in enumerate(WR):
                kk=k-n_*.05; o.hide_render=not 0<kk<1
                if 0<kk<1: sx_=s0*(1-kk)+.02; o.location=pat(sx_); o.rotation_quaternion=(pat(sx_+.05)-pat(sx_)).to_track_quat('Z','Y')
            look(lv((4.6,-6.6,4.2),(3.2,-7.4,4.6),e),lv((-.4,-.4,1.0),(-2.6,-.6,1.0),sm(k)),50)
        elif t<C(2)-.1:
            rig(); w=(t-C(1)+.1); r_=(w*1.05)%1.0; hit=abs(sin(w*9))*math.exp(-w*2); pump('hand',q=0,p=.9-.5*r_,shut=1,rings=r_*1.3,t=t); rlook((.5+.04*hit*sin(t*80),-5.4,2.0),(.3,0,1.05),42)
        else:
            kitchen(); x=B.TAP; a=1-sm(t,x-.06,x); w=max(0,t-x); stream(a,t); sh=.012*math.exp(-5*w)*sin(w*60)*(t>x); POT.rotation_euler=(sh*2,sh*3,0); look(Vector((.12+sh,298.1,1.5+sh)),Vector((0,299.45,1.17+sh)),32)
    elif i=='uphill':
        rig(); r0,r1,r2,r3=B.RISE_; dn=sm(t,C(0)+.2,Q(0,.9)); lvl_=-.55+(L1*.62)*sm(t,r0,r1)-(L1*.62-.0)*sm(t,r2,r3)**1.4; x=r0-.08
        qf=lambda w:1-sm(w+t0,x-.1,x+.02); pump('hand',q=qf(u),dist=flowdist(qf,u),p=sm(t,x,x+.1)*(1-sm(t,r1,r2)),shut=sm(t,x-.12,x+.02),riser=lvl_,flap=None,t=t,ddist=lvl_)
        z_=(1-dn)*3.2                                             # the uphill pipe comes down onto the hole
        for o in RIGUP: o.delta_location=(0,0,z_)
        HOLE.hide_render=dn>.97; hide(t<C(0)+.1,*RIGUP) if t<C(0)+.1 else None
        rlook(*mixcam(((.2,-6.2,2.6),(.05,0,1.35),42),((.3,-7.6,3.2),(-.1,0,2.0),46),sm(t,r0-.4,r0+.6))); return
    elif i=='flap':
        rig(); a=Q(1,.02); b=Q(1,.5); up=sm(t,a,a+.3)*(1-sm(t,b,b+.18))
        if t>C(2): w=(t-C(2))%1.1; up=sm(w,0,.2)*(1-sm(w,.5,.68))
        elif t<a: up=0
        dq=lambda w:(sm(w+t0,a,a+.3)*(1-sm(w+t0,b,b+.18)) if w+t0<=C(2) else sm((w+t0-C(2))%1.1,0,.2)*(1-sm((w+t0-C(2))%1.1,.5,.68)))
        pump('hand',q=0,shut=1,p=.75*up,riser=9,flap=up,t=t,ddist=flowdist(dq,u)*.6); FP.scale=(1,)*3 if t>C(0)+.2 else (sm(t,C(0)-.1,C(0)+.2)+.01,)*3; rlook((HX+.35-.2*e,-2.9,2.1),(HX+.02,0,1.52),36); 
    elif i=='disk':
        if t<C(2)-.1:
            rig(); w=(t-t0)*1.1%1; sh=sm(w,.3,.42)*(1-sm(w,.8,.95)); n_=sm(t,C(1)-.3,C(1)+.5); hf=lambda w_:1-(sm(w_*1.1%1,.3,.42)*(1-sm(w_*1.1%1,.8,.95)))
            pump('hand',q=1-sh,shut=sh,dist=flowdist(hf,u),p=.8*sh*(1-sm(w,.45,.8)),riser=9,flap=sh*(1-sm(w,.5,.62)),t=t,gauge=False); sd.energy=lerp(4.4,1.1,n_); sd.color=lv((1,.9,.74),(.45,.6,1),n_); bg.inputs[1].default_value=lerp(.95,.32,n_); bd2(lerp(1,.28,n_)); rlook((1.7,-4.8,2.6),(.95,0,1.12),38); return
        x=B.LIFT; in_=sm(t,C(2),Q(2,.75)); qf=lambda w:clamp((w+t0-C(3)+.3)/(x-C(3)+.3))*(1-sm(w+t0,x-.02,x+.1)) if w+t0>C(3)-.3 else 0; rig(); dk=sm(t,x-.25,x+.02); pump('disk',q=qf(u),dist=flowdist(qf,u),disk=dk,p=.8*sm(t,x,x+.08),riser=9,flap=0,t=t,gauge=False); 
        if in_<1: DK.location.z+=(1-in_)*2.2
        rlook(*mixcam(((.9,-4.6,3.2),(VX,0,1.75),40),((.8,-3.7,2.5),(VX,0,1.48),38),e))
    elif i=='weight':
        rig(); x,l_,y=B.EARLY,B.LOAD,B.LATE
        def qf(w):
            w+=t0
            if w<x: return .35*clamp((w-t0)/(x-t0))
            if w<l_+.5: return .0
            return clamp((w-l_-.5)/(y-l_-.6))*(1-sm(w,y-.02,y+.08))
        dk=sm(t,x-.2,x)*(1-sm(t,l_+.35,l_+.5)) if t<y-.3 else sm(t,y-.16,y+.02); w=3*clamp((t-l_+.1)/.6)
        pump('disk',q=qf(u),dist=flowdist(qf,u),disk=dk,w=w if t>l_-.1 else 0,p=.35*sm(t,x,x+.05)*(1-sm(t,x+.3,x+.7)) if t<y-.2 else sm(t,y,y+.08),riser=9,flap=0,t=t); rlook((.75,-4.7,2.75),(.42,0,1.6),41)
    elif i=='cycle1':
        rig(); x,s_=beats_run(t,w=3,riser=9); b=sm(t,C(1)-.5,C(1)+.2); sh=.025*math.exp(-8*max(0,t-B.K[2][0]))*sin(t*70)*(t>B.K[2][0]); rlook(*mixcam(((.35+sh,-5.4,2.6),(.2,0,1.5),42),((HX+.5,-4.0,2.4),(HX+.25,0,1.6),40),b))
    elif i=='cycle2':
        rig(); x,s_=beats_run(t,w=3,riser=9); b=sm(t,Q(0,.4),Q(0,.62)); b2=sm(t,C(1)-.4,C(1)+.6); m_=mixcam(((HX+.5,-4.0,2.4),(HX+.25,0,1.6),40),((.7,-4.2,2.5),(.4,0,1.5),40),b); rlook(*mixcam(m_,((1.2-1.6*sm(t,C(1),t0+D),-7.4,2.7),(0,0,1.55),44),b2))
    elif i=='air':
        if t<C(1)-.1: kitchen(); w=(t-t0)*1.25%1; stream(sm(w,.05,.15)*(1-sm(w,.42,.55)),t); look((.12,297.95,1.5),(0,299.45,1.13),32); return
        rig(); dm=sm(t,C(1),Q(1,.8)); x=B.tau(t); air_=.45+.4*(sm(x,.61,.76)-sm((x+.24)%1,0,.8)*(x>=.76 or x<.6)*1.0) if 1 else 0
        lv_=(x-.62)/.14 if .62<=x<.76 else 1-((x-.76)%1)/.86; beats_run(t,w=3,riser=9 if dm>.9 else -.2,dome=max(dm,.02),air=.25+.5*sm(lv_)); rlook(*mixcam(((.2,-6.6,2.9),(-.05,0,1.75),43),((HX+.25,-4.6,2.75),(HX+.05,0,1.98),40),sm(t,C(2)-.5,C(2)+.4)))
    elif i=='spill':
        if t<C(2)-.1: rig(); beats_run(t,w=3,riser=9,dome=1,air=airof(t)); rlook(*mixcam(((2.6,-4.4,3.1),(.75,0,1.35),40),((1.0,-6.8,2.4),(.15,0,1.45),43),sm(t,C(1)-.6,C(1)+.6)))
        else: ext(); set_fluid(CUM[-1]); k=t-C(2)+.1; dd_=D-(C(2)-t0)+.1; look(lv((-5.6,-7.8,3.4),(-3.4,-5.4,3.2),sm(k/dd_)),lv((-5.0,-.5,.9),(9,.8,7.0),sm(k/dd_,.25,.95)),50)
    elif i=='ratio':
        ext(); set_fluid(CUM[-1])
        if t<C(1)-.08:
            z_=lerp(2.75,.12,sm(t,Q(0,.45),Q(0,1.0))**1.6)
            for n_,o in enumerate(CB): k=clamp((t-t0-.02-n_*.012)/.2); o.hide_render=k<=0; o.location=(-2.9+(n_%5)*.34,-2.9-(n_//5%2)*.34,z_+(n_//10)*.33+.2); o.scale=(sm(k)+.01,)*3
            look((2.4,-10.2,3.6),(-1.75,-1.2,1.3),48)
        else:
            k=sm(t,C(1)-.1,t0+D-.35); s_=lerp(s_at_z(1.2),CUM[-1]-.5,k**1.3); p=pat(s_)+Vector((0,-.1,.6)); hide(False,ONE,OG); ONE.location=p; ONE.rotation_euler=(.0,.0,t*2.2); OG.location=p; OG.rotation_quaternion=(PA[-1]-PA[-2]).to_track_quat('Z','Y'); look(p+Vector((-4.6,-3.6,1.2)),p+Vector((1.6,.7,.35)),lerp(48,52,k))
    elif i=='night':
        if t<C(2)-.08:
            n_=sm(t,C(1)-.45,C(1)+.35); kitchen(n_); stream(1,t); look(lv((.12,298.0,1.5),(.35,297.4,1.7),n_),lv((0,299.45,1.13),(.0,299.5,1.42),n_),lerp(33,42,n_)); return
        show(); sun.hide_render=False; only(ENV,POTS); a=t-C(2)+.08
        for n_,(o,b,p) in enumerate(P48): k=clamp((a-n_*.017)/.22); z_=k*(1+.35*sin(pi*k)); o.location=p; b.location=p+Vector((0,0,.4)); o.scale=(.92*z_+.001,)*3; b.scale=(z_+.001,)*3
        rlook(lv((.5,-5.6,3.6),(-.4,-6.2,2.9),sm(a/(D-(C(2)-t0)))),(0,.0,-.1),49)
    elif i=='end':
        if t<C(1)-.08: rig(); beats_run(t,w=3,riser=9,dome=1,air=airof(t)); rlook((-1.0+.7*(t-t0),-6.8,2.4),(0,0,1.5),44)
        elif t<C(2)-.08: ext(); set_fluid(CUM[-1]); k=t-C(1); look((6.8-.5*k,-7.6,5.6),(-1.6,-.3,1.3),56)
        elif t<C(3)-.08: sky('eve'); rig(); sky('eve'); bd2(.45); beats_run(t,w=3,riser=9,dome=1,air=airof(t)); k=t-C(2); rlook((.75-.15*k,-3.9,2.3),(.3,0,1.45),41); return
        elif t<C(4)-.1: rig(); beats_run(t,w=3,riser=9,dome=1,air=airof(t)); k=sm(t,C(3)-.1,C(4)-.2); rlook((lerp(2.6,-.6,k),-lerp(5.4,6.9,k),2.5),(0,0,1.5),44)
        else:
            kitchen(); stream(1,t); k=sm(t,Q(4,.5),t0+D-.75); look(lv((.12,297.9,1.5),(.18,297.5,1.75),1-k if 0 else 0) if 0 else lv((.05,297.9,1.55),(.18,297.5,1.75),0 if t<Q(4,.0) else k),lv((0,299.6,1.16),(0,300,1.92),k),lerp(34,46,k))
    if i not in('uphill',): 
        for o in RIGUP: o.delta_location=(0,0,0)
FIRST=('kitchen','climb','pipe','dam','motor','bill','dark','hook')
RIGUP=RS+[RSF]+FC+[FF]+DP1+[DF1]+[o for o,*_ in DB]
OG_ALL=[ONE,OG]+CB+WR+XV+[XJ]+[o for o,*_ in XB]
def bd2(v):
    if 'bd2' in M: M['bd2'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=v
def airof(t): x=B.tau(t); return .25+.5*sm((x-.62)/.14 if .62<=x<.76 else 1-((x-.76)%1)/.86)
state2=state
def state(f):
    bd2(1.0); FP.scale=(1,)*3
    for o in RIGUP: o.delta_location=(0,0,0)
    state2(f)
