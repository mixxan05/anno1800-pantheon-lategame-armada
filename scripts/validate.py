"""Offline release checks. Uses only the Python standard library."""

import json
import re
import struct
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "mod"
ADDON = ROOT / "mod_optional_100t"
ASSETS = "data/config/export/main/asset/assets.xml"
MOD_ID = "mixxan05_PantheonLategameArmada"
DLC = [
    {"DLC": name, "Dependant": "partly"} for name in ("EmpireOfTheSkies", "ThePassage")
]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def metadata(folder, expected):
    info = json.loads((folder / "modinfo.json").read_text())
    require(info["ModID"] == expected and info["Anno"] == 7, folder)
    require(re.fullmatch(r"\d+\.\d+\.\d+", info["Version"]), folder)
    for key in ("ModName", "Category", "Description"):
        for locale in ("German", "English"):
            require(info[key][locale].strip(), (folder, key, locale))
    if folder == ADDON:
        require(info["ModDependencies"] == info["LoadAfterIds"] == [MOD_ID], folder)
    else:
        require(info["DLCDependencies"] == DLC, "DLC metadata")
    for path in folder.rglob("*"):
        require(not path.is_symlink(), path)
        if path.is_file() and path.suffix == ".xml":
            tree = ET.parse(path)
            require(tree.getroot().tag == "ModOps", path)
            for op in tree.iter("ModOp"):
                require(op.get("Type") == "add" and "*" not in op.get("Path", ""), path)
            for inc in tree.iter("Include"):
                target = (path.parent / inc.attrib["File"]).resolve()
                require(target.is_relative_to(folder) and target.is_file(), target)
    return info["Version"]


UNITS = ("hephaistos", "poseidon", "artemis", "hermes", "zeus")
GRAPHICS = MAIN / "data/graphics/pantheon"
BASE = 1904850000


def dds(path, size):
    data = path.read_bytes()
    require(data[:4] == b"DDS " and data[84:88] == b"DX10", path)
    height, width = struct.unpack_from("<II", data, 12)
    levels = struct.unpack_from("<I", data, 28)[0]
    require((width, height, levels) == (size, size, size.bit_length()), path)
    require(struct.unpack_from("<5I", data, 128) == (98, 3, 0, 1, 0), path)
    payload = sum(max(4, size >> m) ** 2 for m in range(levels))
    require(len(data) == 148 + payload, path)
    return payload


def triangles(path):
    data = path.read_bytes()
    require(data[:4] == b"RDM\x01", path)
    # rdm4's static mesh layout stores counts and strides before each buffer.
    mesh = struct.unpack_from("<I", data, 32)[0]
    vertices, indices = struct.unpack_from("<II", data, mesh + 12)
    vertex_count, stride = struct.unpack_from("<II", data, vertices - 8)
    count, width = struct.unpack_from("<II", data, indices - 8)
    require(stride == 24 and vertices + stride * vertex_count <= indices - 8, path)
    require(
        count
        and count % 3 == 0
        and width == 2
        and indices + count * width <= len(data),
        path,
    )
    require(max(struct.unpack_from(f"<{count}H", data, indices)) < vertex_count, path)
    return count // 3


def png(path, size):
    with path.open("rb") as stream:
        header = stream.read(24)
    require(
        header[:8] == b"\x89PNG\r\n\x1a\n"
        and struct.unpack_from(">II", header, 16) == size,
        path,
    )


def graphics():
    maps = {
        "cModelDiffTex": "diff",
        "cModelNormalTex": "norm",
        "cModelMetallicTex": "metal",
        "cSeparateAOTex": "ao",
    }
    vram = sum(dds(GRAPHICS / f"pantheon_{key}_0.dds", 2048) for key in maps.values())
    png(ROOT / "modio/banner_1920x1080.png", (1920, 1080))
    for name in UNITS:
        png(ROOT / f"docs/previews/{name}.png", (1280, 720))
        vram += dds(MAIN / f"data/ui/pantheon/{name}_0.dds", 512)
        cfg = ET.parse(GRAPHICS / f"{name}.cfg")
        model = cfg.find("./Models/Config")
        require(
            model.findtext("FileName") == f"data/graphics/pantheon/{name}_lod0.rdm",
            name,
        )
        require(
            len(cfg.findall("./Particles/Config")) <= 3
            and len(cfg.findall("./Lights/Config")) <= 2,
            name,
        )
        material = model.find("./Materials/Config")
        for tag, key in maps.items():
            # Anno resolves logical .psd and .png references to numbered DDS files.
            require(
                material.findtext(tag) == f"data/graphics/pantheon/pantheon_{key}.psd",
                (name, tag),
            )
        counts = [triangles(GRAPHICS / f"{name}_lod{i}.rdm") for i in range(4)]
        for lod, limit in enumerate((22000, 10000, 3500, 900)):
            require(
                counts[lod] <= limit and (not lod or counts[lod] < counts[lod - 1]),
                (name, lod),
            )
        print(name, *counts)
    require(vram <= 24 * 1024**2, vram)
    print("BC7 payload including mipmaps (bytes)", vram)


def game_data():
    index = (ROOT / "docs/guids.md").read_text()
    documented = {int(g) for g in re.findall(r"^\| (\d+) \|", index, re.M)}
    assigned = set()
    text_ids = set()
    cargo = set()
    options = set()
    for path in (MAIN / ASSETS).parent.glob("*.xml"):
        tree = ET.parse(path)
        for field in (
            "BaseAssetGUID",
            "Ingredient",
            "ProjectileAsset",
            "DLCAsset",
            "Context",
            "Vehicle",
        ):
            for node in tree.iter(field):
                require(int(node.text) in documented, (path, field, node.text))
        for op in tree.findall(".//ModOp[@GUID]"):
            require(int(op.get("GUID")) in documented, path)
        options.update(int(v.text) for v in tree.iter("Vehicle"))
        for values in tree.findall(".//Assets/Asset/Values"):
            guid = int(values.findtext("Standard/GUID"))
            require(BASE <= guid < BASE + 1000 and guid not in assigned, guid)
            assigned.add(guid)
            if values.find("Trigger") is not None:
                require(values.findtext(".//CounterAmount") == "1", guid)
                continue
            name = UNITS[guid % 10]
            desc = int(values.findtext("Standard/InfoDescription"))
            require(desc == guid + 100, desc)
            text_ids.update((guid, desc))
            require(
                values.findtext("Object/Variations/Item/Filename")
                == f"data/graphics/pantheon/{name}.cfg",
                guid,
            )
            require(
                values.findtext("Standard/IconFilename")
                == f"data/ui/pantheon/{name}.png",
                guid,
            )
            info = ET.parse(GRAPHICS / f"{name}.ifo")
            require(info.find("BoundingBox") is not None, name)
            require(
                len(info.findall("./Dummy[Name='turret_0']"))
                == len(values.findall("Attacker/Turrets/Item")),
                guid,
            )
            if name in ("hephaistos", "hermes"):
                cargo.add(guid)
            require(values.findtext("ItemContainer/SocketCount") == "4", guid)
            require(
                values.findtext("ItemContainer/SlotCount")
                == ("8" if guid in cargo else "2"),
                guid,
            )
    require(
        len(assigned) == 20 and len(options) == 14 and options == assigned & text_ids,
        "assembly options",
    )
    require(
        assigned | text_ids == {g for g in documented if BASE <= g < BASE + 1000},
        "GUID catalog",
    )
    for language in ("german", "english"):
        tree = ET.parse(MAIN / f"data/config/gui/texts_{language}.xml")
        ids = [
            int(t.findtext("GUID"))
            for t in tree.findall("./ModOp/Text")
            if t.findtext("Text", "").strip()
        ]
        require(sorted(ids) == sorted(text_ids), language)
    ops = ET.parse(ADDON / ASSETS).findall("./ModOp")
    require(
        sorted(int(op.get("GUID")) for op in ops) == sorted(cargo), "cargo variants"
    )
    for op in ops:
        require(
            op.get("Path") == "/Values/ItemContainer"
            and op.get("Condition") == "@" + op.get("GUID")
            and op.findtext("StackLimit") == "100",
            op.attrib,
        )


def validate():
    require(
        metadata(MAIN, MOD_ID) == metadata(ADDON, "mixxan05_Pantheon100tCargoAddon"),
        "Versions",
    )
    game_data()
    graphics()
    print("0 errors, 0 warnings")


if __name__ == "__main__":
    validate()
