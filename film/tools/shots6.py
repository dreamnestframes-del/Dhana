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
"tA":("half-body portrait of old white-haired bearded Tamil man, gentle warm smile, cream cotton shawl over shoulders, looking at camera, hands on a huge round terracotta clay pot in front of him, plain seamless white background, soft side light","t",0),
"tB":("one huge round terracotta clay pot, smooth plain body, mouth sealed with dried mud, few golden paddy rice stalks beside it, product photo, plain seamless white background, soft shadow","n",0),
"tC":("half-body portrait of old white-haired bearded Tamil man, gentle warm smile, three white ash lines on forehead, rust brown cotton shawl over shoulders, looking at camera, plain seamless white background, soft side light","t",0),
"03":("little Tamil village girl, 8 years old, two braids, modest mustard yellow cotton frock with round collar and elbow sleeves, looking curiously at a large old clay pot sealed with dried mud, dim mud house interior, soft sunbeam, medium shot","k",0),
"05a":("night, warm oil lamp light, little Tamil village girl, 8 years old, two braids, modest mustard yellow cotton frock with round collar and elbow sleeves, sitting on the floor eating rice porridge from a steel bowl, dark mud house, medium shot","k",0),
"05b":("night, warm oil lamp light, old white-haired bearded shirtless Tamil man in white cotton shawl sitting on the floor looking down sadly at one empty steel bowl in front of him, dark mud house, medium shot","t",0),
"06a":("rich middle-aged Indian merchant with moustache, cream silk shirt, gold ring, holding out a thick bundle of banknotes toward camera, village courtyard, white clay-tiled house, medium shot","n",0),
"06b":("close-up portrait of old white-haired bearded shirtless Tamil man in white cotton shawl, stern proud face refusing, one arm around a large clay pot, village courtyard, white house","t",0),
"09":("close-up of old wrinkled dark hands holding a stone, breaking the dried mud seal on top of a large terracotta clay pot, cracked mud pieces, rainy grey light, porch","n",0),
"12":("golden hour, smiling little Tamil village girl, 8 years old, two braids, modest mustard yellow cotton frock with round collar and elbow sleeves, standing in a vast ripe golden paddy field holding a small clay pot with both arms, warm backlight, medium shot","k",0)}
p=P.from_pretrained("../model",torch_dtype=torch.bfloat16,variant="fp16",use_safetensors=True,image_encoder=C.from_pretrained("../ip/models/image_encoder",torch_dtype=torch.bfloat16))
p.load_ip_adapter("../ip",subfolder="sdxl_models",weight_name="ip-adapter-plus-face_sdxl_vit-h.safetensors",image_encoder_folder=None)
p.scheduler=E.from_config(p.scheduler.config,timestep_spacing="trailing"); p.vae.to(torch.float32)
F={"t":Image.open("face.png").convert("RGB"),"k":Image.open("kface.png").convert("RGB")};NA="cartoon, painting, 3d render, text, watermark, extra fingers, extra limbs, deformed hands, blurry"
for a in sys.argv[1:]:
    n,_,sd=a.partition(":"); q,r,s=S[n]; s=int(sd or s); t=time.time()
    p.set_ip_adapter_scale({"n":0,"t":.55,"k":.5}[r]); face=F.get(r,F["t"]); NG=NA+(", bare shoulders, bare skin, saree, adult woman, jewelry, makeup" if r=="k" else "")
    x0,x1=(0,1); m=Image.new("L",(W,H)); m.paste(255,(int(x0*W),0,int(x1*W),H))
    mk=IPAdapterMaskProcessor().preprocess([m],height=H,width=W).to(torch.bfloat16)
    l=p(q+", photorealistic film still",negative_prompt=NG,width=W,height=H,num_inference_steps=6,guidance_scale=1.5,generator=torch.Generator().manual_seed(s),ip_adapter_image=[face],cross_attention_kwargs={"ip_adapter_masks":[mk]},output_type="latent").images
    with torch.no_grad(): im=p.vae.decode(l.float()/p.vae.config.scaling_factor).sample
    p.image_processor.postprocess(im)[0].save(f"shots/{n}{'_'+sd if sd else ''}.png"); print("done",n,round(time.time()-t),flush=True)
