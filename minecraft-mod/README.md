# SCP-096 + Bodyguard (Minecraft Bedrock add-on)

One file for the phone: [`SCP096_Bodyguard.mcaddon`](SCP096_Bodyguard.mcaddon) (behaviour pack and resource pack together).
Made for and tested on Bedrock **1.21.100.23**. No experiments needed.

## Install

1. Download `SCP096_Bodyguard.mcaddon` and open it with Minecraft.
2. Create or edit a world, open **Behaviour Packs**, and activate **SCP-096 + Bodyguard**. The resource pack comes along with it.
3. In Creative, search the inventory for `SCP-096` or `Bodyguard` to find the two spawn eggs.

With cheats on you can also use `/summon scpguard:scp_096` and `/summon scpguard:bodyguard`.

## SCP-096

- Harmless until you look at its face. Then it cries, screams for six seconds, and hunts you until you are dead or 128 blocks away.
- Doors, walls, pillars and roofs do not stop it. `/gamerule mobGriefing false` stops it from breaking blocks.
- Looking at the back of its head, or wearing a carved pumpkin, is safe. Hitting it is not.
- In Creative and on Peaceful it screams, but cannot hunt you.

## Bodyguard

- Give him an **emerald** to hire him. He follows you and shoots hostile mobs near you, and anything that hurts you or him.
- Tap him to switch between **Stay here** and **Follow me**. He still shoots while staying.
- Food heals him (bread, apples, cooked meat and fish, baked potatoes, golden carrots and golden apples).
- His bullets never hurt you, other bodyguards, animals or villagers that stand in the way.

## Building

`BP/` and `RP/` are the packs. `python tools/package.py` makes the `.mcaddon`. The other scripts in `tools/` generate the models,
textures, animations and sounds (Python with numpy, scipy and Pillow, plus ffmpeg for the sounds).

## Credits

SCP-096 is by **Dr Dan**, from the [SCP Foundation wiki](https://scp-wiki.wikidot.com/scp-096), licensed under
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). This add-on is released under the same licence.
Not an official Minecraft product, and not connected to Mojang or Microsoft.
