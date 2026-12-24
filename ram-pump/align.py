"""align.py recording.mp3 : fits the script lines to a finished voice recording -> build/voice.wav, build/timing.json
The same script spoken by Piper (build/ref, made with voice.py) has known line times; dynamic time warping carries them
over to the recording, and every line break is then snapped to the pause nearest to it."""
import numpy as np,wave,json,sys,subprocess,re
SRC=sys.argv[1]; HEAD,POST=.12,.9
subprocess.run(['ffmpeg','-v','error','-y','-i',SRC,'-ac','1','-ar','44100','build/eleven.wav'],check=True)
from scipy.signal import resample_poly
from scipy.fft import dct
def rd(p):
    w=wave.open(p); a=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768; sr=w.getframerate(); from math import gcd; g=gcd(sr,16000); return resample_poly(a,16000//g,sr//g)
def feat(a):
    H=400;N=1024; n=(len(a)-N)//H; X=np.abs(np.fft.rfft(np.stack([a[i*H:i*H+N] for i in range(n)])*np.hanning(N)))**2
    mel=lambda f:2595*np.log10(1+f/700); pts=700*(10**(np.linspace(mel(100),mel(7000),32)/2595)-1); fr=np.fft.rfftfreq(N,1/16000)
    F=np.stack([np.clip(np.minimum((fr-a_)/(b-a_),(c-fr)/(c-b)),0,1) for a_,b,c in zip(pts,pts[1:],pts[2:])])
    e=X.sum(1); k=np.where(10*np.log10(e+1e-9)>10*np.log10(e.max())-38)[0]
    C=dct(np.log(X@F.T+1e-6),axis=1,norm='ortho')[k,1:14]; C=(C-C.mean(0))/C.std(0); D=np.gradient(C,axis=0); return np.hstack([C,D]),k*H/16000
A,ta=feat(rd('build/ref/voice.wav')); B,tb=feat(rd('build/eleven.wav'))
n,m=len(A),len(B); A/=np.linalg.norm(A,axis=1,keepdims=1); B/=np.linalg.norm(B,axis=1,keepdims=1); d=1-A@B.T
i,j=np.ogrid[:n,:m]; d=d+ (abs(i/n-j/m)>.12)*9
D=np.full((n+1,m+1),1e9); D[0,0]=0
for s in range(2,n+m+1):
    I=np.arange(max(1,s-m),min(n,s-1)+1); J=s-I; D[I,J]=np.minimum(np.minimum(D[I-1,J-1]+d[I-1,J-1]*1.6,D[I-1,J]+d[I-1,J-1]+.12),D[I,J-1]+d[I-1,J-1]+.12)
i,j=n,m; mp={}
while i>0 and j>0:
    mp.setdefault(i-1,[]).append(j-1); c=d[i-1,j-1]
    k=np.argmin([D[i-1,j-1]+c*1.6,D[i-1,j]+c+.12,D[i,j-1]+c+.12]); i-=k!=2; j-=k!=1
mt=np.array([tb[int(np.median(mp.get(q,[0])))] for q in range(n)])
T=json.load(open('build/ref/timing.json')); out=[]
for s in T['shots']:
    for a,b,c in s['caps']: out.append((float(np.interp(a+.05,ta,mt)),float(np.interp(b-.1,ta,mt))))

o=subprocess.run(['ffmpeg','-hide_banner','-i','build/eleven.wav','-af','silencedetect=n=-38dB:d=0.06','-f','null','-'],capture_output=True,text=True).stderr
sil=list(zip([float(x) for x in re.findall(r'silence_start: ([\d.]+)',o)],[float(x) for x in re.findall(r'silence_end: ([\d.]+)',o)])); dur=len(rd('build/eleven.wav'))/16000
cut=[[max(0,out[0][0]-.15),0]]
for (a,b),(c,e) in zip(out,out[1:]):
    mid=(b+c)/2; g=max((s for s in sil if abs((s[0]+s[1])/2-mid)<.9),key=lambda s:min(.5,s[1]-s[0])-.25*abs((s[0]+s[1])/2-mid)); cut[-1][1]=g[0]; cut.append([g[1],0])
cut[-1][1]=dur-.1; q=0; tot=round(dur+HEAD+POST,3); S=T['shots']
for s in S:
    for c in s['caps']: c[0],c[1]=round(cut[q][0]+HEAD,3),round(cut[q][1]+HEAD,3); print(*c); q+=1
for i,s in enumerate(S): s['start']=0 if i==0 else S[i-1]['end']; s['end']=round(s['caps'][-1][1]*.45+S[i+1]['caps'][0][0]*.55,3) if i+1<len(S) else tot
subprocess.run(['ffmpeg','-v','error','-y','-i',SRC,'-af',f'adelay={int(HEAD*1000)}:all=1,apad=pad_dur=2','-t',str(tot),'-ac','1','-ar','44100','-c:a','pcm_s16le','build/voice.wav'],check=True)
json.dump(dict(total=tot,shots=S),open('build/timing.json','w'),ensure_ascii=False,indent=1); print('total',tot)
