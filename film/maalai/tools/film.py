# Maalai / 48 Days: grade, cut, voice, music, sounds, captions
import subprocess,os,sys,glob,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor as T
def ff(*a):subprocess.run(["ffmpeg","-y","-loglevel","error",*map(str,a)],check=True)
OUT="/home/user/Dhana/film/maalai/maalai-final.mp4"
W="colorbalance=rm=0.04:bm=-0.05:rh=0.04:bh=-0.06,eq=contrast=1.05:saturation=1.03"
N="colorbalance=bs=0.05:rs=-0.02:rh=0.03:bh=-0.04,eq=contrast=1.07:brightness=0.02:gamma=1.22:saturation=0.95,vignette=PI/6"
B="colorbalance=bs=0.05:bm=0.03,eq=contrast=1.06:saturation=0.85"
# id, frames, crop y (0..1 of spare height), grade, day card
S=[("01",120,0,N,0),("02",110,.6,N,0),("03",113,.35,W,0),("04",132,.7,W,0),("05",98,0,W,0),("06",98,.25,B,1),("07",168,.05,W,12),("09",112,.3,W,30),("10",104,.5,W,48),("11",94,.5,W,0),("12",150,.05,W,0),("08",68,.6,W,0),("13",88,.1,W,0),("14",148,0,W,0)]
if os.path.exists("m2/pick.txt"):P=dict(l.split() for l in open("m2/pick.txt"))
else:P={}
os.makedirs("m2/f",exist_ok=True)
TR={"04":15,"14":10,"7w":12}  # skip the quick settling move at the start of a clip
PC={"03":(62,"after"),"09":(72,"before"),"07":(98,"after")}  # frames with the face; the rest is a close-up of the pot
def push(k,n):
    import cv2
    im=cv2.imread(f"m2/ok/{k}.png").astype(np.float32);H,Wd=im.shape[:2];w,h=1920,824
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{w}x{h}","-r","24","-i","-","-vf",W+",unsharp=5:5:0.6,noise=alls=4:allf=t,format=yuv420p","-c:v","libx264","-crf","14","-preset","fast",f"m2/f/{k}.mp4"],stdin=subprocess.PIPE)
    for i in range(n):
        z=1-.07*i/n;q=w/(Wd*z);M=np.float32([[q,0,-.5*Wd*(1-z)*q],[0,q,-.45*(H-h/q)*q]])
        p.stdin.write(np.clip(cv2.warpAffine(im,M,(w,h),flags=cv2.INTER_CUBIC),0,255).astype(np.uint8).tobytes())
    p.stdin.close();p.wait()
def one(s):
    k,n,y,g,d=s
    if k in PC:
        a,o=PC[k];base((k+"_a",a,y,g,d))
        if k=="07":base(("7w_",n-a,.55,g,d),"m2/f/07p.mp4")
        else:push(k+"p",n-a)
        z=[k+"_a",k+"p"];z=z if o=="after" else z[::-1]
        ff("-i",f"m2/f/{z[0]}.mp4","-i",f"m2/f/{z[1]}.mp4","-filter_complex","[0:v][1:v]concat=n=2,format=yuv420p[v]","-map","[v]","-r",24,"-c:v","libx264","-crf",14,"-preset","fast",f"m2/f/{k}.mp4")
    else:base(s)
def base(s,to=None):
    k,n,y,g,d=s;k0=k[:2];tr=TR.get(k0,0);src=f"m2/v{k0}_{P.get(k0,5)}.mp4";c=float(subprocess.check_output(["ffprobe","-v","error","-count_frames","-select_streams","v","-show_entries","stream=nb_read_frames","-of","csv=p=0",src]).decode().strip().strip(","))-tr
    v=f"setpts={n/c:.4f}*PTS,minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1," if n>c else ""
    v=f"trim=start_frame={tr},setpts=PTS-STARTPTS,"+v+f"crop=iw:trunc(iw*0.4297/2)*2:0:(ih-oh)*{y},scale=1920:824:flags=lanczos,unsharp=5:5:0.5,{g},noise=alls=4:allf=t,tpad=stop_mode=clone:stop=30,trim=end_frame={n},setpts=N/24/TB"
    if k=="01":v+=",fade=t=in:d=0.6"
    if k=="14":v+=f",fade=t=out:st={n/24-.7:.2f}:d=0.7"
    ff("-i",src,"-vf",v+",format=yuv420p","-an","-frames:v",n,"-r",24,"-c:v","libx264","-crf",14,"-preset","fast",to or f"m2/f/{k}.mp4")
if"skip" not in sys.argv:
    with T(3) as t:list(t.map(one,[s for s in S if not [a for a in sys.argv[1:] if a!="skip"] or s[0] in sys.argv]))
E_=112
ff("-f","lavfi","-i","color=black:s=1920x824:r=24","-loop",1,"-r",24,"-i","m2/title.png","-loop",1,"-r",24,"-i","m2/film.png","-filter_complex","[1]format=rgba,fade=t=in:st=0.2:d=0.7:alpha=1,fade=t=out:st=4:d=0.55:alpha=1[a];[2]format=rgba,fade=t=in:st=1:d=0.8:alpha=1,fade=t=out:st=4:d=0.55:alpha=1[b];[0][a]overlay=format=auto[x];[x][b]overlay=format=auto,noise=alls=3:allf=t,format=yuv420p[v]","-map","[v]","-frames:v",E_,"-c:v","libx264","-crf",14,"m2/f/end.mp4")
st={};t=0
for s in S:st[s[0]]=t/24;t+=s[1]
end=t/24;tot=end+E_/24;L={s[0]:s[1]/24 for s in S};print("total",round(tot,2),{k:round(v,2) for k,v in st.items()})
open("m2/f/l.txt","w").write("".join(f"file '{k}.mp4'\n" for k in list(st)+["end"]))
# narration: source in/out, shot, offset
V=[(0,4.46,"01",.4),(5.0,8.68,"02",.4),(9.2,12.98,"03",.45),(13.38,18.35,"04",.3),(18.7,20.43,"05",.9),(20.83,23.49,"06",.8),(23.79,27.06,"07",.4),(27.46,30.05,"07",4.1),(30.33,33.96,"09",.5),(34.18,36.31,"10",1.0),(36.55,38.87,"11",.8),(39.12,42.52,"12",.4),(42.8,44.55,"12",4.2),(44.76,45.98,"08",.7),(46.17,48.4,"13",.7),(48.64,52.95,"14",.8)]
Q=[(a,b,st[k]+o) for a,b,k,o in V];sr=48000;n=int(tot*sr)
nar,_=sf.read("m2/nar.wav");v=np.zeros(n)
for a,b,x in Q:
    g=nar[int(a*sr):int(b*sr)].copy();r=int(.03*sr);g[:r]*=np.linspace(0,1,r);g[-r:]*=np.linspace(1,0,r);i=int(x*sr);v[i:i+len(g)]+=g[:n-i]
sf.write("m2/f/v0.wav",v,sr);ff("-i","m2/f/v0.wav","-af","highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=160,loudnorm=I=-16:TP=-2:LRA=11,aresample=48000,pan=stereo|c0=c0|c1=c0","m2/f/voice.wav")
M=[("N1",0,0,st["04"]+.5,1),("N2",5.5,st["04"]-.4,st["11"]+.4,.95)]
d=tot-st["11"]+.5;n3,r3=sf.read("m2/N3.wav");e3=np.sqrt(np.convolve(n3.mean(1)**2,np.ones(4800)/4800,"same")[::4800]);nl=np.where(e3>10**(-42/20))[0].max()/10;print("music ends",nl);M.append(("N3",max(0,nl-d+.2),st["11"]-.5,tot,1))
inp=[];f="";lab=""
for i,(m,off,a,b,g) in enumerate(M):
    d=b-a;fo=1.6 if m=="N3" else 1;inp+=["-ss",f"{off:.3f}","-t",f"{d:.3f}","-i",f"m2/{m}.wav"]
    f+=f"[{i}:a]dynaudnorm=f=400:g=21:m=6:p=0.7,loudnorm=I=-18:TP=-2,aresample=48000,aformat=channel_layouts=stereo,volume={g},afade=t=in:d=0.8,afade=t=out:st={d-fo:.3f}:d={fo},adelay={int(a*1000)}:all=1[m{i}];";lab+=f"[m{i}]"
Z=dict(zip([s[0] for s in S],[.7,.75,.6,.8,.9,1.1,.8,.8,.9,.8,.7,1,.8,.9]))
for j,s in enumerate(S):
    i=j+len(M);k=s[0];d=L[k];inp+=["-i",f"m2/s{k}.wav"]
    f+=f"[{i}:a]loudnorm=I=-21:TP=-3,aresample=48000,aformat=channel_layouts=stereo,atrim=0:{d+.4:.3f},afade=t=in:d=0.08,afade=t=out:st={d-.2:.3f}:d=0.6,volume={Z[k]},adelay={int(st[k]*1000)}:all=1[s{j}];";lab+=f"[s{j}]"
ff(*inp,"-filter_complex",f+f"{lab}amix={len(M)+len(S)}:duration=longest:normalize=0,apad,atrim=0:{tot},alimiter=limit=0.8:level=0[a]","-map","[a]","m2/f/a.wav")
ff("-i","m2/f/a.wav","-i","m2/f/voice.wav","-filter_complex","[0:a]volume=0.8[b];[b][1:a]sidechaincompress=threshold=0.02:ratio=5:attack=120:release=700:knee=4[d]","-map","[d]","-c:a","pcm_f32le","m2/f/bed.wav")
bed,_=sf.read("m2/f/bed.wav");vo,_=sf.read("m2/f/voice.wav");m=min(len(bed),len(vo));t0=np.arange(int(tot*100)+1)/100;g=np.ones(len(t0))
for a,b,x in Q:g[(t0>x-.3)&(t0<x+b-a+.2)]=0
k=np.hanning(51);k/=k.sum();g=np.convolve(np.pad(g,25,"edge"),k,"valid")
sf.write("m2/f/raw.wav",bed[:m]*(10**(np.interp(np.arange(m)/sr,t0,g)*4.5/20))[:,None]+vo[:m],sr,subtype="FLOAT")
ff("-i","m2/f/raw.wav","-af","alimiter=limit=0.82:attack=5:release=80:level=0","-ar",48000,"m2/f/mix.wav")
C=[(k,"c"+k,.2,L[k]-.08) for k in st if k not in("07","12")]+[("07","c07a",.2,3.85),("07","c07b",4.0,L["07"]-.08),("12","c12a",.2,4.0),("12","c12b",4.12,L["12"]-.08)]+[(s[0],f"d{s[4]}",.15,L[s[0]]-.08) for s in S if s[4]]
inp=["-f","concat","-i","m2/f/l.txt","-i","m2/f/mix.wav"];f="";p="0:v"
for i,(k,c,a,b) in enumerate(C):
    inp+=["-loop",1,"-r",24,"-t",f"{b-a:.2f}","-i",f"m2/{c}.png"]
    f+=f"[{i+2}:v]format=rgba,fade=t=in:d=0.2:alpha=1,fade=t=out:st={b-a-.18:.2f}:d=0.18:alpha=1,setpts=PTS+{st[k]+a:.3f}/TB[c{i}];[{p}][c{i}]overlay=eof_action=pass:format=auto[o{i}];";p=f"o{i}"
ff(*inp,"-filter_complex",f+f"[{p}]format=yuv420p[v]","-map","[v]","-map","1:a","-c:v","libx264","-crf",21,"-preset","fast","-c:a","aac","-b:a","192k","-t",tot,"-movflags","+faststart",OUT)
e=[x+b-a for a,b,x in Q];print("gaps",[round(Q[i+1][2]-e[i],1) for i in range(len(Q)-1)],"past cut",[(V[i][2],round(e[i]-st[V[i][2]]-L[V[i][2]],2)) for i in range(len(Q)) if e[i]>st[V[i][2]]+L[V[i][2]]-.1])
