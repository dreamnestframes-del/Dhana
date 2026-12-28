"""Tamil narration: one mp3 per line -> trimmed, sped-up wav; writes timeline.json."""
import json,subprocess,urllib.parse,os,sys,time
W=sys.argv[1]; SPEED=float(sys.argv[2]); os.makedirs(W,exist_ok=True)
L=json.load(open('narration.json')); t=0.35; out=[]
for i,(sc,tx) in enumerate(L):
    m=f'{W}/{i:02d}.mp3'; w=f'{W}/{i:02d}.wav'
    if not os.path.exists(m):
        assert len(tx)<200
        subprocess.run(['curl','-sf','-o',m,'https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl=ta&q='+urllib.parse.quote(tx)],check=True); time.sleep(.4)
    subprocess.run(['ffmpeg','-y','-v','error','-i',m,'-af',f'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,atempo={SPEED},aresample=48000','-ac','1',w],check=True)
    d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',w]))
    if out and out[-1]['sc']!=sc: t+=.22
    out.append(dict(i=i,sc=sc,tx=tx,t=round(t,3),d=round(d,3))); t+=d+.14
json.dump(out,open('timeline.json','w'),ensure_ascii=False,indent=0); print('total',t)
for o in out: print(o['i'],o['sc'],o['t'],o['d'])
