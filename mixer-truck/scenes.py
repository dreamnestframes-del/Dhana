"""Shots, animation, camera and annotation anchors. Usage:
 scenes.py plan  <work>                       -> timeline.json (needs tts/)
 scenes.py render <work> <scene> [step] [res%] [spp] [frame,frame..]
 scenes.py anno  <work>                       -> anno/<scene>.json"""
import sys,os,json,math,time,subprocess
here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,here)
import numpy as np
FPS=24; TOTAL=180; TEMPO=1.07
W=sys.argv[2]; N=json.load(open(here+'/narration.json'))
def plan():
    d=[float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f"{W}/tts/{s['id']}.mp3"]))/TEMPO for s in N]
    gap=(TOTAL-sum(d))/len(N); out=[];c=0
    for s,x in zip(N,d):
        e=c+x+gap; a,b=round(c*FPS),round(e*FPS); out.append(dict(s,f0=a,f1=b,speech=x,lead=gap*.4)); c=e
    out[-1]['f1']=TOTAL*FPS; json.dump(out,open(W+'/timeline.json','w'),ensure_ascii=False,indent=1); print('gap',gap,[(o['id'],o['f1']-o['f0']) for o in out])
if sys.argv[1]=='plan': plan(); sys.exit()
TL={s['id']:s for s in json.load(open(W+'/timeline.json'))}
import bpy
from mathutils import Vector
import model as m
from model import dpt,pi,M
from scipy.interpolate import PchipInterpolator

ease=lambda x:(lambda x:x*x*x*(x*(6*x-15)+10))(min(1,max(0,x)))
def eout(x): x=min(1,max(0,x)); return 1-(1-x)**4
def lerp(a,b,x): return a+(b-a)*min(1,max(0,x))

def reset(env):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
    sc.world=bpy.data.worlds.new('w'); sc.world.use_nodes=True
    m.M.clear(); m.WIPES.clear(); m.BL.clear(); m.COL[0]=sc.collection; m.materials(); m.mat('orangep',(.9,.16,.02),.5)
    P=m.truck(); (m.site if env=='site' else m.workshop)()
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

EXP={'cab':(2.2,0,.5),'drum':(-.2,0,2.2),'hopper':(-1.8,0,2.6),'chute':(-2.2,0,.1),'tank':(1.0,0,3.0),'ladder':(-1.6,-1.6,.6),'fender':(-.6,-0,0),'engine':(1.0,-2.4,.0),'gearbox':(0,-1.7,-.2),'side':(0,-1.5,0),'fstand':(0,0,.7),'motor':(.25,0,1.5),'rstand':(0,0,.6),'rollLf':(0,0,1.0),'rollRf':(0,0,1.0)}
@scene('intro','shop',[(0,.52,[(0,(8.6,-3.9,2.0),(1.0,0,1.75),40),(1,(8.0,-6.2,3.1),(.5,0,1.75),40)]),(.52,1,[(0,(9.6,-7.4,6.4),(.7,0,1.9),40),(1,(10.4,-7.6,6.2),(.8,0,2.0),40)])])
class _:
    def init(): present(8); m.set_wipe(-100)
    def upd(t,D):
        spin(t*.9); x=ease((t/D-.55)/.30)
        for p in ALL:
            v=Vector(EXP.get(p,(0,0,0)))
            if p.startswith('wheel'): i=int(p[5:]); y=BASE[p].y; v=Vector((.6 if i<2 else 0,(1.2 if abs(y)>1 else .6)*(1 if y>0 else -1),0))
            S.P[p].location=BASE[p]+v*x

@scene('chassis','shop',[(0,.55,[(0,(7.6,-3.2,4.6),(.7,0,.75),42),(1,(6.6,-4.4,4.9),(.4,0,.75),42)]),(.55,1,[(0,(-6.4,-2.5,3.2),(-1.0,0,.95),40),(1,(-7.4,-3.6,3.9),(-.6,0,1.0),40)])],
 [('ஸ்டீல் ரெயில்',(2.6,-.45,1.0),'R',.30,.27,.54),('குறுக்கு பீம்',(.45,0,1.04),'L',.36,.36,.54),('வெல்டிங்',(-1.88,-.40,1.0),'L',.32,.60,.80),('மொத்த எடையும் இதன் மேல்',(-.2,-.44,1.09),'R',.27,.76,.98)],
 [([(-.2,-.0,2.3),(-.2,-.0,1.15)],'o',.78,.98),([(-2.4,-.0,2.3),(-2.4,-.0,1.15)],'o',.80,.98),([(1.6,-.0,2.3),(1.6,-.0,1.15)],'o',.82,.98)])
class _:
    def init():
        present(0); m.set_wipe(100); S.sp=m.Sparks(); S.st=[m.box((.12,1.3,.80),(x,0,.40),'yellow') for x in(-2.7,2.9)]
    def upd(t,D):
        fly('railL',(0,4,1.4),t,.2,2.0); fly('railR',(0,-4,1.4),t,.7,2.0)
        for i in range(8): fly(f'cross{i}',(0,0,2.4),t,2.4+.32*i,1.2)
        on=1 if .56<t/D<.80 and (t*2.1)%1<.82 else 0; S.sp.set(t,(-1.88+.05,-.44,1.02) if t/D<.69 else (-2.9+.05,-.44,1.02),on)

@scene('axles','shop',[(0,.50,[(0,(7.6,-3.8,3.1),(1.0,0,.75),40),(1,(6.6,-5.2,3.4),(.4,0,.75),40)]),(.50,1,[(0,(.6,-3.6,1.6),(-1.8,-.2,.72),40),(1,(-.9,-4.0,1.3),(-1.85,-.3,.72),40)])],
 [('முன் ஆக்சில்',(2.95,-.75,.55),'R',.62,.20,.49),('பின் ஆக்சில் × 2',(-1.2,-.85,.52),'L',.33,.32,.49),('லீஃப் ஸ்பிரிங்',(-1.0,-.54,.72),'R',.30,.60,.98),('பின் ஆக்சில்',(-2.55,-.95,.52),'L',.66,.66,.98)],
 [([(-2.35,-1.15,.55),(-2.35,-1.15,1.25)],'g',.76,.98),([(-1.35,-1.15,1.25),(-1.35,-1.15,.55)],'g',.76,.98)])
class _:
    def init(): present(1); m.set_wipe(100); S.st=[m.box((.12,1.2,.8),(x,0,.40),'yellow') for x in(-3.3,1.0)]
    def upd(t,D):
        fly('axle0',(1.5,-4.0,.0),t,1.6,2.2); fly('axle1',(-.5,-4.0,0),t,2.8,2.1); fly('axle2',(-2.0,-4.0,0),t,3.6,2.1)
        k=t/D
        if k>.74:
            b=.045*math.sin((k-.74)*D*5)*min(1,(k-.74)*8)*min(1,(1-k)*8)
            for a in('axle1','axle2'): S.P[a].location=BASE[a]+Vector((0,0,b if a=='axle1' else -b))

@scene('wheels','shop',[(0,.50,[(0,(8.6,-4.2,2.8),(.9,0,.65),42),(1,(7.4,-5.8,3.5),(.35,0,.65),42)]),(.50,1,[(0,(-6.0,-3.2,1.8),(-1.5,-.3,.75),42),(1,(-7.6,-4.4,3.2),(-.7,0,.95),40)])],
 [('முன் டயர் × 2',(2.95,-1.2,.85),'R',.62,.17,.49),('பின் டயர் × 8',(-1.2,-1.2,.85),'L',.34,.24,.49),('இரட்டை டயர்',(-2.62,-.95,.95),'R',.31,.58,.78),('எடை: சுமார் 28 டன்',(-.4,-.4,1.08),'R',.28,.80,.99)],
 [([(.8,0,2.6),(.8,0,1.2)],'o',.80,.99),([(-1.9,0,2.6),(-1.9,0,1.2)],'o',.81,.99)])
class _:
    def init(): present(2); m.set_wipe(100)
    def upd(t,D):
        for i in range(10):
            s=S.P[f'wheel{i}']['side']; t0=.7+.42*i; fly(f'wheel{i}',(0,s*3.6,0),t,t0,1.7); S.P[f'wheel{i}'].rotation_euler=(0,(1-eout((t-t0)/1.7))*5,0)

@scene('engine','shop',[(0,.50,[(0,(5.6,-3.4,2.9),(2.6,0,1.2),40),(1,(4.6,-3.9,2.5),(2.5,0,1.2),40)]),(.50,1,[(0,(7.4,-4.4,4.8),(.5,0,.8),40),(1,(6.0,-5.6,5.4),(.2,0,.8),40)])],
 [('டீசல் எஞ்சின்',(2.75,-.2,1.42),'L',.31,.17,.49),('ரேடியேட்டர்',(3.62,-.35,1.5),'R',.36,.24,.49),('எஞ்சின்',(2.75,-.1,1.5),'R',.31,.53,.98),('கியர்பாக்ஸ்',(1.85,-.1,1.15),'L',.29,.56,.98),('ப்ரொப்பல்லர் ஷாஃப்ட்',(.2,0,.82),'R',.66,.60,.98),('பின் சக்கரங்கள்',(-2.0,-1.0,1.0),'L',.62,.65,.98)],
 [([(2.7,0,1.62),(1.9,0,1.35),(1.2,0,1.12),(0,0,.95),(-1.0,0,.85),(-2.4,0,.85)],'o',.56,.98),([(-1.2,-.2,.85),(-1.2,-1.0,.95)],'o',.68,.98)])
class _:
    def init(): present(3); m.set_wipe(100); S.rig=m.rig('rig',[(2.35,-.15,1.52),(2.35,.15,1.52),(3.15,-.15,1.52),(3.15,.15,1.52)],(2.75,0,2.6))
    def upd(t,D):
        fly('engine',(0,0,3.0),t,.1,3.4,ease); fly('gearbox',(-.2,-3.2,.4),t,3.2,1.8); fly('side',(0,0,0),t,D*.5,1)
        x=ease((t-4.0)/1.6); S.rig.location=S.P['engine'].location+Vector((0,0,5*x))

@scene('cab','shop',[(0,.55,[(0,(8.6,-4.6,2.3),(2.6,0,2.2),40),(1,(7.8,-5.2,2.3),(2.6,0,1.85),42)]),(.55,1,[(0,(7.6,-2.8,2.3),(3.2,0,1.75),40),(1,(6.6,-4.4,2.5),(3.1,0,1.75),40)])],
 [('டிரைவர் கேபின்',(3.0,-1.18,1.6),'L',.31,.30,.54),('முன் கண்ணாடி',(3.93,.25,2.5),'R',.27,.60,.99),('ஸ்டீயரிங் & சீட்',(3.45,-.62,2.15),'L',.31,.64,.99),('ஹெட்லைட்',(4.36,-.86,.77),'R',.68,.70,.99),('கதவு',(3.1,-1.19,1.55),'L',.66,.76,.99)],
 [([(3.1,-2.2,3.2),(3.1,-2.2,2.0)],'g',.10,.45)])
class _:
    def init(): present(4); m.set_wipe(100); S.rig=m.rig('rig',[(2.45,-1.0,2.98),(2.45,1.0,2.98),(3.5,-1.0,3.0),(3.5,1.0,3.0)],(2.97,0,4.3))
    def upd(t,D):
        fly('cab',(0,0,2.3),t,-.6,D*.48,ease); x=ease((t-D*.5)/2.2); sw=math.exp(-t*.25)*.03*math.sin(t*2.2)*(1 if t<D*.42 else 0); S.P['cab'].location.y+=sw; S.rig.location=S.P['cab'].location+Vector((0,0,5*x))

@scene('stands','shop',[(0,.38,[(0,(-7.6,-4.0,4.3),(-.6,0,1.5),42),(1,(-7.2,-5.2,4.2),(-.5,0,1.4),42)]),(.38,.70,[(0,(-1.6,-3.0,2.9),(1.3,0,1.8),42),(1,(-1.1,-3.7,2.6),(1.3,0,1.8),42)]),(.70,1,[(0,(.2,-2.8,3.0),(-2.35,0,1.8),42),(1,(-.7,-3.5,2.8),(-2.4,0,1.8),42)])],
 [('முன் ஸ்டாண்ட்',(1.45,-.4,1.6),'R',.29,.14,.37),('பின் ஸ்டாண்ட்',(-2.5,-.5,1.7),'L',.31,.18,.37),('ஹைட்ராலிக் மோட்டார்',(1.62,-.17,2.02),'R',.30,.43,.69),('டிரம் இங்கே இணையும்',(1.29,-.1,2.2),'L',.35,.52,.69),('ரோலர் × 2',(-2.50,-.52,2.12),'R',.31,.76,.99)],
 [([(-2.2,-.95,2.15),(-2.3,-.72,2.42),(-2.45,-.42,2.42),(-2.5,-.2,2.2)],'g',.80,.99)])
class _:
    def init(): present(5); m.set_wipe(100)
    def upd(t,D):
        fly('fstand',(0,0,2.4),t,.4,1.7); fly('rstand',(0,0,2.4),t,1.0,1.7); fly('motor',(-.9,0,1.3),t,2.4,1.7); fly('rollLf',(0,0,1.6),t,2.9,1.5); fly('rollRf',(0,0,1.6),t,3.2,1.5); spin(t*1.2)

DB=Vector((2.25,0,1.62))
def dh(s,a,R): a=math.radians(a); return (DB.x-s,R*math.sin(a),DB.z+R*math.cos(a))
@scene('blades','shop',[(0,.52,[(0,(-5.4,-4.0,3.2),(-.1,0,1.55),40),(1,(-4.6,-5.6,2.9),(-.0,0,1.55),40)]),(.52,1,[(0,(-3.6,-6.4,2.9),(-.05,0,1.6),40),(1,(-6.0,-4.4,2.9),(-.1,0,1.55),40)])],
 [('ஸ்பைரல் பிளேடு',dh(1.75,-60,1.1),'R',.31,.20,.52),('ஸ்டீல் ஓடு',dh(2.1,55,1.15),'L',.31,.38,.52),('ஸ்டீல் ஓடு',dh(1.8,-80,1.17),'R',.31,.72,.98),('ரோலர் ரிங்',dh(3.85,-60,.84),'L',.33,.78,.98)],
 [([dh(.5,-90,.75),dh(1.2,-90,.75),dh(2.2,-90,.75),dh(3.2,-90,.75),dh(4.4,-90,.45)],'g',.24,.51)])
class _:
    def init():
        present(0); show(S.P['drum'],True); m.set_wipe(100); S.P['drum'].location=DB; S.P['drum'].rotation_euler=(0,-pi/2,0); S.sp=m.Sparks()
        for s in(1.75,3.4):
            x=DB.x-s; r=m.rad(s); S.cr=[m.box((.16,1.5,.12),(x,0,.06),'yellow')]
            for q in(-1,1): m.rod((x,q*.62,.1),(x,q*.55,DB.z-math.sqrt(max(0,(r+.10)**2-.55**2))),.05,'yellow'); m.cyl(.09,.2,(x,q*.55,DB.z-math.sqrt((r+.10)**2-.55**2)),'steel',None,'X')
    def upd(t,D):
        k=t/D; S.P['spin'].rotation_euler=(0,0,0 if k>.52 else 0)
        x=eout((t-D*.55)/2.0); B=S.P['shellB']; show(B,k>.53); B.location=(0,-3.2*(1-x),0)   # camera side half
        A=S.P['shellA']; A.location=(0,2.2*(1-eout((t-D*.02)/2)),0)
        on=1 if .74<k<.97 and (t*2)%1<.85 else 0; S.sp.set(t,dh(lerp(.9,3.2,(k-.74)/.23),0,1.19),on)

@scene('drum','shop',[(0,.55,[(0,(7.6,-5.6,2.7),(.3,0,2.7),38),(1,(7.4,-6.6,3.1),(.2,0,2.3),38)]),(.55,1,[(0,(-7.6,-3.8,3.3),(-1.0,0,2.0),40),(1,(-7.4,-5.4,3.2),(-.7,0,1.95),40)])],
 [('டிரம்',dpt(1.8,-.7,-.9),'L',.30,.10,.42),('ரோலர் மேல் சுழலும்',dpt(3.85,.6,-.6),'L',.63,.62,.80),('கொள்ளளவு 6 கன மீட்டர்',dpt(1.8,-.6,-1.0),'R',.29,.72,.99),('சாய்வு: சுமார் 12 டிகிரி',dpt(4.6,-.45,-.3),'L',.30,.82,.99)],
 [([(-.4,-1.9,4.6),(-.4,-1.9,3.2)],'g',.10,.42),(arc(2.9,1.25,-160,-20),'o',.60,.80)])
class _:
    def init():
        present(7); m.set_wipe(100)
        an=[dpt(s,0,y) for s,y in((1.0,-1.09),(1.0,1.09),(2.75,-1.07),(2.75,1.07))]; ap=dpt(1.85); S.rig=m.rig('rig',an,(ap.x,0,4.9))
        for s in(1.0,2.75): 
            o=m.tube([Vector((( m.rad(s)+.03)*math.cos(a),(m.rad(s)+.03)*math.sin(a),s)) for a in np.linspace(0,2*pi,17)[:-1]],.022,'yellow',None,cyclic=True); o.parent=S.rig; o.location=(m.DX,0,m.DZ); o.rotation_euler=(0,-(pi/2-m.TILT),0); S.sl=getattr(S,'sl',[])+[o]
    def upd(t,D):
        fly('drum',(0,0,2.5),t,-.8,D*.52,ease); k=t/D; S.rig.location=S.P['drum'].location-BASE['drum']+Vector((0,0,6*ease((k-.46)/.1)));
        if k>.54: show(S.rig,False)
        else: show(S.rig,True)
        spin(max(0,k-.58)*D*.9)

@scene('parts','shop',[(0,.55,[(0,(-8.0,-4.0,3.9),(-2.6,0,2.6),40),(1,(-8.5,-4.9,3.2),(-2.6,0,2.2),40)]),(.55,1,[(0,(8.2,-4.8,4.6),(.6,0,1.9),40),(1,(7.0,-7.4,3.7),(.2,0,1.85),40)])],
 [('ஹாப்பர் (உள்ளே)',(-3.72,-.57,3.8),'R',.25,.13,.54),('சூட் (வெளியே)',(-4.7,-.5,1.55),'L',.66,.30,.54),('தண்ணீர் டேங்க்',(1.72,-.8,3.1),'R',.27,.62,.99),('ஏணி',(-3.4,-1.0,2.2),'L',.31,.68,.99),('மட்கார்டு',(-1.9,-1.28,1.14),'L',.64,.74,.99)],
 [([(-4.1,0,5.0),(-3.75,0,4.3),(-3.5,0,3.6)],'o',.16,.54),([(-3.6,0,2.5),(-3.85,-.1,2.2),(-5.2,-.55,1.45),(-5.5,-.65,.9)],'o',.34,.54)])
class _:
    def init(): present(7); m.set_wipe(100)
    def upd(t,D):
        fly('hopper',(-.8,0,2.6),t,.3,1.8); fly('chute',(-2.6,0,.3),t,2.0,1.8); fly('ladder',(0,-3,0),t,3.6,1.6); fly('fender',(0,0,1.8) if 0 else (0,-0,2.2),t,D*.55+.3,1.6); fly('tank',(0,0,2.2),t,D*.55-.3,1.8)

@scene('paint','shop',[(0,.62,[(0,(9.0,-4.6,2.6),(.9,0,1.8),42),(1,(6.6,-8.2,3.0),(.1,0,1.8),40)]),(.62,1,[(0,(8.0,-3.4,1.0),(1.8,0,1.8),42),(1,(8.4,-5.4,1.6),(1.0,0,1.85),42)])],
 [('பிரைமர் (சாம்பல்)',(-2.0,-.8,2.6),'L',.28,.16,.36),('ஆரஞ்சு பெயிண்ட்',(3.0,-1.19,1.7),'R',.28,.28,.60)],[])
class _:
    def init(): present(8); m.set_wipe(5)
    def upd(t,D): m.set_wipe(5.0-10.5*ease((t/D-.10)/.50) if t/D<.62 else -100); spin(max(0,t/D-.62)*D*1.0)

@scene('cutaway','shop',[(0,1,[(0,(-3.4,-7.6,4.0),(-1.4,0,2.2),37),(.5,(-2.2,-7.6,3.6),(-1.4,0,2.15),37),(1,(-5.4,-7.0,3.7),(-2.1,0,2.1),37)])],
 [('ஸ்பைரல் பிளேடு',dpt(3.0,-.55,-.2),'L',.29,.06,.46),('கான்கிரீட்',(-.4,0,1.75),'R',.64,.10,.46),('கலக்கும் திசை',dpt(1.2,-1.0,-.9),'R',.29,.12,.46),('எதிர்ப்பக்கம் சுழற்சி',dpt(1.2,-1.0,-.9),'R',.29,.56,.99),('கான்கிரீட் வெளியே',(-4.4,-.4,1.65),'L',.67,.66,.99)],
 [(arc(1.2,1.34,-170,-15),'g',.10,.48),([dpt(3.9,.15,-.3),dpt(3.0,.35,-.3),dpt(1.9,.45,-.3),dpt(.9,.3,-.3)],'o',.16,.48),(arc(1.2,1.34,-15,-170),'g',.54,.99),([dpt(.9,.3,-.3),dpt(1.9,.45,-.3),dpt(3.0,.35,-.3),dpt(4.3,.25,-.3),(-3.75,-.1,2.35),(-5.1,-.5,1.5)],'o',.60,.99)])
class _:
    def init():
        present(8); m.set_wipe(-100); show(S.P['ladder'],False); show(S.P['mh'],False)
        for o in S.P['shells']:
            for i,ma in enumerate(o.data.materials): o.data.materials[i]=M['drumcut'] if ma.name.startswith('drumpaint') else M['steelcut']
        S.P['blades'].data.materials[0]=M['bladecut']; S.c,S.top=m.drum_concrete(); S.fl=None
        import random; r=random.Random(3); S.pb=[(m.cyl(.03,.045,(0,0,0),'peb',None,seg=7,bev=.012),r.uniform(-2.7,.7),r.uniform(.03,.8),r.uniform(.6,1.6),r.random()*6) for _ in range(120)]
        S.path=m.Flow([(-3.1,0,2.36),(-3.40,0,2.28),(-3.6,-.02,2.05),(-4.4,-.28,1.60),(-5.15,-.53,1.18),(-5.32,-.58,1.0),(-5.42,-.61,.6),(-5.46,-.62,.03)],((0,.12,.3,.6,1),(.12,.13,.15,.13,.09)),((0,.3,.6,1),(.07,.06,.06,.07)))
        S.pile=m.pile(); S.pile.location=(-5.46,-.62,0)
    def upd(t,D):
        k=t/D; w=1.25; T=D*.5
        a=w*t if t<T-.4 else (w*(T-.4)+w*.4*math.sin(min(1,(t-T+.4)/.8)*pi)/pi*2*.5 - w*max(0,t-T-.4)); spin(a)
        d=-.45*t if t<T else -.45*T+.55*(t-T)
        for o,x,y,s,p in S.pb:
            X=(x+d*(.6+.4*math.sin(p)**2)+2.7)%3.4-2.7; lim=max(.05,math.sqrt(max(.01,m.rad((m.DX-X)/math.cos(m.TILT))**2-.3**2))-.25); Y=min(y,lim)
            e=min(1,(X+2.7)*4,(.7-X)*4); o.location=(X,Y,S.top(X,Y)+.004*math.sin(9*t+p)); o.rotation_euler=(p+X*9,p,X*5); o.scale=[s*max(.01,e)]*3
        f=(k-.60)*D/1.6; S.path.set(t,min(1,max(0,f))); q=min(1,max(0,(k-.60)*D-1.5)/4); show(S.pile,q>0); S.pile.scale=(.12+.42*q**.5,.12+.42*q**.5,.02+.18*q)

CH=[(-3.40,0,2.28),(-3.6,-.02,2.05),(-4.4,-.28,1.60),(-5.15,-.53,1.18),(-5.32,-.58,1.0),(-5.42,-.61,.6),(-5.46,-.62,.10)]
@scene('pour','site',[(0,.42,[(0,(-9.8,-6.0,2.0),(-2.7,0,1.8),42),(1,(-9.2,-7.4,2.5),(-2.4,0,1.8),42)]),(.42,1,[(0,(-7.6,-4.3,2.3),(-4.6,-.3,1.35),38),(1,(-8.4,-3.5,1.9),(-4.7,-.35,1.25),38)])],
 [('டிரம் எதிர்ப்பக்கம் சுத்துது',dpt(2.6,-.6,-1.0),'R',.27,.12,.41),('சூட்',(-4.75,-.62,1.45),'R',.34,.48,.98),('கான்கிரீட்',(-5.46,-.72,.5),'L',.62,.56,.98)],
 [(arc(2.7,1.3,-15,-165),'g',.14,.41),([(-3.7,-.05,2.35),(-4.5,-.3,1.95),(-5.2,-.55,1.55)],'o',.50,.98)])
class _:
    def init():
        present(8); m.set_wipe(-100); S.path=m.Flow(CH,((0,.2,.55,1),(.13,.16,.135,.09)),((0,.3,.6,1),(.055,.06,.06,.07))); S.pile=m.pile(); S.pile.location=(-5.46,-.62,.06)
        for y in(-1.75,.5): m.box((2.5,.05,.34),(-5.5,y,.19),'wood')
        for x in(-6.75,-4.25): m.box((.05,2.3,.34),(x,-.62,.19),'wood')
        for i in range(12): m.rod((-6.7,-1.65+.19*i,.10),(-4.3,-1.65+.19*i,.10),.009,'rust',None,8); m.rod((-6.6+.2*i,-1.72,.115),(-6.6+.2*i,.47,.115),.009,'rust',None,8)
    def upd(t,D):
        spin(-1.3*t-.4); S.path.set(t,min(1,max(0,(t-1.2)/1.7))); q=min(1,max(0,t-2.8)/(D-2.8)); show(S.pile,q>0); r=.25+.95*q**.6; S.pile.scale=(r,r*.9,.03+.34*q**.8)

@scene('outro','site',[(0,.50,[(0,(13.2,-4.6,.9),(3.4,0,1.9),42),(1,(10.2,-5.0,1.3),(1.6,0,1.85),42)]),(.50,1,[(0,(8.4,-4.2,.9),(1.2,0,1.9),42),(1,(8.6,-7.4,2.4),(.2,0,1.95),42)])],[],[])
class _:
    def init(): present(8); m.set_wipe(-100); 
    def upd(t,D):
        T=D*.52; x=t/T; d=-14*(1-min(1,x))**2 if x<1 else 0   # drive in, brake to a stop
        S.P['root'].location=(d,0,.02); S.P['swing'].rotation_euler=(0,0,0); roll(d); spin(t*1.0)

def load(id):
    for k in list(S.__dict__): 
        if not k.startswith('__'): delattr(S,k)
    c=SC[id]; S.sc,S.P,S.cam=reset(c['env']); BASE.clear()
    for p in ALL: BASE[p]=S.P[p].location.copy()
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
    s.view_settings.exposure=.12 if SC[S.id]['env']=='shop' else .1
    s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=95
if __name__=='__main__':
    if sys.argv[1]=='anno':
        from bpy_extras.object_utils import world_to_camera_view as w2c
        os.makedirs(W+'/anno',exist_ok=True)
        for id in SC:
            load(id); sc=S.sc; sc.render.resolution_x=1080; sc.render.resolution_y=1920; n=TL[id]['f1']-TL[id]['f0']; out=[]; c=SC[id]
            pr=lambda p:[round(q,5) for q in (lambda v:(v.x,1-v.y))(w2c(sc,S.cam,Vector(p)))]
            for i in range(n):
                camera(c,i/n); S.cam.matrix_world=S.cam.matrix_basis; k=i/n
                out.append(dict(l=[[j]+pr(l[1]) for j,l in enumerate(c['labels']) if l[4]<=k<l[5]],a=[[j]+[pr(p) for p in a[0]] for j,a in enumerate(c['arrows']) if a[2]<=k<a[3]]))
            json.dump(dict(labels=[[l[0],l[2],l[3],l[4],l[5]] for l in c['labels']],arrows=[[a[1],a[2],a[3]] for a in c['arrows']],frames=out,cuts=[a[1] for a in c['cams'][:-1]]),open(f'{W}/anno/{id}.json','w'),ensure_ascii=False)
            print(id,n,flush=True)
        sys.exit()
    id=sys.argv[3]; step=int(sys.argv[4]) if len(sys.argv)>4 else 1; res=int(sys.argv[5]) if len(sys.argv)>5 else 67; spp=int(sys.argv[6]) if len(sys.argv)>6 else 12
    t0=time.time(); load(id); S.id=id; setup(res,spp); print('build',time.time()-t0,flush=True)
    n=TL[id]['f1']-TL[id]['f0']; test=len(sys.argv)>7
    fr=[int(float(x)*(n-1)) for x in sys.argv[7].split(',')] if test else range(0,n,step)
    d=f"{W}/{'test' if test else 'fr'}/{id}"; os.makedirs(d,exist_ok=True)
    for i in fr:
        f=f'{d}/{i:04d}.jpg'
        if not test and os.path.exists(f): continue
        t1=time.time(); frame(id,i); S.sc.cycles.seed=i; S.sc.render.filepath=d+'/tmp.jpg'; bpy.ops.render.render(write_still=True); os.replace(d+'/tmp.jpg',f); print(id,i,round(time.time()-t1,2),flush=True)
