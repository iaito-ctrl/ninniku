"""12文で「聞くAI」の平均点を出す（読みの一致率・音質）"""
import sys, numpy as np, difflib
import importlib, os, kiku
rv = importlib.import_module(os.environ.get('RV','robovoice'))
from scipy.signal import resample_poly
SET = os.environ.get('SET', 'train')
REFS = [l.strip() for l in open('/home/user/ninniku/ai-shain/daily/2026-12-14-chikyu/build/lines.txt' if SET == 'train' else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test-lines.txt')) if l.strip()]
PH = [rv.analyze(t) for t in REFS]
def run(verbose=False, **kw):
    m, o = [], []
    for t, ph in zip(REFS, PH):
        y = rv.synth(rv.plan(ph, 1.0), **kw)
        a = resample_poly(y, 320, 441).astype(np.float32) * .5
        txt = kiku.transcribe(a)
        r = difflib.SequenceMatcher(None, kiku.norm(t), kiku.norm(txt)).ratio()
        m.append(r); o.append(kiku.dnsmos(a)[2])
        if verbose: print(f'{r*100:4.0f}% {txt}')
    return np.mean(m) * 100, np.mean(o)
if __name__ == '__main__':
    m, o = run(verbose=True); print(f'平均 聞き取れた割合={m:.1f}%  音質={o:.2f}')
