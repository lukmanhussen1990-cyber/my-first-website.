"""Forced-align a narration WAV against its known script -> word timings JSON.

Usage: python3 align.py narration.wav script.txt out.json
Uses PocketSphinx's built-in aligner (free, offline). Words keep their original
spelling/punctuation for captions; a normalized form is fed to the aligner.
"""
import json, re, subprocess, sys, tempfile, os
from pocketsphinx import Decoder

wav, script_path, out_path = sys.argv[1:4]
text = open(script_path).read()

# Caption tokens: original words (keep punctuation), split hyphenated words for alignment.
tokens = text.split()
align_words, owner = [], []  # normalized words fed to the aligner + index of caption token
for i, tok in enumerate(tokens):
    norm = re.sub(r"[^a-z'\- ]", "", tok.lower()).strip("'")
    for part in [p for p in norm.split("-") if p]:
        align_words.append(part)
        owner.append(i)

with tempfile.TemporaryDirectory() as td:
    raw = os.path.join(td, "a.raw")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-ac", "1", "-ar", "16000",
                    "-f", "s16le", raw], check=True)
    audio = open(raw, "rb").read()

dec = Decoder(samprate=16000, bestpath=False)
missing = [w for w in set(align_words) if dec.lookup_word(w) is None]
if missing:
    print("not in dictionary:", missing, file=sys.stderr)
dec.set_align_text(" ".join(align_words))
dec.start_utt()
dec.process_raw(audio, full_utt=True)
dec.end_utt()

segs = [(s.word, s.start_frame / 100.0, (s.end_frame + 1) / 100.0) for s in dec.seg()
        if s.word not in ("<s>", "</s>", "<sil>", "[NOISE]")]
# strip pronunciation-variant suffixes like word(2)
segs = [(re.sub(r"\(\d+\)$", "", w), a, b) for w, a, b in segs]
if len(segs) != len(align_words):
    print(f"warning: aligned {len(segs)} of {len(align_words)} words", file=sys.stderr)

words = []
for (w, a, b), idx in zip(segs, owner):
    if words and words[-1]["i"] == idx:      # merge hyphen parts back into one caption word
        words[-1]["end"] = b
    else:
        words.append({"i": idx, "text": tokens[idx], "start": a, "end": b})
json.dump({"words": words}, open(out_path, "w"), indent=1)
print(f"{len(words)} words aligned; last ends at {words[-1]['end']:.2f}s")
