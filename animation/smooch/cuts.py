""""Smooch" cut list (seconds on the voiceover timeline), shared by shots.py, captions.py and assemble.sh. Each cut
sits ~0.08 s ahead of the first word of its phrase (measured on the voiceover's word timings, words.json); the last
shot holds ~1 s past "sunrise." for the final kiss. Every shot is keyed to and rendered at its real length."""
FPS = 24
CUTS = [("sh01", 0.00),   # If a couple starts making                - wide: the dark cinema, you, the couple behind
        ("sh02", 1.32),   # behind you at the movies,                - you in front, the couple making out behind
        ("sh03", 2.84),   # you could turn around                    - you start to turn your head... and don't
        ("sh04", 4.40),   # or move seats.                           - you eye the empty seats beside you
        ("sh05", 5.58),   # But you paid 15 bucks                    - the $15 ticket stub in the cup holder
        ("sh06", 7.18),   # for that seat,                           - you settle back into your seat
        ("sh07", 8.18),   # so you sit there and take it,            - you, arms crossed, the couple kissing behind
        ("sh08", 10.30),  # every single                             - your eye twitches
        ("sh09", 11.50),  # smooch.                                  - the kiss, close
        ("sh10", 12.90),  # When the credits roll,                   - the screen: credits rolling, house lights up
        ("sh11", 14.05),  # you follow them to the parking lot       - night car park: you duck behind a car
        ("sh12", 15.52),  # and tail their car all the way home.     - night road: their car, then yours
        ("sh13", 17.94),  # And once they're asleep,                 - their house: the bedroom light goes out
        ("sh14", 19.06),  # you sneak into their bedroom,            - the door creaks open, you tiptoe in
        ("sh15", 20.62),  # pull up a chair behind their bed,        - you set a chair behind the headboard, sit
        ("sh16", 22.06),  # open a bucket of popcorn,                - the lid comes off the popcorn
        ("sh17", 24.04),  # and start kissing the back of your hand, - you kiss the back of your hand
        ("sh18", 26.44),  # loud, wet,                               - close: loud, wet kisses
        ("sh19", 28.30),  # until sunrise.                           - wide: the window turns to sunrise, still kissing
        ("end", 734 / FPS)]
TOTAL = CUTS[-1][1]
CTA_SHOT, CTA_START, CTA_CUES = None, None, {}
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
    print(len(SHOT_NAMES), "shots,", sum(frames_of(n) for n in SHOT_NAMES), "frames", f"{TOTAL:.2f} s")
    print(" ".join(f"{n}:{frames_of(n)}" for n in SHOT_NAMES))
