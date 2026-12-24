# Tighter cut: shorter shots, hard cuts, narration close to each cut
import sys,subprocess,os,numpy as np,soundfile as sf
sys.argv=["x"]
exec(open("final_clean.py").read().split("if __name__")[0])
n=dict(zip("01 02 03 04 05a 05b 06a 06b 07 08 09 10 11 12".split(),[168,120,96,110,70,89,53,58,100,103,115,144,120,110]))
OUT="/home/user/Dhana/film/paanai-final-short.mp4";END=200
os.makedirs("fin2",exist_ok=True)
src=open("final_clean.py").read().split("if __name__")[0].replace('if k=="10":','if False:').replace("fin/","fin2/")
exec(src[src.index("def one("):])
S2=[(k,s,v,n[k],"i" if k=="01" else "") for k,s,v,_,_ in S]
list(map(one,[s for s in S2 if not os.path.exists(f"fin2/{s[0]}.mp4")]))
if not os.path.exists("fin2/end.mp4"):ff("-loop",1,"-t",9,"-r",24,"-i","fin2/last.png","-loop",1,"-t",9,"-r",24,"-i","card_quote.png","-loop",1,"-t",9,"-r",24,"-i","card_title2.png","-loop",1,"-t",9,"-r",24,"-i","card_film.png","-filter_complex","[0:v]format=yuv420p,split[p][q];[q]gblur=18,eq=brightness=-0.28:contrast=0.75[d];[p][d]xfade=fade:duration=0.7:offset=0,fade=t=out:st=3.6:d=0.5[bg];[1:v]format=rgba,fade=t=in:st=0.4:d=0.4:alpha=1,fade=t=out:st=3.5:d=0.5:alpha=1[a];[2:v]format=rgba,fade=t=in:st=4:d=0.6:alpha=1,fade=t=out:st=7.7:d=0.55:alpha=1[b];[3:v]format=rgba,fade=t=in:st=4.7:d=0.8:alpha=1,fade=t=out:st=7.7:d=0.55:alpha=1[c];[bg][a]overlay=format=auto[x];[x][b]overlay=format=auto[y];[y][c]overlay=format=auto,noise=alls=3:allf=t,format=yuv420p[v]","-map","[v]","-frames:v",END,"-r",24,"-c:v","libx264","-crf",14,"-preset","fast","fin2/end.mp4")
st={};t=0
for s in S2:st[s[0]]=t/24;t+=s[3]
end=t/24;tot=end+END/24;st["end"]=end;print("total",tot,{k:round(v,2) for k,v in st.items()})
open("fin2/l.txt","w").write("".join(f"file '{k}.mp4'\n" for k in st))
# audio beds
M=[("musA1",8.8,0,st["02"]+.4,1),("musD1",6.8,st["02"]-.4,st["05a"]+.3,.85),("musE2",0,st["05a"]-.1,st["06a"]+.3,.9),("musB",3.2,st["06a"]-.2,st["08"]+.4,.8),("musE1",10,st["08"]-.4,st["09"]+.2,.9),("musC",40.3-(tot-st["09"]+.4),st["09"]-.4,tot,1)]
V=dict(zip(n,[.8,.7,.8,.9,.8,.8,.8,.8,1.3,.9,.9,.7,.8,.8]));inp=[];f="";lab=""
for i,(m,off,a,b,v) in enumerate(M):
    d=b-a;fo=1.3 if m=="musC" else .8;inp+=["-ss",f"{off:.3f}","-t",f"{d:.3f}","-i",m+".wav"]
    f+=f"[{i}:a]loudnorm=I=-18:TP=-2,aresample=48000,aformat=channel_layouts=stereo,volume={v},afade=t=in:d=0.6,afade=t=out:st={d-fo:.3f}:d={fo},adelay={int(a*1000)}:all=1[m{i}];";lab+=f"[m{i}]"
for j,s in enumerate(S2):
    i=j+len(M);k=s[0];d=s[3]/24;x=2 if k=="12" else 0;inp+=["-i",f"sfx{k}.wav"]
    f+=f"[{i}:a]loudnorm=I=-21:TP=-3,aresample=48000,aformat=channel_layouts=stereo,atrim=0:{d+x+.25:.3f},afade=t=in:d=0.12,afade=t=out:st={d+x-.35:.3f}:d=0.55,volume={V[k]},adelay={int(st[k]*1000)}:all=1[s{j}];";lab+=f"[s{j}]"
ff(*inp,"-filter_complex",f+f"{lab}amix={len(M)+len(S2)}:duration=longest:normalize=0,apad,atrim=0:{tot},alimiter=limit=0.8:level=0[a]","-map","[a]","fin2/a.wav")
# narration: source in/out, shot, offset inside shot
N=[(0,6.1,"01",.6),(6.3,10.15,"02",.4),(10.3,12.5,"03",.7),(12.65,15.85,"04",.5),(16.03,17.85,"05a",.5),(18,20.98,"05b",.3),(21.2,22.27,"06a",.5),(22.35,23.4,"06b",.6),(23.57,25.25,"07",1.1),(25.4,28.4,"08",.5),(28.5,31.05,"09",.8),(31.15,32.9,"10",.35),(33,35.87,"10",2.5),(35.97,39.5,"11",.6),(39.55,41.95,"12",.9),(42.1,44.43,"end",.7)]
N=[(a,b,st[k]+o) for a,b,k,o in N];f="";l=""
for i,(a,b,x) in enumerate(N):
    f+=f"[0:a]atrim={a}:{b},asetpts=N/SR/TB,afade=t=in:d=0.04,afade=t=out:st={b-a-.08:.2f}:d=0.08,adelay={int(x*1000)}:all=1[n{i}];";l+=f"[n{i}]"
f+=f"{l}amix={len(N)}:duration=longest:normalize=0,highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=160,loudnorm=I=-16:TP=-2:LRA=11,aresample=48000,apad,atrim=0:{tot},pan=stereo|c0=c0|c1=c0[v]"
ff("-i","nar48.wav","-filter_complex",f,"-map","[v]","fin2/voice.wav")
ff("-i","fin2/a.wav","-i","fin2/voice.wav","-filter_complex","[0:a]volume=0.8[b];[b][1:a]sidechaincompress=threshold=0.02:ratio=5:attack=120:release=700:knee=4[d]","-map","[d]","-c:a","pcm_f32le","fin2/bed.wav")
bed,r=sf.read("fin2/bed.wav");v,_=sf.read("fin2/voice.wav");m=min(len(bed),len(v));t0=np.arange(int(tot*100)+1)/100;g=np.ones(len(t0))
for a,b,x in N:g[(t0>x-.3)&(t0<x+b-a+.2)]=0
k=np.hanning(51);k/=k.sum();g=np.convolve(np.pad(g,25,"edge"),k,"valid")
sf.write("fin2/raw.wav",bed[:m]*(10**(np.interp(np.arange(m)/r,t0,g)*4.5/20))[:,None]+v[:m],r,subtype="FLOAT")
ff("-i","fin2/raw.wav","-af","volume=-0.4dB,alimiter=limit=0.82:attack=5:release=80:level=0","-ar",48000,"fin2/mix.wav")
# captions
C_=[(k,.2,None) for k in list(n)[:11]]+[("10",.2,2.35),("10",2.45,None),("11",.2,None),("12",.3,None)]
inp=["-f","concat","-i","fin2/l.txt","-i","fin2/mix.wav"];f="";v="0:v"
for i,(k,a,b) in enumerate(C_):
    x=st[k]+a;y=st[k]+(b or n[k]/24-.08);d=y-x;inp+=["-loop",1,"-r",24,"-t",f"{d:.2f}","-i",f"card_st{i:02d}.png"]
    f+=f"[{i+2}:v]format=rgba,fade=t=in:d=0.2:alpha=1,fade=t=out:st={d-.18:.2f}:d=0.18:alpha=1,setpts=PTS+{x:.3f}/TB[c{i}];[{v}][c{i}]overlay=eof_action=pass:format=auto[o{i}];";v=f"o{i}"
ff(*inp,"-filter_complex",f+f"[{v}]format=yuv420p[v]","-map","[v]","-map","1:a","-c:v","libx264","-crf",22,"-preset","fast","-c:a","aac","-b:a","192k","-t",tot,"-movflags","+faststart",OUT)
e=[x+b-a for a,b,x in N];print("voice gaps",[round(N[i+1][2]-e[i],1) for i in range(len(N)-1)])
print("captions ms",[(k,round((b or n[k]/24)-a,1)) for k,a,b in C_])
