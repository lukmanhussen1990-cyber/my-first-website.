"""Episode 27 "Twins" cut list (seconds on the voiceover timeline), shared by shots.py and assemble.sh. Cuts sit
in the silences before each line (measured on the voiceover's energy), ~0.1 s ahead of the next word; the last shot
holds ~0.9 s past "Twins." so the ultrasound can be read. The voiceover came first, so every shot is keyed to and
rendered at its real length."""
FPS = 24
CUTS = [("sh01", 0.00), ("sh02", 2.90), ("sh03", 4.70), ("sh04", 6.30), ("sh05", 7.58), ("sh06", 9.00),
        ("sh07", 10.80), ("sh08", 12.94), ("sh09", 14.02), ("sh10", 15.12), ("sh11", 17.26), ("sh12", 19.70),
        ("sh13", 22.62), ("sh14", 24.14), ("sh15", 26.84), ("sh16", 28.78), ("sh17", 32.06), ("sh18", 34.40),
        ("sh19", 35.80), ("sh20", 37.30), ("sh21", 39.20), ("sh22", 42.00), ("sh23", 43.04), ("sh24", 44.42),
        ("sh25", 46.12), ("sh26", 47.66), ("sh27", 49.30), ("end", 1408 / FPS)]
TOTAL = CUTS[-1][1]
# sh27: the sponsor CTA (promo version, after Flashloop's example): the CTA take (a Flashloop voice, in/cta.mp3, its
# pauses tightened by audio.py) starts CTA_START into the video; CTA_CUES: where screen_fx.py's phone and app
# react, measured on the edited take's energy (+ CTA_START): the phone rises before "So you open", the prompt types
# itself once it has landed, "with" presses Generate, the code card pops on "code", the options land on "A:" and
# "B:", COMMENT A OR B on "Comment".
CTA_SHOT, CTA_START = "sh27", 49.30
CTA_CUES = {"phone": 50.50, "type": 50.96, "with": 52.66, "code": 52.85, "a": 54.18, "b": 55.39, "comment": 56.93}
VO_READY = True
SHOT_NAMES = [n for n, _ in CUTS[:-1]]


def frames_of(name):
    for i, (n, t) in enumerate(CUTS[:-1]):
        if n == name:
            return round(CUTS[i + 1][1] * FPS) - round(t * FPS)
    raise KeyError(name)


DESIGN = {n: frames_of(n) for n in SHOT_NAMES}


def render_len(name):
    return frames_of(name)


def t_of(name, t):
    """Frame (1-based, within the shot) at which absolute voiceover time t falls."""
    for n, t0 in CUTS[:-1]:
        if n == name:
            return max(1, min(frames_of(name), int(round((t - t0) * FPS)) + 1))
    raise KeyError(name)


if __name__ == "__main__":
    print(len(SHOT_NAMES), "shots,", sum(frames_of(n) for n in SHOT_NAMES), "frames")
    print(" ".join(f"{n}:{frames_of(n)}" for n in SHOT_NAMES))
