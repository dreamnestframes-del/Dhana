import cv2,numpy as np,glob,sys
o,*ks=sys.argv[1:];det=cv2.FaceDetectorYN.create(glob.glob("../face/*yunet*.onnx")[0],"",(1024,576),.5);rows=[]
for k in ks:
    c=cv2.VideoCapture(f"m2/v{k}.mp4");n=int(c.get(7));row=[];i=0
    want=set(np.linspace(0,n-1,12).astype(int))
    while 1:
        ok,f=c.read()
        if not ok:break
        if i in want:
            d=det.detect(f)[1]
            if d is None:row.append(np.zeros((110,210,3),np.uint8))
            else:
                a=d[0];w=a[2]*1.15;x=a[0]-w*.07;h=w*110/210;y=(a[5]+a[7])/2-h*.5
                M=np.float32([[210/w,0,-x*210/w],[0,210/w,-y*210/w]]);t=cv2.warpAffine(f,M,(210,110),flags=2);cv2.putText(t,f"{k[:2]}:{i}",(3,14),0,.42,(0,255,255),1);row.append(t)
        i+=1
    rows+=[np.hstack(row[:6]),np.hstack(row[6:12])]
cv2.imwrite(o,np.vstack(rows))
