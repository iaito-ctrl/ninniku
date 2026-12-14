"""ロボット声の自動成長：数値を少しずつ動かして採点し、良くなったら残す（山登り法）
- 台本12文(train)で点が上がり、確認用10文(test)で1点以上下がらない時だけ採用
- 点 = 聞き取れた割合(%) + 音質(OVRL)×10
- 採用した値は best.json に保存（robovoice2 が自動で読み込む）
"""
import os, sys, json, time, random, importlib
os.environ['RV'] = 'robovoice2'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import robovoice2 as rv
HERE = os.path.dirname(os.path.abspath(__file__))
BEST = os.path.join(HERE, 'best.json'); LOG = os.path.join(HERE, 'autotune-log.md')
def bench_for(st):
    os.environ['SET'] = st
    import bench; importlib.reload(bench); return bench
B = {st: bench_for(st) for st in ('train', 'test')}
KNOBS = dict(mora=(.005, .09, .16), f0=(5, 85, 160), accent=(.5, 0, 9), decl=(.5, 0, 7), fric=(.02, .05, .5), burst=(.15, .3, 3),
             asp=(.05, .1, 1), vbar=(.04, 0, .6), locus=(.05, .2, .95), smooth=(4, 8, 60), final=(.05, 1, 1.8), jitter=(.004, 0, .04),
             breath=(.02, 0, .3), velb=(.004, .005, .045), velbw=(100, 200, 1500), vot=(.05, .1, .8), eq=(.1, 0, 1), oq=(.03, .3, .75), shimmer=(.02, 0, .15))
def score(p):
    rv.P.update(p); r = {}
    for st, b in B.items():
        m, o = b.run(); r[st] = (m, o, m + o * 10)
    return r
def log(s):
    open(LOG, 'a').write(s + '\n'); print(s, flush=True)
cur = {k: rv.P[k] for k in KNOBS}
if os.path.exists(BEST): cur.update(json.load(open(BEST)))
best = score(cur)
log(f"\n## {time.strftime('%m-%d %H:%M')} 開始  train {best['train'][0]:.1f}% / {best['train'][1]:.2f}  test {best['test'][0]:.1f}% / {best['test'][1]:.2f}")
it = 0
while True:
    it += 1
    k = random.choice(list(KNOBS)); step, lo, hi = KNOBS[k]
    cand = dict(cur); cand[k] = min(hi, max(lo, cur[k] + random.choice([-1, 1]) * step * random.choice([1, 2])))
    if cand[k] == cur[k]: continue
    r = score(cand)
    ok = r['train'][2] > best['train'][2] + 0.2 and r['test'][2] > best['test'][2] - 1.0
    if ok:
        cur, best = cand, r; json.dump(cur, open(BEST, 'w'), indent=1)
        log(f"- {time.strftime('%H:%M')} 採用 {k}={cand[k]:.4g}  train {r['train'][0]:.1f}% / {r['train'][1]:.2f}  test {r['test'][0]:.1f}% / {r['test'][1]:.2f}")
    else:
        print(f'{it} 不採用 {k}={cand[k]:.4g} train {r["train"][2]:.1f} test {r["test"][2]:.1f}', flush=True)
    rv.P.update(cur)
