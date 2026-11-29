"""Episode 19 "Barking Mailbox" (stand-alone "What to do if..." short) cut list (seconds on the episode timeline:
a bark, then the voiceover from 1.0 s, a bark break after "car." - see audio.py), shared by shots.py and assemble.sh."""
FPS = 24
CUTS = [("sh01", 0.00), ("sh02", 3.30), ("sh03", 5.25), ("sh04", 6.90), ("sh05", 8.85), ("sh06", 9.80),
        ("sh07", 11.45), ("sh08", 12.30), ("sh09", 14.20), ("sh10", 15.10), ("sh11", 17.10), ("sh12", 19.00),
        ("sh13", 21.55), ("sh14", 22.85), ("end", 25.50)]
TOTAL = CUTS[-1][1]
SHOT_NAMES = [n for n, _ in CUTS[:-1]]


def frames_of(name):
    for i, (n, t) in enumerate(CUTS[:-1]):
        if n == name:
            return round(CUTS[i + 1][1] * FPS) - round(t * FPS)
    raise KeyError(name)


if __name__ == "__main__":
    print(len(SHOT_NAMES), "shots,", sum(frames_of(n) for n in SHOT_NAMES), "frames")
