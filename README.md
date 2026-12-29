# ⚔️ Legendary Weapons — Minecraft Bedrock Add-On

A weapons add-on (Behavior Pack + Resource Pack) built for **Minecraft Bedrock Beta 1.21.0.26**,
including **mobile** (Android / iOS). Adds **7 custom craftable weapons** — 5 themed weapons and
**2 magical weapons** with an enchanted glint.

`min_engine_version` is `1.21.0`, so it also loads on the 1.21.x release line.

## 🗡️ The weapons

| Weapon | Type | Damage | Durability | Crafting materials |
|--------|------|:------:|:----------:|--------------------|
| 🔥 Blaze Sword | Sword | 9 | 1400 | 2× Blaze Rod + Stick |
| ❄️ Frost Blade | Sword | 8 | 1600 | Blue Ice + Diamond + Stick |
| ⚡ Thunder Hammer | Axe | 11 | 1900 | 5× Iron Ingot + 2× Stick |
| 🐍 Venom Dagger | Sword | 6 | 900 | Emerald + Stick |
| 🌑 Shadow Scythe | Sword | 10 | 1500 | 3× Netherite Scrap + 2× Stick |
| ✨ **Arcane Blade** *(magical)* | Sword | 13 | 2400 | 2× Amethyst + 2× Gold Ingot + Nether Star |
| 🌟 **Celestial Staff** *(magical)* | Sword | 12 | 2200 | Amethyst + 2× Gold Ingot |

All weapons are **enchantable** and **repairable** on an anvil (Frost Blade: diamond, the
others: their main crafting material). The two magical weapons also have an enchanted glint.

### Powers

| Weapon | When you hit a mob | When you use it (long-press on mobile) |
|--------|--------------------|----------------------------------------|
| Blaze Sword | Burns for 5s | |
| Frost Blade | Slowness for 4s | |
| Thunder Hammer | Thunder and 4 extra damage | |
| Venom Dagger | Poison for 5s | |
| Shadow Scythe | Wither for 4s | |
| **Arcane Blade** | Weakness for 5s | Blasts monsters within 6 blocks (5s recharge) |
| **Celestial Staff** | | Lightning where you aim, 6-32 blocks away, and heals you (6s recharge) |

### Crafting patterns (crafting table)

```
Blaze Sword     Frost Blade     Thunder Hammer       Venom Dagger
[Blaze Rod]     [Blue Ice]      [Iron][Iron ][Iron]  [Emerald]
[Blaze Rod]     [Diamond ]      [Iron][Stick][Iron]  [Stick  ]
[Stick    ]     [Stick   ]      [    ][Stick][    ]

Shadow Scythe (Scrap = Netherite Scrap)   Arcane Blade                    Celestial Staff
[Scrap][Scrap][Scrap]                     [    ][Amethyst   ][    ]       [Amethyst]
[     ][Stick][     ]                     [Gold][Amethyst   ][Gold]       [Gold    ]
[     ][Stick][     ]                     [    ][Nether Star][    ]       [Gold    ]
```

## 📱 How to install (Mobile — easiest)

1. Download **`LegendaryWeapons.mcaddon`** from this repo to your phone.
2. Tap the file — Minecraft opens and imports **both** packs automatically.
3. Create/edit a world → **Behavior Packs** → activate *Legendary Weapons [Behavior]*
   (the Resource Pack is applied automatically as a dependency).
4. Play and craft the weapons!

## 💻 Manual install (Windows / anywhere)

Copy the folders into your Minecraft `com.mojang` directory:

- `WeaponsMod_BP/` → `development_behavior_packs/`
- `WeaponsMod_RP/` → `development_resource_packs/`

Then enable both packs in your world settings.

## 📂 Project structure

```
WeaponsMod_BP/            Behavior pack (items, recipes)
  manifest.json
  items/*.json            One custom item per weapon
  recipes/*.json          Crafting-table recipes
  scripts/main.js         Weapon powers
  texts/en_US.lang
WeaponsMod_RP/            Resource pack (textures, names)
  manifest.json
  textures/item_texture.json
  textures/items/*.png    16×16 weapon icons
  texts/en_US.lang
LegendaryWeapons.mcaddon  One-tap installer (both packs zipped)
```

## 🔧 Rebuilding the `.mcaddon`

After editing pack files, run `python3 build.py`.
