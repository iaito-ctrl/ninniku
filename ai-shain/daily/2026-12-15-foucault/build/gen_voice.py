"""区切りごとに声を作り、時刻表（timing.json）を作る。声：Kokoro混ぜ声F"""
import sys, os, json, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kk
os.makedirs('voice', exist_ok=True)
MIX = {'jm_kumo': .65, 'am_michael': .2, 'bm_george': .15}; SPEED = 1.25
st = sum(w * kk.k.get_voice_style(n) for n, w in MIX.items())
d = json.load(open('story.json')); t = 0.6; out = []
for i, b in enumerate(d['beats']):
    y, sr = kk.k.create(kk.g(b['say']), voice=st, speed=SPEED, lang='ja', is_phonemes=True)
    e = np.abs(y); idx = np.where(e > 0.01)[0]; y = y[max(0, idx[0] - 240):idx[-1] + 1200]   # 前後の無音を切る
    sf.write(f'voice/{i:02d}.wav', y, sr); dur = len(y) / sr
    gap = 0.45 if b['say'].endswith('。') else 0.15
    if i + 1 < len(d['beats']) and d['beats'][i + 1]['shot'] != b['shot']: gap += 0.1
    out.append(dict(start=round(t, 3), voice=round(dur, 3), dur=round(dur + gap, 3))); t += dur + gap
json.dump(dict(beats=out, title=2.6, total=round(t + 2.6, 3)), open('timing.json', 'w'))
print('total', round(t + 2.6, 1), 's')
