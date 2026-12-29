# Arsenal: Weapons & Magic

A Minecraft Bedrock add-on with 7 realistic weapons and 2 magical ones. Made for beta 1.21.100.23 on Android and
written to work from 1.21.0 up. No experimental toggles are needed.

## Install on a phone

1. Download `dist/Arsenal_Weapons.mcaddon` and open it with Minecraft. It imports both packs.
2. Edit or create a world, open **Behavior Packs**, and activate **Arsenal: Weapons & Magic BP**.
3. Check that **Arsenal: Weapons & Magic RP** is active under **Resource Packs**.
4. In game, find the weapons in the creative inventory, craft them, or run `/function arsenal/give_all` with cheats on.

## Weapons

Attack is a normal hit. The ability runs from the button on screen, or by tapping and holding (right click on a mouse).
"Damage" includes the base 1 point. 2 points are 1 heart.

| Weapon | Damage | On hit | Ability (button) | Cooldown |
| --- | --- | --- | --- | --- |
| Steel Longsword | 8 | | **Guard**: strong damage resistance for 3 s, pushes mobs back | 8 s |
| Katana | 7 | | **Dash Strike**: dash forward and cut everything in the way (9) | 4 s |
| Battle Axe | 10 | Bleeding | **Whirlwind**: hits everything around you (10) | 6 s |
| War Hammer | 9 | Big knockback, slowness | **Ground Slam**: shock wave throws mobs in the air (6 to 12) | 8 s |
| Spear | 7 | | **Long Thrust**: 7 block reach, goes through several mobs (10) | 3 s |
| Poison Dagger | 5 | Poison | **Shadowstep**: invisible, faster and stronger for 4 s | 12 s |
| Flintlock Pistol | 3 | | **Shoot**: 40 block range (16), uses 1 Musket Ball | 2.5 s |
| Inferno Staff (magic) | 5 | Fire | **Fireball**: explodes and burns mobs (8 to 14), never breaks blocks | 1.5 s |
| Stormcaller Blade (magic) | 10 | 30% chance to arc to another mob | **Call Lightning**: strike (20) that jumps to 3 more mobs (9) | 5 s |

Abilities never hurt players or tamed pets. Area abilities also spare villagers, traders and golems.

## Recipes (crafting table)

`.` is an empty slot.

| Item | Pattern | Key |
| --- | --- | --- |
| Steel Longsword | `.I.` / `.I.` / `LSL` | I iron ingot, L leather, S stick |
| Katana | `..I` / `.I.` / `SR.` | I iron ingot, S stick, R red dye |
| Battle Axe | `ISI` / `ISI` / `.S.` | I iron ingot, S stick |
| War Hammer | `IBI` / `.S.` / `.L.` | I iron ingot, B iron block, S stick, L leather |
| Spear | `..I` / `.S.` / `S..` | I iron ingot, S stick |
| Poison Dagger | `I.` / `SE` | I iron ingot, S stick, E spider eye |
| Flintlock Pistol | `IIF` / `.SG` | I iron ingot, F flint, S stick, G gunpowder |
| 8 Musket Balls | `.N.` / `NGN` / `.N.` | N iron nugget, G gunpowder |
| Inferno Staff | `GFG` / `.B.` / `.B.` | G gold ingot, F fire charge, B blaze rod |
| Stormcaller Blade | `ADA` / `ADA` / `.L.` | A amethyst shard, D diamond, L lightning rod |

## Change it

Edit the packs, then run `python3 tools/build.py`. It checks both packs and rebuilds the `.mcaddon`. Raise the `version`
numbers in both manifests first, or Minecraft keeps the old copy. `tools/make_textures.py` redraws the art (needs Pillow).
