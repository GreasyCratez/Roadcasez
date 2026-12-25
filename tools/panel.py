"""One ordered contract for Roadcasez: the parameter list (order and ids are permanent once released), the page and Q-Link
column of each parameter, and src/rd_params.h for the engine. tools/make_skin.py imports it to draw the skin.

    python tools/panel.py        writes src/rd_params.h and refreshes plugin.json
"""
import json, pathlib

VERSION = "0.2.0"
UID = "Rdcz"
DESCRIPTION = ("Electric stage grand with three sound makers in one flight case, all modelled, no samples. Real hammers hit real "
               "stiff strings, but there is no soundboard: crystal pickups under the bridge or magnet pickups over the strings hear "
               "them, with one knob from glassy to growling. Beside them, steel reeds plucked by sticky pads, and a transistor piano "
               "with eight tabs. Mix or split them over the keys. Six harps, pickup spot and distance, string mutes and tacks, "
               "sustain with half pedal and open strings, preamp, amps, stereo tremolo, phaser, chorus, echo, lo-fi and room.")
root = pathlib.Path(__file__).resolve().parents[1]

HARPS = ["Stage 88", "Stage 73", "Road 88", "Road 64", "Club Upright", "Long Haul"]
ONOFF = ["Off", "On"]
DAMPERS = ["Real", "All Keys", "None"]
OCTAVES = ["-1 oct", "Normal", "+1 oct"]
ZONES = ["All Keys", "Below Split", "Above Split"]
TEMPERS = ["Equal", "Well", "Meantone", "Pythagoras", "Just"]
ROOTS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
WHEELS = ["Tremolo", "Pickup", "Vibrato", "Reeds", "Tabs", "Mute", "Sustain"]
PRESSES = ["Off", "Vibrato", "Pickup", "Tremolo", "E-Bow", "Lean"]
AMPS = ["Direct", "Twin Combo", "Small Combo", "Bass Cab", "Pocket Radio"]
TREMS = ["Amp", "Stereo", "Lamp", "Harmonic"]
SYNCS = ["Free", "1 bar", "1/2", "1/4", "1/8 D", "1/8", "1/8 T", "1/16"]
CHORUSES = ["Quad", "Ensemble", "Tri", "Swarm", "Vibrato"]
ETIMES = ["1/16", "1/8 T", "1/8", "1/8 D", "1/4", "1/4 D", "1/2", "Slap", "Tape"]
DETAILS = ["Eco", "Normal", "Full"]

pages = {}      # page -> list of columns, each (caption, [parameter indices])
params = []     # (id, name, default, lo, hi, unit, kind, choices, decimals)
slots = []


def page(label):
    global cols
    cols = pages.setdefault(label, [])


def col(caption):
    global slots
    slots = []
    cols.append((caption, slots))


def add(id, name, val, lo=0, hi=100, unit="%", kind="float", choices=None, dec=0):
    slots.append(len(params))
    params.append((id, name, val, lo, hi, unit, kind, choices, dec))


def again(*ids):
    """parameters shown in a second place"""
    for id in ids:
        slots.append(("ref", id))


def both(id, name, val=0):
    add(id, name, val, -100, 100, "")


def choice(id, name, opts, index=0):
    add(id, name, index, 0, len(opts) - 1, "", "choice", opts)


def whole(id, name, val, lo, hi, unit=""):
    add(id, name, val, lo, hi, unit, "int")


# Parameter 0 is the master volume: the MPC nudges parameter 0 on every load. It is drawn on SPACE.
add("volume", "Volume", -6, -40, 6, "dB", dec=1)

page("PLAY")
col("MIX")
add("grand", "Strings", 100)                          # the electric grand
add("pickup", "Pickup", 0)                            # 0 = crystal, 100 = magnet
add("reeds", "Reeds", 0)                              # the reeds with sticky pads
add("tabs", "Tabs", 0)                                # the transistor piano
col("SOUND")
both("hammer", "Hammer")                              # soft .. hard cover on the hammers
add("tdepth", "Tremolo", 0)
add("cmix", "Chorus", 0)
add("rmix", "Room", 14)

page("HAMMER")
col("HAMMER")
again("hammer")
both("weight", "Weight")
both("strike", "Strike Point")
add("bright", "Bright Touch", 50)                     # how much harder the cover gets when it is hit faster
col("TOUCH")
both("curve", "Touch Curve")
add("dyn", "Dynamics", 80)                            # 100 = a real piano's 33 dB
add("floor", "Softest", 0)
add("human", "Human", 20)
col("NOISES")
add("knock", "Knock", 50)                             # the blow in the wood: the crystals hear it, the magnets do not
add("tick", "Hammer Tick", 50)
add("thump", "Key Thump", 40)
add("keyup", "Key Up", 40)
col("BETWEEN")
add("felt", "Felt Strip", 0)
add("mute", "Mute", 0)                                # a strip of foam along the bridge
add("tack", "Tack", 0)
add("ebow", "E-Bow", 0)

page("STRINGS")
col("HARP")
choice("harp", "Harp", HARPS, 0)
add("ring", "Ring", 50)
add("after", "Afterglow", 50)
add("high", "High Ring", 50)
col("UNISON")
add("detune", "Detune", 30)
add("beat", "Beating", 50)
both("stiff", "Stiffness")
add("wear", "Uneven", 40)
col("BASS")
add("bite", "Bass Bite", 50)
add("clang", "Clang", 50)
both("length", "Bass Length")
add("buzz", "Loose Bridge", 0)
col("BALANCE")
both("lows", "Bass Keys")
both("highs", "Treble Keys")
add("keyspan", "Key Spread", 30)                      # bass left, treble right
whole("serial", "Serial No.", 1, 1, 99)

page("PICKUP")
col("BOTH")
again("pickup")
both("pkey", "By Key")                                # bass on one, treble on the other
both("ptouch", "By Touch")                            # soft on one, hard on the other
add("pwidth", "Width", 100, 0, 200)
col("CRYSTAL")
add("edge", "Edge", 50)                               # the hard glass top
add("case", "Case Wood", 35)                          # the frame the crystals are screwed to
add("lowcut", "Low Cut", 30)
add("cwear", "Old Crystals", 25)                      # no two alike
col("MAGNET")
add("spot", "Spot", 60)                               # where along the string the coil sits
add("close", "Closeness", 45)                         # close = louder, and a big swing growls
add("coil", "Coil Tone", 70)                          # where the coil rings and closes
add("hum", "Hum", 0)

page("REEDS")
col("PLUCK")
again("reeds")
add("rpad", "Pad", 35)                                # fresh and sticky .. dry and dragging
add("rtouch", "Reed Touch", 25)                       # the real ones hardly care how hard you play
choice("roct", "Reed Octave", OCTAVES, 1)
col("SENSOR")
add("rpick", "Plate / Coil", 0)                       # 0 = charged plate, 100 = magnet and coil
add("rbark", "Bark", 50)
add("rthin", "Thin", 45)
add("rwear", "Reed Wear", 35)
col("STOP")
add("rring", "Reed Ring", 50)
add("rstop", "Reed Release", 20)
add("rpop", "Pad Noise", 40)
choice("rpedal", "Reed Pedal", ONOFF, 0)              # the real ones have none

page("TABS")
col("VOICE")
choice("t1", "Piano", ONOFF, 1)
choice("t2", "Soft Piano", ONOFF, 0)
choice("t3", "Harpsi", ONOFF, 0)
choice("t4", "Soft Harpsi", ONOFF, 0)
col("MORE")
choice("t5", "Lute", ONOFF, 0)
choice("t6", "4 Foot", ONOFF, 0)
choice("t7", "Organ", ONOFF, 0)                       # a held key does not die away
choice("t8", "Accent", ONOFF, 0)                      # the knock of the key's own switch
col("TONE")
again("tabs")
add("tbuzz", "Buzz", 60)                              # wide .. narrow pulse
add("tbright", "Tab Tone", 50)
add("tbass", "Tab Bass", 20)
col("KEYS")
add("tdecay", "Tab Decay", 50)
add("trel", "Tab Release", 15)
add("tdrift", "Drift", 35)                            # an oscillator a key, none quite in tune
add("ttouch", "Tab Touch", 0)                         # the real ones have none

page("PEDALS")
col("PEDALS")
add("sustain", "Sustain", 0)
choice("sost", "Sostenuto", ONOFF, 0)
add("soft", "Soft Pedal", 0)
add("pnoise", "Pedal Noise", 30)
col("DAMPERS")
add("release", "Release", 50)
add("dtone", "Damper Tone", 50)
choice("free", "Dampers", DAMPERS, 0)
add("staylow", "Bass Linger", 50)
col("OPEN STRINGS")
add("reson", "Resonance", 25)
add("oring", "Open Ring", 50)
add("otone", "Open Tone", 50)
add("owide", "Open Width", 70)

page("KEYS")
col("TUNING")
whole("trans", "Transpose", 0, -24, 24, "st")
add("tune", "Fine Tune", 0, -100, 100, "ct")
add("stretch", "Stretch", 100, 0, 200)
choice("temper", "Temperament", TEMPERS, 0)
col("SPLIT")
choice("szone", "Strings On", ZONES, 0)
choice("rzone", "Reeds On", ZONES, 0)
choice("tzone", "Tabs On", ZONES, 0)
whole("split", "Split Key", 60, 24, 96)
col("HANDS")
choice("root", "Root", ROOTS, 0)
whole("bend", "Bend", 2, 0, 12, "st")
choice("wheel", "Mod Wheel", WHEELS, 0)
choice("press", "Aftertouch", PRESSES, 1)
col("SCREEN")
add("taplen", "Tap Length", 1.6, 0.1, 12, "s", "log", dec=1)
add("tapforce", "Tap Force", 60)
choice("detail", "Detail", DETAILS, 1)

page("AMP")
col("PREAMP")
add("bass", "Bass", 0, -12, 12, "dB", dec=1)
add("middle", "Middle", 0, -12, 12, "dB", dec=1)
add("treble", "Treble", 0, -12, 12, "dB", dec=1)
add("brill", "Brilliance", 0, -12, 12, "dB", dec=1)
col("AMPLIFIER")
choice("amp", "Amp", AMPS, 0)
add("drive", "Drive", 8)
add("squeeze", "Squeeze", 14)
add("growl", "Low Growl", 0)                          # grit in the bass only
col("TAPE")
add("lofi", "Lo-Fi", 0)                               # how much of everything below
add("wow", "Wow", 45)
add("dust", "Dust", 30)
add("bits", "Old Sampler", 20)

page("MOTION")
col("TREMOLO")
choice("ttype", "Tremolo Type", TREMS, 1)
add("trate", "Tremolo Rate", 5.2, 0.1, 14, "Hz", "log", dec=1)
again("tdepth")
choice("tsync", "Tremolo Sync", SYNCS, 0)
col("CHORUS")
choice("ctype", "Chorus Type", CHORUSES, 0)
add("crate", "Chorus Rate", 0.45, 0.05, 8, "Hz", "log", dec=2)
add("cdepth", "Chorus Depth", 50)
again("cmix")
col("PHASER")
add("prate", "Phaser Rate", 0.3, 0.02, 8, "Hz", "log", dec=2)
add("pdepth", "Phaser Depth", 65)
add("pfb", "Phaser Ring", 35)
add("pmix", "Phaser", 0)

page("SPACE")
col("ECHO")
add("emix", "Echo", 0)
choice("etime", "Echo Time", ETIMES, 3)
add("efb", "Echo Repeat", 35, 0, 95)
add("etone", "Echo Tone", 45)
col("ROOM")
again("rmix")
add("rsize", "Room Size", 45)
add("rdamp", "Room Damp", 50)
add("air", "Room Air", 30)
col("OUT")
add("stereo", "Out Width", 100, 0, 200)
again("volume")

# After the sound. Not on a Q-Link, not automatable, no text: the finger on PLAY's strings, the dampers, then how each of
# the 61 hammers and strings moves (set by the engine). Programs leave them alone.
NKEY, LEVELS, LOW = 61, 6, 36                         # C2 to C7
SECTIONS = (13, 17, 16, 15)                           # keys between the iron plate's bars, as the strings are drawn
PAD_X, PAD_W, BAR_GAP = 58, 648, 12                   # the touch strip on the screen, and how wide a bar's gap is


def key_edges():
    """(left, right) of every drawn key, whole screen pixels"""
    out, pitch = [], (PAD_W - BAR_GAP * (len(SECTIONS) - 1)) / float(NKEY)
    for s, n in enumerate(SECTIONS):
        for _ in range(n):
            k = len(out)
            out.append((int(round(PAD_X + pitch * k + BAR_GAP * s)), int(round(PAD_X + pitch * (k + 1) + BAR_GAP * s))))
    return out


page("LIVE")
col("LIVE")
add("tapx", "Tap X", 0, 0, 1, "")
add("tapy", "Tap Y", 0, 0, 1, "")
add("lift", "Damper Lift", 0, 0, 1, "")
for _k in range(NKEY):
    add("h%02d" % _k, "Hammer %d" % (_k + 1), 0, 0, 1, "")

ID = {p[0]: i for i, p in enumerate(params)}
for _cols in pages.values():
    for _, s in _cols:
        s[:] = [ID[x[1]] if isinstance(x, tuple) else x for x in s]
SOUND = ID["tapx"]
TABS = [("PLAY", 0, 0), ("HAMMER", 0, 1), ("STRINGS", 1, 0), ("PICKUP", 1, 1), ("REEDS", 2, 0), ("TABS", 2, 1), ("PEDALS", 3, 0), ("KEYS", 3, 1), ("AMP", 4, 0), ("MOTION", 4, 1), ("SPACE", 5, 0)]


def generate():
    p = {"name": "Roadcasez", "manufacturer": "GreasyCratez", "author": "GreasyCratez", "version": VERSION, "sdk-version": "1.2", "format": "vst2",
         "kind": "instrument", "uid": UID, "numInputs": 0, "numOutputs": 2, "category": "Synth",
         "file32": "VST/roadcasez-arm32.so", "file64": "VST/roadcasez-arm64.so", "description": DESCRIPTION,
         "url": "https://greasy.wtf/cratez", "license": "MIT"}
    (root / "plugin.json").write_text(json.dumps(p, indent=2) + "\n")
    e = key_edges()
    rights = [((e[k][1] + e[k + 1][0]) / 2.0 - PAD_X) / PAD_W if k + 1 < NKEY else 1.0 for k in range(NKEY)]
    src = ["// Written by tools/panel.py: do not edit. The order and the ids are permanent.", "#pragma once",
           '#include "mpc_plugin.h"', "namespace road {", "enum Param { " + ", ".join("k" + a[0] for a in params) + ", Count };",
           "constexpr int kSound = ktapx, kShown = %d, kLevels = %d, kLow = %d;" % (NKEY, LEVELS, LOW),
           "constexpr float kRight[kShown] = {" + ", ".join("%.4ff" % x for x in rights) + "};     // where each drawn key ends, across the touch strip",
           "inline mpc::Param descriptor(int i) {", "    switch (i) {"]
    for i, (id, name, v, lo, hi, u, k, c, dec) in enumerate(params):
        a = '%s,%s,%s,""' % (lo, hi, v)              # the unit is part of the value's text, so no host shows it twice
        if k in ("float", "log"):
            a += ",%d" % dec
        if k == "choice":
            a = "{" + ",".join(json.dumps(t) for t in c) + "}," + str(v)
        src.append('    case %d: return mpc::%sParam("%s","%s",%s);' % (i, k, id, name, a))
    (root / "src/rd_params.h").write_text("\n".join(src + ["    default: return {};", "    }", "}",
        "constexpr const char* unitOf[] = {" + ",".join('"%s"' % p[5] for p in params) + "};", "}"]) + "\n")
    print("panel: %d parameters (%d sound), %d pages" % (len(params), SOUND, len(TABS)))


if __name__ == "__main__":
    generate()
