# Pantheon: Lategame Armada

![Pantheon fleet](modio/banner_1920x1080.png)

[Releases](https://github.com/mixxan05/anno1800-pantheon-lategame-armada/releases) · [Deutsch](#deutsch) · [English](#english) · [GUIDs](docs/guids.md) · [Upload](modio/upload_checklist.md)

## Deutsch

Ab dem ersten Investor baut die Dampfschiffwerft Hephaistos, Poseidon und Artemis. Mit **Reich der Lüfte** kommen Hermes und Zeus am starren Luftschiffhangar hinzu. Die hellen und dunklen Stahlplatten, gestaffelten Türme und verstärkten Gondeln kennzeichnen die fünf Modelle.

1. Das Hauptpaket in einen eigenen Ordner unter `Dokumente/Anno 1800/mods` entpacken. Direkt darin liegen `modinfo.json` und `data`.
2. Für 800 t Fracht das 100-t-Add-on in einen zweiten Ordner entpacken und beide Mods aktivieren. Vor dem Abschalten die Ladung je Platz auf höchstens 50 t reduzieren.
3. Eine Spielstandkopie mit Investoren laden. In der Werft oder im Hangar die Ausrüstung beim Bau wählen. Artemis wechselt mit aktivem Luftschiff-DLC von Schnellfeuer auf Flak. Mit **Die Passage** stehen zusätzliche Bauvarianten mit Arktisgas bereit.

Jede Bauvariante hat ein primäres Angriffsprofil. Die zusätzlichen Seitentürme sind statische Modelldetails. Die Blender-Vorschauen zeigen eigene Darstellungen der beweglichen Haupttürme, die das Spiel aus seinen Daten lädt. Abwurfwaren bestimmen den separaten Abwurfschaden.

**Prüfstand** – XML-Patches auf lokalen Testdaten, RDM-Rückimport und ZIP-Prüfung. Der öffentliche GUID-Eintrag für mixxan05 ist offen. Darstellung, Zielverhalten, Menüs und Ladegrenzen brauchen einen Test in Anno 1800.

## English

The first Investor unlocks Hephaestus, Poseidon and Artemis at the Steam Shipyard. **Empire of the Skies** adds Hermes and Zeus at the rigid airship hangar.

1. Extract the main package into its own folder in `Documents/Anno 1800/mods`. The folder should contain `modinfo.json` and `data` directly.
2. For 800 t capacity, extract the 100 t add-on into a second folder and enable both mods. Reduce loads to 50 t per slot before disabling it.
3. Load a copy of a save with Investors. Select a loadout at construction. Artemis switches to air defence with the airship DLC active. **The Passage** adds Arctic gas construction variants.

Each build option has one primary attack profile. The side turrets are static details. Blender previews use original stand-ins for the main turrets loaded from the game. Drop goods supply their own damage.

**Verification** – XML patch fixtures, RDM round trips and ZIP checks. The public GUID reservation for mixxan05 is pending. Visuals, targeting, UI and cargo limits still need in-game testing.

## Balance

| Einheit / Unit | HP | See / Surface | Flak / AA | kn | Fracht / Cargo | Items | Einfluss / Influence | Unterhalt / Upkeep |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| Hephaistos / Hephaestus | 14,000 | 35 | 20 | 12.5 | 8 × 50 t | 4 | 10 | 1,800 |
| Poseidon | 21,000 | 255 | 35 | 12 | 2 × 50 t | 4 | 22 | 3,400 |
| Artemis | 16,500 | 95 | 265 | 11.5 | 2 × 50 t | 4 | 18 | 2,800 |
| Hermes | 11,500 | 25 | 25 | 22.5 | 8 × 50 t | 4 | 12 | 2,200 |
| Zeus | 16,000 | 215 | 95 | 18.5 | 2 × 50 t | 4 | 22 | 3,300 |

| Unit | Coins | min | Materials (t) |
|---|---:|---:|---|
| Hephaestus | 65,000 | 9 | 60 steel beams, 30 steam motors, 20 windows |
| Poseidon | 135,000 | 13 | 80 steel beams, 40 steam motors, 45 advanced weapons |
| Artemis | 115,000 | 11 | 70 steel beams, 35 steam motors, 35 advanced weapons, 20 light bulbs |
| Hermes | 90,000 | 10 | 60 aluminium profiles, 35 steam motors, 30 sails, 30 helium or Arctic gas |
| Zeus | 150,000 | 14 | 80 aluminium profiles, 45 steam motors, 50 advanced weapons, 40 helium or Arctic gas |

## Galerie / Gallery

![Hephaistos](docs/previews/hephaistos.png)
![Poseidon](docs/previews/poseidon.png)
![Artemis](docs/previews/artemis.png)
![Hermes](docs/previews/hermes.png)
![Zeus](docs/previews/zeus.png)

## Build

The repository includes the runtime files. Python 3.11+ can validate and package them offline.

```sh
python3 scripts/validate.py
python3 scripts/package_release.py
(cd dist && sha256sum -c SHA256SUMS)
```

To regenerate the artwork on Linux x64 with an NVIDIA OptiX GPU, run the following from the repository root. Setup downloads pinned tools and the render step fetches Cinzel with checksum verification.

```sh
bash tools/setup.sh
.venv/bin/python tools/build_assets.py
.build/bin/annomod check mod mod_optional_100t --game 1800
```

The generator exports four static LOD meshes per hull, checks each through rdm4 and writes a shared 2K BC7 atlas. CFG points at LOD0 and uses the game's numbered filenames for the lower levels. The engine controls switching distances. Logical texture names ending in `.psd` or `.png` map to `_0.dds`. The separate Annomod check reports unregistered IDs until the [community registry](https://github.com/anno-mods/GuidRanges) includes the range.

Code, XML and scripts use MIT. Original artwork uses CC BY-NC-SA 4.0. [License](LICENSE)
