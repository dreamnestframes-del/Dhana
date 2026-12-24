# usage: mal.py jobs.json ; job: {id,prompt,face|null,scale,seed,neg}
import torch,time,sys,json,os
from PIL import Image
from diffusers import StableDiffusionXLPipeline as P, EulerDiscreteScheduler as E
from diffusers.image_processor import IPAdapterMaskProcessor
from transformers import CLIPVisionModelWithProjection as C
p=P.from_pretrained("../model",torch_dtype=torch.bfloat16,variant="fp16",use_safetensors=True,image_encoder=C.from_pretrained("../ip/models/image_encoder",torch_dtype=torch.bfloat16))
p.load_ip_adapter("../ip",subfolder="sdxl_models",weight_name="ip-adapter-plus-face_sdxl_vit-h.safetensors",image_encoder_folder=None)
p.scheduler=E.from_config(p.scheduler.config,timestep_spacing="trailing");p.vae.to(torch.float32);p.vae.enable_tiling()
NA="cartoon, painting, 3d render, text, watermark, extra fingers, extra limbs, deformed hands, blurry, bare chest"
def crop():
    # face references for the beard stages, cut from their own portraits
    for n in("d12","d30","d48"):
        a=f"m2/{n}_31.png"
        if os.path.exists(a) and not os.path.exists(f"m2/f{n}.png"):Image.open(a).convert("RGB").crop((170,40,726,596)).resize((512,512),3).save(f"m2/f{n}.png")
for j in [x for a in sys.argv[1:] for x in json.load(open(a))]:
    o=f"m2/{j['id']}_{j['seed']}.png"
    if os.path.exists(o):continue
    crop();t=time.time();f=j.get("face");p.set_ip_adapter_scale(j.get("scale",.55) if f else 0)
    W,H=j.get("w",1344),j.get("h",768);x0,y0,x1,y1=j.get("mask",[0,0,1,1]);m=Image.new("L",(W,H));m.paste(255,(int(x0*W),int(y0*H),int(x1*W),int(y1*H)))
    mk=IPAdapterMaskProcessor().preprocess([m],height=H,width=W).to(torch.bfloat16)
    l=p(j["prompt"]+", photorealistic film still",negative_prompt=NA+", "+j.get("neg",""),width=j.get("w",1344),height=j.get("h",768),num_inference_steps=6,guidance_scale=1.5,generator=torch.Generator().manual_seed(j["seed"]),ip_adapter_image=[Image.open(f or "face.png").convert("RGB")],cross_attention_kwargs={"ip_adapter_masks":[mk]},output_type="latent").images
    with torch.no_grad():im=p.vae.decode(l.float()/p.vae.config.scaling_factor).sample
    p.image_processor.postprocess(im)[0].save(o);print("done",o,round(time.time()-t),flush=True)
