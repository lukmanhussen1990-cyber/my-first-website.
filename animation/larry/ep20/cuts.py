"""Episode 20 "Dear Santa" (Dale's point of view, Christmas) cut list (seconds on the voiceover timeline), shared by
shots.py and assemble.sh."""
FPS = 24
CUTS = [("sh01", 0.00), ("sh02", 1.20), ("sh03", 2.65), ("sh04", 3.85), ("sh05", 5.75), ("sh06", 7.40),
        ("sh07", 9.05), ("sh08", 10.50), ("sh09", 12.25), ("sh10", 14.15), ("sh11", 16.65), ("sh12", 19.60),
        ("sh13", 21.95), ("sh14", 23.80), ("sh15", 25.50), ("sh16", 26.70), ("sh17", 29.85), ("sh18", 31.90),
        ("sh19", 33.85), ("sh20", 35.40), ("sh21", 37.75), ("sh22", 40.65), ("sh23", 42.30), ("sh24", 43.30),
        ("sh25", 45.55), ("sh26", 46.90), ("end", 48.90)]
TOTAL = CUTS[-1][1]
SHOT_NAMES = [n for n, _ in CUTS[:-1]]


def frames_of(name):
    for i, (n, t) in enumerate(CUTS[:-1]):
        if n == name:
            return round(CUTS[i + 1][1] * FPS) - round(t * FPS)
    raise KeyError(name)


if __name__ == "__main__":
    print(len(SHOT_NAMES), "shots,", sum(frames_of(n) for n in SHOT_NAMES), "frames")
