"""お手本（Kokoro）の母音の「口の形」（フォルマント）を測る → vowels.json"""
import json, numpy as np, librosa
import robovoice2 as rv, measure
FS2 = 10000
def formants(x):
    x = x * np.hamming(len(x)); x = np.append(x[0], x[1:] - 0.63 * x[:-1])
    a = librosa.lpc(x.astype(np.float64), order=12)
    r = [z for z in np.roots(a) if np.imag(z) > 0]
    fr = sorted((np.angle(z) * FS2 / (2 * np.pi), -FS2 / np.pi * np.log(abs(z))) for z in r)
    return [f for f, b in fr if f > 180 and b < 500][:4]
acc = {v: [] for v in 'aiueo'}
lines = [l.strip() for l in open('learn-lines.txt') if l.strip()]
for t in lines:
    phs = rv.analyze(t); segs = rv.plan(phs); y = rv.synth(segs)
    k, ksr, _ = measure.kk.say(t, 'jm_kumo')
    _, A = measure.feats(y, rv.SR); _, B = measure.feats(k, ksr)
    D, wp = librosa.sequence.dtw(A, B); wp = wp[::-1]; a2b = np.zeros(A.shape[1])
    for a, b in wp: a2b[a] = b
    k10 = librosa.resample(k.astype(np.float32), orig_sr=ksr, target_sr=FS2)
    tt = 0
    for s in segs:   # 母音の区間（声が出ていて子音でない）
        n = int(s['d'] * rv.SR) / rv.SR
        m = s.get('m')
        if s['av'] == 1 and m is not None and s['F'] in [rv.V[v] for v in rv.V]:
            v = [v for v in rv.V if rv.V[v] == s['F']][0]
            c0, c1 = tt + n * .3, tt + n * .7
            b0 = a2b[min(int(c0 * measure.FS / measure.HOP), len(a2b) - 1)] * measure.HOP / measure.FS
            b1 = a2b[min(int(c1 * measure.FS / measure.HOP), len(a2b) - 1)] * measure.HOP / measure.FS
            if b1 - b0 > 0.025:
                seg = k10[int(b0 * FS2):int(b1 * FS2)]
                f = formants(seg)
                if len(f) >= 3: acc[v].append(f[:3] + ([f[3]] if len(f) > 3 else [np.nan]))
        tt += n
    print(t[:12], {v: len(acc[v]) for v in acc}, flush=True)
out = {}
for v, L in acc.items():
    L = np.array(L); out[v] = [float(np.nanmedian(L[:, i])) for i in range(4)]
    print(v, len(L), [round(x) for x in out[v]], '今:', rv.V[v])
json.dump(out, open('vowels.json', 'w'))
