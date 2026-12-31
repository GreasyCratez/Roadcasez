# GreasyCratez Roadcasez 0.2.0

![Roadcasez](docs/screenshots/roadcasez.png)

Standalone instrument • own skin • standard MIDI • version 0.2.0

An electric stage grand for Akai MPC standalones, with two stranger pianos beside it in the same flight case. Everything is worked out
from physics: **no samples**.

**Three pianos, mixed, layered or split**

- **Strings.** Leather-tipped hammers hit short, stiff strings. **Pickup** goes from crystals under the bridge (glassy, direct, long) to
  magnet bars over the strings (round, warm, closer to an electric piano). It can also follow the key or how hard you play.
- **Reeds.** A sticky pad pulls a steel reed until it snaps. Nasal, funky, the same loudness however you play, and silent the moment you let go.
- **Tabs.** Nothing moves at all: an oscillator for every key and eight rocker tabs. No touch, buzzy, a little out of tune with itself.

## Status (honest)

- **First release, tried on an MPC Key 61.** The voicing was set by measurement against published figures, not against
  recordings.
- **Measured** (2026-12-25): 88 keys in tune with their stretch curve to 0.1 cent; softest to loudest about 30 dB; every knob changes the sound;
  random stress at 44.1, 48 and 96 kHz; the first note after a load at full level.
- **What is our own estimate**: most decays, all noises, the preamp's frequencies. Long Haul is an instrument that does not exist. See `docs/DESIGN.md`.
- The 64 programs were written from how the engine works and levelled by measurement. Expect some to need tuning by ear.
- **CPU on the PC**: five keys about 1.4 % of one core, ten keys with the pedal about 2.4 %, a hundred keys a second with everything on about 14 %. The
  MPC's processor is several times slower, and no hardware figure is claimed. If it is too much, set Detail to Eco on KEYS.

## Pages

| Key | Page | What is on it |
|---|---|---|
| 1 | **PLAY** | The open case: hammers strike, dampers lift, reeds move, and the keys below go down with them. Tap or slide on the strings; eight tabs to press. Levels of the three pianos, Pickup, Hammer, tremolo, chorus, room |
| 1 again | **HAMMER** | Hammer, Weight, Strike Point, Bright Touch; touch curve; knock, tick, thump, key up; felt, mute, tacks, E-Bow |
| 2 | **STRINGS** | Six harps, Ring, Afterglow, High Ring; detune and beating; bass bite and clang; bass and treble keys, Serial No. |
| 2 again | **PICKUP** | Crystal to magnet, by key, by touch; the crystals; the coils: Spot, Close, Coil Tone, Hum |
| 3 | **REEDS** | Level, Pad, Reed Touch, Octave; Reed Pickup, Bark, Thin, Wear; ring, stop, pad noise, Reed Pedal |
| 3 again | **TABS** | Piano, Soft Piano, Harpsi, Soft Harpsi, Lute, 4 Foot, Organ, Accent; tone and decay |
| 4 | **PEDALS** | Sustain, Sostenuto, Soft Pedal; dampers; the open strings |
| 4 again | **KEYS** | Transpose, tuning; which piano plays where, Split; Bend, Mod Wheel, Aftertouch; tap, Detail |
| 5 | **AMP** | Four-band preamp; five amps, Drive, Squeeze, Growl; Lo-Fi, Wow, Dust, Bits |
| 5 again | **MOTION** | Tremolo (amp, stereo, lamp, harmonic), chorus, phaser |
| 6 | **SPACE** | Echo in time with the MPC, Room, width, Volume |

Every page is laid out in vertical columns of four for the Q-Links. The panel is the front of a stage grand: black covering, white lettering,
one aluminium band across the case and the 88 keys under it. The keys are a picture that follows what you play on PLAY; they are not for touching.

## Playing it

- The strings and tabs follow the **sustain** pedal (CC 64, half pedal on the strings). The reeds ignore it unless you switch **Reed Pedal** on.
- **Mod wheel** and **aftertouch** can bring in the reeds, the tabs, tremolo, the coils, the mute or the E-Bow. Choose on KEYS.
- The levels of the three pianos are on PLAY. The tabs only sound when **Tabs** is up, the reeds when **Reeds** is up.
- On the strings of PLAY, further from the hammers is harder. The screen shows C2 to C7; the keys play all 88.

## Not in this version

No MPE, no user samples, no hardware-controller CC map. The touch strings cannot tell when a finger lifts; Tap Length decides how long the key
stays down.

## Install

Copy the folder `GreasyCratez - VST - Roadcasez` into a `VST2 Plugins` folder on a drive of your MPC. The MPC needs MPC OS 3.10.1 or later, and
External plugins switched on: Preferences → Enhancements (Beta) → Enable Enhancements and External Plugin Support. It is an instrument, so it
does not run on the MPC Sample.

## Building

`python tools/build_all.py` from this folder (inside the MPC Plugin SDK at `plugins/Roadcasez`). The plates in `tools/chassis/` are baked art
(Blender 5.x, `tools/render_plates.py`); the normal build never runs Blender. `python tools/lab.py` measures single notes.

## Changes

- **0.2.0**: first public release.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf) ·
[Reddit u/GreasyCratez](https://www.reddit.com/user/GreasyCratez/),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez) and [mpcplug.com](https://mpcplug.com).
The plugins are free. [Leave a tip](https://ko-fi.com/greazy).

## Licence

MIT (see [LICENSE](LICENSE)). Copyright (c) 2026 GreasyCratez. Fonts in the pictures: Barlow and Titillium Web (SIL Open Font License, `tools/fonts/`).
