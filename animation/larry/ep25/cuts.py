"""Episode 25 "Mission Complete" (part 1) cut list (seconds on the voiceover timeline), shared by shots.py and
assemble.sh. Cuts sit in the silences before each line (onsets from the voiceover energy), 0.1 s ahead; the last
shot holds ~1 s past the final word so the vote cards can be read. The voiceover came first, so every shot is keyed
to and rendered at its real length (VO_READY)."""
FPS = 24
CUTS = [("sh01", 0.00), ("sh02", 1.88), ("sh03", 4.02), ("sh04", 5.94), ("sh05", 9.40), ("sh06", 11.02),
        ("sh07", 14.52), ("sh08", 16.34), ("sh09", 17.62), ("sh10", 19.38), ("sh11", 21.24), ("sh12", 22.88),
        ("sh13", 24.94), ("sh14", 26.64), ("sh15", 27.72), ("sh16", 29.80), ("sh17", 31.68), ("sh18", 32.92),
        ("sh19", 34.12), ("sh20", 36.02), ("sh21", 38.10), ("sh22", 41.74), ("sh23", 43.50), ("sh24", 45.00),
        ("sh25", 47.48), ("sh26", 49.68), ("end", 54.20)]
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
