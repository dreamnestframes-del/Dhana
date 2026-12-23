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
"01":(f"wide shot, {M}, walking across a vast cracked dry field, dawn haze, distant white clay-tiled houses, rocky hills",(0,1),21),
"02":(f"{M}, kneeling in dark mud house, wiping a {Q}, single sunbeam from the roof",(0,1),22),
"03":("two people, a little Tamil girl with two braids in mustard yellow frock on the right reaching to a cloth-covered clay pot, old shirtless white-haired man in white dhoti on the left holding her wrist, dim mud house",(0,.45),43),
"04":(f"three curious Tamil villagers outside peeking in through a window of a mud house, seen from inside, a {Q} in the foreground",None,24),
"05":("two people at night by oil lamp, a little Tamil girl with two braids in mustard yellow frock on the right eating from a steel bowl, old shirtless white-haired man in white dhoti on the left watching her, mud house",(0,.45),45),
"06":("two men facing each other, on the right a rich Indian merchant in cream shirt offering banknotes, on the left old shirtless white-haired man in white dhoti hugging a cloth-covered clay pot, village courtyard",(0,.45),46),
"07":("extreme macro close-up, first raindrop splashing on cracked dry red earth, dust and water crown, dark monsoon light",None,27),
"08":("wide shot, heavy monsoon rain, Tamil farmer in village street holding an upside down empty jute sack, villagers behind, white clay-tiled houses, red mud",None,28),
"09":("two people, a little Tamil girl with two braids in mustard yellow frock on the right watching, old shirtless white-haired man in white dhoti on the left opening a cloth-covered clay pot, village porch, heavy rain behind",(0,.45),49),
"10":("close-up of old wrinkled dark hands holding heap of golden paddy rice seeds with husk above an open terracotta clay pot, seeds falling, warm light",None,30),
"11":(f"wide shot, {M} sowing seeds by hand in a wet muddy field, many Tamil villagers sowing behind him, sun breaking through clouds",(0,1),31),
"12":("two people, a little Tamil girl with two braids in mustard yellow frock on the right holding a clay pot, old shirtless white-haired man in white dhoti on the left smiling, vast ripe golden paddy field, golden hour",(0,.45),52),
}
p=P.from_pretrained("../model",torch_dtype=torch.bfloat16,variant="fp16",use_safetensors=True,image_encoder=C.from_pretrained("../ip/models/image_encoder",torch_dtype=torch.bfloat16))
p.load_ip_adapter("../ip",subfolder="sdxl_models",weight_name="ip-adapter-plus-face_sdxl_vit-h.safetensors",image_encoder_folder=None)
p.scheduler=E.from_config(p.scheduler.config,timestep_spacing="trailing"); p.vae.to(torch.float32)
face=Image.open("face.png").convert("RGB")
for a in sys.argv[1:]:
    n,_,sd=a.partition(":"); q,r,s=S[n]; s=int(sd or s); t=time.time()
    p.set_ip_adapter_scale(0 if not r else .55 if r==(0,1) else .4)
    x0,x1=r or (0,1); m=Image.new("L",(W,H)); m.paste(255,(int(x0*W),0,int(x1*W),H))
    mk=IPAdapterMaskProcessor().preprocess([m],height=H,width=W).to(torch.bfloat16)
    l=p(q+", photorealistic film still",negative_prompt="cartoon, painting, 3d render, text, watermark, extra fingers, extra limbs, deformed hands, blurry, trousers, studio",width=W,height=H,num_inference_steps=6,guidance_scale=1.5,generator=torch.Generator().manual_seed(s),ip_adapter_image=[face],cross_attention_kwargs={"ip_adapter_masks":[mk]},output_type="latent").images
    with torch.no_grad(): im=p.vae.decode(l.float()/p.vae.config.scaling_factor).sample
    p.image_processor.postprocess(im)[0].save(f"shots/{n}{'_'+sd if sd else ''}.png"); print("done",n,round(time.time()-t),flush=True)
