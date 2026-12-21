# usage: python3 align.py script.txt  -> captions.json
import json, sys, re, unicodedata
txt = open(sys.argv[1], encoding='utf-8').read()
words = txt.split()
segs = json.load(open('speech_segs.json'))
def L(w):  # spoken length proxy: letters + vowel signs, ignoring punctuation
    return max(1, sum(1 for c in w if unicodedata.category(c)[0] in 'LM' or c.isdigit()))
def punct(w): return 2.0 if re.search(r'[.!?।]$', w) else (1.0 if re.search(r'[,;:]$', w) else 0.0)
N, M = len(words), len(segs)
lens = [L(w) for w in words]; pre = [0]
for l in lens: pre.append(pre[-1] + l)
tot_t = sum(e - s for s, e in segs); rate = pre[-1] / tot_t
INF = 1e18
dp = [[INF] * (N + 1) for _ in range(M + 1)]; bk = [[0] * (N + 1) for _ in range(M + 1)]
dp[0][0] = 0
for j in range(1, M + 1):
    d = segs[j - 1][1] - segs[j - 1][0]
    for i in range(1, N + 1):
        best, arg = INF, 0
        for k in range(max(0, i - 40), i):
            if dp[j - 1][k] >= INF: continue
            exp = (pre[i] - pre[k]) / rate
            c = dp[j - 1][k] + (exp - d) ** 2 / max(d, 0.3) - 0.6 * punct(words[i - 1])
            if c < best: best, arg = c, k
        dp[j][i], bk[j][i] = best, arg
if M > N: raise SystemExit('more pauses than words')
blocks = []; i = N
for j in range(M, 0, -1): k = bk[j][i]; blocks.append((k, i)); i = k
blocks.reverse()
caps = []
for (k, i), (s, e) in zip(blocks, segs):
    ws = list(range(k, i))
    # split long blocks into caption chunks of <= 6 words
    n_chunks = max(1, -(-len(ws) // 6)); size = -(-len(ws) // n_chunks)
    tl = sum(lens[x] + 1.5 for x in ws); t = s; dur = e - s
    for c in range(n_chunks):
        chunk = ws[c * size:(c + 1) * size]
        if not chunk: continue
        items = []
        for x in chunk:
            dt = dur * (lens[x] + 1.5) / tl
            items.append({'w': words[x], 's': round(t, 3), 'e': round(t + dt, 3)}); t += dt
        caps.append({'start': items[0]['s'], 'end': items[-1]['e'], 'words': items})
json.dump(caps, open('captions.json', 'w'), ensure_ascii=False, indent=0)
for c in caps: print(f"{c['start']:6.2f}-{c['end']:6.2f}  " + ' '.join(w['w'] for w in c['words']))
