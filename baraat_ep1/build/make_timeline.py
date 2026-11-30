# Builds timeline.json: start time of every voice line (from real durations) + per-frame mouth envelopes
import json, subprocess, numpy as np, sys
FPS=30
def load(path):
    raw=subprocess.run(['ffmpeg','-v','error','-i',path,'-ac','1','-ar','16000','-f','s16le','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.int16).astype(np.float32)/32768
def trim_bounds(x,sr=16000,th=0.015):
    a=np.abs(x);idx=np.where(a>th)[0]
    return (idx[0]/sr, idx[-1]/sr) if len(idx) else (0,len(x)/sr)
def env(x,sr=16000):
    hop=sr//FPS;n=len(x)//hop;e=np.array([np.sqrt(np.mean(x[i*hop:(i+1)*hop]**2)) for i in range(n)])
    if e.max()>0:e=e/np.percentile(e,95)
    e=np.clip(e,0,1.2);k=np.array([0.25,0.5,0.25]);e=np.convolve(e,k,'same')
    return [round(float(v),3) for v in e]
# (file, speaker, caption, caption style, gap before)
L=[('l01_golu','golu','Bhai, Chacha teen ghante se naagin dance kar rahe hain. Inki battery khatam kyun nahi hoti?','y',1.0),
   ('l02_aryan','aryan','Battery chhod… GPS bees minute bol raha tha. Teen ghante ho gaye, gaon aaya hi nahi.','w',0.35),
   ('l03_chacha','chacha','Arre beta! Baraat time pe pahunch gayi, toh izzat kya reh jayegi? Nacho!','y',0.3),
   ('l04_driver','driver','Pahunch gaye sahab… shaadi wala gaon.','y',2.2),
   ('l05_golu','golu','Bhai… yahan toh koi bhi nahi hai. Na band, na khana… na log.','y',0.45),
   ('l06_aryan','aryan','Par saari lights jal rahi hain… jaise kisi ka intezaar ho raha ho.','w',1.4),
   ('l07_voice','voice','Dulhe raja aa gaye… swagat hai.','p',1.1),
   ('l08_golu','golu','Aryan… woh banner padh.','y',0.5),
   ('l09_aryan','aryan','Dulha… Aryan? Yeh toh mera naam hai! Shaadi toh Rinku bhaiya ki thi!','w',1.3),
   ('l10_aryan','aryan','Golu? Chacha…? Sab kahan gaye?!','w',1.6),
   ('l11_mummy','mummy','Aryan, tu hai kahan? Baraat toh do ghante pehle pahunch gayi… aur Golu toh tere saath tha hi nahi!','b',3.0),
   ('l12_voice','voice','Aao na… mahurat nikla ja raha hai.','p',2.0)]
t=0.0;out=[]
for f,spk,cap,sty,gap in L:
    x=load(f'vo/{f}.mp3');s,e=trim_bounds(x);dur=len(x)/16000
    t+=gap; start=round(t-s,3)  # align so speech onset lands exactly on t
    out.append(dict(file=f,speaker=spk,caption=cap,style=sty,start=start,speech_on=round(t,3),speech_off=round(start+e,3),dur=round(dur,3),env=env(x)))
    t=start+e
end=t
print(json.dumps([(o['file'],o['speech_on'],o['speech_off']) for o in out],indent=0))
print('last speech ends',round(end,2))
json.dump(dict(fps=FPS,lines=out),open('build/timeline.json','w'))
d=load('sfx/dhol.mp3');de=env(d)
json.dump(dict(fps=FPS,lines=out,dhol=de),open('build/timeline.json','w'))
open('build/timeline.js','w').write('window.TL='+json.dumps(dict(fps=FPS,lines=out,dhol=de))+';')
print('dhol frames',len(de))
