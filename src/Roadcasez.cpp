// GreasyCratez Roadcasez: an electric stage grand with reeds and tabs beside it. SPDX-License-Identifier: MIT. Copyright (c) 2026 GreasyCratez
//
// Signal flow (the hands are src/rd_player.h, the strings src/rd_engine.h, reeds and tabs src/rd_voices.h, the effects src/rd_fx.h):
//   MIDI keys, the finger on PLAY's strings, the pedals -> which of the three pianos does this key play?
//   STRINGS  a hammer with a weight and a speed really hits stiff strings; crystals under the bridge hear their push, coils over them
//            hear their speed at one spot; Pickup goes from one to the other, by key and by touch if you like; open strings answer
//   REEDS    a sticky pad bends a steel reed and lets it snap; a charged plate or a coil hears it; the pad comes back and it is dead
//   TABS     an oscillator a key, all of them through the fixed filters behind eight tabs
//   -> preamp (four bands) -> low growl -> drive -> speaker -> squeeze -> phaser -> chorus -> tremolo -> echo -> lo-fi -> room -> width
//   -> volume -> out.
//
// Parameters (the list, order and ids live in tools/panel.py, which writes src/rd_params.h; never reorder them):
//   0 Volume (the MPC nudges parameter 0 on every load, so it is the harmless one), then PLAY, HAMMER, STRINGS, PICKUP, REEDS, TABS,
//   PEDALS, KEYS, AMP, MOTION and SPACE. Last: the finger on PLAY's strings (Tap X, Y), how far the dampers are up and how each of the
//   61 drawn hammers and strings moves: worked out twenty times a second on the audio thread, reported only when the picture changes,
//   at most eight a block, never in the two seconds after a load. Nothing in the sound reads those.
//
// Realtime: no allocation, locks, files or logging in process(). Everything is built in the constructor and prepare().
#include "rd_player.h"
#include "rd_fx.h"
#include "rd_bank.h"
#include "gc_preset_report.h"

#include <memory>

using namespace road;

class Roadcasez : public mpc::Plugin {
    std::unique_ptr<Piano> piano;
    std::unique_ptr<Reeds> reeds;
    std::unique_ptr<Tabs> tabs;
    std::unique_ptr<Player> player;
    std::unique_ptr<Fx> fx;
    FxSet set_;
    std::atomic<bool> clear{true};
    float sr = 44100.0f, wheel = 0, pressure = 0, polyPress[128] = {}, foot = 0, footSoft = 0;
    bool footSost = false, sostWas = false, pedalWas = false;
    float sx = 0, sy = 0; bool touched = false;
    int liveClock = 0, liveQuiet = 0, liveNext = 0;
    float seen[kShown + 1] = {};
    float sm[10] = {}; bool smSet = false;                                   // smoothed: the three levels, pickup, width, case, mute, e-bow
    float level[3] = {1, 0, 0}, levelNow[3] = {1, 0, 0};

    static mpc::PluginInfo infoForHost() {
        mpc::PluginInfo i;
        i.name = "Roadcasez";
        i.vendor = "GreasyCratez";
        i.isInstrument = true;
        i.uniqueId = MPC_FOURCC('R', 'd', 'c', 'z');     // == "uid" in plugin.json
        i.version = 2000;                               // 0.2.0 = X*10000 + Y*1000 + Z*10
        i.numInputs = 0;
        i.numOutputs = 2;
        i.tailSamples = 882000;
        return i;
    }
    static constexpr float kStrings = 1.0f;                                 // the strings against reeds and tabs, set by ear's stand-in, tests/probe "levels"
    static int pick(float x, int n) { return std::min(n - 1, std::max(0, int(x + 0.5f))); }
    static int whole(float x) { return int(std::floor(x + 0.5f)); }

    // ---- parameters -> settings, once a block ------------------------------------------------------------------
    void derive(const float* p, const mpc::ProcessContext& ctx) {
        auto pc = [&](int k) { return p[k] * 0.01f; };
        Ctl& c = piano->ctl;
        FxSet& f = set_;
        c.sr = f.sr = sr;
        float press = pressure;
        for (float v : polyPress) press = std::max(press, v);
        const int wh = pick(p[kwheel], 7), pr = pick(p[kpress], 6);
        auto by = [&](int w, int a) { return (wh == w ? wheel : 0) + (pr == a ? press : 0); };
        const float k = 1 - std::exp(-float(ctx.numFrames) / (0.025f * sr));   // 25 ms glides, a step a block
        auto glide = [&](int i, float to) { sm[i] = smSet ? sm[i] + (to - sm[i]) * k : to; if (std::fabs(to - sm[i]) < 1e-4f) sm[i] = to; return sm[i]; };
        // the mix
        const float want[3] = {pc(kgrand), sat(pc(kreeds) + by(3, -1)), sat(pc(ktabs) + by(4, -1))};
        for (int i = 0; i < 3; i++) { level[i] = want[i] * std::sqrt(want[i]); player->use[i] = want[i] > 0.004f || (i == 1 && wh == 3) || (i == 2 && wh == 4); if (!smSet) levelNow[i] = level[i]; }
        const float vib = sat(by(2, 1));
        c.a = pick(p[kharp], KINDS); c.pickup = glide(3, sat(pc(kpickup) + by(1, 2))); c.pkey = pc(kpkey); c.ptouch = pc(kptouch);
        c.hammer = pc(khammer); c.weight = pc(kweight); c.strike = pc(kstrike); c.bright = pc(kbright); c.curve = pc(kcurve); c.dyn = pc(kdyn); c.floor = pc(kfloor); c.human = pc(khuman);
        c.knock = pc(kknock); c.tick = pc(ktick); c.thump = pc(kthump); c.keyup = pc(kkeyup);
        c.felt = pc(kfelt); c.mute = glide(6, sat(pc(kmute) + by(5, -1))); c.tack = pc(ktack); c.ebow = glide(7, sat(pc(kebow) + by(-1, 4)));
        c.ring = pc(kring); c.after = pc(kafter); c.high = pc(khigh); c.wear = pc(kwear); c.detune = pc(kdetune); c.beat = pc(kbeat); c.stiff = pc(kstiff); c.serial = whole(p[kserial]);
        c.bite = pc(kbite); c.clang = pc(kclang); c.length = pc(klength); c.buzz = pc(kbuzz); c.lows = pc(klows); c.highs = pc(khighs); c.span = pc(kkeyspan); c.width = glide(4, pc(kpwidth));
        c.edge = pc(kedge); c.board = glide(5, pc(kcase)); c.lowcut = pc(klowcut); c.cwear = pc(kcwear);
        c.spot = pc(kspot); c.close = pc(kclose); c.coil = pc(kcoil); c.hum = pc(khum);
        c.sustain = sat(std::max(pc(ksustain), std::max(foot, by(6, -1)))); c.soft = sat(std::max(pc(ksoft), footSoft)); c.pnoise = pc(kpnoise);
        c.release = pc(krelease); c.dtone = pc(kdtone); c.freeKeys = pick(p[kfree], 3); c.linger = pc(kstaylow); c.reson = pc(kreson); c.oring = pc(koring); c.otone = pc(kotone); c.owide = pc(kowide);
        c.vib = vib; c.tune = p[ktune]; c.stretch = pc(kstretch); c.bendRange = float(whole(p[kbend])); c.detail = pick(p[kdetail], 3);
        // the reeds
        ReedSet& r = reeds->set;
        r.pad = pc(krpad); r.touch = pc(krtouch); r.oct = pick(p[kroct], 3) - 1; r.pick = pc(krpick); r.bark = pc(krbark); r.thin = pc(krthin); r.wear = pc(krwear);
        r.ring = pc(krring); r.stop = pc(krstop); r.pop = pc(krpop); r.pedal = pick(p[krpedal], 2) == 1; r.tune = c.tune; r.span = c.span; r.serial = c.serial; r.vib = vib; r.push = pr == 5 ? press : 0;
        r.bend = piano->bend * c.bendRange;
        // the tabs
        TabSet& t = tabs->set;
        for (int i = 0; i < 8; i++) t.on[i] = pick(p[kt1 + i], 2) == 1;
        t.buzz = pc(ktbuzz); t.bright = pc(ktbright); t.bass = pc(ktbass); t.decay = pc(ktdecay); t.release = pc(ktrel); t.drift = pc(ktdrift); t.touch = pc(kttouch);
        t.tune = c.tune; t.bend = r.bend; t.vib = vib; t.span = c.span * 0.5f; t.serial = c.serial;
        const bool ped = c.sustain > 0.5f;
        reeds->setPedal(ped); tabs->pedal = ped;
        smSet = true;
        const bool sost = footSost || pick(p[ksost], 2) == 1;
        if (sost != sostWas) { sostWas = sost; piano->sostenuto(sost); }
        if (ped != pedalWas) { pedalWas = ped; if (liveQuiet < int(1.9f * sr) && player->use[0]) piano->pedalNoise(ped); }      // not for a pedal that a program brings along
        player->trans = whole(p[ktrans]); player->temper = pick(p[ktemper], 5); player->root = pick(p[kroot], 12); player->tapLen = p[ktaplen]; player->tapForce = pc(ktapforce);
        player->split = whole(p[ksplit]); player->zone[0] = pick(p[kszone], 3); player->zone[1] = pick(p[krzone], 3); player->zone[2] = pick(p[ktzone], 3);

        float bpm = float(ctx.transport.bpm);
        if (!ctx.transport.tempoValid || !(bpm >= 20 && bpm <= 400)) bpm = 120;
        f.bassDb = p[kbass]; f.midDb = p[kmiddle]; f.trebleDb = p[ktreble]; f.brillDb = p[kbrill];
        f.amp = pick(p[kamp], 5); f.drive = pc(kdrive); f.squeeze = pc(ksqueeze); f.lo = pc(kgrowl); f.mid = 0.25f * f.lo; f.hi = 0;
        f.lofi = pc(klofi); f.wow = pc(kwow); f.flutter = 0.7f * f.wow; f.warp = 0.4f * f.wow; f.dust = pc(kdust); f.hiss = 0.8f * f.dust; f.hum = 0.3f * f.dust; f.bits = pc(kbits); f.rate = f.bits;
        static const float beats[] = {0, 4, 2, 1, 0.75f, 0.5f, 1.0f / 3, 0.25f};       // beats a turn
        const int ts = pick(p[ktsync], 8);
        f.tType = pick(p[kttype], 4); f.tHz = ts ? bpm / (60.0f * beats[ts]) : p[ktrate]; f.tDepth = sat(pc(ktdepth) + by(0, 3));
        f.cType = pick(p[kctype], 5); f.cHz = p[kcrate]; f.cDepth = pc(kcdepth); f.cMix = pc(kcmix);
        f.pHz = p[kprate]; f.pDepth = pc(kpdepth); f.pFb = pc(kpfb); f.pMix = pc(kpmix);
        static const float eb[] = {0.25f, 1.0f / 3, 0.5f, 0.75f, 1.0f, 1.5f, 2.0f};
        const int et = pick(p[ketime], 9);
        f.eMix = pc(kemix); f.eTape = et == 8; f.eSamples = (et < 7 ? eb[et] * 60.0f / bpm : et == 7 ? 0.105f : 0.34f) * sr;
        f.eFb = pc(kefb); f.eTone = pc(ketone);
        f.rMix = pc(krmix); f.rSize = pc(krsize); f.rDamp = pc(krdamp); f.air = pc(kair);
        f.width = pc(kstereo); f.volume = dB(p[kvolume]);
    }

    void midi(const mpc::MidiEvent& e) {
        if (e.isNoteOn()) { polyPress[e.note() & 127] = 0; player->noteOn(e.note() & 127, float(e.velocity()) / 127.0f); return; }
        if (e.isNoteOff()) { const int v = e.data[2]; polyPress[e.note() & 127] = 0; player->noteOff(e.note() & 127, v > 0 && (e.data[0] & 0xF0) == 0x80 ? float(v) / 127.0f : 0.5f); return; }
        if (e.isPitchBend()) { piano->bend = float(e.pitchBend()) / 8192.0f; return; }
        if (e.isAftertouch()) { pressure = float(e.data[1]) / 127.0f; return; }
        if ((e.data[0] & 0xF0) == 0xA0) { polyPress[e.data[1] & 127] = float(e.data[2] & 127) / 127.0f; return; }
        if (!e.isController()) return;
        const int cc = e.controller(), v = e.controllerValue();
        if (cc == 1) wheel = float(v) / 127.0f;
        else if (cc == 64) { foot = float(v) / 127.0f; piano->ctl.sustain = std::max(foot, get(ksustain) * 0.01f); }
        else if (cc == 66) { footSost = v >= 64; const bool on = footSost || get(ksost) > 0.5f; if (on != sostWas) { sostWas = on; piano->sostenuto(on); } }
        else if (cc == 67) { footSoft = float(v) / 127.0f; piano->ctl.soft = std::max(footSoft, get(ksoft) * 0.01f); }
        else if (cc == 121) { piano->bend = 0; wheel = pressure = foot = footSoft = 0; footSost = false; for (float& q : polyPress) q = 0; }
        else if (cc == 120 || cc == 123) { foot = 0; player->allOff(cc == 120); }
    }

    // ---- the picture: hammers, strings, dampers -------------------------------------------------------------------
    void show(int frames) {
        if (liveQuiet > 0) { liveQuiet -= frames; return; }
        if ((liveClock -= frames) > 0) return;
        int sent = 0;
        auto tell = [&](int id, int slot, float at, float top) {
            const float value = at / top;
            seen[slot] = at;
            if (std::fabs(get(id) - value) < 1e-4f) return;
            set(id, value);
            notifyHostParameterChanged(id);
            ++sent;
        };
        const float up = std::floor(4 * (1 - piano->damper) + 0.5f);
        if (up != seen[kShown]) tell(klift, kShown, up, 4);
        for (int k = 0; k < kShown && sent < 8; k++) {
            const int i = (liveNext + k) % kShown, note = kLow + i + player->trans;
            float at = 0;
            if (note >= 0 && note < 128) {
                const float e = 1.7f * std::max(piano->shown[note], std::max(reeds->shown[note] * levelNow[1], tabs->shown[note] * levelNow[2]));
                const float to = e > 2.5e-3f ? std::min(1.0f, std::sqrt(e * 2.2f)) * float(kLevels - 2) : 0.0f;
                at = piano->struck[note] > 0 ? float(kLevels - 1) : to > 0 ? std::max(1.0f, std::floor(to + 0.5f)) : 0.0f;
                if (at < kLevels - 1 && seen[i] < kLevels - 1 && at > 0 && std::fabs(to - seen[i]) < 0.6f) continue;       // a little slack so it does not flicker
            }
            if (at == seen[i]) continue;
            tell(kh00 + i, i, at, float(kLevels - 1));
            if (sent >= 8) liveNext = (i + 1) % kShown;
        }
        if (sent < 8) liveClock = int(sr / 20);                              // more to tell: go on in the next block
    }

  public:
    Roadcasez() : mpc::Plugin(infoForHost()), piano(std::make_unique<Piano>()), reeds(std::make_unique<Reeds>()), tabs(std::make_unique<Tabs>()), player(std::make_unique<Player>(*piano, *reeds, *tabs)), fx(std::make_unique<Fx>()) {
        std::vector<float> seed(Count);
        for (int j = 0; j < Count; j++) {
            auto d = descriptor(j);
            if (j >= kSound) d.automatable = false;
            addParam(d);
            seed[j] = d.def;
        }
        for (const auto& program : factoryBank) {
            std::vector<float> v = seed;
            for (int j = 0; j < program.count; j++) v[program.values[j].id] = program.values[j].value;
            addProgram(program.name, v);
        }
        piano->reset(sr); reeds->reset(sr); tabs->reset(sr); player->reset(); fx->reset(sr);
    }

    bool formatValue(int index, float value, std::string& out) override {
        if (index >= kSound) { out.clear(); return true; }               // the finger and the picture: no text
        char b[32];
        const int n = whole(value);
        auto two = [&](const char* lo, const char* hi, const char* mid) {
            if (n == 0) out = mid; else { std::snprintf(b, sizeof b, "%s %d", n < 0 ? lo : hi, std::abs(n)); out = b; }
            return true;
        };
        switch (index) {
            case kpickup: if (n <= 0) out = "Crystal"; else if (n >= 100) out = "Magnet"; else break; return true;
            case krpick: if (n <= 0) out = "Plate"; else if (n >= 100) out = "Coil"; else break; return true;
            case kpkey: case kptouch: return two("Crystal", "Magnet", "Off");
            case khammer: return two("Soft", "Hard", "Stock");
            case kweight: return two("Light", "Heavy", "Stock");
            case kstrike: return two("End", "Inner", "Stock");
            case kcurve: return two("Light", "Heavy", "Even");
            case kstiff: return two("Loose", "Stiff", "Real");
            case klength: return two("Short", "Long", "Real");
            case klows: case khighs: return two("Less", "More", "Even");
            case kring: case kafter: case khigh: case krelease: case krring: case ktdecay: if (n == 50) { out = "Real"; return true; } break;
            case kstretch: if (n == 100) { out = "Real"; return true; } if (n == 0) { out = "None"; return true; } break;
            case ksustain: if (n <= 0) out = "Up"; else if (n >= 100) out = "Down"; else { std::snprintf(b, sizeof b, "Half %d", n); out = b; } return true;
            case kreeds: case ktabs: case kgrand: case kfelt: case kmute: case ktack: case kebow: case kbuzz: case khum: case klofi: case ksqueeze: case ksoft: case kgrowl: case ktdepth: case kcmix: case kpmix: case kemix: case krmix: case kdrive:
                if (n <= 0) { out = "Off"; return true; } break;
            case kserial: std::snprintf(b, sizeof b, "No. %d", n); out = b; return true;
            case ksplit: { static const char* const nn[] = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"}; std::snprintf(b, sizeof b, "%s%d", nn[n % 12], n / 12 - 1); out = b; return true; }
            case ktrans: std::snprintf(b, sizeof b, "%+d st", n); out = n ? b : "0 st"; return true;
            case kbend: if (n == 0) { out = "Off"; return true; } break;
            default: break;
        }
        const char* u = unitOf[index];
        if (!*u) return false;
        out = param(index).display(value) + " " + u;                     // the MPC shows only this text, so the unit goes in it
        return true;
    }
    void prepare(double, int) override { reset(); }
    void reset() override { clear.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override {
        if (ctx.numOutputs < 1) return;
        float p[Count];
        for (int j = 0; j < Count; j++) {
            const float x = get(j);
            p[j] = std::isfinite(x) ? x : param(j).def;
        }
        const float rate = ctx.sampleRate >= 16000 && ctx.sampleRate <= 192000 ? float(ctx.sampleRate) : 44100.0f;
        const bool fresh = clear.exchange(false, std::memory_order_acq_rel) || sr != rate;
        if (fresh) {
            sr = rate; smSet = false;
            liveQuiet = int(2 * sr); liveClock = 0;
            pedalWas = p[ksustain] > 50; sostWas = false;
            wheel = pressure = foot = footSoft = 0; footSost = false; touched = false; sx = p[ktapx]; sy = p[ktapy];
            for (float& q : polyPress) q = 0;
            derive(p, ctx);                                                  // every glide starts where it should be
            piano->reset(sr); reeds->reset(sr); tabs->reset(sr); player->reset(); fx->reset(sr);
            for (float& s : seen) s = -9;
        }
        derive(p, ctx);
        // the finger: its two numbers may arrive a block apart, so a touch is played one block after the first of them
        if (touched) {
            touched = false; sx = p[ktapx]; sy = p[ktapy];
            player->finger(sx, sy, (sx == 0 && sy == 0) || liveQuiet > int(1.9f * sr));      // 0, 0: a program was picked
        } else if (p[ktapx] != sx || p[ktapy] != sy) touched = true;
        int event = 0, done = 0;
        while (done < ctx.numFrames) {
            while (event < ctx.numMidiEvents && ctx.midi[event].sampleOffset <= done) midi(ctx.midi[event++]);
            int n = std::min(TICK, ctx.numFrames - done);
            if (event < ctx.numMidiEvents) n = std::min(n, std::max(1, ctx.midi[event].sampleOffset - done));
            float l[TICK], r[TICK];
            player->tick(n);
            const bool on0 = !piano->quiet(), on = on0 || !reeds->quiet() || !tabs->quiet();
            if (on0 || piano->damper != 1 - piano->ctl.sustain) piano->render(l, r, n);
            else { std::memset(l, 0, sizeof l); std::memset(r, 0, sizeof r); piano->rest(); }
            const float glideK = std::min(1.0f, float(n) / (0.012f * sr)), g0 = levelNow[0], gs = (level[0] - g0) * glideK / float(n);
            for (int i = 0; i < 3; i++) levelNow[i] += (level[i] - levelNow[i]) * glideK;
            for (int i = 0; i < n; i++) { const float g = kStrings * (g0 + gs * float(i + 1)); l[i] *= g; r[i] *= g; }
            if (!reeds->quiet()) reeds->render(l, r, n, levelNow[1]); else std::memset(reeds->shown, 0, sizeof reeds->shown);
            if (!tabs->quiet()) tabs->render(l, r, n, levelNow[2]); else std::memset(tabs->shown, 0, sizeof tabs->shown);
            fx->process(set_, l, r, n, on);
            for (int i = 0; i < n; i++) {
                ctx.outputs[0][done + i] = l[i];
                if (ctx.numOutputs > 1) ctx.outputs[1][done + i] = r[i];
            }
            done += n;
        }
        while (event < ctx.numMidiEvents) midi(ctx.midi[event++]);
        show(ctx.numFrames);
    }

    // for the probe
    Piano& engine() { return *piano; }
    Player& hands() { return *player; }
    Reeds& reedRow() { return *reeds; }
    Tabs& tabRow() { return *tabs; }
    Fx& effects() { return *fx; }
};
GC_PLUGIN_ENTRY(Roadcasez)
