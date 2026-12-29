"""mix_live.py <voice.wav> <music.wav> <out.wav>: narration already in time (voice_cut.py) over a quiet music bed"""
import sys, subprocess, re, numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, sosfilt
from scipy.ndimage import uniform_filter1d as uf
v, r = sf.read(sys.argv[1]); X, SR = sf.read(sys.argv[2]); v = resample_poly(v, SR, r); V = np.zeros(len(X)); n = min(len(v), len(X)); V[:n] = v[:n]; V = sosfilt(butter(2, 70, 'high', fs=SR, output='sos'), V)
lufs = lambda p: float(re.findall(r'I:\s+(-?[\d.]+) LUFS', subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128=framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True).stderr)[-1])
def at(x, L): sf.write('/tmp/_l.wav', x, SR); return x*10**((L-lufs('/tmp/_l.wav'))/20)
V = at(V, -19); X = at(X, -31); k = int(.6*SR); act = np.clip(uf((np.sqrt(np.maximum(uf(V**2, 900), 0)) > .02).astype(float), k)*1.5, 0, 1); X *= 10**((4*(1-act))/20)[:, None]   # music rises 4 dB where nobody speaks; levels: voice 15 LU above the music
y = V[:, None]+X; p = np.abs(y).max(1); g = np.minimum(1, .84/np.maximum(uf(np.maximum(p, 1e-6), 1), 1e-6)); from scipy.ndimage import minimum_filter1d as mf; g = uf(mf(g, 700), 350); sf.write(sys.argv[3], y*g[:, None], SR); print('min limiter gain %.2f' % g.min())
