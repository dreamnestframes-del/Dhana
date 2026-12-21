import subprocess, numpy as np, os, json
D='/tmp/claude-0/s/375827817241/scratchpad'; B=D+'/build'
FPS=24; SR=48000
NARR='/root/.claude/uploads/2ae65784-2869-5ff2-beea-cd4dd7dd1321/dab139e7-ElevenLabs_2026-12-21T07_47_42_Dhana1_ivc_s50_sim75_v4.mp3'
# (clip, src_start, src_end, out_dur)
P=[(1,0.6,4.6,4.0),(1,11.0,14.6,3.6),(2,9.0,12.0,3.0),(2,7.0,9.0,2.0),(2,3.0,5.4,2.4),
   (3,2.0,12.0,10.0),(4,0.0,5.6,10.18),(4,5.6,13.42,7.82),(5,0.5,2.5,2.0),(5,5.0,9.3,4.3),
   (6,0.0,15.04,15.04),(7,0.0,3.43,3.43),(5,2.5,4.96,2.46),(8,0.0,1.9,2.75),(7,11.77,15.04,3.27),
   (5,11.4,13.29,1.89),(7,3.975,11.775,7.8),(8,1.9,11.0,9.1),(8,11.0,15.04,8.56)]
# speech in clip audio to keep out of the SFX bed
MUTE={2:[(5.9,7.2),(9.4,11.4)],7:[(0.1,2.7),(6.4,8.2),(8.75,11.95)]}
WORD=(7,8.75,11.85)   # "நான்தான் நீ" from clip 7
def run(c): subprocess.run(c,check=True)
# ---- video pieces, frame-exact
t=0.0; f0=0; segs=[]; word_at=None
for i,(c,s,e,od) in enumerate(P):
    f1=round((t+od)*FPS); n=f1-f0; sp=(e-s)/od
    vf=f"setpts=(PTS-STARTPTS)/{sp:.6f}"
    if sp<0.97: vf+=f",minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
    vf+=f",fps={FPS},scale=1080:1920:flags=lanczos,unsharp=5:5:0.6,setsar=1,format=yuv420p,tpad=stop_mode=clone:stop=6"
    out=f"{B}/p{i:02d}.mp4"
    run(['ffmpeg','-v','error','-y','-ss',f'{s}','-i',f'{D}/v{c}.mp4','-an','-vf',vf,'-frames:v',str(n),
         '-c:v','libx264','-preset','medium','-crf','14','-r',str(FPS),out])
    got=int(subprocess.run(['ffprobe','-v','error','-count_frames','-select_streams','v','-show_entries','stream=nb_read_frames','-of','csv=p=0',out],capture_output=True,text=True).stdout)
    assert got==n,(i,got,n)
    segs.append((c,s,sp,f0/FPS,n/FPS))
    if c==WORD[0] and s<=WORD[1]<=e: word_at=f0/FPS+(WORD[1]-s)/sp
    print(i,c,s,e,f'out {f0/FPS:.3f}-{f1/FPS:.3f} n={n} speed={sp:.3f}',flush=True)
    t+=od; f0=f1
T=f0/FPS
open(f'{B}/list.txt','w').write(''.join(f"file 'p{i:02d}.mp4'\n" for i in range(len(P))))
run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',f'{B}/list.txt','-c','copy',f'{B}/video.mp4'])
# ---- audio
def dec(f):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-vn','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True)
    return np.frombuffer(r.stdout,np.float32).copy()
clip={c:dec(f'{D}/v{c}.mp4') for c in range(1,9)}
ramp=int(0.04*SR)
for c,rs in MUTE.items():
    g=np.ones(len(clip[c]),np.float32)
    for a,b in rs:
        ia,ib=int(a*SR),int(b*SR); g[ia:ib]=0
        g[max(0,ia-ramp):ia]=np.minimum(g[max(0,ia-ramp):ia],np.linspace(1,0,ia-max(0,ia-ramp)))
        g[ib:ib+ramp]=np.minimum(g[ib:ib+ramp],np.linspace(0,1,len(g[ib:ib+ramp])))
    clip[c+100]=clip[c]*g
N=int(round(T*SR))
bed=np.zeros(N,np.float32); xf=int(0.015*SR)
for c,s,sp,o,od in segs:
    src=clip.get(c+100,clip[c]); L=int(round(od*SR)); a=int(s*SR)
    if a+L>len(src): a=max(0,len(src)-L)   # slowed tail: take the last od seconds of the clip
    seg=src[a:a+L].copy()
    if len(seg)<L: seg=np.pad(seg,(0,L-len(seg)))
    seg[:xf]*=np.linspace(0,1,xf); seg[-xf:]*=np.linspace(1,0,xf)
    i=int(round(o*SR)); bed[i:i+L]+=seg[:N-i]
narr=dec(NARR); nar=np.zeros(N,np.float32); nar[:min(N,len(narr))]=narr[:N]
w=clip[WORD[0]][int(WORD[1]*SR):int(WORD[2]*SR)].copy(); w[:ramp]*=np.linspace(0,1,ramp); w[-ramp:]*=np.linspace(1,0,ramp)
rms=lambda x:np.sqrt(np.mean(x[np.abs(x)>0.02]**2))
w*=rms(narr)/rms(w)          # match narration loudness
wi=int(round(word_at*SR)); word=np.zeros(N,np.float32); word[wi:wi+len(w)]=w[:N-wi]
# duck the bed under any voice (narration or kept clip voice)
v=np.abs(nar)+np.abs(word); win=int(0.05*SR)
env=np.convolve(v,np.ones(win)/win,'same'); speak=(env>0.01).astype(np.float32)
k=int(0.25*SR); speak=np.convolve(speak,np.ones(k)/k,'same').clip(0,1)
duck=1-0.80*speak            # ~ -14 dB under voice, full SFX in pauses
mix=nar+word+0.55*bed*duck
mix/=max(1.0,np.abs(mix).max()/0.95)
mix.astype(np.float32).tofile(f'{B}/mix.f32')
run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','1','-i',f'{B}/mix.f32',
     '-af','loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000','-ac','2','-c:a','pcm_s16le',f'{B}/mix.wav'])
json.dump({'T':T,'word_at':word_at,'segs':segs},open(f'{B}/plan.json','w'),indent=1)
print('T',T,'word_at',word_at)
