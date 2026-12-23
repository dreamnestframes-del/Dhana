"""Word timings: CTC forced alignment of the known script to the recorded voice.
usage: align.py script.txt voice16k.wav modeldir words.json"""
import sys,re,json,torch,soundfile as sf
from transformers import Wav2Vec2ForCTC
txt,wav,md,out=sys.argv[1:5]; torch.set_num_threads(2)
vocab=json.load(open(md+'/vocab.json'))
a,sr=sf.read(wav,dtype='float32'); a=torch.tensor(a)
m=Wav2Vec2ForCTC.from_pretrained(md).eval(); blank=vocab['<s>']  # this model emits <s> as the CTC blank
em=[]; C=20*sr; P=2*sr      # overlapping windows, 20 ms per frame
with torch.no_grad():
    for i in range(0,len(a),C):
        l=max(0,i-P); x=a[l:min(len(a),i+C+P)]; x=(x-x.mean())/(x.std()+1e-7)
        e=m(x[None]).logits[0].log_softmax(-1); s=(i-l)//320; em.append(e[s:s+min(C,len(a)-i)//320])
em=torch.cat(em)
words=[];par=[]
for p,t in enumerate(open(txt).read().strip().split('\n\n')):
    for w in re.sub(r'\[.*?\]','',t).split(): words.append(w);par.append(p)
sep=vocab.get('|'); ids=[];own=[]
for k,w in enumerate(words):
    c=[vocab[ch] for ch in w if ch in vocab]
    for x in c: ids.append(x);own.append(k)
    if sep is not None and k<len(words)-1: ids.append(sep);own.append(-1)
T,N=len(em),len(ids); INF=-1e9
# Viterbi over blank-interleaved states
st=[blank]+[z for x in ids for z in(x,blank)]; S=len(st); st_=torch.tensor(st)
d=torch.full((S,),INF); d[0]=em[0,blank]; d[1]=em[0,ids[0]]; bp=torch.zeros((T,S),dtype=torch.int8)
skip=torch.zeros(S,dtype=torch.bool)
for s in range(3,S,2): skip[s]=st[s]!=st[s-2]
for t in range(1,T):
    c1=torch.cat([torch.tensor([INF]),d[:-1]]); c2=torch.cat([torch.tensor([INF,INF]),d[:-2]]); c2[~skip]=INF
    v,b=torch.stack([d,c1,c2]).max(0); d=v+em[t,st_]; bp[t]=b
s=S-1 if d[S-1]>d[S-2] else S-2; f0={};f1={};sc={}
for t in range(T-1,-1,-1):
    if s%2:
        k=own[s//2]
        if k>=0: f0[k]=t; f1.setdefault(k,t); sc.setdefault(k,[]).append(float(em[t,st[s]]))
    s-=int(bp[t,s])
r=[dict(w=w,p=par[k],s=round(f0[k]*.02,2),e=round((f1[k]+1)*.02,2),c=round(sum(sc[k])/len(sc[k]),2)) for k,w in enumerate(words) if k in f0]
json.dump(r,open(out,'w'),ensure_ascii=False,indent=0)
print(len(words),len(r),'aligned; end',r[-1]['e'],'mean score',sum(x['c'] for x in r)/len(r))
# free transcription, to compare with the script by eye
inv={v:k for k,v in vocab.items()}; z=[]; pr=-1
for q in em.argmax(-1).tolist():
    if q!=pr and q!=blank: z.append(inv[q])
    pr=q
print(''.join(z).replace('|',' '))
