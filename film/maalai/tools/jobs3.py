import json
R="plain rudraksha seed bead mala around his neck"
SH="small blue wooden roadside shop with a glowing yellow bulb"
K="9 year old Tamil village girl, two long braids, sky blue cotton frock with white collar and sleeves"
c=[.3,0,.7,.62]
N="cross, crucifix, pendant, tassel, gold chain, blue shirt, woman, two people, ring"
S=[("01",f"dark night, tired sad Tamil man, moustache, faded blue shirt, sitting at a wooden table, one small steel cup on the table in front of him, {SH} behind him, medium shot","m",.45,"bucket, large cup, text, two people"),
("04","old Hindu temple elder, grey beard, sandalwood paste stripe on forehead, black long sleeve shirt, plain rudraksha bead mala, one hand raised in blessing, South Indian stone temple corridor, oil lamps, medium shot","g",.45,"cross, pendant, two people, bare arms, extra hands"),
("05",f"Hindu devotee Tamil man praying with eyes closed, namaste hands at chest, moustache, black long sleeve shirt, {R}, South Indian stone temple corridor, oil lamps, medium shot","m",.22,N+", beard, open eyes"),
("07",f"dusk, Tamil man, moustache, short stubble beard, black shirt, {R}, standing on a village road, {SH} behind him, medium shot","d12",.45,N),
("10",f"golden sunrise, Hindu pilgrim Tamil man, thick full black beard, black shirt, {R}, white cloth bundle carried on top of his head, forest hill path, mist, sun rays, medium shot","d48",.45,N),
("11","one single rudraksha seed bead mala lying in a neat circle on a round brass plate, white jasmine flowers, small burning brass oil lamp with flame, stone temple floor, close-up","n",0,"cross, pendant, tassel, broken string, hands"),
("13",f"bright morning, {K}, proud happy smile, hugging a new red school bag in front of her with both arms, mud house door, sunlight, medium shot","k",.4,"jewelry, makeup, adult woman, saree, bare shoulders, two people, red dress, apron")]
json.dump([dict(id=i,prompt=q,seed=s,face=None if r=="n" else f"m2/f{r}.png",scale=k,mask=c,neg=n) for s in(51,52) for i,q,r,k,n in S],open("m2/c.json","w"))
