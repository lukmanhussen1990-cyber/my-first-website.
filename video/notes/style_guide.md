# Reference style guide (measured)

## Format
- 720x1280 (9:16), 30 fps, 27.17 s, 815 frames. H.264 + AAC 48 kHz stereo.
- 20 shots (+1 snap zoom inside shot 19). Average 1.36 s. Shortest 0.63 s, longest 3.23 s. Most 0.7-1.8 s.
- Cuts land on word starts. One phrase = one literal picture.
- Story build (4 parts):
  1. 0.00-4.90 Setup, normal world, color: the annoyance + what normal people do.
  2. 4.90-12.17 The flaw, BLACK-AND-WHITE (7.3 s, 27%): "you" suffer silently. Shots get shorter (2.2 -> 0.7 s).
  3. 12.17-15.40 Twisted logic, back to color: blame someone else (longest shot, 3.2 s).
  4. 15.40-27.17 Escalation, 8 shots, each crazier: follow -> car -> house -> wall -> strap -> crawl -> kick. Ends on callback line + reaction + final grin.

## Shot list
| # | time | dur | words | picture | camera |
|---|------|-----|-------|---------|--------|
| 1 | 0.00-1.20 | 1.20 | If a kid keeps kicking | hero CU, theater seat, audience behind | frontal, eye level, wide lens, push-in from soft focus |
| 2 | 1.20-2.47 | 1.27 | your seat at the movies, | kid (behind hero) kicks seat | high 3/4 from aisle, ~2.5 m |
| 3 | 2.47-4.90 | 2.43 | most people politely ask him to stop. | a man stands in aisle, gestures politely to family | wide from aisle, slow drift |
| 4 | 4.90-6.70 | 1.80 | But you have social anxiety, | B&W hero CU, worried eyes, kid behind | frontal 3/4, eye level |
| 5 | 6.70-7.70 | 1.00 | so you take it, | B&W hero in front row, family behind, jolts on kick | frontal from screen side, MS |
| 6 | 7.70-9.87 | 2.17 | without doing a single thing, | B&W repeat of shot 2 angle | high 3/4 |
| 7 | 9.87-10.53 | 0.66 | all | B&W ECU dead-center blank stare | frontal, wide lens close |
| 8 | 10.53-11.33 | 0.80 | movie | B&W kid's legs kicking seat back, popcorn | low angle by seat back |
| 9 | 11.33-12.17 | 0.84 | long. | B&W hero MCU, popcorn falling from above (time passes) | frontal |
| 10 | 12.17-15.40 | 3.23 | And convince yourself the real culprits are the parents. | color MS on family of 3, parents laugh/gesture, hero's shoulder OTS lower right | frontal, seated height |
| 11 | 15.40-16.57 | 1.17 | So when the movie ends, | wide theater, crowd leaves, hero stands, usher foreground | high wide from screen |
| 12 | 16.57-18.23 | 1.66 | you follow them to their car, | night, hero clinging to back of moving yellow wagon, body horizontal, red tail lights | low, wide |
| 13 | 18.23-19.70 | 1.47 | then their house. | hero lying under parked car, family walks into lit doorway | floor level, motion blur fg |
| 14 | 19.70-20.87 | 1.17 | And while they're asleep, | hero spread-eagle on outside wall next to lit bedroom window | frontal to wall |
| 15 | 20.87-22.67 | 1.80 | you strap them tightly to the bed, | hero kneels, pulls straps around bed + sleeping parents | low 3/4 |
| 16 | 22.67-23.53 | 0.86 | crawl under, | hero crawls under bed, warm light pool | floor level wide |
| 17 | 23.53-24.97 | 1.44 | and start kicking, | parents strapped, bed shakes (motion blur) | top-down |
| 18 | 24.97-25.60 | 0.63 | all | hero under bed kicking mattress upward | floor, looking up |
| 19 | 25.60-26.33 | 0.73 | night | kid in bright doorway, snap zoom (25.75) to MS, hands on head screaming | frontal |
| 20 | 26.33-27.17 | 0.84 | long. | wide bedroom, hero under bed grinning at camera | low wide |

## People (MakeHuman default-asset look)
- Realism: semi-real, "game cutscene" level. Smooth skin, no pores, glossy eyes, simple hair cards. Faces mostly blank/neutral. Big expressions only at the peak (kid scream, hero grin).
- Hero "you": man ~30-40, average-slim, pale peach skin, fully bald, light brows, wide blank eyes. Olive-green long-sleeve button shirt (open collar), dark-blue jeans, bare feet/grey socks. No logos.
- Kid: ~8-10, short brown hair, lime-green tee with small logo, navy jeans, orange-red sneakers.
- Dad: ~35, short dark side-part hair, sky-blue tee, khaki chinos.
- Mom: ~35, auburn shoulder-length bob with bangs, raspberry-red tee with large chest logo, light-blue jeans, magenta sneakers.
- Extras: 10-15 in theater, plain saturated tees (teal, orange, blue); usher in black tee + fanny pack.

## Sets, light, grade
- Theater: navy walls (shadow RGB ~5,20,45), crimson velvet seats, stepped rows, white LED strips on aisle steps, one rectangular wall-wash light top center.
- Night suburb: black sky, pale yellow/green house siding, warm light over front door, yellow station wagon with glowing red tail lights, far streetlamps.
- Bedroom: teal walls, white bedding, dark-brown wood bed, nightstand + white lamp, brown wood floor, warm light pool, very bright doorway.
- Light: low-key with practical light pools, strong back/rim light, soft shadows, bloom on lights, vignette.
- Numbers (luma 0-255): color theater mean 19-52, p5 0-5, p95 50-166. Doorway shot mean 187 (blown out). Saturation 80-85% theater, 45-70% elsewhere. Cool blue/teal shadows, warm orange/yellow practicals.
- B&W part 4.90-12.17: saturation 2-3%, lifted blacks (p5 up to 31), flatter contrast, brighter (mean 36-99).

## Camera
- Mostly wide lenses (~18-28 mm full-frame look). Face CUs frontal, centered, wide lens close (slight bulge), shallow depth of field.
- Heights: seated eye level ~1.1 m for faces; high 3/4 ~2.5 m for row shots; floor level 0.1-0.3 m for under-car/under-bed; straight top-down for the bed.
- Moves: slow push-ins and drifts, one snap zoom, motion blur on fast action, slight handheld float.

## Captions
- One word at a time, as spoken (capital only at sentence start), punctuation kept ("movies,", "long.").
- Bold grotesque sans (Arial/Helvetica Bold look). Free match: Arimo Bold (Google Fonts, Arial metrics).
- Size: word with ascender+descender = 48 px of 1280 = 3.75% of H (font size ~3.1% H). At 1080x1920: ~60 px font.
- Position: horizontally centered; text spans 76.2%-79.9% of H (center ~78% from top).
- White #FFFFFF fill, black outline ~3 px @720 (~4-5 px @1080), plus soft dark shadow.
- Each word shows from its start until the next word starts. No pop animation.

## Sound
- Male narrator, calm deadpan, mid-low pitch, American, second person ("you"). 76 words / 26.7 s = 2.85 words/s. Pauses 0.3-0.6 s at commas.
- SFX: seat-kick thuds on an exact 1.0 s grid (5.0-11.0) under the B&W part; theater room tone; car + street at night (16.5-19); bed shake/squeak + kid scream (24.5-26).
- No music. Integrated -14.2 LUFS, loudness range 3.1 LU.

## Transcript (word timings in reference_words.json)
If a kid keeps kicking your seat at the movies, most people politely ask him to stop. But you have social anxiety, so you take it, without doing a single thing, all movie long. And convince yourself the real culprits are the parents. So when the movie ends, you follow them to their car, then their house. And while they're asleep, you strap them tightly to the bed, crawl under, and start kicking, all night long.
