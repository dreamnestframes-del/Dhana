import torch,time,wave,numpy as np
from diffusers import AceStepPipeline as A
p=A.from_pretrained("../ace",torch_dtype=torch.bfloat16); p.vae.to(torch.float32); _d=p.vae.decode; p.vae.decode=lambda z,*a,**k:_d(z.float(),*a,**k); _e=p.vae.encode; p.vae.encode=lambda z,*a,**k:_e(z.float(),*a,**k)
b="instrumental cinematic film score, no vocals, organic acoustic recording, "
C={"A1":(b+"expressive solo South Indian bamboo flute melody with vibrato and gliding notes, gentle sad strings underneath, slow emotional village theme",24,66),"A2":(b+"expressive solo South Indian bamboo flute melody with vibrato and gliding notes, gentle sad strings underneath, slow emotional village theme",24,72),"A3":(b+"expressive solo South Indian bamboo flute melody with vibrato and gliding notes, gentle sad strings underneath, slow emotional village theme",24,60)}
for k,(q,d,bpm) in C.items():
    t=time.time()
    with torch.no_grad(): a=p(prompt=q,lyrics="[Instrumental]",audio_duration=float(d),num_inference_steps=8,bpm=bpm,generator=torch.Generator().manual_seed(int(k[1])*37)).audios
    x=torch.as_tensor(a[0]).float().numpy(); x=x if x.shape[0]<x.shape[-1] else x.T
    sr=getattr(p,"sample_rate",48000); y=(x/abs(x).max()*.9*32767).astype("<i2").T
    w=wave.open(f"mus{k}.wav","wb");w.setnchannels(y.shape[1]);w.setsampwidth(2);w.setframerate(int(sr));w.writeframes(y.tobytes());w.close()
    print(k,y.shape,sr,round(time.time()-t),flush=True)
