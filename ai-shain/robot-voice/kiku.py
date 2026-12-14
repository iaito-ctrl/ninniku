"""「聞くAI」で音声を採点する
- SenseVoice（文字起こし）: 台本と同じ言葉に聞こえるか
- DNSMOS（Microsoft）: 音質 1〜5点（SIG=声のきれいさ／かすれ・ゆがみが少ないほど高い、OVRL=総合）
使い方: python3 kiku.py 音声ファイル... --ref "台本"
"""
import sys, subprocess, argparse, difflib, re
import numpy as np, onnxruntime as ort, sherpa_onnx
A = '/tmp/claude-0/s/200411506288/scratchpad/asr'
SV = f'{A}/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17'
DNS = f'{A}/dns/DNSMOS/DNSMOS/sig_bak_ovr.onnx'

def load16k(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(model=f'{SV}/model.int8.onnx', tokens=f'{SV}/tokens.txt', language='ja', use_itn=True, num_threads=4)
def transcribe(a):
    s = rec.create_stream(); s.accept_waveform(16000, a); rec.decode_stream(s); return s.result.text

sess = ort.InferenceSession(DNS)
p_ovr = np.poly1d([-0.06766283, 1.11546468, 0.04602535]); p_sig = np.poly1d([-0.08397278, 1.22083953, 0.0052439]); p_bak = np.poly1d([-0.13166888, 1.60915514, -0.39604546])
def dnsmos(a):
    L = int(9.01 * 16000)
    while len(a) < L: a = np.append(a, a)
    hops = int(np.floor(len(a) / 16000) - 9.01) + 1; r = []
    for i in range(hops):
        seg = a[i * 16000: i * 16000 + L]
        if len(seg) < L: continue
        sig, bak, ovr = sess.run(None, {'input_1': seg[np.newaxis, :].astype(np.float32)})[0][0]
        r.append((p_sig(sig), p_bak(bak), p_ovr(ovr)))
    return np.mean(r, axis=0)

import pykakasi
_kks = pykakasi.kakasi()
def norm(t):
    t = re.sub(r'[、。，．,.!?！？\s]', '', t)
    t = t.replace('2200', '二千二百')
    return ''.join(x['hira'] for x in _kks.convert(t))   # 読み（ひらがな）で比べる
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('files', nargs='+'); ap.add_argument('--ref', default='')
    a = ap.parse_args()
    for f in a.files:
        x = load16k(f); t = transcribe(x); sig, bak, ovr = dnsmos(x)
        line = f'{f.split("/")[-1]}\n  聞こえた言葉: {t}\n  音質 SIG(声のきれいさ)={sig:.2f}  OVRL(総合)={ovr:.2f}'
        if a.ref:
            ratio = difflib.SequenceMatcher(None, norm(a.ref), norm(t)).ratio()
            line += f'  台本との一致={ratio*100:.0f}%'
        print(line)
