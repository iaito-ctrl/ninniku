"""お手本の測定結果から、拍の長さの表と声の高さの式を作る → prosody.json"""
import json, numpy as np, robovoice2 as rv
D = json.load(open('/tmp/claude-0/s/200411506288/scratchpad/otehon.json'))
def cls(ph):
    if ph in ('pau', 'sil', 'cl', 'N'): return ph
    if ph.lower() in rv.V: return 'V' if ph.islower() else 'Vdev'
    b, pal = rv.split_ph(ph); return rv.C.get(b, ('glide',))[0] + ('_y' if pal else '')
dur, X, Y = {}, [], []
for t, rows in D.items():
    moras = [r for r in rows if r['ph'] not in ('sil',)]
    md = np.median([r['dur'] for r in moras if r['ph'] != 'pau'])
    f0s = [r['f0'] for r in moras if r['f0'] and r['ph'] not in ('pau',)]
    ref = np.median(f0s)
    # 息の区切りの中の位置
    groups, g = [], []
    for r in rows:
        if r['ph'] in ('pau', 'sil'):
            if g: groups.append(g); g = []
        else: g.append(r)
    for g in groups:
        for j, r in enumerate(g):
            last = j == len(g) - 1 or (j == len(g) - 2 and g[-1]['ph'].lower() in rv.V and r['ph'].lower() not in rv.V)
            key = cls(r['ph']) + ('|fin' if last else '')
            dur.setdefault(key, []).append(r['dur'] / md)
            if r['f0'] and 60 < r['f0'] < 300:
                st = 12 * np.log2(r['f0'] / ref); pos = j / max(len(g) - 1, 1)
                X.append([1, r['high'], pos, float(r['apos'] == 1), float(last), float(r['high'] and r['apos'] == 2)]); Y.append(st)
    for r in rows:
        if r['ph'] == 'pau': dur.setdefault('pau', []).append(r['dur'])
X, Y = np.array(X), np.array(Y)
w, *_ = np.linalg.lstsq(X, Y, rcond=None)
res = Y - X @ w
out = dict(dur={k: float(np.median(v)) for k, v in dur.items() if len(v) >= 3},
           f0=dict(zip(['bias', 'high', 'pos', 'phrase_head', 'last', 'rise2'], map(float, w))),
           f0_resid_sd=float(res.std()), n=len(Y))
json.dump(out, open('prosody.json', 'w'), ensure_ascii=False, indent=1)
for k, v in sorted(dur.items()): print(f'{k:12s} n={len(v):3d} 中央値={np.median(v):.2f}')
print(out['f0'], 'ずれ', round(out['f0_resid_sd'], 2), '半音')
