"""Roadcasez artwork that is not part of the rendered panel, drawn from code (Pillow): the ring that marks where the finger
last touched the strings, and the Sounds mode tile's background, cut from our own render of the open case.
The panel itself is tools/panel_paint.py + tools/render_plates.py.
"""
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import panel
import panel_geom as G

HERE = Path(__file__).resolve().parent


@lru_cache(None)
def font(size, kind="semi"):
    name = {"semi": "BarlowSemiCondensed-SemiBold.ttf", "medium": "BarlowSemiCondensed-Medium.ttf",
            "black": "TitilliumWeb-Black.ttf", "bold": "TitilliumWeb-Bold.ttf"}[kind]
    return ImageFont.truetype(str(HERE / "fonts" / name), size)


def finger(z=44, s=6):
    """The touch marker: a thin pale ring with a dark edge, so it reads on strings, steel and wood alike."""
    im = Image.new("RGBA", (z * s, z * s))
    d = ImageDraw.Draw(im)
    c = z * s / 2.0
    for r, w, col in ((16.5, 5.0, (10, 10, 12, 120)), (15.5, 2.4, (255, 255, 255, 215))):
        d.ellipse([c - r * s, c - r * s, c + r * s, c + r * s], outline=col, width=int(w * s))
    return im.resize((z, z), Image.LANCZOS)


def tile_art(w=1080, h=440):
    """Background for the Sounds mode tile: the open case with a chord struck, the coils half lit."""
    im = Image.open(HERE / "chassis" / G.plate("PLAY")).convert("RGB")
    sheet = Image.open(HERE / "chassis/keys.png").convert("RGB")
    for s in range(len(panel.SECTIONS)):
        strip = Image.open(HERE / ("chassis/crystals_%d.png" % s)).convert("RGB")
        im.paste(strip.crop((0, 0, strip.width, strip.height // G.GLOWS)), G.crystal_cut(s)[:2])
    cw, ch = sheet.width // panel.NKEY, sheet.height // panel.LEVELS
    for k, lv in ((14, 5), (18, 4), (21, 5), (26, 5), (30, 4), (33, 5), (38, 5), (42, 4), (45, 5)):
        x0, x1 = G.KEYS[k]
        y0 = G.key_top(k)
        im.paste(sheet.crop((k * cw, lv * ch, k * cw + x1 - x0, lv * ch + G.CUT_BOTTOM - y0)), (x0, y0))
    dam = Image.open(HERE / "chassis/dampers.png").convert("RGB")
    im.paste(dam.crop((0, 0, dam.width, dam.height // 5)), (G.KEYS[0][0], G.DAMPER_CUT[0]))
    coils = Image.open(HERE / "chassis/coils.png").convert("RGBA")
    ch = coils.height // G.GLOWS
    top = coils.crop((0, (G.GLOWS - 1) * ch, coils.width, coils.height))
    im.paste(top, (G.KEYS[0][0] - 2, G.COIL_CUT[0]), top)
    width = 560
    x, y = 110, 198
    return im.crop((x, y, x + width, y + int(width * h / w))).resize((w, h), Image.LANCZOS)
