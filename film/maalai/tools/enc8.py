import torch
from transformers import T5EncoderModel,T5Tokenizer
tk=T5Tokenizer.from_pretrained("../t5"); m=T5EncoderModel.from_pretrained("../t5",dtype=torch.bfloat16)
Z=" Slow camera push-in. Realistic cinematic film footage, sharp detailed face, clear steady symmetrical dark brown eyes, natural skin texture."
M="A lean South Indian man with short black hair and a thick black moustache, "
G="A nine year old South Indian girl with two long braids, wearing a modest sky blue cotton frock with a white collar, "
P={"01":M+"wearing a blue button shirt, sits at a wooden table at night holding a small glass. He breathes heavily, blinks tiredly, lowers his head slightly. His hands stay still.","02":G+"sits on the doorstep of a mud house at night beside a glowing lantern. She breathes softly, blinks and tilts her head slightly, sad and waiting. The lantern flame flickers.",
"03":G+"sits holding an empty clay pot. She breathes, blinks and lowers her head slightly, disappointed. Her hands stay still on the pot.","04":"An old South Indian temple elder with long grey hair and a long white beard, wearing a black shirt and brown beads, smiles gently and nods slowly. He blinks, his beard moves slightly in the breeze.",
"05":M+"wearing a black shirt and a brown bead necklace, prays with palms together and eyes closed in a temple. He breathes slowly and bows his head slightly. Warm lamp light flickers.","06":M+"with wet hair, wearing a wet black shirt and brown bead necklace, stands in cold dawn mist. He shivers, breathes and blinks, water drops run down his face. Mist drifts behind him.",
"07":M+"with light beard stubble, wearing a black shirt and a brown bead necklace, stands on a village road at dusk. He hesitates, breathes in deeply, blinks and turns his head slightly. Shop bulbs flicker behind him.","09":G+"holds a clay pot with coins in it and smiles happily. She breathes, blinks and tilts her head with joy. Her hands stay still on the pot.",
"10":M+"with a full black beard, wearing a black shirt, a white cloth on his shoulders and a brown bead necklace, stands on a misty forest path at sunrise. He breathes calmly and lifts his chin slightly. Mist drifts and leaves sway.","12":M+"wearing a blue button shirt, stands on a village road at dusk and smiles peacefully. He breathes, blinks and nods very slightly. Yellow bulbs sway behind him.",
"13":G+"with a red strap on her shoulder, smiles proudly in a doorway in morning light. She breathes, blinks and tilts her head slightly.",
"08":"A clay pot full of old coins stands completely still on a sunlit window sill. Dust particles float in the warm sunlight, blurred trees sway gently outside the window. Slow camera push-in. Realistic cinematic film footage.","11":"A brown wooden bead necklace rests completely still on a brass plate on a stone floor, white jasmine flowers beside it move slightly in a soft breeze, warm lamp light flickers gently on the brass. Slow camera push-in. Realistic cinematic film footage.",
"14":"Seen from behind, a father in a blue shirt and white dhoti and his small daughter in a blue frock with a red school backpack walk slowly away hand in hand along a grassy path between green paddy fields. Their legs step naturally. Rice plants sway in the wind. Smooth following camera. Realistic cinematic film footage."}
for k,v in P.items():
    if k not in("08","11","14"):v+=Z
    t=tk(v,padding="max_length",max_length=256,truncation=True,return_tensors="pt")
    with torch.no_grad(): e=m(t.input_ids,attention_mask=t.attention_mask)[0]
    torch.save((e,t.attention_mask),f"embm{k}.pt"); print(k,e.isnan().any().item(),flush=True)
