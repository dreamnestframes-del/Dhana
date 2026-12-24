import torch,time,sys
from PIL import Image
from diffusers import LTXConditionPipeline as L,LTXVideoTransformer3DModel as T,AutoencoderKLLTXVideo as V,FlowMatchEulerDiscreteScheduler as S
from diffusers.pipelines.ltx.pipeline_ltx_condition import LTXVideoCondition as C
from diffusers.utils import export_to_video
import os
d=torch.bfloat16;w,h=1024,576;t=time.time()
f="../ltx/ltx.safetensors"
p=L(scheduler=S(),vae=V.from_single_file(f,torch_dtype=d),text_encoder=None,tokenizer=None,transformer=T.from_single_file(f,torch_dtype=d))
p.vae.enable_tiling();print("load",round(time.time()-t),flush=True)
# face centre (x,y) used as the push-in target
FC={"01":(.57,.33),"02":(.43,.27),"03":(.42,.25),"04":(.5,.42),"05":(.7,.3),"06":(.37,.42),"07":(.54,.33),"08":(.32,.5),"09":(.53,.27),"10":(.46,.42),"11":(.38,.45),"12":(.43,.3),"13":(.43,.35)}
def view(im,c,z):
    cw,ch=w*2*z,h*2*z;x=min(max(c[0]*w*2-c[0]*cw,0),w*2-cw);y=min(max(c[1]*h*2-c[1]*ch,0),h*2-ch)
    return im.crop((round(x),round(y),round(x+cw),round(y+ch))).resize((w,h),Image.LANCZOS)
for a in sys.argv[1:]:
    k,_,sd=a.partition(":");sd=int(sd or 5);out=f"m2/v{k}_{sd}.mp4"
    if os.path.exists(out):continue
    t=time.time();n={"01":121,"02":113,"03":113,"04":121,"05":97,"06":97,"07":121,"09":113,"10":105,"12":121,"13":89,"14":121,"7w":89}[k];e,m=torch.load(f"embm{k}.pt");im=Image.open(f"m2/ok/{k}.png").convert("RGB").resize((w*2,h*2),Image.LANCZOS)
    if k in("14","7w"):cs=[C(image=im.resize((w,h),Image.LANCZOS),frame_index=0)]
    else:cs=[C(image=view(im,FC[k],1-.09*q),frame_index=round(q*(n-1)/8)*8,strength=1 if q==0 else .9) for q in(0,1)]
    o=p(conditions=cs,prompt_embeds=e.to(d),prompt_attention_mask=m,width=w,height=h,num_frames=n,frame_rate=24,timesteps=[1000,993,987,981,975,909,725,421],guidance_scale=1.0,decode_timestep=.05,decode_noise_scale=.025,image_cond_noise_scale=0.0,generator=torch.Generator().manual_seed(sd)).frames[0]
    export_to_video(o,out,fps=24,quality=9); print("done",out,round(time.time()-t),flush=True)
