import itertools, difflib, numpy as np, sys
import robovoice as rv, kiku
REFS = ["二千二百年以上前のエジプト。夏至の正午、南の町シエネでは、井戸の底に、太陽が映った、と伝わっています。",
        "同じ夏至の正午。北の町アレクサンドリアでは、塔に、短い影ができていました。",
        "空も飛ばず、船で一周もせず。使ったのは、影と、考える力だけでした。"]
PH = [rv.analyze(t) for t in REFS]
from scipy.signal import resample_poly
def score(k):
    rv.K.update(k); m=[]; o=[]
    for t, ph in zip(REFS, PH):
        y = rv.synth(rv.plan(ph, 1.0), robot=False)
        a = resample_poly(y, 320, 441).astype(np.float32) * 0.5
        txt = kiku.transcribe(a); m.append(difflib.SequenceMatcher(None, kiku.norm(t), kiku.norm(txt)).ratio()); o.append(kiku.dnsmos(a)[2])
    return np.mean(m) * 100, np.mean(o)
if __name__ == '__main__':
  grid = dict(fric=[0.16, 0.3, 0.45], burst=[1.0, 1.6], cdur=[1.0, 1.3], asp=[0.3, 0.5])
  res = []
  for vals in itertools.product(*grid.values()):
    k = dict(zip(grid.keys(), vals)); m, o = score(k); res.append((m, o, k)); print(f'{m:5.1f}% {o:.2f} {k}', flush=True)
  res.sort(key=lambda r: -(r[0] + 10 * r[1]))
  print('BEST', res[:3])
