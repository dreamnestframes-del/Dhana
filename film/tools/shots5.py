import torch,time,sys
from PIL import Image
from diffusers import StableDiffusionXLPipeline as P, EulerDiscreteScheduler as E
from diffusers.image_processor import IPAdapterMaskProcessor
from transformers import CLIPVisionModelWithProjection as C
W,H=1344,768
M="thin shirtless 75 year old Tamil man, white hair, white beard, plain white dhoti"
G="8 year old Tamil girl with two braids, long mustard yellow cotton dress"
Q="round dark terracotta clay pot, its mouth covered with white cloth tied with string"
# id: (prompt, face region x0,x1 or None, seed)
S={
"02":("dark mud house interior, clay jar with white cloth tied over its mouth like a lid, old white-haired bearded shirtless Tamil man in white dhoti kneels beside it wiping it with a rag, one sunbeam, dust in air",(0,1),0),
"08n":("worried middle-aged Tamil farmer with short black hair and grey stubble beard, wet cream cotton shirt, towel on shoulder, looking up, clear dark brown eyes wide open, standing in heavy monsoon rain, blurred mud village houses behind, medium close-up",None,0),
"04n":("four Tamil villagers peeking out of a wooden window of a mud house, suspicious worried faces, whispering, women modestly dressed in high-neck long-sleeved cotton blouses with thick cotton sarees fully covering shoulders and chest, man in buttoned long-sleeve shirt, dim warm light, close shot",None,0),
"04":("three middle-aged Tamil village men and women with suspicious faces whispering to each other, peeking through a wooden window of a mud house, dim warm light, close shot, serious mood",None,0),
"08":("heavy monsoon rain, worried middle-aged Tamil farmer in wet shirt and dhoti holding an empty flat jute sack with both hands, looking down, close medium shot, clay-tiled village houses behind, blurred villagers",None,0)}
p=P.from_pretrained("../model",torch_dtype=torch.bfloat16,variant="fp16",use_safetensors=True,image_encoder=C.from_pretrained("../ip/models/image_encoder",torch_dtype=torch.bfloat16))
p.load_ip_adapter("../ip",subfolder="sdxl_models",weight_name="ip-adapter-plus-face_sdxl_vit-h.safetensors",image_encoder_folder=None)
p.scheduler=E.from_config(p.scheduler.config,timestep_spacing="trailing"); p.vae.to(torch.float32)
face=Image.open("face.png").convert("RGB")
for a in sys.argv[1:]:
    n,_,sd=a.partition(":"); q,r,s=S[n]; s=int(sd or s); t=time.time()
    p.set_ip_adapter_scale(0 if not r else .55 if r==(0,1) else .4)
    x0,x1=r or (0,1); m=Image.new("L",(W,H)); m.paste(255,(int(x0*W),0,int(x1*W),H))
    mk=IPAdapterMaskProcessor().preprocess([m],height=H,width=W).to(torch.bfloat16)
    l=p(q+", photorealistic film still",negative_prompt=("bare shoulders, bare arms, cleavage, low neckline, bare skin, sleeveless, shirtless, " if n=="04n" else "")+"cartoon, painting, 3d render, text, watermark, extra fingers, extra limbs, deformed hands, blurry, trousers, studio, smiling, children, looking at camera, open pot",width=W,height=H,num_inference_steps=6,guidance_scale=1.5,generator=torch.Generator().manual_seed(s),ip_adapter_image=[face],cross_attention_kwargs={"ip_adapter_masks":[mk]},output_type="latent").images
    with torch.no_grad(): im=p.vae.decode(l.float()/p.vae.config.scaling_factor).sample
    p.image_processor.postprocess(im)[0].save(f"shots/{n}{'_'+sd if sd else ''}.png"); print("done",n,round(time.time()-t),flush=True)
