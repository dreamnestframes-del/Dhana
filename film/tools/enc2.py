import torch
from transformers import T5EncoderModel,T5Tokenizer
tk=T5Tokenizer.from_pretrained("../t5"); m=T5EncoderModel.from_pretrained("../t5",dtype=torch.bfloat16)
P={
"07":"Extreme macro close-up of cracked dry red earth in slow motion. Large raindrops fall one after another and splash on the ground, throwing up tiny crowns of water and puffs of dust. The dry soil turns dark and wet where the drops land, and more rain keeps falling until water begins to run in the cracks. Dark monsoon light, shallow depth of field, static camera. Realistic cinematic film footage.",
"10":"Close-up of an old farmer's weathered brown hands scooping up golden paddy rice seeds from a wide clay bowl. The hands slowly lift a heap of seeds and the grains stream down between the fingers back into the bowl in slow motion. Warm golden light, soft background, slow camera push-in. Realistic cinematic film footage, natural skin texture, smooth motion.",
"11":"A thin elderly South Indian farmer with short white hair and a white beard, bare-chested and wearing a white cotton veshti, walks slowly forward through a wet muddy field. He swings his right arm and scatters rice seeds from his hand onto the mud. Water shines in the furrows, palm trees and a pond stand behind him, soft sunlight breaks through. The camera moves slowly backward with him. Realistic cinematic film footage, natural colors, smooth steady motion."}
for k,v in P.items():
    t=tk(v,padding="max_length",max_length=256,truncation=True,return_tensors="pt")
    with torch.no_grad(): e=m(t.input_ids,attention_mask=t.attention_mask)[0]
    torch.save((e,t.attention_mask),f"emb{k}.pt"); print(k,e.shape,e.isnan().any().item())
