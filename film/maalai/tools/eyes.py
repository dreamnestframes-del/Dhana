# every 5th frame of each face shot in the finished film, eyes enlarged, sharpness-independent visual check
import cv2,numpy as np,glob
F="/home/user/Dhana/film/maalai/maalai-final.mp4"
S={"01":(0,120),"02":(120,230),"03":(230,292),"04":(343,475),"06":(573,671),"07":(671,769),"09":(879,951),"10":(951,1055),"12":(1149,1299),"13":(1367,1455)}
det=cv2.FaceDetectorYN.create(glob.glob("../face/*yunet*.onnx")[0],"",(960,412),.5)
c=cv2.VideoCapture(F);out={k:[] for k in S};i=0
while 1:
    ok=c.grab()
    if not ok:break
    for k,(a,b) in S.items():
        if a<=i<b and (i-a)%6==2:
            f=c.retrieve()[1];d=det.detect(cv2.resize(f,(960,412)))[1]
            if d is None:out[k].append(np.zeros((62,170,3),np.uint8));continue
            e=d[0]*2;x0,x1=sorted([e[4],e[6]]);w=(x1-x0)*1.75;h=w*62/170;cx=(x0+x1)/2;cy=(e[5]+e[7])/2;s=170/w
            t=cv2.warpAffine(f,np.float32([[s,0,-(cx-w/2)*s],[0,s,-(cy-h/2)*s]]),(170,62),flags=cv2.INTER_AREA);cv2.putText(t,f"{k} {i/24:.1f}",(2,11),0,.36,(0,255,255),1);out[k].append(t)
    i+=1
def sheet(ks,o):
    R=[]
    for k in ks:
        l=out[k]
        while len(l)%11:l.append(np.zeros((62,170,3),np.uint8))
        R+=[np.hstack(l[j:j+11]) for j in range(0,len(l),11)]
    cv2.imwrite(o,np.vstack(R))
sheet(["01","02","03","04","06"],"m2/ey1.png");sheet(["07","09","10","12","13"],"m2/ey2.png")
