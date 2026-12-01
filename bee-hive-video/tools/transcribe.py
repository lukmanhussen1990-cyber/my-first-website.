"""Word-level timestamps for the voiceover (free, runs locally with faster-whisper).

usage: HF_HUB_DISABLE_XET=1 python3 tools/transcribe.py audio/voiceover.mp3 audio/asr.json
(HF_HUB_DISABLE_XET=1 makes the model download use the plain CDN instead of the Xet storage host.)
"""
import sys, json, subprocess
import numpy as np
from faster_whisper import WhisperModel

raw = subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                     capture_output=True, check=True).stdout
audio = np.frombuffer(raw, dtype=np.float32)  # decode ourselves: avoids PyAV version clashes
model = WhisperModel("base.en", device="cpu", compute_type="int8")
segs, _ = model.transcribe(audio, word_timestamps=True, beam_size=5)
words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words]
json.dump(words, open(sys.argv[2], "w"), indent=0)
print("words:", len(words))
