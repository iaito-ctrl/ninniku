import sys
import json,subprocess
sc=json.load(open('scenes.json'));total=sc[-1]['start']+sc[-1]['dur']
nv=len(sc)-1
# ambient pad: A minor add9, slow swell; F major for the closing scenes
def pad(freqs,dur,name):
    expr='+'.join(f'{a}*sin(2*PI*{f}*t)*(0.6+0.4*sin(2*PI*{0.07+i*0.03}*t))' for i,(f,a) in enumerate(freqs))
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','lavfi','-i',f'aevalsrc={expr}:s=44100:d={dur}',
      '-af','lowpass=f=1400,aecho=0.8:0.85:400|700:0.35|0.25,volume=0.9','-ac','2',name],check=True)
split=sc[10]['start']
pad([(110,.05),(164.81,.04),(220,.035),(261.63,.025),(493.88,.012)],split+2,'padA.wav')
pad([(87.31,.05),(130.81,.04),(174.61,.035),(220,.03),(392,.012)],total-split+2,'padB.wav')
inp=[];flt=[];labels=[]
for i in range(nv):
    d=int((sc[i]['start']+(0.5 if i==0 else 0.2))*1000)
    inp+=['-i',f'voice/{i+1}.wav'];flt.append(f'[{i+1}:a]aresample=44100,highpass=f=80,volume=1.5,adelay={d}|{d}[v{i}]');labels.append(f'[v{i}]')
k=nv+1
inp+=['-i','padA.wav','-i','padB.wav']
flt.append(f'[{k}:a]afade=t=in:d=2,afade=t=out:st={split-0.5}:d=2.5[pa]')
sd=int(split*1000)
flt.append(f'[{k+1}:a]afade=t=in:d=2.5,adelay={sd-500}|{sd-500},afade=t=out:st={total-2.5}:d=2.5[pb]')
labels+=['[pa]','[pb]']
flt.append(''.join(labels)+f'amix=inputs={len(labels)}:normalize=0:duration=longest,atrim=0:{total},loudnorm=I=-15:TP=-1.5:LRA=11[out]')
subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate','24','-i','frames/%05d.jpg']+inp+['-filter_complex',';'.join(flt),
  '-map','0:v','-map','[out]','-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-preset','medium','-c:a','aac','-b:a','160k','-movflags','+faststart',sys.argv[1] if len(sys.argv)>1 else '../chikyu-ookisa.mp4'],check=True)
print('ok',total)
