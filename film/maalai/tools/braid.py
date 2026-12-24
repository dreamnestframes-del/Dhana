import cv2,numpy as np
a=cv2.imread("m2/g.png");rng=np.random.default_rng(3)
# cover the ears' stubs with hair and draw two braids
def braid(P,w0,w1):
    P=np.array(P,float);t=np.linspace(0,1,14);L=np.linspace(0,1,len(P))
    X=np.interp(t,L,P[:,0]);Y=np.interp(t,L,P[:,1])
    for i in range(13):
        w=w0+(w1-w0)*i/13;ang=np.degrees(np.arctan2(Y[i+1]-Y[i],X[i+1]-X[i]))
        for s in(-1,1):
            c=(int(X[i]+s*w*.28),int(Y[i]+(6 if s>0 else 0)))
            cv2.ellipse(a,c,(int(w*.62),int(w*.40)),ang-90+s*35+90,0,360,(26,29,36),-1,cv2.LINE_AA)
            cv2.ellipse(a,(c[0]-2,c[1]-3),(int(w*.42),int(w*.13)),ang-90+s*35+90,0,360,(58,64,78),-1,cv2.LINE_AA)
            cv2.ellipse(a,c,(int(w*.62),int(w*.40)),ang-90+s*35+90,0,360,(12,13,17),1,cv2.LINE_AA)
    x,y=int(X[-1]),int(Y[-1]);cv2.ellipse(a,(x,y+4),(int(w1*.55),8),0,0,360,(40,30,190),-1,cv2.LINE_AA)
    for d in range(-8,9,2):cv2.line(a,(x,y+8),(x+d,y+42+int(rng.integers(0,10))),(24,27,34),3,cv2.LINE_AA)
cv2.ellipse(a,(486,350),(74,20),0,0,180,(228,232,236),-1,cv2.LINE_AA)
cv2.ellipse(a,(408,268),(24,40),10,0,360,(24,27,34),-1,cv2.LINE_AA);cv2.ellipse(a,(550,268),(22,38),-10,0,360,(24,27,34),-1,cv2.LINE_AA)
cv2.ellipse(a,(438,252),(18,18),0,0,360,(26,29,36),-1,cv2.LINE_AA)
braid([(404,295),(392,360),(388,430),(392,520),(396,570)],40,24);braid([(552,295),(562,360),(558,430),(550,520),(546,560)],40,24)
cv2.imwrite("m2/g2.png",a)
