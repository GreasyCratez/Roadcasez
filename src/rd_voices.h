// GreasyCratez Roadcasez: the two other pianos in the case. SPDX-License-Identifier: MIT. Copyright (c) 2026 GreasyCratez
//
// REEDS   a steel reed for every key with a sticky pad resting on it. Pressing the key lifts the pad, the reed bends with it and snaps
//         free: a pluck, not a blow, so the first moment is the loudest, touch hardly matters and slow keys pluck too. Letting go drops the
//         pad back and the reed is dead at once. The bending modes of a clamped bar (1, 6.27, 17.5, 34.4) are four rotations.
//         PLATE pickup: the reed's tip passes the edge of a charged plate, so what is heard is how much of it stands over the plate, a
//         lopsided curve of its place, behind a high-pass. COIL pickup: how fast it moves past a magnet, rounder and softer.
// TABS    no strings, no reeds: an oscillator a key, a narrow pulse, always the same loudness, let through by the key and dying away on its own.
//         All keys go together through the fixed filters behind the coloured tabs, so the tabs colour the keyboard as a whole. The
//         four-foot oscillators are separate ones, never quite in tune with the others. Filters after the published parts list of such a
//         piano: a warm hump near 2 kHz, a high-pass, a resonance near 670 Hz. Accent is not an oscillator: the key's own switching pulse
//         through a coil, a knock at 920 Hz in the upper half and 360 Hz in the lower.
#pragma once
#include "rd_engine.h"

namespace road {

struct ReedSet {
    float pad = .35f, touch = .15f, pick = 0, bark = .5f, thin = .5f, ring = .5f, stop = .3f, pop = .4f, wear = .4f, tune = 0, bend = 0, push = 0, span = .3f, vib = 0;
    int oct = 0, serial = 1; bool pedal = false;
};

struct Reeds {
    struct Reed { v4 x, y, c, s, w, d; float l = 1, r = 1, gain = 1, push = 1, off = 0, stop = 0, rise = 0, riseK = 1, mul = -1, vibPh = 0, hp = 0, level = 0, low = 0; bool on = false, down = false; };
    ReedSet set; float sr = 44100; Rng rng;
    Reed reed[128];
    struct Zip { float env = 0, k = 0, z1 = 0, z2 = 0, g = 0, l = 1, r = 1; } zip[12]; int nextZip = 0;
    float shown[128] = {}; int sounding = 0; bool busy = false, pedal = false;

    void reset(float rate) { sr = rate; for (auto& r : reed) { r = Reed{}; r.x = r.y = r.c = r.s = r.w = r.d = splat(0); } for (auto& z : zip) z = Zip{}; std::memset(shown, 0, sizeof shown); sounding = 0; busy = pedal = false; }
    void noise(float g, float seconds, const Reed& r)
    {
        if (g < 1e-5f) return;
        Zip& z = zip[nextZip]; nextZip = (nextZip + 1) % 12;
        z = Zip{}; z.env = 1; z.k = timeCoef(seconds, sr); z.g = g; z.l = r.l; z.r = r.r; busy = true;
    }
    void pluck(int note, float cents, float vel)
    {
        if (note < 0 || note > 127) return;
        Reed& r = reed[note]; const ReedSet& q = set; const int me = 7000 + q.serial * 131 + note;
        const float wear = q.wear * 2.5f, n = clampf((float)note, 20, 110), f1 = 440 * std::exp2(((float)note - 69) / 12 + (cents + q.tune + wear * 1.6f * hash(me, 1)) / 1200);
        static const float ratio[4] = { 1, 6.27f, 17.55f, 34.4f }, shapeK[4] = { 1, .045f, .014f, .006f };      // a bent bar let go: 1, 1/39, 1/308 .. and a little more, because the pad holds a patch, not a point
        // how the pad lets go: a fresh sticky one all at once, a dry one with a drag that rubs the overtones off
        const float tau = (.00005f + .0011f * q.pad * q.pad) * std::exp2((60 - n) / 40);
        r.low = sat((52 - n) / 20);
        const float t60 = 9.5f * std::exp2((45 - n) / 15.5f) * std::exp2((q.ring - .5f) * 4) * std::exp2(.3f * wear * hash(me, 2));
        const float v = lerp(.72f, std::pow(clampf(vel, .02f, 1), 1.5f) * 1.15f, q.touch);
        const float swing = v * std::exp2(-(n - 50) / 85) * (1 + .10f * wear * hash(me, 3));
        for (int k = 0; k < 4; ++k)
        {
            const float f = f1 * ratio[k] * (k ? 1 + .035f * hash(me, 10 + k) : 1), w = 2 * kPi * f / sr, soft = 2 * kPi * f * tau;
            const bool ok = f < .40f * sr && f < 15000;
            r.w[k] = ok ? w : 0;
            const float a = ok ? swing * shapeK[k] * (1 + .4f * hash(me, 20 + k) * wear) / (1 + soft * soft) : 0;
            r.d[k] = 6.9f / (std::max(.03f, k ? std::min(t60, .55f * std::exp2((60 - n) / 36)) * (k == 1 ? 1.0f : k == 2 ? .40f : .25f) * std::exp2((q.ring - .5f) * 2) : t60) * sr);      // rich for a moment, then nearly pure
            r.x[k] = r.x[k] * .25f + a; r.y[k] = r.y[k] * .25f;        // the pad had stopped nearly all of the last pluck
        }
        const float place = clampf(((float)note - 62) / 40, -1, 1) * q.span * .85f;
        r.l = std::sqrt(.5f * (1 - place)) * 1.4142f; r.r = std::sqrt(.5f * (1 + place)) * 1.4142f;
        r.push = (.5f + 3.2f * q.bark * q.bark) * 1.25f; r.off = .10f + .22f * wear * hash(me, 4);
        r.gain = std::exp2(.12f * wear * hash(me, 5)) * std::exp2((n - 60) / 110);
        r.stop = 0; r.rise = 0; r.riseK = timeCoef(.00035f + tau, sr); r.mul = -1; r.on = r.down = true; if (r.level <= 0) { r.hp = 0; r.vibPh = rng.uni(); }
        r.level = 1; sounding = std::max(sounding, 1);                          // wakes render()
        noise(q.pop * q.pop * .11f * (.5f + .5f * vel), .0035f, r);
    }
    void letGo(int note)
    {
        if (note < 0 || note > 127) return;
        Reed& r = reed[note];
        if (!r.on || !r.down) return;
        r.down = false;
        if (!(pedal && set.pedal)) land(r);
    }
    void land(Reed& r)
    {
        const float s = .012f + .5f * set.stop * set.stop;
        r.stop = 6.9f / (s * sr); r.mul = -1;
        noise(set.pop * set.pop * .05f * (.3f + std::min(1.0f, r.level * 3)), .009f, r);
    }
    void setPedal(bool on)
    {
        if (on == pedal) return;
        pedal = on;
        if (!on) for (auto& r : reed) if (r.on && !r.down && r.stop == 0) land(r);
    }
    void allOff() { for (auto& r : reed) if (r.on) { r.down = false; r.stop = 6.9f / (.05f * sr); r.mul = -1; } }

    void render(float* L, float* R, int n, float level)
    {
        const ReedSet& q = set; sounding = 0;
        std::memset(shown, 0, sizeof shown);
        const float hpHz = 60.0f * std::exp2(5.0f * q.thin), pick = q.pick, plate = (1 - pick), coil = pick;
        const float hk = onePole(lerp(hpHz, 45, pick), sr), makeUp = (1 + 1.1f * q.thin) / (.75f + .9f * q.bark);
        for (int i = 0; i < 128; ++i)
        {
            Reed& r = reed[i];
            if (!r.on) continue;
            float semi = q.bend + .14f * q.push * r.low * (r.down ? 1.0f : 0.0f);              // leaning on a key moves the long reeds a little
            if (q.vib > .004f) { r.vibPh += 5.3f * (float)n / sr; r.vibPh -= std::floor(r.vibPh); semi += .4f * q.vib * q.vib * sinT(r.vibPh); }
            const float mul = std::fabs(semi) < 2e-4f ? 1.0f : std::exp2(semi / 12);
            if (r.mul < 0 || std::fabs(mul - r.mul) > 1e-6f)
            {
                r.mul = mul; v4 a = r.w * mul; const v4 lim = splat(1.48f * 1.5f); a = a < lim ? a : lim;
                for (int k = 0; k < 4; ++k) { const float z = std::exp(-(r.d[k] + r.stop * (1 + (float)k))); r.c[k] = z * std::cos(a[k]); r.s[k] = z * std::sin(a[k]); }
            }
            v4 x = r.x, y = r.y; const v4 c = r.c, s = r.s; const v4 speed = { 1, 2.6f, 4.0f, 5.0f };
            const float g = r.gain * makeUp * .30f * level, push = r.push, off = r.off; float hp = r.hp, rise = r.rise, pk = 0;
            for (int k = 0; k < n; ++k)
            {
                const v4 a = c * x - s * y; y = s * x + c * y; x = a;
                const float u = hsum(x) * push, m = u + off, den = recipSq(1 + m * m);
                // the plate only feels the part of the swing that stands over it: nearly half a wave, so the octave is strong while the reed swings far
                // and fades as it settles; it cannot be covered more than wholly, so the top bends over
                const float ov = .5f * (m + std::sqrt(m * m + .025f)), pl = plate > 0 ? 2.5f * ov / (1 + .45f * ov) : 0;
                const float cl = coil > 0 ? hsum(y * speed) * push * den * .95f : 0;
                float v = plate * pl + coil * cl;
                hp += hk * (v - hp); v -= hp;
                rise += r.riseK * (1 - rise);
                v *= rise * g; pk = std::max(pk, std::fabs(v));
                L[k] += v * r.l; R[k] += v * r.r;
            }
            r.x = x; r.y = y; r.hp = hp; r.rise = rise;
            const float size = std::sqrt(vmax2(x, y));
            r.level = size; shown[i] = size * .25f;
            if (size < 2e-5f) { r.on = r.down = false; r.level = 0; r.x = r.y = splat(0); continue; }
            ++sounding;
        }
        busy = false;
        for (auto& z : zip)
        {
            if (z.env < 1e-4f) continue;
            busy = true;
            const float a = onePole(5200, sr), b = onePole(700, sr);
            for (int k = 0; k < n; ++k)
            {
                z.env -= z.k * z.env; z.z1 += a * (rng.bi() * z.env - z.z1); z.z2 += b * (z.z1 - z.z2);
                const float v = (z.z1 - z.z2) * z.g * level; L[k] += v * z.l; R[k] += v * z.r;
            }
        }
    }
    static float recipSq(float d) { return 1 / d; }
    bool quiet() const { return sounding == 0 && !busy; }
};

struct TabSet {
    bool on[8] = { true, false, false, false, false, false, false, false };       // Piano, Soft Piano, Harpsi, Soft Harpsi, Lute, 4 Foot, Organ, Accent
    float decay = .5f, buzz = .5f, bass = .2f, drift = .3f, click = .3f, touch = 0, bright = .5f, release = .2f, tune = 0, bend = 0, vib = 0, span = .1f;
    int serial = 1;
};

struct Tabs {
    static constexpr int SIZE = 1024, OCT = 11;
    std::vector<float> table;                       // [narrow or wide][octave][SIZE + 1], each octave with only the partials that fit
    struct Key { float ph = 0, ph4 = 0, inc = 0, inc4 = 0, env = 0, env4 = 0, vol = 0, gate = 0, l = 1, r = 1, vibPh = 0, d = 0, d4 = 0; int oct = 0, oct4 = 0; bool on = false, down = false; };
    Key key[128]; TabSet set; float sr = 44100; Rng rng; bool pedal = false;
    float shown[128] = {}; int sounding = 0;
    Biquad pf[2], sp[2], bs[2], hb[2], hh[2], sb[2], lb[2], lc[2]; float hz[2] = {}, seenBright = -1, gains[8] = {}, clickE = 0, clickZ = 0, knock[2][4] = {}, seenBass = -1;
    int tail = 0;

    Tabs() : table((size_t)2 * OCT * (SIZE + 1), 0.0f)
    {
        for (int w = 0; w < 2; ++w)
            for (int o = 0; o < OCT; ++o)
            {
                const int most = std::max(1, std::min(400, (int)(17000.0f / (16.35f * std::exp2((float)o + 1)))));
                float* t = table.data() + ((size_t)w * OCT + (size_t)o) * (SIZE + 1);
                const double duty = w ? .36 : .085, pi = 3.14159265358979323846;
                std::vector<double> sum(SIZE, 0.0);
                for (int k = 1; k <= most; ++k)
                {
                    const double a = std::sin(pi * k * duty) / k * (w ? .55 : .95), win = std::exp(-.8 * (double)(k * k) / (double)(most * most + 1));
                    double re = 1, im = 0; const double c = std::cos(2 * pi * k / SIZE), s = std::sin(2 * pi * k / SIZE);
                    for (int i = 0; i < SIZE; ++i) { sum[(size_t)i] += a * win * re; const double z = re * c - im * s; im = re * s + im * c; re = z; }
                }
                for (int i = 0; i < SIZE; ++i) t[i] = (float)sum[(size_t)i];
                t[SIZE] = t[0];
            }
    }
    void reset(float rate)
    {
        sr = rate; for (auto& k : key) k = Key{}; std::memset(shown, 0, sizeof shown); sounding = 0; pedal = false; seenBright = -1; clickE = clickZ = 0; tail = 0; seenBass = -1; std::memset(knock, 0, sizeof knock); hz[0] = hz[1] = 0;
        for (int m = 0; m < 2; ++m) for (Biquad* b : { &pf[m], &sp[m], &bs[m], &hb[m], &hh[m], &sb[m], &lb[m], &lc[m] }) b->clear();
        for (int i = 0; i < 8; ++i) gains[i] = set.on[i] ? 1.0f : 0.0f;
    }
    void filters()
    {
        if (seenBright == set.bright && seenBass == set.bass) return;
        seenBright = set.bright; seenBass = set.bass;
        const float b = std::exp2((set.bright - .5f) * 2.4f);
        for (int m = 0; m < 2; ++m)
        {
            pf[m].lowpass(1900 * b, 1.5f, sr); sp[m].lowpass(620 * b, .8f, sr); hh[m].highpass(2000 * b, .8f, sr); hb[m].peak(4200 * b, .8f, 4, sr);
            sb[m].highpass(1300 * b, .7f, sr); lb[m].lowpass(670 * b, 2.6f, sr); lc[m].lowpass(3000 * b, .7f, sr); bs[m].peak(98, .8f, 14 * set.bass, sr);
        }
    }
    void press(int note, float cents, float vel)
    {
        if (note < 0 || note > 127) return;
        Key& k = key[note]; const TabSet& q = set; const int me = 9000 + q.serial * 131 + note;
        const float n = (float)note, f = 440 * std::exp2((n - 69) / 12 + (cents + q.tune + 5 * q.drift * hash(me, 1)) / 1200), f4 = 2 * f * std::exp2(9 * q.drift * hash(me, 2) / 1200 + 2.0f * q.drift / 1200);
        k.inc = f / sr; k.inc4 = f4 / sr;
        if (k.inc4 > .45f) k.inc4 = 0;
        k.oct = std::min(OCT - 1, std::max(0, (int)std::floor(std::log2(f / 16.35f)))); k.oct4 = std::min(OCT - 1, k.oct + 1);
        const float t60 = 7.5f * std::exp2((48 - n) / 22) * std::exp2((q.decay - .5f) * 4.5f);
        k.d = 6.9f / (t60 * sr); k.d4 = 6.9f / (t60 * .55f * sr);
        if (!k.on) { k.ph = rng.uni(); k.ph4 = rng.uni(); k.gate = 0; k.vibPh = rng.uni(); }      // the oscillators never stop: where they are is chance
        k.env = k.env4 = 1; k.vol = lerp(.62f, std::pow(clampf(vel, .02f, 1), 1.4f), q.touch) * std::exp2(-(n - 60) / 80);
        const float place = clampf((n - 62) / 40, -1, 1) * q.span * .85f;
        k.l = std::sqrt(.5f * (1 - place)) * 1.4142f; k.r = std::sqrt(.5f * (1 + place)) * 1.4142f;
        sounding = std::max(sounding, 1);                                       // wakes render()
        k.on = k.down = true; clickE = std::max(clickE, q.click * q.click * .5f);
        if (q.on[7]) { const int zone = note < 59 ? 0 : 1; const float a = .85f; knock[zone][1] += a * k.l; knock[zone][3] += a * k.r; tail = std::max(tail, (int)(.25f * sr)); }
    }
    void letGo(int note) { if (note >= 0 && note < 128) key[note].down = false; }
    void allOff() { for (auto& k : key) k.down = false; pedal = false; }

    void render(float* L, float* R, int n, float level)
    {
        const TabSet& q = set;
        std::memset(shown, 0, sizeof shown);
        const int was = sounding; sounding = 0;
        filters();
        const float slew = std::min(1.0f, (float)n / (.006f * sr));
        for (int i = 0; i < 8; ++i) gains[i] += slew * ((q.on[i] ? 1.0f : 0.0f) - gains[i]);
        float b8[2][TICK] = {}, b4[2][TICK] = {};
        const float organ = gains[6], four = gains[5], wide = 1 - q.buzz;
        const float up = timeCoef(.0009f, sr), down = 6.9f / ((.02f + 1.6f * q.release * q.release) * sr);
        for (int i = 0; i < 128; ++i)
        {
            Key& k = key[i];
            if (!k.on) continue;
            float semi = q.bend;
            if (q.vib > .004f) { k.vibPh += 6.0f * (float)n / sr; k.vibPh -= std::floor(k.vibPh); semi += .35f * q.vib * q.vib * sinT(k.vibPh); }
            const float mul = std::fabs(semi) < 2e-4f ? 1.0f : std::exp2(semi / 12), inc = std::min(k.inc * mul, .45f), inc4 = std::min(k.inc4 * mul, .45f);
            const bool held = k.down || pedal;
            const float* n8 = table.data() + (size_t)k.oct * (SIZE + 1), *w8 = n8 + (size_t)OCT * (SIZE + 1), *n4 = table.data() + (size_t)k.oct4 * (SIZE + 1), *w4 = n4 + (size_t)OCT * (SIZE + 1);
            const float d8 = k.d * (1 - organ), d4 = k.d4 * (1 - organ), g4 = four;       // Organ: a held key does not die away
            for (int s = 0; s < n; ++s)
            {
                k.gate += held ? up * (1 - k.gate) : -down * k.gate;
                k.env -= d8 * k.env; k.env4 -= d4 * k.env4;
                k.ph += inc; if (k.ph >= 1) k.ph -= 1;
                k.ph4 += inc4; if (k.ph4 >= 1) k.ph4 -= 1;
                const float a = k.ph * SIZE, b = k.ph4 * SIZE; const int ia = std::min(SIZE - 1, (int)a), ib = std::min(SIZE - 1, (int)b); const float fa = a - (float)ia, fb = b - (float)ib;
                const float x = q.buzz * (n8[ia] + fa * (n8[ia + 1] - n8[ia])) + wide * (w8[ia] + fa * (w8[ia + 1] - w8[ia]));
                const float z = q.buzz * (n4[ib] + fb * (n4[ib + 1] - n4[ib])) + wide * (w4[ib] + fb * (w4[ib + 1] - w4[ib]));
                const float v = k.vol * k.gate, e = x * v * k.env, o = z * v * k.env4 * g4 * .7f;
                b8[0][s] += e * k.l; b8[1][s] += e * k.r; b4[0][s] += o * k.l; b4[1][s] += o * k.r;
            }
            const float size = k.vol * k.gate * k.env;
            shown[i] = size * .4f;
            if (size < 3e-5f && !(held && k.gate < .9f)) { k.on = false; continue; }
            ++sounding;
        }
        if (sounding || was) tail = (int)(.25f * sr); else if (tail > 0) tail -= n; else return;
        const float raw = 1 - std::min(1.0f, gains[0] + gains[1] + gains[2] + gains[3] + gains[4]), ck = timeCoef(.0016f, sr);     // every voice tab up: the bare oscillators
        float kc[2], ks[2];
        for (int z = 0; z < 2; ++z) { const float a = 2 * kPi * (z ? 920.0f : 360.0f) / sr, r = std::exp(-6.9f / ((z ? .055f : .085f) * sr)); kc[z] = r * std::cos(a); ks[z] = r * std::sin(a); }
        for (int s = 0; s < n; ++s)
        {
            float cl = 0, kn[2] = {};
            for (int z = 0; z < 2; ++z) for (int m = 0; m < 2; ++m)
            {
                float& a = knock[z][m * 2], & b = knock[z][m * 2 + 1]; const float t = kc[z] * a + ks[z] * b;      // starts from rest: a sine
                b = kc[z] * b - ks[z] * a; a = t; kn[m] += a;
            }
            if (clickE > 1e-5f) { clickE -= ck * clickE; clickZ += .35f * (rng.bi() * clickE - clickZ); cl = clickZ * .5f; }
            float* o[2] = { L + s, R + s };
            for (int m = 0; m < 2; ++m)
            {
                const float x = b8[m][s] + b4[m][s] + cl;
                float y = .45f * raw * x;
                y += gains[0] * 1.10f * pf[m].run(x) + gains[1] * 1.35f * sp[m].run(x);
                y += gains[2] * 2.1f * hb[m].run(hh[m].run(x)) + gains[3] * 1.8f * sb[m].run(x);
                y += gains[4] * .95f * lc[m].run(lb[m].run(x));
                *o[m] += (bs[m].run(y) + kn[m]) * level * .42f;
            }
        }
    }
    bool quiet() const { return sounding == 0 && tail <= 0; }
};

}  // namespace road
