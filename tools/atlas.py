"""Procedural material swatches shared by every hull and every LOD."""

from pathlib import Path
import struct

import ispc_texcomp as bc
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
GRAPHICS = ROOT / "mod/data/graphics/pantheon"
UI = ROOT / "mod/data/ui/pantheon"
# paint, metalness, gloss
SWATCHES = [
    ("393939", 148, 121),
    ("202020", 168, 104),
    ("ababab", 191, 145),
    ("555555", 94, 71),
    ("c3c3c3", 97, 96),
    ("151515", 129, 95),
    ("111111", 203, 215),
    ("303030", 154, 95),
    ("919191", 98, 85),
    ("727272", 122, 126),
    ("484848", 119, 90),
    ("dcdcdc", 100, 135),
    ("282828", 125, 79),
    ("b5b5b5", 118, 96),
    ("515151", 175, 98),
    ("242424", 106, 122),
]


def dds(path, image):
    size = image.width
    levels = size.bit_length()
    # DDS_HEADER, DX10 FOURCC, DXGI_FORMAT_BC7_UNORM, TEXTURE2D
    header = [
        124,
        0xA1007,
        size,
        size,
        size**2,
        0,
        levels,
        *([0] * 11),
        32,
        4,
        0x30315844,
        0,
        0,
        0,
        0,
        0,
        0x401008,
        0,
        0,
        0,
        0,
        98,
        3,
        0,
        1,
        0,
    ]
    settings = bc.BC7EncSettings.from_profile("alpha_fast")
    with path.open("wb") as out:
        out.write(b"DDS " + struct.pack("<36I", *header))
        for mip in range(levels):
            n = max(4, size >> mip)
            pixels = image.convert("RGBA").resize((n, n), Image.Resampling.LANCZOS)
            if size >> mip < 4:
                small = size >> mip
                pixels = (
                    image.resize((small, small))
                    .convert("RGBA")
                    .resize((4, 4), Image.Resampling.NEAREST)
                )
            out.write(
                bc.compress_blocks_bc7(bc.RGBASurface(pixels.tobytes(), n, n), settings)
            )


def bake():
    GRAPHICS.mkdir(parents=True, exist_ok=True)
    UI.mkdir(parents=True, exist_ok=True)
    maps = {k: Image.new("RGBA", (2048, 2048)) for k in ("diff", "norm", "metal", "ao")}
    rng = np.random.default_rng(1800)
    y, x = np.mgrid[:512, :512]
    for i, (hexcolor, metal, gloss) in enumerate(SWATCHES):
        wood = i in (3, 12)
        fabric = i in (8, 10)
        panel = i in (0, 1, 4, 7, 8, 9, 10, 14)
        width = 256 if wood else 128
        height = 24 if wood else 64
        u = (x + (y // height % 2) * width // 2) % width
        v = y % height
        edge = np.minimum.reduce((u, v, width - u, height - v))
        rivet = np.hypot((x + 8) % 16 - 8, np.minimum(abs(v - 5), abs(v - height + 5)))
        grain = rng.normal(size=x.shape)
        noise = (
            grain * 3
            + gaussian_filter(grain, 6) * 82
            + gaussian_filter(grain, 24) * 245
        )
        relief = grain * 0.045
        if wood or panel or fabric:
            relief -= 0.65 * (edge < 1)
            noise += rng.normal(0, 6, (22, 6))[
                y // height, (x + (y // height % 2) * width // 2) // width
            ]
        if panel:
            relief += np.clip(2 - rivet, 0, 1.3)
            noise += 32 * (rivet < 2) + 17 * (edge == 2) - 24 * (edge == 0)
        if wood:
            noise += gaussian_filter(grain, (0.5, 12)) * 90
        if fabric:
            relief += 0.15 * ((x + y) % 3 == 0) + 0.5 * (edge == 2)
        if i in (2, 5, 6, 11, 13, 15):
            noise *= 0.4
            noise += np.cos(y / 26) * 7
        dy, dx = np.gradient(gaussian_filter(relief, 0.6))
        ao = np.clip(245 + 85 * (relief - gaussian_filter(relief, 3)), 120, 255)
        color = np.array(list(bytes.fromhex(hexcolor)))
        pixels = (color + noise[:, :, None]) * ao[:, :, None] / 245
        channels = dict(
            diff=[*pixels.transpose(2, 0, 1), 255],
            norm=[128 - 184 * dx, 128 + 184 * dy, 255, gloss + noise],
            metal=[metal + noise * 0.5] * 3 + [255],
            ao=[ao] * 3 + [255],
        )
        for name, parts in channels.items():
            data = (
                np.stack(np.broadcast_arrays(*parts), axis=2)
                .clip(0, 255)
                .astype("uint8")
            )
            maps[name].paste(Image.fromarray(data), (i % 4 * 512, i // 4 * 512))
    for name, image in maps.items():
        image.save(BUILD / f"{name}.png")
        dds(GRAPHICS / f"pantheon_{name}_0.dds", image)
    maps["norm"].getchannel("A").point(lambda x: 255 - x).save(BUILD / "rough.png")


if __name__ == "__main__":
    bake()
