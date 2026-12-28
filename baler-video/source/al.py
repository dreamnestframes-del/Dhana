import torch,wave,numpy as np,json,re,uroman
from transformers import AutoModelForCTC,AutoTokenizer
from lines import L
torch.set_num_threads(4)
a=np.frombuffer(wave.open('nv16.wav').readframes(10**9),np.int16).astype(np.float32)/32768
M='MahmoudAshraf/mms-300m-1130-forced-aligner';m=AutoModelForCTC.from_pretrained(M).eval();voc=AutoTokenizer.from_pretrained(M).get_vocab()
em=[];S=16000
for s in range(0,len(a),20*S): # 20s windows, 2s context
    lo=max(0,s-2*S);hi=min(len(a),s+22*S);x=torch.tensor(a[lo:hi]);x=(x-x.mean())/x.std()
    with torch.inference_mode():e=torch.log_softmax(m(x[None]).logits[0],-1)
    k0=(s-lo)//320;n=min(20*S,len(a)-s)//320;em.append(e[k0:k0+n])
E=torch.cat(em).numpy();np.save("E.npy",E);print(E.shape)
E=np.concatenate([E,np.zeros((len(E),1))],1);star=E.shape[1]-1;bl=voc.get('<blank>',0)
ur=uroman.Uroman();tok=[];own=[];W=[]
for l in L:
    for w in l[5].split():
        r=re.sub(r"[^a-z']","",ur.romanize_string(w,lcode='tam').lower());W.append([l[0],w,r]);
        for c in r:
            if c in voc:tok.append(voc[c]);own.append(len(W)-1)
# viterbi
N=len(tok);T=len(E);st=2*N+1;lab=np.full(st,bl);lab[1::2]=tok;D=np.full(st,-1e18);D[0]=E[0,bl];D[1]=E[0,lab[1]];B=np.zeros((T,st),np.int8)
nb=np.zeros(st,bool);nb[3::2]=lab[3::2]!=lab[1:-2:2]
for t in range(1,T):
    c0=D;c1=np.r_[-1e18,D[:-1]];c2=np.r_[-1e18,-1e18,D[:-2]];c2=np.where(nb,c2,-1e18)
    b=np.argmax([c0,c1,c2],0);B[t]=b;D=np.choose(b,[c0,c1,c2])+E[t,lab]
s=st-1 if D[-1]>D[-2] else st-2;path=[0]*T
for t in range(T-1,-1,-1):path[t]=s;s=int(s)-int(B[t,s])
res=[[w[0],w[1],1e9,0,[]] for w in W]
for t,s in enumerate(path):
    if s%2:
        r=res[own[(s-1)//2]];r[2]=min(r[2],t*.02);r[3]=max(r[3],(t+1)*.02);r[4].append(E[t,lab[s]])
for r in res:r[4]=float(np.exp(np.mean(r[4])))
json.dump(res,open('words.json','w'),ensure_ascii=False)
for l in L:
    q=[r for r in res if r[0]==l[0]];print(l[0],round(q[0][2],2),round(q[-1][3],2),'score',round(np.mean([r[4] for r in q]),2),'min',min(q,key=lambda r:r[4])[1:2],round(min(r[4] for r in q),2))
