import torch,time,wave,numpy as np
from diffusers import AceStepPipeline as A
p=A.from_pretrained("../ace",torch_dtype=torch.bfloat16); p.vae.to(torch.float32); _d=p.vae.decode; p.vae.decode=lambda z,*a,**k:_d(z.float(),*a,**k); _e=p.vae.encode; p.vae.encode=lambda z,*a,**k:_e(z.float(),*a,**k)
b="instrumental cinematic film score, no vocals, organic acoustic recording, "
D=b+"quiet mystery cue, plucked veena notes, soft pizzicato strings, low bamboo flute phrases, suspicious secret in a village, sparse and slow"
F=b+"sorrowful solo violin melody with vibrato, soft strings, slow, heartbreaking, rainy day, gentle bamboo flute answer"
C={"D1":(D,26,72),"D2":(D,26,66),"E1":(F,22,60),"E2":(F,22,66)}
for k,(q,d,bpm) in C.items():
    t=time.time()
    with torch.no_grad(): a=p(prompt=q,lyrics="[Instrumental]",audio_duration=float(d),num_inference_steps=8,bpm=bpm,generator=torch.Generator().manual_seed(int(k[1])*37+5)).audios
    x=torch.as_tensor(a[0]).float().numpy(); x=x if x.shape[0]<x.shape[-1] else x.T
    sr=getattr(p,"sample_rate",48000); y=(x/abs(x).max()*.9*32767).astype("<i2").T
    w=wave.open(f"mus{k}.wav","wb");w.setnchannels(y.shape[1]);w.setsampwidth(2);w.setframerate(int(sr));w.writeframes(y.tobytes());w.close()
    print(k,y.shape,sr,round(time.time()-t),flush=True)
