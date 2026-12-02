"""Edit Little Johnny Ep.2 (Scarcity): audio mix + timeline + captions -> MP4.
usage: python edit.py [out.mp4] [--draft]   (--draft = 540x960, fast)"""
import json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(ROOT, "audio_ep2")
A1 = os.path.join(ROOT, "audio")
OUT = next((a for a in sys.argv[1:] if a.endswith(".mp4")), os.path.join(ROOT, "episodes", "ep2", "little_johnny_ep2.mp4"))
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


TEMPO = 1.0    # natural narrator speed (no speed-up)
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


# --- gap compression plan (index of word BEFORE the gap -> kept gap seconds)
special = {wi("johnny", 1): 0.8, wi("dog", 1): 0.6, wi("bob", 1): 0.9, wi("thing"): 0.6, wi("cup"): 0.9,
           wi("one", 2): 0.5, wi("bob", 3): 0.5, wi("out", 1): 0.85, wi("online"): 0.5, wi("out", 2): 0.7, wi("day"): 0.5,
           wi("block"): 0.6, wi("scarcity"): 0.7, wi("unlimited"): 0.55, wi("one", 4): 0.5, wi("one", 5): 0.75, wi("up"): 0.9,
           wi("stanley", 2): 0.5, wi("card"): 0.85, wi("stanley", 3): 0.6}
cuts = []
for i in range(len(words) - 1):
    g = words[i + 1]["s"] - words[i]["e"]
    if g > 0.5:
        keep = special.get(i, 0.42)
        if g > keep:
            pad = keep / 2
            cuts.append((words[i]["e"] + pad, words[i + 1]["s"] - pad))


def nt(t):
    """original narration time -> edited time"""
    d = 0.0
    for a, b in cuts:
        if t >= b:
            d += b - a
        elif t > a:
            d += t - a
    return t - d


narr = load(os.path.join(A, "narration.mp3"), af=f"atempo={TEMPO}")
END_ORIG = words[-1]["e"] + 0.3
segs, prev, xf = [], 0.0, int(0.012 * SR)
for a, b in cuts + [(END_ORIG, None)]:
    seg = narr[int(prev * SR):int(a * SR)].copy()
    segs.append(seg)
    prev = b if b is not None else None
voice = segs[0]
for seg in segs[1:]:
    ramp = np.linspace(0, 1, xf)[:, None]
    voice[-xf:] = voice[-xf:] * (1 - ramp) + seg[:xf] * ramp
    voice = np.concatenate([voice, seg[xf:]])
voice[-int(0.006 * SR):] *= np.linspace(1, 0, int(0.006 * SR))[:, None]   # hard cut "Ba-"


def S(token, occ=1):   # edited start time of a word
    return nt(words[wi(token, occ)]["s"])


def E(token, occ=1):
    return nt(words[wi(token, occ)]["e"])


T_NARR = len(voice) / SR
T_CUT = T_NARR + 0.6          # comedic beat of Bob lapping toilet water
T_H2 = T_CUT + 2.3            # "FIVE HUNDRED DOLLARS?!" over the doorway, then "JOHNNY!" close-up
T_H3 = T_H2 + 1.0
T_END = T_H3 + 1.5
TOTAL = T_END + 2.6
print(f"narration {len(narr)/SR:.2f}s -> {T_CUT:.2f}s, total video {TOTAL:.2f}s")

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
sfx.update({n[:-4]: load(os.path.join(A, "sfx", n)) for n in os.listdir(os.path.join(A, "sfx"))})
music = load(os.path.join(A1, "music.mp3"))     # series theme
mom = load(os.path.join(A, "mom_500.mp3"))
T_SCRATCH = E("stanley", 3) + 0.05             # music dies on a record scratch before the punchline

mus = music[:int(T_SCRATCH * SR)].copy()
env = np.abs(voice[:, 0])
k = int(0.25 * SR)
env = np.convolve(env, np.ones(k) / k, mode="same")
duck = 1 - 0.45 * np.clip(env / (env.max() * 0.25), 0, 1)
n = min(len(mus), len(duck))
mus[:n] *= duck[:n, None]
mus[:int(0.8 * SR)] *= np.linspace(0, 1, int(0.8 * SR))[:, None]
put(mus, 0.0, 0.2, bus=mbus)
put(voice, 0.0, 1.0, bus=vbus)

# sound effects: few, and placed in the gaps AFTER lines, not on top of the words
put(sfx["record_scratch"], E("johnny", 1) + 0.02, 0.7)
put(sfx["record_scratch"], E("bob", 1) + 0.02, 0.7)
put(sfx["dog_bark"], E("bob", 1) + 0.3, 0.8)
put(sfx["angelic_choir"], S("the", 1) - 0.3, 0.45)
put(sfx["vine_boom"], E("cup") + 0.03, 0.8)
put(sfx["dog_crowd"], S("every", 1), 0.3, fade_out_at=S("so", 1), fade=0.3)
put(sfx["whoosh"], S("so", 1) - 0.12, 0.3)
put(sfx["vine_boom"], E("out", 1) + 0.03, 0.85)
put(sfx["phone_ding"], S("online") - 0.08, 0.6)
put(sfx["whoosh"], S("in", 2) - 0.12, 0.3)
put(sfx["vine_boom"], E("scarcity") + 0.02, 0.45)
put(sfx["sad_violin"], S("so", 5) - 0.1, 0.35, fade_out_at=E("one", 5) + 0.4, fade=0.3)
put(sfx["psst"], E("one", 5) + 0.15, 0.6)
put(sfx["cash_register"], E("up") + 0.03, 0.8)
put(sfx["whoosh"], S("little", 3) - 0.1, 0.3)
put(sfx["vine_boom"], E("card") + 0.03, 0.7)
put(sfx["angelic_choir"], S("bob", 4) - 0.2, 0.35, fade_out_at=S("and", 3) - 0.05, fade=0.1)
put(sfx["record_scratch"], T_SCRATCH, 0.85)
put(sfx["dog_lapping"], E("toilet"), 0.85)
put(sfx["door_burst"], T_CUT, 0.9)
put(sfx["dun_dun_dun"], T_CUT + 0.05, 0.4)
put(mom, T_CUT + 0.1, 1.15, bus=vbus)
put(sfx["whoosh"], T_H3 - 0.12, 0.5)
put(sfx["explosion"], T_H3, 0.9)
put(sfx["dog_bark"], T_H3 + 0.6, 0.5)

# voice-priority mix: SFX and music duck automatically whenever someone is talking
venv = np.abs(vbus).max(axis=1)
w_ = int(0.12 * SR)
venv = np.convolve(venv, np.ones(w_) / w_, mode="same")
ref = np.percentile(venv[venv > 1e-4], 60) if np.any(venv > 1e-4) else 1.0
act = np.clip(venv / (ref * 0.5), 0, 1)
r_ = int(0.3 * SR)
act = np.clip(np.convolve(act, np.ones(r_) / r_, mode="same") * 1.3, 0, 1)
SFX_LEVEL = 0.65
bg = mix * (SFX_LEVEL * (1 - 0.7 * act))[:, None] + mbus * (1 - 0.6 * act)[:, None]
_m = act > 0.6
_rms = lambda x: float(np.sqrt(np.mean(x ** 2)) + 1e-9)
print(f"voice vs background while talking: {20 * np.log10(_rms(vbus[_m]) / _rms(bg[_m])):.1f} dB "
      f"(loudest SFX moment under voice: {20 * np.log10(np.abs(vbus[_m]).max() / max(np.abs(bg[_m]).max(), 1e-9)):.1f} dB peak ratio)")
mix = bg + vbus

mix = mix[:int(TOTAL * SR)]
peak = np.abs(mix).max()
mix *= 0.89 / max(peak, 1e-6)
wav = os.path.join(ROOT, "mix_ep2.f32")
mix.astype(np.float32).tofile(wav)

# ------------------------------------------------------------------ captions
FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
HL = {"JOHNNY", "BOB", "STENLEY", "CUP", "SOLD", "OUT", "ONLINE?", "RESTOCK", "SCARCITY", "LIMITED", "UNLIMITED", "STEEL",
      "FACTORIES", "HOURS", "EARTH", "PRICE", "UP", "CREDIT", "CARD", "TOILET", "EVERYTHING", "EVERY", "DOGS", "NOT", "MOM'S"}
EMO = {"BOB.": "🐶", "CUP.": "✨", "OUT.": "❌", "BLOCK.": "😴", "SCARCITY.": "🧠", "UNLIMITED.": "♾️", "EARTH": "🌍",
       "UP.": "📈", "CARD.": "💳", "TOILET.": "🚽", "STENLEY,": "🥤"}


def caption_groups():
    toks2 = []
    i = 0
    while i < len(words):
        w = words[i]["w"].upper().replace("STANLEY", "STENLEY")
        if w == "10" and i + 1 < len(words) and words[i + 1]["w"].lower().startswith("dollars"):
            tail = words[i + 1]["w"][len("dollars"):]
            toks2.append(("$10" + tail, words[i]["s"], words[i + 1]["e"]))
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
clip(S("and", 1), S("bob", 2), "ep2_bob_walk", "once", offset=16 / 12 - (S("bob", 1) - S("and", 1)), punch=[S("bob", 1)],
     shake=[(S("bob", 1), 12, 0.3)])
clips[-1]["zoom_after"] = (S("bob", 1), 1.1, 1.22)
clip(S("bob", 2), S("the", 1), "ep2_bob_bored", zoom=(1.0, 1.25), center=(0.62, 0.3), punch=[S("except")])
clip(S("the", 1), S("every", 1), "ep2_holy", "loop", zoom=(1.0, 1.1), center=(0.5, 0.45), punch=[S("stanley", 1)],
     shake=[(S("stanley", 1), 18, 0.35)], flash=[S("stanley", 1)])
clip(S("every", 1), S("town"), "ep2_park_wide", zoom=(1.0, 1.08))
clip(S("town"), S("has", 2), "ep2_park_chi", zoom=(1.05, 1.12), punch=[S("town")])
clip(S("has", 2), E("one", 2) - 0.05, "ep2_park_pug", zoom=(1.05, 1.12), punch=[S("has", 2)])
clip(E("one", 2) - 0.05, S("so", 1), "ep2_park_fluffy", zoom=(1.05, 1.15), punch=[E("one", 2) - 0.05])
clip(S("so", 1), S("sold", 1), "b1_side", "once", zoom=(1.0, 1.06))
clip(S("sold", 1), S("online"), "ep2_store", zoom=(1.08, 1.18), center=(0.5, 0.42), punch=[S("sold", 1)],
     shake=[(S("sold", 1), 22, 0.4)], flash=[S("sold", 1)])
clip(S("online"), S("restock"), "__phone__", punch=[S("online"), S("sold", 2)], shake=[(S("sold", 2), 16, 0.3)])
clip(S("restock"), S("in", 2), "ep2_queue", "once", zoom=(1.0, 1.04))
clip(S("in", 2), S("there's"), "f2_board2" if False else "ep2_class", zoom=(1.0, 1.08), center=(0.5, 0.38), punch=[S("scarcity")])
clip(S("there's"), S("so", 5), "ep2_factory", "loop", zoom=(1.0, 1.12), center=(0.5, 0.45), punch=[S("earth")],
     shake=[(S("earth"), 10, 0.3)])
clip(S("so", 5), S("and", 2), "ep2_sad", zoom=(1.0, 1.15), center=(0.5, 0.42), fx="sad")
clip(S("and", 2), S("little", 3), "ep2_alley", zoom=(1.0, 1.15), center=(0.5, 0.4), punch=[S("up")],
     shake=[(S("up"), 22, 0.35)], flash=[S("up")])
clip(S("little", 3), S("bob", 4), "ep2_card", zoom=(1.0, 1.12), center=(0.55, 0.45), punch=[S("card")],
     shake=[(S("card"), 12, 0.3)])
clip(S("bob", 4), S("and", 3), "ep2_present", zoom=(1.0, 1.08), center=(0.5, 0.45))
clip(S("and", 3), T_CUT, "ep2_toilet", "loop", zoom=(1.0, 1.12), center=(0.55, 0.45), punch=[S("toilet")])
clip(T_CUT, T_H2, "ep2_mom_door", zoom=(1.0, 1.18), center=(0.5, 0.45), punch=[T_CUT, T_CUT + 1.3],
     shake=[(T_CUT, 30, 0.4), (T_CUT + 1.3, 18, 0.4)], flash=[T_CUT])
clip(T_H2, T_H3, "ep2_mom_close", zoom=(1.05, 1.2), center=(0.5, 0.4), fx="red", punch=[T_H2 + 0.15],
     shake=[(T_H2 + 0.15, 26, 0.6)])
clip(T_H3, T_END, "ep2_boom", "once", shake=[(T_H3, 45, 0.9)], flash=[T_H3], punch=[T_H3])
clip(T_END, TOTAL + 1, None)

_img_cache = {}


def src_img(shot, idx):
    key = (shot, idx)
    if key not in _img_cache:
        p = os.path.join(R, shot, f"{idx:04d}.png")
        if not os.path.exists(p):
            for d in ("previews_ep2b", "previews_ep2", "previews2", "previews"):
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


def overlays(canvas, t, c):
    global BANNER
    if c["shot"] is None:
        lt = t - c["t0"]
        paste_center(canvas, _plain("LESSON:", 70, "#FFE135", "#000000", FONT, 0.08), W / 2, H * 0.30, pop(lt))
        paste_center(canvas, _plain("LIMITED RESOURCES", 84, "#FFFFFF", "#000000", FONT, 0.08), W / 2, H * 0.37, pop(lt - 0.15))
        paste_center(canvas, _plain("+ UNLIMITED WANTS", 84, "#FFFFFF", "#000000", FONT, 0.08), W / 2, H * 0.425, pop(lt - 0.3))
        paste_center(canvas, _plain("= SCARCITY", 104, "#FFE135", "#000000", FONT, 0.08), W / 2, H * 0.49, pop(lt - 0.45))
        paste_center(canvas, _plain("EP. 3: SUPPLY & DEMAND", 70, "#5CE1FF", "#000000", FONT, 0.08), W / 2, H * 0.61, pop(lt - 1.1))
        paste_center(canvas, _plain("FOLLOW SO YOU DON'T MISS IT", 44, "#FFFFFF", "#000000", FONT, 0.1), W / 2, H * 0.66,
                     pop(lt - 1.3))
        return
    if BANNER is None:
        BANNER = _plain("LITTLE JOHNNY ECONOMICS  •  EP. 2", 34, "#FFFFFF", "#000000", FONT, 0.14)
    paste_center(canvas, BANNER, W / 2, H * 0.085, 1.0, 0.92)
    if T_NARR <= t:
        if T_CUT + 0.15 <= t < T_H2:
            im = _plain("$500?!", 170, "#FF2E2E", "#000000", FONT, 0.1)
            paste_center(canvas, im, W / 2, H * 0.66, pop(t - (T_CUT + 0.15)) * (1 + 0.03 * math.sin(t * 60)))
        if T_H2 + 0.1 <= t < T_H3:
            im = _plain("JOHNNY!!!", 150, "#FF2E2E", "#000000", FONT, 0.1)
            paste_center(canvas, im, W / 2, H * 0.66, pop(t - (T_H2 + 0.1)) * (1 + 0.03 * math.sin(t * 60)))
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
