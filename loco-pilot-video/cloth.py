"""recolours the shirt/trousers texture into rail-crew uniforms; usage: cloth.py <char dir>"""
import sys,numpy as np
from PIL import Image
O=sys.argv[1]; a=np.asarray(Image.open(O+'/cloth_src.png').convert('RGB').resize((1024,1024),Image.LANCZOS),float)/255
l=a.mean(2); y,x=np.mgrid[0:1024,0:1024]/1024.; tr=(x>.362)&(x<.71)&~((x>.70)&(y<.21)); 
belt=tr&(l<.13)
def mk(n,sh,pa):
    s=np.clip((l/.33)**.55,.3,1.25)[...,None]*np.array(sh); p=np.clip((l/np.median(l[tr]))**.35,.5,1.2)[...,None]*np.array(pa)
    o=np.where(tr[...,None],p,s); o=np.where(belt[...,None],a*.6,o); Image.fromarray((np.clip(o,0,1)*255).astype('uint8')).save(f'{O}/cloth_{n}.jpg',quality=93)
mk('lp',[.52,.68,.86],[.10,.12,.2]); mk('alp',[.52,.68,.86],[.10,.12,.2]); mk('guard',[.86,.87,.88],[.07,.07,.09])
