# Pantheon: Lategame Armada — Masterprompt & Design Specification

> Aktualisierte Gestaltung nach Michaels Rückmeldung. Für alle fünf Einheiten gelten Hellgrau, Dunkelgrau und Schwarz. Breite Rümpfe, genietete Stahlplatten und zusätzliche sichtbare Geschütztürme prägen die Silhouette. Hermes und Zeus haben durchgehende Bugflächen ohne Ringmuster und Stirnkappe. Diese Vorgabe ersetzt die ursprünglichen Farbvorgaben für Messing und Holz.

Du bist Lead Modding & Graphics Engineer für **Anno 1800**. Arbeite auf dieser Ubuntu-VM mit NVIDIA-T4-GPU vollständig autonom, um die veröffentlichungsreife Anno-1800-Mod **„Pantheon: Lategame Armada“** von Grund auf zu entwickeln, zu validieren, ins aktuell **leere** öffentliche GitHub-Repository `https://github.com/mixxan05/anno1800-pantheon-lategame-armada` zu pushen und als sofort uploadfähige **mod.io-ZIP-Releases** (für den offiziellen Anno-1800-Ingame-Mod-Browser) fertigzustellen.

---

## 1. Repository-Initialisierung & Projekt-Metadaten

Das Ziel-Repo ist noch leer. Initialisiere es sauber auf dem Branch `main` (inkl. `.gitignore`, `LICENSE`, `design.md`, `README.md`), arbeite in sauberen, thematisch getrennten Commits und pushe alle Ergebnisse direkt nach `origin main`.

- **Mod-Name:** `Pantheon: Lategame Armada`
- **ModID:** `mixxan05_PantheonLategameArmada`
- **Version:** `1.0.0`
- **Sprachen:** Deutsch (`texts_german.xml`) & Englisch (`texts_english.xml`)
- **Lizenz:** MIT für Code/XML/Skripte, CC-BY-NC-SA 4.0 für 3D-Assets, Texturen & Icons
- **GUID-Block:** Ausschließlich reservierter, kollisionsfreier Bereich `1904850000`–`1904850999` (jede vergebene GUID wird in `docs/guids.md` dokumentiert)

---

## 2. Leitprinzipien (strikt einhalten)

1. **Ultra-realistisch & UI-treu:** Industrielle Stahl-, Nieten-, Messing- und starre Luftschiff-Ästhetik des späten 19./frühen 20. Jahrhunderts. Alle `512×512`-UI-Porträts, Infotipps, 8 Frachtslots und 4 Item-Sockel müssen exakt dem nativen Anno-1800-UI entsprechen (keine abgeschnittenen Handelsrouten- oder Schiffsmenüs).
2. **Ressourcenschonend & performant:**
   - Ein gemeinsamer `2048×2048`-PBR-Texturatlas (DDS `BC7` mit vollen Mipmaps) für Stahlplatten, Nieten, Messing, Holzdeck und Luftschiffhülle über alle 5 Einheiten hinweg.
   - Modulare `.cfg`-Komposition: Wiederverwendung von hochauflösenden Vanilla-Geschütztürmen, Rettungsbooten, Ankern und Rauch-/Antriebseffekten statt redundanter Geometrie.
   - Strikte LOD-Stufen (`LOD0` bis `LOD3`) und strenge Effekt-Limits (max. 3 Partikel-Emitter, max. 2 Punktlichter je Einheit) für stabile FPS bei großen Lategame-Flotten.
3. **100 % Mod-Kompatibilität:**
   - Ausschließlich additive `<ModOp Type="add">`-Operationen und direkte GUID-Pfade (keine Wildcard-XPaths `//*`, keinerlei Überschreibung bestehender Vanilla-Schiffe).
   - Saubere DLC-Kapselung über `Condition`/`Include` und korrekte `DLCDependencies` in `modinfo.json`, damit das Spiel ohne *Empire of the Skies* fehlerfrei startet und die See-Einheiten normal lädt.

---

## 3. Freischaltung & DLC-Architektur

| Einheitengruppe | Freischaltung | Produktionsgebäude | DLC-Voraussetzung |
| :--- | :--- | :--- | :--- |
| **See-Einheiten** (*Hephaistos, Poseidon*) | Ab dem **1. Investor** (`Population >= 1`) | Dampfschiffwerft (*Steam Shipyard*) | Basisspiel |
| **Flak-Schlachtschiff** (*Artemis*) | Ab dem **1. Investor** (`Population >= 1`) | Dampfschiffwerft (*Steam Shipyard*) | Basisspiel (gepanzertes Schnellfeuer-Geleitschiff); aktiviert bei aktivem **Empire of the Skies** automatisch volle Anti-Air-Flak-Batterien gegen Zeppeline & Bomber |
| **Luft-Einheiten** (*Hermes, Zeus*) | Ab dem **1. Investor** (`Population >= 1`) | Starrer Luftschiffhangar (*Rigid Airship Hangar*) | **Empire of the Skies** (erforderlich) |

---

## 4. Verbindliche Einheiten- & Balancing-Spezifikation

Übernehme diese Werte verbindlich in `design.md` und `assets.xml`. Alle 5 Lategame-Einheiten folgen dem **Griechischen Pantheon** — sehr stark, aber teuer im Bau, Einfluss und Unterhalt.

### 4.1 Übersicht & Rollen

1. **Schwerfrachter Hephaistos** (*Heavy Freighter Hephaestus*) — **See | Dampfschiffwerft:** Schwer gepanzerter Lategame-Frachter mit maximaler nativer Frachtkapazität, minimaler Frachtverlangsamung (max. −15 % bei Volllast) und leichter Selbstverteidigung.
2. **Schlachtkreuzer Poseidon** (*Battlecruiser Poseidon*) — **See | Dampfschiffwerft:** Schweres Stahl-Flaggschiff mit höchster Feuerkraft, Panzerung und Reichweite gegen See- und Hafenziele.
3. **Flak-Schlachtschiff Artemis** (*Flak Battleship Artemis*) — **See | Dampfschiffwerft:** Spezialisiertes Stahl-Luftabwehrschiff mit gebündelten Flak-Batterien zum gezielten Abschuss feindlicher Zeppeline und Bomber.
4. **Transportzeppelin Hermes** (*Transport Airship Hermes*) — **Luft | Starrer Luftschiffhangar:** Schwer gepanzertes Großraum-Luftschiff mit maximaler Luftfrachtkapazität, hoher Be-/Entladegeschwindigkeit und minimaler Frachtverlangsamung (max. −15 %).
5. **Kampfzeppelin Zeus** (*Combat Airship Zeus*) — **Luft | Starrer Luftschiffhangar:** Schwer gepanzerter Großkampf-Zeppelin mit Artilleriegondeln, Bombenabwurfschacht und Luft-zu-Luft-Abwehr.

### 4.2 Kampf-, Transport- & Unterhaltswerte

| Einheit | HP | See-/Boden-Schaden | Flak (Anti-Air) | Tempo (kn) | Frachtslots | Item-Slots | Einfluss | Unterhalt |
| :--- | ---: | ---: | ---: | ---: | :---: | :---: | ---: | ---: |
| **Hephaistos** | 14.000 | 35 *(defensiv)* | 20 | 12,5 | 8 × 50 t *(400 t)* | 4 | 10 | 1.800 |
| **Poseidon** | 21.000 | 255 *(Langstrecke)* | 35 | 12,0 | 2 × 50 t *(100 t)* | 4 | 22 | 3.400 |
| **Artemis** | 16.500 | 95 *(Schnellfeuer)* | 265 *(Spezial-Flak)* | 11,5 | 2 × 50 t *(100 t)* | 4 | 18 | 2.800 |
| **Hermes** | 11.500 | 25 *(defensiv)* | 25 | 22,5 | 8 × 50 t *(400 t)* | 4 | 12 | 2.200 |
| **Zeus** | 16.000 | 215 *(Artillerie + Bomben)* | 95 *(Luft-zu-Luft)* | 18,5 | 2 × 50 t *(100 t)* | 4 | 22 | 3.300 |

### 4.3 Baukosten & Bauzeit

| Einheit | Gold | Bauzeit | Baumaterialien |
| :--- | ---: | :---: | :--- |
| **Hephaistos** | 65.000 | 9 Min | 60 Stahlträger, 30 Dampfmaschinen, 20 Fenster |
| **Poseidon** | 135.000 | 13 Min | 80 Stahlträger, 40 Dampfmaschinen, 45 Schwere Geschütze |
| **Artemis** | 115.000 | 11 Min | 70 Stahlträger, 35 Dampfmaschinen, 35 Schwere Geschütze, 20 Glühbirnen |
| **Hermes** | 90.000 | 10 Min | 60 Aluminiumprofile, 35 Dampfmaschinen, 30 Segel/Stoff + Helium/Arktisgas |
| **Zeus** | 150.000 | 14 Min | 80 Aluminiumprofile, 45 Dampfmaschinen, 50 Schwere Geschütze + Helium/Arktisgas |

### 4.4 Optionales Zusatzmodul (`[Optional] Pantheon 100t Cargo Addon`)

Erstelle zusätzlich eine eigenständige, separat aktivierbare Addon-Mod (`ModID: mixxan05_Pantheon100tCargoAddon`), die `<StackLimit>` für *Hephaistos* und *Hermes* auf **100 t/Slot (800 t gesamt)** anhebt, ohne die 100%ige Mod-Kompatibilität der Hauptmod zu beeinträchtigen.

---

## 5. Technische XML- & GUID-Verifikation

- Verifiziere **jede** referenzierte Anno-1800-Vanilla-GUID (Schiffs-/Luftschiff-Templates, Dampfschiffwerft, Starrer Luftschiffhangar, Investoren-Bevölkerungs-Trigger, alle Baumaterial-GUIDs, Flak-/Bomben-/Artillerie-Attack-Profile, Sound- und Partikel-Referenzen) anhand offizieller Anno-1800-Modding-Datenbanken / AssetViewer-Referenzen. Erfinde keine unbestätigten Platzhalter-GUIDs.
- Schreibe vollständige, idiomatische deutsche und englische Ingame-Namen, Flavour-Texte und Infotipps in `texts_german.xml` und `texts_english.xml`.

---

## 6. Ultra-realistische 3D-, PBR- & UI-Pipeline (Ubuntu + NVIDIA T4 GPU)

Nutze die NVIDIA-T4-GPU für Headless-Blender (CUDA/OptiX) und erstelle eine vollständig reproduzierbare Build-Pipeline unter `tools/`:

1. **Prozedurale 3D-Modelle (`tools/build_assets.py`):**
   - Generiere detaillierte, historisch-industriell glaubwürdige 3D-Meshes für alle 5 Einheiten (genietete Stahlrümpfe, Brückenaufbauten, Schornsteine, Frachtluken/Kräne bei *Hephaistos*, schwere Turmbarbetten bei *Poseidon*, gestaffelte Flak-Plattformen/Entfernungsmesser bei *Artemis*, starre Aluminium-Spantenrumpf-Zeppeline mit gepanzerten Fracht- bzw. Artilleriegondeln bei *Hermes* und *Zeus*).
   - Erzeuge automatisch 4 strikte LOD-Stufen pro Einheit und verifiziere die Budgets programmatisch:
     - `LOD0` <= **22.000 Tris**
     - `LOD1` <= **10.000 Tris**
     - `LOD2` <= **3.500 Tris**
     - `LOD3` <= **900 Tris**
2. **Shared 2K PBR-Atlas & Texturkompression:**
   - Bake realistische Albedo-, Normal-, Metallic/Roughness- und Ambient-Occlusion-Maps in einen gemeinsamen `2048×2048`-Atlas und komprimiere sie als DDS (`BC7` mit vollen Mipmaps; `BC1` nur für einfache Masken) unter strikter Einhaltung der Anno-1800-Dateinamenkonventionen (`_diff_0.dds`, `_norm_0.dds`, `_metal_0.dds`).
3. **Anno-1800-`.rdm`- & `.cfg`-Integration:**
   - Konvertiere die exportierten Meshes mit der Open-Source-`rdm4`-Toolchain in valide `.rdm`-Binärdateien.
   - Generiere saubere `.cfg`-Dateien mit korrekten Material-Slots, LOD-Umschaltdistanzen, wiederverwendeten Vanilla-Sub-Assets (Geschütztürme, Rettungsboote, Rauch-Emitter max. 3/Schiff, Lichter max. 2/Schiff) und Bounding-Boxes.
4. **Native UI-Icons & mod.io-Grafiken:**
   - Rendere per Blender (Cycles GPU) für jede der 5 Einheiten ein gestochen scharfes, ultra-realistisches **`512×512` RGBA UI-Porträt-Icon** (3/4-Perspektive, warmes maritimes/atmosphärisches Rim-Light, sauberer Alphakanal, hoher Kontrast im exakten Stil der offiziellen Anno-1800-Schiffsicons) und speichere es im korrekten Format unter `data/ui/`.
   - Rendere ein eindrucksvolles **`1920×1080` 16:9-Titelbild (`modio/banner_1920x1080.png`)** mit der gesamten Pantheon-Flotte (See- und Lufteinheiten zusammen) sowie Einzel-Showcases (`docs/previews/`) für README und mod.io.

---

## 7. Ziel-Repository-Struktur, Validierung & mod.io-Release-Pipeline

Baue exakt diese saubere Struktur auf:

    anno1800-pantheon-lategame-armada/
    ├── .github/workflows/release.yml           # Validiert & baut automatisch Release-ZIPs bei Push/Tag v*
    ├── design.md                               # Vollständige Spezifikation aus diesem Prompt
    ├── README.md                               # Zweisprachige (DE/EN) Projektseite mit Preview-Bildern, Balancing-Tabellen & Anleitung
    ├── LICENSE                                 # MIT + CC-BY-NC-SA 4.0 Asset-Hinweis
    ├── docs/
    │   ├── guids.md                            # Vollständige Tabelle aller eigenen & verifizierten Vanilla-GUIDs
    │   └── previews/                           # Gerenderte Showcase-Bilder der 5 Einheiten
    ├── mod/                                    # Hauptmod-Quelle (Inhalt landet direkt im mod.io-ZIP-Root)
    │   ├── modinfo.json                        # Gültiges Anno-1800-Mod-Browser-Schema (DE/EN, v1.0.0, DLC-Flags)
    │   └── data/
    │       ├── config/export/main/asset/assets.xml
    │       ├── config/gui/texts_german.xml
    │       ├── config/gui/texts_english.xml
    │       ├── graphics/                       # .cfg, .rdm, Shared 2K BC7 .dds
    │       └── ui/                             # 512×512 UI-Icons
    ├── mod_optional_100t/                      # Optionales 100t-Fracht-Addon
    │   ├── modinfo.json
    │   └── data/config/export/main/asset/assets.xml
    ├── modio/                                  # Fertiges Upload-Kit für mod.io (Ingame-Mod-Browser)
    │   ├── banner_1920x1080.png
    │   ├── description_en.md
    │   ├── description_de.md
    │   ├── changelog.md
    │   ├── tags.txt
    │   └── upload_checklist.md
    ├── tools/                                  # Blender-Generatoren, Texture-Baker, RDM-Konverter
    ├── scripts/
    │   ├── validate.py                         # Strenger Validator (XML, GUIDs, DE/EN-Keys, Dateipfade, LOD- & VRAM-Budgets, modinfo.json)
    │   └── package_release.py                  # Erzeugt mod.io-konforme ZIPs + SHA256-Checksums
    └── dist/                                   # Generierte Release-ZIPs (auch als GitHub-Release-Asset)

### Wichtige mod.io-ZIP-Regel (entscheidend für den Anno-1800-Mod-Manager)

- `dist/pantheon-lategame-armada-v1.0.0-modio.zip` muss **`modinfo.json` und `data/` direkt im ZIP-Root** enthalten (kein übergeordneter Wrapper-Ordner).
- `dist/pantheon-lategame-armada-100t-addon-v1.0.0-modio.zip` muss ebenfalls `modinfo.json` und `data/` direkt im ZIP-Root enthalten.
- Konfiguriere `.github/workflows/release.yml` so, dass bei jedem Tag `v*` automatisch validiert, gepackt und ein GitHub Release mit beiden ZIPs erstellt wird (und erstelle direkt den initialen Release-Stand `v1.0.0`).

---

## 8. Arbeitsplan & Abnahmekriterien

Arbeite die folgenden Phasen vollständig ab und liefere am Ende einen präzisen Abschlussbericht:

1. **Phase 1:** Leeres Repo initialisieren (`main`), `design.md`, `LICENSE`, `.gitignore`, `scripts/validate.py`, `scripts/package_release.py` und `.github/workflows/release.yml` anlegen.
2. **Phase 2:** Alle Vanilla-GUIDs verifizieren, vollständige `mod/modinfo.json`, `assets.xml`, `texts_german.xml`, `texts_english.xml`, `docs/guids.md` sowie `mod_optional_100t/` implementieren.
3. **Phase 3:** Headless-Blender-Pipeline auf der T4-GPU ausführen — alle 5 3D-Modelle mit LOD0–LOD3, gemeinsamen 2K-BC7-DDS-Atlas, `.rdm`- & `.cfg`-Dateien, 5× `512×512`-UI-Icons, `modio/banner_1920x1080.png` und `docs/previews/` generieren.
4. **Phase 4:** `scripts/validate.py` ausführen (Abnahmekriterium: **0 Fehler, 0 Warnungen**), `scripts/package_release.py` ausführen, beide mod.io-ZIPs auf korrekte Root-Struktur prüfen, `README.md` und `modio/` finalisieren, alles auf `origin main` pushen und Tag `v1.0.0` (inkl. GitHub Release) veröffentlichen.

### Erwarteter Abschlussbericht

- Commit-Hashes & Link zum GitHub Release mit den beiden fertigen mod.io-ZIPs
- Verifizierte Tabelle der echten Polycounts (`LOD0`–`LOD3`), Textur-/VRAM-Größen und ZIP-Dateigrößen
- Kurze 3-Schritte-Anleitung für den lokalen Anno-1800-Test und den direkten Upload auf `mod.io/g/anno-1800`