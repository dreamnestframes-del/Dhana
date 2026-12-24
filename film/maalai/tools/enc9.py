import torch
from transformers import T5EncoderModel,T5Tokenizer
tk=T5Tokenizer.from_pretrained("../t5"); m=T5EncoderModel.from_pretrained("../t5",dtype=torch.bfloat16)
v="Seen from behind, a South Indian man with short black hair, wearing a black long-sleeved shirt and a long black dhoti, walks steadily away along a village dirt road at dusk, past small blue wooden shops with glowing yellow bulbs. His legs step naturally, his arms swing gently. He never turns around. Static camera slowly following. Realistic cinematic film footage."
t=tk(v,padding="max_length",max_length=256,truncation=True,return_tensors="pt")
with torch.no_grad(): e=m(t.input_ids,attention_mask=t.attention_mask)[0]
torch.save((e,t.attention_mask),"embm7w.pt");print("enc",e.isnan().any().item())
