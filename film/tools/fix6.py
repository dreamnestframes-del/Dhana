src=open("fix.py").read().split('a=rd("big09')[0];exec(src)
from scipy.ndimage import label,binary_dilation,binary_fill_holes
def f06(a):
    x=a.astype(np.float32);y0,y1,x0,x1=360,560,440,650
    r=x[y0:y1,x0:x1];h,s,v=hsv(gf(r,(1.5,1.5,0)))
    L=r.mean(2);sd=np.sqrt(np.maximum(gf(L*L,5)-gf(L,5)**2,0))
    skin=binary_dilation((s>.36)|(v<75),iterations=2)
    hs,ss,vv=hsv(gf(r,(3,3,0)));m=(ss>.178)&(vv<162)&(hs>32)&(hs<120)&~skin
    m=binary_opening(binary_closing(m,iterations=4),iterations=4)
    lb,n=label(m)
    if n:m=lb==1+np.argmax([(lb==i).sum() for i in range(1,n+1)])
    m=binary_fill_holes(m)&~skin
    m=gf(m.astype(np.float32),1.5)[...,None]
    l=(gf(r,(2.5,2.5,0)).mean(2,keepdims=True)*.7+r.mean(2,keepdims=True)*.3)
    x[y0:y1,x0:x1]=r*(1-m)+m*(l*np.array([1.09,.98,1.07]));return x
a=rd("big06a.mp4")[8:34];o=[np.clip(f06(i),0,255).astype(np.uint8) for i in a];wr("fix06a.mp4",o)
Image.fromarray(np.vstack([np.hstack([o[i][330:,350:750] for i in k]) for k in((0,3,6,9),(13,17,21,25))])).save("q.png")
