import torch,time,sys
from PIL import Image
from diffusers import LTXConditionPipeline as L,LTXVideoTransformer3DModel as T,AutoencoderKLLTXVideo as V,FlowMatchEulerDiscreteScheduler as S
from diffusers.pipelines.ltx.pipeline_ltx_condition import LTXVideoCondition as C
from diffusers.utils import export_to_video
k,img,w,h,n,seed,out=sys.argv[1:]; w,h,n=int(w),int(h),int(n); t=time.time()
f="../ltx/ltx.safetensors"; d=torch.bfloat16
p=L(scheduler=S(),vae=V.from_single_file(f,torch_dtype=d),text_encoder=None,tokenizer=None,transformer=T.from_single_file(f,torch_dtype=d))
p.vae.enable_tiling(); e,m=torch.load(f"emb{k}.pt"); print("load",round(time.time()-t),flush=True); t=time.time()
im=Image.open(img).convert("RGB"); r=w/h; W,H=im.size; ch=int(W/r)
if ch<=H: im=im.crop((0,0,W,ch))
im=im.resize((w,h),Image.LANCZOS)
def cb(p,i,ts,kw): print("step",i,round(time.time()-t),flush=True); return {}
o=p(conditions=[C(image=im,frame_index=0),C(image=im.crop((int(w*.01),int(h*.03),int(w*.95),int(h*.97))).resize((w,h),Image.LANCZOS),frame_index=56,strength=.95),C(image=im.crop((int(w*.015),int(h*.045),int(w*.925),int(h*.955))).resize((w,h),Image.LANCZOS),frame_index=112,strength=.95),C(image=im.crop((int(w*.02),int(h*.06),int(w*.90),int(h*.94))).resize((w,h),Image.LANCZOS),frame_index=n-1)],prompt_embeds=e.to(d),prompt_attention_mask=m,width=w,height=h,num_frames=n,frame_rate=24,timesteps=[1000,993,987,981,975,909,725,421],guidance_scale=1.0,decode_timestep=.05,decode_noise_scale=.025,image_cond_noise_scale=0.0,generator=torch.Generator().manual_seed(int(seed)),callback_on_step_end=cb).frames[0]
export_to_video(o,out,fps=24,quality=9); print("total",round(time.time()-t))
