"""Roadcasez's skin: the live parts on top of the rendered instrument.

    python tools/make_skin.py build/params.json skins --preview docs/skin-preview

The pages are 3D plates baked once with Blender (tools/panel_paint.py, tools/render_plates.py, tools/render_pictures.py ->
tools/chassis/, checked in). This script needs only Pillow + NumPy and writes skins/ (TUI.json, Q-Links.json, PNGs):

  knobs      the plate holds the knob; one film strip holds its engraved pointer (handbook
             shared/knob_indent_line.py, copied into tools/)
  read-outs  the plate holds the dark glass; the live value is a Label on it, tinted by what the column works on
  the case   PLAY: every key's strings, hammer, reed and pad are one film strip (at rest, swinging at four strengths,
             struck), driven by a display parameter the engine sets; over them one strip with all the dampers, driven by how
             far they are up, and the glow of the pickups, from blue crystals to copper coils, on the Pickup knob
  the keys   PLAY: the case's keyboard; a key goes down for the moment its hammer strikes
  the finger one XYPad over the whole case, with a thin ring; the engine turns its two values into strokes
  tablets    eight two-way tablets are buttons on PLAY; on TABS they are the VOICE and MORE columns themselves
  rockers    Sostenuto and Reed Pedal: a small tablet where a knob would be
  the model  PICKUP's picture follows the Pickup knob

Six function keys, every page in vertical Q-Link columns (top knob = top control); the page lists and the parameter
order come from tools/panel.py, every position from tools/panel_geom.py.
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw

here = Path(__file__).resolve().parent
sdk = Path(os.getenv("MPC_SDK", here.parents[2]))
sys.path.insert(0, str(sdk / "tools"))
from gen_ui import (  # noqa: E402
    Obj, obj, entry, component_definition as comp, action,
    button_data, knob_filmstrip_data, overlay_component, knob_overlay_data, dump_json,
)
import art, gc_mark, panel  # noqa: E402  # gc_mark prints the Greasy.wtf mark via panel_paint.py
import panel_geom as G  # noqa: E402
from knob_indent_line import indent_line_strip  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("params", type=Path)
ap.add_argument("out", type=Path)
ap.add_argument("--preview", type=Path, required=True)
args = ap.parse_args()
for path in (args.out, args.preview):
    path.mkdir(parents=True, exist_ok=True)

P = json.loads(args.params.read_text(encoding="utf-8"))["params"]
assert len(P) == len(panel.params) and all(p["name"] == q[1] for p, q in zip(P, panel.params)), \
    "tools/panel.py and %s disagree" % args.params

ID = panel.ID
CHASSIS = here / "chassis"
PTR = json.loads((CHASSIS / "pointer.json").read_text(encoding="utf-8"))

FOCUS = G.ACCENT
KNOB_BOX = 64                     # the pointer strip's frame: the whole knob is the drag area
POINTER_FRAMES = 101
VALUE_SIZE = 26

# ---- what the previews show in the places the engine fills in while it plays: a chord ringing, one hammer in the air --
CHORD = {2: 3, 14: 4, 21: 3, 25: 5, 28: 4, 33: 2, 40: 1, 48: 5}      # drawn key: picture
SHOW = {ID["h%02d" % n]: CHORD.get(n, 0) / (panel.LEVELS - 1.0) for n in range(panel.NKEY)}
SHOW.update({ID["tapx"]: 0.405, ID["tapy"]: 0.70, ID["lift"]: 0.0})


def handle(i): return "Parameter %d" % i
def rect(*v): return " ".join(str(int(round(x))) for x in v)
def argb(c): return "ff%02x%02x%02x" % tuple(c[:3])
def norm(i): return SHOW.get(i, P[i]["default"])


assets = {}
defs = {"knob overlay": overlay_component("KnobOverlay", knob_overlay_data(False), "ff17181b")}
tabs, links, touch = [], [], []
ACTS = [
    action("Mouse Down", "Q-Link", "Data", ""),
    action("Double Click", "Show Overlay", "Data", "knob overlay"),
    action("Enter Pressed", "Show Overlay", "Data", "knob overlay"),
]


def asset(name, make):
    if name not in assets:
        assets[name] = make()
    return name


def frame_of(name, frames, v):
    im = assets[name]
    h = im.height // frames
    f = min(frames - 1, max(0, int(round(v * (frames - 1)))))
    return im.crop((0, f * h, im.width, (f + 1) * h))


def shown(i):
    """Preview only: what the MPC's value label shows. That is the engine's value text alone; the MPC does not add
    the parameter's unit field (SDK docs/host-contract.md), so a unit has to be in the text itself."""
    return P[i]["display"]


def value_label(col, size, just="left"):
    return obj(
        ("version", 1),
        ("textStyle", obj(
            ("version", 1),
            ("font", obj(("version", 1), ("name", "Titillium Web"), ("style", "SemiBold"), ("height", float(size)))),
            ("colour", argb(col)),
            ("justification", just + " verticallyCentred"),
            ("case", "Original"),
        )),
        ("type", "Value"),
        ("handleName", "Data"),
    )


def focus(w, h, col):
    return entry(
        "focus", "Focus",
        obj(("version", 1), ("backgroundColour", "10ffffff"), ("outlineColour", argb(col)),
            ("backgroundInset", 1.0), ("outlineThickness", 2.0)),
        rect(0, 0, w, h), "No", "Show", "WhenFocussed",
    )


def film(file, frames):
    return Obj([("version", 2), ("imageType", "FilmStrip"), ("colour", "0"), ("image", file), ("numFrames", frames), ("handleName", "Data")])


def pointer_strip(paint=(252, 252, 250)):
    """The knob's white line, cut across its spun top and black shoulder, turning in the plate's own tilt. One strip serves every knob: the camera is orthographic."""
    c = KNOB_BOX / 2.0
    return indent_line_strip(
        KNOB_BOX, POINTER_FRAMES, (c, c + PTR["dy"]), (PTR["rx"], 0), (0, -PTR["ry"]),
        sweep=G.SWEEP, rho=(0.38, 0.95), width=0.175, depth=1.3, paint=paint,
    )


def live_text(x, y, w, h, s, size, col):
    """Preview only: roughly what the MPC's own value label will show."""
    ImageDraw.Draw(fg).text((x, y + h / 2.0), s, font=art.font(int(round(size * 0.72)), "bold"), fill=col, anchor="lm")


def cell(i, q, caption):
    """One knob (or small rocker) with its live value: the whole cell selects its Q-Link column, the control's own box works it."""
    x0, y0, x1, y1 = q
    w, h = x1 - x0, y1 - y0
    p = G.parts(q)
    kx, ky = p["knob"]
    wx0, wy0, wx1, wy1 = p["window"]
    page, pid = panel.TABS[len(tabs)][0], panel.params[i][0]
    kind = G.job(page, caption, pid)
    warm = G.JOB[kind][2]
    text_w = wx1 - wx0 - 12
    if pid in G.ROCKERS:
        a, b, c, d = G.rocker(q)
        on, off, m = tablet_art(page, pid)
        box = (a - m, b - m, c - a + 2 * m, d - b + 2 * m)
        key = "rocker " + pid
        control = entry("rocker", "Button", button_data(on, off, 1, 1), rect(box[0] - x0, box[1] - y0, box[2], box[3]), "No", "Show", "Always")
        picture = assets[on if norm(i) > 0.5 else off].convert("RGBA")
    else:
        file = asset("pointer.png", pointer_strip)
        box = (kx - KNOB_BOX / 2, ky - KNOB_BOX / 2, KNOB_BOX, KNOB_BOX)
        key = "cell %d %s" % (w, kind or "plain")
        control = entry("knob", "Knob", knob_filmstrip_data(file, POINTER_FRAMES), rect(box[0] - x0, box[1] - y0, box[2], box[3]), "No", "Show", "Always")
        picture = frame_of(file, POINTER_FRAMES, norm(i))
    if key not in defs:
        defs[key] = comp(
            ACTS,
            [focus(w, h, FOCUS), control,
             entry("value", "Label", value_label(warm, VALUE_SIZE), rect(wx0 - x0 + 9, wy0 - y0, text_w, wy1 - wy0), "No", "Show", "Always")],
            "00000000",
        )
    kids.append(entry(P[i]["name"], key, obj(("version", 1), ("handleName", "Data")),
                      rect(x0, y0, w, h), "Yes", "Hide", "Always", remap=[("Data", handle(i))]))
    touch.append((len(tabs), P[i]["name"], x0, y0, w, h))
    for s in [shown(i)] + list(P[i]["choices"]):
        assert art.font(int(round(VALUE_SIZE * 0.72)), "bold").getlength(s) <= text_w, "value too wide: %s" % s
    live_text(wx0 + 9, wy0, text_w, wy1 - wy0, shown(i), VALUE_SIZE, warm)
    fg.alpha_composite(picture, (int(box[0]), int(box[1])))


def tablet_art(page, pid):
    """(on picture, off picture, how far they reach past the tablet). Off, the page's plate shows the tablet: the button
    itself is clear, which halves what the tablets take in memory."""
    file = "tab_%s_%s_on.png" % (page.lower(), pid)
    asset(file, lambda: Image.open(CHASSIS / file).convert("RGB"))
    return file, asset("hit_area.png", lambda: Image.new("RGBA", (8, 8))), 5 if page == "TABS" else 4 if page != "PLAY" else 3


def big_tablet(i, q):
    """TABS: the tablet is the control of its Q-Link"""
    x0, y0, x1, y1 = q
    pid = panel.params[i][0]
    a, b, c, d = dict(G.tablets("TABS"))[pid]
    on, off, m = tablet_art("TABS", pid)
    key = "tablet " + pid
    defs[key] = comp(ACTS, [entry("tablet", "Button", button_data(on, off, 1, 1), rect(a - m - x0, b - m - y0, c - a + 2 * m, d - b + 2 * m), "No", "Show", "Always"),
                            focus(x1 - x0, y1 - y0, FOCUS)], "00000000")
    kids.append(entry(P[i]["name"], key, obj(("version", 1), ("handleName", "Data")), rect(x0, y0, x1 - x0, y1 - y0), "Yes", "Hide", "Always", remap=[("Data", handle(i))]))
    touch.append((len(tabs), P[i]["name"], x0, y0, x1 - x0, y1 - y0))
    if norm(i) > 0.5:
        fg.paste(assets[on].convert("RGBA"), (a - m, b - m))


def strip_image(name, file, frames, i, x, y):
    """a film strip that only shows a parameter"""
    im = assets[file]
    kids.append(entry(name, "Image", film(file, frames), rect(x, y, im.width, im.height // frames), "No", "Hide", "Always", remap=[("Data", handle(i))]))
    fg.alpha_composite(frame_of(file, frames, norm(i)).convert("RGBA"), (x, y))


def open_case():
    pick = ID["pickup"]
    for s in range(len(panel.SECTIONS)):                      # the crystals first: a key's picture starts under their glow
        file = "crystals_%d.png" % s
        assets[file] = Image.open(CHASSIS / file).convert("RGB")
        strip_image("crystals %d" % (s + 1), file, G.GLOWS, pick, *G.crystal_cut(s)[:2])
    sheet = Image.open(CHASSIS / "keys.png").convert("RGB")
    cw, ch = sheet.width // panel.NKEY, sheet.height // panel.LEVELS
    for k, (x0, x1) in enumerate(G.KEYS):
        y0 = G.key_top(k)
        w, h = x1 - x0, G.CUT_BOTTOM - y0
        strip = Image.new("RGB", (w, h * panel.LEVELS))
        for lv in range(panel.LEVELS):
            strip.paste(sheet.crop((k * cw, lv * ch, k * cw + w, lv * ch + h)), (0, lv * h))
        file = "key_%02d.png" % k
        assets[file] = strip
        strip_image("hammer %d" % (k + 1), file, panel.LEVELS, ID["h%02d" % k], x0, y0)
    assets["dampers.png"] = Image.open(CHASSIS / "dampers.png").convert("RGB")
    strip_image("dampers", "dampers.png", 5, ID["lift"], G.KEYS[0][0], G.DAMPER_CUT[0])
    assets["coils.png"] = Image.open(CHASSIS / "coils.png").convert("RGBA")
    strip_image("coils", "coils.png", G.GLOWS, pick, G.KEYS[0][0] - 2, G.COIL_CUT[0])
    row = Image.open(CHASSIS / "piano.png").convert("RGBA")       # the case's own keys: down for the moment a hammer strikes
    for n, (note, _, x0, x1) in enumerate(G.piano()):
        k = note - panel.LOW
        if 0 <= k < panel.NKEY:
            pic = row.crop((n * G.WHITE_W, 0, n * G.WHITE_W + x1 - x0, row.height))
            box = pic.getchannel("A").getbbox()
            pic = pic.crop(box)
            strip = Image.new("RGBA", (pic.width, pic.height * panel.LEVELS))
            strip.paste(pic, (0, pic.height * (panel.LEVELS - 1)))
            file = "piano_%02d.png" % k
            assets[file] = strip
            strip_image("piano key %d" % (k + 1), file, panel.LEVELS, ID["h%02d" % k], x0 + box[0], G.WHITE_Y[0] + box[1])
    x, y, w, h = G.PAD
    im = assets[asset("finger.png", art.finger)]
    ix, iy = ID["tapx"], ID["tapy"]
    kids.append(entry("play the strings", "XYPad", obj(("version", 1), ("xPositionHandle", handle(ix)), ("yPositionHandle", handle(iy)), ("image", "finger.png")),
                      rect(x, y, w, h), "No", "Show", "Always"))
    touch.append((len(tabs), "play the strings", x, y, w, h))
    px, py = x + norm(ix) * w - im.width / 2.0, y + (1 - norm(iy)) * h - im.height / 2.0
    fg.alpha_composite(im, (int(round(px)), int(round(py))))
    for pid, (x0, y0, x1, y1) in G.tablets("PLAY"):
        i = ID[pid]
        on, off, m = tablet_art("PLAY", pid)
        kids.append(entry("tablet " + P[i]["name"], "Button", button_data(on, off, 1, 1), rect(x0 - m, y0 - m, x1 - x0 + 2 * m, y1 - y0 + 2 * m), "No", "Show", "Always", remap=[("Data", handle(i))]))
        touch.append((len(tabs), "tablet " + pid, x0 - m, y0 - m, x1 - x0 + 2 * m, y1 - y0 + 2 * m))
        if norm(i) > 0.5:
            fg.paste(assets[on].convert("RGBA"), (x0 - m, y0 - m))


# ---- page plumbing -------------------------------------------------------------------------------------------
def begin(name):
    global bg, fg, kids
    bg = Image.open(CHASSIS / G.plate(name)).convert("RGBA")
    assert bg.size == (G.W, G.H)
    fg = Image.new("RGBA", bg.size)
    kids = []


def qmap(groups):
    q = {13 + c - 4 * r: v for c, col in enumerate(groups) for r, v in enumerate(col)}
    return Obj(("Q-Link %d" % n, q.get(n, -1)) for n in range(1, 17))


def finish(name, groups, boxes):
    num = len(tabs)
    _, key, sub = panel.TABS[num]
    assert panel.TABS[num][0] == name
    file = "page_%d.png" % num
    assets[file] = bg.convert("RGB")
    tabs.append(obj(
        ("version", 1),
        ("tabName", name),
        ("fnKeyIndex", key),
        ("fnKeySubIndex", sub),
        ("componentDefinition", comp([], kids, argb(G.FACE), bg_image=file)),
        ("qlinkBoundsData", boxes),
    ))
    links.append(obj(("Tab", key + 1), ("SubTab", sub + 1), ("Bank Direction", "Column"), ("Q-Links", qmap(groups))))
    im = bg.copy()
    im.alpha_composite(fg)
    im.convert("RGB").save(args.preview / ("%d-%s.png" % (num + 1, name)))
    d = ImageDraw.Draw(im)
    for b in boxes:
        x, y, w, h = map(int, b.split())
        d.rounded_rectangle((x, y, x + w, y + h), 6, outline=(220, 60, 30), width=2)
    im.convert("RGB").save(args.preview / ("%d-%s (Q-Link frames).png" % (num + 1, name)))


def build_page(name):
    begin(name)
    if name == "PLAY":
        open_case()
    if name == "PICKUP":
        assets["listen.png"] = Image.open(CHASSIS / "listen.png").convert("RGB")
        strip_image("crystal and coil", "listen.png", G.FADES, ID["pickup"], *G.note(name)["picture"][:2])
    groups, boxes = [], []
    for caption, (fx0, fy0, fx1, fy1), col in G.columns(name):
        for i, q in col:
            if name == "TABS" and panel.params[i][0] in G.TABLET_IDS:
                big_tablet(i, q)
            else:
                cell(i, q, caption)
        groups.append([i for i, _ in col])
        boxes.append(rect(fx0 + 3, G.ROW0 - 3, fx1 - fx0 - 6, G.PITCH * (len(col) - 1) + G.CELL_H + 6))
    finish(name, groups, boxes)


for name in G.PAGES:
    build_page(name)
art.tile_art().save(args.params.parent / "tile_art.png")

# The 16 knobs in the MPC's Program mode: PLAY's two columns as they stand, then touch and pickups, then the end of the chain.
PROGRAM_MODE = [[panel.params[i][0] for i in ids] for _, ids in panel.pages["PLAY"]] + [["dyn", "bright", "close", "release"], ["treble", "drive", "emix", "volume"]]

# ---- checks ---------------------------------------------------------------------------------------------------
for a in range(len(touch)):
    for b in range(a + 1, len(touch)):
        ta, na, ax, ay, aw, ah = touch[a]
        tb, nb, bx, by, bw, bh = touch[b]
        if ta == tb and ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
            sys.exit("touch areas overlap on page %d: %s / %s" % (ta + 1, na, nb))
placed = {n for _, n, *_ in touch}
assert "play the strings" in placed
missing = [p[1] for p in panel.params[:panel.SOUND] if p[1] not in placed]
assert not missing, "not on any page: %s" % missing
assert len(tabs) == len(panel.TABS)

total = 0
for name, im in assets.items():
    im.save(args.out / name, optimize=True)
    if not name.startswith("page_"):
        total += im.width * im.height * 4
        if not name.startswith(("key_", "tab_", "piano_")):
            print("  %-16s %4d x %-6d %5.2f MB" % (name, im.width, im.height, im.width * im.height * 4 / 1e6))
print("skin: %d images, film strips and pictures unpack to %.1f MB (pages %.1f MB)" %
      (len(assets), total / 1e6, len(tabs) * G.W * G.H * 4 / 1e6))

strings = [obj(("key", handle(p["index"])), ("value", p["choices"]))
           for p in P if p["choices"] and panel.params[p["index"]][6] == "choice"]
info = obj(("version", 1), ("type", "CompleteDescription"))
tui = obj(
    ("version", 1),
    ("componentDefinitions", obj(
        ("version", 2),
        ("importFiles", []),
        ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs.items()]),
    )),
    ("replacementStrings", strings),
    ("info", info),
    ("tabs", tabs),
)
q = obj(
    ("version", 4),
    ("info", info),
    ("Screen Mode Q-Links", obj(("version", 4), ("map", links))),
    ("Program Mode Q-Links", qmap([[ID[k] for k in col] for col in PROGRAM_MODE])),
)
for fn, data in (("TUI", obj(("pageData", tui))), ("Q-Links", q)):
    (args.out / (fn + ".json")).write_text(dump_json(data) + "\n", encoding="utf-8")
