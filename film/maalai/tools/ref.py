import torch,numpy as np
from PIL import Image,ImageFilter,ImageDraw
from diffusers import StableDiffusionXLImg2ImgPipeline as P,EulerDiscreteScheduler as E
p=P.from_pretrained("../model",torch_dtype=torch.bfloat16,variant="fp16",use_safetensors=True);p.scheduler=E.from_config(p.scheduler.config,timestep_spacing="trailing");p.vae.to(torch.float32);p.vae.enable_tiling()
im=Image.open("m2/g2.png").convert("RGB").resize((1024,1152),3)
with torch.no_grad():z=p.vae.encode(torch.tensor(np.array(im)/127.5-1).permute(2,0,1)[None].float()).latent_dist.mean*p.vae.config.scaling_factor
l=p("seen from behind, small schoolgirl with neat black hair in two long braids with red ribbons, white collar, sky blue cotton frock below knees, red school backpack, holding her father's hand, grassy path, photorealistic film still, natural light",image=z.to(torch.bfloat16),strength=.45,negative_prompt="cartoon, drawing, extra fingers, deformed hands, blurry",num_inference_steps=12,guidance_scale=1.5,generator=torch.Generator().manual_seed(4),output_type="latent").images
with torch.no_grad():o=p.vae.decode(l.float()/p.vae.config.scaling_factor).sample
o=p.image_processor.postprocess(o)[0];o.save("m2/g3.png")
b=Image.open("m2/ok/14_orig.png").convert("RGB");c=b.copy();c.paste(o.resize((360,400),1),(420,200))
m=Image.new("L",b.size,0);ImageDraw.Draw(m).rectangle((432,212,768,588),fill=255);m=m.filter(ImageFilter.GaussianBlur(5));b.paste(c,(0,0),m);b.save("m2/ok/14.png");print("done ref",flush=True)
