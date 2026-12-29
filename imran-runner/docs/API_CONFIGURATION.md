# API configuration

**The app needs no API key.** There is nothing to register and no secret in the source code.

| Service | Used for | Key |
| --- | --- | --- |
| [OpenFreeMap](https://openfreemap.org) | Map tiles and lettering, from OpenStreetMap data | none |
| [Terrain tiles](https://registry.opendata.aws/terrain-tiles/) | Hill shading, only while the Terrain layer is on | none |
| Google Play services location | Fused location. Phones without it use Android's own GPS | none |
| Android Text-to-Speech, Health Connect | Voice coach, sharing workouts | none, both are on the phone |

OpenFreeMap allows use in apps, also commercially, and asks for the credit that the app shows on every map. It gives no guarantee of availability. Recording never depends on it.

## Using another map provider

The addresses are the constants `TILES`, `GLYPHS` and `TERRAIN` in `app/src/main/kotlin/com/imranrunner/app/map/MapStyle.kt`. Any server with tiles in the OpenMapTiles schema works. If yours needs a key, put it in `local.properties`, pass it on as a `buildConfigField` in `app/build.gradle.kts`, and never commit it.

## Signing key

`app/build.gradle.kts` reads the release key from `keystore.properties`, which git ignores, or from environment variables:

| keystore.properties | Environment variable |
| --- | --- |
| `storeFile` | `IMRAN_RUNNER_STORE_FILE` |
| `storePassword` | `IMRAN_RUNNER_STORE_PASSWORD` |
| `keyAlias` | `IMRAN_RUNNER_KEY_ALIAS` |
| `keyPassword` | `IMRAN_RUNNER_KEY_PASSWORD` |

Without either, the release build is signed with the debug key of the computer that built it. Keep the key safe: Android installs an update over the old app only if both have the same signature.

## Before publishing on Google Play

- The permission `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS` needs a declaration. Tracking workouts is an accepted use.
- Location, health and foreground-service use have to be declared in the Play Console.
- The Instagram button opens Instagram's normal "Stories" share entry. Its other link type needs a Facebook app ID.
