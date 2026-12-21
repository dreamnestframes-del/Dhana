import subprocess, glob, os, sys
from concurrent.futures import ThreadPoolExecutor

U = "/root/.claude/uploads/d2c32a3f-0c21-5e64-a0f0-920c0da89d08"
S = "/tmp/claude-0/s/926816177332/scratchpad"
OUT = sys.argv[1]
FPS = 24
W, H = 1080, 1920
NARR = glob.glob(U + "/0f08b104*.wav")[0]
ORDER = ["ed520ac8", "0c0967ee", "54d3d1e9", "d677c185", "19949c98",
         "9b7ed1ad", "3ca962bd", "ce4b0009", "5b751195", "6f129d86"]
CLIPS = [glob.glob(f"{U}/{p}*.mp4")[0] for p in ORDER]
SRC = 15.04
TOTAL = 194.35
# scene cuts placed in the middle of narration pauses
CUTS = [21.0, 43.27, 61.5, 81.34, 99.64, 114.26, 132.06, 150.13, 172.05]

bounds = [0] + [round(c * FPS) for c in CUTS] + [round(TOTAL * FPS) + 1]
os.makedirs(f"{S}/seg", exist_ok=True)


def render(i):
    frames = bounds[i + 1] - bounds[i]
    dur = frames / FPS
    f = dur / SRC  # >1 = slow down
    seg = f"{S}/seg/s{i:02d}.mp4"
    vf = f"setpts=PTS*{f:.6f},"
    if f > 1.02:
        vf += "minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,"
    else:
        vf += "fps=24,"
    vf += (f"scale={W}:{H}:flags=lanczos,tpad=stop_mode=clone:stop_duration=2,"
           f"trim=end_frame={frames},setpts=PTS-STARTPTS,format=yuv420p")
    af = (f"aresample=48000,atempo={1/f:.6f},apad,atrim=duration={dur:.6f},"
          f"afade=t=in:d=0.04,afade=t=out:st={dur-0.06:.6f}:d=0.06")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", CLIPS[i],
                    "-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]",
                    "-frames:v", str(frames), "-r", "24", "-an",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    f"{S}/seg/s{i:02d}.mov"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", CLIPS[i], "-vn",
                    "-af", af, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
                    f"{S}/seg/s{i:02d}.wav"], check=True)
    print(f"clip {i+1}: {dur:.2f}s  speed {1/f:.2f}x", flush=True)


with ThreadPoolExecutor(2) as ex:
    list(ex.map(render, range(len(CLIPS))))

with open(f"{S}/seg/list.txt", "w") as fh:
    for i in range(len(CLIPS)):
        fh.write(f"file 's{i:02d}.mov'\n")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                "-i", f"{S}/seg/list.txt", "-c", "copy", f"{S}/seg/joined.mov"], check=True)
n = len(CLIPS)
TOT = bounds[-1] / FPS
ins = sum([["-i", f"{S}/seg/s{i:02d}.wav"] for i in range(n)], [])
bed = "".join(f"[{i+2}:a]" for i in range(n)) + f"concat=n={n}:v=0:a=1,volume=1.4[bed];"
# narration on top; the clips' own SFX underneath, ducked while the narrator speaks
fc = (bed +
    f"[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0,apad,atrim=duration={TOT:.4f},"
    "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,asplit=2[nar][sc];"
    "[bed][sc]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=300:makeup=1[duck];"
    f"[nar][duck]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95,"
    f"atrim=duration={TOT:.4f}[a]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{S}/seg/joined.mov", "-i", NARR] + ins +
               ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                "-movflags", "+faststart", OUT], check=True)
print("done", OUT)
