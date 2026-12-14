import sys, os, difflib, numpy as np, soundfile as sf
sys.path.insert(0,'/home/user/ninniku/ai-shain/robot-voice'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import kiku, kk
from scipy.signal import resample_poly
BL={'0':{'jm_kumo':1.},'A':{'jm_kumo':.8,'am_michael':.2},'B':{'jm_kumo':.8,'bm_george':.2},'C':{'jm_kumo':.75,'jf_alpha':.25},
    'D':{'jm_kumo':.8,'zm_yunjian':.2},'E':{'jm_kumo':.8,'am_onyx':.2},'F':{'jm_kumo':.65,'am_michael':.2,'bm_george':.15}}
def style(mix): return sum(w*kk.k.get_voice_style(n) for n,w in mix.items())
lines=[l.strip() for l in open('/home/user/ninniku/ai-shain/daily/2026-12-14-chikyu/build/lines.txt') if l.strip()]
out='/tmp/claude-0/s/200411506288/scratchpad/kk/blend'; os.makedirs(out,exist_ok=True)
for name,mix in BL.items():
    st=style(mix); m,o=[],[]
    for i,t in enumerate(lines):
        ps=kk.g(t); y,sr=kk.k.create(ps,voice=st,speed=1.0,lang='ja',is_phonemes=True)
        if i==0: sf.write(f'{out}/{name}.wav',y,sr)
        a=resample_poly(y,2,3).astype(np.float32); tx=kiku.transcribe(a)
        m.append(difflib.SequenceMatcher(None,kiku.norm(t),kiku.norm(tx)).ratio()); o.append(kiku.dnsmos(a)[2])
    print(name,mix,f'{np.mean(m)*100:.1f}% {np.mean(o):.2f}',flush=True)
