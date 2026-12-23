import torch
from transformers import T5EncoderModel,T5Tokenizer
tk=T5Tokenizer.from_pretrained("../t5"); m=T5EncoderModel.from_pretrained("../t5",dtype=torch.bfloat16)
P={"04n":"Four South Indian villagers peek out through a wooden window with suspicious faces. The women wear long-sleeved high-neck cotton blouses and thick cotton sarees that fully cover their shoulders and chest. They turn their heads slightly, whisper to each other, glance at one another and look back out with narrowed eyes. Subtle natural head and eye movements, hands stay still. Dim warm light, slow camera push-in. Realistic cinematic film footage, natural skin texture."}
for k,v in P.items():
    t=tk(v,padding="max_length",max_length=256,truncation=True,return_tensors="pt")
    with torch.no_grad(): e=m(t.input_ids,attention_mask=t.attention_mask)[0]
    torch.save((e,t.attention_mask),f"emb{k}.pt"); print(k,e.shape,e.isnan().any().item())
