"""Generate a guide Tamil narration track + timeline.json.

The final voice is meant to be produced in ElevenLabs (see ELEVENLABS_PROMPT.md);
this script builds a timing-accurate guide voice so the 3D video can be cut to it.
"""
import json, os, re, subprocess, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(ROOT, "audio")
TEMPO = float(os.environ.get("TEMPO", "1.12"))
LEAD_IN = 0.6

def chunks(text, limit=180):
    parts = re.split(r"(?<=[,.?!])\s+", text)
    out, cur = [], ""
    for p in parts:
        if len(cur) + len(p) + 1 <= limit:
            cur = (cur + " " + p).strip()
        else:
            if cur: out.append(cur)
            cur = p
    if cur: out.append(cur)
    return out

def fetch(text, path):
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return
    url = "https://translate.google.com/translate_tts?ie=UTF-8&tl=ta&client=tw-ob&q=" + urllib.parse.quote(text)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for i in range(4):
        try:
            data = urllib.request.urlopen(req, timeout=30).read()
            open(path, "wb").write(data)
            return
        except Exception as e:
            print("retry", e); time.sleep(2 * (i + 1))
    sys.exit("tts failed")

def dur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", path]).decode().strip())

def main():
    nar = json.load(open(os.path.join(ROOT, "script", "narration.json")))
    raw = os.path.join(AUD, "raw"); os.makedirs(raw, exist_ok=True)
    seg_wavs, timeline, t = [], [], LEAD_IN
    for i, seg in enumerate(nar["segments"]):
        cs = chunks(seg["text"])
        wavs = []
        for j, c in enumerate(cs):
            mp3 = os.path.join(raw, f"s{i:02d}_{j}.mp3"); fetch(c, mp3)
            wav = mp3.replace(".mp3", ".wav")
            # trim leading/trailing silence, speed up a little for a lively short-form pace
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-af",
                            "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                            "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                            f"atempo={TEMPO},aresample=44100", "-ac", "1", wav], check=True)
            wavs.append(wav)
        seg_wav = os.path.join(raw, f"seg{i:02d}.wav")
        lst = os.path.join(raw, f"seg{i:02d}.txt")
        # tiny 0.12s breath between chunks of one line
        sil = os.path.join(raw, "sil012.wav")
        if not os.path.exists(sil):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                            "-t", "0.12", sil], check=True)
        with open(lst, "w") as f:
            for k, w in enumerate(wavs):
                if k: f.write(f"file '{sil}'\n")
                f.write(f"file '{w}'\n")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", seg_wav], check=True)
        d = dur(seg_wav)
        # caption chunks timed by character share
        caps, total = [], sum(len(c) for c in cs)
        ct = t
        for c in cs:
            cd = d * len(c) / total
            caps.append({"text": c, "start": round(ct, 3), "end": round(ct + cd, 3)})
            ct += cd
        timeline.append({"i": i, "scene": seg["scene"], "start": round(t, 3), "end": round(t + d, 3),
                         "text": seg["text"], "captions": caps, "wav": seg_wav})
        seg_wavs.append((seg_wav, t))
        t += d + seg["pause"] / TEMPO * 1.0
    total = t + 0.4
    # assemble narration with adelay
    inputs, filt = [], []
    for k, (w, st) in enumerate(seg_wavs):
        inputs += ["-i", w]
        ms = int(st * 1000)
        filt.append(f"[{k}]adelay={ms}|{ms}[a{k}]")
    filt.append("".join(f"[a{k}]" for k in range(len(seg_wavs))) + f"amix=inputs={len(seg_wavs)}:normalize=0,apad,atrim=0:{total:.3f}[out]")
    out = os.path.join(AUD, "narration_guide.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filt), "-map", "[out]",
                    "-ac", "1", "-ar", "44100", out], check=True)
    # scene ranges
    scenes = []
    for seg in timeline:
        if scenes and scenes[-1]["name"] == seg["scene"]:
            scenes[-1]["end"] = seg["end"]
        else:
            scenes.append({"name": seg["scene"], "start": seg["start"], "end": seg["end"]})
    # extend each scene to the start of the next
    for a, b in zip(scenes, scenes[1:]):
        a["end"] = b["start"]
    scenes[0]["start"] = 0.0
    scenes[-1]["end"] = round(total, 3)
    json.dump({"duration": round(total, 3), "scenes": scenes, "segments": timeline},
              open(os.path.join(ROOT, "web", "timeline.json"), "w"), ensure_ascii=False, indent=1)
    print(f"total {total:.2f}s")
    for s in scenes: print(f"  {s['name']:8s} {s['start']:7.2f} -> {s['end']:7.2f} ({s['end']-s['start']:.1f}s)")

if __name__ == "__main__":
    main()
