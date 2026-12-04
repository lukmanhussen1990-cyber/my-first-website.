"""Episode 26 "Photobomb" cut list (seconds on the voiceover timeline), shared by shots.py and assemble.sh. Cuts sit
in the silences before each line (onsets from the transcript), 0.1 s ahead; the last shot holds ~0.7 s past the final
word so the post can be read. The voiceover came first, so every shot is keyed to and rendered at its real length."""
FPS = 24
CUTS = [("sh01", 0.00), ("sh02", 3.20), ("sh03", 4.58), ("sh04", 6.44), ("sh05", 9.06), ("sh06", 11.76),
        ("sh07", 12.90), ("sh08", 14.42), ("sh09", 15.36), ("sh10", 18.62), ("sh11", 21.14), ("sh12", 24.22),
        ("sh13", 26.26), ("sh14", 28.66), ("sh15", 30.56), ("sh16", 33.18), ("sh17", 36.14), ("sh18", 38.20),
        ("sh19", 40.72), ("sh20", 43.06), ("sh21", 46.14), ("sh22", 47.70), ("sh23", 49.34), ("sh24", 50.14),
        ("sh25", 52.64), ("sh26", 54.28), ("sh27", 57.06), ("end", 59.40)]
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
