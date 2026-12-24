import torch
from transformers import T5EncoderModel,T5Tokenizer
tk=T5Tokenizer.from_pretrained("../t5"); m=T5EncoderModel.from_pretrained("../t5",dtype=torch.bfloat16)
P={"02c":"An elderly South Indian man with white hair and a white beard sits still on the earthen floor of a dim mud house beside one large old clay pot. His narrow, calm, tired eyes look steadily ahead with quiet determination, his brow slightly furrowed, he blinks once gently. His face stays relaxed. His hands rest quietly, his chest rises slowly as he breathes. Fine dust floats in the sunlight. The camera slowly pushes in. Realistic cinematic film footage, natural skin texture, subtle calm motion."}
for k,v in P.items():
    t=tk(v,padding="max_length",max_length=256,truncation=True,return_tensors="pt")
    with torch.no_grad(): e=m(t.input_ids,attention_mask=t.attention_mask)[0]
    torch.save((e,t.attention_mask),f"emb{k}.pt"); print(k,e.shape,e.isnan().any().item())
