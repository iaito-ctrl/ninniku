"""声・BGM・効果音をまとめて動画にする"""
import json, subprocess, sys, numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, lfilter
SR = 44100
ST = json.load(open('story.json')); TM = json.load(open('timing.json')); T = TM['total']
N = int(T * SR) + SR; voice = np.zeros(N); sfx = np.zeros(N); rng = np.random.default_rng(1)
def put(buf, t, y, g=1.0):
    i = int(t * SR); y = y[:max(0, N - i)]; buf[i:i + len(y)] += y * g
for i, b in enumerate(TM['beats']):
    y, sr = sf.read(f'voice/{i:02d}.wav'); y = resample_poly(y, SR // 100, sr // 100) if sr != SR else y
    put(voice, b['start'], y)
# 効果音
def whoosh(d=.4):
    n = int(d * SR); x = rng.standard_normal(n); env = np.sin(np.linspace(0, np.pi, n)) ** 2
    out = np.zeros(n)
    for k in range(0, n, 512):  # 上がっていく帯域通過
        f = 400 + 3000 * k / n; bb, aa = butter(2, [f / (SR / 2) * .7, min(.99, f / (SR / 2) * 1.4)], 'band')
        out[k:k + 512] = lfilter(bb, aa, x[k:k + 512])
    return out * env
def pop(f=880, d=.09):
    t = np.arange(int(d * SR)) / SR; return np.sin(2 * np.pi * f * t) * np.exp(-t * 45) + .5 * np.sin(2 * np.pi * f * 1.5 * t) * np.exp(-t * 60)
def chime(f=1318.5, d=1.2):
    t = np.arange(int(d * SR)) / SR; return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * (3 + m)) for m, a in [(1, 1), (2.01, .4), (3.02, .2)])
prev_shot = None; prev_cap = None
for i, (b, tb) in enumerate(zip(ST['beats'], TM['beats'])):
    if b['shot'] != prev_shot and i > 0: put(sfx, tb['start'] - .12, whoosh(), .10)
    if b['cap'] != prev_cap and b['style'] in ('paper', 'tag', 'name'): put(sfx, tb['start'] + .02, pop(), .08)
    if b['cap'] != prev_cap and b['style'] == 'big': put(sfx, tb['start'] + .02, chime(), .07)
    prev_shot, prev_cap = b['shot'], b['cap']
put(sfx, T - TM['title'], chime(987.8, 2.5), .09)
# BGM：ゆっくり揺れる和音（前半Am、まとめからF）
t = np.arange(N) / SR
def padchord(fr): return sum(a * np.sin(2 * np.pi * f * t) * (.6 + .4 * np.sin(2 * np.pi * (.07 + k * .03) * t)) for k, (f, a) in enumerate(fr))
split = TM['beats'][ST.get('bgm_split', int(len(TM['beats']) * .85))]['start']
A = padchord([(110, .05), (164.81, .04), (220, .035), (261.63, .025), (493.88, .012)])
B = padchord([(87.31, .05), (130.81, .04), (174.61, .035), (220, .03), (392, .012)])
w = np.clip((t - split + 1.5) / 3, 0, 1); bgm = A * (1 - w) + B * w
bb, aa = butter(2, 1400 / (SR / 2)); bgm = lfilter(bb, aa, bgm) * np.clip(t / 2, 0, 1) * np.clip((T - t) / 2.5, 0, 1) * 1.6
# 声が出ている間はBGMを少し下げる
env = np.convolve(np.abs(voice), np.ones(4410) / 4410, 'same'); duck = 1 - .35 * np.clip(env / .03, 0, 1)
mix = voice * 1.4 + bgm * duck + sfx
sf.write('mix.wav', np.stack([mix, mix], 1)[:int(T * SR)].astype(np.float32), SR)
out = sys.argv[1] if len(sys.argv) > 1 else '../chikyu-ookisa-v2.mp4'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-i', 'frames/%05d.jpg', '-i', 'mix.wav', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11',
                '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'medium', '-c:a', 'aac', '-b:a', '160k', '-ar', '44100',
                '-movflags', '+faststart', '-shortest', out], check=True)
print('ok', out, T)
