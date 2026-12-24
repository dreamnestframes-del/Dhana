# Maalai / 48 Days: grade, cut, voice, music, sounds, captions
import subprocess,os,sys,glob,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor as T
def ff(*a):subprocess.run(["ffmpeg","-y","-loglevel","error",*map(str,a)],check=True)
OUT="/home/user/Dhana/film/maalai/maalai-flow-final-v2.mp4"
W="colorbalance=rm=0.04:bm=-0.05:rh=0.04:bh=-0.06,eq=contrast=1.05:saturation=1.03"
N="colorbalance=bs=0.05:rs=-0.02:rh=0.03:bh=-0.04,eq=contrast=1.07:brightness=0.02:gamma=1.22:saturation=0.95,vignette=PI/6"
B="colorbalance=bs=0.05:bm=0.03,eq=contrast=1.06:saturation=0.85"
# id, frames, crop y (0..1 of spare height), grade, day card
S=[("01",120,0,N,0),("02",110,.6,N,0),("03",113,.35,W,0),("04",131,.7,W,0),("4b",167,0,W,0),("06",98,.25,B,1),("07",168,.05,W,12),("09",146,.3,W,30),("10",104,.5,W,48),("11",94,.5,W,0),("12",150,.05,W,0),("08",68,.6,W,0),("13",88,.1,W,0),("14",148,0,W,0)]
if os.path.exists("m2/pick.txt"):P=dict(l.split() for l in open("m2/pick.txt"))
else:P={}
os.makedirs("m2/f",exist_ok=True)
# Flow clips (upscaled in fl/) + Malar shots; one light grade each so they sit together
MG="eq=contrast=1.06:brightness=-0.02:saturation=0.86,vignette=PI/6"
MX={"14":"eq=contrast=1.03:saturation=0.62,colorbalance=rm=0.03:bm=-0.02,vignette=PI/6","02":"eq=gamma=1.12:contrast=1.04:saturation=0.86","03":"eq=gamma=1.08:contrast=1.03:saturation=0.84,vignette=PI/7"}
FG={"01":"eq=gamma=1.18:contrast=1.02","07":"eq=gamma=1.08","11":"eq=gamma=1.12","06":"null","12":"eq=gamma=1.08"}
FL={"01":["01"],"4b":["4b"],"04":["04"],"05":["05"],"06":["06"],"07":["07a","07b"],"08":["08"],"10":["10"],"11":["11"],"12":["12"]}
AU={"4b":("d",0,6.96),"03":("d",6.96,10),"09":("d",10,13.4),"01":("a",0,5),"07":("a",5,11.95),"08":("a",11.95,15),"04":("b",0,5.46),"05":("b",5.46,9.46),"06":("b",9.46,15),"10":("c",0,4.5),"11":("c",4.5,8.45),"12":("c",8.45,15)}
def one(s):
    k,n=s[:2];e=",fade=t=in:d=0.35" if k=="01" else ""
    if k in FL:
        x=FL[k];inp=[]
        for q in x:inp+=["-i",f"fl/{q}_bf.mp4"]
        ff(*inp,"-filter_complex","".join(f"[{i}:v]" for i in range(len(x)))+f"concat=n={len(x)},{FG.get(k,'null')},tpad=stop_mode=clone:stop=8,trim=end_frame={n},setpts=N/24/TB,noise=alls=4:allf=t{e},format=yuv420p[v]","-map","[v]","-r",24,"-c:v","libx264","-crf",13,"-preset","fast",f"fl/f/{k}.mp4")
    elif k=="14":ff("-i","m2/v14_7.mp4","-vf",f"trim=start_frame=8,setpts={n/113:.4f}*(PTS-STARTPTS),minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,crop=iw:trunc(iw*0.4297/2)*2:0:(ih-oh)*0.35,scale=1920:824:flags=lanczos,unsharp=5:5:0.6,{W},{MX['14']},noise=alls=4:allf=t,tpad=stop_mode=clone:stop=12,trim=end_frame={n},setpts=N/24/TB,fade=t=out:st={n/24-.7:.2f}:d=0.7,format=yuv420p","-r",24,"-c:v","libx264","-crf",13,"-preset","fast","fl/f/14.mp4")
    elif k=="03":ff("-i","fl/03_bf.mp4","-vf",f"setpts={n/73:.4f}*PTS,minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,eq=gamma=1.06,tpad=stop_mode=clone:stop=12,trim=end_frame={n},setpts=N/24/TB,noise=alls=4:allf=t,format=yuv420p","-r",24,"-c:v","libx264","-crf",13,"-preset","fast","fl/f/03.mp4")
    elif k=="09":ff("-i","fl/09a_bf.mp4","-i","m2/f/09.mp4","-filter_complex",f"[0:v]trim=end_frame=74,noise=alls=4:allf=t,setpts=N/24/TB[a];[1:v]trim=start_frame=40,setpts=PTS-STARTPTS,{MG}[b];[a][b]concat=n=2,tpad=stop_mode=clone:stop=8,trim=end_frame={n},format=yuv420p[v]","-map","[v]","-r",24,"-c:v","libx264","-crf",13,"-preset","fast","fl/f/09.mp4")
    else:ff("-i",f"m2/f/{k}.mp4","-vf",MX.get(k,MG)+",format=yuv420p","-r",24,"-c:v","libx264","-crf",13,"-preset","fast",f"fl/f/{k}.mp4")
AM={"4b":"04","03":"02","09":"13"}  # ambience under the new shots
def snd(s):
    k,n=s[:2]
    if k in AU:
        c,a,b=AU[k]
        ff("-ss",a,"-to",b,"-i",f"fl/{c}.mp4","-i",f"m2/s{AM.get(k,k)}.wav","-filter_complex","[0:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=60,acompressor=threshold=-35dB:ratio=3:attack=5:release=120:makeup=4,loudnorm=I=-22:TP=-4:LRA=11,aresample=48000[a];[1:a]loudnorm=I=-22:TP=-4,aresample=48000,aformat=channel_layouts=stereo,volume=0.35[b];[a][b]amix=2:duration=longest:normalize=0[o]","-map","[o]","-t",n/24+.5,f"fl/f/s{k}.wav")
    else:ff("-i",f"m2/s{k}.wav",f"fl/f/s{k}.wav")
if"skip" not in sys.argv:
    with T(3) as t:list(t.map(one,[x for x in S if len(sys.argv)<2 or x[0] in sys.argv]))
for s in S:snd(s)
E_=112
ff("-f","lavfi","-i","color=black:s=1920x824:r=24","-loop",1,"-r",24,"-i","m2/title.png","-loop",1,"-r",24,"-i","m2/film.png","-filter_complex","[1]format=rgba,fade=t=in:st=0.2:d=0.7:alpha=1,fade=t=out:st=4:d=0.55:alpha=1[a];[2]format=rgba,fade=t=in:st=1:d=0.8:alpha=1,fade=t=out:st=4:d=0.55:alpha=1[b];[0][a]overlay=format=auto[x];[x][b]overlay=format=auto,noise=alls=3:allf=t,format=yuv420p[v]","-map","[v]","-frames:v",E_,"-c:v","libx264","-crf",14,"fl/f/end.mp4")
st={};t=0
for s in S:st[s[0]]=t/24;t+=s[1]
end=t/24;tot=end+E_/24;L={s[0]:s[1]/24 for s in S};print("total",round(tot,2),{k:round(v,2) for k,v in st.items()})
open("fl/f/l.txt","w").write("".join(f"file '{k}.mp4'\n" for k in list(st)+["end"]))
# narration: source in/out, shot, offset
V=[(0,4.46,"01",.4),(5.0,8.68,"02",.4),(9.2,12.98,"03",.45),("g",0,"04",.12),(18.7,20.43,"4b",3.9),(20.83,23.49,"06",.8),(23.79,27.06,"07",.4),(27.46,30.05,"07",4.1),(30.33,33.96,"09",.5),(34.18,36.31,"10",1.0),(36.55,38.87,"11",.8),(39.12,42.52,"12",.4),(42.8,44.55,"12",4.2),(44.76,45.98,"08",.7),(46.17,48.4,"13",.7),(48.64,52.95,"14",.8)]
sr=48000;n=int(tot*sr);nar,_=sf.read("m2/nar.wav");v=np.zeros(n)
gu,_=sf.read("fl/guru.wav");gu=np.concatenate([gu[int(.12*sr):int(1.85*sr)],gu[int(2.12*sr):int(5.6*sr)]])
rms=lambda x:np.sqrt((x[np.abs(x)>.01]**2).mean());gu*=rms(nar[int(13.38*sr):int(18.35*sr)])/rms(gu)
g0=len(nar)/sr;nar=np.concatenate([nar,gu]);V=[(g0,g0+len(gu)/sr,k,o) if a=="g" else (a,b,k,o) for a,b,k,o in V]
Q=[(a,b,st[k]+o) for a,b,k,o in V]
for a,b,x in Q:
    g=nar[int(a*sr):int(b*sr)].copy();r=int(.03*sr);g[:r]*=np.linspace(0,1,r);g[-r:]*=np.linspace(1,0,r);i=int(x*sr);v[i:i+len(g)]+=g[:n-i]
sf.write("fl/f/v0.wav",v,sr);ff("-i","fl/f/v0.wav","-af","highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=160,loudnorm=I=-16:TP=-2:LRA=11,aresample=48000,pan=stereo|c0=c0|c1=c0","fl/f/voice.wav")
M=[("N1",0,0,st["04"]+.5,1),("N2",4.0,st["04"]-.4,st["11"]+.4,.95)]
d=tot-st["11"]+.5;n3,r3=sf.read("m2/N3.wav");e3=np.sqrt(np.convolve(n3.mean(1)**2,np.ones(4800)/4800,"same")[::4800]);nl=np.where(e3>10**(-42/20))[0].max()/10;print("music ends",nl);M.append(("N3",max(0,nl-d+.2),st["11"]-.5,tot,1))
inp=[];f="";lab=""
for i,(m,off,a,b,g) in enumerate(M):
    d=b-a;fo=1.6 if m=="N3" else 1;inp+=["-ss",f"{off:.3f}","-t",f"{d:.3f}","-i",f"m2/{m}.wav"]
    f+=f"[{i}:a]dynaudnorm=f=400:g=21:m=6:p=0.7,loudnorm=I=-18:TP=-2,aresample=48000,aformat=channel_layouts=stereo,volume={g},afade=t=in:d=0.8,afade=t=out:st={d-fo:.3f}:d={fo},adelay={int(a*1000)}:all=1[m{i}];";lab+=f"[m{i}]"
Z={"01":.7,"02":.75,"03":.7,"04":.8,"4b":.9,"05":.9,"06":1.1,"07":.8,"09":.95,"10":.9,"11":.8,"12":.7,"08":1,"13":.8,"14":.9}
for j,s in enumerate(S):
    i=j+len(M);k=s[0];d=L[k];inp+=["-i",f"fl/f/s{k}.wav"]
    f+=f"[{i}:a]loudnorm=I=-21:TP=-3,aresample=48000,aformat=channel_layouts=stereo,atrim=0:{d+.4:.3f},afade=t=in:d=0.08,afade=t=out:st={d-.2:.3f}:d=0.6,volume={Z[k]},adelay={int(st[k]*1000)}:all=1[s{j}];";lab+=f"[s{j}]"
ff(*inp,"-filter_complex",f+f"{lab}amix={len(M)+len(S)}:duration=longest:normalize=0,apad,atrim=0:{tot},alimiter=limit=0.8:level=0[a]","-map","[a]","fl/f/a.wav")
ff("-i","fl/f/a.wav","-i","fl/f/voice.wav","-filter_complex","[0:a]volume=0.8[b];[b][1:a]sidechaincompress=threshold=0.02:ratio=5:attack=120:release=700:knee=4[d]","-map","[d]","-c:a","pcm_f32le","fl/f/bed.wav")
bed,_=sf.read("fl/f/bed.wav");vo,_=sf.read("fl/f/voice.wav");m=min(len(bed),len(vo));t0=np.arange(int(tot*100)+1)/100;g=np.ones(len(t0))
for a,b,x in Q:g[(t0>x-.3)&(t0<x+b-a+.2)]=0
k=np.hanning(51);k/=k.sum();g=np.convolve(np.pad(g,25,"edge"),k,"valid")
sf.write("fl/f/raw.wav",bed[:m]*(10**(np.interp(np.arange(m)/sr,t0,g)*4.5/20))[:,None]+vo[:m],sr,subtype="FLOAT")
ff("-i","fl/f/raw.wav","-af","alimiter=limit=0.82:attack=5:release=80:level=0","-ar",48000,"fl/f/mix.wav")
C=[(k,"c"+k,1.25 if k=="01" else .2,L[k]-.08) for k in st if k not in("07","12","4b","05","04")]+[("04","c04a",.1,1.85),("04","c04b",1.88,L["04"]-.05),("4b","c05",3.6,L["4b"]-.08)]+[("07","c07a",.2,3.85),("07","c07b",4.0,L["07"]-.08),("12","c12a",.2,4.0),("12","c12b",4.12,L["12"]-.08)]+[(s[0],f"d{s[4]}",.15,L[s[0]]-.08) for s in S if s[4]]
inp=["-f","concat","-i","fl/f/l.txt","-i","fl/f/mix.wav"];f="";p="0:v"
for i,(k,c,a,b) in enumerate(C):
    inp+=["-loop",1,"-r",24,"-t",f"{b-a:.2f}","-i",f"m2/{c}.png"]
    f+=f"[{i+2}:v]format=rgba,fade=t=in:d=0.2:alpha=1,fade=t=out:st={b-a-.18:.2f}:d=0.18:alpha=1,setpts=PTS+{st[k]+a:.3f}/TB[c{i}];[{p}][c{i}]overlay=eof_action=pass:format=auto[o{i}];";p=f"o{i}"
ff(*inp,"-filter_complex",f+f"[{p}]format=yuv420p[v]","-map","[v]","-map","1:a","-c:v","libx264","-crf",21,"-preset","fast","-c:a","aac","-b:a","192k","-t",tot,"-movflags","+faststart",OUT)
e=[x+b-a for a,b,x in Q];print("gaps",[round(Q[i+1][2]-e[i],1) for i in range(len(Q)-1)],"past cut",[(V[i][2],round(e[i]-st[V[i][2]]-L[V[i][2]],2)) for i in range(len(Q)) if e[i]>st[V[i][2]]+L[V[i][2]]-.1])
