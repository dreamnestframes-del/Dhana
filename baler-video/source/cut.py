import wave,numpy as np
for sr in(16000,44100):
    k='16' if sr==16000 else '44';a=np.frombuffer(wave.open(f'nv{k}_full.wav').readframes(10**9),np.int16).astype(float)
    if sr==16000:
        for t in np.arange(48.9,49.7,.05):print(round(t,2),int(np.sqrt((a[int(t*sr):int((t+.05)*sr)]**2).mean())),end=' ')
        print()
        for t in np.arange(96.4,97.1,.05):print(round(t,2),int(np.sqrt((a[int(t*sr):int((t+.05)*sr)]**2).mean())),end=' ')
    x=a[:int(49.3*sr)].copy();y=a[int(96.72*sr):].copy();n=int(.03*sr);x[-n:]*=np.linspace(1,0,n);y[:n]*=np.linspace(0,1,n)
    o=np.r_[x,y];w=wave.open(f'nv{k}.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(o.astype(np.int16).tobytes());print(len(o)/sr)
