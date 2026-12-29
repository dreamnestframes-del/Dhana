"""Original score, written per scene and locked to the shot times. usage: music.py shots.json out.mid
Render: fluidsynth -ni -g 0.6 -r 48000 -F music.wav FluidR3_GM.sf2 out.mid"""
import json,sys,random
import mido
random.seed(4); info=json.load(open(sys.argv[1])); A=info['shots']+[info['dur']]; KN=info['knots']
def at(i,x):
    k=KN[i]
    for (p,q),(u,v) in zip(k,k[1:]):
        if x<=v: return A[i]+p+(x-q)*(u-p)/(v-q)
    return A[i+1]
ev=[]; CH={}
def ch(name,prog,vol,pan=64,rev=60):
    c=len(CH); c=c+1 if c>=9 else c; CH[name]=c
    ev.extend([(0,0,mido.Message('program_change',channel=c,program=prog)),(0,0,mido.Message('control_change',channel=c,control=7,value=vol)),(0,0,mido.Message('control_change',channel=c,control=10,value=pan)),(0,0,mido.Message('control_change',channel=c,control=91,value=rev))])
ch('str',48,84,50,80);ch('trem',44,80,80,80);ch('pizz',45,96,38,55);ch('mar',12,86,92,50);ch('pno',0,84,58,70);ch('cel',8,92,76,90);ch('bass',32,92,64,20);ch('brass',61,84,70,70);ch('flute',73,88,52,95);ch('sitar',104,78,86,70);ch('harp',46,84,34,80);ch('tai',116,104,64,70);ch('cho',52,74,64,95);CH['dr']=9
def n(i,p,t,d,v):
    v=max(1,min(127,int(v+random.uniform(-5,5)))); t=max(0,t+random.uniform(-.006,.006)); ev.append((t,1,mido.Message('note_on',channel=CH[i],note=p,velocity=v))); ev.append((t+d,0,mido.Message('note_off',channel=CH[i],note=p)))
D,Eb,F,G,Ab,Bb,C=62,63,65,67,69-1,70,72
Dm=[50,57,62,65];Bbm=[46,53,58,62];Gm=[43,50,58,62];Am=[45,52,57,61];Fm=[41,53,57,60];Cc=[48,55,60,64];DM=[50,57,62,66];GM=[43,50,59,62];AM=[45,52,57,61];Bm=[47,54,59,62]
def grid(s,e,bpm=112,beats=4):
    L=A[e]-A[s]; bars=max(1,round(L*bpm/60/beats)); return A[s],L/bars/beats,bars
def chord(i,c,t,d,v): [n(i,p,t,d,v) for p in c]
def groove(s,e,prog,lvl=1,lead=True,drums=True):
    t0,b,bars=grid(s,e)
    for k in range(bars):
        c=prog[k%len(prog)]; t=t0+k*4*b; up=[c[1]+12,c[2]+12,c[3]+12]
        chord('str',c[1:],t,4*b*.97,44*lvl)
        for q,(o,v) in enumerate([(0,78),(.0,0),(1.5,62),(2.5,70),(3.5,58)]):
            if v:n('bass',c[0]-12 if c[0]>45 else c[0],t+o*b,.45*b,v*lvl)
        pat=[0,1,2,1,2,1,0,2]
        for j,x in enumerate(pat): n('pizz',up[x],t+j*b/2,b*.3,(74 if j%4==0 else 54)*lvl)
        if lead:
            m=[(0,2),(.75,1),(1.5,2),(2.5,0),(3.25,1)] if k%2==0 else [(.5,1),(1.25,2),(2,1),(3,0)]
            for o,x in m: n('mar',up[x]+(12 if o==1.5 else 0),t+o*b,b*.4,62*lvl)
        if drums:
            n('tai',45,t,.5,70*lvl); n('tai',50,t+2.5*b,.4,44*lvl)
            for j in range(8): n('dr',70,t+j*b/2,.1,(40 if j%2 else 26)*lvl)
            n('dr',64,t+1.5*b,.1,46*lvl);n('dr',63,t+2*b,.1,40*lvl);n('dr',64,t+3*b,.1,52*lvl);n('dr',62,t+3.5*b,.1,38*lvl)
def hit(t,c,v=100): chord('brass',[c[0],c[1],c[2]],t,1.1,v*.72);chord('str',c,t,1.6,v*.8);n('tai',38,t,1.5,v);n('tai',43,t+.02,1.5,v*.9);n('bass',c[0]-12,t,1.4,v*.9)
def riser(t0,t1,p=57):
    k=int((t1-t0)/.11)
    for i in range(k): n('trem',p+int(12*i/k),t0+i*.11,.16,30+55*i/k)
    n('dr',49,t1-.02,.8,50)
# 1 hook: night, heartbeat, lonely piano
chord('str',[38,45,50],A[0],A[3]-A[0],50)
for x in range(int((A[3]-A[0])/1.0)):
    n('tai',36,A[0]+x,.3,62);n('tai',36,A[0]+x+.28,.3,42)
for o,p in((.2,74),(1.0,77),(1.8,76),(2.9,69),(4.0,74),(4.7,77),(5.4,81),(6.2,79),(7.0,77)): n('pno',p,o*A[3]/8.1,1.3,62)
riser(A[2]+1.2,A[3])
# 2 the pilot nods off: a slightly wrong lullaby
for o,p in((0,74),(.45,77),(.9,81),(1.35,77),(1.8,74),(2.25,77),(2.7,80)): n('cel',p,A[3]+o,.9,70)
chord('str',[50,56,62],A[3],A[4]-A[3],38)
# 3 'will it crash?' tension, then the reveal
riser(A[4],at(4,1.7),58); hit(at(4,1.75),DM,104); groove(5,6,[Dm,Bbm],.95)
# 4 layer one + VCD introduction
groove(6,9,[Dm,Bbm,Fm,Cc]); groove(9,13,[Gm,Dm,Bbm,Am])
# 5 warnings: clock ticks, thinning out, rising
t0=A[13]
for i in range(int((A[14]-t0)/.5)): n('dr',76 if i%2 else 77,t0+i*.5,.1,64);n('bass',26+12,t0+i*.5,.2,58)
chord('trem',[62,63],t0,A[14]-t0,46); riser(A[14],A[15],62); chord('str',[50,56,59],A[14],A[15]-A[14],50)
chord('trem',[56,57,62],A[15],at(15,1.35)-A[15],60); hit(at(15,1.4),Dm,112); groove(16,18,[Dm,Cc,Bbm,Am],.9)
# 6 it will not stop at once: long falling line
for o,p in((0,81),(.8,79),(1.6,77),(2.4,76),(3.2,74),(4.0,72),(4.8,69)): n('str',p,A[18]+o*(A[19]-A[18])/6.62,.95,62);n('harp',p-12,A[18]+o*(A[19]-A[18])/6.62,.8,60)
chord('cho',[50,57,62],A[18],A[19]-A[18]-.2,46)
# 7 kavach
hit(A[19],Bbm,92); groove(19,21,[Bbm,Fm,Cc,Dm],.92); groove(21,22,[Gm,Am],.9); hit(at(21,4.4),DM,84); chord('str',[50,57,62,66],A[22],A[23]-A[22],46)
for o,p in((.3,74),(.8,78),(1.3,81),(1.9,78)): n('harp',p,A[22]+o,1,62)
# 8 train manager
groove(23,25,[Dm,Fm,Gm,Am],.95)
# 9 the honest limit + AI
chord('str',[38,50,57],A[25],at(25,2.6)-A[25],52);n('tai',38,at(25,1.6),1,90)
for i in range(int((A[26]-at(25,2.6))/.6)): n('cel',[74,77,81,77][i%4],at(25,2.6)+i*.6,.6,54);n('tai',36,at(25,2.6)+i*.6,.3,38)
chord('cho',[50,56,62],at(25,2.6),A[26]-at(25,2.7),40)
groove(26,27,[Bbm,Cc,Am],.8,lead=False); 
for i in range(int((A[27]-A[26])/.27)): n('mar',[74,77,81,86][i%4],A[26]+i*.27,.2,44)
# 10 dawn: flute over sitar and warm strings, final cadence on 'the system never sleeps'
L=A[28]-A[27]; chord('str',GM,A[27],L/2,58);chord('str',AM,A[27]+L/2,L/2,60); chord('cho',[55,62,67],A[27],L,40)
for o,p,d in((0,74,.7),(.7,78,.35),(1.05,79,.6),(1.75,81,1.0),(2.75,79,.4),(3.15,78,.8)): n('flute',p,A[27]+o,d,80)
for i in range(int(L/.25)): n('sitar',[50,57,62,66,69,66,62,57][i%8]+12,A[27]+i*.25,.3,46)
t=A[28]; Q=at(28,1.75)-t+.05; chord('str',Bm,t,Q,60); chord('trem',[62,66],t+.6,1.2,52); hit(t+Q,DM,108); E=A[29]-t-Q
chord('str',[50,57,62,66,69,74],t+Q,E-.1,66);chord('cho',[62,66,69],t+Q,E-.1,56)
for i,p in enumerate((62,66,69,74,78,81,86)): n('harp',p,t+Q+.05+i*.09,1.6,70)
for o,p,d in((.4,81,.5),(.9,78,.5),(1.4,79,.4),(1.8,81,.4),(2.2,86,1.3)): n('flute',p,t+Q+o,d,82)
ev.sort(key=lambda e:(e[0],e[1])); TPB=480;TEMPO=500000
mf=mido.MidiFile(ticks_per_beat=TPB); tr=mido.MidiTrack(); mf.tracks.append(tr); tr.append(mido.MetaMessage('set_tempo',tempo=TEMPO)); last=0
for t,_,m in ev:
    k=round(t*TPB*2); tr.append(m.copy(time=max(0,k-last))); last=max(last,k)
mf.save(sys.argv[2]); print(len(ev),'events',mf.length)
