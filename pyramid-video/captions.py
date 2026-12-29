"""captions.py <runs.json> <NotoSansTamil.ttf> <out.ass>: running captions, white with the spoken word in yellow (writes <out dir>/fonts/ too)"""
import sys, json, os, re
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
rj, font, out = sys.argv[1:4]; fd = os.path.join(os.path.dirname(os.path.abspath(out)), 'fonts'); os.makedirs(fd, exist_ok=True)
f = TTFont(font)
if 'fvar' in f: f = instancer.instantiateVariableFont(f, {a.axisTag: 700 if a.axisTag == 'wght' else a.defaultValue for a in f['fvar'].axes})
for n in f['name'].names:
    if n.nameID in (1, 4, 6, 16): n.string = 'CapTamil'
    if n.nameID in (2, 17): n.string = 'Regular'
f['OS/2'].usWeightClass = 400; f['OS/2'].fsSelection = f['OS/2'].fsSelection & ~0x21 | 0x40; f['head'].macStyle = 0; f.save(fd+'/CapTamil.ttf')
size = lambda w: len(re.sub(r'[\u0bbe-\u0bcd\u0bd7]', '', w))+.35*len(re.findall(r'[\u0bbe-\u0bcc]', w))+(.6 if w[-1] in ',.?!' else 0)
def times(words, runs):   # share the words out over the speech runs so that lengths match best, then spread them inside each run
    W, R = len(words), len(runs); sz = [size(w) for w in words]; rate = sum(b-a for a, b in runs)/sum(sz); C = [0]
    for q in sz: C.append(C[-1]+q)
    best = {(0, 0): (0, None)}
    for j in range(1, R+1):
        L = runs[j-1][1]-runs[j-1][0]
        for i in range(W+1): best[i, j] = min(((best[k, j-1][0]+(L-(C[i]-C[k])*rate)**2-(.02 if i > k and words[i-1][-1] in ',.?!' else 0), k) for k in range(i+1) if (k, j-1) in best), default=(1e9, 0))
    i = W; T = [None]*W
    for j in range(R, 0, -1):
        k = best[i, j][1]; a, b = runs[j-1]
        for q in range(k, i): T[q] = (a+(b-a)*(C[q]-C[k])/(C[i]-C[k]), a+(b-a)*(C[q+1]-C[k])/(C[i]-C[k]))
        i = k
    return T
def chunks(words):   # one-line pieces, broken at commas where possible, none left tiny
    n = len(words); ln = lambda a, b: sum(size(w)+.8 for w in words[a:b]); best = [0]+[None]*n; cut = [0]*(n+1)
    for i in range(1, n+1):
        c = [(best[k]+1.2+max(0, 9-ln(k, i))**2*.05+max(0, ln(k, i)-19)**2*.05+(0 if i == n or words[i-1][-1] == ',' else 1.5), k) for k in range(i) if ln(k, i) <= 25 or k == i-1]; best[i], cut[i] = min(c)
    r = []; i = n
    while i: r.append((cut[i], i)); i = cut[i]
    return r[::-1]
ts = lambda t: '%d:%02d:%05.2f' % (t//3600, t//60 % 60, t % 60); ev = []; pieces = []
for text, runs in json.load(open(rj)):
    ws = text.split(); T = times(ws, runs)
    for a, b in chunks(ws): pieces.append((ws[a:b], T[a:b]))
for i, (ws, T) in enumerate(pieces):
    nxt = pieces[i+1][1][0][0]-.08 if i+1 < len(pieces) else T[-1][1]+1.2; end = min(T[-1][1]+.7, nxt) if nxt-T[-1][1] > .9 else nxt   # stay up through short pauses
    for q in range(len(ws)):
        s0 = max(0, T[0][0]-.08) if q == 0 else T[q][0]; e0 = T[q+1][0] if q+1 < len(ws) else end
        ev.append(f"Dialogue: 0,{ts(s0)},{ts(e0)},C,,0,0,0,,"+' '.join('{\\1c&H1FD6FF&}'+w+'{\\1c&HFFFFFF&}' if j == q else w for j, w in enumerate(ws)))
open(out, 'w').write('''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,CapTamil,92,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,5,2,2,60,60,48,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''+'\n'.join(ev)+'\n'); print(len(pieces), 'lines, longest', max(pieces, key=lambda p: sum(map(size, p[0])))[0])
