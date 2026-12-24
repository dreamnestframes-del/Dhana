import torch
from transformers import T5EncoderModel,T5Tokenizer
tk=T5Tokenizer.from_pretrained("../t5"); m=T5EncoderModel.from_pretrained("../t5",dtype=torch.bfloat16)
P={
"02":"An elderly South Indian man with white hair and a white beard sits on the earthen floor of a dim mud house beside a large old clay pot whose mouth is sealed with dried mud. He slowly turns his head toward the pot, reaches out his hand and gently strokes its side with care. Fine dust floats in the soft light. The camera slowly pushes in. Realistic cinematic film footage, natural skin texture, smooth motion.",
"04":"Four South Indian villagers peek through a wooden window with suspicious faces. The woman on the left turns her head and whispers to the others, the man on the right leans closer and narrows his eyes, they glance at each other and look back out. Subtle natural head and eye movements. Dim warm light, slow camera push-in. Realistic cinematic film footage, natural skin texture.",
"08":"Heavy monsoon rain pours down on a muddy village street. A worried South Indian farmer in a cream cotton cloth walks slowly toward the camera carrying an empty limp jute sack in his hand, he looks down sadly at the sack. Raindrops splash in the puddles, water drips from the thatched roofs. The camera moves slowly backward. Realistic cinematic film footage, natural colors, smooth steady motion."}
for k,v in P.items():
    t=tk(v,padding="max_length",max_length=256,truncation=True,return_tensors="pt")
    with torch.no_grad(): e=m(t.input_ids,attention_mask=t.attention_mask)[0]
    torch.save((e,t.attention_mask),f"emb{k}.pt"); print(k,e.shape,e.isnan().any().item())
