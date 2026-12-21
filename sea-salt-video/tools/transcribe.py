import json, sys
from faster_whisper import WhisperModel
m = WhisperModel(sys.argv[2] if len(sys.argv) > 2 else "medium", device="cpu", compute_type="int8", cpu_threads=4)
segs, info = m.transcribe(sys.argv[1], language="ta", word_timestamps=True, beam_size=5, vad_filter=False,
                          initial_prompt="கடல் தண்ணியை ஒரு தடவை டேஸ்ட் பண்ணிப் பார்த்திருக்கீங்களா? ரொம்ப உப்பா இருக்கும்.")
words = []
for s in segs:
    for w in s.words:
        words.append({"w": w.word, "s": round(w.start, 3), "e": round(w.end, 3)})
    print(f"{s.start:7.2f} {s.end:7.2f} {s.text}", flush=True)
json.dump(words, open("audio/voice_in/words.json", "w"), ensure_ascii=False, indent=0)
