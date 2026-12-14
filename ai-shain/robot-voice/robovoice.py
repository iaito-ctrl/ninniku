"""自作ロボット声（フォルマント合成）
読み方と抑揚だけ Open JTalk のテキスト解析で調べ、音はすべてこのプログラムで一から作る。
使い方: python3 robovoice.py "文章" out.wav [--speed 1.0] [--pitch 1.0]
"""
import re, subprocess, sys, tempfile, argparse
import numpy as np
from scipy.signal import lfilter

SR = 22050
K = dict(fric=0.16, burst=1.4, cdur=1.0, vdur=1.0, asp=0.4, vbar=0.18)  # 調整つまみ
DIC = '/var/lib/mecab/dic/open-jtalk/naist-jdic'
HTS = '/usr/share/hts-voice/nitech-jp-atr503-m001/nitech_jp_atr503_m001.htsvoice'  # 解析を動かすためだけに指定（音は使わない）

# ---------- 1. テキスト解析：音素とアクセント ----------
def analyze(text):
    with tempfile.NamedTemporaryFile(suffix='.txt') as tr:
        subprocess.run(['open_jtalk', '-x', DIC, '-m', HTS, '-ot', tr.name, '-ow', '/dev/null'],
                       input=text.encode(), check=True)
        lines = open(tr.name, encoding='utf-8', errors='ignore').read().split('[Output label]')[1].strip().splitlines()
    out = []
    for ln in lines:
        if '/A:' not in ln: continue
        lab = ln.split()[-1]
        ph = re.search(r'\-(.+?)\+', lab).group(1)
        a = re.search(r'/A:([\-\dx]+)\+([\dx]+)\+([\dx]+)', lab)
        f = re.search(r'/F:([\dx]+)_([\dx]+)', lab)
        high = False
        if a and a.group(2) != 'xx' and f and f.group(2) != 'xx':
            m, t = int(a.group(2)), int(f.group(2))
            high = (m == 1) if t == 1 else (m >= 2 if t == 0 else 2 <= m <= t)
        out.append((ph, high))
        if ph == 'sil' and len(out) > 1: break   # トレースにはラベルが2回入っているので1回分だけ
    return out

# ---------- 2. 音の設計図 ----------
V = {  # 母音のフォルマント（F1,F2,F3,F4）
    'a': (720, 1240, 2600, 3500), 'i': (300, 2250, 3000, 3600), 'u': (340, 1350, 2400, 3400),
    'e': (470, 1900, 2600, 3500), 'o': (460, 860, 2500, 3400)}
# 子音: (種類, 長さms, フォルマント目標, 雑音の中心Hz, 雑音の幅Hz)
C = {
    'k': ('stop', 60, (300, 1900, 2500, 3500), 2200, 1200), 'g': ('vstop', 50, (300, 1900, 2500, 3500), 2200, 1200),
    't': ('stop', 55, (300, 1700, 2700, 3600), 4200, 2000), 'd': ('vstop', 45, (300, 1700, 2700, 3600), 4200, 2000),
    'p': ('stop', 60, (300, 900, 2300, 3400), 1200, 1500), 'b': ('vstop', 50, (300, 900, 2300, 3400), 1200, 1500),
    's': ('fric', 90, (350, 1700, 2700, 3600), 5800, 2200), 'z': ('vfric', 70, (350, 1700, 2700, 3600), 5800, 2200),
    'sh': ('fric', 95, (300, 2100, 2900, 3600), 3600, 1800), 'j': ('vfric', 70, (300, 2100, 2900, 3600), 3600, 1800),
    'ch': ('affr', 85, (300, 2100, 2900, 3600), 3600, 1800), 'ts': ('affr', 85, (350, 1700, 2700, 3600), 5800, 2200),
    'h': ('asp', 60, None, 0, 0), 'f': ('asp', 60, None, 0, 0),
    'n': ('nasal', 55, (260, 1700, 2600, 3500), 0, 0), 'm': ('nasal', 60, (260, 1100, 2400, 3400), 0, 0),
    'r': ('tap', 35, (350, 1450, 2400, 3400), 0, 0),
    'y': ('glide', 45, (280, 2250, 3000, 3600), 0, 0), 'w': ('glide', 45, (320, 800, 2400, 3400), 0, 0),
}
def base(ph):  # ky, gy, ny ... は子音＋「い」のような入り方
    if len(ph) == 2 and ph.endswith('y') and ph[0] in 'kgnhmrbp':
        return ph[0], True
    return ph, False

def plan(phs, speed):
    """音素ごとに (長さ秒, 有声度AV, 息の雑音AH, 摩擦AF, フォルマント, 雑音中心, 雑音幅, 高低) を並べる"""
    segs = []
    for idx, (ph, high) in enumerate(phs):
        nxt = phs[idx + 1][0] if idx + 1 < len(phs) else 'sil'
        nv = V.get(nxt.lower(), V['a'])
        if ph in ('sil', 'pau'):
            segs.append([0.18 if ph == 'sil' else 0.22, 0, 0, 0, None, 0, 0, high]); continue
        if ph == 'cl':
            segs.append([0.07, 0, 0, 0, None, 0, 0, high]); continue
        if ph == 'N':
            segs.append([0.08, .45, 0, 0, (260, 1300, 2500, 3400), 0, 0, high]); continue
        if ph.lower() in V:
            fm = V[ph.lower()]
            if ph.isupper():   # 無声化した母音（ささやき）
                segs.append([0.06, 0, .22, 0, fm, 0, 0, high])
            else:
                segs.append([0.085 * K['vdur'], 1, 0, 0, fm, 0, 0, high])
            continue
        b, pal = base(ph)
        kind, ms, fm, nc, nb = C.get(b, ('glide', 40, (300, 1500, 2500, 3500), 0, 0))
        if fm is None: fm = V['i'] if pal else nv
        elif pal: fm = (fm[0], max(fm[1], 2100), fm[2], fm[3])
        d = ms / 1000 * K['cdur']
        if kind in ('stop', 'vstop'):
            v0 = nxt.lower()[:1]
            if b in 'kg':   # か行・が行：後ろの母音で破裂の高さが変わる
                nc = {'i': 3000, 'e': 2600, 'a': 1800, 'o': 1300, 'u': 1500}.get(v0, 1800); nb = 700
            voiced = kind == 'vstop'
            # 1) 止める  2) 一瞬の破裂  3) 息が抜ける（無声だけ）
            segs.append([d * .75 + 0.012, K['vbar'] if voiced else 0, 0, 0, (200, fm[1], fm[2], fm[3]) if voiced else fm, 0, 0, high])
            segs.append([0.009, .3 if voiced else 0, 0, 2.2 * K['burst'], fm, nc, nb, high])
            if not voiced:
                segs.append([0.022, 0, K['asp'] + .2, .3 * K['burst'], nv, nc, nb, high])
        elif kind == 'fric':
            segs.append([d, 0, 0, .8 * (1.6 if b == 'sh' else 1), fm, nc, nb, high])
        elif kind == 'vfric':
            segs.append([d, .35, 0, .9, fm, nc, nb, high])
        elif kind == 'affr':
            segs.append([d * .35, 0, 0, 0, fm, 0, 0, high]); segs.append([d * .65, 0, 0, .8, fm, nc, nb, high])
        elif kind == 'asp':
            segs.append([d, 0, K['asp'], 0, fm, 0, 0, high])
        elif kind == 'nasal':
            segs.append([d, .4, 0, 0, fm, 0, 0, high])
        elif kind == 'tap':
            segs.append([d, .6, 0, 0, fm, 0, 0, high])
        else:
            segs.append([d, .7, 0, 0, fm, 0, 0, high])
    for s in segs: s[0] /= speed
    return segs

# ---------- 3. 合成 ----------
def smooth(x, ms):
    n = max(1, int(SR * ms / 1000)); k = np.ones(n) / n
    return np.convolve(np.pad(x, (n, n), mode='edge'), k, mode='same')[n:-n]

def resonate(x, f, bw, peak=False):
    """時間で変わる2次の共振フィルタ（1サンプルずつ）"""
    y = np.zeros_like(x); y1 = y2 = 0.0
    r = np.exp(-np.pi * np.broadcast_to(np.asarray(bw, float), x.shape) / SR); c2 = -r * r
    c1 = 2 * r * np.cos(2 * np.pi * f / SR); g = (1 - r) * 2 * np.ones_like(c1) if peak else 1 - c1 - c2
    for n in range(len(x)):
        v = g[n] * x[n] + c1[n] * y1 + c2[n] * y2
        y[n] = v; y2 = y1; y1 = v
    return y

def synth(segs, pitch=1.0, robot=True, metal=0.45):
    N = int(sum(s[0] for s in segs) * SR) + 1
    AV, AH, AF = np.zeros(N), np.zeros(N), np.zeros(N)
    F = np.zeros((4, N)); NC, NB = np.full(N, 4000.0), np.full(N, 2000.0); F0 = np.zeros(N)
    pos, last = 0, V['a']
    total = N
    for d, av, ah, af, fm, nc, nb, high in segs:
        n = int(d * SR); sl = slice(pos, pos + n)
        AV[sl], AH[sl], AF[sl] = av, ah, af
        fm = fm or last; last = fm
        for k in range(4): F[k, sl] = fm[k]
        if nc: NC[sl], NB[sl] = nc, nb
        decl = 1 - 0.18 * pos / total
        F0[sl] = (150 if high else 112) * decl * pitch
        pos += n
    AV, AH, AF = smooth(AV, 12), smooth(AH, 6), smooth(AF, 5)
    F = np.vstack([smooth(F[k], 35) for k in range(4)]); F0 = smooth(F0, 60)
    # 声帯の音：のこぎり波に近いパルス（ロボットらしく揺れなし）
    # かすれ対策：声のもとの音は4倍細かく作ってから戻す（エイリアシング雑音を出さない）
    from scipy.signal import resample_poly
    OS = 4
    F0hi = np.repeat(F0, OS)
    phase = np.cumsum(F0hi / (SR * OS)) % 1.0
    Tp, Tn = .42, .14   # 開く時間・閉じる時間（ローゼンバーグ波形：閉じる瞬間が急なので高い音まで出る）
    glott = np.where(phase < Tp, .5 * (1 - np.cos(np.pi * phase / Tp)),
             np.where(phase < Tp + Tn, np.cos(np.pi * (phase - Tp) / (2 * Tn)), 0.0))
    glott = np.diff(glott, prepend=0) * 6 * OS
    glott = resample_poly(glott, 1, OS)[:N]
    rng = np.random.default_rng(7)
    noise = rng.standard_normal(N) * .5
    src = glott * AV + noise * AH
    y = src
    for k, bw in enumerate((80, 100, 150, 220)):
        y = resonate(y, F[k], bw)
    fr = resonate(noise * AF, NC, NB, peak=True) * K['fric']
    out = y + fr
    if robot:  # 金属っぽい響き：短いくし形の反射
        dly = int(SR * 0.0045)
        out = lfilter([1] + [0] * (dly - 1) + [metal], [1], out)
    out = lfilter([1, -0.7], [1], out)  # 高音を少し持ち上げてはっきりさせる
    from scipy.signal import butter
    b, a = butter(4, 7000 / (SR / 2)); out = lfilter(b, a, out)   # シャーという高すぎる音を切る
    out /= (np.max(np.abs(out)) + 1e-9) / 0.89
    return out

def write_wav(path, x):
    from scipy.io import wavfile
    wavfile.write(path, SR, (x * 32767).astype(np.int16))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('text'); ap.add_argument('out')
    ap.add_argument('--speed', type=float, default=1.0); ap.add_argument('--pitch', type=float, default=1.0)
    ap.add_argument('--no-robot', action='store_true'); ap.add_argument('--metal', type=float, default=0.45)
    a = ap.parse_args()
    write_wav(a.out, synth(plan(analyze(a.text), a.speed), a.pitch, not a.no_robot, a.metal))
    print('ok', a.out)
