"""Build the final 1080x1920 video, cut shot-by-shot to the narration.

Every shot is a piece of one source clip placed on the narration line that
describes it (timings come from a Whisper transcript of the narration).
Each shot is slowed or sped up to fill its slot exactly; slow motion uses
motion interpolation. The clips' own sound effects stay under the
narration and duck while the narrator speaks.

Usage: python3 build_video.py <uploads_dir> <work_dir> <output.mp4>
"""
import glob
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

U, S, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
FPS, W, H = 24, 1080, 1920
NARR = glob.glob(U + "/0f08b104*.wav")[0]
ORDER = ["ed520ac8", "0c0967ee", "54d3d1e9", "d677c185", "19949c98",
         "9b7ed1ad", "3ca962bd", "ce4b0009", "5b751195", "6f129d86"]
CLIP = {i + 1: glob.glob(f"{U}/{p}*.mp4")[0] for i, p in enumerate(ORDER)}
TOTAL = 194.375

# (narration start, clip, clip in, clip out, what is said / shown)
SHOTS = [
    (0.00,   1, 0.0, 10.0, "ஒரு காலத்தில் ஒரு சின்ன கிராமத்தில் ஒரு கிழவன் | village, old man in garden"),
    (14.80,  1, 10.0, 15.0, "தக்காளி நிறத்தில் ஒரு பழைய சட்டை | old man in red shirt, close-up"),
    (21.00,  2, 0.0, 5.0,  "வீட்டைச் சுற்றி தக்காளிச் செடிகள் | tomato plants around the house"),
    (27.01,  2, 5.0, 8.6,  "ஆனால் ஒரு பயங்கரமான கதை | house, shadow in the window"),
    (33.62,  2, 8.6, 15.0, "அமாவாசை இரவு அவனுடைய தோட்டத்தில் | old man walks out of the fog, red eyes"),
    (43.26,  3, 0.0, 3.0,  "ஒரு நாள் புதிதாக வந்த இளைஞன் | young man walks in"),
    (49.78,  3, 3.0, 5.0,  "பேய் பிசாசு நம்பிக்கை இல்லை | young man at the gate"),
    (54.75,  3, 5.0, 8.0,  "12 மணிக்கு தனியாக நுழைந்தான் | pushes the gate, enters"),
    (61.50,  4, 0.0, 2.5,  "தோட்டம் முழுவதும் இருட்டு | walking in dark garden"),
    (65.86,  3, 8.0, 10.5, "காற்றே இல்லாமல் மரங்கள் அசைந்தன | looking around, fog moving"),
    (71.67,  4, 3.0, 7.0,  "பின்னால் ஒரு வயதான குரல் | young man's frightened face"),
    (76.27,  3, 10.5, 15.0, "யாருடா நீ? என் தோட்டத்துக்குள் | old man appears behind him"),
    (81.33,  4, 9.5, 15.0, "திரும்பிப் பார்த்தான், கிழவன் நின்றான் | old man standing in the fog"),
    (86.41,  5, 3.0, 7.5,  "முகம் முழுவதும் சுருக்கம், கண்கள் சிவந்து | wrinkled face, red eyes"),
    (93.62,  5, 0.0, 3.0,  "இளைஞன் பயந்து கேட்டான் | young man faces old man"),
    (99.64,  5, 7.5, 12.0, "சிரித்தான் ஹா ஹா ஹா, நான்தான் தக்காளிக் கிழவன் | laughing close-up"),
    (109.08, 5, 12.0, 15.04, "யாரும் திரும்பிப் போனதில்லை | grin, young man shocked"),
    (114.26, 6, 3.4, 4.9,  "மின்னல் | lightning"),
    (117.06, 6, 0.0, 3.4,  "அந்த வெளிச்சத்தில் இளைஞன் பார்த்தான் | young man in the rain looks up"),
    (121.28, 6, 5.0, 15.04, "கால்கள் தரையில் இல்லை, தலைகீழாக தொங்கினான் | hanging upside down"),
    (132.06, 7, 0.0, 3.0,  "பயத்தில் ஓடினான் | young man running"),
    (137.96, 7, 3.0, 10.5, "நில்லுடா, ஒரு தக்காளியாவது சாப்பிட்டுட்டு போ | ghost offers a tomato"),
    (146.36, 7, 10.5, 15.0, "திரும்பிப் பார்க்கவே இல்லை | runs away into the fog"),
    (150.13, 8, 0.8, 5.5,  "மறுநாள் காலை ஊர்மக்கள் வந்தார்கள் | villagers walk in"),
    (153.98, 8, 5.5, 12.5, "பழைய சிவப்பு சட்டை மட்டும் கிடந்தது | red shirt on the ground, picked up"),
    (159.67, 9, 1.0, 4.5,  "தோட்டத்திலிருந்த தக்காளிகள் | tomato plants"),
    (163.10, 9, 4.5, 9.0,  "மனித முகம் போல மாறியிருந்தன | tomatoes with faces"),
    (166.54, 9, 9.0, 11.5, "ஒரு தக்காளியின் முகம் | one face opens its eyes"),
    (169.23, 9, 11.5, 15.04, "மெதுவாகச் சிரித்தது | tomato face smiles"),
    (172.05, 10, 0.0, 2.5,  "அதிலிருந்து அந்த ஊரில் | moonlit garden"),
    (175.78, 10, 2.5, 7.0,  "அமாவாசை இரவில் தோட்டத்தின் பக்கம் போனால் | old man approaches"),
    (182.47, 10, 7.0, 10.0, "தக்காளி வாங்கிக்கிறியா? | red eyes, holds out a tomato"),
    (187.06, 10, 10.0, 14.25, "அந்தக் குரல்... தக்காளிக் கிழவன் | final close-up"),
]

os.makedirs(f"{S}/shots", exist_ok=True)
starts = [round(s[0] * FPS) for s in SHOTS] + [round(TOTAL * FPS)]


def atempo_chain(t):
    parts = []
    while t < 0.5:
        parts.append("atempo=0.5")
        t /= 0.5
    while t > 2.0:
        parts.append("atempo=2.0")
        t /= 2.0
    parts.append(f"atempo={t:.6f}")
    return ",".join(parts)


def render(k):
    _, c, a, b, _ = SHOTS[k]
    frames = starts[k + 1] - starts[k]
    dur = frames / FPS
    speed = (b - a) / dur
    vf = f"trim=start={a}:end={b},setpts=(PTS-STARTPTS)/{speed:.6f},"
    if speed < 0.97:
        vf += "minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,"
    else:
        vf += "fps=24,"
    vf += (f"scale={W}:{H}:flags=lanczos,tpad=stop_mode=clone:stop_duration=3,"
           f"trim=end_frame={frames},setpts=PTS-STARTPTS,format=yuv420p")
    if k == len(SHOTS) - 1:
        vf += f",fade=t=out:st={dur - 0.6:.3f}:d=0.6"
    af = (f"atrim=start={a}:end={b},asetpts=PTS-STARTPTS,aresample=48000,"
          f"{atempo_chain(speed)},apad,atrim=duration={dur:.6f},"
          f"afade=t=in:d=0.05,afade=t=out:st={dur - 0.08:.6f}:d=0.08")
    base = f"{S}/shots/s{k:02d}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", CLIP[c], "-filter_complex",
                    f"[0:v]{vf}[v]", "-map", "[v]", "-frames:v", str(frames), "-r", "24",
                    "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    base + ".mov"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", CLIP[c], "-vn", "-af", af,
                    "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", base + ".wav"],
                   check=True)
    print(f"shot {k+1:2d} @ {SHOTS[k][0]:6.2f}s  clip {c} {a:5.2f}-{b:5.2f}  "
          f"speed {speed:.2f}x  {SHOTS[k][4]}", flush=True)


with ThreadPoolExecutor(3) as ex:
    list(ex.map(render, range(len(SHOTS))))

n = len(SHOTS)
with open(f"{S}/shots/list.txt", "w") as fh:
    fh.writelines(f"file 's{k:02d}.mov'\n" for k in range(n))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i",
                f"{S}/shots/list.txt", "-c", "copy", f"{S}/shots/joined.mov"], check=True)

TOT = starts[-1] / FPS
ins = sum([["-i", f"{S}/shots/s{k:02d}.wav"] for k in range(n)], [])
fc = ("".join(f"[{k+2}:a]" for k in range(n)) + f"concat=n={n}:v=0:a=1,volume=1.4[bed];"
      f"[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0,apad,atrim=duration={TOT:.4f},"
      "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,asplit=2[nar][sc];"
      "[bed][sc]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=300:makeup=1[duck];"
      "[nar][duck]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95,"
      f"atrim=duration={TOT:.4f}[a]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{S}/shots/joined.mov", "-i", NARR]
               + ins + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                        "-movflags", "+faststart", OUT], check=True)
print("done", OUT)
