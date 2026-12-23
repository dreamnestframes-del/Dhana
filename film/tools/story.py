import subprocess,json,re
L=[(.6,6.7,"","மூணு வருஷமா மழை இல்ல. ஊரே பசியில வாடுது.","No rain for three years. The whole village is starving."),
(7.3,12.7,"","தாத்தாகிட்ட ஒரு மூடின பானை. யாரையும் தொட விடமாட்டார்.","Grandfather guards a sealed pot. He lets no one touch it."),
(13.3,18.2,"கயல்","தாத்தா, இந்தப் பானைக்குள்ள என்ன இருக்கு?","Kayal: Grandpa, what is inside this pot?"),
(18.9,25,"ஊரார்","கிழவன் தங்கத்தை ஒளிச்சு வெச்சிருக்கான்!","Villagers: The old man is hiding gold!"),
(25.9,28.9,"","மிச்சமிருந்த சோறு பேத்திக்கு…","The last of the rice goes to his granddaughter…"),
(29.1,32.5,"","தாத்தா பட்டினி. ஆனாலும் பானையைத் திறக்கல.","He goes hungry. Still, he does not open the pot."),
(33,35.5,"வியாபாரி","எவ்வளவு பணம் வேணும்? பானையைக் கொடு!","Merchant: Name your price. Give me the pot!"),
(35.7,39.1,"தாத்தா","இது விற்கிறதுக்கு இல்ல.","Grandfather: This is not for sale."),
(39.9,45,"","ஒரு நாள்… மழை வந்தது!","Then one day… the rain came!"),
(45.6,50.9,"","ஆனா விதைக்க, ஊர்ல யார்கிட்டயும் ஒரு விதைகூட இல்ல.","But no one in the village had a single seed left to sow."),
(51.8,57.5,"","அப்போதான் தாத்தா அந்தப் பானையைத் திறந்தார்…","Only then did Grandfather open the pot…"),
(58,60.6,"","உள்ளே இருந்தது… விதை நெல்!","Inside was… seed rice!"),
(60.8,64.6,"தாத்தா","இது தங்கம் இல்ல… நம்ம ஊரோட நாளைய சோறு.","This is not gold… it is our village’s food for tomorrow."),
(65.1,71.6,"","அந்த விதையை ஊருக்கே கொடுத்தார். எல்லா வயலும் விதைச்சாங்க.","He gave the seed to everyone. Every field was sown."),
(72.1,78.8,"","இன்னைக்கு… ஊரே பொன்னா விளைஞ்சிருக்கு.","Today… the whole village is golden with harvest.")]
s=open("cards.js").read()
a,b=s.index("const cards={"),s.index("(async()")
c="const cards={"+",".join(f"st{i:02d}:sub({json.dumps((f'<span style=color:#f1c56a>{w}:</span> “{t}”' if w else t),ensure_ascii=False)},{json.dumps(e,ensure_ascii=False)})" for i,(_,_,w,t,e) in enumerate(L))+"};\n"
s=s[:a]+c+s[b:]
s=s.replace(".t{font-size:44px;line-height:1.35}",".s{bottom:0!important;padding:90px 0 34px;background:linear-gradient(transparent,#000a 55%,#000c)}.t{font-size:54px;line-height:1.35;font-weight:500}")
open("cards_story.js","w").write(s);subprocess.run(["node","cards_story.js"],check=True)
src=open("final.py").read().replace('if k=="10":','if False:').replace("'if","'if")
open("final_clean.py","w").write(src)
subprocess.run(["../v/bin/python","-c","import sys;sys.argv=['x'];exec(open('final_clean.py').read().split('if __name__')[0]);one([s for s in S if s[0]=='10'][0])"],check=True)
inp=["-f","concat","-i","fin/l.txt","-i","/home/user/Dhana/film/paanai-final.mp4"];f="";v="0:v"
for i,(x,y,*_) in enumerate(L):
    d=y-x;inp+=["-loop","1","-r","24","-t",f"{d:.2f}","-i",f"card_st{i:02d}.png"]
    f+=f"[{i+2}:v]format=rgba,fade=t=in:d=0.25:alpha=1,fade=t=out:st={d-.25:.2f}:d=0.25:alpha=1,setpts=PTS+{x}/TB[c{i}];[{v}][c{i}]overlay=eof_action=pass:format=auto[o{i}];";v=f"o{i}"
f+=f"[{v}]format=yuv420p[v]"
O="/home/user/Dhana/film/paanai-final-story.mp4"
subprocess.run(["ffmpeg","-y","-loglevel","error",*inp,"-filter_complex",f,"-map","[v]","-map","1:a","-c:v","libx264","-crf","22","-preset","medium","-c:a","copy","-t","89.125","-movflags","+faststart",O],check=True)
fs="+".join(f"eq(n\\,{int((x+y)/2*24)})" for x,y,*_ in L)
subprocess.run(["ffmpeg","-y","-loglevel","error","-i",O,"-vf",f"select={fs},scale=900:-1,tile=2x8","-frames:v","1","-fps_mode","vfr","q4.png"],check=True)
