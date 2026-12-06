"""Episode 28 "Dave" cut list (seconds on the voiceover timeline), shared by shots.py and assemble.sh. Cuts sit in
the silences before each line (measured on the voiceover's word timings), ~0.1 s ahead of the next word; the last
shot holds ~1 s past "spoon?" so the punchline lands. The voiceover came first, so every shot is keyed to and
rendered at its real length."""
FPS = 24
CUTS = [("sh01", 0.00), ("sh02", 2.88), ("sh03", 4.84), ("sh04", 7.08), ("sh05", 9.66), ("sh06", 11.32),
        ("sh07", 13.36), ("sh08", 14.48), ("sh09", 16.00), ("sh10", 18.58), ("sh11", 19.32), ("sh12", 21.48),
        ("sh13", 24.62), ("sh14", 26.76), ("sh15", 28.48), ("sh16", 31.68), ("sh17", 32.46), ("sh18", 33.72),
        ("sh19", 35.14), ("sh20", 35.82), ("sh21", 36.90), ("sh22", 37.70), ("sh23", 40.02), ("sh24", 42.14),
        ("sh25", 43.40), ("sh26", 45.10), ("sh27", 48.36), ("sh28", 49.86), ("sh29", 51.62), ("sh30", 53.10),
        ("end", 1328 / FPS)]
TOTAL = CUTS[-1][1]
CTA_SHOT, CTA_START, CTA_CUES = None, None, {}     # (no sponsor CTA in this version)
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
