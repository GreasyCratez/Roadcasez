// GreasyCratez Roadcasez: the hands and the feet. SPDX-License-Identifier: MIT. Copyright (c) 2026 GreasyCratez
//
// Keys, the finger on PLAY's strings and three pedals, and which of the three pianos a key plays. The dampers live in the engine (rd_voices.h): a key that goes up only
// says so, and whether the string stops is up to the damper, the sustain pedal, the sostenuto and the string's own place.
#pragma once
#include "rd_voices.h"
#include "rd_params.h"

namespace road {

struct Player {
    Piano& piano; Reeds& reeds; Tabs& tabs;
    Player(Piano& p, Reeds& r, Tabs& t) : piano(p), reeds(r), tabs(t) {}
    int trans = 0, temper = 0, root = 0, split = 60, zone[3] = {};
    bool use[3] = { true, false, false };          // a piano whose level is at zero costs nothing
    float tapLen = 1.6f, tapForce = .6f;
    int noteOf[128] = {}, holds[128] = {};         // which string a key struck; how many keys hold a string
    int plate = -1; float quietT = 1e9f;

    void reset() { for (int& n : noteOf) n = -1; std::memset(holds, 0, sizeof holds); plate = -1; quietT = 1e9f; std::memset(tapLeft, 0, sizeof tapLeft); std::memset(reedWas, 0, sizeof reedWas); }

    float cents(int note) const                    // the temperament: how far each step sits from equal, the root's A kept near 440
    {
        static const float t[5][12] = {
            { 0 },
            { 0, -7.8f, -5.9f, -3.9f, -7.8f, 0, -9.8f, -2.0f, -5.9f, -9.8f, -2.0f, -5.9f },                    // Well: a good old circle of fifths, every key usable
            { 0, -24.0f, -6.8f, 10.3f, -13.7f, 3.4f, -20.5f, -3.4f, -27.4f, -10.3f, 6.8f, -17.1f },            // Meantone: pure thirds near the root
            { 0, 13.7f, 3.9f, -5.9f, 7.8f, -2.0f, 11.7f, 2.0f, 15.6f, 5.9f, -3.9f, 9.8f },                     // Pythagoras: pure fifths
            { 0, 11.7f, 3.9f, 15.6f, -13.7f, -2.0f, -9.8f, 2.0f, 13.7f, -15.6f, 17.6f, -11.7f },               // Just: pure chords on the root
        };
        return t[temper][((note - root) % 12 + 12) % 12];
    }
    float tapLeft[128] = {}; int8_t reedWas[128] = {};     // a tapped key's time; the octave its reed was plucked in, plus two
    bool plays(int which, int key) const { return use[which] && (zone[which] == 0 || (zone[which] == 1) == (key < split)); }
    void start(int key, int note, float vel, float tap)
    {
        const float c = cents(note);
        if (plays(0, key)) piano.strike(tap > 0 ? -1 : key, note, c, vel, tap);
        if (plays(1, key)) { reedWas[note] = (int8_t)(reeds.set.oct + 2); reeds.pluck(note + 12 * reeds.set.oct, c, vel); }
        if (plays(2, key)) tabs.press(note, c, vel);
        tapLeft[note] = tap * piano.ctl.sr;
    }
    void stop(int note, float vel)
    {
        piano.letGo(note, vel); tabs.letGo(note);
        if (reedWas[note]) reeds.letGo(note + 12 * (reedWas[note] - 2));
        reedWas[note] = 0;
    }
    void noteOn(int key, float vel)
    {
        const int note = key + trans;
        if (noteOf[key] >= 0) noteOff(key, .5f);
        if (note < LO || note >= LO + NV || note > 127) return;
        noteOf[key] = note; ++holds[note];
        start(key, note, vel, 0);
    }
    void noteOff(int key, float vel)
    {
        const int note = noteOf[key];
        if (note < 0) return;
        noteOf[key] = -1;
        if (--holds[note] <= 0) { holds[note] = 0; stop(note, vel); }
    }
    void allOff(bool now) { for (int& n : noteOf) n = -1; std::memset(holds, 0, sizeof holds); std::memset(tapLeft, 0, sizeof tapLeft); piano.allOff(now); reeds.allOff(); tabs.allOff(); }

    // x: 0 = the lowest drawn string .. 1 = the highest. up: 0 = at the hammers .. 1 = far along the string (harder)
    void finger(float x, float up, bool silent)
    {
        int cell = 0;
        while (cell < kShown - 1 && x >= kRight[cell]) ++cell;
        const float sr = piano.ctl.sr;
        if (silent) { plate = cell; quietT = 1e9f; return; }
        const bool fresh = plate < 0 || quietT > .12f * sr || std::abs(cell - plate) > 9;
        if (!fresh && cell == plate) { quietT = 0; return; }                   // the finger rests or trembles on one string
        const float force = clampf(.12f + .30f * tapForce + (.25f + .55f * tapForce) * up, .05f, 1);
        int c = fresh ? cell : plate + (cell > plate ? 1 : -1);
        for (;;)
        {
            const int note = kLow + c + trans;
            if (note >= LO && note < LO + NV && note < 128) start(kLow + c, note, fresh ? force : force * .82f, tapLen);
            if (c == cell) break;
            c += cell > c ? 1 : -1;
        }
        plate = cell; quietT = 0;
    }
    void tick(int n)
    {
        quietT += (float)n;
        for (int i = 0; i < 128; ++i) if (tapLeft[i] > 0 && (tapLeft[i] -= (float)n) <= 0) { tapLeft[i] = 0; if (holds[i] == 0) stop(i, .5f); }
    }
};

}  // namespace road
