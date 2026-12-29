"""post.py <shot 01..20> <render dir> <out.mp4>: motion-vector interpolation to 24 fps, 1080p, haze, grade, dust, captions"""
import sys, os, json, math, subprocess, numpy as np, cv2, OpenEXR
from PIL import Image, ImageDraw, ImageFont
cv2.setNumThreads(1)
sid, rd, out = sys.argv[1:4]; H = os.path.dirname(os.path.abspath(__file__)); FONT = os.environ['TAFONT']; FPS = 24; OW, OH = 1920, 1080
S = [x for x in json.load(open(H+'/script.json')) if x['id'][:2] == sid][0]; D = json.load(open(os.environ.get('DUR', H+'/durations.json')))[S['id']]; TAIL = 0 if sid == '20' else .5
M = json.load(open(f'{rd}/{sid}/meta.json')); K = M['K']; rng = np.random.default_rng(int(sid)); IN = sid in ('10', '11', '12', '13', '14', '16', '17', '19'); limit = int(os.environ.get('LIMIT', 0))
SP = min((M['D']-.7+TAIL)/(D+TAIL), {'06': 1.15, '08': 9, '15': 9, '17': 9}.get(sid, 1.25))   # playback speed when the narration is shorter than the shot was rendered for (the rest is trimmed)
_c = {}; HD = sid+'h'   # NNh/: opening frames rendered at 24 fps (render_all.sh), used as they are
def key(i, sub=sid):
    i = (min(i, M['N']-1)+10**6) if sub == sid else i
    if i in _c: return _c[i]
    for k in [k for k in _c if k < i-1]: del _c[k]
    fn = f'{rd}/{sub}/{i % 10**6:04d}'; im = cv2.imread(fn+'.png').astype(np.float32); ch = OpenEXR.File(fn+'.exr', separate_channels=True); ch = {k: c for q in ch.parts for k, c in q.channels.items()}
    g = lambda e: next(ch[k].pixels for k in ch if k.endswith(e)).astype(np.float32); z = g('Depth.Z')
    v = [np.nan_to_num(g('Vector.'+c)) for c in 'XYZW']
    if M['haze']:
        d, col = M['haze']; f = (1-np.exp(-(np.minimum(z, 1e5)/d)**1.4))*.72; sk = z > 15000; f[sk] = 0; b = cv2.GaussianBlur(f, (0, 0), 3, sigmaY=16)
        lo = np.argmax(~sk[::-1], 0); f = np.where(sk, np.minimum(b*1.5, .72), f); f = cv2.GaussianBlur(f, (0, 0), .8)[..., None]; im = im*(1-f)+np.array(col[::-1], np.float32)*235*f
    # the nearest surface in 3x3 also owns the antialiased rim, so an outline travels with its object
    z = np.minimum(z, 1e5); zp = np.pad(z, 1, mode='edge'); id_ = np.pad(np.arange(z.size).reshape(z.shape), 1, mode='edge'); zb, ib = z.copy(), id_[1:-1, 1:-1].copy()
    for a in range(3):
        for b in range(3): n = zp[a:a+z.shape[0], b:b+z.shape[1]]; m = n < zb*.985; zb[m] = n[m]; ib[m] = id_[a:a+z.shape[0], b:b+z.shape[1]][m]
    _c[i] = (im, zb, [c.ravel()[ib] for c in v]); return _c[i]
def interp(x, sub=sid):
    i = min(int(x), M['N']-2) if sub == sid else int(x); w = x-i; A, zA, vA = key(i, sub); B, zB, vB = key(i+1, sub)
    if w < 1e-3 or any(i < c*K <= i+1+1e-6 for c in M.get('cuts', [])): return A
    h, wd = zA.shape; X, Y = np.meshgrid(np.arange(wd, dtype=np.float32), np.arange(h, dtype=np.float32)); R = lambda s, u, v: cv2.remap(s, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    def warp(I, Z, fx, fy, k, SX, SY):
        # start from a forward splat (nearest surface wins), so small fast objects are found too
        tx = X-k*fx*SX; ty = Y-k*fy*SY; o = np.flatnonzero((tx > -.5) & (tx < wd-.5) & (ty > -.5) & (ty < h-.5)); o = o[np.argsort(-Z.ravel()[o], kind='stable')]
        q = np.rint(ty.ravel()[o]).astype(np.int64)*wd+np.rint(tx.ravel()[o]).astype(np.int64); src = np.full(h*wd, -1, np.int64); src[q] = o; src = src.reshape(h, wd)
        zs = np.where(src >= 0, Z.ravel()[src], 1e9).astype(np.float32); K3 = np.ones((3, 3), np.uint8); bad = (src < 0) | (zs > cv2.dilate(cv2.erode(zs, K3), K3)*1.02); hole = bad.astype(np.float32)   # holes and far pixels peeking through
        # moved pixels use their own vector (no blending across silhouettes); gaps are filled from the neighbours or, in tunnels, solved iteratively
        sx, sy = np.where(bad, 0, k*fx.ravel()[src]*SX).astype(np.float32), np.where(bad, 0, k*fy.ravel()[src]*SY).astype(np.float32); wt = cv2.boxFilter(1-hole, -1, (3, 3))
        fu, fv = (cv2.boxFilter(d, -1, (3, 3))/np.maximum(wt, 1e-6) for d in (sx, sy)); zg = np.where(bad, 1e9, zs); lo_ = cv2.erode(zg, K3); hi_ = cv2.dilate(np.where(bad, 0, zs), K3); same = (wt > .2) & (hi_ < lo_*1.03)
        bu, bv = cv2.blur(sx, (31, 31)), cv2.blur(sy, (31, 31)); bw = np.maximum(cv2.blur(1-hole, (31, 31)), 1e-3)
        u = X+np.where(~bad, sx, np.where(same, fu, bu/bw)); v = Y+np.where(~bad, sy, np.where(same, fv, bv/bw)); u, v = u.astype(np.float32), v.astype(np.float32); ok = np.where(~bad, 1, np.where(same, .8, .01)).astype(np.float32)
        if IN:
            p, q = u, v
            for _ in range(16):
                u0, v0 = p, q; p, q = p+.4*(X+k*R(fx, p, q)*SX-p), q+.4*(Y+k*R(fy, p, q)*SY-q)
            g = bad & ~same; ok[g] = np.exp(-(np.hypot(p-u0, q-v0)/1.5)**2)[g]; u = np.where(g, p, u); v = np.where(g, q, v); ok *= np.clip(np.minimum(np.minimum(u, wd-1-u), np.minimum(v, h-1-v))/70, 0, 1)
        ok *= (u > -1) & (u < wd) & (v > -1) & (v < h)
        # distrust pixels nothing moved to, and far-side pixels touching a silhouette (their colour is mixed)
        mn = cv2.erode(Z, K3); far = (Z > mn*1.03).astype(np.float32); ok = ok*(1-.98*np.clip(R(far, u, v)*1.5, 0, 1))
        return cv2.remap(I, u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), R(Z, u, v), ok
    a, za, oa = warp(A, zA, vA[2], vA[3], w, *SG['A'][1:]); b, zb, ob = warp(B, zB, vB[0], vB[1], 1-w, *SG['B'][1:])
    if sid in ('10', '17'):   # the lamp travels with the camera: keep its pool of light fixed on screen
        bl = lambda q: cv2.resize(cv2.GaussianBlur(cv2.resize(q, (160, 90), interpolation=cv2.INTER_AREA), (0, 0), 7), (wd, h))+4
        L = (1-w)*bl(A)+w*bl(B); a = a*np.clip(L/bl(a), .3, 3); b = b*np.clip(L/bl(b), .3, 3)
    if not IN:   # guessed (uncovered) pixels must not win by looking nearer: that repeats people beside themselves
        ga, gb = cv2.dilate((oa < .3).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, cv2.dilate((ob < .3).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; ga &= oa < ob; gb &= ob < oa
        both = (oa < .3) & (ob < .3); za, zb = np.where(both, zb, np.where(ga, zb, za)), np.where(both, za, np.where(gb, za, zb))
    r = np.log((za+1e-3)/(zb+1e-3)); near = 1/(1+np.exp(np.clip(r*30, -30, 30)))      # 1: A nearer
    dis = np.clip((abs(r)-(.5 if IN else .12))/.2, 0, 1); wa = (1-w)*(1-dis)+near*dis; wa = wa*(oa+1e-4); wb = (w*(1-dis)+(1-near)*dis)*(ob+1e-4); wa = cv2.GaussianBlur(wa/(wa+wb), (0, 0), .7)[..., None]
    o = np.clip(a*wa+b*(1-wa), 0, 255); lost = cv2.dilate(((oa < .3) & (ob < .3)).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)   # seen in neither frame: smooth over specks
    if sid == '06':   # stray dots around moving people: replace outliers near uncertain areas by the local median
        band = cv2.dilate(((oa < .3) | (ob < .3)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        for ks in (7, 5):
            q = o.astype(np.uint8); md = np.dstack([cv2.medianBlur(q[..., c], ks) for c in range(3)]).astype(np.float32); e = np.abs(o-md).max(2); g = (cv2.GaussianBlur((band & (e > np.maximum(7, .12*md.max(2)))).astype(np.float32), (0, 0), .7)*1.6).clip(0, 1)[..., None]; o = o*(1-g)+md*g
    lost = cv2.GaussianBlur(lost, (0, 0), .8)[..., None]; return o*(1-lost)+cv2.medianBlur(o.astype(np.uint8), 5).astype(np.float32)*lost
SG = {'A': (0, 1, -1), 'B': (0, -1, 1)}   # sign convention of Cycles' forward and backward vectors (measured)

def text_rgba(t, size, fill, sh=True, wght=700):
    f = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM); f.set_variation_by_axes([100, wght]) if False else None
    try: f.set_variation_by_name('Bold')
    except Exception: pass
    x0, y0, x1, y1 = f.getbbox(t); w, h = x1-x0+60, y1-y0+60; im = Image.new('L', (w, h)); ImageDraw.Draw(im).text((30-x0, 30-y0), t, font=f, fill=255); a = np.asarray(im, np.float32)/255
    s = np.clip(cv2.GaussianBlur(a, (0, 0), 9)*1.7, 0, .75) if sh else a*0; return a, np.maximum(s, a), np.array(fill[::-1], np.float32)
def put(fr, T, x, y, al):
    a, s, c = T; h, w = a.shape; x, y = int(x), int(y); x0, y0 = max(0, x), max(0, y); x1, y1 = min(OW, x+w), min(OH, y+h)
    if x1 <= x0 or y1 <= y0 or al <= 0: return
    q = (slice(y0-y, y1-y), slice(x0-x, x1-x)); a, s = a[q][..., None]*al, s[q][..., None]*al; r = fr[y0:y1, x0:x1]; r[:] = r*(1-s)+c*a
gold = (255, 214, 130); cap = text_rgba(S['cap'], 50, (255, 246, 226)) if S['cap'] else None; labs = [(text_rgba(t, 92 if len(t) < 5 else 40, gold), a, b) for t, a, b in M['text']]
OFF = {'08': [(560, -50), (470, -20)], '09': [(-300, 30), (-300, 14), (-210, 34)]}.get(sid, [(0, 0)]*9)   # label nudges, px
if sid == '09': labs = [(T, a, 13.) for T, a, b in labs]
title = [text_rgba('பிரமிடின் உள்ளே', 118, gold), text_rgba('4500 வருட ரகசியம்', 50, (255, 246, 226))] if sid == '01' else None
fade = lambda t, a, b, d=.5: max(0, min(1, (t-a)/d, (b-t)/d))
yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32); vig = 1-.36*np.clip(((xx/OW-.5)**2*1.1+(yy/OH-.5)**2*1.3)*2.2, 0, 1)[..., None]
nd = 130 if IN else 0; dp = np.c_[rng.uniform(0, OW, nd), rng.uniform(0, OH, nd), rng.uniform(.8, 3.6, nd), rng.uniform(0, 6.3, nd), rng.uniform(.15, .75, nd)]; grain = [rng.normal(0, 2.1, (OH, OW, 1)).astype(np.float32) for _ in range(6)]
N = round((D+TAIL)*FPS); N = min(N, limit) if limit else N
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-threads', '1', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
for n in range(int(os.environ.get("START", 0)), N):
    t = n/FPS; u = t*SP; x = min(u*K, M['N']-1.001); fr = interp(u*24, HD) if os.path.exists(f'{rd}/{HD}/{int(u*24)+1:04d}.png') else interp(x); fr = cv2.resize(fr, (OW, OH), interpolation=cv2.INTER_LANCZOS4); fr = fr+.55*(fr-cv2.GaussianBlur(fr, (0, 0), 1.6))
    if IN: fr *= 1+.03*math.sin(t*9.1)*math.sin(t*5.3+1)+.02*math.sin(t*17.7)
    fr = np.clip(fr, 0, 255); br = cv2.GaussianBlur(cv2.resize(np.maximum(fr-175, 0), (480, 270), interpolation=cv2.INTER_AREA), (0, 0), 9); fr += .55*cv2.resize(br, (OW, OH))
    f = np.clip(fr/255, 0, 1); f = f+(f*f*(3-2*f)-f)*(.22 if IN else .5); g = f.mean(2, keepdims=True); f = g+(f-g)*(.94 if IN else 1.16); fr = f*vig*255
    for d in dp:
        px, py = (d[0]+14*t*math.sin(d[3])+18*math.sin(t*.5+d[3])) % OW, (d[1]-7*t+12*math.cos(t*.4+d[3])) % OH; r = int(d[2]*3)+2; a, b = int(px), int(py)
        if r < a < OW-r and r < b < OH-r:
            q = np.mgrid[-r:r+1, -r:r+1]; fr[b-r:b+r+1, a-r:a+r+1] += (np.exp(-(q**2).sum(0)/(d[2]**2))*d[4]*(.6+.4*math.sin(t*1.3+d[3]))*75)[..., None]*np.array([.55, .8, 1.])
    for (T, a, b), j in zip(labs, range(99)):
        i = int(x); w = x-i; p = np.array(M['labels'][i][j]); q = np.array(M['labels'][min(i+1, M['N']-1)][j]); p = p+(q-p)*w; put(fr, T, p[0]*OW-T[0].shape[1]/2+OFF[j][0], (1-p[1])*OH-T[0].shape[0]/2+OFF[j][1], fade(u, a, min(b, D*SP)))
    if cap and not title:
        al = fade(t, .7, min(7.2, D-.3)); e = 1-(1-min(1, max(0, (t-.7)/.7)))**3
        if al > 0: h = cap[0].shape[0]; y = (118 if 'CAPTOP' in os.environ else 938)-h//2; fr[y+26:y+h-26, 96:102] = fr[y+26:y+h-26, 96:102]*(1-al)+np.array(gold[::-1])*al; put(fr, cap, 92-26*(1-e)+4, y, al)
    if title:
        for T, y, a in ((title[0], 700, 6.6), (title[1], 860, 7.3)): put(fr, T, (OW-T[0].shape[1])/2, y-(130 if 'CAPTOP' in os.environ else 0), fade(t, a/SP, D+.4, .9))
    fr = fr+grain[n % 6]
    if sid == '01': fr *= min(1, t/.8)
    if sid == '20': fr *= min(1, max(0, (D-t)/1.2))
    ff.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
ff.stdin.close(); ff.wait(); print(sid, 'done', N, flush=True)
