import sys, types, soundfile as sf, pyopenjtalk
from misaki import ja
class _F: pass
def fake_tagger(text):
    out=[]
    for n in pyopenjtalk.run_frontend(text):
        w=types.SimpleNamespace(); w.surface=n['string']; f=_F()
        p=n['pron'].replace('’','') if n['pron'] not in ('*','') else None
        f.pron=p; f.kana=p; w.feature=f
        w.is_unk=False; w.char_type=7 if n['pos']=='記号' else 2; out.append(w)
    return out
ja.Tagger=lambda *a,**k: fake_tagger
from kokoro_onnx import Kokoro
D='/tmp/claude-0/s/200411506288/scratchpad/kokoro/'
k=Kokoro(D+'kokoro-v1.0.onnx',D+'voices-v1.0.bin')
g=ja.JAG2P()
def say(text, voice='jm_kumo', speed=1.0):
    ps=g(text); y,sr=k.create(ps, voice=voice, speed=speed, lang='ja', is_phonemes=True); return y,sr,ps
if __name__=='__main__':
    y,sr,ps=say(sys.argv[2], sys.argv[1]); print(ps); sf.write(sys.argv[3],y,sr); print(sr, round(len(y)/sr,2))
