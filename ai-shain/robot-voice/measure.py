"""お手本の声（Kokoro）と自作の声を1拍ずつ対応させ、お手本の「長さ」と「高さ」を測る"""
import sys, json, numpy as np, librosa, pyworld
import robovoice2 as rv
sys.path.insert(0, '/tmp/claude-0/s/200411506288/scratchpad/kk'); import kk
FS = 16000; HOP = 80  # 5ms
def feats(y, sr):
    y = librosa.resample(y.astype(np.float32), orig_sr=sr, target_sr=FS)
    m = librosa.feature.mfcc(y=y, sr=FS, n_mfcc=20, hop_length=HOP, n_fft=512)[1:]
    return y, (m - m.mean(1, keepdims=True)) / (m.std(1, keepdims=True) + 1e-6)
def measure(text, voice='jm_kumo'):
    phs = rv.analyze(text); segs = rv.plan(phs); y = rv.synth(segs)
    k, ksr, _ = kk.say(text, voice)
    _, A = feats(y, rv.SR); kf, B = feats(k, ksr)
    D, wp = librosa.sequence.dtw(A, B, metric='euclidean'); wp = wp[::-1]
    a2b = np.zeros(A.shape[1]); 
    for a, b in wp: a2b[a] = b
    # 拍の区切り（自作側の時刻）
    t = 0; spans = {}
    for s in segs:
        n = int(s['d'] * rv.SR) / rv.SR; m = s.get('m')
        if m is not None: spans.setdefault(m, [t, t]); spans[m][1] = t + n
        t += n
    f0, tt = pyworld.harvest(kf.astype(np.float64), FS, frame_period=5.0)
    rows = []
    for m, (s0, s1) in sorted(spans.items()):
        fa, fb = int(s0 * FS / HOP), min(int(s1 * FS / HOP), len(a2b) - 1)
        b0, b1 = a2b[min(fa, len(a2b) - 1)], a2b[fb]
        seg = f0[int(b0):int(b1) + 1]; v = seg[seg > 0]
        rows.append(dict(i=m, ph=phs[m]['ph'], nx=phs[m + 1]['ph'] if m + 1 < len(phs) else 'sil', high=phs[m]['high'], apos=phs[m]['apos'], alen=phs[m]['alen'],
                         robo=s1 - s0, dur=(b1 - b0) * HOP / FS, f0=float(np.median(v)) if len(v) else None))
    return rows
if __name__ == '__main__':
    out = {}
    for f in sys.argv[1:]:
        for t in [l.strip() for l in open(f) if l.strip()]:
            out[t] = measure(t); print(t[:20], len(out[t]), flush=True)
    json.dump(out, open('/tmp/claude-0/s/200411506288/scratchpad/otehon.json', 'w'), ensure_ascii=False)
