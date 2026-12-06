"""Episode 28 audio: the user's voiceover only (no SFX, no music - the user's standing preference since episode 2),
padded to the episode length; with in/cta.mp3 beside the voiceover (the promo version), the sponsor CTA line at
cuts.CTA_START: its pauses tightened (cut in silence), a touch faster, matched in loudness to the voiceover.
Usage: python3 -I audio.py <vo.mp3> <out.wav> [cta_out.wav]   then normalize.sh to -14 LUFS.
(cta_out.wav: the edited CTA alone, for its word timings.)"""
import os, re, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cuts import TOTAL, CTA_START
SR = 48000
VO, OUT = sys.argv[1], sys.argv[2]
CTA = os.path.join(os.path.dirname(os.path.abspath(VO)), "cta.mp3")
CTA_CUT = ((1.30, 1.48), (5.22, 5.46), (6.80, 6.90), (7.56, 7.64), (8.66, 8.76))   # (in the take's silences,
CTA_TEMPO = 1.07   # each pause kept short, not removed: "do. | So", "Odd. | A:", "away. | B:", "B: | marry", "Dale. | Comment")


def pcm(path, af=None):
    cmd = ["ffmpeg", "-v", "error", "-i", path] + (["-af", af] if af else []) + ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32)


def lufs(x):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", "ebur128",
                        "-f", "null", "-"], input=x.astype(np.float32).tobytes(), capture_output=True)
    return float(re.findall(r"I:\s+(-?[0-9.]+) LUFS", r.stderr.decode())[-1])


vo = pcm(VO)
N = int(round(TOTAL * SR))
mix = np.zeros(N, np.float32)
mix[:min(N, len(vo))] = vo[:N]
if os.path.exists(CTA):
    keep = "+".join(f"between(t,{a},{b})" for a, b in CTA_CUT)
    cta = pcm(CTA, f"aselect='not({keep})',asetpts=N/SR/TB,atempo={CTA_TEMPO}")
    cta = cta * 10 ** ((lufs(vo) - lufs(cta)) / 20)
    i0 = int(round(CTA_START * SR))
    mix[i0:i0 + len(cta)] += cta[:max(0, N - i0)]
    print(f"CTA {len(cta) / SR:.2f} s at {CTA_START} s, ends {CTA_START + len(cta) / SR:.2f} (episode ends {TOTAL:.2f})")
    if len(sys.argv) > 3:
        with wave.open(sys.argv[3], "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((np.clip(cta, -1, 1) * 32767).astype(np.int16).tobytes())
pcm16 = (np.clip(np.stack([mix, mix], axis=1), -1, 1) * 32767).astype(np.int16)
with wave.open(OUT, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm16.tobytes())
print("wrote", OUT, N / SR, "s")
