"""自作ロボット声 2号機（フォルマント合成）
1号機からの改良:
- 拍（モーラ）単位のリズム：子音つきの拍も同じ長さ。文末・区切り前は少しのばす
- 声の高さ：アクセント句ごとに上がり下がり、息の区切りごとに少しずつ下がる
- 口の動き：子音の「口の形」から母音へなめらかに移る（ローカス）
- 鼻音（な・ま・ん）：鼻の響き（共振と打ち消し）を入れる
- 破裂音：止める→破裂→息、の3段階。か行は母音で破裂の高さが変わる
- 声のもと：4倍細かく作って雑音（エイリアシング）を出さない
読み方とアクセントだけ Open JTalk のテキスト解析を使う。音はすべてこのプログラムで作る。
"""
import re, subprocess, tempfile, argparse
import numpy as np
from scipy.signal import lfilter, resample_poly, butter

SR = 22050
DIC = '/var/lib/mecab/dic/open-jtalk/naist-jdic'
HTS = '/usr/share/hts-voice/nitech-jp-atr503-m001/nitech_jp_atr503_m001.htsvoice'  # 解析を動かすためだけ（音は使わない）

P = dict(  # 調整つまみ
    mora=0.118,       # 1拍の長さ（秒）
    f0=118.0,         # 基準の声の高さ（Hz）
    accent=6.0,       # アクセントで上がる幅（半音）
    decl=3.0,         # 息の区切りの中で下がる幅（半音）
    fric=0.16, burst=1.4, asp=0.4, vbar=0.2,
    locus=0.7,       # 子音の口の形をどれだけ残すか
    smooth=35,        # 口の動きのなめらかさ（ms）
    final=1.35,       # 区切り前の拍ののばし
    jitter=0.01,       # 声の高さのゆらぎ（割合）
    breath=0.0,       # 母音に混ぜる息
    velb=0.025, velg=1.0, velbw=400,  # か行の破裂の長さ・強さ・幅
    vot=0.3, vbar2=1.0,  # 破裂後の息の長さ、濁音の前の声
)

# ---------- テキスト解析 ----------
def analyze(text):
    with tempfile.NamedTemporaryFile(suffix='.txt') as tr:
        subprocess.run(['open_jtalk', '-x', DIC, '-m', HTS, '-ot', tr.name, '-ow', '/dev/null'], input=text.encode(), check=True)
        body = open(tr.name, encoding='utf-8', errors='ignore').read().split('[Output label]')[1]
    out = []
    for ln in body.strip().splitlines():
        if '/A:' not in ln: continue
        lab = ln.split()[-1]
        ph = re.search(r'\-(.+?)\+', lab).group(1)
        a = re.search(r'/A:([\-\dx]+)\+([\dx]+)\+([\dx]+)', lab)
        f = re.search(r'/F:([\dx]+)_([\dx]+)', lab)
        info = dict(ph=ph, high=False, apos=0, alen=0)
        if a and a.group(2) != 'xx' and f and f.group(2) != 'xx':
            m, t = int(a.group(2)), int(f.group(2))
            info.update(high=(m == 1) if t == 1 else (m >= 2 if t == 0 else 2 <= m <= t), apos=m, alen=int(f.group(1)))
        out.append(info)
        if ph == 'sil' and len(out) > 1: break
    return out

# ---------- 音の設計 ----------
V = {'a': (720, 1240, 2600, 3500), 'i': (300, 2250, 3000, 3600), 'u': (340, 1350, 2400, 3400),
     'e': (470, 1900, 2600, 3500), 'o': (460, 860, 2500, 3400)}
VBW = {'a': (90, 100, 150, 220), 'i': (60, 100, 150, 220), 'u': (70, 100, 150, 220), 'e': (70, 100, 150, 220), 'o': (80, 90, 150, 220)}
LOCUS = {'lab': (250, 900, 2300, 3400), 'alv': (250, 1700, 2700, 3600), 'pal': (250, 2200, 2950, 3600), 'vel': (250, 1800, 2500, 3500)}
# 子音: 種類, 場所, 長さms, 雑音中心, 雑音幅
C = {'k': ('stop', 'vel', 62, 0, 0), 'g': ('vstop', 'vel', 50, 0, 0),
     't': ('stop', 'alv', 58, 4200, 1800), 'd': ('vstop', 'alv', 46, 4000, 1800),
     'p': ('stop', 'lab', 62, 1100, 1400), 'b': ('vstop', 'lab', 50, 1100, 1400),
     's': ('fric', 'alv', 92, 6000, 2000), 'z': ('vfric', 'alv', 72, 6000, 2000),
     'sh': ('fric', 'pal', 98, 3500, 1600), 'j': ('vaffr', 'pal', 78, 3500, 1600),
     'ch': ('affr', 'pal', 88, 3500, 1600), 'ts': ('affr', 'alv', 88, 6000, 2000),
     'h': ('asp', None, 62, 0, 0), 'f': ('asp', 'lab', 62, 0, 0),
     'n': ('nasal', 'alv', 58, 0, 0), 'm': ('nasal', 'lab', 62, 0, 0),
     'r': ('tap', 'alv', 32, 0, 0), 'y': ('glide', 'pal', 50, 0, 0), 'w': ('glide', 'lab', 50, 0, 0), 'v': ('vfric', 'lab', 60, 2000, 2000)}
NASAL_Z = {'lab': 1000, 'alv': 1500, 'pal': 2000, 'vel': 2500}

def split_ph(ph):
    if len(ph) >= 2 and ph.endswith('y') and ph[:-1] in ('k', 'g', 'n', 'h', 'm', 'r', 'b', 'p'): return ph[:-1], True
    return ph, False

def mix(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))

import json as _json, os as _os
_PJ = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'prosody.json')
PRO = _json.load(open(_PJ)) if _os.path.exists(_PJ) else None
P.setdefault('learn', 0.0)   # 1: お手本から学んだ長さ・高さを使う / 0: 手で決めたルール
P.setdefault('pscale', 1.0)
P.setdefault('lf0', 1.0)
P.setdefault('oq', 0.48)    # のどが開いている割合（大きいと柔らかい声）
P.setdefault('shimmer', 0.0)  # 1回ごとの強さのゆらぎ
P.setdefault('eq', 0.5)     # お手本に合わせた音色補正の強さ（0〜1）
_BJ = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'best.json')
if _os.path.exists(_BJ): P.update(_json.load(open(_BJ)))   # 自動成長で見つけた値
_EJ = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'eq.json')
EQ = _json.load(open(_EJ)) if _os.path.exists(_EJ) else None    # 1: 高さも学んだもの / 0: 高さは手で決めたルール  # 学んだ高さの動きの大きさ

def mora_class(ph):
    if ph in ('pau', 'sil', 'cl', 'N'): return ph
    if ph.lower() in V: return 'V' if ph.islower() else 'Vdev'
    b, pal = split_ph(ph); return C.get(b, ('glide',))[0] + ('_y' if pal else '')

def plan(phs, speed=1.0):
    """拍ごとに区間を作る。区間 = dict(d, av, ah, af, F, BW, nc, nb, st(半音), nz, vm)"""
    M = P['mora'] / speed
    segs = []
    # 息の区切り（pau/sil）ごとに番号をつけて、声の高さを下げていく
    group_len, gi = [], 0
    for x in phs:
        if x['ph'] in ('pau', 'sil'): group_len.append(gi); gi = 0
        else: gi += 1
    group_len.append(gi)
    gidx, gpos = 0, 0
    i = 0
    tagged, cur = 0, None
    learned = PRO is not None and P['learn'] > 0
    def mlen(ph, last):  # 学んだ拍の長さ
        d = PRO['dur']; k = mora_class(ph)
        r = d.get(k + ('|fin' if last else ''), d.get(k, 1.0))
        return M * r
    def st_of(x, gp, gl, last=False):
        if learned and P['lf0'] > 0:
            w = PRO['f0']
            return P['pscale'] * (w['high'] * x['high'] + w['pos'] * gp / max(gl - 1, 1) + w['phrase_head'] * (x['apos'] == 1)
                                  + w['last'] * last + w['rise2'] * (x['high'] and x['apos'] == 2))
        s = (P['accent'] if x['high'] else 0.0) - P['decl'] * (gp / max(gl, 1))
        if x['apos'] == 1 and not x['high']: s -= 0.8   # 句の頭は低めから
        return s
    while i < len(phs):
        for s_ in segs[tagged:]: s_['m'] = cur
        tagged = len(segs); cur = i
        x = phs[i]; ph = x['ph']
        if ph in ('sil', 'pau'):
            segs.append(dict(d=0.16 if ph == 'sil' else (PRO['dur']['pau'] / speed if learned else 0.2), av=0, ah=0, af=0, F=None, BW=None, nc=0, nb=0, st=None, nz=None, vm=0))
            gidx += 1; gpos = 0; i += 1; continue
        gl = group_len[min(gidx, len(group_len) - 1)]
        nxt = phs[i + 1]['ph'] if i + 1 < len(phs) else 'sil'
        before_pause = (nxt in ('pau', 'sil')) or (i + 2 < len(phs) and phs[i + 2]['ph'] in ('pau', 'sil') and phs[i + 1]['ph'].lower() in V)
        st = st_of(x, gpos, gl, before_pause)
        if ph == 'cl':
            segs.append(dict(d=mlen('cl', False) if learned else M * 0.9, av=0, ah=0, af=0, F=None, BW=None, nc=0, nb=0, st=st, nz=None, vm=0)); gpos += 1; i += 1; continue
        if ph == 'N':
            segs.append(dict(d=mlen('N', before_pause) if learned else M * (P['final'] if before_pause else 1), av=.5, ah=0, af=0, F=(260, 1300, 2400, 3400), BW=(80, 250, 300, 350), nc=0, nb=0, st=st, nz=1200, vm=0)); gpos += 1; i += 1; continue
        if ph.lower() in V:   # 子音なしの拍
            v = ph.lower(); fin = P['final'] if before_pause else 1
            if ph.isupper(): segs.append(dict(d=mlen(ph, before_pause) if learned else M * .7, av=0, ah=.25, af=0, F=V[v], BW=VBW[v], nc=0, nb=0, st=st, nz=None, vm=0))
            else: segs.append(dict(d=mlen(ph, before_pause) if learned else M * fin, av=1, ah=0, af=0, F=V[v], BW=VBW[v], nc=0, nb=0, st=st, nz=None, vm=0))
            gpos += 1; i += 1; continue
        # 子音＋母音の拍
        base, pal = split_ph(ph)
        vx = phs[i + 1] if i + 1 < len(phs) else dict(ph='a', high=x['high'])
        v = vx['ph'].lower() if vx['ph'].lower() in V else 'a'
        devoiced = vx['ph'].isupper()
        after = phs[i + 2]['ph'] if i + 2 < len(phs) else 'sil'
        fin = P['final'] if after in ('pau', 'sil') else 1
        kind, place, ms, nc, nb = C.get(base, ('glide', 'alv', 45, 0, 0))
        if pal: place = 'pal'
        loc = LOCUS.get(place) if place else V[v]
        if place == 'vel':  # か行・が行: F2とF3が近づく（口の奥で閉じる）
            f2 = {'i': 2300, 'e': 2100, 'a': 1700, 'o': 1100, 'u': 1300}[v]
            loc = (250, f2, f2 + 350 if v in 'ie' else 2200, 3400)
        cF = mix(loc, V[v], 1 - P['locus']) if place else V[v]
        if pal: cF = mix(cF, V['i'], .5)
        tot = mlen(ph, after in ('pau', 'sil')) if learned else M * fin
        c = min(ms / 1000 / speed, tot * .62)
        vd = max(tot - c, 0.045)
        cs = []  # 子音の区間
        if kind in ('stop', 'vstop'):
            if base in 'kg': nc, nb = {'i': 3000, 'e': 2600, 'a': 1800, 'o': 1300, 'u': 1500}[v], P['velbw']
            if pal: nc, nb = 3000, 800
            voiced = kind == 'vstop'
            cs.append(dict(d=c * .7, av=P['vbar'] * P['vbar2'] if voiced else 0, ah=0, af=0, F=(200,) + cF[1:] if voiced else cF, BW=(60, 150, 200, 250), nc=0, nb=0, st=st, nz=None, vm=0))
            bd = P['velb'] if place == 'vel' else 0.009
            cs.append(dict(d=bd, av=.3 if voiced else 0, ah=0, af=2.2 * P['burst'] * (P['velg'] if place == 'vel' else 1), F=cF, BW=VBW[v], nc=nc, nb=nb, st=st, nz=None, vm=0))
            if not voiced: cs.append(dict(d=max(c * P['vot'] - bd, .012), av=0, ah=P['asp'] + .2, af=.3 * P['burst'], F=V[v], BW=VBW[v], nc=nc, nb=nb, st=st, nz=None, vm=0))
        elif kind == 'fric':
            cs.append(dict(d=c, av=0, ah=0, af=(1.5 if base == 'sh' else 1.0), F=cF, BW=VBW[v], nc=nc, nb=nb, st=st, nz=None, vm=0))
        elif kind == 'vfric':
            cs.append(dict(d=c, av=.35, ah=0, af=.9, F=cF, BW=VBW[v], nc=nc, nb=nb, st=st, nz=None, vm=1))
        elif kind in ('affr', 'vaffr'):
            voiced = kind == 'vaffr'
            cs.append(dict(d=c * .35, av=P['vbar'] if voiced else 0, ah=0, af=0, F=cF, BW=VBW[v], nc=0, nb=0, st=st, nz=None, vm=0))
            cs.append(dict(d=c * .65, av=.35 if voiced else 0, ah=0, af=(1.6 if not voiced else 1.0) * (1.3 if place == 'pal' else 1), F=cF, BW=VBW[v], nc=nc, nb=nb, st=st, nz=None, vm=1 if voiced else 0))
        elif kind == 'asp':
            hF = V['i'] if pal else (mix(LOCUS['lab'], V[v], .5) if base == 'f' else V[v])
            cs.append(dict(d=c, av=0, ah=P['asp'] + .1, af=(.4 if base == 'f' else 0), F=hF, BW=VBW[v], nc=1500, nb=2500, st=st, nz=None, vm=0))
        elif kind == 'nasal':
            cs.append(dict(d=c, av=.5, ah=0, af=0, F=(260,) + cF[1:], BW=(80, 250, 300, 350), nc=0, nb=0, st=st, nz=NASAL_Z[place], vm=0))
        elif kind == 'tap':
            cs.append(dict(d=c, av=.55, ah=0, af=0, F=(330, 1450, 2300, 3300), BW=(90, 140, 200, 250), nc=0, nb=0, st=st, nz=None, vm=0))
        else:  # y, w
            gF = V['i'] if base == 'y' else (320, 750, 2400, 3400)
            cs.append(dict(d=c, av=.75, ah=0, af=0, F=gF, BW=VBW[v], nc=0, nb=0, st=st, nz=None, vm=0))
        segs += cs
        vst = st_of(vx, gpos, gl, after in ('pau', 'sil')) if 'apos' in vx else st
        if devoiced: segs.append(dict(d=max(vd * .7, .035), av=0, ah=.25, af=0, F=V[v], BW=VBW[v], nc=0, nb=0, st=vst, nz=None, vm=0))
        else: segs.append(dict(d=vd, av=1, ah=0, af=0, F=V[v], BW=VBW[v], nc=0, nb=0, st=vst, nz=None, vm=0))
        gpos += 1; i += 2
    for s_ in segs[tagged:]: s_['m'] = cur
    return segs

# ---------- 合成 ----------
def smooth(x, ms):
    n = max(1, int(SR * ms / 1000)); k = np.ones(n) / n
    return np.convolve(np.pad(x, (n, n), mode='edge'), k, mode='same')[n:-n]

def _res_coef(f, bw):
    r = np.exp(-np.pi * bw / SR); c2 = -r * r; c1 = 2 * r * np.cos(2 * np.pi * f / SR); return r, c1, c2

def resonate(x, f, bw, peak=False):
    r, c1, c2 = _res_coef(f, bw)
    g = (1 - r) * 2 if peak else 1 - c1 - c2
    y = np.zeros_like(x); y1 = y2 = 0.0
    for n in range(len(x)):
        v = g[n] * x[n] + c1[n] * y1 + c2[n] * y2; y[n] = v; y2 = y1; y1 = v
    return y

def antiresonate(x, f, bw):
    r, c1, c2 = _res_coef(f, bw); g = 1 - c1 - c2
    y = np.zeros_like(x); x1 = x2 = 0.0
    for n in range(len(x)):
        y[n] = (x[n] - c1[n] * x1 - c2[n] * x2) / g[n]; x2 = x1; x1 = x[n]
    return y

def synth(segs, pitch=1.0, robot=False, metal=0.0):
    N = int(sum(s['d'] for s in segs) * SR) + 2
    AV, AH, AF, VM = (np.zeros(N) for _ in range(4))
    F = np.zeros((4, N)); BW = np.zeros((4, N)); NC = np.full(N, 4000.0); NB = np.full(N, 2000.0)
    ST = np.zeros(N); NZ = np.full(N, 270.0)
    pos = 0; lastF, lastBW, lastst = V['a'], VBW['a'], 0.0
    for s in segs:
        n = int(s['d'] * SR); sl = slice(pos, pos + n)
        AV[sl], AH[sl], AF[sl], VM[sl] = s['av'], s['ah'], s['af'], s['vm']
        Fv = s['F'] or lastF; BWv = s['BW'] or lastBW; lastF, lastBW = Fv, BWv
        for k in range(4): F[k, sl] = Fv[k]; BW[k, sl] = BWv[k]
        if s['nc']: NC[sl], NB[sl] = s['nc'], s['nb']
        st = s['st'] if s['st'] is not None else lastst; lastst = st; ST[sl] = st
        if s['nz']: NZ[sl] = s['nz']
        pos += n
    AV, AH, AF = smooth(AV, 8), smooth(AH, 6), smooth(AF, 4)
    F = np.vstack([smooth(F[k], P['smooth']) for k in range(4)]); BW = np.vstack([smooth(BW[k], 15) for k in range(4)])
    NZ = smooth(NZ, 15); ST = smooth(ST, 45)
    F0 = P['f0'] * pitch * 2 ** (ST / 12)
    # 文末は少し下げる
    F0 *= 1 - 0.08 * np.clip((np.arange(N) - (N - SR * .45)) / (SR * .45), 0, 1)
    if P['jitter'] > 0:
        r = np.random.default_rng(3).standard_normal(N // 200 + 2)
        F0 *= 1 + P['jitter'] * np.interp(np.arange(N), np.arange(len(r)) * 200, r)
    # 声のもと（ローゼンバーグ波形、4倍で作って戻す）
    OS = 4; ph = np.cumsum(np.repeat(F0, OS) / (SR * OS)) % 1.0
    Tp = P['oq'] * .75; Tn = P['oq'] * .25
    gl = np.where(ph < Tp, .5 * (1 - np.cos(np.pi * ph / Tp)), np.where(ph < Tp + Tn, np.cos(np.pi * (ph - Tp) / (2 * Tn)), 0.0))
    if P['shimmer'] > 0:
        cyc = np.floor(np.cumsum(np.repeat(F0, OS) / (SR * OS))).astype(int)
        amp = 1 + P['shimmer'] * np.random.default_rng(5).standard_normal(cyc.max() + 1)
        gl = gl * amp[cyc]
    flow = resample_poly(gl, 1, OS)[:N]
    glott = resample_poly(np.diff(gl, prepend=0) * 6 * OS, 1, OS)[:N]
    rng = np.random.default_rng(7); noise = rng.standard_normal(N) * .5
    # 有声摩擦（ず・じ）の雑音は声帯の動きで揺らす
    nmod = noise * (1 - VM + VM * (0.4 + 0.6 * flow / (flow.max() + 1e-9)))
    src = glott * AV + noise * (AH + P['breath'] * AV * flow / (flow.max() + 1e-9))
    y = antiresonate(resonate(src, np.full(N, 270.0), np.full(N, 100.0)), NZ, np.full(N, 100.0))  # 鼻の響き（鼻音以外では打ち消し合う）
    for k in range(4): y = resonate(y, F[k], BW[k])
    fr = resonate(nmod * AF, NC, NB, peak=True) * P['fric']
    out = y + fr
    if robot and metal > 0:
        dly = int(SR * 0.0045); out = lfilter([1] + [0] * (dly - 1) + [metal], [1], out)
    out = lfilter([1, -0.7], [1], out)
    b, a = butter(4, 7000 / (SR / 2)); out = lfilter(b, a, out)
    if EQ is not None and P['eq'] > 0:
        from scipy.signal import firwin2
        f = np.array(EQ['f']); db = np.array(EQ['db']) * P['eq']
        db = np.where(f > 7000, np.minimum(db, 0), db)   # 7kHzより上は持ち上げない
        h = firwin2(513, f / (SR / 2), 10 ** (db / 20)); out = np.convolve(out, h, mode='same')
    out /= (np.max(np.abs(out)) + 1e-9) / 0.89
    return out

def write_wav(path, x):
    from scipy.io import wavfile
    wavfile.write(path, SR, (x * 32767).astype(np.int16))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('text'); ap.add_argument('out')
    ap.add_argument('--speed', type=float, default=1.0); ap.add_argument('--pitch', type=float, default=1.0); ap.add_argument('--metal', type=float, default=0.0)
    a = ap.parse_args()
    write_wav(a.out, synth(plan(analyze(a.text), a.speed), a.pitch, a.metal > 0, a.metal)); print('ok', a.out)
