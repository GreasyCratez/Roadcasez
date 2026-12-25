// GreasyCratez Roadcasez: the strings of the electric grand. SPDX-License-Identifier: MIT. Copyright (c) 2026 GreasyCratez
//
// The strings, hammers, dampers and open strings are our own Grandz (sources in its docs/DESIGN.md and in ours). What is new is that
// there is no soundboard: the strings are heard by pickups.
//
// Every key owns one STRING SET: up to 96 decaying rotations, one per partial, worked four at a time. x is the partial's push on the
// bridge, y the same a quarter turn later: how fast the string moves.
//   CRYSTAL  a slab under the bridge hears the push, x: every partial at full strength, the hammer's blow and the wood's knock with it
//   MAGNET   a coil over the string hears its speed, y, at one spot: sin(k pi spot) takes partials away like a comb, the coil and its
//            cable ring and then close at the top, and because the field is stronger near the magnet a big swing bends the wave.
//            It cannot hear wood: no knock, no thump
//   HAMMER   a mass with a speed meets a covering that pushes back with F = K x^p, sample by sample, while the string moves under it
//   CASE     sixteen broad wooden modes, nothing like a soundboard: the frame the crystals are screwed to
// The pickups shake the OPEN STRINGS (148 of them, free when the pedal is down); they never drive it back, so nothing can run away.
#pragma once
#include "rd_dsp.h"

namespace road {

constexpr int LO = 12, NV = 109, MAXG = 29, EX = 5, NB = 4, NO = 37, OFREE = 32, NBURST = 24, KINDS = 6;   // LO: the lowest note, C0

struct Ctl {
    float sr = 44100;
    int a = 0, serial = 1, freeKeys = 0, harm = 0, where = 0, detail = 1;
    float pickup = 0, pkey = 0, ptouch = 0, hammer = 0, felt = 0, reson = .45f, edge = .5f, lowcut = .3f, cwear = .3f, spot = .4f, close = .4f, coil = .5f, hum = 0, weight = 0, strike = 0, bright = .5f, curve = 0, dyn = .85f, floor = 0, human = .2f;
    float knock = .5f, tick = .5f, thump = .5f, keyup = .5f, ring = .5f, after = .5f, high = .5f, wear = .4f, detune = .3f, beat = .5f, stiff = 0;
    float bite = .5f, clang = .5f, length = 0, buzz = 0, board = .3f, width = 1, span = .3f, lows = 0, highs = 0;
    float sustain = 0, soft = 0, pnoise = .4f, release = .5f, dtone = .5f, linger = .5f, oring = .5f, otone = .5f, owide = .7f;
    bool sost = false;
    float mute = 0, tack = 0, paper = 0, ebow = 0, btone = .35f, vib = 0;
    float tune = 0, stretch = 1, bendRange = 2;
};

struct Kind {                                     // one harp and its hammers
    float len, yB, tB, hard, soft, mass, hyst, alpha, prompt, bassd, after, b3, afterDb, det, f1, Q, board, knock, mech, stretch, free, damp, speed, gain, bite;
    int single, triple;                           // the last key with one string, the first with three
};
inline const Kind& kind(int i)
{
    // len: bass strings against a concert grand's. yB, tB: stiffness of bass and treble (natural log). hard: the hammer's cover, octaves of K; soft: how much
    // flatter its force curve is than felt's (leather over urethane). prompt, bassd, after: decay rates. b3: loss that grows with f^2 (1e-9). det: unison
    // spread. f1, Q: the case. free: first key without a damper. single, triple: published for the stage grand (one string to F#2, two above, never three)
    static const Kind k[KINDS] = {
        //  len    yB     tB    hard  soft  mass  hyst alpha prompt bassd after b3  aftDb  det    f1   Q  board knock mech stretch free damp speed gain bite
        { .38f, -4.4f, .15f,  1.9f, .22f, .80f, .18f, 1.00f, .42f, .55f, .50f, 3.6f, -7, 1.0f, 105, 7,  1.0f, 1.0f, 1.0f, 1.35f, 92, 1.0f, .95f, 0, 1.2f, 42, 200 },   // Stage 88
        { .34f, -4.2f, .20f,  2.5f, .28f, .76f, .16f, 1.03f, .48f, .60f, .55f, 4.2f, -7, 1.3f, 125, 6,  1.2f, 1.2f, 1.2f, 1.45f, 92, 1.0f, .95f, 0, 1.3f, 42, 200 },   // Stage 73
        { .60f, -5.9f, .05f,  .4f,  0,    .85f, .35f, 1.03f, 1.15f, 1.2f, 1.15f, 9,  -11, 1.6f, 88, 20,  2.0f, 1.2f, 1.2f, 1.25f, 90, 1.1f, .92f, 0, 1.0f, 32, 49 },    // Road 88
        { .46f, -5.3f, .15f,  3.6f, .20f, .78f, .24f, 1.10f, 1.35f, 1.4f, 1.30f, 9,  -10, 2.6f, 110, 16, 2.1f, 1.7f, 1.6f, 1.40f, 88, 1.3f, .92f, 0, 1.2f, 34, 49 },    // Road 64
        { .56f, -5.8f, .10f, -1.6f, 0,    .92f, .45f, 1.05f, 1.45f, 1.5f, 1.35f, 16, -12, 1.8f, 85, 24,  2.6f, 1.5f, 1.7f, 1.30f, 88, 1.4f, .85f, 2, .8f, 30, 47 },     // Club Upright
        { 1.60f, -8.2f, -.2f, 2.4f, .15f, .90f, .18f, .92f, .30f, .45f, .32f, 2.0f, -7, .8f,  60, 10,  1.0f, .9f, .8f,  .70f, 92, 1.2f, 1.0f, 0, 1.6f, 43, 200 },     // Long Haul
    };
    return k[i < 0 ? 0 : i >= KINDS ? KINDS - 1 : i];
}

// tables over the keyboard: A0 A1 A2 A3 A4 A5 A6 A7 C8
inline float over(const float* t, float note)
{
    static const float at[9] = { 21, 33, 45, 57, 69, 81, 93, 105, 108 };
    note = clampf(note, 21, 108);
    int i = std::min(7, (int)((note - 21) / 12));
    return lerp(t[i], t[i + 1], (note - at[i]) / (at[i + 1] - at[i]));
}
inline float hash(int a, int b)                   // a fixed number, -1..1, for a pair
{
    uint32_t h = (uint32_t)a * 0x9E3779B1u ^ ((uint32_t)b + 0x7F4A7C15u) * 0x85EBCA6Bu;
    h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; h ^= h >> 15;
    return (float)(h >> 8) * (2.0f / 16777216.0f) - 1.0f;
}

inline float near2(float x) { x = clampf(x, -2, 2) * .5f; const float y = 1 + x * (.69315f + x * (.24023f + x * .0555f)); return y * y; }      // 2^x, small x, to a few thousandths

inline float hsum(v4 a) { return a[0] + a[1] + a[2] + a[3]; }
inline float vmax2(v4 x, v4 y) { const v4 e = x * x + y * y; return std::max(std::max(e[0], e[1]), std::max(e[2], e[3])); }

struct Strings {                                  // the string or strings of one key
    v4 x[MAXG], y[MAXG], c[MAXG], s[MAXG];        // the rotations as they turn now
    v4 w[MAXG], d[MAXG], dd[MAXG], dm[MAXG];      // angle a sample at rest; its own loss; the damper's; the palm's
    v4 m[MAXG], g[MAXG], q[MAXG], hold[MAXG];              // how well the coil hears it; what the hammer's push gives it; its share of the string's place under the hammer; the bow's
    int groups = 0, full = 0, ex = 0;             // the first ex groups: the second and third strings; then partials 1.., highest last
    bool on = false, down = false, latched = false, dying = false, free = false;
    int key = 0, young = 0;
    float note = 60, level = 0, peak = 0, l = 1, r = 1, out = 1, thr = 0, lift = 1, dmul = 1, mul = -1, vibPh = 0, nv = 0, tap = 0;
    // the hammer in flight or on the string
    bool hit = false; float yh = 0, vh = 0, F = 0, K = 0, p = 2.5f, im = 0, comp = 0, top = 0, hy = .3f, wait = 0, age = 0, longest = 0, grace = 0;
    float tackF = 0, tackPh = 0, tackK = 0, contact = 0;
    // bass: the tension's square and the wave along the string
    float bite = 0, hp = 0, hpK = 0, lz1 = 0, lz2 = 0, la = 0, lb = 0, lg = 0, buzz = 0, last = 0;
    float blend = 0, want = 0, mag = 0, w1 = 0, u = 0, lag = 0;           // the coil: its loudness, the note's angle a sample, how far the string is from rest, the voltage's slow part
    float pushK = 0, p1 = 0, p2 = 0;                // treble: the blunt push of the hammer itself hardly leaves a stiff bridge
};

struct Burst { float wait = 0, env = 0, k = 0, lo = 0, hi = 0, dull = 1 /* a second low-pass: a thud has no hiss in it */, z0 = 0, z1 = 0, z2 = 0, board = 0, l = 0, r = 0; };      // a short noise: hammer, key, damper, pedal

struct Piano {
    Ctl ctl;
    Rng rng;
    Kind kd;
    Strings str[NV];
    Burst bur[NBURST]; int burNext = 0;
    float bend = 0, damper = 1;                    // damper: 1 = down on the strings, 0 = up
    int sounding = 0, used = 0, dropped = 0;
    float shown[128] = {}, struck[128] = {};
    float loudestDrop = 0;                         // for the probe
    // board
    v4 bx[NB], by[NB], bc[NB], bs[NB], bl[NB], br[NB], bi[NB];
        float ez[2] = {}, hz[2] = {}, hz2[2] = {}, boardSeen[8] = { -9 };
    float cx[2] = {}, cy[2] = {}, cutNow = .3f, blend = 0, humP = 0, humE = 0;     // the coil's own ringing; the blend as it is now
    // open strings
    v4 hx[NO], hy[NO], hc[NO], hs[NO], hl[NO], hr[NO], hi[NO], hf[NO], hd[NO];
    float openE = 0, openTop = 0, openSeen = -1, openLift = 0, reson = 0;
    float presses = 0;                             // the pedal's own whoosh

    void reset(float sr)
    {
        ctl.sr = sr; rng.s = 0x2545F491u; kd = kind(ctl.a);
        for (auto& v : str) { v = Strings{}; std::memset(v.x, 0, sizeof v.x); std::memset(v.y, 0, sizeof v.y); }
        for (auto& b : bur) b = Burst{};
        v4* z[] = { bx, by, bc, bs, bl, br, bi }; for (v4* a : z) std::memset(a, 0, sizeof(v4) * NB);
        v4* h[] = { hx, hy, hc, hs, hl, hr, hi, hf, hd }; for (v4* a : h) std::memset(a, 0, sizeof(v4) * NO);
        std::memset(shown, 0, sizeof shown); std::memset(struck, 0, sizeof struck);
        for (int m = 0; m < 2; ++m) ez[m] = hz[m] = hz2[m] = cx[m] = cy[m] = 0;
        blend = ctl.pickup; humP = humE = 0;
        bend = 0; damper = 1 - ctl.sustain; sounding = used = dropped = 0; boardSeen[0] = -9; openSeen = -1; openE = openTop = 0; openLift = 0; reson = ctl.reson; loudestDrop = 0;
    }

    int budget() const { return ctl.detail == 0 ? 220 : ctl.detail == 1 ? 420 : 640; }

    static void sincos4(v4 a, v4& sn, v4& cs)      // good to 1e-6 up to 1.6 radians
    {
        const v4 q = a * a;
        sn = a * (1.0f - q * (1.0f / 6 - q * (1.0f / 120 - q * (1.0f / 5040 - q * (1.0f / 362880)))));
        cs = 1.0f - q * (.5f - q * (1.0f / 24 - q * (1.0f / 720 - q * (1.0f / 40320 - q * (1.0f / 3628800)))));
    }
    void turn(Strings& v)                          // pitch and every loss -> rotations
    {
        const v4 lim = splat(1.48f), one = splat(1.0f), half = splat(.5f);
        const float bow = (v.down || v.latched) && !v.dying ? ctl.ebow : 0, palm = ctl.mute > .004f ? ctl.mute * ctl.mute : 0, damp = v.lift * v.dmul;
        for (int g = 0; g < v.groups; ++g)
        {
            v4 a = v.w[g] * v.mul;
            a = a < lim ? a : lim;
            v4 sn, cs;
            sincos4(a, sn, cs);
            v4 loss = v.d[g] * (one - v.hold[g] * bow) + v.dd[g] * damp + v.dm[g] * palm;
            loss = loss < half ? loss : half;
            const v4 r = one - loss * (one - loss * .5f);
            v.c[g] = cs * r; v.s[g] = sn * r;
        }
    }

    // over the budget: the quietest top four partials of a string set go. Keys struck in the last moment are left alone.
    void drop()
    {
        int best = -1; float q = 1e30f;
        for (int i = 0; i < NV; ++i)
        {
            Strings& s = str[i];
            if (!s.on || s.groups <= s.ex + 2) continue;
            const float e = vmax2(s.x[s.groups - 1], s.y[s.groups - 1]) * s.out * s.out + (s.young > 0 ? 1e6f : 0);
            if (e < q) { q = e; best = i; }
        }
        if (best < 0) { used = 0; return; }
        Strings& s = str[best];
        if (s.young <= 0) loudestDrop = std::max(loudestDrop, q);
        --s.groups; --used; ++dropped;
        s.x[s.groups] = s.y[s.groups] = splat(0);
    }
    static void hush(Strings& s, float seconds, float sr) { s.dying = true; s.down = s.latched = false; s.lift = 1; for (int g = 0; g < s.full; ++g) s.dd[g] = splat(6.9f / (seconds * sr)); s.dmul = 1; s.mul = -1; }

    bool prepared(int note) const
    {
        switch (ctl.where) { case 1: return note < 60; case 2: return note >= 60; case 3: return note & 1; case 4: return hash(note, 4242) > .1f; default: return true; }
    }
    static float register_(float note, float c) { return note > 60 ? 1 : lerp(c, 1, sat((note - 24) / 36)); }

    // a hammer at the strings of `note` (12..120, a whole note; `pitch` carries the temperament). vel 0..1
    void strike(int key, int noteI, float cents, float vel, float tapSeconds = 0)
    {
        if (noteI < LO || noteI >= LO + NV) return;
        const Ctl& q = ctl;
        const float sr = q.sr, dt = 1 / sr, note = (float)noteI;
        Strings& s = str[noteI - LO];
        kd = kind(q.a);
        boardUpdate();
        const int me = q.serial * 131 + noteI;                                    // what is odd about this key of this piano
        const float wear = q.wear * 2.5f, hu = q.human;                            // 1 at the default
        const bool prep = prepared(noteI);
        const float felt = prep ? q.felt : 0, tack = prep ? q.tack : 0, paper = prep ? q.paper : 0;

        // ---- the string --------------------------------------------------------------------------------------------------------
        static const float tLen[9] = { 2.02f, 1.75f, 1.30f, .78f, .395f, .205f, .108f, .060f, .052f }, tTen[9] = { 1300, 1000, 850, 750, 700, 690, 680, 650, 650 };
        static const float tStretch[9] = { -28, -13, -5, -1.5f, 0, 3, 9, 22, 30 };
        static const float tAlpha[9] = { .12f, .12f, .12f, .12f, .115f, .10f, .08f, .065f, .0625f };
        static const float tDet[9] = { 1.6f, 1.8f, 1.3f, .7f, .6f, .6f, .65f, .9f, 1.1f };
        static const float tB3[9] = { .32f, .3f, .3f, .3f, .4f, .8f, 1.0f, 1.2f, 1.2f };
        static const float tPrompt[9] = { 4, 4, 5, 11.5f, 14.0f, 17.0f, 24.0f, 40, 50 }, tAfter[9] = { 1.2f, 1.3f, 1.6f, 2, 2.5f, 4, 8, 18, 25 };
        const float bassy = sat((60 - note) / 36);                                  // 1 in the bottom octaves
        const float lenK = kd.len * std::exp2(.9f * q.length);
        const float L = over(tLen, note) * lerp(1, lenK, bassy), T = over(tTen, note);
        const float off = over(tStretch, note) * kd.stretch * q.stretch + cents + q.tune + wear * .5f * hash(me, 1);
        const float f1 = 440.0f * std::exp2((note - 69) / 12 + off / 1200);
        float B = std::exp(9.26e-2f * note - 13.64f + kd.tB) + std::exp(-.089f * note + kd.yB - 1.6f * std::log(std::max(.2f, std::exp2(.9f * q.length))) * bassy);
        if (kd.single > 40 && kd.len < 1)                                            // short wound strings: owners measured 7e-4 at the bottom and 1.1e-3 an octave up
            B = std::exp(9.26e-2f * note - 13.64f + kd.tB) + (kd.len < .36f ? 1.3e-3f : 1.05e-3f) * std::exp(-.5f * (note - 42) * (note - 42) / 256) * std::exp2(-2.1f * q.length * bassy);
        B *= std::exp2(5.0f * q.stiff) * (1 + .06f * wear * hash(me, 2));
        B = clampf(B, 0, .12f);
        const float n0 = 1 / std::sqrt(1 + B);                                      // the first partial is the note
        const float w1 = 2 * kPi * f1;
        const float mass = T / (4 * L * f1 * f1);                                   // one string's mass
        int wires = noteI <= kd.single ? 1 : noteI < kd.triple ? 2 : 3;
        float alpha = over(tAlpha, note) * kd.alpha * std::exp2(1.1f * q.strike) * (1 + .03f * wear * hash(me, 3) + .02f * hu * rng.bi());
        alpha = clampf(alpha, .015f, .5f);

        // ---- the hammer --------------------------------------------------------------------------------------------------------
        static const float tHam[9] = { 11.0f, 10.1f, 9.3f, 8.5f, 7.7f, 6.9f, 6.2f, 5.5f, 5.3f }, tK[9] = { 7.7f, 8.25f, 8.9f, 9.6f, 10.2f, 10.7f, 11.15f, 11.3f, 11.6f };
        static const float tP[9] = { 2.2f, 2.25f, 2.35f, 2.45f, 2.6f, 2.65f, 2.6f, 2.5f, 2.5f };
        float v = std::pow(clampf(vel, .004f, 1), std::exp2(1.3f * q.curve));
        v = q.floor + (1 - q.floor) * v;
        v = clampf(v * (1 + .05f * hu * rng.bi()) + .015f * hu * rng.bi(), .004f, 1);
        // the key's velocity number is a logarithm of the hammer's speed: 33 dB of sound from ppp to fff at Dynamics 100
        const float span = 37.0f * q.dyn;
        float speed = 2.9f * dB(span * (v - .80f)) * kd.speed;
        const float una = q.soft * q.soft * (3 - 2 * q.soft);
        const float struckWires = wires > 1 ? (float)wires - una * (wires == 3 ? 1.0f : .45f) : 1.0f;
        const float mh = over(tHam, note) * .001f * kd.mass * std::exp2(1.2f * q.weight) / struckWires;       // grams a string gets
        const float mid = sat((note - 28) / 22);                                     // the bass keeps softer felt: harder, and the first echo from the near end throws the hammer off
        float hard = kd.hard + lerp(1.2f, 2.0f, mid) * sat((96 - note) / 24) + 3.6f * q.hammer - 9.5f * felt * (1 - .25f * felt) - (wires == 2 ? 4.0f : 1.8f) * una + 6.5f * tack + .5f * wear * hash(me, 4) * .5f;
        hard += (1 - .8f * kd.soft) * ((q.bright - .5f) * 2.6f + lerp(.3f, 1.0f, mid) * sat((90 - note) / 20) - .95f * sat((note - 68) / 26)) * std::log2(std::max(.02f, speed / 1.8f));
        float pw = over(tP, note) - kd.soft - .5f * felt - .5f * tack;
        const float K = std::pow(10.0f, over(tK, note)) * std::exp2(hard);          // N / m^p
        // ---- partials ---------------------------------------------------------------------------------------------------------
        const int most = std::min((MAXG - EX) * 4, (q.detail == 0 ? 64 : 96) - (note > 40 ? 32 * (note > 52) : 0));
        const float top = std::min(10200.0f, .232f * sr);
        const float ringK = std::exp2(-(q.ring - .5f) * 5.0f) / 8.686f, bassK = 1 + (kd.bassd - 1) * bassy;
        const float odd = std::exp2(.35f * wear * hash(me, 5));                      // some keys simply sing longer
        const float pr = over(tPrompt, note) * kd.prompt * bassK * ringK * odd, af = over(tAfter, note) * kd.after * bassK * ringK * odd * std::exp2(-(q.after - .5f) * 1.5f);
        const float b3 = kd.b3 * 1e-9f * std::exp2(-(q.high - .5f) * 5.0f) * (1 + 2.5f * felt) * 39.478f * over(tB3, note);
        const float wide = lerp(.009f, .0035f, sat((note - 24) / 72)) / L * kPi * .5f;  // the felt touches some of the string, not a point
        static const float tStop[9] = { .85f, .75f, .50f, .30f, .20f, .13f, .12f, .12f, .12f };
        const float stop = over(tStop, note) * kd.damp * std::exp2((q.release - .5f) * 5.0f), low3 = 1 + 1.6f * q.linger * bassy;
        const int nodeOf = q.harm == 0 || !prep ? 0 : q.harm + 1;
        const float bowK = 1.6f + 16.0f * q.btone * q.btone, u = sat(q.detune * kd.det / 1.6f - .25f);     // u: strings so far apart that they stop sharing
        const float spot = .05f * std::exp2(3.3f * q.spot) * (1 + .05f * wear * hash(me, 10)), see = lerp(.010f, .030f, sat((note - 30) / 60));   // where the coil sits, and how much string it sees
        float W[96], D[96], G[96], Q[96], M[96];
        int count = 0; float comp = 0, sn = 0, cn = 1;
        const float ca = std::cos(kPi * alpha), sa = std::sin(kPi * alpha);
        const float gk = 2 * dt / (mass * w1);
        for (int k = 1; k <= most; ++k)
        {
            const float kk = (float)k, st = std::sqrt(1 + B * kk * kk) * n0;
            float ratio = kk * st;
            const float f = f1 * ratio;
            if (f > top && k > 1) break;
            { const float t = ca * sn + sa * cn; cn = ca * cn - sa * sn; sn = t; }
            const float fw = kk * wide, f2 = std::min(fw * fw, 9.0f), a = sn * (1 - f2 * (1.0f / 6 - f2 * (1.0f / 120 - f2 * (1.0f / 5040))));
            // the board takes more at some frequencies than at others, and it is the same board for every key
            const float lf = (fastLog2(f) - 4) * 6, li = std::floor(lf); const int t0 = std::min(62, std::max(0, (int)li));
            const float take = lerp(takes[t0], takes[t0 + 1], clampf(lf - li, 0, 1));
            float rate = pr * take * near2(.4f * wear * hash(me, 20 + k)) + b3 * f * f;
            float gain = 1;
            if (nodeOf && k % nodeOf) { gain = .12f; rate += 90; }
            W[count] = w1 * dt * ratio; D[count] = rate * dt; G[count] = a * gk * kk / ratio * gain; Q[count] = a / kk;
            { const float z = kk * see; M[count] = std::sin(kPi * std::min(spot, .5f) * kk) / (1 + z * z); } ++count;
            if (k > 10 && rate > 6.9f / .010f) break;
        }
        {                                                                            // the faster partials, carried or not, just let the string give way
            const float a = kPi * alpha, k2 = 2 / (mass * w1 * w1), first = (float)(std::min(count, PUSH * 4) + 1);
            comp = k2 * .5f * (1 / (first - .5f) - 1 / (first + 60)) * (1 - .6f * std::exp(-a * first));
        }
        // which groups: second strings, third strings, then all partials
        const int e2 = q.detail == 0 ? 2 : 3, e3 = wires == 3 ? (q.detail == 0 ? 1 : 2) : 0;
        const int ex = wires == 1 ? 1 : e2 + e3;                                     // a single string still swings two ways
        const int groups = ex + (count + 3) / 4;
        if (s.on && (s.ex != ex || s.dying)) { for (int g = 0; g < MAXG; ++g) s.x[g] = s.y[g] = splat(0); s.hp = s.lz1 = s.lz2 = 0; }
        const bool was = s.on;
        if (!s.on) { std::memset(s.x, 0, sizeof s.x); std::memset(s.y, 0, sizeof s.y); s.hp = s.lz1 = s.lz2 = s.last = s.p1 = s.p2 = s.u = 0; s.lift = s.on ? s.lift : 0; s.peak = s.level = 0; s.vibPh = rng.uni(); }
        const float det = over(tDet, note) * kd.det * std::pow(q.detune / .3f, 1.5f) * lerp(.5f, 1, u), afterG = dB(kd.afterDb + 4.0f + 9 * (q.after - .5f) + 3 * una + 3 * sat((note - 70) / 24)) , thirdG = lerp(.40f, .8f, u) * q.beat * 1.6f * (1 - .45f * (1 - u) * sat((note - 66) / 20));
        const float promptG = dB(-5.0f * una);
        for (int g = 0; g < groups; ++g)
            for (int e = 0; e < 4; ++e)
            {
                const bool second = g < (wires == 1 ? 1 : e2), third = !second && g < ex;
                const int k = second ? g * 4 + e : third ? (g - e2) * 4 + e : (g - ex) * 4 + e;
                const bool ok = k < count;
                float wv = 0, dv = .01f, gv = 0, qv = 0, stopk = 1, mv = 0;
                if (ok)
                {
                    wv = W[k]; dv = D[k]; gv = G[k]; mv = M[k];
                    if (second || third)
                    {
                        // one offset for the whole string (its tuning) and a little of its own for each partial (what the bridge does to it)
                        const float cts = det * ((second ? 1.0f : -.8f) * (1 + .35f * hash(me, second ? 6 : 7)) + .35f * hash(me, (second ? 200 : 300) + k));
                        wv *= 1 + cts * 5.7762e-4f;
                        const float bend3 = b3 * f1 * f1 * (float)((k + 1) * (k + 1)), slow = (af * near2(.4f * wear * hash(me, 400 + k)) + bend3 * .6f) * dt;
                        if (second) { dv = lerp(slow, .5f * (slow + D[k]), u); gv *= lerp(afterG, .95f, u) * (wires == 3 ? 1.0f : .3f + 1.4f * q.beat); }
                        else { dv = lerp(D[k] * .72f, .5f * (slow + D[k]), u); gv *= thirdG; }
                    }
                    else { gv *= promptG; qv = Q[k]; }
                    const float kk = (float)(k + 1);
                    stopk = 1 + (.04f + .30f * q.dtone * q.dtone * 2) * (kk - 1); stopk = std::min(stopk, 9.0f);
                    if (k < 3) stopk /= low3;
                }
                const float kk = (float)(k + 1);
                s.w[g][e] = wv; s.d[g][e] = std::min(.4f, dv); s.g[g][e] = gv; s.q[g][e] = qv; s.m[g][e] = mv;
                s.dd[g][e] = 6.9f / (stop * sr) * stopk; s.dm[g][e] = 6.9f / (.10f * sr) * (.5f + .5f * std::min(kk, 12.0f)) * (note > 84 ? 2.0f : 1.0f);
                const float bk = kk / bowK; s.hold[g][e] = (g < ex ? .8f : 1.0f) / (1 + bk * bk * bk * bk);      // the bow holds one string; its neighbours give up slowly, so they cannot turn against it for good
            }
        // ---- set it going ------------------------------------------------------------------------------------------------------
        used += groups - (s.on ? s.groups : 0);
        s.ex = ex; s.full = s.groups = groups; s.on = s.down = true; s.dying = false; s.key = key; s.note = note; s.young = (int)(.08f * sr); s.tap = tapSeconds * sr;
        s.free = q.freeKeys == 2 || (q.freeKeys == 0 && note >= kd.free);
        s.dmul = 1; s.mul = -1; s.lift = std::min(s.lift, .25f);
        while (used > budget()) { const int had = used; drop(); if (used >= had) break; }
        retire();
        s.hit = true; s.vh = speed; s.F = 0; s.top = 0; s.age = 0; s.grace = 0; s.K = K; s.p = pw; s.im = 1 / mh; s.comp = comp + dt * dt * s.im; s.hy = clampf(kd.hyst + .25f * felt, 0, .8f);
        s.longest = .016f * sr; s.contact = 0;
        float place = 0;
        for (int g = s.ex; g < s.groups; ++g) place += hsum(s.q[g] * s.x[g]);
        s.yh = place;
        // a tack: a very short metal blow on top of the felt's
        s.tackF = tack * tack * .55f * mh * speed / (.00016f); s.tackPh = tack > .01f ? 0.0f : 1.0f; s.tackK = 1 / (.00032f * sr);

        // ---- how loud, where -------------------------------------------------------------------------------------------------------
        static const float tLoud[9] = { 7, 5.5f, 3, -.5f, -.5f, 2, 2.5f, 10.5f, 12.5f };
        const float make = kd.gain + 5.0f * felt - 5.0f * tack + over(tLoud, note) + (note < 60 ? q.lows * 9 * sat((60 - note) / 18) : q.highs * 9 * sat((note - 60) / 18)) + .9f * wear * hash(me, 8) - (wires == 3 ? 1.8f : 3.4f) * una;
        s.out = struckWires / (float)wires * lerp(1, 3, sat((note - 22) / 34)) * T * kPi / L * dB(make) * LOUD;
        s.thr = 5.3e-6f / s.out; s.thr *= s.thr;
        const float where = clampf((note - 64) / 44, -1, 1) * q.span * .85f;
        s.out *= 1 + .55f * q.cwear * hash(me, 11);                                  // no two crystals alike
        s.mag = 1.55f * std::exp2(1.2f * (q.close - .45f)) * lerp(.62f, 1, sat((note - 34) / 22))      // a coil does not see copper: the wound strings are quieter
              * (1 + .10f * hash(q.serial, noteI < 46 ? 61 : noteI < 72 ? 62 : 63));                       // three bars lie end to end, never quite level
        s.want = clampf(q.pickup + q.pkey * (note - 60) / 30 + q.ptouch * (v - .55f) * 1.8f, 0, 1) - q.pickup; if (!was || s.level < 1e-4f) s.blend = clampf(q.pickup + s.want, 0, 1); s.w1 = w1 * dt; s.lag = onePole(14, sr);
        s.l = std::sqrt(.5f * (1 - where)) * 1.4142f; s.r = std::sqrt(.5f * (1 + where)) * 1.4142f;
        s.bite = q.bite * q.bite * 4 * kd.bite * sat((54 - note) / 10); s.hpK = onePole(420, sr);
        const float lf = std::min(17.2f * f1 * (1 + .04f * hash(me, 9)), 3500.0f), la = 2 * kPi * lf / sr, lr = std::exp(-6.9f / (.28f * sr));
        s.la = 2 * lr * std::cos(la); s.lb = lr * lr; s.lg = q.clang * q.clang * 4 * kd.bite * sat((52 - note) / 12) * (1 - lr) * 2.2f;
        s.pushK = note > 58 ? onePole(f1 * .5f * sat((note - 58) / 22), sr) : 0;
        s.buzz = std::max(paper, note < 60 ? q.buzz : 0.0f);
        // ---- what goes with it: the noises -------------------------------------------------------------------------------------------
        const float sp = speed / 3.4f, mech = kd.mech * dB(9 * felt), treb = sat((note - 78) / 24);
        const float kn = q.knock * q.knock * 4 * kd.knock * std::pow(sp, 1.75f) * (1 + 1.4f * treb);
        noise(0, .0028f + .0022f * sat((66 - note) / 40), 90, 1100 + 900 * treb, kn * .115f, kn * .012f, s);
        const float tk = q.tick * q.tick * 4 * std::pow(sp, 1.6f) * lerp(1, .35f, felt) * mech;
        noise(0, .0016f, 1100, 4200, 0, tk * .022f, s);
        const float th = q.thump * q.thump * 4 * mech * (.15f + .85f * std::pow(sp, .75f));       // the key reaches its bed: after a soft hammer, with a loud one
        noise(.021f * sat(1 - sp * 1.6f) * sr, .011f, 45, 260, th * .036f, 0, s);
        if (noteI < 128) struck[noteI] = 1;
        sounding = std::max(sounding, 1);
    }
    static constexpr float LOUD = 8.9e-3f;

    void noise(float wait, float seconds, float low, float high, float board, float direct, const Strings& s)
    {
        if (board + direct < 1e-5f) return;
        busy = true;
        Burst& b = bur[burNext]; burNext = (burNext + 1) % NBURST;
        b = Burst{}; b.wait = wait; b.env = 1; b.k = timeCoef(seconds, ctl.sr); b.lo = onePole(low, ctl.sr); b.hi = onePole(high, ctl.sr); b.dull = high < 600 ? onePole(high * 1.6f, ctl.sr) : 1; b.board = board; b.l = direct * s.l; b.r = direct * s.r;
    }

    void retire()                                   // 32 fingers' worth: past that the quietest set that nobody holds starts to fade
    {
        int live = 0, best = -1; float q = 1e30f;
        for (int i = 0; i < NV; ++i)
        {
            const Strings& s = str[i];
            if (!s.on || s.dying) continue;
            ++live;
            const float e = s.level + (s.down ? .4f : 0) + (s.young > 0 ? 9 : 0);
            if (e < q) { q = e; best = i; }
        }
        if (live > (ctl.detail == 2 ? 44 : 32) && best >= 0) hush(str[best], .12f, ctl.sr);
    }

    // ---- keys and feet -------------------------------------------------------------------------------------------------------------
    void letGo(int noteI, float vel)
    {
        if (noteI < LO || noteI >= LO + NV) return;
        Strings& s = str[noteI - LO];
        if (!s.on || !s.down) return;
        s.down = false; s.mul = -1; s.tap = 0;
        const float kn = ctl.keyup * ctl.keyup * 4 * kd.mech * dB(9 * ctl.felt * .6f) * (.35f + .9f * vel);
        const bool lands = !s.free && damper > .4f && !s.latched;                        // the damper lands: a short "zzp" that the string's own swing makes louder
        const float bassy = sat((72 - s.note) / 40);
        if (lands) noise(.004f * ctl.sr, .018f + .018f * bassy, 200, 1500, kn * (.004f + .010f * bassy), kn * .0016f * (.4f + bassy), s);
        noise(.012f * ctl.sr, .009f, 50, 380, kn * .014f, 0, s);
    }
    void sostenuto(bool on) { for (auto& s : str) if (s.on) { const bool was = s.latched; s.latched = on && s.down && !s.dying; if (was != s.latched) s.mul = -1; } }
    void allOff(bool now)
    {
        for (auto& s : str) if (s.on) { s.down = s.latched = s.free = false; s.hit = false; s.mul = -1; hush(s, now ? .03f : .18f, ctl.sr); }
        if (now) for (auto& b : bur) b.env = 0;
        for (int g = 0; g < NO; ++g) { hx[g] *= .05f; hy[g] *= .05f; }
    }
    void pedalNoise(bool down)
    {
        const float a = ctl.pnoise * ctl.pnoise * 4 * std::sqrt(kd.mech) * dB(5 * ctl.felt);
        Strings mid; mid.l = mid.r = 1;
        if (down) { noise(0, .11f, 60, 420, a * .0055f, a * .00035f, mid); noise(.02f * ctl.sr, .06f, 200, 900, a * .0022f, 0, mid); }
        else noise(0, .035f, 50, 320, a * .018f, 0, mid);
    }

    // ---- slow things ---------------------------------------------------------------------------------------------------------------
    void boardUpdate()
    {
        const Ctl& q = ctl;
        const float now[8] = { (float)q.a, 0, 0, 0, q.board, (float)q.serial, 0, q.sr };
        bool same = true;
        for (int i = 0; i < 8; ++i) { same = same && now[i] == boardSeen[i]; boardSeen[i] = now[i]; }
        if (same) return;
        kd = kind(q.a);
        for (int i = 0; i < 64; ++i) takes[i] = std::exp2(.40f * hash(q.serial, 900 + i));
        for (int i = 0; i < NB * 4; ++i)
        {
            const float t = ((float)i + .35f * hash(q.a * 64 + i, 5000 + q.serial)) / (NB * 4 - 1.0f);
            const float f = std::min(kd.f1 * std::pow(9.5f, std::max(0.0f, t)), .2f * q.sr), a = 2 * kPi * f / q.sr, r = std::exp(-kPi * f / (kd.Q * q.sr));
            const int g = i >> 2, e = i & 3;
            bc[g][e] = r * std::cos(a); bs[g][e] = r * std::sin(a); bi[g][e] = 2 * (1 - r);
            const float gain = .34f * kd.board * q.board * (1 + .35f * hash(i, 77 + q.serial)) * (hash(i, 11 + q.serial) > 0 ? 1.0f : -1.0f), pn = .35f * hash(i & ~1, 33 + q.serial) * (i & 1 ? -1.0f : 1.0f);
            bl[g][e] = gain * (1 - pn); br[g][e] = gain * (1 + pn);
        }
    }
    float takes[64] = {};                          // how much faster than average the frame drains a string, six places an octave from 16 Hz
    void openUpdate(int n)
    {
        const Ctl& q = ctl;
        const float now = q.oring * 7 + q.otone * 131 + q.owide * 1709 + (float)(q.a * 11) + q.tune * 17 + q.stretch * 3 + (float)q.serial + q.sr;
        const float lifted = 1 - damper;
        const bool move = std::fabs(lifted - openLift) > .002f || (lifted != openLift && (lifted == 0 || lifted == 1));
        if (now == openSeen && !move) return;
        openSeen = now; openLift = lifted;
        (void)n;
        static const float tStop[9] = { .85f, .75f, .50f, .30f, .20f, .13f, .12f, .12f, .12f };
        static const float tStretch[9] = { -28, -13, -5, -1.5f, 0, 3, 9, 22, 30 };
        const float eng = std::pow(1 - lifted, 2.5f);
        for (int i = 0; i < NO * 4; ++i)
        {
            const int g = i >> 2, e = i & 3;
            // 28..91 first partials, 28..91 second; then the strings no damper reaches
            const bool top = g >= OFREE;
            const float note = top ? 89.0f + (float)(i - OFREE * 4) : 28.0f + (float)(i & 63), k = !top && i >= 64 ? 2.0f : 1.0f;
            const float f = std::min(k * 440 * std::exp2((note - 69) / 12 + (over(tStretch, note) * q.stretch * kd.stretch + q.tune + .8f * hash(i, 71 + q.serial) * (1 + .4f * kd.det)) / 1200), .22f * q.sr), a = 2 * kPi * f / q.sr;
            const float t = clampf(9.5f * std::exp2((50 - note) / 20) * std::exp2((q.oring - .5f) * 5) / (.5f * (kd.prompt + 1)) / (k > 1 ? 1.5f : 1.0f), .08f, 40);
            float rate = 6.9f / (t * q.sr);
            if (!top) rate += eng * 6.9f / (over(tStop, note) * q.sr);
            const float r = std::exp(-rate);
            hc[g][e] = r * std::cos(a); hs[g][e] = r * std::sin(a);
            const float where = clampf((note - 62) / 40, -1, 1) * q.owide * .8f, tone = std::exp2((note + 12 * (k - 1) - 62) / 12 * (q.otone - .62f) * 1.5f) * (k > 1 ? .7f : 1.0f);
            hl[g][e] = tone * (1 - where); hr[g][e] = tone * (1 + where);
            hi[g][e] = 44.1f * .0022f / q.sr * 1000 * (.8f + .4f * hash(i, 17)) * .025f;
        }
    }

    // ---- the sound ------------------------------------------------------------------------------------------------------------------
    // While a hammer touches the strings: one sample at a time, but only with the partials slow enough to throw it back (the first
    // PUSH groups). The faster ones just give way (Strings::comp) and are driven afterwards by the push that came out of it.
    static constexpr int PUSH = 6;
    void hammerStep(Strings& s, v4* acc, v4* coil, int n)
    {
        const float dt = 1 / ctl.sr;
        const int a0 = s.ex, a1 = std::min(s.groups, s.ex + PUSH);
        v4 X[PUSH], Y[PUSH], F[TICK];
        for (int g = a0; g < a1; ++g) { X[g - a0] = s.x[g]; Y[g - a0] = s.y[g]; }
        for (int k = 0; k < n; ++k)
        {
            float f0 = s.F;
            if (s.tackPh < 1) { f0 += s.tackF * 4 * s.tackPh * (1 - s.tackPh); s.tackPh += s.tackK; }
            F[k] = splat(f0);
            v4 sum = splat(0), pl = splat(0), cl = splat(0);
            for (int g = a0; g < a1; ++g)
            {
                const v4 x = X[g - a0], y = Y[g - a0] - s.g[g] * F[k];
                sum += x; cl += s.m[g] * y;
                const v4 a = s.c[g] * x - s.s[g] * y;
                Y[g - a0] = s.s[g] * x + s.c[g] * y; X[g - a0] = a;
                pl += s.q[g] * a;
            }
            acc[k] = sum; coil[k] = cl;
            if (!s.hit) { s.F = 0; continue; }
            s.vh -= s.F * s.im * dt; s.yh += s.vh * dt;
            const float eta = s.yh - hsum(pl);
            s.age += 1;
            if (eta > 0)
            {
                // how hard the felt pushes when it is this deep, given that the push itself lets it out again (Newton, from the last sample's)
                float f = s.F;
                for (int i = 0; i < 2; ++i)
                {
                    const float e = eta - s.comp * f;
                    if (e <= 1e-9f) { f = f > 0 ? f * .5f : 0; continue; }
                    const float pushes = s.K * fastPow(e, s.p), slope = pushes * s.p / e;
                    f = std::max(0.0f, f - (f - pushes) / (1 + s.comp * slope));
                }
                f = std::min(f, eta / s.comp);
                s.top = std::max(s.top, eta);
                s.F = f * (1 - s.hy * (1 - eta / s.top));                    // felt gives back less than it took
                s.contact += 1; s.grace = 0;
            }
            else { s.F = 0; if (s.top > 0) s.grace += 1; }
            if ((s.grace > .0012f * ctl.sr && s.vh < 0) || s.grace > .004f * ctl.sr || s.age > s.longest) { s.hit = false; s.F = 0; }
        }
        for (int g = a0; g < a1; ++g) { s.x[g] = X[g - a0]; s.y[g] = Y[g - a0]; }
        for (int part = 0; part < 2; ++part)
            for (int g = part ? a1 : 0, to = part ? s.groups : a0; g < to; g += 2)
            {
                const bool two = g + 1 < to;
                const v4 z = splat(0);
                v4 x0 = s.x[g], y0 = s.y[g], x1 = two ? s.x[g + 1] : z, y1 = two ? s.y[g + 1] : z;
                const v4 m0 = s.m[g], m1 = two ? s.m[g + 1] : z, c0 = s.c[g], s0 = s.s[g], g0 = s.g[g], c1 = two ? s.c[g + 1] : z, s1 = two ? s.s[g + 1] : z, g1 = two ? s.g[g + 1] : z;
                for (int k = 0; k < n; ++k)
                {
                    acc[k] += x0 + x1;
                    y0 -= g0 * F[k]; y1 -= g1 * F[k]; coil[k] += m0 * y0 + m1 * y1;
                    const v4 a = c0 * x0 - s0 * y0, b = c1 * x1 - s1 * y1;
                    y0 = s0 * x0 + c0 * y0; y1 = s1 * x1 + c1 * y1;
                    x0 = a; x1 = b;
                }
                s.x[g] = x0; s.y[g] = y0; if (two) { s.x[g + 1] = x1; s.y[g + 1] = y1; }
            }
    }

    void render(float* L, float* R, int n)
    {
        const Ctl& q = ctl;
        boardUpdate();
        const float want = 1 - sat(q.sustain);
        damper += (want - damper) * std::min(1.0f, (float)n / ((want < damper ? .018f : .014f) * q.sr));
        if (std::fabs(want - damper) < .001f) damper = want;
        openUpdate(n);
        reson += (q.reson - reson) * std::min(1.0f, (float)n / (.02f * q.sr));
        const float eng = damper <= 0 ? 0 : damper * damper * std::sqrt(damper), engK = std::min(1.0f, (float)n / (.011f * q.sr));
        const float vib = q.vib > .004f ? .40f * q.vib * q.vib : 0, bendSt = bend * q.bendRange;
        const float live = q.mute * 3 + q.ebow * 11;
        const bool dirty = std::fabs(live - liveSeen) > .004f;
        if (dirty) liveSeen = live;
        float mL[TICK] = {}, mR[TICK] = {}, mB[TICK] = {}, gL[TICK] = {}, gR[TICK] = {};      // crystals left and right, everything the wood gets, coils left and right
        sounding = 0; used = 0;
        std::memset(shown, 0, sizeof shown);
        for (int g = 0; g < NO; ++g) hf[g] = splat(1);
        for (int i = 0; i < NV; ++i)
        {
            Strings& s = str[i];
            if (!s.on) continue;
            if (s.tap > 0 && (s.tap -= (float)n) <= 0) letGo(i + LO, .5f);
            if (s.young > 0) s.young -= n;
            // the damper: up while the key, a pedal or the string's place says so
            if (!s.dying)
            {
                const float to = s.down || s.latched || s.free ? 0.0f : eng;
                if (std::fabs(to - s.lift) > 1e-3f || (to != s.lift && to == 0)) { s.lift += (to - s.lift) * engK; if (std::fabs(to - s.lift) < 2e-3f) s.lift = to; s.mul = -1; }
            }
            float semi = bendSt;
            if (vib > 0) { s.vibPh += 5.1f * (float)n / q.sr; s.vibPh -= std::floor(s.vibPh); semi += vib * sinT(s.vibPh); }
            const float mul = std::fabs(semi) < 2e-4f ? 1.0f : std::exp2(semi / 12);
            if (dirty || s.mul < 0 || std::fabs(mul - s.mul) > 1e-6f) { s.mul = mul; turn(s); }

            const float bTo = clampf(q.pickup + s.want, 0, 1), b0 = s.blend, bStep = (bTo - b0) * std::min(1.0f, (float)n / (.015f * q.sr)) / (float)n;
            s.blend = std::fabs(bTo - b0) < 1e-4f ? bTo : b0 + bStep * (float)n;
            const bool coilOn = b0 > .002f || bTo > .002f;
            v4 acc[TICK], coil[TICK];
            if (s.hit || s.tackPh < 1) hammerStep(s, acc, coil, n);
            else
            {
                for (int k = 0; k < n; ++k) acc[k] = coil[k] = splat(0);
                int g = 0;
                for (; g < s.groups; g += 2)
                {
                    const bool two = g + 1 < s.groups;
                    const v4 z = splat(0);
                    v4 x0 = s.x[g], y0 = s.y[g], x1 = two ? s.x[g + 1] : z, y1 = two ? s.y[g + 1] : z;
                    const v4 c0 = s.c[g], s0 = s.s[g], c1 = two ? s.c[g + 1] : z, s1 = two ? s.s[g + 1] : z, m0 = s.m[g], m1 = two ? s.m[g + 1] : z;
                    if (coilOn)
                        for (int k = 0; k < n; ++k)
                        {
                            acc[k] += x0 + x1; coil[k] += m0 * y0 + m1 * y1;
                            const v4 a = c0 * x0 - s0 * y0, b = c1 * x1 - s1 * y1;
                            y0 = s0 * x0 + c0 * y0; y1 = s1 * x1 + c1 * y1;
                            x0 = a; x1 = b;
                        }
                    else
                        for (int k = 0; k < n; ++k)
                        {
                            acc[k] += x0 + x1;
                            const v4 a = c0 * x0 - s0 * y0, b = c1 * x1 - s1 * y1;
                            y0 = s0 * x0 + c0 * y0; y1 = s1 * x1 + c1 * y1;
                            x0 = a; x1 = b;
                        }
                    s.x[g] = x0; s.y[g] = y0; if (two) { s.x[g + 1] = x1; s.y[g + 1] = y1; }
                }
            }
            float peak = 0;
            const float out = s.out, buzz = s.buzz, bt = s.bite, lg = s.lg;
            const float pk = s.pushK; float p1 = s.p1, p2 = s.p2;
            const bool tense = bt > 0 || lg > 0;
            for (int k = 0; k < n; ++k)
            {
                float v = hsum(acc[k]) * out;
                if (pk > 0) { p1 += pk * (v - p1); v -= p1; p2 += pk * (v - p2); v -= p2; }
                peak = std::max(peak, std::fabs(v));
                if (tense)                               // the string's tension follows the square of its swing
                {
                    const float sq = v * v / (1 + std::fabs(v));
                    s.hp += s.hpK * (sq - s.hp);
                    const float t = sq - s.hp, l = lg * t * 2.53f + s.la * s.lz1 - s.lb * s.lz2;
                    s.lz2 = s.lz1; s.lz1 = l;
                    v += bt * .31f * t + (l - s.lz2) * .5f;
                }
                if (buzz > 0)                            // a bridge that lets go: string and wood meet once a swing
                {
                    const float lim = .007f + .062f * (1 - buzz) * (1 - buzz), over = std::max(0.0f, v - lim), d = over - s.last;
                    s.last = over;
                    v += buzz * (1.9f * d + .7f * over * rng.bi() - .30f * over);
                }
                const float cr = v * (1 - b0 - bStep * (float)k); mL[k] += cr * s.l; mR[k] += cr * s.r; mB[k] += cr;
            }
            s.p1 = p1; s.p2 = p2;
            if (coilOn)
            {
                // the field falls off with distance, so a string that swings towards the magnet is heard louder there: even overtones, more the harder you play
                const float bow = 14.0f * q.close * q.close + .8f, w1 = s.w1, lag = s.lag, mg = s.mag * out; float u = s.u;
                for (int k = 0; k < n; ++k)
                {
                    const float v = hsum(coil[k]) * mg;
                    u += w1 * v - lag * u;
                    const float b = shape(bow * u), w = v * (1 - .85f * b + .45f * b * b) * (b0 + bStep * (float)k);
                    gL[k] += w * s.l; gR[k] += w * s.r;
                }
                s.u = u;
            }
            s.level = std::max(peak, s.level * .985f);
            const int nt = i + LO;
            if (nt < 128) shown[nt] = s.level;
            if (nt >= 28 && nt < 92)                     // a string set that is played does not answer itself
            {
                const int a = nt - 28; hf[a >> 2][a & 3] = 0; hf[(a + 64) >> 2][a & 3] = 0;
                if (a >= 12) hf[(a - 12 + 64) >> 2][(a - 12) & 3] = .25f;
            }
            if (nt >= 89 && nt < 109) { const int a = OFREE * 4 + nt - 89; hf[a >> 2][a & 3] = 0; }
            if (s.young <= 0 || s.dying)
                while (s.groups > 0 && vmax2(s.x[s.groups - 1], s.y[s.groups - 1]) < (s.groups > s.ex ? s.thr : s.thr * .04f)) { --s.groups; s.x[s.groups] = s.y[s.groups] = splat(0); }
            if (s.groups == 0) { s.on = s.down = s.latched = s.dying = false; s.level = 0; s.lift = 0; s.u = 0; continue; }
            used += s.groups;
            ++sounding;
        }
        for (int i = 0; i < 128; ++i) struck[i] = struck[i] > 0 ? struck[i] - (float)n / (.16f * q.sr) : 0;

        bool noisy = false;
        for (auto& b : bur)
        {
            if (b.env < 1e-5f) continue;
            noisy = true;
            if (b.wait >= (float)n) { b.wait -= (float)n; continue; }
            for (int k = (int)b.wait; k < n; ++k)
            {
                b.env -= b.k * b.env;
                b.z0 += b.dull * (rng.bi() * b.env - b.z0); b.z1 += b.hi * (b.z0 - b.z1); b.z2 += b.lo * (b.z1 - b.z2);
                const float v = (b.z1 - b.z2) * (1 - blend);            // a coil is deaf to wood
                mB[k] += v * b.board * 11.0f; mL[k] += v * (b.l * 3.2f + b.board * 5.0f); mR[k] += v * (b.r * 3.2f + b.board * 5.0f);
            }
            b.wait = 0;
        }
        busy = noisy;

        // the crystals: the push itself and what the wooden frame adds, a cut below, an edge above
        v4 X[NB], Y[NB];
        std::memcpy(X, bx, sizeof X); std::memcpy(Y, by, sizeof Y);
        const float kLow = onePole(18.0f * std::exp2(4.2f * q.lowcut), q.sr), kE = onePole(2600, q.sr), eg = 1.7f * q.edge * q.edge - .55f * (1 - q.edge);
        // the coil: a second-order low-pass that rings where the winding meets the cable
        const float fc = std::min(1700.0f * std::exp2(2.6f * q.coil), .16f * q.sr), cf = 2 * std::sin(kPi * fc / q.sr), cq = .55f + .35f * q.coil;
        const float to = q.pickup, step = (to - blend) * std::min(1.0f, (float)n / (.015f * q.sr)) / (float)n;
        const float humTo = q.hum > .003f && (sounding > 0) ? q.hum * q.hum * .035f : 0, humK = std::min(1.0f, 1.0f / (.08f * q.sr));
        float bus[TICK], peakB = 0;
        for (int k = 0; k < n; ++k)
        {
            v4 sl = splat(0), sr4 = splat(0);
            for (int g = 0; g < NB; ++g)
            {
                const v4 a = bc[g] * X[g] - bs[g] * Y[g] + bi[g] * mB[k];
                Y[g] = bs[g] * X[g] + bc[g] * Y[g]; X[g] = a;
                sl += Y[g] * bl[g]; sr4 += Y[g] * br[g];
            }
            const float wood[2] = { hsum(sl), hsum(sr4) }, in[2] = { mL[k], mR[k] }, mg[2] = { gL[k], gR[k] };
            blend += step;
            humE += (humTo - humE) * humK; humP += 60.0f / q.sr; if (humP >= 1) humP -= 1;
            const float hum = humE > 1e-7f ? humE * (sinT(humP) * .5f + shape(3 * sinT(2 * humP + .1f)) * .35f + sinT(5 * humP) * .15f) : 0;
            float o[2];
            for (int c = 0; c < 2; ++c)
            {
                float y = in[c] + wood[c];
                hz[c] += kLow * (y - hz[c]); y -= hz[c];
                ez[c] += kE * (y - ez[c]); y += eg * (y - ez[c]);
                cx[c] += cf * cy[c]; cy[c] += cf * (mg[c] - cx[c] - cq * cy[c]);
                o[c] = y + cx[c] + blend * hum;
                // the pickups' own little amplifier runs from a small supply: several hammers in the same moment round off instead of piling up
                { const float u = o[c] * (1 / 1.45f), u2 = std::min(u * u, 400.0f); o[c] /= std::sqrt(std::sqrt(1 + u2 * u2)); }
            }
            const float md = .5f * (o[0] + o[1]), sd = .5f * (o[0] - o[1]) * q.width;
            L[k] = md + sd; R[k] = md - sd; bus[k] = md; peakB = std::max(peakB, std::fabs(md));
        }
        std::memcpy(bx, X, sizeof X); std::memcpy(by, Y, sizeof Y);
        boardE = std::max(peakB, boardE * .98f);

        // the open strings
        const int from = openLift > .001f || openE > 1e-12f ? 0 : OFREE;
        if (reson > .003f || openE > 1e-12f)
        {
            v4 aL[TICK], aR[TICK];
            for (int k = 0; k < n; ++k) aL[k] = aR[k] = splat(0);
            float he = 0, ht = 0;
            for (int g = from; g < NO; ++g)
            {
                v4 x0 = hx[g], y0 = hy[g];
                const v4 c0 = hc[g], s0 = hs[g], i0 = hi[g] * hf[g], l0 = hl[g], r0 = hr[g];
                for (int k = 0; k < n; ++k)
                {
                    const v4 a = c0 * x0 - s0 * y0 + i0 * bus[k];
                    y0 = s0 * x0 + c0 * y0; x0 = a;
                    aL[k] += x0 * l0; aR[k] += x0 * r0;
                }
                const float e = vmax2(x0, y0);
                if (e < 1e-16f) { x0 = y0 = splat(0); }
                hx[g] = x0; hy[g] = y0;
                if (g < OFREE) he = std::max(he, e); else ht = std::max(ht, e);
            }
            openE = he; openTop = ht;
            const float gH = reson * reson * 1.4f;
            for (int k = 0; k < n; ++k) { L[k] += gH * hsum(aL[k]); R[k] += gH * hsum(aR[k]); }
        }
        else openE = openTop = 0;
    }
    float liveSeen = -1, boardE = 0; bool busy = false;
    void rest() { sounding = used = 0; std::memset(shown, 0, sizeof shown); std::memset(struck, 0, sizeof struck); }
    bool quiet() const { return sounding == 0 && !busy && boardE < 1e-6f && openE < 1e-11f && openTop < 1e-11f && humE < 1e-6f; }
};

}  // namespace road
