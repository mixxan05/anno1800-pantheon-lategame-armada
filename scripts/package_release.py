"""Produce byte-stable ZIPs from checked-in runtime files."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from validate import ROOT, validate


def package(folder, suffix):
    source = ROOT / folder
    version = json.loads((source / "modinfo.json").read_text())["Version"]
    archive = ROOT / "dist" / f"pantheon-lategame-armada{suffix}-v{version}-modio.zip"
    files = [source / "modinfo.json", *sorted((source / "data").rglob("*"))]
    with ZipFile(archive, "w") as output:
        for path in files:
            if path.is_file():
                entry = ZipInfo(path.relative_to(source).as_posix())
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                output.writestr(entry, path.read_bytes(), ZIP_DEFLATED, compresslevel=9)
    with ZipFile(archive) as check:
        if check.testzip() or {p.split("/")[0] for p in check.namelist()} != {"modinfo.json", "data"}:
            raise ValueError(archive)
    print(archive.name, archive.stat().st_size, "bytes")
    return hashlib.sha256(archive.read_bytes()).hexdigest() + "  " + archive.name + "\n"


if __name__ == "__main__":
    validate()
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    checksums = package("mod", "") + package("mod_optional_100t", "-100t-addon")
    (dist / "SHA256SUMS").write_text(checksums)
