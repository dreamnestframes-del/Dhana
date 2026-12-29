"""music.py <out.wav>: original score + ambience + transition effects, synthesised from scratch"""
import sys, json, os, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100; H = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(os.environ.get('DUR', H+'/durations.json'))); MILD = 'MILD' in os.environ; ids = list(D); st = np.r_[0, np.cumsum(list(D.values()))]; T = st[-1]; N = int(T*SR); r = np.random.default_rng(3)
L = np.zeros((N+SR*8, 2)); send = np.zeros_like(L)
def add(x, t, g=1., pan=0., rev=.4):
    i = int(t*SR); n = min(len(x), len(L)-i)
    if n <= 0 or i < 0: return
    s = x[:n, None]*np.array([np.sqrt((1-pan)/2), np.sqrt((1+pan)/2)])*g; L[i:i+n] += s; send[i:i+n] += s*rev
flt = lambda x, f, k: sosfilt(butter(2, f, k, fs=SR, output='sos'), x)
def env(n, a, d): e = np.ones(n); a, d = int(a*SR), int(d*SR); e[:a] = np.linspace(0, 1, a); e[-d:] *= np.linspace(1, 0, d); return e
mid = lambda m: 440*2**((m-69)/12)
def pad(m, d, br=700):
    n = int(d*SR); t = np.arange(n)/SR; x = sum(np.sin(2*np.pi*mid(m)*q*k*t+r.uniform(0, 6))/k**1.5 for k in range(1, 7) for q in (.997, 1., 1.004)); return flt(x, br, 'low')*env(n, d*.3, d*.4)*.05
def oud(m, d=1.6):
    f = mid(m); n = int(d*SR); p = int(SR/f); b = flt(r.uniform(-1, 1, p+200), 3800, 'low')[200:]; y = np.zeros(n); y[:p] = b
    for i in range(p, n, p): k = min(p, n-i); s = y[i-p:i]; y[i:i+k] = (.996*(.5*s+.5*np.roll(s, 1)))[:k]
    return y*env(n, .002, .3)
def ney(m, d):
    n = int(d*SR); t = np.arange(n)/SR; vb = 1+.006*np.sin(2*np.pi*5.1*t)*np.clip(t-.35, 0, 1); ph = 2*np.pi*np.cumsum(mid(m)*vb)/SR; e = env(n, min(.18, d/3), min(.35, d/2)); br = flt(flt(r.normal(0, 1, n), mid(m)*1.5+800, 'low'), 500, 'high'); return (np.sin(ph)+.32*np.sin(2*ph)+.12*np.sin(3*ph)+.35*br)*e*.16
def dum(g=1): n = int(.7*SR); t = np.arange(n)/SR; return (np.sin(2*np.pi*(62*t+9*(1-np.exp(-t*28))))*np.exp(-t*6.5)+.12*flt(r.normal(0, 1, n), 900, 'low')*np.exp(-t*45))*g
def tek(g=1): n = int(.12*SR); t = np.arange(n)/SR; return flt(r.normal(0, 1, n), 1900, 'high')*np.exp(-t*60)*g*.5
def boom(): n = int(3.2*SR); t = np.arange(n)/SR; return (np.sin(2*np.pi*(34*t+14*(1-np.exp(-t*7))))*np.exp(-t*1.5)+.25*flt(r.normal(0, 1, n), 180, 'low')*np.exp(-t*2.2))
def whoosh(d=1.5): n = int(d*SR); x = r.normal(0, 1, n); e = np.linspace(0, 1, n)**3*env(n, .1, .12); return (flt(x, 900, 'low')*.5+flt(x, 2500, 'high')*.12)*e
# D Phrygian-dominant (Hijaz): D Eb F# G A Bb C
SC = [50, 51, 54, 55, 57, 58, 60, 62, 63, 66, 67, 69, 70, 72, 74]
mood = dict.fromkeys([i[:2] for i in ids], 'mild') if MILD else dict(zip([i[:2] for i in ids], 'awe awe grand star travel drive drive tense grand dark dark grand awe tense drive dark tense tense tense grand'.split()))
for k, i in enumerate(ids):
    a, b = st[k], st[k+1]; d = b-a; m = mood[i[:2]]
    ch = [(38, 50, 57, 60), (38, 50, 57, 63), (43, 50, 55, 58), (39, 50, 55, 58)][k % 4] if MILD else {'awe': (38, 50, 57), 'grand': (38, 50, 54, 57, 62), 'star': (38, 50, 57, 63), 'travel': (43, 50, 55, 58), 'drive': (38, 50, 57, 60), 'tense': (39, 50, 51, 57), 'dark': (38, 39, 50)}[m]
    for n_ in ch: add(pad(n_, d+2.4, 1100 if m == 'grand' else 650), max(0, a-1.2), .9, r.uniform(-.5, .5), .5)
    add(boom(), a, .12 if MILD else .42 if k else .55, 0, .5); 
    if k: add(whoosh(), max(0, a-1.45), .10 if MILD else .32, 0, .3)
    q = 60/92/2; steps = int(d/q)
    if m in ('drive', 'travel', 'grand'):
        for s in range(steps):
            u = s % 8; t = a+s*q; f = .75 if m == 'grand' else 1
            if u in (0, 3) : add(dum(), t, .30*f, -.1, .2)
            if u in (1, 4, 6): add(tek(), t, .20*f, .3, .25)
            if u == 7 and r.random() < .5: add(tek(), t, .12*f, -.3, .25); add(tek(), t+q/2, .12*f, .3, .25)
    if m in ('drive', 'travel'):
        p = 7
        for s in range(steps):
            if r.random() < .62: p = int(np.clip(p+r.integers(-2, 3), 2, 12)); add(oud(SC[p], 1.2), a+s*q, .16, -.35, .35)
    elif m in ('tense', 'dark'):
        for s in np.arange(0, d-1, .92): add(dum(.5), a+s, .22, 0, .4); add(dum(.35), a+s+.24, .2, 0, .4)
        for _ in range(int(d/4)): add(oud(SC[r.integers(0, 5)], 2.4), a+r.uniform(1, d-2), .15, r.uniform(-.7, .7), .9)
    if m in ('awe', 'grand', 'star', 'travel', 'dark'):
        t = a+1.; p = int(r.integers(7, 10))
        while t < b-2: dd = float(r.choice([.6, .9, 1.4, 2.1])); add(ney(SC[p], dd+.3), t, .22 if m != 'dark' else .15, .25, .9); p = int(np.clip(p+r.choice([-2, -1, -1, 1, 1, 2]), 5, 13)); t += dd+(r.uniform(.3, 1.6) if r.random() < .35 else 0)
    if MILD:   # quiet mystery bed: soft plucked figure, distant heartbeat, a few flute sighs
        q = .62; fig = [ch[1]+12, ch[2]+12, ch[3]+12, ch[2]+12, ch[1]+12, 63, 62, ch[2]+12]
        for s in range(int(d/q)):
            if s % 8 != 7: add(flt(oud(fig[s % 8], 2.), 1500, 'low'), a+s*q, .10 if s % 4 else .14, .45*np.sin(s*.8), .9)
            if s % 4 == 0: add(dum(.5), a+s*q, .10, 0, .4); add(dum(.35), a+s*q+.22, .08, 0, .4)
        for t in np.arange(a+2.5, b-3, 6.5): p = int(r.integers(6, 11)); add(ney(SC[p], 1.8), t, .10, .3, 1.); add(ney(SC[p-1], 2.4), t+1.7, .09, .3, 1.)
    # ambience
    n = int((d+.8)*SR); t = np.arange(n)/SR; nz = r.normal(0, 1, n); o = i[:2]; ev = env(n, .5, .5)
    if o in ('01', '02', '03', '07', '08', '09', '20', '06', '04'): add(flt(nz, 420, 'low')*(.6+.4*np.sin(t*.9+k))*ev, a, .11, .1, .1)
    elif o == '05': add(flt(flt(nz, 1500, 'low'), 200, 'high')*(.55+.45*np.sin(t*2.2))*ev, a, .10, 0, .1)
    elif o == '17': add((flt(nz, 600, 'low')*.5+.25*np.sign(np.sin(2*np.pi*88*t))*flt(np.abs(nz), 9, 'low'))*ev*np.clip((d*.75-t), 0, 1), a, .06, 0, .3)
    else:
        add(flt(nz, 160, 'low')*ev, a, .22, 0, .3)
        for _ in range(int(d*9)): n2 = int(.02*SR); add(flt(r.normal(0, 1, n2), 1500, 'high')*np.exp(-np.arange(n2)/SR*300), a+r.uniform(0, d), r.uniform(.01, .05), r.uniform(-.5, .5), .2)
    if o == '18':
        for s in np.arange(.5, d-1, .28): n2 = int(.35*SR); tt = np.arange(n2)/SR; f = r.uniform(1800, 4200); add(np.sin(2*np.pi*(f*tt-f*tt*tt))*np.exp(-tt*14), a+s, .022, r.uniform(-.9, .9), .8)
n = int(3.2*SR); ir = r.normal(0, 1, (n, 2))*np.exp(-np.arange(n)/SR*2.1)[:, None]; ir[:, 0] = flt(ir[:, 0], 3800, 'low'); ir[:, 1] = flt(ir[:, 1], 3800, 'low'); ir /= np.sqrt((ir**2).sum(0)); w = np.stack([fftconvolve(send[:, c], ir[:, c])[:len(L)] for c in (0, 1)], 1)
x = (L+w*.55)[:N]; x = np.tanh(x/np.abs(x).max()*1.8)*.55; f = int(1.2*SR); x[-f:] *= np.linspace(1, 0, f)[:, None]; x[:f//2] *= np.linspace(0, 1, f//2)[:, None]; sf.write(sys.argv[1], x, SR); print('music', len(x)/SR)
