import torch
from transformers import T5EncoderModel,T5Tokenizer
tk=T5Tokenizer.from_pretrained("../t5"); m=T5EncoderModel.from_pretrained("../t5",dtype=torch.bfloat16)
P={"01":"A thin elderly South Indian farmer with short white hair and a white beard, bare-chested and wearing a white cotton veshti, walks slowly toward the camera along a dusty dirt road. His legs step forward naturally one after the other, his arms swing gently, and the white cloth sways in the wind. Thin dust drifts across the road. Barren dry fields stretch on both sides, with small houses, trees and hazy mountains behind him in soft dawn light. The camera slowly pushes in. Realistic cinematic film footage, natural colors, smooth steady motion."}
for k,v in P.items():
    t=tk(v,padding="max_length",max_length=256,truncation=True,return_tensors="pt")
    with torch.no_grad(): e=m(t.input_ids,attention_mask=t.attention_mask)[0]
    torch.save((e,t.attention_mask),f"emb{k}.pt"); print(k,e.shape,e.isnan().any().item())
