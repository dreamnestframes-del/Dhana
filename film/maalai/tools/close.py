import torch
from PIL import Image
from diffusers import StableDiffusionXLImg2ImgPipeline as P,EulerDiscreteScheduler as E
p=P.from_pretrained("../model",torch_dtype=torch.bfloat16,variant="fp16",use_safetensors=True);p.scheduler=E.from_config(p.scheduler.config,timestep_spacing="trailing");p.vae.to(torch.float32)
import numpy as np
for k,box,q in(("09p",(400,520,960,760),"extreme close-up, child's hands holding a small round terracotta clay pot with a few old coins inside, sky blue cotton frock"),):
    im=Image.open(f"m2/ok/{k[:2]}.png").convert("RGB").crop(box).resize((1344,576),Image.LANCZOS)
    with torch.no_grad():z=p.vae.to(torch.float32).encode(torch.tensor(np.array(im)/127.5-1).permute(2,0,1)[None].float()).latent_dist.mean*p.vae.config.scaling_factor
    l=p(q+", photorealistic film still, sharp detail",image=z.to(torch.bfloat16),strength=.42,negative_prompt="extra fingers, deformed hands, cartoon, blurry",num_inference_steps=12,guidance_scale=1.5,generator=torch.Generator().manual_seed(4),output_type="latent").images
    with torch.no_grad():o=p.vae.to(torch.float32).decode(l.float()/p.vae.config.scaling_factor).sample
    p.image_processor.postprocess(o)[0].save(f"m2/ok/{k}.png");print("done",k,flush=True)
