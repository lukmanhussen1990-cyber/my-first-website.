"""Episode 21 "Til Death Do Us Larry" (feat. Semi Genius) cut list (seconds on the voiceover timeline), shared by
shots.py and assemble.sh."""
FPS = 24
CUTS = [("sh01", 0.00), ("sh02", 3.40), ("sh03", 5.90), ("sh04", 8.45), ("sh05", 11.65), ("sh06", 14.05),
        ("sh07", 15.30), ("sh08", 18.85), ("sh09", 19.95), ("sh10", 21.95), ("sh11", 24.35), ("sh12", 27.35),
        ("sh13", 31.40), ("sh14", 33.80), ("sh15", 36.40), ("sh16", 38.25), ("sh17", 39.25), ("sh18", 41.85),
        ("sh19", 45.75), ("sh20", 49.75), ("sh21", 50.75), ("sh22", 52.95), ("sh23", 55.00), ("sh24", 57.00),
        ("sh25", 60.30), ("sh26", 63.30), ("sh27", 64.95), ("sh28", 66.25), ("sh29", 69.40), ("sh30", 72.15),
        ("sh31", 73.60), ("sh32", 75.55), ("sh33", 77.45), ("sh34", 79.55), ("sh35", 82.35), ("sh36", 84.05),
        ("sh37", 85.85), ("sh38", 88.65), ("sh39", 91.10), ("sh40", 95.00), ("sh41", 99.35), ("sh42", 101.80),
        ("sh43", 103.45), ("sh44", 105.95), ("end", 108.60)]
TOTAL = CUTS[-1][1]
SHOT_NAMES = [n for n, _ in CUTS[:-1]]


def frames_of(name):
    for i, (n, t) in enumerate(CUTS[:-1]):
        if n == name:
            return round(CUTS[i + 1][1] * FPS) - round(t * FPS)
    raise KeyError(name)


if __name__ == "__main__":
    print(len(SHOT_NAMES), "shots,", sum(frames_of(n) for n in SHOT_NAMES), "frames")
