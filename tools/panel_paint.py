"""panel_paint.py - the print on Roadcasez's black panels, one picture per page (3 x screen pixels).

    python tools/panel_paint.py          writes tools/chassis/print_<page>.png, tabs_<page>_<off|on>.png

White ink on black: the Greasy.wtf mark (gc_mark.stamp, never the name in a font), the ROADCASEZ name in thin, widely spaced
capitals in the middle of the covering; a title tab at the corner of every Q-Link column's panel (its colour says which sound maker it works on), a ring of
scale marks round every knob, the names, and in the spare column of a page two or three short lines under its picture.
Original lettering and drawings; no maker's marks but our own.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gc_mark  # noqa: E402
import panel  # noqa: E402
import panel_geom as G  # noqa: E402

S = 3
OUT = G.CHASSIS


def font(size, kind="semi"):
    name = {"semi": "BarlowSemiCondensed-SemiBold.ttf", "medium": "BarlowSemiCondensed-Medium.ttf",
            "black": "TitilliumWeb-Black.ttf", "bold": "TitilliumWeb-Bold.ttf", "italic": "Barlow-BlackItalic.ttf"}[kind]
    return ImageFont.truetype(os.path.join(HERE, "fonts", name), int(round(size * S)))


def width(s, size, track=0.0, kind="semi"):
    f = font(size, kind)
    return sum(f.getlength(c) for c in s) / S + track * (len(s) - 1) if track else f.getlength(s) / S


def text(d, x, y, s, size, fill=G.INK, anchor="lm", track=0.0, kind="semi"):
    """Text at screen pixel x, y. Returns its width in screen pixels."""
    f = font(size, kind)
    if not track:
        d.text((x * S, y * S), s, font=f, fill=fill, anchor=anchor)
        return f.getlength(s) / S
    w = width(s, size, track, kind)
    cx = x - w / 2.0 if anchor[0] == "m" else x - w if anchor[0] == "r" else x
    for c in s:
        d.text((cx * S, y * S), c, font=f, fill=fill, anchor="l" + anchor[1])
        cx += f.getlength(c) / S + track
    return w


def wrap(s, size, room, track, kind):
    lines, line = [], ""
    for word in s.split():
        t = (line + " " + word).strip()
        if line and width(t, size, track, kind) > room:
            lines.append(line)
            line = word
        else:
            line = t
    return lines + [line]


def frame(d, box, title, tint=G.GRAPHITE, ink=G.TAB_TEXT):
    """The title tab in the top left corner of a column's panel (the panel itself is modelled)."""
    x0, y0, x1, y1 = box
    w = width(title, 19, 1.8)
    assert x0 + w + 30 < x1, "tab too wide: " + title
    a, b, c, e = [int(q * S) for q in (x0, y0, x0 + w + 30, y0 + G.TAB_H)]
    d.rounded_rectangle([a, b, c, e], radius=9 * S, fill=tint)
    d.rectangle([a, b, c, b + 12 * S], fill=tint)                             # round only where it does not meet the panel's edge
    d.rectangle([a, b, a + 12 * S, e], fill=tint)
    text(d, x0 + 15, y0 + G.TAB_H / 2.0 + 0.5, title, 19, ink, "lm", 1.8)
    return w + 30


def scale(d, x, y, bipolar, steps=0):
    """Scale marks round a knob: eleven (the ends and the middle longer), or one per choice of a short list. A knob
    that goes both ways has its zero in red."""
    r = G.KNOB[0] * G.PPU
    n = steps if 2 <= steps <= 12 else 11
    for i in range(n):
        a = math.radians(-G.SWEEP / 2.0 + G.SWEEP * i / (n - 1))
        major = i in (0, n - 1) or (n % 2 == 1 and i == n // 2) or 2 <= steps <= 12
        centre = bipolar and n % 2 == 1 and i == n // 2
        p = [(x + q * math.sin(a), y - q * math.cos(a)) for q in (r + 5, r + (13.5 if centre else 12 if major else 9.5))]
        d.line([(p[0][0] * S, p[0][1] * S), (p[1][0] * S, p[1][1] * S)], fill=G.ACCENT if centre else G.INK if major else G.SOFT,
               width=int((3.4 if centre else 2.2 if major else 1.5) * S))


def ground():
    """Black everywhere, with the faintest cloud and speck so it is not a computer's fill."""
    rng = np.random.default_rng(80)
    h, w = G.H * S, G.W * S
    cloud = Image.fromarray((rng.random((h // 120 + 2, w // 120 + 2)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    speck = Image.fromarray((rng.random((h // 2, w // 2)) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR).filter(ImageFilter.GaussianBlur(0.8))
    v = (np.asarray(cloud, np.float32) - 127) * 0.008 + (np.asarray(speck, np.float32) - 127) * 0.014
    im = np.empty((h, w, 3), np.float32)
    im[:] = G.COVER
    for x0, y0, x1, y1 in list(G.HEADS) + [(40, G.COL_TOP - 4, G.W - 40, G.COL_BOT + 4)]:
        im[int(y0 * S):int(y1 * S), int(x0 * S):int(x1 * S)] = G.FACE
    return Image.fromarray(np.clip(im + v[..., None], 0, 255).astype(np.uint8))


def header(im, d, page):
    y = G.HEADER_Y
    gc_mark.stamp(im, 58 * S, int((y - 92 / gc_mark.ASPECT / 2) * S), 92 * S, G.INK)
    d.line([164 * S, (y - 13) * S, 164 * S, (y + 13) * S], fill=G.RULE, width=int(1.4 * S))
    end = 178 + text(d, 178, y + 0.5, G.SUBTITLE[page], 22, G.NOTE, "lm", 0.4, "medium")
    assert end < G.HEADS[0][2] - 10, "description too long on " + page
    mid, room = (G.HEADS[0][2] + G.HEADS[1][0]) / 2.0, G.HEADS[1][0] - G.HEADS[0][2]
    w = text(d, mid, y + 0.5, "ROADCASEZ", 34, G.INK, "mm", 14.0, "medium")
    assert w < room - 30
    w = text(d, lamp_x(0) - 26, y + 0.5, page, 23, G.INK, "rm", 3.2)
    assert lamp_x(0) - 26 - w > G.HEADS[1][0] + 10


def lamp_x(n):
    return G.W - 72 - G.LAMP_PITCH * (len(G.LAMPS) - 1 - n)


def paint(page, black):
    im = black.copy()
    d = ImageDraw.Draw(im)
    header(im, d, page)
    for caption, box, _ in G.columns(page):
        tint, ink, _ = G.JOB[G.job(page, caption)]
        frame(d, box, caption, tint, ink)
    if page == "PLAY":
        w = frame(d, G.LIVE_FRAME, "OPEN CASE")
        x1 = G.LIVE_FRAME[2] - 14
        assert x1 - text(d, x1, G.LIVE_FRAME[1] + 11, G.LEGEND, 22, G.NOTE, "rm", 0.2, "medium") > G.LIVE_FRAME[0] + w + 14
    for i, cell, name, caption in G.cells(page):
        p = G.parts(cell)
        par = panel.params[i]
        steps = len(par[7]) if par[6] == "choice" else par[4] - par[3] + 1 if par[6] == "int" else 0      # one mark per choice or whole step
        if par[0] not in G.ROCKERS:
            scale(d, p["knob"][0], p["knob"][1], par[3] == -par[4], steps)
        assert p["name"][0] + text(d, p["name"][0], p["name"][1], name, 22, G.INK, "lm", 1.4) <= cell[2] - 2, "name too wide: %s on %s" % (name, page)
        for k, kind in enumerate(reversed(G.DOTS.get((page, par[0]), ()))):
            cx, cy, q = p["window"][2] - 6 - 17 * k, p["name"][1], 6.0
            d.ellipse([(cx - q) * S, (cy - q) * S, (cx + q) * S, (cy + q) * S], fill={"crystal": (96, 184, 236), "magnet": (222, 100, 34), "reed": (226, 168, 44), "ivory": (252, 248, 236)}[kind],
                      outline=G.DARK, width=int(1.5 * S))
    n = G.note(page)
    if n:
        frame(d, n["frame"], n["title"])
        y = n["y"]
        for k, para in enumerate(n["paragraphs"]):
            y += G.NOTE_GAP if k else 0
            for line in wrap(para, G.NOTE_SIZE, n["room"], 0.1, "medium"):
                text(d, n["x"], y, line, G.NOTE_SIZE, G.NOTE, "lm", 0.1, "medium")
                y += G.NOTE_PITCH
        assert y - G.NOTE_PITCH + 12 < G.COL_BOT - 6, "notes too long on %s: %d" % (page, y)
    im.save(os.path.join(OUT, G.plate(page, "print")))


# ---- the rocker tablets' lettering, drawn where the tablets' faces are on the screen ------------------------------------
TABLET_INK = (20, 19, 21)
SHIFT = {"off": -1.5, "on": 2.0}                  # the face tips over: its lettering moves with it


def tablet_print(page, state):
    boxes = G.tablets(page) + [(None, G.rocker(q)) for i, q, _, _ in G.cells(page) if panel.params[i][0] in G.ROCKERS]
    if not boxes:
        return
    im = Image.new("RGB", (G.W * S, G.H * S), G.IVORY)
    d = ImageDraw.Draw(im)
    dy = SHIFT[state]
    for pid, (x0, y0, x1, y1) in boxes:
        if pid is None:
            continue
        name, cx = panel.params[panel.ID[pid]][1], (x0 + x1) / 2.0
        if page == "PLAY":
            words = name.split() if name != "4 Foot" else [name]
            size, lead, cy = 23, 21, (y0 + 10 + y1) / 2.0 - 1 + dy
            for k, word in enumerate(words):
                assert width(word, size) < x1 - x0 - 8, "tablet lettering too wide: " + word
                text(d, cx, cy + lead * (k - (len(words) - 1) / 2.0), word, size, TABLET_INK, "mm")
        else:
            text(d, cx, (y0 + 16 + y1) / 2.0 + dy, name.upper(), 34, TABLET_INK, "mm", 3.0)
    im.save(os.path.join(OUT, "tabs_%s_%s.png" % (page.lower(), state)))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    black = ground()
    for page in G.PAGES:
        paint(page, black)
        for state in ("off", "on"):
            tablet_print(page, state)
    print("print: %d pages" % len(G.PAGES))
