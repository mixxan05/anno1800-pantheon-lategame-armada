"""Composite the Cycles plates over a seeded North Atlantic seascape."""

import json
from hashlib import sha256
from urllib.request import urlopen

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from scipy.ndimage import gaussian_filter1d
from atlas import ROOT, BUILD

UNITS = ("hephaistos", "poseidon", "artemis", "hermes", "zeus")
W, H = 1920, 1080


def font(size):
    path = BUILD / "cinzel.ttf"
    if not path.exists():
        path.write_bytes(
            urlopen(
                "https://raw.githubusercontent.com/google/fonts/main/ofl/cinzel/Cinzel%5Bwght%5D.ttf"
            ).read()
        )
    if (
        sha256(path.read_bytes()).hexdigest()
        != "f4d83d34d1f6c741193e4acf4b3dff9531e5a67b6aa65228d00a7db72a4e0f34"
    ):
        raise ValueError("Cinzel font changed")
    face = ImageFont.truetype(str(path), size)
    face.set_variation_by_axes([600])
    return face


def noise(w, h, seed):
    rng = np.random.default_rng(seed)
    result = np.zeros((h, w), dtype="f")
    for octave in range(9):
        n = 2**octave
        layer = Image.fromarray(rng.normal(size=(3 * n, 5 * n)).astype("f"))
        result += (
            np.asarray(layer.resize((w, h), Image.Resampling.BICUBIC)) * 0.67**octave
        )
    return result


def mix(a, b, k):
    return np.array(a) + (np.array(b) - a) * np.clip(k, 0, 1)[..., None]


def atmosphere(horizon):
    y, x = np.mgrid[0:H, 0:W]
    sun = np.hypot(x - 1405, y - horizon + 95)
    haze = np.exp(-sun / 420)
    grain = noise(W, H, 57)
    cloud = noise(W, H, 19)
    sky = mix([15, 39, 60], [248, 187, 125], (y / horizon) ** 1.35 + 0.12 * grain)
    sky = mix(sky, [94, 87, 93], (cloud * 0.27 + 0.19) * (1 - haze))
    sky += haze[..., None] * [126, 93, 57] + np.exp(-sun[..., None] / 55) * [
        164,
        183,
        155,
    ]
    sky += np.clip(46 - sun, 0, 1)[..., None] * [110, 128, 164]
    for k in range(3):
        ridge = np.abs(noise(W, 8, 15 + k)[0]) * 28 + 22
        sky = mix(
            sky,
            [52, 61, 74],
            (y > horizon - ridge * (1 - haze) ** 2 - 12 + k * 11) * (0.14 + 0.06 * k),
        )
    depth = (y - horizon) / (H - horizon)
    waves = noise(W, H * 3, 42)
    waves = waves[((np.sqrt(depth.clip(0, 1)) * len(waves) * 0.99).astype(int)), x]
    ripples = np.zeros_like(waves)
    rng = np.random.default_rng(1836)
    for period in (6, 14, 35, 80):
        ripples += (
            gaussian_filter1d(rng.normal(size=waves.shape), period, axis=1)
            * period**0.5
        )
    waves = 0.6 * waves + 0.64 * ripples
    glint = np.exp(-(((x - 1405) / (170 + depth.clip(0) * 200)) ** 2))
    sea = mix([130, 147, 151], [8, 38, 52], np.sqrt(depth.clip(0)) * 1.55)
    sea += waves[..., None] * [8, 15, 17]
    sea += np.clip((glint + 0.22 * waves + 0.12 * grain - 0.6), 0, 1)[..., None] * [
        231,
        153,
        82,
    ]
    sea += np.exp(-np.abs(depth[..., None]) * 17) * [79, 48, 26]
    rgb = np.where((depth >= 0)[..., None], sea, sky)
    background = Image.fromarray(rgb.clip(0, 255).astype("uint8"))
    return ImageEnhance.Color(background).enhance(0.28).convert("RGBA")


def plate(canvas, index, left, top, width):
    obj = Image.open(BUILD / (UNITS[index] + ".png")).convert("RGBA")
    x0, y0, x1, y1 = obj.getbbox()
    obj = obj.crop((x0, y0, x1, y1))
    scale = width / obj.width
    height = round(width * obj.height / obj.width)
    obj = obj.resize((width, height), Image.Resampling.LANCZOS)
    if index < 3:
        # Follow the projected waterline, scattering foam along the hull.
        projection = json.loads((BUILD / f"{UNITS[index]}.json").read_text())
        line = np.array(projection["waterline"])
        line = (line - [x0, y0]) * scale
        rng = np.random.default_rng(index)
        edge = gaussian_filter1d(
            np.interp(np.arange(width), line[:, 0], line[:, 1]), width * 0.008
        )
        start, end = round(line[0, 0]), round(line[-1, 0])
        edge += rng.normal(0, 0.0015 * width, width)
        y, x = np.mgrid[:height, :width]
        delta = (y - edge) / width
        pixels = np.array(obj)
        pixels[delta > 0, 3] = 0
        obj = Image.fromarray(pixels)
        shadow = Image.new("RGBA", canvas.size)
        draw = ImageDraw.Draw(shadow)
        draw.line(
            list(enumerate(edge[start:end] + top + width * 0.011, left + start)),
            (5, 20, 29, 172),
            int(0.09 * width),
        )
        canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(width * 0.024)))
        spray = np.exp(-np.abs(delta) * 102) * rng.random(delta.shape) ** 1.5
        spray *= np.clip(
            np.minimum(x - start + width * 0.016, end + width * 0.016 - x)
            / (width * 0.025),
            0,
            1,
        )
        spray *= 0.48 + 1.2 * (x / width) ** 9 + 0.4 * np.cos(x / width * 17) ** 4
        foam = Image.new("RGBA", obj.size, (224, 239, 231))
        foam.putalpha(Image.fromarray((spray * 255).clip(0, 255).astype("uint8")))
        obj.alpha_composite(foam)
        # Thin exhaust trails fade into the cloud bank.
        fog = Image.new("RGBA", canvas.size)
        pen = ImageDraw.Draw(fog)
        for x, y in projection["funnels"]:
            for step in range(135):
                t = step / 135
                r = width * (0.018 + 0.047 * t)
                px = left + (x - x0) * scale - width * 0.38 * t
                py = (
                    top
                    + (y - y0) * scale
                    - width * (0.14 * np.sqrt(t) + 0.01 * np.sin(t * 8))
                )
                pen.ellipse(
                    (px - r, py - r, px + r, py + r), (28, 31, 36, int(185 * (1 - t)))
                )
        canvas.alpha_composite(fog.filter(ImageFilter.GaussianBlur(width * 0.013)))
    canvas.alpha_composite(obj, (left, top))


def title(canvas, text, center, size):
    layer = Image.new("RGBA", canvas.size)
    draw = ImageDraw.Draw(layer)
    draw.text(
        center,
        text,
        font=font(size),
        anchor="mm",
        fill=(240, 241, 243),
        stroke_width=1,
        stroke_fill=(33, 34, 36),
    )
    shadow = Image.new("RGBA", canvas.size, (10, 20, 33))
    shadow.putalpha(layer.getchannel("A").filter(ImageFilter.GaussianBlur(6)))
    canvas.alpha_composite(shadow, (2, 4))
    canvas.alpha_composite(layer)


def compose():
    (ROOT / "docs/previews").mkdir(exist_ok=True, parents=True)
    sea = atmosphere(520)
    sky = atmosphere(974)
    for i, name in enumerate(UNITS):
        frame = (sea if i < 3 else sky).copy()
        plate(frame, i, 228, 229 if i < 3 else 268, 1464)
        title(frame, name.upper(), (960, 117), 86)
        frame.convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS).save(
            ROOT / f"docs/previews/{name}.png"
        )
    banner = sea.copy()
    plate(banner, 3, 635, 276, 426)
    plate(banner, 4, 1108, 32, 758)
    plate(banner, 0, 39, 320, 474)
    plate(banner, 2, 1203, 447, 689)
    plate(banner, 1, 201, 506, 1110)
    title(banner, "PANTHEON", (464, 132), 135)
    title(banner, "L A T E G A M E   A R M A D A", (464, 254), 41)
    banner.convert("RGB").save(ROOT / "modio/banner_1920x1080.png")


if __name__ == "__main__":
    compose()
