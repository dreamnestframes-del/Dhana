import json,sys
R="long rosary of large round brown wooden prayer beads around his neck"
SH="small blue wooden roadside shop with a glowing yellow bulb"
K="9 year old Tamil village girl, two long braids, sky blue cotton frock with white collar and sleeves"
P="small round terracotta clay pot"
c=[.3,0,.7,.62]
S={
"01":(f"dark night, tired sad Tamil man, moustache, faded blue shirt, sitting at a table with one steel tumbler, {SH} behind him, looking down, medium shot","m",.45),
"02":(f"dark night, sad lonely {K}, sitting on the doorstep of a mud house, small glowing oil lamp beside her, looking away into the darkness, medium shot","k",.45),
"03":(f"sad {K}, looking down into an empty {P} in her hands, dim mud house interior, medium shot","k",.4),
"04":("old Tamil temple elder, grey beard, sandalwood paste on forehead, black long sleeve shirt, holding a brown wooden bead rosary in his raised hands, stone temple corridor, oil lamps, medium shot","g",.45),
"05":(f"Tamil man, moustache, black long sleeve shirt, {R}, eyes closed, palms together in prayer, stone temple corridor, oil lamps, medium shot","m",.35),
"06":(f"dark blue dawn, Tamil man with dripping wet hair, moustache, soaked black shirt, {R}, eyes closed, water drops on face, village stone well behind him, mist, medium shot","m",.35),
"07":(f"dusk, Tamil man, moustache, short stubble beard, black shirt, {R}, standing on a village road, {SH} behind him, looking away from the shop, medium shot","d12",.45),
"08":(f"close-up of a {P} filled to the top with Indian coins, on a rough wooden shelf in a mud house, warm window sunlight","n",0),
"09":(f"{K}, big happy laughing smile, hugging a {P} full of coins with both arms, mud house interior, warm window sunlight, medium shot","k",.4),
"10":(f"golden sunrise, Tamil man, thick full black beard, black shirt, {R}, white cloth bundle on his head, forest hill path, mist, sun rays, medium shot","d48",.45),
"11":("close-up of a long brown wooden prayer bead rosary resting coiled on a round brass plate with jasmine flowers, small burning brass oil lamp beside it, stone temple floor","n",0),
"12":(f"dusk, smiling Tamil man, moustache, clean shaven chin, faded blue shirt, open collar, standing on a village road, {SH} behind him, medium shot","m",.45),
"13":(f"bright morning, {K}, proud big smile, red school backpack with two straps on her shoulders, standing in front of a mud house door, sunlight, medium shot","k",.4),
"14":("golden morning, seen from behind, tall Tamil father in blue shirt and white dhoti walking with his small young daughter, little girl in short sky blue frock with red school backpack, holding hands, village road, green paddy fields, wide shot","n",0)}
NG={"m":"woman, two people, looking at camera","k":"jewelry, makeup, adult woman, saree, bare shoulders, two people, piggy bank","n":"pig, face","g":"two people, bare arms"}
X={"05":"beard, blue shirt","06":"beard, blue shirt, waterfall","07":"blue shirt, gold chain, pendant","10":"blue shirt, gold chain, pendant","12":"beard, necklace","13":"handbag","14":"adult woman, saree, two adults"}
out=[]
for i,b in(("d12","short black stubble beard on jaw and chin"),("d30","medium black beard covering jaw and chin"),("d48","long thick full black beard")):
    out.append(dict(id=i,prompt=f"head and shoulders portrait of a 38 year old Tamil man, black hair, thick moustache, {b}, black shirt, {R}, looking at camera, plain grey wall, soft daylight",seed=31,w=896,h=896,face="m2/fm.png",scale=.3,neg="clean shaven, blue shirt, grey hair"))
if sys.argv[2]=="-":out=[]
for a in sys.argv[2:]:
    if a=="-":continue
    i,_,sd=a.partition(":");q,r,sc=S[i];g=r if r in NG else "m"
    out.append(dict(id=i,prompt=q,seed=int(sd),face=None if r=="n" else f"m2/f{r}.png",scale=sc,mask=c,neg=NG[g]+", "+X.get(i,"")))
json.dump(out,open(sys.argv[1],"w"))
