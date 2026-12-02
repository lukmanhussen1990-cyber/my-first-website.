"""Episode 24 "Wipe It" cut list (seconds on the voiceover timeline), shared by shots.py and assemble.sh.
Cuts sit in the silences before each line (onsets from the voiceover energy), 0.1 s ahead; the last shot holds
1.25 s past the final word for the reveal. The voiceover came first this time, so DESIGN is simply the real
length of each shot (VO_READY from the start: nothing is padded)."""
FPS = 24
CUTS = [("sh01", 0.00), ("sh02", 2.34), ("sh03", 4.84), ("sh04", 5.77), ("sh05", 8.18), ("sh06", 9.88), ("sh07", 12.23),
        ("sh08", 14.55), ("sh09", 16.12), ("sh10", 18.90), ("sh11", 19.95), ("sh12", 20.95), ("sh13", 22.03),
        ("sh14", 25.18), ("sh15", 26.42), ("sh16", 27.79), ("sh17", 30.20), ("sh18", 31.68), ("sh19", 33.58),
        ("sh20", 34.38), ("sh21", 35.83), ("sh22", 37.73), ("sh23", 38.60), ("sh24", 40.22), ("sh25", 42.64),
        ("sh26", 45.21), ("sh27", 46.68), ("sh28", 47.56), ("sh29", 48.80), ("end", 50.90)]
TOTAL = CUTS[-1][1]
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
