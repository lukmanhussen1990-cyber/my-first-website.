"""Episode 23 "Spooned" cut list (seconds on the voiceover timeline), shared by shots.py and assemble.sh.
Cuts sit in the silences before each line (word onsets checked against the voiceover energy), 0.1 s ahead.
DESIGN holds the provisional shot lengths the animation is keyed to, frozen, so the shots can be rendered before the
voiceover exists: each one is rendered 30% long (render_len), and once the real cut list is in (VO_READY) a shot is
simply trimmed, or its missing tail rendered with the same keys - nothing already rendered goes stale."""
FPS = 24
CUTS = [("sh01", 0.00), ("sh02", 2.10), ("sh03", 5.67), ("sh04", 6.97), ("sh05", 8.43), ("sh06", 10.07),
        ("sh07", 11.83), ("sh08", 13.46), ("sh09", 15.71), ("sh10", 17.48), ("sh11", 19.02), ("sh12", 20.15),
        ("sh13", 23.23), ("sh14", 24.70), ("sh15", 26.60), ("sh16", 28.47), ("sh17", 30.86), ("sh18", 33.23),
        ("sh19", 34.46), ("sh20", 36.31), ("sh21", 38.21), ("end", 40.80)]
TOTAL = CUTS[-1][1]
VO_READY = True
DESIGN = {"sh01": 48, "sh02": 77, "sh03": 38, "sh04": 43, "sh05": 58, "sh06": 48, "sh07": 58, "sh08": 52, "sh09": 48,
          "sh10": 48, "sh11": 34, "sh12": 62, "sh13": 48, "sh14": 53, "sh15": 43, "sh16": 58, "sh17": 62, "sh18": 29,
          "sh19": 48, "sh20": 63, "sh21": 57}
SHOT_NAMES = [n for n, _ in CUTS[:-1]]


def frames_of(name):
    for i, (n, t) in enumerate(CUTS[:-1]):
        if n == name:
            return round(CUTS[i + 1][1] * FPS) - round(t * FPS)
    raise KeyError(name)


def render_len(name):
    n = frames_of(name)
    return n if VO_READY else max(n, int(DESIGN[name] * 1.3 + 0.5))


if __name__ == "__main__":
    print(len(SHOT_NAMES), "shots,", sum(frames_of(n) for n in SHOT_NAMES), "frames")
