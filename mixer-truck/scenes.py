"""Shots, animation, camera and annotation anchors. Usage:
 scenes.py plan  <work>                       -> timeline.json (needs tts/)
 scenes.py render <work> <scene> [step] [res%] [spp] [frame,frame..]
 scenes.py anno  <work>                       -> anno/<scene>.json"""
import sys,os,json,math,time,subprocess
here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,here)
import numpy as np
FPS=24; TOTAL=180; TEMPO=1.1
W=sys.argv[2]; N=json.load(open(here+'/narration.json'))
def plan():
    d=[float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f"{W}/tts/{s['id']}.wav"]))/TEMPO for s in N]
    gap=(TOTAL-sum(d))/len(N); out=[];c=0
    for s,x in zip(N,d):
        e=c+x+gap; a,b=round(c*FPS),round(e*FPS); out.append(dict(s,f0=a,f1=b,speech=x,lead=gap*.4)); c=e
    out[-1]['f1']=TOTAL*FPS; json.dump(out,open(W+'/timeline.json','w'),ensure_ascii=False,indent=1); print('gap',gap,[(o['id'],o['f1']-o['f0']) for o in out])
if sys.argv[1]=='plan': plan(); sys.exit()
TL={s['id']:s for s in json.load(open(W+'/timeline.json'))}
import bpy
from mathutils import Vector
import model as m
import props as pr
from model import dpt,pi,M
from scipy.interpolate import PchipInterpolator

ease=lambda x:(lambda x:x*x*x*(x*(6*x-15)+10))(min(1,max(0,x)))
def eout(x): x=min(1,max(0,x)); return 1-(1-x)**4
def lerp(a,b,x): return a+(b-a)*min(1,max(0,x))

def reset(env):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
    sc.world=bpy.data.worlds.new('w'); sc.world.use_nodes=True
    m.M.clear(); m.WIPES.clear(); m.BL.clear(); m.COL[0]=sc.collection; m.materials(); m.mat('orangep',(.9,.16,.02),.5)
    P={} if env=='table' else m.truck(); dict(site=m.site,shop=m.workshop,table=pr.table)[env]()
    cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); m.link(cam); sc.camera=cam; cam.data.sensor_fit='HORIZONTAL'; cam.data.clip_end=400
    return sc,P,cam
def show(o,on):
    if o.get('_v')==on: return
    o['_v']=on
    for c in [o]+list(o.children_recursive): c.hide_render=not on
BASE={}
ORDER=[['railL','railR']+[f'cross{i}' for i in range(8)],['axle0','axle1','axle2'],[f'wheel{i}' for i in range(10)],['engine','gearbox','side'],['cab'],['fstand','motor','rstand','rollLf','rollRf'],['drum'],['hopper','chute','tank','ladder','fender']]
ALL=[p for g in ORDER for p in g]
class S:  # current scene state
    pass
def present(upto,extra=()):
    on=set(p for g in ORDER[:upto] for p in g)|set(extra)
    for p in ALL: show(S.P[p],p in on)
def fly(p,off,t,t0,d,curve=eout):
    o=S.P[p]; o_b=BASE[p]; show(o,t>=t0); o.location=o_b+Vector(off)*(1-curve((t-t0)/d))
def spin(a,mix=1):
    S.P['spin'].rotation_euler=(0,0,a)
    for r in('rollL','rollR'): S.P[r].rotation_euler=(0,0,-a*.84/.13)
def roll(dist):
    for i in range(10): S.P[f'wheel{i}'].rotation_euler=(0,dist/m.WR,0)
def wire(o,on): show(o,on)
def arc(s,R,a0,a1,n=24):
    """arrow path round the drum, angles in drum frame (deg): -90 = camera side, 0 = top"""
    out=[]
    for a in np.linspace(math.radians(a0),math.radians(a1),n): out.append(dpt(s,-R*math.cos(a),R*math.sin(a)))
    return out

# every scene: env, cams [(t0,t1,[(u,pos,target,lens)..])], init(), upd(t,D), labels [(text,point,side,y,t0,t1)], arrows [(points,colour,t0,t1)]  (times = fraction of scene)
SC={}
def scene(id,env,cams,labels=(),arrows=()):
    def d(cls): SC[id]=dict(env=env,cams=cams,labels=labels,arrows=arrows,init=cls.init,upd=cls.upd); return cls
    return d

import random
CUT=dict()
def cutaway_init(chute=False):
    """truck with the camera-side half of the drum removed, concrete + stones visible"""
    present(8); m.set_wipe(-100); show(S.P['ladder'],False); show(S.P['mh'],False)
    for o in S.P['shells']:
        for i,ma in enumerate(o.data.materials): o.data.materials[i]=M['drumcut'] if ma.name.startswith('drumpaint') else M['steelcut']
    S.P['blades'].data.materials[0]=M['bladecut']; S.c,S.top,S.low=m.drum_concrete()
    m.mat('stoneA',(.07,.075,.09),.6,0,.2,nscale=3); m.mat('stoneB',(.42,.30,.19),.65,0,.2,nscale=3)
    me=[pr.stone_mesh('s%d'%i,('stoneA','stoneB')[i%2],i) for i in range(6)]; r=random.Random(3); S.st=[]
    for i in range(190): S.st.append((pr.inst(me[i%6]),r.random(),r.random(),r.uniform(.032,.068),r.uniform(0,2*pi),r.uniform(.15,1)**.6))
def stone(o,x,f,rad,a,e=1):
    x=min(.93,max(-2.9,x)); lo,hi=S.low(x),S.top(x,0); g=max(0,min(1,(hi-lo-.05)/.1))*e
    o.location=(x,-.012,lo+rad+(hi-lo-2.0*rad)*f); o.rotation_euler=(a,a*.7,a*1.3); k=max(.001,rad*g); o.scale=(k,k*.55,k*.9)
def loop_pos(ph,q):   # circulation: along the blades to the front (+x) below, back over the top
    return -.95+1.72*q*math.cos(ph),.5+.44*q*math.sin(ph)

@scene('intro','site',[(0,.42,[(0,(12.6,-5.0,1.0),(3.0,0,1.9),42),(1,(10.2,-5.2,1.4),(1.4,0,1.85),42)]),(.42,1,[(0,(-6.6,-6.4,2.5),(-1.5,0,2.3),40),(1,(-2.6,-7.0,2.7),(-1.2,0,2.3),40)])],
 [('இந்த டிரம்',dpt(1.9,-.75,-.85),'R',.24,.50,.98)],[(arc(2.0,1.33,-168,-12),'g',.54,.98)])
class _:
    def init(): present(8); m.set_wipe(-100)
    def upd(t,D):
        x=t/(D*.40); d=-15*(1-min(1,x))**2; S.P['root'].location=(d,0,.02); roll(d); spin(t*1.0); S.P['swing'].rotation_euler=(0,0,0)

@scene('mix','table',[(0,1,[(0,(.2,-4.9,4.9),(0,.35,.25),60),(.42,(.1,-5.4,5.3),(0,.45,.1),60),(1,(-.5,-5.0,5.2),(0,.5,.1),42)])],
 [('சப்பாத்தி மாவு',(0,.4,.75),'L',.26,.05,.40),('சிமெண்ட்',(-1.12,-.75,.5),'L',.66,.47,.76),('மணல்',(1.12,-.75,.5),'R',.66,.52,.76),('ஜல்லி',(-1.12,1.9,.45),'L',.25,.57,.76),('தண்ணீர்',(1.12,1.9,.25),'R',.25,.62,.76),('கான்கிரீட்',(0,.45,.6),'R',.27,.88,.99)],
 [([(-.8,-.5,.8),(-.4,0,.85),(-.15,.35,.6)],'o',.74,.90),([(.8,-.5,.8),(.4,0,.85),(.15,.35,.6)],'o',.74,.90),([(-.8,1.65,.8),(-.4,1.1,.85),(-.15,.75,.6)],'o',.74,.90),([(.8,1.65,.8),(.4,1.1,.85),(.15,.75,.6)],'o',.74,.90)])
class _:
    def init():
        S.B,S.big,S.c=pr.bowls(); m.mat('dough',(.78,.62,.40),.55,0,.06,.1,nscale=6); import bmesh; b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=5,radius=1)
        for v in b.verts: c=v.co; v.co=c*(1+.06*math.sin(4*c.x+1)+.05*math.sin(5*c.y+3*c.z))
        me=bpy.data.meshes.new('dough'); b.to_mesh(me); b.free(); me.materials.append(M['dough']); me.shade_smooth(); S.dough=pr.inst(me)
    def upd(t,D):
        k=t/D; q=1-ease((k-.38)/.06); w=.13*math.sin(t*5.0); S.dough.location=(.05*math.sin(t*2.5),.55,.36+.02*w); S.dough.scale=[max(.001,x*q) for x in(.56*(1+w),.56*(1+w*.4),.40*(1-w))]; S.dough.rotation_euler=(0,0,t*.7); show(S.dough,q>.01)
        g=ease((k-.76)/.13)
        for i,(b,h) in enumerate(S.B):
            t0=.405+.05*i; show(b,k>t0); b.location.z=2.6*(1-eout((k-t0)*D/1.0)); h.scale=(1-.9*g,1-.9*g,1-.95*g); h.location.z=.19-.14*g
        show(S.c,g>0); r=.35+.32*g; S.c.scale=(r,r,.05+.20*g); S.c.location.z=.10+.28*g; S.c.rotation_euler=(0,0,t*1.6)

def spoon_at(t):   # a point on the spoon handle while stirring
    from mathutils import Euler
    D=(TL['tea']['f1']-TL['tea']['f0'])/FPS; a0=max(0,t-.62*D); sw=a0*4.2*min(1,a0/1.2); p=Euler((.16*math.sin(sw)+.05,.20+.12*math.cos(sw),sw*.3)).to_matrix()@Vector((0,0,2.0)); return (p.x+.20*math.cos(sw),p.y+.20*math.sin(sw),p.z+.42)
@scene('tea','table',[(0,1,[(0,(.5,-4.7,2.7),(.05,0,1.12),47),(.5,(-.2,-4.2,1.9),(0,0,1.0),49),(1,(.6,-4.5,2.6),(0,0,1.15),42)])],
 [('சர்க்கரை',(.05,0,2.25),'R',.22,.03,.20),('சர்க்கரை அடியில்!',(.15,-.2,.28),'R',.66,.34,.64),('ஸ்பூனால கலக்கும்போது',spoon_at,'L',.20,.68,.98),('எல்லா இடத்திலும் கலந்தது',(-.2,-.3,1.0),'L',.67,.80,.98)],
 [([(.7*math.cos(a),.7*math.sin(a),2.05) for a in np.linspace(pi*1.05,pi*2.6,24)],'g',.70,.98)])
class _:
    def init(): S.t,S.g,S.s=pr.tea()
    def upd(t,D):
        k=t/D; x=ease((k-.64)/.14); a0=max(0,t-.62*D); sw=a0*4.2*min(1,a0/1.2)
        for o,a,d,p,s,q in S.g:
            t0=.2+q*.20*D; u=t-t0; zs=.215+(1-d*.8)*.30*p
            if u<0: o.hide_render=True; continue
            o.hide_render=False; zf=2.9-4*u*u if u<.6 else max(zs,1.55-(u-.6)*(1.5+p)); zm=.24+p*1.25
            z=max(zs,zf) if x==0 else lerp(zs,zm+.05*math.sin(t*3+a),x); r=d*(.44+.10*(z-.2)); r=min(r,.10+.4*d) if u<.6 else r; b=a+sw*(1.2-.5*d)
            o.location=(r*math.cos(b),r*math.sin(b),z); o.scale=(s*(1-.62*x),)*3
        y=ease((k-.56)/.08); show(S.s,k>.55); S.s.location=(.20*math.cos(sw),.20*math.sin(sw),.42+2.6*(1-y)); S.s.rotation_euler=(.16*math.sin(sw)+.05,.20+.12*math.cos(sw),sw*.3)

@scene('settle','shop',[(0,1,[(0,(-1.6,-6.6,3.2),(-1.0,0,2.15),40),(.5,(-.9,-5.6,2.8),(-.95,0,2.0),40),(1,(-2.6,-6.8,3.3),(-1.0,0,2.15),40)])],
 [('டிரம் சுத்தல',dpt(1.5,-1.12,-.3),'L',.25,.12,.56),('ஜல்லி அடியில் தங்கிடும்',(-.55,0,1.33),'R',.67,.28,.56),('இப்போ சுத்துது',dpt(1.2,-1.0,-.9),'R',.25,.66,.99),('எல்லாம் சமமா கலந்திருக்கு',(-.75,0,1.9),'L',.67,.76,.99)],
 [([(-1.7,-.1,2.25),(-1.7,-.1,1.85)],'o',.20,.50),([(-.8,-.1,2.25),(-.8,-.1,1.6)],'o',.22,.50),([(.1,-.1,2.25),(.1,-.1,1.65)],'o',.24,.50),(arc(1.2,1.34,-170,-15),'g',.64,.99)])
class _:
    def init(): cutaway_init()
    def upd(t,D):
        k=t/D; w=max(0,t-.58*D); a=1.35*(w-.6*(1-math.exp(-w/.6))); spin(a); y=ease((k-.60)/.16)
        for o,u,f,r,p,q in S.st:
            x0,f0=loop_pos(p*1.0,q); s=ease((k-.10-.12*u)/.22); fs=.0+.22*f*f; ff=lerp(f0,fs,s); x1,f1=loop_pos(p+a*.55,q); stone(o,lerp(x0,x1,y),lerp(ff,f1,y),r,p+a*2)

DB=Vector((2.25,0,1.62))
def dh(s,a,R): a=math.radians(a); return (DB.x-s,R*math.sin(a),DB.z+R*math.cos(a))
@scene('blades','shop',[(0,1,[(0,(-3.4,-6.4,2.8),(-.05,0,1.6),44),(.4,(-4.4,-5.4,2.9),(-.05,0,1.55),44),(1,(-5.6,-4.2,3.0),(-.1,0,1.5),42)])],
 [('டிரம் ஓடு',dh(1.8,-80,1.17),'R',.27,.08,.34),('ஸ்பைரல் பிளேடு',dh(1.75,-50,1.1),'R',.27,.60,.99),('வாய்ப்பகுதி',dh(4.6,-60,.5),'L',.66,.70,.99)],
 [([dh(.5,-90,.75),dh(1.2,-90,.75),dh(2.2,-90,.75),dh(3.2,-90,.75),dh(4.4,-90,.45)],'g',.66,.99)])
class _:
    def init():
        present(0); show(S.P['drum'],True); m.set_wipe(-100); S.P['drum'].location=DB; S.P['drum'].rotation_euler=(0,-pi/2,0); m.mat('blade2',(.80,.55,.30),.30,.9,.03,nscale=6); S.P['blades'].data.materials[0]=M['blade2']; show(S.P['mh'],False)
        for s in(1.75,3.4):
            x=DB.x-s; r=m.rad(s); m.box((.16,1.5,.12),(x,0,.06),'yellow')
            for q in(-1,1): m.rod((x,q*.62,.1),(x,q*.55,DB.z-math.sqrt(max(0,(r+.10)**2-.55**2))),.05,'yellow'); m.cyl(.09,.2,(x,q*.55,DB.z-math.sqrt((r+.10)**2-.55**2)),'steel',None,'X')
    def upd(t,D):
        k=t/D; x=ease((k-.36)/.16); B=S.P['shellB']; show(B,x<1); a=max(0,t-.54*D)*.9; S.P['spin'].rotation_euler=(0,0,a)
        for n in('shellA','shellB'): S.P[n].rotation_euler=(0,0,-a)
        B.location=(5.6*x,-1.2*x,0)   # lifts straight up

def ring(z,r,a0,a1): return [(r*math.cos(a),r*math.sin(a),z) for a in np.linspace(math.radians(a0),math.radians(a1),24)]
@scene('screw','table',[(0,1,[(0,(1.5,-5.0,3.6),(0,.1,2.1),46),(.5,(.2,-4.7,3.2),(0,.1,1.75),46),(1,(-1.0,-5.0,3.4),(0,.1,2.0),40)])],
 [('ஸ்பைரல் வளைவு',(.24,-.02,2.4),'R',.25,.06,.30),('ஒரு பக்கம் = உள்ளே',(.2,-.05,1.5),'R',.66,.36,.62),('எதிர்ப்பக்கம் = வெளியே',(.2,-.05,1.6),'R',.66,.68,.99)],
 [([(-.95,-.1,3.1),(-.95,-.1,1.9)],'g',.36,.62),([(-.95,-.1,1.9),(-.95,-.1,3.1)],'o',.68,.99),(ring(2.55,.72,-20,-165),'g',.36,.62),(ring(2.55,.72,-165,-20),'o',.68,.99)])
class _:
    def init(): S.s,S.pt=pr.screw()
    def upd(t,D):
        k=t/D; z=3.42-1.45*ease((k-.32)/.30)+1.45*ease((k-.67)/.30); S.s.location=(0,0,z); S.s.rotation_euler=(0,0,(z-3.42)/S.pt*2*pi)

@scene('inward','shop',[(0,1,[(0,(-3.8,-7.4,3.7),(-1.3,0,2.15),39),(.5,(-2.0,-6.4,3.2),(-1.05,0,2.1),40),(1,(-3.0,-7.2,3.5),(-1.35,0,2.15),39)])],
 [('டிரம் சுத்துற திசை',dpt(1.2,-1.0,-.9),'R',.25,.16,.99),('பிளேடு தள்ளுது',dpt(3.0,-.55,-.2),'L',.25,.36,.99),('வெளியே கொட்டாது',(-3.38,0,2.72),'L',.66,.74,.99)],
 [(arc(1.2,1.34,-170,-15),'g',.14,.99),([dpt(3.9,.15,-.3),dpt(3.0,.40,-.3),dpt(1.9,.62,-.3),dpt(.8,.50,-.3)],'o',.40,.99)])
class _:
    def init(): cutaway_init()
    def upd(t,D):
        a=1.3*t; spin(a)
        for o,u,f,r,p,q in S.st: x,g=loop_pos(p+a*.5,q); stone(o,x,g,r,p+a*2)

@scene('washer','table',[(0,1,[(0,(1.9,-6.6,2.6),(0,0,1.8),45),(.45,(.5,-5.2,2.0),(0,0,1.72),45),(1,(-.8,-5.2,2.0),(0,0,1.72),40)])],
 [('மேல தூக்கும்',(.72,-.1,1.75),'R',.70,.36,.99),('கீழ விழும்',(-.15,-.1,2.05),'L',.22,.52,.99)],
 [([(1.18*math.cos(a),-.2,1.62+1.18*math.sin(a)) for a in np.linspace(-1.3,.85,20)],'g',.36,.99),([(.45,-.2,2.35),(.05,-.2,2.30),(-.3,-.2,1.95),(-.42,-.2,1.25)],'o',.52,.99)])
class _:
    def init(): S.w,S.d,S.cl=pr.washer()
    def upd(t,D):
        S.d.rotation_euler=(0,-t*2.6,0)
        for o,ph,y,R,a in S.cl:
            x,z,on=pr.tumble(ph+t*.42,R,0,1.62); o.location=(x,y,z); o.rotation_euler=(a+t*1.1,-t*2.4+a,a)

@scene('lift','shop',[(0,1,[(0,(1.5,-5.6,2.6),(0,0,1.75),48),(.5,(.2,-4.7,2.1),(0,0,1.72),48),(1,(-.9,-5.0,2.2),(0,0,1.75),40)])],
 [('பிளேடு',lambda t:(.88*math.cos(1.35*t-pi/2),-.40,1.75+.88*math.sin(1.35*t-pi/2)),'R',.68,.08,.26),('மேல தூக்குது',(1.0,-.42,1.95),'R',.24,.22,.99),('எடையால கீழ விழுது',(-.15,-.42,2.3),'L',.22,.46,.99)],
 [([(1.36*math.cos(a),-.45,1.75+1.36*math.sin(a)) for a in np.linspace(-1.2,.95,20)],'g',.20,.99),([(.45,-.45,2.55),(.05,-.45,2.45),(-.35,-.45,2.05),(-.5,-.45,1.5)],'o',.46,.99)])
class _:
    def init(): present(0); m.set_wipe(-100); S.d,S.ck=pr.slice_(1.75); show(S.P['drum'],False)
    def upd(t,D):
        S.d.rotation_euler=(0,-t*1.35,0)
        for o,ph,R,y,r,a in S.ck: x,z,on=pr.tumble(ph+t*.235,R,0,1.75,.45+.75*((a*7)%1)); o.location=(x,y,z); o.scale=(r,r,r); o.rotation_euler=(a+t,a-t*1.3,a)

@scene('bottle','table',[(0,1,[(0,(1.3,-5.2,2.6),(.35,0,.65),45),(.5,(.6,-4.8,2.2),(.30,0,.62),45),(1,(-.3,-5.0,2.2),(.15,0,.70),40)])],
 [('படுக்க வெச்சா கொட்டும்',(1.55,0,.30),'R',.25,.24,.52),('வாய்ப்பகுதி மேல',(1.30,-.1,1.10),'R',.25,.66,.99),('தண்ணீர் உள்ளேயே',(-.7,-.3,.45),'L',.66,.74,.99)],
 [([(-1.35,-.55,.55),(1.25,-.55,1.22)],'g',.68,.99)])
class _:
    def init():
        S.b,S.set,S.bk,S.pd=pr.bottle(); S.fl=m.Flow([(1.15,0,.36),(1.40,0,.335),(1.52,0,.30),(1.62,0,.20),(1.68,0,.02)],((0,.3,.6,1),(.12,.11,.07,.06)),((0,.3,.6,1),(.03,.028,.03,.035)),n=90,m_='drop',pebbles=0,h_=(0,1,0))
    def upd(t,D):
        k=t/D; x=ease((k-.54)/.12); q=min(1,max(0,(k-.14)/.40)); f=1 if .12<k<.56 else 0
        S.set(math.radians(14)*x,.47,lerp(lerp(.50,.41,q),.56,x)); S.fl.set(t,min(1,max(0,(k-.12)*D/.5)) if f else 0)
        S.pd.location=(1.85,0,.008); r=.15+.62*q**.5; S.pd.scale=(r*1.25,r*.8,1); show(S.pd,k>.14); S.bk.location=(.98,2.6*(1-ease((k-.58)/.10)),0); show(S.bk,k>.55)

@scene('tilt','shop',[(0,1,[(0,(-1.4,-8.2,2.7),(-1.1,0,2.2),43),(1,(-3.0,-7.4,2.9),(-1.3,0,2.2),39)])],
 [('வாய்ப்பகுதி மேல',(-3.3,0,3.0),'L',.30,.34,.99),('கனமான பகுதி கீழ',dpt(1.6,1.0,0),'R',.67,.46,.99),('சாய்வு: சுமார் 12 டிகிரி',(-2.9,-.3,2.42),'R',.19,.16,.99)],
 [([(1.25,-.3,2.05),(-3.9,-.3,2.05)],'g',.14,.99),([(1.25,-.3,2.05),tuple(dpt(5.4,0,-.3))],'o',.20,.99)])
class _:
    def init():
        cutaway_init()
        for p in('hopper','chute'): show(S.P[p],False)
    def upd(t,D):
        a=1.0*t; spin(a)
        for o,u,f,r,p,q in S.st: x,g=loop_pos(p+a*.5,q); stone(o,x,g,r,p+a*2)

@scene('gear','table',[(0,1,[(0,(2.2,-6.6,2.9),(0,0,2.1),54),(.5,(.4,-6.4,2.5),(0,0,2.1),57),(1,(-1.4,-6.4,2.6),(0,0,2.1),42)])],
 [('பெடல் பக்கம்: சின்ன சக்கரம்',(.2,-.1,1.05),'R',.69,.34,.99),('பெரிய சக்கரம்',(.6,-.1,3.4),'R',.20,.46,.99),('வேகம் குறைவு, சக்தி அதிகம்',(-.80,-.1,2.62),'L',.60,.66,.99)],
 [([(.52*math.cos(a),-.35,.95+.52*math.sin(a)) for a in np.linspace(-2.6,.4,20)],'g',.36,.99),([(1.12*math.cos(a),-.2,2.95+1.12*math.sin(a)) for a in np.linspace(.7,2.3,20)],'o',.50,.99)])
class _:
    def init(): S.set,_=pr.gears()
    def upd(t,D): S.set(t*.95)

@scene('motor','shop',[(0,.62,[(0,(5.4,-3.6,3.3),(.6,0,2.1),40),(1,(4.2,-3.4,3.0),(1.0,0,2.05),42)]),(.62,1,[(0,(-1.0,-3.9,2.2),(-2.2,0,2.1),40),(1,(-2.0,-4.0,2.0),(-2.3,0,2.05),40)])],
 [('ஹைட்ராலிக் மோட்டார்',(1.84,-.10,1.97),'R',.68,.24,.61),('கியர் பெட்டி',(1.50,-.24,2.12),'L',.68,.36,.61),('டிரம் மெதுவா சுத்தும்',dpt(1.4,-.5,-1.0),'L',.24,.44,.61),('ரோலர் × 2',(-2.50,-.55,2.06),'R',.66,.68,.99),('டிரம் வளையம்',dpt(3.85,.25,-.8),'L',.25,.76,.99)],
 [(arc(.75,1.12,-165,-15),'g',.46,.61),(arc(3.85,1.0,-160,-40),'g',.74,.99)])
class _:
    def init():
        present(8); m.set_wipe(-100)
        for p in('cab','engine','gearbox','tank','hopper','chute','ladder','side'): show(S.P[p],False)
    def upd(t,D): spin(t*.8)

CH=[(-3.1,0,2.36),(-3.40,0,2.28),(-3.6,-.02,2.05),(-4.4,-.28,1.60),(-5.15,-.53,1.18),(-5.32,-.58,1.0),(-5.42,-.61,.6),(-5.46,-.62,.03)]
@scene('reverse','shop',[(0,1,[(0,(-2.4,-7.0,3.4),(-1.2,0,2.15),39),(.4,(-3.2,-7.4,3.6),(-1.8,0,2.1),38),(1,(-6.0,-7.0,3.5),(-2.4,0,1.95),38)])],
 [('எதிர்ப்பக்கம் சுத்துது',dpt(1.2,-1.0,-.9),'R',.25,.16,.99),('பிளேடு வெளியே தள்ளுது',dpt(3.0,-.55,-.2),'L',.18,.42,.80),('கான்கிரீட் வெளியே',(-4.6,-.45,1.55),'L',.67,.72,.99)],
 [(arc(1.2,1.34,-15,-170),'g',.14,.99),([dpt(.8,.50,-.3),dpt(1.9,.62,-.3),dpt(3.0,.40,-.3),dpt(4.2,.25,-.3)],'o',.44,.99),([(-3.75,-.2,2.45),(-4.5,-.4,1.95),(-5.2,-.6,1.5)],'o',.68,.99)])
class _:
    def init(): cutaway_init(); S.path=m.Flow(CH,((0,.12,.3,.6,1),(.12,.13,.15,.13,.09)),((0,.3,.6,1),(.07,.06,.06,.07))); S.pile=m.pile(); S.pile.location=(-5.46,-.62,0)
    def upd(t,D):
        k=t/D; a=-1.3*t; spin(a)
        for o,u,f,r,p,q in S.st:
            x=.95-((u*3.7+t*.42)%3.7); stone(o,x,.06+.88*f+.05*math.sin(t*1.5+p),r,p-t*2,min(1,(.95-x)*4,(x+2.75)*4) if -2.75<x<.95 else 0)
        S.path.set(t,min(1,max(0,(k-.46)*D/2.0))); q=min(1,max(0,((k-.46)*D-1.8)/5)); show(S.pile,q>0); S.pile.scale=(.12+.45*q**.5,.12+.45*q**.5,.02+.2*q)

@scene('outro','site',[(0,.47,[(0,(-8.6,-6.8,2.3),(-2.4,0,2.0),42),(1,(-9.2,-7.2,2.5),(-2.7,0,1.9),42)]),(.47,1,[(0,(-7.6,-4.3,2.3),(-4.6,-.3,1.35),38),(1,(-9.6,-5.4,2.6),(-3.4,-.2,1.6),40)])],
 [('ஒரு பக்கம் = கலக்கும்',dpt(2.6,-.6,-1.0),'R',.25,.12,.27),('எதிர்ப்பக்கம் = கொட்டும்',dpt(2.6,-.6,-1.0),'R',.25,.30,.46)],
 [(arc(2.7,1.3,-165,-15),'g',.12,.27),(arc(2.7,1.3,-15,-165),'o',.30,.46)])
class _:
    def init():
        present(8); m.set_wipe(-100); S.path=m.Flow(CH[1:-1]+[(-5.46,-.62,.10)],((0,.2,.55,1),(.13,.16,.135,.09)),((0,.3,.6,1),(.055,.06,.06,.07))); S.pile=m.pile(); S.pile.location=(-5.46,-.62,.06)
        for y in(-1.75,.5): m.box((2.5,.05,.34),(-5.5,y,.19),'wood')
        for x in(-6.75,-4.25): m.box((.05,2.3,.34),(x,-.62,.19),'wood')
        for i in range(12): m.rod((-6.7,-1.65+.19*i,.10),(-4.3,-1.65+.19*i,.10),.009,'rust',None,8); m.rod((-6.6+.2*i,-1.72,.115),(-6.6+.2*i,.47,.115),.009,'rust',None,8)
    def upd(t,D):
        T=.285*D; spin(1.3*min(t,T)-1.3*max(0,t-T)); t0=.36*D; S.path.set(t,min(1,max(0,(t-t0)/1.5))); q=min(1,max(0,t-t0-1.4)/(D-t0-1.4)); show(S.pile,q>0); r=.25+.95*q**.6; S.pile.scale=(r,r*.9,.03+.34*q**.8)

def load(id):
    for k in list(S.__dict__): 
        if not k.startswith('__'): delattr(S,k)
    c=SC[id]; S.sc,S.P,S.cam=reset(c['env']); BASE.clear()
    for p in S.P and ALL: BASE[p]=S.P[p].location.copy()
    m.mat('steelcut',(.5,.51,.53),.36,1); m.add_cut(M['steelcut'],-.02)
    c['init'](); return c
def camera(c,k):
    for a,b,keys in c['cams']:
        if k<b or b==1:
            u=(k-a)/(b-a)
            if len(keys)==2: ks=[keys[0],keys[1]]
            else: ks=keys
            x=[q[0] for q in ks]; f=lambda i:Vector(PchipInterpolator(x,np.array([q[i] for q in ks],float))(min(1,max(0,u))))
            u=u; p,t=f(1),f(2); S.cam.location=p; S.cam.rotation_euler=(t-p).to_track_quat('-Z','Y').to_euler(); S.cam.data.lens=ks[0][3]; return
def frame(id,i):
    c=SC[id]; n=TL[id]['f1']-TL[id]['f0']; camera(c,i/n); c['upd'](i/FPS,n/FPS)
def setup(res,spp):
    s=S.sc; s.render.engine='CYCLES'; s.render.resolution_x=1080; s.render.resolution_y=1920; s.render.resolution_percentage=res
    y=s.cycles; y.device='CPU'; y.samples=spp; y.use_adaptive_sampling=True; y.adaptive_threshold=.06; y.adaptive_min_samples=6; y.use_denoising=True; y.denoiser='OPENIMAGEDENOISE'; y.denoising_input_passes='RGB_ALBEDO_NORMAL'; y.denoising_prefilter='FAST'; y.denoising_quality='BALANCED'
    y.max_bounces=5; y.diffuse_bounces=2; y.glossy_bounces=3; y.transmission_bounces=2; y.transparent_max_bounces=32; y.caustics_reflective=False; y.caustics_refractive=False; y.sample_clamp_indirect=4; y.sample_clamp_direct=20; y.blur_glossy=.5
    y.use_light_tree=True; s.render.use_persistent_data=True; s.view_settings.view_transform='AgX'
    try: s.view_settings.look='AgX - Medium High Contrast'
    except Exception as e: print(e)
    s.view_settings.exposure=dict(shop=.12,site=.1,table=.15)[SC[S.id]['env']]
    s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=95
if __name__=='__main__':
    if sys.argv[1]=='anno':
        from bpy_extras.object_utils import world_to_camera_view as w2c
        os.makedirs(W+'/anno',exist_ok=True)
        for id in (sys.argv[3:] or SC):
            load(id); sc=S.sc; sc.render.resolution_x=1080; sc.render.resolution_y=1920; n=TL[id]['f1']-TL[id]['f0']; out=[]; c=SC[id]
            pj=lambda p:[round(q,5) for q in (lambda v:(v.x,1-v.y))(w2c(sc,S.cam,Vector(p)))]
            for i in range(n):
                camera(c,i/n); S.cam.matrix_world=S.cam.matrix_basis; k=i/n
                out.append(dict(l=[[j]+pj(l[1](i/FPS) if callable(l[1]) else l[1]) for j,l in enumerate(c['labels']) if l[4]<=k<l[5]],a=[[j]+[pj(p) for p in a[0]] for j,a in enumerate(c['arrows']) if a[2]<=k<a[3]]))
            json.dump(dict(labels=[[l[0],l[2],l[3],l[4],l[5]] for l in c['labels']],arrows=[[a[1],a[2],a[3]] for a in c['arrows']],frames=out,cuts=[a[1] for a in c['cams'][:-1]]),open(f'{W}/anno/{id}.json','w'),ensure_ascii=False)
            print(id,n,flush=True)
        sys.exit()
    id=sys.argv[3]; step=int(sys.argv[4]) if len(sys.argv)>4 else 1; res=int(sys.argv[5]) if len(sys.argv)>5 else 67; spp=int(sys.argv[6]) if len(sys.argv)>6 else 12
    t0=time.time(); load(id); S.id=id; setup(res,spp); print('build',time.time()-t0,flush=True)
    n=TL[id]['f1']-TL[id]['f0']; test=len(sys.argv)>7 and not sys.argv[7].startswith('odd:')
    # odd:a-b,c-d renders the in-between frames of fast passages (fractions of the scene)
    odd=[tuple(map(float,q.split('-'))) for q in sys.argv[7][4:].split(',')] if len(sys.argv)>7 and not test else None
    fr=[int(float(x)*(n-1)) for x in sys.argv[7].split(',')] if test else [i for i in range(1,n,2) if any(a<=i/n<=b for a,b in odd)] if odd else range(0,n,step)
    d=f"{W}/{'test' if test else 'fr'}/{id}"; os.makedirs(d,exist_ok=True)
    for i in fr:
        f=f'{d}/{i:04d}.jpg'
        if not test and os.path.exists(f): continue
        t1=time.time(); frame(id,i); S.sc.cycles.seed=i; S.sc.render.filepath=d+'/tmp%d.jpg'%os.getpid(); bpy.ops.render.render(write_still=True); os.replace(d+'/tmp%d.jpg'%os.getpid(),f); print(id,i,round(time.time()-t1,2),flush=True)
