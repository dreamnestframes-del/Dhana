import re
T=open("../tools/cards.js").read().replace("g(\"குருசாமி:\")+\" ","\"குருசாமி: ")
D=dict((a,(b,c)) for a,b,c in re.findall(r"\"(\w+)\":\[\"(.*?)\",\"(.*?)\"\]",T))
S=[("01",120),("02",110),("03",113),("04",132),("05",98),("06",98),("07",168),("09",112),("10",104),("11",94),("12",150),("08",68),("13",88),("14",148)]
f=lambda x:"%02d:%02d:%02d,%03d"%(x//3600,x//60%60,x%60,round(x%1*1000)%1000)
t=0;o=[]
for k,n in S:
    L=n/24
    for key,a,b in ([(k+"a",.2,3.85 if k=="07" else 4.0),(k+"b",4.0 if k=="07" else 4.12,L-.08)] if k+"a" in D else [(k,.2,L-.08)]):
        o.append(f"{len(o)+1}\n{f(t+a)} --> {f(t+b)}\n"+"\n".join(re.sub("<.*?>","",x) for x in D[key])+"\n")
    t+=L
open("maalai-subtitles.srt","w").write("\n".join(o));print(len(o))
