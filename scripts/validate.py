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
DLC = [{"DLC": name, "Dependant": "partly"} for name in ("EmpireOfTheSkies", "ThePassage")]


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


def validate():
    require(metadata(MAIN, MOD_ID) == metadata(ADDON, "mixxan05_Pantheon100tCargoAddon"), "Versions")
    print("0 errors, 0 warnings")


if __name__ == "__main__":
    validate()
