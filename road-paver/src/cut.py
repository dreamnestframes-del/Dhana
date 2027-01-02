"""Edit: maps the finished 30 fps cut onto the 24 fps 3D render.
One render frame per output frame = 1.25x speed; what is left over in a shot is skipped as a 2x speed-ramp at its two ends."""
import json,os
import world as w
T=json.load(open(f"{w.W}/vo/timing.json")); FPS=30; ORDER=w.ORDER
SH={s["name"]:(s["start"],s["end"]) for s in T["shots"]}; TOTAL=T["total"]; NF=int(TOTAL*FPS)
MAP=[]
for n in ORDER:
    a,b=(round(x*w.FPS) for x in w.SH[n]); b=min(b,w.NF); m=min(NF,round(SH[n][1]*FPS))-len(MAP); ex=b-a-m
    assert 0<=ex<=m,(n,ex,m)
    i=0 if n=="hook" else ex if n=="end" else ex//2; f=a
    for k in range(m): MAP.append(min(f,b-1)); f+=2 if (k<i or k>=m-(ex-i)) else 1
def src(t): return MAP[max(0,min(NF-1,int(t*FPS)))]/w.FPS
def shot(t): return next((n for n in ORDER if t<SH[n][1]),ORDER[-1])
