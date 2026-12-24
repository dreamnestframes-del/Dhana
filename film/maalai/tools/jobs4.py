import json
c=[.3,0,.7,.62];R="plain rudraksha seed bead mala around his neck"
S=[("07",f"dusk, Tamil man, moustache, unshaven, short black beard stubble on cheeks and chin, black collared button shirt with long sleeves, {R}, standing on a village road, small blue wooden shops with yellow bulbs behind him, medium shot","d48",.38,"cross, pendant, gold chain, blue shirt, woman, two people, t-shirt, long beard, clean shaven"),
("09","9 year old Tamil village girl, two long braids, sky blue cotton frock with white collar and white sleeve cuffs, big happy smile, holding a small round tall terracotta clay pot filled with coins in both hands, mud house, warm window sunlight, medium shot","k",.4,"jewelry, makeup, adult woman, saree, bare shoulders, two people, bowl, scarf, apron, piggy bank")]
json.dump([dict(id=i,prompt=q,seed=s,face=f"m2/f{r}.png",scale=k,mask=c,neg=n) for s in(61,62,63) for i,q,r,k,n in S],open("m2/d.json","w"))
