"""Replace [a,b] of a voice take with a re-recorded line, level-matched. usage: splice.py main.wav patch.wav a b out.wav"""
import sys,numpy as np,soundfile as sf
m,sr=sf.read(sys.argv[1]); p,s2=sf.read(sys.argv[2]); assert sr==s2 and m.ndim==p.ndim==1
a,b=[int(float(x)*sr) for x in sys.argv[3:5]]
rms=lambda x:np.sqrt((x[abs(x)>.02]**2).mean())
p=p*rms(m[max(0,a-20*sr):a])/rms(p); k=np.where(abs(p)>.01)[0]; p=p[max(0,k[0]-int(.12*sr)):k[-1]+int(.3*sr)]
f=int(.02*sr); r=np.linspace(0,1,f); p[:f]*=r; p[-f:]*=r[::-1]; h=m[:a].copy(); t=m[b:].copy(); h[-f:]*=r[::-1]; t[:f]*=r
o=np.concatenate([h,p,t]); sf.write(sys.argv[5],o,sr); print('duration',len(o)/sr,'gain',round(float(rms(m[max(0,a-20*sr):a])/rms(p)),3))
