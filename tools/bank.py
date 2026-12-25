"""Roadcasez factory programs: the source of truth. Writes src/rd_bank.h.

    python tools/bank.py            write the header (uses tools/bank_levels.json when it is there)
    python tools/bank.py --level    read build/levels.txt (written by the probe) and store a Volume for every program
                                    so they all play at about the same loudness, then write the header

A program is a name plus the parameters that differ from the defaults (ids from tools/panel.py; a choice may be given
by its name). Names are moods and places, never brands or artists.
"""
import json, math, sys, pathlib
import panel

root = pathlib.Path(__file__).resolve().parents[1]
PEAK = 0.74             # ... unless that chord then peaks above this
TARGET_DB = -17.0       # the loudest fifth of a second of the probe's chord, played at about velocity 90
# Ten keys at 127 are caught by the output stage, which holds every program under 0.9 (measured, not levelled)


def prog(name, **kw):
    v = {}
    for k, x in kw.items():
        assert k in panel.ID, (name, k)
        p = panel.params[panel.ID[k]]
        if isinstance(x, str):
            assert p[6] == "choice" and x in p[7], (name, k, x)
            x = p[7].index(x)
        v[k] = x
    return name, v


REEDS = dict(grand=0, reeds=100)                 # one piano alone
TABS = dict(grand=0, tabs=100)

PROGRAMS = [
    # ---- crystals: the stage grand
    prog("Stage Direct"),                                                                                  # the piano straight into the desk
    prog("Wide Ballad", ctype="Ensemble", cmix=46, cdepth=44, crate=0.6, rmix=30, rsize=58, treble=2),
    prog("Slow Pan", ttype="Stereo", trate=2.6, tdepth=62, rmix=18, bass=1),
    prog("Cut Through", drive=26, hammer=14, bright=60, bass=-4, middle=2, treble=3, brill=2, squeeze=40, edge=60, rmix=10),
    prog("Night Drive", ctype="Ensemble", cmix=34, emix=22, etime="1/8 D", efb=30, rmix=24, squeeze=24, brill=2),
    prog("Phase Loop", pmix=62, prate=0.35, pdepth=62, pfb=34, rmix=16),
    prog("Echo Loop", emix=34, etime="Tape", efb=42, etone=38, rmix=14, drive=16),
    prog("Arena Lights", hammer=16, squeeze=42, cmix=30, ctype="Ensemble", rmix=36, rsize=74, treble=3, lows=14),
    prog("Three Pieces", harp="Stage 73", hammer=10, bright=60, brill=3, squeeze=20, rmix=12),
    prog("Iron Bass", harp="Stage 73", bite=74, clang=66, lows=28, drive=26, bass=3, amp="Bass Cab", squeeze=34),
    prog("Long Haul", harp="Long Haul", ring=62, after=62, reson=46, rmix=26, rsize=60),
    prog("Soft Shoulder", hammer=-46, felt=26, soft=30, rmix=28, rsize=48, brill=-3, tick=4),
    prog("Case Knocks", knock=62, tick=46, thump=74, keyup=70, case=82, harp="Stage 73", rmix=8),
    prog("Worn Crystals", cwear=88, wear=82, detune=56, hum=0, lofi=16, dust=22, drive=20, serial=7),
    prog("Rain On The Bus", hammer=-30, emix=30, etime="1/8 D", efb=46, cmix=30, rmix=48, rsize=80, air=44, sustain=60),
    prog("Lamp Tremolo", ttype="Lamp", trate=5.5, tdepth=56, amp="Twin Combo", drive=14, rmix=12),
    # ---- coils: the road piano
    prog("Magnet Bars", pickup=100, harp="Road 88", rmix=12, squeeze=18),
    prog("Deep In The Bar", pickup=100, harp="Road 88", spot=86, close=62, coil=48, ttype="Stereo", trate=3.4, tdepth=34, amp="Twin Combo", hammer=-16),
    prog("By The Dampers", pickup=100, harp="Road 88", spot=14, coil=88, hammer=12, treble=2, rmix=10),
    prog("Tack Saloon", pickup=92, harp="Road 64", tack=62, detune=62, beat=70, wear=60, rmix=10, rsize=24),
    prog("Club Upright", harp="Club Upright", pickup=64, hammer=-8, case=62, rmix=14, rsize=28, mute=0),
    prog("Smoky Practice", harp="Club Upright", pickup=80, felt=44, tick=34, keyup=58, amp="Small Combo", lofi=20, wow=30, dust=36),
    prog("Hot Bars", pickup=100, close=94, coil=60, drive=52, amp="Twin Combo", squeeze=36, harp="Road 88"),
    prog("Pocket Radio", pickup=70, amp="Pocket Radio", drive=34, lofi=44, dust=40, bits=26, rmix=0, harp="Road 64"),
    prog("Half And Half", pickup=50, pwidth=78, cmix=20, rmix=18),
    prog("Hard Finds Copper", pickup=20, ptouch=80, close=78, drive=18, harp="Road 88", rmix=12),      # soft keys crystal, hard keys coil
    prog("Copper Low Glass Top", pickup=50, pkey=-90, lows=16, highs=8, rmix=18),
    prog("Growl Stage", pickup=88, growl=58, drive=30, amp="Bass Cab", lows=22, bite=60, squeeze=30),
    # ---- reeds
    prog("Sticky Pads", **REEDS),
    prog("Lamp Reeds", ttype="Lamp", trate=5.5, tdepth=60, rbark=62, **REEDS),
    prog("Nasal Beat", rthin=78, rbark=78, amp="Small Combo", drive=30, middle=3, squeeze=30, **REEDS),
    prog("Late Silicone", rpick=100, rpad=70, rpop=18, cmix=30, bass=2, amp="Twin Combo", **REEDS),
    prog("Fuzzed Reeds", rbark=84, drive=78, amp="Small Combo", rthin=60, squeeze=40, **REEDS),
    prog("Dead Stop Funk", rstop=0, rpop=68, rbark=70, rtouch=52, squeeze=44, amp="Twin Combo", treble=2, **REEDS),
    prog("Long Reeds", rring=82, rpedal="On", rpick=60, rmix=40, rsize=66, cmix=26, **REEDS),
    prog("Reed Bass", rpick=78, roct="-1 oct", rbark=66, lows=0, amp="Bass Cab", growl=26, bass=4, squeeze=40, **REEDS),
    prog("Toy Parlour", roct="+1 oct", rpad=12, rpop=56, rwear=74, rmix=14, lofi=18, wow=36, **REEDS),
    prog("Radio Reeds", amp="Pocket Radio", rbark=60, lofi=34, dust=44, wow=40, bits=16, **REEDS),
    # ---- tabs
    prog("First Tab", **TABS),
    prog("Two Tabs Down", t2="On", tbass=48, rmix=12, **TABS),
    prog("Rock Harpsi", t1="Off", t3="On", amp="Twin Combo", drive=22, squeeze=24, **TABS),
    prog("Quiet Quill", t1="Off", t4="On", t5="On", rmix=30, rsize=56, **TABS),
    prog("Lute Stop", t1="Off", t5="On", tdecay=36, rmix=22, **TABS),
    prog("Everything Down", t2="On", t3="On", t4="On", t5="On", t6="On", t8="On", tbass=60, squeeze=30, **TABS),
    prog("Organ Mode", t7="On", t6="On", ttype="Stereo", trate=6.0, tdepth=30, rmix=26, **TABS),
    prog("Knock Knock", t8="On", t2="On", tdecay=24, amp="Bass Cab", drive=20, tbass=70, **TABS),
    prog("Tape Theatre", t2="On", t6="On", tdrift=80, cmix=44, ctype="Ensemble", pmix=40, prate=0.2, emix=30, etime="Tape", efb=40, rmix=36, **TABS),
    prog("Harpsi Phase", t1="Off", t3="On", t6="On", pmix=74, prate=0.5, pdepth=70, pfb=44, rmix=16, **TABS),
    prog("Chip Desk", tbuzz=100, tbright=70, bits=54, lofi=50, amp="Pocket Radio", rmix=0, wow=10, **TABS),
    prog("Night Watch", t1="Off", t2="On", t7="On", trel=66, rmix=52, rsize=84, cmix=40, tbright=34, wheel="Vibrato", **TABS),
    # ---- together
    prog("Whole Truck", reeds=48, tabs=30, t2="On", rmix=18, squeeze=26, pwidth=60),
    prog("Grand And Reeds", reeds=62, rpick=20, rpedal="Off", hammer=-10, rmix=20),
    prog("Reeds Left Strings Right", reeds=92, rzone="Below Split", szone="Above Split", roct="Normal", rmix=16, split=60),
    prog("Bass Left Grand Right", reeds=100, rpick=82, rzone="Below Split", szone="Above Split", roct="-1 oct", growl=20, split=55, squeeze=24),
    prog("Organ Under", tabs=44, t1="Off", t2="On", t7="On", trel=48, hammer=-12, rmix=30),
    prog("Quill And Hammer", tabs=36, t1="Off", t3="On", hammer=18, brill=2, rmix=14),
    prog("Wheel Brings Reeds", wheel="Reeds", hammer=-6, rbark=66, rmix=18),
    prog("Wheel Brings Tabs", wheel="Tabs", t2="On", t6="On", cmix=26, rmix=22),
    # ---- further out
    prog("Bowed Harp", ebow=100, hammer=-60, knock=0, tick=0, thump=0, rmix=56, rsize=86, cmix=36, release=78),
    prog("Lean Into It", press="E-Bow", hammer=-14, rmix=40, rsize=70, emix=18),
    prog("Palm On Strings", drive=32, mute=42, hammer=6, squeeze=60, emix=26, etime="1/16", efb=36, brill=2),
    prog("Open Frame", reson=100, oring=84, sustain=62, hammer=-20, rmix=30, rsize=64, after=70),
    prog("Loose Wire", buzz=60, stiff=34, length=-34, harp="Road 64", pickup=46, lofi=22, wow=50),
    prog("Last Load Out", harp="Long Haul", hammer=-40, felt=30, lofi=36, wow=70, dust=46, emix=34, etime="Tape", efb=52, rmix=50, rsize=88, ttype="Lamp", trate=1.4, tdepth=36),
]


def main():
    levels_file = root / "tools/bank_levels.json"
    levels = json.loads(levels_file.read_text()) if levels_file.exists() else {}
    if "--level" in sys.argv:
        for line in (root / "build/levels.txt").read_text().splitlines():
            parts = line.split("\t")
            if len(parts) < 6 or parts[0] != "LEVEL":
                continue
            name, loud, peak = parts[1], float(parts[4]), float(parts[5])
            now = levels.get(name, panel.params[0][2])
            step = TARGET_DB - loud
            if peak > PEAK and loud > TARGET_DB - 3.5:                     # an ordinary chord must stay clear of the output stage
                step = min(step, max(20 * math.log10(PEAK / peak), TARGET_DB - 3 - loud))      # but never more than 3 dB behind the others
            levels[name] = round(max(-30.0, min(6.0, now + step)), 1)
        levels_file.write_text(json.dumps(levels, indent=1) + "\n")
    names = [n for n, _ in PROGRAMS]
    assert len(set(names)) == len(names)
    levels = {n: v for n, v in levels.items() if n in names}
    out = ["// Written by tools/bank.py: do not edit.", "#pragma once", '#include "rd_params.h"', "namespace road {",
           "struct BankValue { int id; float value; };", "struct BankProgram { const char* name; int count; BankValue values[48]; };",
           "static const BankProgram factoryBank[] = {"]
    for name, v in PROGRAMS:
        v = dict(v)
        if name in levels:
            v["volume"] = levels[name]
        for k, x in v.items():
            _, _, _, lo, hi, _, _, _, _ = panel.params[panel.ID[k]]
            assert lo <= x <= hi, (name, k, x)
        assert len(v) <= 48 and len(name) <= 24, name
        items = ", ".join("{k%s, %gf}" % (k, x) if isinstance(x, float) and x != int(x) else "{k%s, %d}" % (k, x)
                          for k, x in v.items())
        out.append('    {"%s", %d, {%s}},' % (name, len(v), items))
    out += ["};", "}"]
    (root / "src/rd_bank.h").write_text("\n".join(out) + "\n")
    print("bank: %d programs%s" % (len(PROGRAMS), "" if levels else " (not levelled yet)"))


if __name__ == "__main__":
    main()
