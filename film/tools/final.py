import subprocess,os
from concurrent.futures import ThreadPoolExecutor as T
import sys
ONLY=sys.argv[1:]
def ff(*a):subprocess.run(["ffmpeg","-y","-loglevel","error",*map(str,a)],check=True)
G=lambda c="",n=4:f"colorbalance=rm=0.05:bm=-0.07:rh=0.05:bh=-0.09,eq=contrast=1.04:saturation=1.05{c},noise=alls={n}:allf=t,format=yuv420p"
U="scale=1920:824:flags=lanczos,unsharp=5:5:0.5"
def D(y,g=None):return f"crop=1920:824:0:{y},unsharp=5:5:0.35,{g or G()}"
def C(y,g=None):return f"crop=1024:440:0:{y},{U},{g or G()}"
mv=lambda a,b,n:f"'if(lt(n,{n}),{a}+({b}-{a})*(1-cos(PI*n/{n}))/2,{b})'"
slow=lambda k:f"setpts={k}*PTS,minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,"
eve="colorbalance=rs=0.06:gs=0.01:bs=-0.06:rm=0.14:gm=0.02:bm=-0.14:rh=0.10:bh=-0.14,eq=brightness=-0.09:contrast=1.08:saturation=1.0,vignette=PI/4.2,noise=alls=4:allf=t,format=yuv420p"
S=[("01","fx01.mp4",D(26),168,"i"),
("02","fx02.mp4",D(mv(54,20,130)),144,""),
("03","big03.mp4",C(mv(40,62,70)),132,""),
("04","big04c.mp4",C(mv(78,60,130)),168,"o"),
("05a","big05a.mp4",C(mv(45,90,40),eve),84,"i"),
("05b","fx05b.mp4",D(mv(128,34,90),eve.replace("brightness=-0.09","brightness=-0.045")),92,"o"),
("06a","fix06a.mp4",slow(2.7)+C(60),65,"i"),
("06b","fx06c.mp4",D(56),92,""),
("07","rain07.mp4","colorbalance=bm=-0.02:bh=-0.04,eq=contrast=1.08:brightness=-0.03:saturation=0.88,noise=alls=4:allf=t,format=yuv420p",143,"i"),
("08","rain08c.mp4","eq=contrast=1.05:brightness=0.02:saturation=0.95,noise=alls=4:allf=t,format=yuv420p",144,"o"),
("09","fix09.mp4",C(80),156,"i"),
("10","big10.mp4",C(110),168,""),
("11","fx11.mp4",D(15),168,""),
("12","fix12.mp4",slow(1.2)+C(30),175,"")]
os.makedirs("fin",exist_ok=True)
def one(s):
    k,src,v,n,fl=s;v+=f",tpad=stop_mode=clone:stop=30,trim=end_frame={n},setpts=N/24/TB"
    if"i"in fl:v+=",fade=t=in:st=0:d=0.4"
    if"o"in fl:v+=f",fade=t=out:st={n/24-.4:.3f}:d=0.4"
    if False:
        ff("-i",src,"-loop",1,"-t",n/24,"-i","card_sub10b.png","-filter_complex",f"[0:v]{v}[a];[1:v]fps=24,format=rgba,fade=t=in:st=1.2:d=0.4:alpha=1,fade=t=out:st=6.2:d=0.4:alpha=1[b];[a][b]overlay=format=auto,format=yuv420p[v]","-map","[v]","-frames:v",n,"-r",24,"-c:v","libx264","-crf",14,"-preset","fast",f"fin/{k}.mp4")
    else: ff("-i",src,"-vf",v,"-an","-frames:v",n,"-r",24,"-c:v","libx264","-crf",14,"-preset","fast",f"fin/{k}.mp4")
if __name__=="__main__":
    with T(3) as t:list(t.map(one,[s for s in S if s[0] in ONLY or not ONLY]))
    ff("-sseof","-0.2","-i","fin/12.mp4","-update",1,"fin/last.png")
    ff("-loop",1,"-t",10,"-r",24,"-i","fin/last.png","-loop",1,"-t",10,"-r",24,"-i","card_quote.png","-loop",1,"-t",10,"-r",24,"-i","card_title.png","-filter_complex",
     "[0:v]format=yuv420p,split[p][q];[q]gblur=18,eq=brightness=-0.28:contrast=0.75[d];[p][d]xfade=fade:duration=1:offset=0,fade=t=out:st=4.6:d=0.7[bg];[1:v]format=rgba,fade=t=in:st=0.8:d=0.6:alpha=1,fade=t=out:st=4.6:d=0.6:alpha=1[a];[2:v]format=rgba,fade=t=in:st=5.4:d=0.8:alpha=1,fade=t=out:st=9.1:d=0.8:alpha=1[b];[bg][a]overlay=format=auto:eof_action=pass[x];[x][b]overlay=format=auto:eof_action=pass,noise=alls=3:allf=t,format=yuv420p[v]",
     "-map","[v]","-frames:v",240,"-r",24,"-c:v","libx264","-crf",14,"-preset","fast","fin/end.mp4")
    st={};t=0
    for s in S:st[s[0]]=t/24;t+=s[3]
    end=t/24;tot=end+10;print(st,end,tot)
    open("fin/l.txt","w").write("".join(f"file '{k}.mp4'\n" for k in[s[0] for s in S]+["end"]))
    e=end
    M=[("musA1",8.8,0,st["02"]+.4,1),("musD1",6.8,st["02"]-.4,st["05a"]+.3,.85),("musE2",0,st["05a"]-.1,st["06a"]+.3,.9),
       ("musB",.7,st["06a"]-.2,st["08"]+.4,.8),("musE1",10,st["08"]-.4,st["09"]+.2,.9),("musC",2.3,st["09"]-.4,tot,1)]
    V=dict(zip([s[0] for s in S],[.8,.7,.8,.9,.8,.8,.8,.8,1.3,.9,.9,.7,.8,.8]));inp=[];f="";lab=""
    for i,(m,off,a,b,v) in enumerate(M):
        d=b-a;fo=1.5 if m=="musC" else .8;inp+=["-ss",off,"-t",f"{d:.3f}","-i",m+".wav"]
        f+=f"[{i}:a]loudnorm=I=-18:TP=-2,aresample=48000,aformat=channel_layouts=stereo,volume={v},afade=t=in:d=0.6,afade=t=out:st={d-fo:.3f}:d={fo},adelay={int(max(a,0)*1000)}:all=1[m{i}];";lab+=f"[m{i}]"
    for j,s in enumerate(S):
        i=j+len(M);k=s[0];d=s[3]/24;x=3 if k=="12" else 0;inp+=["-i",f"sfx{k}.wav"]
        f+=f"[{i}:a]loudnorm=I=-21:TP=-3,aresample=48000,aformat=channel_layouts=stereo,atrim=0:{d+x+.25:.3f},afade=t=in:d=0.12,afade=t=out:st={d+x-(.35 if not x else 3):.3f}:d={.55 if not x else 3},volume={V[k]},adelay={int(st[k]*1000)}:all=1[s{j}];";lab+=f"[s{j}]"
    f+=f"{lab}amix={len(M)+len(S)}:duration=longest:normalize=0,apad,atrim=0:{tot},alimiter=limit=0.8:level=0[a]"
    ff(*inp,"-filter_complex",f,"-map","[a]","fin/a.wav")
    ff("-f","concat","-i","fin/l.txt","-i","fin/a.wav","-map",0,"-map",1,"-af","loudnorm=I=-15:TP=-1.5:LRA=14,aresample=48000","-c:v","libx264","-crf",22,"-preset","medium","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-t",tot,"-movflags","+faststart","/home/user/Dhana/film/paanai-final.mp4")
