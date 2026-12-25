"""panel_geom.py - where everything sits on Roadcasez's eleven pages, in final screen pixels (1280 x 628).

The print painter (panel_paint.py), the Blender bakes (render_plates.py), the engine's touch map (panel.py) and the skin
(make_skin.py) all read this one file, so the art, the hardware and the touch areas cannot drift apart.

The bake's camera is orthographic and tilted TILT degrees, so a rectangle on the panel stays a rectangle on the screen
and a point of the panel's top lands exactly where it is written here. Only things that stand up shift upwards, by
height * sin(TILT) * PPU pixels.

The instrument, since 0.2.0: the front of a late-70s electric stage grand. Black pebbled covering, smooth black panels let
into it with white lettering, one broad band of brushed aluminium right across the case, and under it the 88 keys, on every
page; draw latches over the band at both ends. Black knobs with spun aluminium tops, dark glass read-outs. Four colours have
a job everywhere: ice blue is the crystal pickups, copper the
magnet pickups, brass gold the reeds, ivory the tabs. PLAY looks into the open case: a graphite harp with 61 strings,
crystals along the bridge, copper coils across the strings, dampers, leather hammers; steel reeds on a walnut board; and
eight rocker tablets. Same route as the other panels of the family (handbook references/synth-panel.md).
"""
import math
import os

import panel

W, H = 1280, 628
PPU = 100.0
TILT = 15.0
CT = math.cos(math.radians(TILT))    # a circle on the panel is this much flatter on the screen
PANEL_Z = 0.42                    # top of the panel over the chassis
CHEEK = 36                        # the case's side, in screen pixels, its aluminium edge included
KNOB = (0.33, 0.35)               # skirt radius and height, in units (1 unit = PPU pixels)
CAP = 0.735                       # the top's radius, in skirt radii: the pointer runs across all of it
SWEEP = 270.0                     # a knob's travel in degrees, centred on 12 o'clock

HEADER_Y = 27                     # centre line of the header print
HEADS = ((44, 6, 530, 48), (930, 6, W - 44, 48))       # the two smooth panels in the header; the name stands between them
COL_TOP, COL_BOT = 56, 558        # a column's panel
TAB_H = 26                        # its title tab
ROW0, PITCH, CELL_H = 85, 117, 114
BAND = (564, 585)                 # the aluminium band across the whole case
KEYBED = (585, H)                 # under it, in one line from side to side: a felt strip, the keys, the key slip
FELT_Y = (586, 590)
WHITE_Y, BLACK_Y = (589, 618), (589, 607)       # the keys' tops, back to front; a white key's front lip shows under it
WHITE_W, WHITE_X0, BLACK_W = 23, 42, 13         # 52 white keys, whole pixels
FIRST_NOTE, NOTES88 = 21, 88
WIN_H = 42                        # a read-out's glass

# ---- the colours every tool shares (RGB) -----------------------------------------------------------------------------
COVER = (22, 22, 24)              # the pebbled covering
FACE = (23, 24, 26)               # the smooth panels let into it
INK = (240, 239, 234)             # print
SOFT = (150, 151, 153)            # small scale marks
NOTE = (214, 213, 209)            # notes, the page's description
RULE = (120, 121, 124)            # thin lines
DARK = (14, 14, 16)               # an edge round a pale thing
GRAPHITE = (74, 76, 82)           # a title tab with no colour of its own
TAB_TEXT = (244, 243, 238)
WARM = (246, 243, 235)            # live text on dark glass
ACCENT = (238, 62, 44)            # the focus outline; the zero of a knob that goes both ways
CRYSTAL, MAGNET, REED, IVORY = (126, 200, 240), (226, 124, 58), (222, 176, 74), (240, 232, 210)
# title tab, its lettering, the read-outs' text
JOB = {
    "crystal": ((134, 198, 232), (12, 26, 38), (196, 230, 250)),
    "magnet": ((184, 88, 34), (255, 246, 236), (255, 206, 164)),
    "reed": ((206, 160, 62), (30, 20, 4), (252, 224, 150)),
    "ivory": ((244, 238, 220), (24, 22, 22), (250, 244, 224)),
    None: (GRAPHITE, TAB_TEXT, WARM),
}
JOB_OF = {"CRYSTAL": "crystal", "MAGNET": "magnet", "PLUCK": "reed", "SENSOR": "reed", "STOP": "reed",
          "VOICE": "ivory", "MORE": "ivory", ("TABS", "TONE"): "ivory", ("TABS", "KEYS"): "ivory"}
CELL_JOB = {"reeds": "reed", "tabs": "ivory", "rzone": "reed", "tzone": "ivory"}      # a cell with a colour in a neutral column
DOTS = {("PLAY", "pickup"): ("crystal", "magnet"), ("PLAY", "reeds"): ("reed",), ("PLAY", "tabs"): ("ivory",),
        ("KEYS", "rzone"): ("reed",), ("KEYS", "tzone"): ("ivory",)}      # small printed dots after a name
LAMPS = ("crystal", "magnet", "reed", "ivory")        # the four small lamps in the header: which sound makers a page works on
LIT = {"PLAY": "1111", "HAMMER": "1100", "STRINGS": "1100", "PICKUP": "1100", "REEDS": "0010", "TABS": "0001", "PEDALS": "1110"}
LAMP_R, LAMP_PITCH = 7.0, 24


def job(page, caption, pid=None):
    return CELL_JOB.get(pid) or JOB_OF.get((page, caption)) or JOB_OF.get(caption)


def columns_x(page):
    """(x of the first column, column width, gap)."""
    return (728, 250, 8) if page == "PLAY" else (44, 292, 8)


def cell_rect(page, c, r):
    x0, w, gap = columns_x(page)
    x = x0 + (w + gap) * c
    return (x + 5, ROW0 + PITCH * r, x + w - 5, ROW0 + PITCH * r + CELL_H)


def parts(cell):
    """Where a cell's parts are: knob centre on the panel, the name's left-middle point, the read-out's glass."""
    x0, y0, x1, y1 = cell
    return dict(knob=(x0 + 50, y0 + 60), name=(x0 + 104, y0 + 31), window=(x0 + 100, y0 + 51, x1 - 9, y0 + 51 + WIN_H))


ROCKERS = {"sost", "rpedal"}              # on / off beside knobs: a small ivory rocker where the knob would be


def rocker(cell):
    x, y = parts(cell)["knob"]
    return (x - 27, y - 37, x + 27, y + 37)


# ---- PLAY's left side: the open case ---------------------------------------------------------------------------------
LIVE_FRAME = (44, COL_TOP, 720, COL_BOT)
WELL = (54, 90, 710, 482)                # inside the case
PAD = (panel.PAD_X, 94, panel.PAD_W, 384)     # the touch strip: x0, y0, width, height
KEYS = panel.key_edges()
GLOWS = 9                                 # pictures of the pickups' glow, crystal to magnet
FADES = 5                                 # pictures of the PICKUP page's model, crystal to magnet
CRYSTAL_H = 13                            # a crystal's length along its string
COIL = (258, 284)                         # the magnet pickups' coils, outer edge to outer edge
COIL_CUT = (248, 296)                     # what their glow picture covers
DAMPERS = 54                              # keys with a damper: none over the top strings
DAMPER = (299, 319)                       # a damper's head, top and bottom
DAMPER_CUT = (288, 322)                   # the dampers' own picture, from the first key to the last that has one
HAMMER = (324, 354)                       # a hammer's head
SHANK = 363                               # its shank ends under the plate here
AGRAFFE = 367
PINS = (377, 385, 393)                    # three staggered rows of tuning pins
PIN_BLOCK = (370, 400)
CLAMP = (404, 419)                        # the gold rail that clamps the reeds
REED_TIP = (464, 442)                     # where a reed ends: longest, shortest
PAD_LEN = 11
CUT_BOTTOM = 479                          # a key's picture ends here
TABLETS_Y = (490, 553)
TABLET_IDS = ["t%d" % k for k in range(1, 9)]
LEGEND = "Tap or slide on the strings. Further away is harder."


def bridge(k):
    """the crystals' middle at key k: short strings on the right"""
    return 113 + 121 * (k / (panel.NKEY - 1.0)) ** 1.10


def key_mid(k):
    return (KEYS[k][0] + KEYS[k][1]) / 2.0


def key_top(k):
    """where a key's own picture starts: under its crystal's glow"""
    return int(bridge(k)) + 17


def reed_tip(k):
    a, b = REED_TIP
    return a + (b - a) * (k / (panel.NKEY - 1.0)) ** 0.9


def sections():
    """(first key, last key) of every section"""
    out, k = [], 0
    for n in panel.SECTIONS:
        out.append((k, k + n - 1))
        k += n
    return out


def bars():
    """the harp's bars between the sections: their middles"""
    return [(KEYS[a[1]][1] + KEYS[b[0]][0]) / 2.0 for a, b in zip(sections(), sections()[1:])]


def piano():
    """The 88 keys of the case: [(MIDI note, is it black, left, right)], whole pixels, white keys first."""
    white, black, n = [], [], 0
    for note in range(FIRST_NOTE, FIRST_NOTE + NOTES88):
        x = WHITE_X0 + WHITE_W * n
        if note % 12 in (1, 3, 6, 8, 10):
            lean = {1: -2, 3: 2, 6: -3, 8: 0, 10: 3}[note % 12]           # a real keyboard's black keys do not sit on the gaps' middles
            a = x - BLACK_W // 2 + lean
            black.append((note, True, a, a + BLACK_W))
        else:
            white.append((note, False, x, x + WHITE_W))
            n += 1
    assert n == 52
    return white + black


def crystal_cut(s):
    """the box of section s's crystals and their glow"""
    a, b = sections()[s]
    return (KEYS[a][0] - 4, int(bridge(a)) - 16, KEYS[b][1] + 4, int(bridge(b)) + 18)


def tablets(page):
    """[(parameter id, rectangle)] of a page's big rocker tablets: rail lamp and tablet together, the whole touch area"""
    if page == "PLAY":
        x0, w, gap = 56, 75, 7.43
        return [(p, (int(round(x0 + (w + gap) * k)), TABLETS_Y[0], int(round(x0 + (w + gap) * k)) + w, TABLETS_Y[1])) for k, p in enumerate(TABLET_IDS)]
    if page == "TABS":
        out = []
        for _, _, col in columns(page)[:2]:
            for i, (a, b, c, d) in col:
                out.append((panel.params[i][0], (a + 10, b + 8, c - 10, d - 8)))
        return out
    return []


# ---- what is on each page -------------------------------------------------------------------------------------------
PAGES = [t[0] for t in panel.TABS]
SUBTITLE = {
    "PLAY": "electric stage grand, reeds and tabs",
    "HAMMER": "hammers, your touch, their noises",
    "STRINGS": "six harps, their ring and the bass",
    "PICKUP": "what listens to the strings",
    "REEDS": "steel reeds plucked by sticky pads",
    "TABS": "a transistor piano with eight tabs",
    "PEDALS": "pedals, dampers and open strings",
    "KEYS": "tuning, split, hands and the screen",
    "AMP": "preamp, amplifier and old tape",
    "MOTION": "tremolo, chorus and phaser",
    "SPACE": "echo, room and output",
}
# The spare column: (title, the picture's name, paragraphs). The pictures are tools/render_pictures.py's.
NOTES = {
    "PICKUP": ("TWO WAYS TO HEAR", "pickup", ["Crystals feel the bridge: bright and glassy.", "Magnets see the steel swing: warm, and they growl up close."]),
    "REEDS": ("ONE REED", "reed", ["A sticky pad lifts the reed until it lets go.", "The plate, or a coil, hears it swing."]),
    "PEDALS": ("UNDER YOUR FEET", "pedals", ["Sustain reads half pedals.", "CC 64, 66 and 67 work too.", "Open strings answer when it is down."]),
    "AMP": ("THE CABINET", "amp", ["Direct is the clean line out of the preamp.", "Low Growl dirties only the bass."]),
    "MOTION": ("LAMP AND CELL", "lamp", ["Lamp is the old way: a bulb fades, a light cell turns the sound down.", "Sync locks the speed to the song."]),
    "SPACE": ("ON STAGE", "stage", ["Echo comes before the room.", "Room Air keeps the top of the tail open."]),
}
NOTE_SIZE, NOTE_PITCH, NOTE_GAP = 24, 30, 11
PICTURE_H = 272                    # a picture's height; it is as wide as its column allows

# A cell's printed name drops its column's own word. PREFIX is tried in order; NAMES overrides by parameter id.
PREFIX = ("Echo ", "Room ", "Chorus ", "Tremolo ", "Phaser ", "Reed ", "Tab ")
NAMES = {"pnoise": "PEDAL NOISE", "rtouch": "TOUCH", "rpedal": "PEDAL", "rwear": "WEAR", "roct": "OCTAVE", "tdepth": "TREMOLO", "tbass": "BASS",
         "tbright": "TONE", "rstop": "RELEASE", "rring": "RING", "ttouch": "TOUCH"}
AMOUNT = {("MOTION", "tdepth"): "DEPTH", ("MOTION", "cmix"): "AMOUNT", ("MOTION", "pmix"): "AMOUNT", ("SPACE", "emix"): "AMOUNT",
          ("SPACE", "rmix"): "AMOUNT", ("REEDS", "reeds"): "AMOUNT", ("TABS", "tabs"): "AMOUNT"}


def short(page, i):
    pid, name = panel.params[i][:2]
    if (page, pid) in AMOUNT:
        return AMOUNT[page, pid]
    if pid in NAMES:
        return NAMES[pid]
    for pre in PREFIX:
        if name.startswith(pre) and len(name) > len(pre):
            name = name[len(pre):]
            break
    return name.upper()


def columns(page):
    """[(caption, frame rectangle, [(parameter index, cell rectangle)])] for a page's Q-Link columns."""
    x0, w, gap = columns_x(page)
    out = []
    for c, (caption, ids) in enumerate(panel.pages[page]):
        x = x0 + (w + gap) * c
        out.append((caption, (x, COL_TOP, x + w, COL_BOT), [(i, cell_rect(page, c, r)) for r, i in enumerate(ids)]))
    return out


def cells(page):
    """Every cell of a page that has a read-out: (parameter index, cell rectangle, printed name, its column's caption)."""
    big = {p for p, _ in tablets(page)}
    return [(i, q, short(page, i), caption) for caption, _, col in columns(page) for i, q in col if panel.params[i][0] not in big]


def note(page):
    """None, or dict(frame, title, art, picture = the picture's rectangle, x, y = the first line's middle, room, paragraphs)"""
    if page not in NOTES:
        return None
    x0, w, gap = columns_x(page)
    c = len(panel.pages[page])
    assert c == 3, "the picture goes in the fourth column"
    title, art, paragraphs = NOTES[page]
    x = x0 + (w + gap) * c
    pic = (x + 12, COL_TOP + 36, x + w - 12, COL_TOP + 36 + PICTURE_H)
    return dict(frame=(x, COL_TOP, x + w, COL_BOT), title=title, art=art, picture=pic, x=x + 16, y=pic[3] + 31, room=w - 30, paragraphs=paragraphs)


def plate(page, kind="plate"):
    return "%s_%s.png" % (kind, page.lower())


CHASSIS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chassis")
