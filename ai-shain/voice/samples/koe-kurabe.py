import sys,numpy as np,soundfile as sf
sys.path.insert(0,'.');import kk
def style(mix):return sum(w*kk.k.get_voice_style(n) for n,w in mix.items())
F={'jm_kumo':.65,'am_michael':.2,'bm_george':.15};B={'jm_kumo':.8,'bm_george':.2}
def trim(y):
  i=np.where(np.abs(y)>.01)[0];return y[max(0,i[0]-240):i[-1]+1200]
def say(t,st,sp):
  y,sr=kk.k.create(kk.g(t),voice=st,speed=sp,lang='ja',is_phonemes=True);return trim(y)
SR=24000;sil=lambda s:np.zeros(int(SR*s))
old=[('千八百五十一年、パリ。',.45),('物理学者の、',.15),('レオン・フーコー。',.45),('その糸を、火で焼き切って、静かに放します。',.45),('すると、',.15),('揺れる向きが、少しずつ、ずれていきました。',.45),('一時間で、約十一度。',.45)]
# 改善：言い回しで文脈を足す・大事な所の前後で間を長く・数字は少しゆっくり
new=[('千八百五十一年、',.25,1.15),('フランスの、パリ。',.6,1.2),('物理学者、レオン・フーコーです。',.55,1.2),('その糸を、火を使って焼き切り、',.2,1.25),('静かに、放します。',.7,1.2),('すると、',.35,1.25),('揺れる向きが、少しずつ、ずれていきました。',.6,1.22),('一時間で、',.25,1.15),('約、十一度。',.8,1.1)]
def build(lines,st,fixed):
  out=[]
  for l in lines:
    if fixed:t,g=l;sp=1.25
    else:t,g,sp=l
    out+= [say(t,st,sp),sil(g)]
  return np.concatenate(out)
beep=lambda f:np.concatenate([sil(.4),.25*np.sin(2*np.pi*f*np.arange(int(SR*.18))/SR)*np.hanning(int(SR*.18)),sil(.6)])
D='/tmp/claude-0/s/200411506288/scratchpad/koe/'
a=build(old,style(F),True);b=build(new,style(F),False);c=build(new,style(B),False)
for n,y in zip('abc',[a,b,c]):sf.write(D+n+'.wav',y,SR)
allw=np.concatenate([beep(880),a,beep(880),beep(880),b,beep(880),beep(880),beep(880),c])
sf.write(D+'all.wav',allw/np.abs(allw).max()*.9,SR);print('ok',len(a)/SR,len(b)/SR,len(c)/SR)
