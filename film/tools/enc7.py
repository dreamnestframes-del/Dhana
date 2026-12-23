import torch
from transformers import T5EncoderModel,T5Tokenizer
tk=T5Tokenizer.from_pretrained("../t5"); m=T5EncoderModel.from_pretrained("../t5",dtype=torch.bfloat16)
P={"08c":"A worried South Indian farmer with wet black hair and a short beard, wearing a wet cotton shirt, stands in heavy monsoon rain on a muddy village street. His dark brown eyes are open, clear, sharp and steady, full of worry. He breathes heavily, his shoulders rise and fall, his head tilts very slightly, water drips from his hair. Slow camera push-in. Realistic cinematic film footage, sharp detailed face, natural skin texture.",
"04c":"Four South Indian village women in long-sleeved cotton blouses and thick cotton sarees that fully cover their shoulders and chest watch quietly from a wooden window. Their dark brown eyes are clear, sharp and steady, natural and symmetrical, focused with suspicion. They breathe, lean slightly and barely tilt their heads. Hands stay still. Dim warm light, slow camera push-in. Realistic cinematic film footage, sharp detailed faces, natural skin texture."}
for k,v in P.items():
    t=tk(v,padding="max_length",max_length=256,truncation=True,return_tensors="pt")
    with torch.no_grad(): e=m(t.input_ids,attention_mask=t.attention_mask)[0]
    torch.save((e,t.attention_mask),f"emb{k}.pt"); print(k,e.shape,e.isnan().any().item())
