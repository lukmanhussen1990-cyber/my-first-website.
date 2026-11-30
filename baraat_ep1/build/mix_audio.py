# Full soundtrack: VO lines (lip-synced timings) + music/SFX bed -> build/mix_full.wav
import json, subprocess, numpy as np
TL=json.load(open('build/timeline.json'));END=76.0
def rms_gain(path,target_db=-19.0):
    raw=subprocess.run(['ffmpeg','-v','error','-i',path,'-ac','1','-ar','16000','-f','s16le','-'],capture_output=True).stdout
    x=np.frombuffer(raw,np.int16).astype(np.float32)/32768;v=x[np.abs(x)>0.02]
    r=np.sqrt(np.mean(v**2)) if len(v) else 0.1;return 10**(target_db/20)/r
ins=[];fl=[];vo=[]
def inp(args):ins.extend(args);return len(ins_idx)
ins_idx=[]
def add_input(*a):ins.extend(a);ins_idx.append(1);return len(ins_idx)-1
EXTRA={'l07_voice':'highpass=f=320,lowpass=f=3000,aecho=0.8:0.6:230|460:0.32|0.16,',
       'l11_mummy':'highpass=f=380,lowpass=f=3400,acompressor=threshold=0.1:ratio=3,',
       'l12_voice':'aecho=0.8:0.45:45:0.22,'}
for l in TL['lines']:
    f=f"vo/{l['file']}.mp3";g=rms_gain(f)*(1.15 if l['file']=='l12_voice' else 1.0)
    i=add_input('-i',f);d=int(round(l['start']*1000))
    fl.append(f"[{i}]aresample=48000,aformat=channel_layouts=stereo,{EXTRA.get(l['file'],'')}volume={g:.3f},adelay={d}|{d}[v{i}]");vo.append(f"[v{i}]")
fl.append(f"{''.join(vo)}amix=inputs={len(vo)}:normalize=0,asplit=2[vob][vosc]")
def sfx(path,start,vol,extra=''):
    i=add_input('-i',path);d=int(round(start*1000))
    fl.append(f"[{i}]aresample=48000,aformat=channel_layouts=stereo,{extra}volume={vol},adelay={d}|{d}[s{i}]");return f"[s{i}]"
beds=[]
# dhol: 0 -> brake, cut sharply, ducked under dialogue
i=add_input('-i','sfx/dhol.mp3')
fl.append(f"[{i}]aresample=48000,aformat=channel_layouts=stereo,atrim=0:20.42,afade=t=in:d=0.25,afade=t=out:st=20.36:d=0.06,volume=0.85[dh]")
fl.append("[dh][vosc]sidechaincompress=threshold=0.04:ratio=5:attack=15:release=350:makeup=1[dhd]");beds.append('[dhd]')
# engine rumble while driving
i=add_input('-f','lavfi','-i',f'anoisesrc=color=brown:amplitude=0.6:d=23:r=48000')
fl.append(f"[{i}]lowpass=f=130,highpass=f=30,volume='0.9*(1+0.08*sin(2*PI*1.3*t))':eval=frame,afade=t=out:st=21.0:d=1.4,aformat=channel_layouts=stereo[eng]");beds.append('[eng]')
beds.append(sfx('sfx/brake.mp3',20.2,0.9))
# night crickets bed after the stop (10 s loop repeated)
i=add_input('-stream_loop','6','-i','sfx/crickets.mp3')
fl.append(f"[{i}]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{END-21.3},afade=t=in:d=2.5,volume=0.55,adelay=21300|21300[cr]");beds.append('[cr]')
# horror drone rising from the reveal
i=add_input('-f','lavfi','-i',f"aevalsrc='0.22*(sin(2*PI*55*t)+0.7*sin(2*PI*55.6*t)+0.35*sin(2*PI*82.4*t))*min(1,t/12)':d={END-30}:s=48000")
fl.append(f"[{i}]lowpass=f=400,aformat=channel_layouts=stereo,volume=0.55,afade=t=out:st={END-30-1.0}:d=1.0,adelay=30000|30000[dr]");beds.append('[dr]')
# loudspeaker crackle before the whisper
i=add_input('-f','lavfi','-i',"anoisesrc=color=white:amplitude=0.5:d=1.2:r=48000")
fl.append(f"[{i}]bandpass=f=1800:w=1500,volume='if(lt(mod(t*13,1),0.35),0.6,0.05)':eval=frame,afade=t=out:st=0.9:d=0.3,aformat=channel_layouts=stereo,adelay=36350|36350[ck]");beds.append('[ck]')
beds.append(sfx('sfx/sting.mp3',50.95,0.75))
beds.append(sfx('sfx/ring.mp3',55.55,0.7))
# call-accept click
i=add_input('-f','lavfi','-i',"aevalsrc='0.5*sin(2*PI*1500*t)*exp(-60*t)':d=0.15:s=48000")
fl.append(f"[{i}]aformat=channel_layouts=stereo,adelay=57700|57700[cl]");beds.append('[cl]')
beds.append(sfx('sfx/sting.mp3',65.75,0.95))
# blackout boom into the poll
i=add_input('-f','lavfi','-i',"aevalsrc='0.9*sin(2*PI*(70-40*t)*t)*exp(-2.2*t)':d=2.5:s=48000")
fl.append(f"[{i}]aformat=channel_layouts=stereo,adelay=69950|69950[bm]");beds.append('[bm]')
fl.append(f"[vob]{''.join(beds)}amix=inputs={len(beds)+1}:normalize=0,atrim=0:{END},afade=t=out:st={END-0.8}:d=0.8,alimiter=limit=0.89:level=false[out]")
cmd=['ffmpeg','-v','error','-y',*ins,'-filter_complex',';'.join(fl),'-map','[out]','-ar','48000','-c:a','pcm_s16le','build/mix_full.wav']
r=subprocess.run(cmd,capture_output=True,text=True);print(r.stderr[-2000:] or 'mix ok')
