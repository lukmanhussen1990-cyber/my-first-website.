"""Episode 22 "Get Off My Bike" cut list (seconds on the voiceover timeline), shared by shots.py and assemble.sh.
Cuts sit in the silences before each line (word onsets checked against the voiceover energy)."""
FPS = 24
CUTS = [("sh01", 0.00), ("sh02", 3.00), ("sh03", 4.85), ("sh04", 6.00), ("sh05", 7.08), ("sh06", 8.40),
        ("sh07", 9.68), ("sh08", 11.20), ("sh09", 12.65), ("sh10", 14.12), ("sh11", 16.00), ("sh12", 17.64),
        ("sh13", 19.37), ("sh14", 20.39), ("sh15", 22.02), ("sh16", 23.20), ("sh17", 25.28), ("sh18", 26.55),
        ("sh19", 27.30), ("sh20", 29.05), ("sh21", 31.96), ("sh22", 34.00), ("sh23", 37.55), ("sh24", 40.95),
        ("sh25", 42.36), ("sh26", 43.60), ("sh27", 44.90), ("sh28", 46.25), ("sh29", 47.37), ("sh30", 49.60),
        ("sh31", 51.43), ("end", 53.30)]
TOTAL = CUTS[-1][1]
SHOT_NAMES = [n for n, _ in CUTS[:-1]]


def frames_of(name):
    for i, (n, t) in enumerate(CUTS[:-1]):
        if n == name:
            return round(CUTS[i + 1][1] * FPS) - round(t * FPS)
    raise KeyError(name)


if __name__ == "__main__":
    print(len(SHOT_NAMES), "shots,", sum(frames_of(n) for n in SHOT_NAMES), "frames")
