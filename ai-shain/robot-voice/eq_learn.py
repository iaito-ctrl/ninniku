"""お手本（Kokoro）と自作の声の「平均の音色」を比べ、差を埋める補正カーブを作る → eq.json"""
import sys, json, numpy as np, librosa
import robovoice2 as rv
sys.path.insert(0, '/tmp/claude-0/s/200411506288/scratchpad/kk'); import kk
NF = 1024
def ltas(y, sr):
    y = librosa.resample(y.astype(np.float32), orig_sr=sr, target_sr=rv.SR)
    S = np.abs(librosa.stft(y, n_fft=NF, hop_length=256)) ** 2
    e = S.sum(0); S = S[:, e > np.percentile(e, 40)]   # 静かな所は除く
    return S.mean(1)
R, K = 0, 0
lines = [l.strip() for l in open('learn-lines.txt') if l.strip()]
for t in lines:
    y = rv.synth(rv.plan(rv.analyze(t))); k, sr, _ = kk.say(t, 'jm_kumo')
    a, b = ltas(y, rv.SR), ltas(k, sr); R += a / a.sum(); K += b / b.sum()
f = np.linspace(0, rv.SR / 2, NF // 2 + 1)
d = 10 * np.log10(K / R)
# 1/3オクターブでならす
sm = np.array([d[(f > fc / 2 ** (1 / 6)) & (f < fc * 2 ** (1 / 6))].mean() if fc > 60 else d[1] for fc in np.maximum(f, 60)])
sm = np.clip(sm - sm[(f > 300) & (f < 3000)].mean(), -18, 18)
json.dump(dict(f=f.tolist(), db=sm.tolist()), open('eq.json', 'w'))
for fc in [100, 200, 400, 800, 1600, 3200, 5000, 7000, 9000]:
    print(fc, 'Hz', round(float(sm[np.argmin(abs(f - fc))]), 1), 'dB')
