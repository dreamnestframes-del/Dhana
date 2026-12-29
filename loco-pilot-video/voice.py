"""Fit the video to a supplied voice recording. usage: voice.py voice.wav <out wav dir>
Writes timeline.json (lines + caption times), shots.json, and warp.json: for every video frame, the shot and the
choreography time (choreo.json, the timing the scenes were staged with) so that actions land on the spoken words."""
import json,sys,math,subprocess,os,wave,numpy as np
from scipy.interpolate import PchipInterpolator as P
SR=48000; x=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',sys.argv[1],'-ac','1','-ar',str(SR),'-f','f32le','-']),np.float32)
O=sys.argv[2]; os.makedirs(O,exist_ok=True); ref=json.load(open('choreo.json')); old=json.load(open('timeline.json')); RA=ref['shots']+[ref['dur']]
# line starts in the recording (s)
B=[0,1.638,4.277,6.766,9.712,12.0,15.305,17.17,22.92,27.835,33.33,38.607,42.04,46.344,49.651,52.515,56.534,62.189,67.566,72.275,76.60,81.90,85.952,88.934,92.825,98.165,105.497,111.578,115.664]
# caption chunk starts after the first
C={1:[3.26],2:[5.85],3:[7.74],4:[11.49],5:[14.15],6:[16.264],7:[19.533,21.0],8:[24.15,25.576,26.35],9:[29.551],10:[35.663,36.87],11:[40.4],12:[42.85,43.48,44.6],13:[48.0],14:[50.6],15:[53.81],16:[58.7,60.7],17:[64.441,65.85],18:[69.342,70.5],19:[73.4,75.0],20:[78.15,79.9,80.97],21:[83.35,84.6],22:[87.1],23:[90.7,91.95],24:[94.2,95.699,96.85],25:[101.635,103.6],26:[107.35,108.9],27:[112.95],28:[116.936]}
GAP={0:.3,5:.4,6:.35,9:.25,16:.3,19:.35,23:.35,25:.4,28:.3}   # extra breath before a new section
# (choreography second inside the shot, moment in the recording)
K={4:[(1.75,11.49)],7:[(3.0,19.533)],8:[(3.4,25.576)],9:[(1.7,29.551)],12:[(1.4,42.85),(2.9,43.48),(4.7,45.0)],13:[(1.2,48.0)],15:[(1.4,53.81)],17:[(2.75,64.441)],19:[(2.1,74.558)],20:[(2.3,78.15)],23:[(2.3,90.7)],24:[(1.7,94.2),(4.35,95.699)],25:[(1.6,100.833),(2.65,101.635)],26:[(1.6,107.35)],28:[(1.75,116.936)]}
n=len(B); off=0; TL=[]; toN=[]
for i in range(n):
    off+=GAP.get(i,0); s=B[i]; e=B[i+1] if i+1<n else len(x)/SR; w=x[int(s*SR):int(e*SR)].copy(); en=np.convolve(np.abs(w),np.ones(480)/480,'same'); on=np.where(en>.006)[0]; w=w[:min(len(w),on[-1]+3000)]
    k=int(.012*SR); w[:240]*=np.linspace(0,1,240); w[-k:]*=np.linspace(1,0,k)
    f=wave.open(f'{O}/{i:02d}.wav','wb'); f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(w*.7,-1,1)*32767).astype('<i2').tobytes()); f.close()
    toN.append(off); TL.append({'i':i,'t':round(s+off,3),'d':round(len(w)/SR,3),'tx':old[i]['tx'],'c':[round(q+off,3) for q in [s]+C.get(i,[])]})
A=[0]+[round(l['t']-.1,3) for l in TL[1:]]; D=round(TL[-1]['t']+TL[-1]['d']+1.6,3); A2=A+[D]; warp=[]; ks=[]
for i in range(n):
    L=A2[i+1]-A2[i]; R=RA[i+1]-RA[i]; p=[(0,0)]+[(m+toN[i]-A2[i],q) for q,m in K.get(i,[])]+[(L,R)]; ks.append([[round(v,4) for v in z] for z in p])
    sl=[(p[j+1][1]-p[j][1])/(p[j+1][0]-p[j][0]) for j in range(len(p)-1)]; print(i,'%.2fs (was %.2f)'%(L,R),'speed',['%.2f'%v for v in sl])
f=[P(*zip(*k)) for k in ks]; i=0
for fr in range(int(D*25)+2):
    t=fr/25
    while i+1<n and t>=A2[i+1]-1e-6: i+=1
    warp.append(round(float(f[i](min(t-A2[i],A2[i+1]-A2[i]))),4))
json.dump(TL,open('timeline.json','w'),ensure_ascii=False,indent=0); json.dump({'dur':D,'shots':A,'knots':ks},open('shots.json','w')); json.dump(warp,open('warp.json','w')); print('total',D)
