import sys, tune, robovoice as rv, kiku, numpy as np, json
from scipy.signal import resample_poly
rv.K.update(json.loads(sys.argv[1]) if len(sys.argv)>1 else {})
print('score', tune.score({}))
for t,ph in zip(tune.REFS,tune.PH):
    y=rv.synth(rv.plan(ph,1.0),robot=False); a=resample_poly(y,320,441).astype(np.float32)*.5
    print(' 聞こえ:',kiku.transcribe(a))
