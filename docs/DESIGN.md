# Roadcasez: the plan, the sources, and what is guessed

Asked for 2026-12-25: an instrument in the family of the late-70s electric grand, with the ideas of three relatives in it, and a panel that
looks like a mix of all of them. Research: `briefs/Roadcasez-ref` in the SDK checkout, with sources and a
confidence mark on every line. Shipped text, skins and presets name no other product.

**Working name.** Roadcasez is not confirmed by the owner. Others that were free on 2026-12-25: Roadiez, Stagez, Loadinz, Wirez, Tourz.

## Three pianos in one case

| | What moves | What hears it | Touch | Key up |
|---|---|---|---|---|
| **Strings** | a leather-tipped hammer hits one or two stiff strings | a crystal under the bridge (force) or a coil over the string (speed at one spot) | about 30 dB, brighter when harder | a damper |
| **Reeds** | a sticky pad bends a steel reed and lets it snap | a charged plate beside the tip, or a coil | about 2 dB: a pluck | the pad lands, dead at once, no pedal |
| **Tabs** | nothing: an oscillator a key | fixed filters behind eight tabs | none | a short release |

## Why this is not Tinez

| | Tinez | Roadcasez |
|---|---|---|
| Source | one struck metal bar a note, about 4 partials | real stiff strings, up to 96 partials, one or two to a note, beating against each other |
| Hammer | sets how hard the bar starts | is worked out sample by sample while it touches, so its hardness and weight shape the note |
| Pickup | tine law or reed law, one morph | crystal to coil, by key and by touch; the coil can be moved along the string |
| After the note | a bell tone that thins to one partial | two decays, the open strings answer, bass growl from the string's own tension |
| Reeds | struck by a hammer, touch opens them up | plucked by a sticky pad, touch hardly matters, dead stop |
| Extra | none | a transistor piano without any touch, splits and layers of all three |

They share the house effects code, nothing in the sound source.

## What the research said, and what we do with it

| Finding | In Roadcasez |
|---|---|
| Stage grand: one string to F#2, two above, never three (service manual excerpt) | `Kind::single = 42`, `triple = 200` |
| Bass strings about 68 cm against about 213 cm | `len` .38: less mass, weak fundamental, strong partials 2 to 6 |
| Owners measured the 6th partial +20 cents at the bottom, the 8th +60 an octave up (B about 7e-4 and 1.1e-3) | the stiffness hump in `strike()` |
| Hammers of urethane and artificial leather, not felt | harder, flatter force curve (`hard`, `soft`), little hysteresis |
| One crystal a string, at the far end, mono into a preamp; no soundboard; long sustain | the bridge-force output; decay set to 49 s at E1, 18 s at C4, 5 s at C7 (research guess: 25 to 60, 10 to 20, 2 to 4) |
| Bass, Middle, Treble and a three-way Brilliance; tremolo with left and right opposite, 0.8 to 10 Hz | four preamp knobs (frequencies are ours: 140, 900, 2600, 5200 Hz), Tremolo Type Stereo |
| Road upright: a real soundboard, three strings to a note, three long bar magnets about a fifth along the string | harps Road 88 and Road 64; Pickup 100; Spot 60 is about 0.2 of the string |
| Nearer the hammers is brighter and more like a piano, further in is rounder; copper winding is silent to a magnet | Spot; the wound strings are up to 4 dB quieter on the coil |
| One restored road upright had tacks in its hammers | Tack, program Tack Saloon |
| Reed piano: the pad holds the reed, plucks it, lands and damps; two adhesives, two pickups; velocity 4 to 6 dB; tremolo by a lamp | Pad, Reed Pickup, Reed Touch (default 25), Tremolo Type Lamp: quick on, slow off |
| The reed stands at 90 degrees to the plate: strong second harmonic | the plate only feels the part of the swing over it: octave 7 dB under the note, 24 under with the coil |
| Transistor piano: one free-running LC oscillator a key, no touch, RC decay about 11 s at C4 to 3.3 s at C7, eight stops, a knock at 360 or 920 Hz | `Tabs`; the filters are near the published parts values |

## The panel (0.2.0, 2026-12-25)

0.1.0 was a cream metal panel in a flight case with ball corners. The owner asked for the look of the late-70s electric grand itself, with a photo.
What came from the photo and `briefs/Roadcasez-ref` (A9, the look): black pebbled covering everywhere; smooth black panels let into it, white
lettering; the name in thin, widely spaced capitals in the middle; one bright aluminium band right across the case with a draw latch over
it at each end; the 88 keys under it on every page; handle dishes in the sides. SPACE shows the whole instrument closed, on splayed, braced chrome legs.
Kept: every control, every Q-Link, the four colours with a job, the live inside of the case. The rows moved closer (117 px) to make room for the keys.
On PLAY a key goes down for the 0.16 s its hammer strikes, on the same display parameter as the hammer; nothing in the engine changed.
No maker's name, logo or lettering.

## Measured on the PC, 2026-12-25 (`python tools/probe_all.py`, `python tools/lab.py`)

- 88 keys on the stretch curve and partials on the stiff-string law, within 0.1 cent.
- pp to ff 30 to 32 dB with Dynamics at 100. Reeds 2.1 dB. Tabs 0.
- First program: middle C loudest 5 ms after the hammer; 21, 26 and 25 partials within 60 dB at velocity 30, 75 and 120.
- Reeds in tune within 0.1 cent; a quarter second after key up they are gone, with Reed Pedal on they ring.
- Tabs: aliases of C7 at full Buzz more than 55 dB down.
- 64 programs at -17 dB for the loudest fifth of a second of a chord, twenty punchy ones 1 to 3.4 dB lower, Palm On Strings 6.

## What is our own estimate

String lengths other than the stage bass, every decay, damper times, the levels of knock, tick, thump and pad noise, preamp frequencies, the
soundboards, Long Haul (does not exist), the reed's partial levels, the plate's curve. Nobody has published a spectrum of any of the four.

## Judge by ear first

1. Stage Direct in the middle: leather on wire, or a click? Hammer, Edge, Hammer Tick.
2. Magnet Bars against Stage Direct: different enough? Spot, Close, Coil Tone.
3. Sticky Pads: a reed, or an organ? Bark, Thin, Pad Noise.
4. First Tab: too bare? That is how it is; Tab Bass and a second tab.
