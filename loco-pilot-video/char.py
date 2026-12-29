"""Builds the three rail-crew characters from MakeHuman base data (morph + fit proxies + skin blend).
usage: char.py <makehuman-data-v1 package dir> <out dir>"""
import json,sys,os,numpy as np
from PIL import Image,ImageEnhance
P,O=sys.argv[1],sys.argv[2]; D=P+'/public/data/'; os.makedirs(O,exist_ok=True)
base=json.load(open(D+'models/human_full_size.json'))
V0=np.array(base['vertices']).reshape(-1,3)
names=sorted(json.load(open(P+'/src/json/targets/target-list.json'))['targets'])
T=np.memmap(D+'targets/targets.bin',np.int16,'r',shape=(len(names),V0.size)); ix={n[13:-7]:i for i,n in enumerate(names)}
bones=base['bones'][::2]; BN=[b['name'].replace('____head','') for b in bones]; BP=[b['parent']//2 if b['parent']>=0 else -1 for b in bones]
J=base['metadata']['joint_pos_idxs']
def morph(w):
    v=V0.copy()
    for k,a in w.items():
        if k not in ix: print('missing',k); continue
        v+=a*1e-3*T[ix[k]].reshape(-1,3)
    return v
def tri(js,mats=None):
    f=np.array(js['faces']).reshape(-1,10); assert (f[:,0]==11).all()
    if mats is not None: f=f[np.isin(f[:,5],mats)]
    q=f[:,1:5]; u=f[:,6:10]; uv=np.array(js['uvs'][0]).reshape(-1,2)
    return q,u,uv
def smoothn(v,q):
    n=np.zeros_like(v)
    a=np.cross(v[q[:,2]]-v[q[:,0]],v[q[:,3]]-v[q[:,1]])
    for k in range(4): np.add.at(n,q[:,k],a)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
def skin(js,n):
    k=js['influencesPerVertex']; i=np.array(js['skinIndices']).reshape(-1,k)//2; w=np.array(js['skinWeights'],float).reshape(-1,k)
    if k<4: i=np.pad(i,((0,0),(0,4-k))); w=np.pad(w,((0,0),(0,4-k)))
    s=w.sum(1,keepdims=True); w=np.where(s>0,w/np.maximum(s,1e-9),[[1,0,0,0]]); return i[:n],w[:n]
def part(v,q,u,uv,i,w,nrm=None):
    n=smoothn(v,q) if nrm is None else nrm
    c=np.stack([q.ravel(),u.ravel()],1); un,inv=np.unique(c,axis=0,return_inverse=True); t=inv.reshape(-1,4)
    idx=np.concatenate([t[:,[0,1,2]],t[:,[0,2,3]]],1).ravel(); a=un[:,0]
    return dict(position=v[a]*.1,normal=n[a],uv=uv[un[:,1]],skinIndex=i[a],skinWeight=w[a],index=idx)
def fit(v,js):
    r=np.array(js['ref_vIdxs']); w=np.array(js['weights']); o=np.array(js['offsets'])
    return (v[r]*w[:,:,None]).sum(1)+o
def build(name,w,proxies):
    v=morph(w); parts={}; dele=np.zeros(len(v),bool)
    for key,path in proxies.items():
        js=json.load(open(D+'proxies/'+path)); pv=fit(v,js); q,u,uv=tri(js); i,sw=skin(js,len(pv)); parts[key]=part(pv,q,u,uv,i,sw)
        dv=js['metadata'].get('deleteVerts') or js.get('deleteVerts')
        if dv is not None and len(dv)==len(v) and key in('cloth','shoes'): dele|=np.array(dv,bool)
    q,u,uv=tri(base,[0]); n=smoothn(v,q); keep=~dele[q].any(1); i,sw=skin(base,len(v)); tuck=(np.abs(v[:,0])>.75)&(v[:,1]>4)&(v[:,1]<6.5); v=np.where(tuck[:,None],v-n*.09,v); parts['body']=part(v,q[keep],u[keep],uv,i,sw,n)
    joints=[(v[J[b['name']]].mean(0)*.1).tolist() for b in bones]
    tails=[(v[J[b+'____tail']].mean(0)*.1).tolist() if b+'____tail' in J else None for b in BN]
    blob=b''; head={'bones':BN,'parents':BP,'joints':joints,'tails':tails,'parts':{}}
    for k,p in parts.items():
        h={}
        for a,arr in p.items():
            ty={'index':np.uint32,'skinIndex':np.uint16}.get(a,np.float32); x=np.ascontiguousarray(arr,ty); h[a]=[len(blob),x.size]; blob+=x.tobytes(); blob+=b'\0'*(-len(blob)%4)
        head['parts'][k]=h
    json.dump(head,open(f'{O}/{name}.json','w')); open(f'{O}/{name}.bin','wb').write(blob); print(name,len(blob)//1024,'KB h=%.2f'%((v[:13000,1].max()-v[:13000,1].min())*.1))
def mac(young,cau,afr,asi,mus,wgt):
    w={}
    for age,a in(('young',young),('old',1-young)):
        for e,x in(('caucasian',cau),('african',afr),('asian',asi)): w[f'macrodetails/{e}-male-{age}']=a*x
        for m,x in mus.items():
            for g,y in wgt.items(): w[f'macrodetails/universal-male-{age}-{m}muscle-{g}weight']=a*x*y
    return w
px=lambda h,sh,br,m=True:{k:v for k,v in dict(eyes='eyes/HighPolyEyes/HighPolyEyes.json',lash='eyelashes/eyelashes02/eyelashes02.json',brow=f'eyebrows/{br}/{br}.json',hair=f'hair/{h}/{h}.json',cloth=f'clothes/{sh}/{sh}.json',shoes='clothes/shoes03/shoes03.json',tash='hair/Moustache/Moustache.json' if m else None).items() if v}
build('lp',mac(.62,.55,.2,.25,{'average':1},{'average':.55,'max':.45}),px('short04','male_casualsuit01','eyebrow004'))
build('alp',mac(.92,.45,.25,.3,{'average':1},{'average':1}),px('short02','male_casualsuit01','eyebrow001',False))
build('guard',mac(.45,.5,.25,.25,{'average':1},{'average':.7,'max':.3}),px('short01','male_casualsuit01','eyebrow006'))
S=D+'skins/'
def sk(out,a,b,t,g):
    A=Image.open(S+a).convert('RGB').resize((2048,2048)); B=Image.open(S+b).convert('RGB').resize((2048,2048)); x=np.asarray(Image.blend(A,B,t),float)*np.array(g); Image.fromarray(np.clip(x,0,255).astype('uint8')).save(f'{O}/{out}.jpg',quality=93)
sk('lp_skin','middleage_caucasian_male/textures/middleage_lightskinned_male_diffuse.png','middleage_african_male/textures/middleage_darkskinned_male_diffuse.png',.5,[1.0,.97,.9])
sk('alp_skin','young_asian_male/textures/young_lightskinned_male_diffuse3.png','young_african_male/textures/young_darkskinned_male_diffuse.png',.5,[1.0,.97,.9])
sk('guard_skin','old_caucasian_male/textures/old_lightskinned_male_diffuse.png','middleage_african_male/textures/middleage_darkskinned_male_diffuse.png',.45,[1.0,.96,.88])
import shutil
for a,b in(('eyes/HighPolyEyes/textures/brown_eye.png','eye'),('eyelashes/eyelashes02/textures/eyelashes02.png','lash'),('eyebrows/eyebrow004/textures/eyebrow004.png','brow_lp'),('eyebrows/eyebrow001/textures/eyebrow001.png','brow_alp'),('eyebrows/eyebrow006/textures/eyebrow006.png','brow_guard'),('hair/short04/textures/short04_diffuse.png','hair_lp'),('hair/short02/textures/short02_diffuse.png','hair_alp'),('hair/short01/textures/short01_diffuse.png','hair_guard'),('hair/Moustache/textures/Moustache_black_diff.png','tash'),('clothes/male_casualsuit01/textures/male_casualsuit01_diffuse.png','cloth_src'),('clothes/male_casualsuit01/textures/male_casualsuit01_normal.png','cloth_n')):
    im=Image.open(D+'proxies/'+a); print(b,im.size,im.mode); im.thumbnail((2048,2048)); im.save(f'{O}/{b}.png')
import glob; print(glob.glob(D+'proxies/clothes/shoes03/textures/*'))
