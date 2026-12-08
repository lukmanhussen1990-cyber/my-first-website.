"""Edit Little Johnny Ep.3 (Supply & Demand): audio mix + timeline + captions -> MP4.
usage: python edit.py [out.mp4] [--draft]   (--draft = 540x960, fast)"""
import json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(ROOT, "audio_ep3")
A1 = os.path.join(ROOT, "audio")
OUT = next((a for a in sys.argv[1:] if a.endswith(".mp4")), os.path.join(ROOT, "episodes", "ep3", "little_johnny_ep3.mp4"))
DRAFT = "--draft" in sys.argv
W, H = (540, 960) if DRAFT else (1080, 1920)
FPS = 30
SR = 48000
K = W / 1080  # scale for pixel constants

# ------------------------------------------------------------------ audio helpers
def load(path, af=None):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path] + (["-af", af] if af else []) + ["-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


TEMPO = 1.0    # natural narrator speed
words = json.load(open(os.path.join(A, "words.json")))["words"]
for _w in words:
    _w["s"] /= TEMPO
    _w["e"] /= TEMPO
toks = [w["w"] for w in words]


def wi(token, occ=1):
    n = 0
    for i, t in enumerate(toks):
        if t.lower().strip(".,?!") == token.lower():
            n += 1
            if n == occ:
                return i
    raise KeyError((token, occ))


# --- gap plan: index of the word BEFORE a gap -> gap length in seconds.
# Gaps can be LONGER than in the recording (silence is inserted) so every sound effect gets its own pause.
target_gap = {wi("johnny", 1): 0.8, wi("bob", 1): 1.2, wi("business"): 0.6, wi("cup", 1): 0.6, wi("hit"): 1.4,
              wi("lemonade", 2): 1.0, wi("up"): 0.95, wi("shortage"): 1.25, wi("price", 1): 1.0, wi("more", 2): 1.0,
              wi("demand", 2): 0.55, wi("buy"): 0.6, wi("sell"): 0.5, wi("meet"): 0.45, wi("price", 3): 1.1, wi("greedy"): 0.6,
              wi("cup", 2): 0.95, wi("it"): 1.5, wi("buyers", 2): 0.5, wi("surplus"): 0.45, wi("down"): 0.85, wi("lemons"): 0.55}
DEFAULT_GAP = 0.42
edits = []   # (original time, delta): delta < 0 removes |delta| seconds at t, delta > 0 inserts silence at t
for i in range(len(words) - 1):
    g = words[i + 1]["s"] - words[i]["e"]
    tgt = target_gap.get(i, DEFAULT_GAP if g > DEFAULT_GAP else g)
    if abs(tgt - g) < 0.01:
        continue
    if tgt < g:
        edits.append((words[i]["e"] + tgt / 2, -(g - tgt)))
    else:
        edits.append((words[i]["e"] + g / 2, tgt - g))
edits.sort()


def nt(t):
    """original narration time -> edited time"""
    d = 0.0
    for a, delta in edits:
        if delta < 0:
            b = a - delta
            if t >= b:
                d += delta
            elif t > a:
                d -= (t - a)
        elif t >= a:
            d += delta
    return t + d


narr = load(os.path.join(A, "narration.mp3"))
END_ORIG = words[-1]["e"] + 0.3
pieces, pos = [], 0.0
for a, delta in edits:
    pieces.append(narr[int(pos * SR):int(a * SR)].copy())
    if delta < 0:
        pos = a - delta
    else:
        pieces.append(np.zeros((int(delta * SR), 2), np.float32))
        pos = a
pieces.append(narr[int(pos * SR):int(END_ORIG * SR)].copy())
fz = int(0.008 * SR)
for p in pieces:
    if len(p) > 2 * fz:
        p[:fz] *= np.linspace(0, 1, fz)[:, None]
        p[-fz:] *= np.linspace(1, 0, fz)[:, None]
voice = np.concatenate(pieces)
voice[-int(0.06 * SR):] *= np.linspace(1, 0, int(0.06 * SR))[:, None]


def S(token, occ=1):   # edited start time of a word
    return nt(words[wi(token, occ)]["s"])


def E(token, occ=1):
    return nt(words[wi(token, occ)]["e"])


T_NARR = len(voice) / SR
T_CUT = T_NARR + 0.3
T_MOM = T_CUT + 0.68          # Mom starts talking ("My" is 0.22 s into her clip) after the door burst
MOM_WORDS = [(0.22, 0.44), (0.64, 1.24), (1.76, 2.22)]     # My / lemons? / Johnny!
T_H2 = T_MOM + 1.62           # cut to the close-up right before "JOHNNY!"
T_H3 = T_MOM + 2.62           # explosion after she finishes
T_END = T_H3 + 1.4
TOTAL = T_END + 3.2
print(f"narration {len(narr)/SR:.2f}s -> {T_NARR:.2f}s, total video {TOTAL:.2f}s")

# ------------------------------------------------------------------ mix
mix = np.zeros((int(TOTAL * SR) + SR, 2), np.float32)   # sound-effects bus
vbus = np.zeros_like(mix)                                # dialogue bus
mbus = np.zeros_like(mix)                                # music bus


def put(sig, t, gain=1.0, fade_out_at=None, fade=0.25, bus=None):
    sig = sig * gain
    if fade_out_at is not None:
        n = max(0, int((fade_out_at - t) * SR))
        if n < len(sig):
            f = int(fade * SR)
            sig = sig[:n + f].copy()
            sig[n:n + f] *= np.linspace(1, 0, len(sig[n:n + f]))[:, None]
    i = int(t * SR)
    j = min(len(mix), i + len(sig))
    tgt = mix if bus is None else bus
    j = min(len(tgt), i + len(sig))
    tgt[i:j] += sig[:j - i]


sfx = {n[:-4]: load(os.path.join(A1, "sfx", n)) for n in os.listdir(os.path.join(A1, "sfx"))}
for extra in ("audio_ep2", "audio_ep3"):
    sfx.update({n[:-4]: load(os.path.join(ROOT, extra, "sfx", n)) for n in os.listdir(os.path.join(ROOT, extra, "sfx"))})
music = load(os.path.join(A1, "music.mp3"))     # series theme
mom = load(os.path.join(A, "mom_lemons.mp3"))
T_SCRATCH = E("down") + 0.03                    # music stops on a record scratch before the Mom reveal

# every moment someone is talking (narrator + Mom), padded; sound effects are never allowed inside these
speech = [(nt(w["s"]) - 0.06, nt(w["e"]) + 0.1) for w in words] + [(T_MOM + a - 0.06, T_MOM + b + 0.1) for a, b in MOM_WORDS]
speech.sort()
merged = []
for a, b in speech:
    if merged and a - merged[-1][1] < 0.2:
        merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
    else:
        merged.append((a, b))
speech = merged
skipped = []


def fx(name, t, gain):
    """Place a sound effect only in silence: push it out of speech, and trim it (with a fade) before the next line."""
    sig = sfx[name]
    for a, b in speech:
        if a <= t < b:
            t = b
            break
    nxt = min([a for a, b in speech if a > t], default=None)
    if nxt is not None:
        n = int((nxt - 0.03 - t) * SR)
        if n < int(0.12 * SR):
            skipped.append(name)
            return
        if n < len(sig):
            sig = sig[:n].copy()
            f = min(int(0.08 * SR), n // 3)
            sig[-f:] *= np.linspace(1, 0, f)[:, None]
    put(sig, t, gain)


mus = music[:int(T_SCRATCH * SR)].copy()
env = np.abs(voice[:, 0])
k = int(0.25 * SR)
env = np.convolve(env, np.ones(k) / k, mode="same")
duck = 1 - 0.5 * np.clip(env / (env.max() * 0.25), 0, 1)
n = min(len(mus), len(duck))
mus[:n] *= duck[:n, None]
mus[:int(0.8 * SR)] *= np.linspace(0, 1, int(0.8 * SR))[:, None]
mus[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))[:, None]
put(mus, 0.0, 0.18, bus=mbus)
put(voice, 0.0, 1.0, bus=vbus)
put(mom, T_MOM, 1.15, bus=vbus)

fx("record_scratch", E("johnny", 1) + 0.02, 0.7)
fx("record_scratch", E("bob", 1) + 0.02, 0.7)
fx("dog_bark", E("bob", 1) + 0.4, 0.8)
fx("sizzle", E("hit") + 0.03, 0.75)
fx("dog_panting", E("lemonade", 2) + 0.03, 0.7)
fx("vine_boom", E("up") + 0.03, 0.75)
fx("angry_dogs", E("shortage") + 0.03, 0.7)
fx("cash_register", E("price", 1) + 0.03, 0.8)
fx("lemon_squeeze", E("more", 2) + 0.03, 0.8)
fx("angelic_choir", E("price", 3) + 0.03, 0.45)
fx("vine_boom", E("cup", 2) + 0.03, 0.75)
fx("crickets", E("it") + 0.05, 0.8)
fx("record_scratch", T_SCRATCH, 0.8)
fx("door_burst", T_CUT, 0.9)
fx("dun_dun_dun", T_CUT + 0.05, 0.4)
fx("whoosh", T_H3 - 0.12, 0.5)
fx("explosion", T_H3, 0.9)
fx("dog_bark", T_H3 + 0.75, 0.5)
if skipped:
    print("skipped (no room between lines):", skipped)

venv = np.abs(vbus).max(axis=1)
w_ = int(0.12 * SR)
venv = np.convolve(venv, np.ones(w_) / w_, mode="same")
ref = np.percentile(venv[venv > 1e-4], 60) if np.any(venv > 1e-4) else 1.0
act = np.clip(venv / (ref * 0.5), 0, 1)
r_ = int(0.3 * SR)
act = np.clip(np.convolve(act, np.ones(r_) / r_, mode="same") * 1.3, 0, 1)
SFX_LEVEL = 0.7
mix *= ((1 - act) ** 2)[:, None]       # hard gate: effects are silent whenever a voice is active
sp_mask = np.zeros(len(mix), bool)
for a, b in speech:
    sp_mask[max(0, int(a * SR)):int(b * SR)] = True
_e = lambda x: float(np.sum(x ** 2)) + 1e-12
print(f"sound-effect energy inside speech vs outside: {10 * np.log10(_e(mix[sp_mask]) / _e(mix[~sp_mask])):.1f} dB")
bg = mix * SFX_LEVEL + mbus * (1 - 0.65 * act)[:, None]
_m = act > 0.6
_rms = lambda x: float(np.sqrt(np.mean(x ** 2)) + 1e-9)
print(f"voice vs background while talking: {20 * np.log10(_rms(vbus[_m]) / _rms(bg[_m])):.1f} dB "
      f"(loudest SFX moment under voice: {20 * np.log10(np.abs(vbus[_m]).max() / max(np.abs(bg[_m]).max(), 1e-9)):.1f} dB peak ratio)")
mix = bg + vbus

mix = mix[:int(TOTAL * SR)]
peak = np.abs(mix).max()
mix *= 0.89 / max(peak, 1e-6)
wav = os.path.join(ROOT, "mix_ep3.f32")
mix.astype(np.float32).tofile(wav)

# ------------------------------------------------------------------ captions
FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
HL = {"JOHNNY", "BOB", "LEMONADE", "50¢", "HEATWAVE", "DEMAND", "UP", "SHORTAGE", "PRICE", "MORE", "SUPPLY", "BUYERS",
      "SELLERS", "EQUILIBRIUM", "GREEDY", "$50", "NOBODY", "SURPLUS", "DOWN", "LEMONS", "MOM'S", "BUSINESS"}
EMO = {"BOB.": "🐶", "HIT.": "🔥", "UP.": "📈", "SHORTAGE.": "😰", "MORE.": "💪", "CUP?": "🤑", "IT.": "🦗",
       "SURPLUS,": "📦", "MOM'S.": "💀", "BUSINESS.": "🍋"}


def caption_groups():
    toks2 = []
    i = 0
    while i < len(words):
        w = words[i]["w"].upper()
        nxt_w = words[i + 1]["w"].lower() if i + 1 < len(words) else ""
        if w == "50" and (nxt_w.startswith("cents") or nxt_w.startswith("dollars")):
            unit = "cents" if nxt_w.startswith("cents") else "dollars"
            tail = words[i + 1]["w"][len(unit):]
            toks2.append((("50¢" if unit == "cents" else "$50") + tail, words[i]["s"], words[i + 1]["e"]))
            i += 2
            continue
        toks2.append((w, words[i]["s"], words[i]["e"]))
        i += 1
    groups, cur = [], []
    for k_, (w, s, e) in enumerate(toks2):
        cur.append((w, s, e))
        txt = " ".join(x[0] for x in cur)
        nxt = toks2[k_ + 1][0] if k_ + 1 < len(toks2) else ""
        if w[-1] in ".,?!-" or len(cur) >= 3 or len(txt + " " + nxt) > 15:
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    out = []
    for g in groups:
        out.append(dict(words=[x[0] for x in g], t0=nt(g[0][1]), t1=nt(g[-1][2])))
    for a, b in zip(out, out[1:]):
        a["t1"] = min(b["t0"], a["t1"] + 0.35)
    out[-1]["t1"] = T_NARR
    return out


_cap_cache = {}


def render_caption(words_, size=104, color_all=None):
    key = (tuple(words_), size, color_all)
    if key in _cap_cache:
        return _cap_cache[key]
    size = int(size * K)
    f = ImageFont.truetype(FONT, size)
    stroke = max(2, int(size * 0.11))
    emo = None
    clean = []
    for w in words_:
        if w in EMO:
            emo = EMO[w]
        clean.append(w.rstrip(",.") if not w.endswith("?") and not w.endswith("-") else w)
    widths = [f.getbbox(w, stroke_width=stroke)[2] for w in clean]
    space = int(size * 0.28)
    tw = sum(widths) + space * (len(clean) - 1)
    ew = int(size * 1.05) if emo else 0
    im = Image.new("RGBA", (tw + ew + space + stroke * 2, int(size * 1.45)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = stroke
    for w, wd in zip(clean, widths):
        base = w.strip(",.?!-").replace("—", "")
        col = color_all or ("#FFE135" if base in HL else "#FFFFFF")
        d.text((x, int(size * 0.12)), w, font=f, fill=col, stroke_width=stroke, stroke_fill="#000000")
        x += wd + space
    if emo:
        try:
            ef = ImageFont.truetype(EMOJI, 109)
            eim = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
            ImageDraw.Draw(eim).text((0, 0), emo, font=ef, embedded_color=True)
            eim = eim.crop(eim.getbbox()).resize((ew, ew), Image.LANCZOS)
            im.alpha_composite(eim, (x - space // 2, int(size * 0.18)))
        except Exception as ex:
            print("emoji fail", ex)
    maxw = int(W * 0.9)
    if im.width > maxw:
        im = im.resize((maxw, int(im.height * maxw / im.width)), Image.LANCZOS)
    _cap_cache[key] = im
    return im


def text_img(txt, size, color="#FFFFFF", stroke_col="#000000", font=FONT, stroke_frac=0.1):
    return render_caption([txt], size, color) if False else _plain(txt, size, color, stroke_col, font, stroke_frac)


def _plain(txt, size, color, stroke_col, font, stroke_frac):
    key = ("plain", txt, size, color)
    if key in _cap_cache:
        return _cap_cache[key]
    size = int(size * K)
    f = ImageFont.truetype(font, size)
    st = max(1, int(size * stroke_frac))
    bb = f.getbbox(txt, stroke_width=st)
    im = Image.new("RGBA", (bb[2] + st * 2, bb[3] + st * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((st, st), txt, font=f, fill=color, stroke_width=st, stroke_fill=stroke_col)
    _cap_cache[key] = im
    return im


def paste_center(canvas, im, cx, cy, scale=1.0, alpha=1.0):
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if alpha < 1.0:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def pop(dt):
    if dt < 0:
        return 0
    if dt < 0.05:
        return 0.75 + 0.35 * dt / 0.05
    if dt < 0.12:
        return 1.1 - 0.1 * (dt - 0.05) / 0.07
    return 1.0


# ------------------------------------------------------------------ timeline
R = os.path.join(ROOT, "renders")


def seq_len(name):
    if not os.path.isdir(os.path.join(R, name)):
        return 1
    return len([f for f in os.listdir(os.path.join(R, name)) if f.endswith(".png")])


clips = []


def clip(t0, t1, shot, mode="still", offset=0.0, zoom=(1.0, 1.0), fx=None, punch=(), shake=(), flash=(), center=(0.5, 0.5)):
    clips.append(dict(t0=t0, t1=t1, shot=shot, mode=mode, offset=offset, zoom=zoom, fx=fx, punch=list(punch),
                      shake=list(shake), flash=list(flash), center=center))


clip(0.0, S("and", 1), "a1_walk", "once", punch=[E("johnny", 1) - 0.05])
clips[-1]["zoom_after"] = (E("johnny", 1) - 0.05, 1.12, 1.25)
clip(S("and", 1), S("today"), "ep2_bob_walk", "once", offset=16 / 12 - (S("bob", 1) - S("and", 1)), punch=[S("bob", 1)],
     shake=[(S("bob", 1), 12, 0.3)])
clips[-1]["zoom_after"] = (S("bob", 1), 1.1, 1.22)
clip(S("today"), S("but", 1), "ep3_stand", zoom=(1.0, 1.15), center=(0.55, 0.45), punch=[S("50", 1)])
clip(S("but", 1), E("hit") + 0.05, "ep3_sun", zoom=(1.0, 1.12), center=(0.5, 0.35), fx="heat", punch=[S("heatwave")])
clip(E("hit") + 0.05, S("suddenly"), "ep3_melt", zoom=(1.05, 1.15), fx="heat")
clip(S("suddenly"), S("at", 1), "ep3_line", "once", zoom=(1.0, 1.04), fx="warm", punch=[S("up")], shake=[(E("up"), 14, 0.35)])
clip(S("at", 1), S("so", 1), "ep3_empty", zoom=(1.0, 1.12), center=(0.5, 0.45), fx="warm", punch=[S("shortage")],
     shake=[(E("shortage"), 12, 0.35)])
clip(S("so", 1), E("price", 1) + 0.02, "ep3_stand", zoom=(1.12, 1.2), center=(0.62, 0.48))
clip(E("price", 1) + 0.02, S("in", 2), "ep3_price", "loop", zoom=(1.05, 1.12), center=(0.55, 0.45), fx="warm",
     punch=[E("price", 1) + 0.02, S("more", 2)], flash=[E("price", 1) + 0.02])
clip(S("in", 2), S("but", 2), "ep3_class", zoom=(1.0, 1.0))
clip(S("but", 2), S("nobody"), "ep3_greed", zoom=(1.0, 1.12), center=(0.5, 0.42), punch=[S("50", 3)], shake=[(E("cup", 2), 16, 0.35)])
clip(S("nobody"), S("oh"), "ep3_surplus", zoom=(1.0, 1.1), center=(0.5, 0.5))
clip(S("oh"), T_CUT, "ep3_price", "loop", zoom=(1.25, 1.4), center=(0.36, 0.42))
clip(T_CUT, T_H2, "ep3_mom_door", zoom=(1.0, 1.18), center=(0.5, 0.45), punch=[T_CUT, T_MOM + 0.64],
     shake=[(T_CUT, 30, 0.4), (T_MOM + 0.64, 18, 0.4)], flash=[T_CUT])
clip(T_H2, T_H3, "ep3_mom_close", zoom=(1.05, 1.2), center=(0.5, 0.4), fx="red", punch=[T_MOM + 1.76],
     shake=[(T_MOM + 1.76, 26, 0.6)])
clip(T_H3, T_END, "ep3_boom", "once", shake=[(T_H3, 45, 0.9)], flash=[T_H3], punch=[T_H3])
clip(T_END, TOTAL + 1, None)

_img_cache = {}


def src_img(shot, idx):
    key = (shot, idx)
    if key not in _img_cache:
        p = os.path.join(R, shot, f"{idx:04d}.png")
        if not os.path.exists(p):
            for d in ("previews_ep3c", "previews_ep3b", "previews_ep3", "previews_ep2b", "previews_ep2", "previews2", "previews"):
                q = os.path.join(ROOT, d, f"{shot}_0000.png")
                if os.path.exists(q):
                    p = q
                    break
        _img_cache[key] = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS)
    return _img_cache[key]


_phone = {}


def phone_frame(t, c):
    """Shop app on a phone: ADD TO CART -> OUT OF STOCK."""
    sold = t >= S("sold", 2) - 0.05
    if "bg" not in _phone:
        bg = src_img("ep2_store", 0).filter(ImageFilter.GaussianBlur(18 * K))
        _phone["bg"] = Image.eval(bg, lambda v: int(v * 0.55))
        prod = src_img("ep2_product", 0)
        pw, ph = int(560 * K), int(560 * K)
        crop = prod.crop((int(W * 0.12), int(H * 0.18), int(W * 0.88), int(H * 0.18) + int(W * 0.76)))
        _phone["prod"] = crop.resize((pw, ph), Image.LANCZOS)
    key = "sold" if sold else "cart"
    if key not in _phone:
        PW, PH = int(680 * K), int(1300 * K)
        ph_img = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
        d = ImageDraw.Draw(ph_img)
        d.rounded_rectangle((0, 0, PW - 1, PH - 1), radius=int(90 * K), fill="#15151A")
        m = int(28 * K)
        d.rounded_rectangle((m, m, PW - m, PH - m), radius=int(68 * K), fill="#FFFFFF")
        d.rounded_rectangle((PW / 2 - 90 * K, m + 18 * K, PW / 2 + 90 * K, m + 52 * K), radius=int(17 * K), fill="#15151A")
        f1 = ImageFont.truetype(FONT, int(38 * K))
        f2 = ImageFont.truetype(FONT, int(54 * K))
        f3 = ImageFont.truetype(FONT, int(46 * K))
        d.text((m + 40 * K, m + 90 * K), "Stenley Shop", font=f1, fill="#15151A")
        ph_img.paste(_phone["prod"], (int((PW - _phone["prod"].width) / 2), int(m + 160 * K)))
        y = m + 160 * K + _phone["prod"].height + 30 * K
        d.text((m + 40 * K, y), "STENLEY • DOG EDITION", font=f3, fill="#15151A")
        d.text((m + 40 * K, y + 70 * K), "$45.00", font=f2, fill="#3A3A44")
        by = y + 170 * K
        col, label = ("#E63946", "OUT OF STOCK") if sold else ("#2F80ED", "ADD TO CART")
        d.rounded_rectangle((m + 40 * K, by, PW - m - 40 * K, by + 110 * K), radius=int(55 * K), fill=col)
        tb = d.textbbox((0, 0), label, font=f2)
        d.text(((PW - (tb[2] - tb[0])) / 2, by + (110 * K - (tb[3] - tb[1])) / 2 - tb[1]), label, font=f2, fill="#FFFFFF")
        _phone[key] = ph_img
    base = _phone["bg"].copy().convert("RGBA")
    lt = t - c["t0"]
    z = 1.0
    for p in c["punch"]:
        if t >= p:
            z += 0.08 * math.exp(-(t - p) / 0.12)
    z *= min(1.0, 0.85 + lt * 1.5) * 0.76     # smaller so the caption sits below the phone
    im = _phone[key]
    im = im.resize((int(im.width * z), int(im.height * z)), Image.BILINEAR)
    dx = dy = 0
    for (ts, amp, dec) in c["shake"]:
        if t >= ts:
            a = amp * K * math.exp(-(t - ts) / dec)
            dx += rng.uniform(-a, a)
            dy += rng.uniform(-a, a)
    base.alpha_composite(im, (int((W - im.width) / 2 + dx), int(H * 0.36 - im.height / 2 + dy)))
    return base.convert("RGB")


rng = np.random.default_rng(3)
SEPIA = np.array([[0.393, 0.769, 0.189], [0.349, 0.686, 0.168], [0.272, 0.534, 0.131]], np.float32)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = 1 - 0.55 * np.clip(((xx / W - 0.5) ** 2 + (yy / H - 0.5) ** 2 * 0.8) * 2.2, 0, 1)[..., None]


def ease_io(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def frame_at(t):
    c = next(c for c in clips if c["t0"] <= t < c["t1"])
    if c["shot"] == "__phone__":
        return phone_frame(t, c), c
    if c["shot"] is None:
        return Image.new("RGB", (W, H), (8, 6, 10)), c
    lt = t - c["t0"]
    if c["mode"] == "still":
        idx = 0
    else:
        n = seq_len(c["shot"]) or 1
        fi = int(max(0.0, lt + c["offset"]) * 12)
        idx = min(fi, n - 1) if c["mode"] == "once" else fi % n
    im = src_img(c["shot"], idx)
    dur = c["t1"] - c["t0"]
    z = c["zoom"][0] + (c["zoom"][1] - c["zoom"][0]) * ease_io(lt / max(dur, 1e-3))
    if "zoom_after" in c:
        ta, za, zb = c["zoom_after"]
        if t >= ta:
            z = za + (zb - za) * ease_io((t - ta) / max(c["t1"] - ta, 1e-3))
    for p in c["punch"]:
        if t >= p:
            z += 0.08 * math.exp(-(t - p) / 0.12)
    dx = dy = 0.0
    for (ts, amp, dec) in c["shake"]:
        if t >= ts:
            a = amp * K * math.exp(-(t - ts) / dec)
            dx += rng.uniform(-a, a)
            dy += rng.uniform(-a, a)
    cx, cy = c["center"][0] * W, c["center"][1] * H
    cx = min(max(cx, W / (2 * z)), W - W / (2 * z))
    cy = min(max(cy, H / (2 * z)), H - H / (2 * z))
    data = (1 / z, 0, cx - W / (2 * z) + dx, 0, 1 / z, cy - H / (2 * z) + dy)
    out = im.transform((W, H), Image.AFFINE, data, resample=Image.BICUBIC)
    fx = c["fx"]
    if fx or c["flash"]:
        a = np.asarray(out).astype(np.float32)
        if fx == "sepia":
            a = a @ SEPIA.T
            a = a * VIG * (0.94 + 0.06 * rng.random()) + rng.normal(0, 9, a.shape[:2])[..., None]
        elif fx == "sad":
            g = a.mean(axis=2, keepdims=True)
            a = (a * 0.25 + g * 0.75) * np.array([0.88, 0.95, 1.12], np.float32)
            a = a * (0.55 + 0.45 * VIG / VIG.max())
        elif fx == "heat":
            shift = (np.sin(np.arange(H) / H * 46 + lt * 9) * 5 * K).astype(int)
            idx = (np.arange(W)[None, :] - shift[:, None]) % W
            a = a[np.arange(H)[:, None], idx] * np.array([1.1, 1.0, 0.84], np.float32)
        elif fx == "warm":
            a = a * np.array([1.06, 1.0, 0.9], np.float32)
        elif fx == "red":
            pulse = 0.5 + 0.5 * math.sin(lt * 25)
            a = a * np.array([1.0, 0.82 - 0.12 * pulse, 0.82 - 0.12 * pulse], np.float32)
        for fl in c["flash"]:
            if t >= fl and t - fl < 0.25:
                al = 1 - (t - fl) / 0.25
                a = a * (1 - 0.85 * al) + 255 * 0.85 * al
        out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return out, c


groups = caption_groups()
BANNER = None


BOARD = json.load(open(os.path.join(ROOT, "data", "ep3_board.json")))
GX0, GX1 = 0.40 * W, 0.94 * W                          # graph area on the right of the board (clear of Johnny)
GY0, GY1 = (BOARD["y0"] + 0.085) * H, (BOARD["y1"] - 0.03) * H
T_AXES, T_DEM, T_SUP, T_EQ = S("economics"), S("demand", 3), S("supply", 2), S("meet")


def _chalk_line(d, p0, p1, prog, col, wdt):
    if prog <= 0:
        return
    x = p0[0] + (p1[0] - p0[0]) * prog
    y = p0[1] + (p1[1] - p0[1]) * prog
    for o, a in ((0, 255), (2 * K, 120)):
        d.line([(p0[0] + o, p0[1] - o), (x + o, y - o)], fill=col + (a,), width=int(wdt * K))


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def draw_graph(canvas, t):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ox, oy = GX0 + 40 * K, GY1 - 30 * K                  # origin
    ex, ey = GX1, GY0 + 10 * K
    pa = min(1, max(0, (t - T_AXES) / 0.4))
    _chalk_line(d, (ox, oy), (ox, ey), pa, _hex("#F5F5F0"), 6)
    _chalk_line(d, (ox, oy), (ex, oy), pa, _hex("#F5F5F0"), 6)
    if pa >= 1:
        f = ImageFont.truetype(FONT, int(30 * K))
        lab = Image.new("RGBA", (int(180 * K), int(44 * K)), (0, 0, 0, 0))
        ImageDraw.Draw(lab).text((0, 0), "PRICE", font=f, fill="#F5F5F0")
        lab = lab.rotate(90, expand=True)
        layer.alpha_composite(lab, (int(ox - 40 * K), int(ey)))
        d.text((ex - 175 * K, oy + 6 * K), "QUANTITY", font=f, fill="#F5F5F0")
    m = 22 * K
    dem0, dem1 = (ox + m, ey + m), (ex - m, oy - m)      # slopes down
    sup0, sup1 = (ox + m, oy - m), (ex - m, ey + m)      # slopes up
    fl = ImageFont.truetype(FONT, int(42 * K))
    pd = min(1, max(0, (t - T_DEM) / 0.7))
    _chalk_line(d, dem0, dem1, pd, _hex("#7EC8FF"), 12)
    if pd >= 1:
        d.text((dem0[0] + 14 * K, dem0[1] - 50 * K), "DEMAND", font=fl, fill="#7EC8FF")
    ps = min(1, max(0, (t - T_SUP) / 0.7))
    _chalk_line(d, sup0, sup1, ps, _hex("#FFB347"), 12)
    if ps >= 1:
        d.text((sup1[0] - 170 * K, sup1[1] - 52 * K), "SUPPLY", font=fl, fill="#FFB347")
    if t >= T_EQ:
        cx, cy = (dem0[0] + dem1[0]) / 2, (dem0[1] + dem1[1]) / 2
        r = 20 * K * pop(t - T_EQ)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill="#FFE135", outline="#000000", width=int(3 * K))
        fe = ImageFont.truetype(FONT, int(40 * K))
        tb = d.textbbox((0, 0), "EQUILIBRIUM", font=fe)
        d.text((cx - (tb[2] - tb[0]) / 2, cy + 26 * K), "EQUILIBRIUM", font=fe, fill="#FFE135", stroke_width=int(3 * K),
               stroke_fill="#1F3A2E")
    canvas.alpha_composite(layer)


def _fit(txt, size, color):
    im = _plain(txt, size, color, "#000000", FONT, 0.08)
    if im.width > W * 0.92:
        im = im.resize((int(W * 0.92), int(im.height * W * 0.92 / im.width)), Image.LANCZOS)
    return im


def overlays(canvas, t, c):
    global BANNER
    if c["shot"] is None:
        lt = t - c["t0"]
        paste_center(canvas, _fit("LESSON:", 72, "#FFE135"), W / 2, H * 0.30, pop(lt))
        paste_center(canvas, _fit("PRICE UP → BUYERS BUY LESS", 58, "#7EC8FF"), W / 2, H * 0.38, pop(lt - 0.2))
        paste_center(canvas, _fit("PRICE UP → SELLERS SELL MORE", 58, "#FFB347"), W / 2, H * 0.435, pop(lt - 0.5))
        paste_center(canvas, _fit("WHERE THEY MEET =", 66, "#FFFFFF"), W / 2, H * 0.52, pop(lt - 0.9))
        paste_center(canvas, _fit("EQUILIBRIUM", 112, "#FFE135"), W / 2, H * 0.585, pop(lt - 1.1))
        paste_center(canvas, _fit("LITTLE JOHNNY ECONOMICS", 40, "#FFFFFF"), W / 2, H * 0.72, 1.0, 0.85)
        return
    if BANNER is None:
        BANNER = _plain("LITTLE JOHNNY ECONOMICS  •  EP. 3", 34, "#FFFFFF", "#000000", FONT, 0.14)
    paste_center(canvas, BANNER, W / 2, H * 0.085, 1.0, 0.92)
    if c["shot"] == "ep3_class":
        draw_graph(canvas, t)
    if T_NARR <= t:
        if T_MOM + 0.15 <= t < T_H2:
            im = _plain("MY LEMONS?!", 140, "#FF2E2E", "#000000", FONT, 0.1)
            paste_center(canvas, im, W / 2, H * 0.66, pop(t - (T_MOM + 0.15)) * (1 + 0.03 * math.sin(t * 60)))
        if T_MOM + 1.7 <= t < T_H3:
            im = _plain("JOHNNY!!!", 150, "#FF2E2E", "#000000", FONT, 0.1)
            paste_center(canvas, im, W / 2, H * 0.66, pop(t - (T_MOM + 1.7)) * (1 + 0.03 * math.sin(t * 60)))
        if T_H3 <= t < T_END:
            im = _plain("BOOM", 170, "#FFE135", "#000000", FONT, 0.1)
            paste_center(canvas, im, W / 2 + rng.uniform(-8, 8) * K, H * 0.5 + rng.uniform(-8, 8) * K, pop(t - T_H3) * 1.1)
        return
    for g in groups:
        if g["t0"] <= t < g["t1"]:
            im = render_caption(g["words"])
            paste_center(canvas, im, W / 2, H * 0.66, pop(t - g["t0"]))
            break


# ------------------------------------------------------------------ encode
nframes = int(TOTAL * FPS)
cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", wav,
       "-c:v", "libx264", "-preset", "veryfast" if DRAFT else "slow", "-crf", "26" if DRAFT else "17", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-movflags", "+faststart", "-shortest", OUT]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for fi in range(nframes):
    t = fi / FPS
    base, c = frame_at(t)
    canvas = base.convert("RGBA")
    overlays(canvas, t, c)
    proc.stdin.write(canvas.convert("RGB").tobytes())
    if fi % 150 == 0:
        print(f"frame {fi}/{nframes}", flush=True)
proc.stdin.close()
proc.wait()
print("WROTE", OUT, f"{TOTAL:.2f}s")
