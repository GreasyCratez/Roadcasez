// Roadcasez probe: runs the real plugin class with no host.   build/probe [part ...] [--wav]
// Tuning and stretch of 88 keys, stiff partials, sustain against the research (briefs/Roadcasez-ref), touch, noises, the six harps with
// both pickups, reeds, tabs, zones, pedals, the finger on the screen, every knob does something, every program (finite, bounded,
// audible, balanced, ends), a random stress run, what the partial budget drops, speed.
// Writes build/levels_<share>.txt (tools/probe_all.py joins them) for tools/bank.py --level.
#define GC_PLUGIN_ENTRY(X)
#include "../src/Roadcasez.cpp"
#include <chrono>
#include <map>
#include <cstdio>
#include <cstdlib>
using E = mpc::MidiEvent;
using Clock = std::chrono::steady_clock;

static void check(bool ok, const char* label) {
    if (!ok) { std::fprintf(stderr, "FAIL %s\n", label); std::exit(1); }
}
static Roadcasez* plugin;
static float L[512], R[512], *out[] = {L, R};
static double rate = 44100, spent = 0;
static long rendered = 0;
static std::vector<float> tape;
static bool record = false;
static int shard = 0, shards = 1;                                 // a slow part can be shared out: parts@2/6

static void block(int n, std::initializer_list<E> events = {}) {
    mpc::ProcessContext c;
    c.outputs = out; c.numOutputs = 2; c.numFrames = n;
    c.midi = events.begin(); c.numMidiEvents = int(events.size());
    c.sampleRate = rate;
    auto start = Clock::now();
    plugin->process(c);
    spent += std::chrono::duration<double>(Clock::now() - start).count();
    rendered += n;
    for (int j = 0; j < n; j++) {
        check(std::isfinite(L[j]) && std::isfinite(R[j]), "finite");
        check(std::fabs(L[j]) <= 1.0f && std::fabs(R[j]) <= 1.0f, "bounded");
        if (record) { tape.push_back(L[j]); tape.push_back(R[j]); }
    }
}
static void run(double seconds) { for (int s = 0; s < int(seconds * rate); s += 128) block(128); }
static void fresh(int program) {
    delete plugin;
    plugin = new Roadcasez();
    plugin->prepare(rate, 512);
    plugin->setProgram(program);
    plugin->reset();
}
static void setp(int id, float v) { plugin->set(id, v); }
static void wav(const char* path) {
    FILE* f = std::fopen(path, "wb");
    check(f, "wav file");
    uint32_t bytes = uint32_t(tape.size() * 2), sr = uint32_t(rate);
    auto u32 = [&](uint32_t v) { std::fwrite(&v, 4, 1, f); };
    auto u16 = [&](uint16_t v) { std::fwrite(&v, 2, 1, f); };
    std::fwrite("RIFF", 4, 1, f); u32(36 + bytes); std::fwrite("WAVEfmt ", 8, 1, f); u32(16); u16(1); u16(2);
    u32(sr); u32(sr * 4); u16(4); u16(16); std::fwrite("data", 4, 1, f); u32(bytes);
    for (float s : tape) { int16_t v = int16_t(std::lround(clampf(s, -1, 1) * 32767)); std::fwrite(&v, 2, 1, f); }
    std::fclose(f);
}
static std::vector<double> capture(int N, const float* ch = L) {
    std::vector<double> x(N);
    for (int s = 0; s < N; s += 128) { block(128); for (int i = 0; i < 128; i++) x[s + i] = ch[i]; }
    return x;
}
static double power(const std::vector<double>& x, double hz) {       // Blackman-Harris window, one DFT bin
    const double pi = 3.14159265358979323846;
    int N = int(x.size());
    double re = 0, im = 0, w = 2 * pi * hz / rate;
    for (int i = 0; i < N; i++) {
        double a = 2 * pi * i / N, v = x[i] * (0.35875 - 0.48829 * std::cos(a) + 0.14128 * std::cos(2 * a) - 0.01168 * std::cos(3 * a));
        re += v * std::cos(w * i); im -= v * std::sin(w * i);
    }
    return re * re + im * im;
}
static double pdB(double p) { return 10 * std::log10(p + 1e-30); }
static double rms(const std::vector<double>& x, int a, int b) { double s = 0; for (int i = a; i < b; i++) s += x[i] * x[i]; return std::sqrt(s / std::max(1, b - a)); }

static void bank(bool save) {
    char lp[64]; std::snprintf(lp, sizeof lp, "build/levels_%d.txt", shard);
    FILE* lv = std::fopen(lp, "w");
    check(lv, lp);
    int count = plugin->numPrograms();
    for (int pr = 0; pr < count; pr++) {
        if (pr % shards != shard) continue;
        fresh(pr);
        run(2.2);                                            // the two seconds after a load
        record = save; tape.clear();
        block(128, {E::noteOn(0, 43, 92), E::noteOn(0, 60, 86), E::noteOn(0, 64, 84), E::noteOn(0, 67, 90), E::noteOn(0, 72, 98)});
        double sl = 0, sr2 = 0, peak = 0, near200 = 0, loud = 0; long n = 0;   // loud: the loudest fifth of a second, so short notes count too
        for (int s = 0; s < int(3 * rate); s += 128) {
            if (s) block(128);                                   // the first turn looks at the block the chord starts in
            double e = 0; for (int i = 0; i < 128; i++) e += 0.5 * (L[i] * L[i] + R[i] * R[i]);
            near200 += (e / 128 - near200) * 128 / (0.1 * rate); loud = std::max(loud, near200);
            for (int i = 0; i < 128; i++) { sl += L[i] * L[i]; sr2 += R[i] * R[i]; peak = std::max(peak, double(std::max(std::fabs(L[i]), std::fabs(R[i])))); n++; }
        }
        block(128, {E::noteOff(0, 43), E::noteOff(0, 60), E::noteOff(0, 64), E::noteOff(0, 67), E::noteOff(0, 72)});
        run(24);
        double tail = 0;
        for (int i = 0; i < 128; i++) tail = std::max(tail, double(std::fabs(L[i])));
        // ten fingers as hard as they go: the peak that counts
        fresh(pr); run(2.2);
        block(128, {E::noteOn(0, 36, 127), E::noteOn(0, 43, 127), E::noteOn(0, 48, 127), E::noteOn(0, 52, 127), E::noteOn(0, 55, 127), E::noteOn(0, 60, 127), E::noteOn(0, 64, 127), E::noteOn(0, 67, 127), E::noteOn(0, 72, 127), E::noteOn(0, 76, 127)});
        double big = 0;
        for (int s = 0; s < int(1.5 * rate); s += 128) { if (s) block(128); for (int i = 0; i < 128; i++) big = std::max(big, double(std::max(std::fabs(L[i]), std::fabs(R[i])))); }
        double l = pdB(sl / n), r = pdB(sr2 / n), both = pdB((sl + sr2) / (2 * n));
        std::printf("program %2d %-18s %6.1f dB rms, loudest %6.1f dB, peak %.2f, ten keys at 127 %.2f, L-R %+.1f dB, tail %.0f dB\n", pr, plugin->programName(pr), both, pdB(loud), peak, big, l - r, 20 * std::log10(tail + 1e-9));
        std::fprintf(lv, "LEVEL\t%s\t%.2f\t%.4f\t%.2f\t%.4f\n", plugin->programName(pr), both, big, pdB(loud), peak);
        check(both > -45, "a program is audible");
        check(std::fabs(l - r) < 5, "a program is balanced");
        check(tail < 3e-4, "a program ends after its keys are up");
        if (save) { char path[160]; std::snprintf(path, sizeof path, "build/demo/%02d %s.wav", pr, plugin->programName(pr)); wav(path); record = false; }
    }
    std::fclose(lv);
}

static void stress() {
    Rng rng;
    for (double sr : {44100.0, 48000.0, 96000.0}) {
        rate = sr;
        fresh(0);
        int held[8] = {0};
        for (int b = 0; b < 2500; b++) {
            if (rng.uni() < 0.3f)
                for (int k = 0; k < 6; k++) {
                    int j = int(rng.uni() * kSound);
                    const auto& d = plugin->param(j);
                    setp(j, d.min + (d.max - d.min) * rng.uni());
                }
            if (rng.uni() < 0.02f) plugin->setProgram(int(rng.uni() * plugin->numPrograms()));
            int slot = int(rng.uni() * 8), n = 1 + int(rng.uni() * rng.uni() * 511);
            E ev[3]; int ne = 0;
            if (rng.uni() < 0.4f) {
                if (held[slot]) { ev[ne++] = E::noteOff(slot % 3, held[slot], 0); held[slot] = 0; }
                else { held[slot] = 20 + int(rng.uni() * 90); ev[ne++] = E::noteOn(slot % 3, held[slot], 1 + int(rng.uni() * 126), int(rng.uni() * n)); }
            }
            if (rng.uni() < 0.1f) ev[ne++] = E::cc(0, rng.uni() < 0.5f ? 1 : 64, int(rng.uni() * 127), n - 1);
            if (rng.uni() < 0.05f) { E e; e.size = 3; e.data[0] = 0xE0; e.data[1] = uint8_t(rng.uni() * 127); e.data[2] = uint8_t(rng.uni() * 127); e.sampleOffset = 0; ev[ne++] = e; }
            std::sort(ev, ev + ne, [](const E& a, const E& b2) { return a.sampleOffset < b2.sampleOffset; });
            mpc::ProcessContext c;
            c.outputs = out; c.numOutputs = 2; c.numFrames = n; c.midi = ev; c.numMidiEvents = ne; c.sampleRate = rate;
            plugin->process(c);
            for (int j = 0; j < n; j++) check(std::isfinite(L[j]) && std::isfinite(R[j]) && std::fabs(L[j]) <= 1 && std::fabs(R[j]) <= 1, "stress: finite and bounded");
        }
    }
    rate = 44100;
    std::printf("stress: random knobs, programs and notes at 44.1, 48 and 96 kHz, blocks of 1 to 512: fine\n");
}




// One key's strings alone, every stroke the same: no knock, noises, open strings or room.
static void bare() {
    fresh(0);
    for (int k : {kknock, ktick, kthump, kkeyup, kreson, krmix, khuman, kwear, kcwear, kpnoise, kdrive, kcmix, kemix, ksqueeze}) setp(k, 0);
    setp(kvolume, 0);
}
static double hzOf(double note) { return 440 * std::pow(2.0, (note - 69) / 12.0); }
static double level(double seconds = 0.2) { auto x = capture(int(seconds * rate / 128) * 128); return 20 * std::log10(rms(x, 0, int(x.size())) + 1e-12); }
static double peakNear(const std::vector<double>& x, double hz, double cents, double* at = nullptr) {
    double best = -1e9;
    for (double c = -cents; c <= cents; c += cents / 20) { double p = pdB(power(x, hz * std::pow(2, c / 1200))); if (p > best) { best = p; if (at) *at = c; } }
    return best;
}
static double centroid(const std::vector<double>& x) {               // where the weight of the sound is, Hz
    double a = 0, b = 0; for (double f = 40; f < 9000; f *= 1.03) { double p = power(x, f) * f; a += p * f; b += p; } return a / b;
}
static double stretchOf(double note) { static const float t[9] = {-28, -13, -5, -1.5f, 0, 3, 9, 22, 30}; return over(t, float(note)) * kind(0).stretch * plugin->param(kstretch).def / 100; }
static double stiffOf(double m) { return std::exp(9.26e-2 * m - 13.64 + .15) + 1.05e-3 * std::exp(-.5 * (m - 42) * (m - 42) / 256); }

static void tuning() {
    double worst = 0; int who = 0;
    std::printf("tuning: partial 1 in cents against equal temperament, A0 up in octaves:");
    for (int note = 21; note <= 108; note++) {
        bare(); setp(kbeat, 0); setp(kafter, 0); setp(kcase, 0); setp(kdetune, 0);
        block(128, {E::noteOn(0, note, 80)}); run(0.03);
        auto x = capture(note < 60 ? 32768 : note < 90 ? 16384 : 4096); double at = 0;
        const double want = stretchOf(note);
        peakNear(x, hzOf(note) * std::pow(2, want / 1200), 16, &at);
        if (note % 12 == 9 || note == 108) std::printf(" %+.0f", want + at);
        if (std::fabs(at) > worst) { worst = std::fabs(at); who = note; }
    }
    std::printf("\n  all 88 keys within %.1f cents of the stretch curve (worst: key %d)\n", worst, who);
    check(worst <= 3.3, "in tune");
}
static void partials() {
    double worst = 0; std::string line;
    for (int note : {24, 33, 45, 57, 69, 81}) {
        bare(); setp(kbeat, 0); setp(kafter, 0); setp(kdetune, 0); setp(kcase, 0); setp(kbite, 0); setp(kclang, 0);
        block(128, {E::noteOn(0, note, 105)}); run(0.02);
        auto x = capture(16384); const double f = hzOf(note) * std::pow(2, stretchOf(note) / 1200), B = stiffOf(note); double top = -300; int heard = 0; double hi = 0;
        double lv[97];
        for (int k = 1; k <= 96; k++) { const double hz = k * f * std::sqrt((1 + B * k * k) / (1 + B)); lv[k] = hz < 10000 ? peakNear(x, hz, 14) : -300; top = std::max(top, lv[k]); }
        for (int k = 1; k <= 96; k++) {
            if (lv[k] < top - 60) continue;
            const double hz = k * f * std::sqrt((1 + B * k * k) / (1 + B)); double at = 0; peakNear(x, hz, 14, &at); heard++; hi = hz;
            if (lv[k] > top - 35 && k > 2) worst = std::max(worst, std::fabs(at));
        }
        std::printf("partials: key %d: %d within 60 dB of the loudest, up to %.0f Hz\n", note, heard, hi);
    }
    std::printf("  frequencies within %.1f cents of k f0 sqrt(1 + B k^2)\n", worst);
    check(worst < 8, "stiff partials where they belong");
}
static void decays() {
    // what the research says: the stage grand has no board to feed, so the bottom rings 25 to 60 s, middle C 10 to 20, the top 2 to 4; the road upright has one
    std::printf("sustain, seconds to -60 dB from the fall between 0.5 and 3 s\n");
    for (int h : {0, 2}) for (int note : {28, 40, 60, 72, 96}) {
        double t = 0; for (int no = 1; no <= 3; no++) { bare(); setp(kharp, float(h)); setp(kserial, float(no)); block(128, {E::noteOn(0, note, 90)}); run(.35); const double a = level(.3); const double w = note > 90 ? .9 : 2.2; run(w - .3); const double b = level(.3); t += 60 * w / std::max(.1, a - b) / 3; }
        std::printf("  %s key %3d: %.0f s\n", h ? "Road 88 " : "Stage 88", note, t);
        if (h == 0) { if (note == 28) check(t > 22 && t < 80, "bottom sustain"); if (note == 60) check(t > 9 && t < 24, "middle sustain"); if (note == 96) check(t > 1.8 && t < 6, "top sustain"); }
    }
}
// ---- the tone of the first program, as heard at the output: how the coordinator's check of 2026-12-23 defines it ----------------------
static void fft(std::vector<double>& a, std::vector<double>& b) {
    const size_t n = a.size();
    for (size_t i = 1, j = 0; i < n; i++) { size_t bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit; if (i < j) { std::swap(a[i], a[j]); std::swap(b[i], b[j]); } }
    for (size_t len = 2; len <= n; len <<= 1) {
        const double w = -2 * 3.14159265358979323846 / double(len);
        for (size_t k = 0; k < len / 2; k++) { const double c = std::cos(w * double(k)), d = std::sin(w * double(k)); for (size_t i = k; i < n; i += len) { const size_t m = i + len / 2; const double x = a[m] * c - b[m] * d, y = a[m] * d + b[m] * c; a[m] = a[i] - x; b[m] = b[i] - y; a[i] += x; b[i] += y; } }
    }
}
static std::vector<double> magnitude(const std::vector<double>& x, double from, double seconds) {      // Hann window, 65536 points
    const size_t a = size_t(from * rate), n = size_t(seconds * rate); std::vector<double> re(65536), im(65536);
    for (size_t i = 0; i < n; i++) re[i] = x[a + i] * (.5 - .5 * std::cos(2 * 3.14159265358979323846 * double(i) / double(n - 1)));
    fft(re, im); re.resize(32769); for (size_t i = 0; i < re.size(); i++) re[i] = std::hypot(re[i], im[i]);
    return re;
}
struct Tone { double exact, cent, high, peakMs, after300, first, second; int partials; };
static Tone toneOf(int note, int vel) {
    fresh(0); block(128, {E::noteOn(0, note, vel)});
    std::vector<double> x, file; auto keep = [&] { for (int i = 0; i < 128; i++) { x.push_back(.5 * (L[i] + R[i])); file.push_back((std::trunc(L[i] * 32767) + std::trunc(R[i] * 32767)) / 65536); } };
    keep(); while (double(x.size()) < 2.3 * rate) { block(128); keep(); }
    double exact = 0; { auto m = magnitude(x, .0013, .08); double p = 0, q = 0; for (size_t i = 0; i < m.size(); i++) { p += m[i] * double(i) * rate / 65536; q += m[i]; } exact = p / q; }
    x = file;      // that tool reads 16-bit files, whose rounding lifts the centroid of a very soft note
    x.erase(x.begin(), x.begin() + 58);                         // the checking tool starts reading 1.3 ms after the block the note arrives in; same here, so the numbers agree
    Tone t{}; t.exact = exact; const double step = rate / 65536;
    { auto m = magnitude(x, 0, .08); double p = 0, q = 0, all = 0, hi = 0; for (size_t i = 0; i < m.size(); i++) { p += m[i] * double(i) * step; q += m[i]; all += m[i] * m[i]; if (double(i) * step >= 4000 && double(i) * step < 20000) hi += m[i] * m[i]; } t.cent = p / q; t.high = 10 * std::log10(hi / all + 1e-12); }
    auto m = magnitude(x, .03, 1.0); const double top = *std::max_element(m.begin(), m.end()), f0 = hzOf(note);
    for (int k = 1; k < 120; k++) { const double f = k * f0 * (note < 40 ? std::sqrt(1 + 7e-5 * k * k) : 1); if (f > 12000) break; double z = 0; for (size_t i = size_t(std::ceil(f * (1 - .3 / k) / step)); double(i) * step < f * (1 + .45 / k); i++) z = std::max(z, m[i]); if (z > top * 1e-3) t.partials++; }
    const int w = int(.006 * rate); std::vector<double> e(x.size()); double run2 = 0; for (size_t i = 0; i < x.size(); i++) { run2 += x[i] * x[i]; if (int(i) >= w) run2 -= x[i - size_t(w)] * x[i - size_t(w)]; if (int(i) >= w / 2) e[i - size_t(w / 2)] = std::sqrt(std::max(0.0, run2) / w); }
    const size_t best = size_t(std::max_element(e.begin(), e.end()) - e.begin()); size_t on = 0; while (e[on] < .03 * e[best]) on++;
    t.peakMs = double(best - on) / rate * 1000; t.after300 = 20 * std::log10(e[on + size_t(.3 * rate)] / e[best]);
    auto lv = [&](double a, double b) { return 20 * std::log10(rms(x, int(a * rate), int(b * rate)) + 1e-12); };
    t.first = (lv(.1, .15) - lv(.6, .65)) * 2; t.second = lv(1, 1.1) - lv(2, 2.1);
    return t;
}
static void tone() {
    std::printf("the first program at the output: velocity, first 80 ms: centroid, share above 4 kHz; partials within 60 dB, loudest at, level at 300 ms, loss a second .1-.6 s / 1-2 s\n");
    std::map<int, std::vector<Tone>> all;
    for (int note : {36, 48, 60, 72, 84}) for (int vel : {30, 75, 120}) { const Tone t = toneOf(note, vel); all[note].push_back(t); std::printf("  key %d v%-3d %5.0f Hz (%4.0f before the 16-bit file) %6.1f dB %3d   %3.0f ms %5.1f dB  %5.1f / %4.1f\n", note, vel, t.cent, t.exact, t.high, t.partials, t.peakMs, t.after300, t.first, t.second); }
    for (int n : {36, 48, 60, 72}) check(all[n][0].cent < all[n][1].cent * .93 && all[n][1].cent < all[n][2].cent * (n < 70 ? .95 : 1), "harder is brighter");
    check(all[36][2].partials >= 40, "C2 has its partials");
    for (int n : {60, 72, 84}) check(all[n][1].peakMs <= 40 && all[n][2].peakMs <= 40, "struck, not swelling: loudest within 40 ms");
    std::string late, up;
    for (int n = 48; n <= 96; n++) { const Tone t = toneOf(n, 75); const std::string k = " " + std::to_string(n); if (t.peakMs > 60) late += k; if (t.first < 0) up += k; }
    std::printf("  every key C3 to C7 at 75: loudest later than 60 ms:%s; growing in the first half second:%s\n", late.c_str(), up.c_str());
}
static void dynamics() {
    std::printf("touch at Dynamics 100: level of the first 0.2 s, weight and contact time by velocity\n");
    for (int note : {33, 48, 60, 72, 84, 96}) {
        double lv[8]; int i = 0; std::printf("  key %3d:", note);
        for (int vel : {16, 40, 64, 80, 100, 120}) {
            bare(); setp(kdyn, 100); setp(kvolume, -14); run(.1);      // well under the limiter: this is about the piano
            block(128, {E::noteOn(0, note, vel)});
            auto x = capture(8192); lv[i] = 20 * std::log10(rms(x, 0, 8192));
            std::printf(" %5.1f dB %4.0f Hz %.1f ms |", lv[i++], centroid(x), 1000 * plugin->engine().str[note - LO].contact / rate);
        }
        std::printf("  pp to ff %.1f dB\n", lv[5] - lv[0]); check(lv[5] - lv[0] > 26 && lv[5] - lv[0] < 42, "a piano's range");
        for (int k = 1; k < 6; k++) check(lv[k] > lv[k - 1], "harder is louder");
    }
}
static void noises() {
    for (int id : {kknock, ktick, kthump}) {
        std::printf("%-10s dB under the note's own peak (10 ms), C2 C4 C6 C7:", plugin->param(id).name.c_str());
        for (int vel : {30, 75, 120}) {
            std::printf("  v%d", vel);
            for (int note : {36, 60, 84, 96}) {
                std::vector<double> x[2]; for (int on = 0; on < 2; on++) { bare(); setp(id, on ? 50.0f : 0.0f); block(128, {E::noteOn(0, note, vel)}); x[on] = capture(8192); }
                double t = 0, d = 0; for (int a = 0; a + 441 < 8192; a += 220) { t = std::max(t, rms(x[0], a, a + 441)); double s = 0; for (int i = a; i < a + 441; i++) s += (x[1][i] - x[0][i]) * (x[1][i] - x[0][i]); d = std::max(d, std::sqrt(s / 441)); }
                std::printf(" %5.1f", 20 * std::log10(d / t + 1e-9));
            }
        }
        std::printf("\n");
    }
}
static std::vector<double> print(const std::vector<double>& x) {        // third octaves against the whole, dB
    std::vector<double> v; const double lv = 20 * std::log10(rms(x, 0, 8192) + 1e-9);
    for (double f = 60; f < 7000; f *= 1.26) { double e = 0; for (double q = f; q < f * 1.26; q *= 1.012) e += power(x, q); v.push_back(std::max(-60.0, pdB(e / (8192.0 * 8192 / 16)) - lv)); }
    return v;
}
static void nearest(std::vector<std::vector<double>>& shape, std::vector<std::string>& name, double floor, const char* what) {
    double least = 1e9; size_t a = 0, b = 0;
    for (size_t i = 0; i < shape.size(); i++) for (size_t j = 0; j < i; j++) { double d = 0; for (size_t k = 0; k < shape[0].size(); k++) d += std::fabs(shape[i][k] - shape[j][k]); d /= double(shape[0].size()); if (d < least) { least = d; a = i; b = j; } }
    std::printf("  nearest pair: %s and %s, %.1f dB apart on average over third octaves\n", name[a].c_str(), name[b].c_str(), least); check(least > floor, what);
}
static void harps() {
    std::vector<std::vector<double>> shape; std::vector<std::string> name;
    for (int k = 0; k < KINDS; k++) for (int coil = 0; coil < 2; coil++) {
        std::vector<double> v; double all = 0; name.push_back(plugin->param(kharp).choices[size_t(k)] + (coil ? " coil" : " crystal")); std::printf("harp %-22s", name.back().c_str());
        for (int note : {31, 48, 60, 72, 86}) {
            fresh(0); setp(krmix, 0); setp(khuman, 0); setp(kvolume, -6); setp(kharp, float(k)); setp(kpickup, coil * 100.0f); block(128, {E::noteOn(0, note, 88)});
            auto x = capture(8192); const double lv = 20 * std::log10(rms(x, 0, 8192)); all += lv / 5; run(.7); const double later = level(.1);
            std::printf(" | %5.1f dB %4.0f Hz %+4.0f", lv, centroid(x), later - lv); auto q = print(x); v.insert(v.end(), q.begin(), q.end()); v.push_back((later - lv) * 1.5);
        }
        std::printf("\n"); shape.push_back(v); check(all > -40, "a harp sounds");
    }
    nearest(shape, name, 1.2, "all harps and pickups differ");
    // By Key and By Touch
    auto heard = [&](int id, float v, int note, int vel) { bare(); setp(kpickup, 50); setp(id, v); block(128, {E::noteOn(0, note, vel)}); run(.05); return plugin->engine().str[note - LO].blend; };
    std::printf("  pickup 50, By Key 100: C2 %.2f, C6 %.2f; By Touch 100: soft %.2f, hard %.2f\n", heard(kpkey, 100, 36, 80), heard(kpkey, 100, 84, 80), heard(kptouch, 100, 60, 25), heard(kptouch, 100, 60, 120));
    check(heard(kpkey, 100, 36, 80) < .1f && heard(kpkey, 100, 84, 80) > .9f && heard(kptouch, 100, 60, 25) < .2f && heard(kptouch, 100, 60, 120) > .8f, "the pickup follows key and touch");
}
static void dry(int id) { fresh(0); for (int k : {krmix, kdrive, ksqueeze, khuman, krpop, krwear, ktdrift}) setp(k, 0); setp(kvolume, -6); setp(kgrand, 0); setp(id, 100); }
static void reedRow() {
    double worst = 0; for (int n = 29; n <= 96; n++) { dry(kreeds); setp(krpick, 100); block(128, {E::noteOn(0, n, 90)}); auto x = capture(n < 60 ? 16384 : 8192); double at = 0; peakNear(x, hzOf(n), 20, &at); worst = std::max(worst, std::fabs(at)); }
    std::printf("reeds: in tune within %.1f cents\n", worst); check(worst < 3, "reeds in tune");
    double lv[2][2], oct[2]; for (int c = 0; c < 2; c++) for (int v = 0; v < 2; v++) { dry(kreeds); setp(krpick, c * 100.0f); block(128, {E::noteOn(0, 48, v ? 120 : 25)}); auto x = capture(8192); lv[c][v] = 20 * std::log10(rms(x, 0, 8192)); if (v) oct[c] = pdB(power(x, hzOf(60))) - pdB(power(x, hzOf(48))); }
    std::printf("  whisper to full force: %.1f dB (a pluck: hardly any); the octave against the note: plate %.1f dB, coil %.1f dB\n", lv[0][1] - lv[0][0], oct[0], oct[1]); check(lv[0][1] - lv[0][0] > 1 && lv[0][1] - lv[0][0] < 9, "touch hardly matters"); check(oct[0] > -14 && oct[0] > oct[1] + 5, "the plate brings the octave");
    for (int on = 0; on < 2; on++) { dry(kreeds); setp(krpedal, float(on)); setp(ksustain, 100); block(128, {E::noteOn(0, 48, 90)}); run(.3); const double a = level(.05); block(128, {E::noteOff(0, 48)}); run(.25); const double b = level(.05) - a; std::printf("  a quarter second after the key goes up, pedal down, Reed Pedal %s: %.0f dB\n", on ? "On" : "Off", b); check(on ? b > -12 : b < -45, "the pad stops the reed; only Reed Pedal holds it"); }
    dry(kreeds); setp(kroct, 0); block(128, {E::noteOn(0, 60, 90)}); check(plugin->reedRow().reed[48].on, "an octave down"); setp(kroct, 2); run(.05); block(128, {E::noteOff(0, 60)}); check(!plugin->reedRow().reed[48].down, "a reed is let go after its octave was changed");
}
static void tabRow() {
    std::vector<std::vector<double>> shape; std::vector<std::string> name; const char* const nm[8] = {"Piano", "Soft Piano", "Harpsi", "Soft Harpsi", "Lute", "4 Foot", "Organ", "Accent"};
    for (int t = 0; t < 8; t++) {
        dry(ktabs); setp(kt1, t == 0 || t > 4 ? 1.0f : 0.0f); if (t) setp(kt1 + t, 1); std::vector<double> v;
        block(128, {E::noteOn(0, 48, 90), E::noteOn(0, 64, 90)}); auto x = capture(8192); const double a = 20 * std::log10(rms(x, 0, 8192)); v = print(x); run(1); const double b = level(.1); v.push_back((b - a) * 6); { const double early = 20 * std::log10(rms(x, 0, 1500)); v.push_back((early - a) * 12); }
        std::printf("tab %-12s %5.1f dB, weight %4.0f Hz, %.0f dB a second later\n", nm[t], a, centroid(x), b - a); check(a > -45, "a tab sounds"); if (t == 6) check(b > a - 4, "Organ holds"); if (t == 0) check(b < a - 4, "Piano dies away"); shape.push_back(v); name.push_back(nm[t]);
    }
    nearest(shape, name, .5, "all tabs differ");
    double lv[2]; for (int v = 0; v < 2; v++) { dry(ktabs); block(128, {E::noteOn(0, 60, v ? 120 : 20)}); lv[v] = level(.2); } std::printf("  whisper to full force: %.1f dB (no touch at all)\n", lv[1] - lv[0]); check(std::fabs(lv[1] - lv[0]) < .7, "no touch");
    dry(ktabs); setp(ktbright, 100); setp(ktbuzz, 100); block(128, {E::noteOn(0, 96, 90)}); { auto x = capture(16384); const double f = hzOf(96); double in = 0, all = 0; for (int k = 1; k * f < 20000; k++) in += std::pow(10, peakNear(x, k * f, 8) / 10); for (double q = 200; q < 20000; q += 5) { const double r = q / f, off = std::fabs(r - std::round(r)); if (off > .04) all = std::max(all, power(x, q)); } std::printf("  aliases of C7: %.0f dB\n", pdB(all) - pdB(in)); check(pdB(all) - pdB(in) < -55, "no aliases to hear"); }
    // zones
    fresh(0); for (int k : {kgrand, kreeds, ktabs}) setp(k, 100); setp(krzone, 1); setp(kszone, 2); run(.05); block(128, {E::noteOn(0, 48, 90), E::noteOn(0, 72, 90)});
    check(plugin->reedRow().reed[48].on && !plugin->reedRow().reed[72].on && !plugin->engine().str[48 - LO].on && plugin->engine().str[72 - LO].on && plugin->tabRow().key[48].on && plugin->tabRow().key[72].on, "zones");
    std::printf("zones: reeds below, strings above, tabs everywhere\n");
}
static double fall(int note, float pedalAt, double wait, bool cc = false) {        // dB lost in `wait` seconds after the key goes up
    bare(); if (!cc) setp(ksustain, pedalAt);
    if (cc) block(128, {E::cc(0, 64, int(pedalAt * 1.27f)), E::noteOn(0, note, 90)}); else block(128, {E::noteOn(0, note, 90)});
    run(.4); double a = level(.05); block(128, {E::noteOff(0, note)}); run(wait - .05); return level(.05) - a;
}
static void pedals() {
    static const float tS[9] = {.85f, .75f, .50f, .30f, .20f, .13f, .12f, .12f, .12f};
    std::printf("damper, seconds to -60 dB from the first 40 (table):");
    for (int note : {24, 36, 48, 60, 72, 84}) {
        bare(); setp(kstaylow, 0); block(128, {E::noteOn(0, note, 100)}); run(.4); double a = level(.03); block(128, {E::noteOff(0, note)});
        double t = 0; while (level(.0232) > a - 40 && t < 5) t += .0232; t *= 1.5;
        std::printf("  %d: %.2f (%.2f)", note, t, over(tS, float(note))); check(t > .03 && t < 1.5, "the damper stops the string");
    }
    std::printf("\nhalf pedal, dB lost half a second after the key goes up, C3, pedal 0 30 50 70 85 100:");
    double last = -999; for (int p : {0, 30, 50, 70, 85, 100}) { double d = fall(48, float(p), .5); std::printf(" %.0f", d); check(d >= last - .5, "more pedal rings longer"); last = d; }
    check(last > -12, "the pedal holds");
    std::printf("  (CC64 at half: %.0f)\n", fall(48, 50, .5, true));
    check(fall(95, 0, .3) > -25, "no damper over the top strings"); check(fall(84, 0, .3) < -40, "a damper over C6");
    // sostenuto holds what is down and nothing else
    bare(); block(128, {E::noteOn(0, 48, 90)}); run(.2); block(128, {E::cc(0, 66, 127)}); block(128, {E::noteOff(0, 48)}); run(.6); double held = level(.05);
    block(128, {E::noteOn(0, 72, 90)}); run(.1); block(128, {E::noteOff(0, 72)}); run(.5); check(plugin->engine().str[72 - LO].on == false && plugin->engine().str[48 - LO].on, "the sostenuto holds its key only");
    block(128, {E::cc(0, 66, 0)}); run(.8); check(level(.05) < held - 35, "and lets it go");
    // una corda
    double u[2], w[2]; for (int on = 0; on < 2; on++) { bare(); block(128, {E::cc(0, 67, on * 127), E::noteOn(0, 60, 90)}); auto x = capture(8192); u[on] = 20 * std::log10(rms(x, 0, 8192)); w[on] = centroid(x); }
    std::printf("soft pedal: %.1f dB, weight %.0f to %.0f Hz\n", u[1] - u[0], w[0], w[1]); check(u[1] < u[0] - 1.5, "the soft pedal is softer");
    // the open strings: a short C4 with the pedal down, what the others keep
    for (int r : {45, 100}) {
        double q[2]; for (int on = 0; on < 2; on++) { bare(); setp(kreson, on ? float(r) : 0); setp(ksustain, 100); run(.2); block(128, {E::noteOn(0, 60, 100)}); auto x = capture(8192); q[0] = 20 * std::log10(rms(x, 0, 8192)); plugin->engine().str[60 - LO].dying = false; Piano::hush(plugin->engine().str[60 - LO], .05f, float(rate)); run(.35); if (on) q[1] = level(.2); }
        std::printf("open strings at Resonance %d: %.1f dB under the note once it is cut out\n", r, q[1] - q[0]); check(q[1] - q[0] < -14 && q[1] - q[0] > -62, "the open strings answer");
    }
    // a second stroke adds
    bare(); block(128, {E::noteOn(0, 45, 110)}); run(.3); auto x0 = capture(4096); block(128, {E::noteOff(0, 45), E::noteOn(0, 45, 6)}); auto x1 = capture(4096);
    std::printf("a whisper after a loud stroke on the same key: %.1f dB\n", 20 * std::log10(rms(x1, 1000, 4096) / rms(x0, 0, 4096))); check(rms(x1, 1000, 4096) > .5 * rms(x0, 0, 4096), "a new stroke does not wipe the string");
    // ten notes and more at full force with the pedal
    fresh(0); setp(ksustain, 100); double pk = 0; Piano& p = plugin->engine(); int most = 0;
    for (int c = 0; c < 8; c++) { for (int k = 0; k < 10; k++) block(64, {E::noteOn(0, 30 + (c * 5) % 12 + k * 5, 127)}); for (int b = 0; b < 200; b++) { block(128); for (int i = 0; i < 128; i++) pk = std::max(pk, double(std::fabs(L[i]))); most = std::max(most, p.used); } for (int k = 0; k < 10; k++) block(64, {E::noteOff(0, 30 + (c * 5) % 12 + k * 5)}); }
    std::printf("eighty keys at full force into the pedal: peak %.2f, up to %d groups, %d sets sounding, loudest group dropped %.0f dB\n", pk, most, p.sounding, 10 * std::log10(p.loudestDrop + 1e-20)); check(pk <= 1, "bounded");
    block(128, {E::cc(0, 123, 0)}); setp(ksustain, 0); setp(krmix, 0); for (int half = 0; half < 4; half++) { run(.5); std::printf("  all notes off, after %.1f s: %.0f dB\n", .55 * (half + 1), level(.05)); }
    check(level(.05) < -75, "all notes off");
}
static float keyAt(float k) { const int i = int(k); const float a = i ? kRight[i - 1] : 0; return a + (kRight[i] - a) * (k - float(i)); }
static void hands() {
    fresh(0); run(2.2); auto n = [&] { int c = 0; for (auto& s : plugin->engine().str) c += s.on && s.tap > 0; return c; };
    setp(ktapy, .5f); setp(ktapx, keyAt(24.5f)); run(.02); check(n() == 1 && plugin->engine().str[60 - LO].on, "a tap on the 25th hammer plays middle C");
    double soft = 0, hard = 0; run(3); check(!plugin->engine().str[60 - LO].down, "and lets it go");
    for (int t = 0; t < 2; t++) { fresh(0); run(2.2); setp(ktapy, t ? 1.0f : .02f); setp(ktapx, keyAt(24.5f)); (t ? hard : soft) = level(.3); }
    std::printf("finger: far up the string is %.1f dB louder than at the hammer\n", hard - soft); check(hard > soft + 6, "higher is harder");
    fresh(0); run(2.2); setp(ktapy, .3f); setp(ktapx, keyAt(10.5f)); run(.03); for (int i = 1; i <= 24; i++) { setp(ktapx, keyAt(10.5f + i * .5f)); run(.012); } check(n() == 13, "a stroke plays every string it crosses");
    fresh(0); run(2.2); plugin->setProgram(0); run(.1); check(n() == 0, "picking a program plays nothing");
    fresh(0); setp(ktrans, 12); block(128, {E::noteOn(0, 60, 90)}); check(plugin->engine().str[72 - LO].on, "transpose"); setp(ktrans, 0); block(128, {E::noteOff(0, 60)}); check(!plugin->engine().str[72 - LO].down, "a transposed key is let go");
    // pitch: temperaments and the bend
    auto pitch = [&](int note) { auto x = capture(16384); double at = 0; peakNear(x, hzOf(note), 60, &at); return at; };
    for (int t = 0; t < 5; t++) { bare(); setp(kstretch, 0); setp(kdetune, 0); setp(ktemper, float(t)); block(128, {E::noteOn(0, 64, 80)}); run(.05); std::printf("temperament %-11s E4 %+.0f cents\n", plugin->param(ktemper).choices[size_t(t)].c_str(), pitch(64)); }
    bare(); setp(kstretch, 0); block(128, {E::noteOn(0, 60, 90)}); run(.1); E bend; bend.size = 3; bend.data[0] = 0xE0; bend.data[1] = 0; bend.data[2] = 96; bend.sampleOffset = 0; block(128, {bend}); run(.05);
    { auto x = capture(16384); double at = 0; peakNear(x, hzOf(61), 30, &at); check(std::fabs(at) < 5, "half a bend is a semitone"); }
    // the electric bow holds a note
    bare(); setp(kebow, 100); block(128, {E::noteOn(0, 57, 90)}); run(2); double a = level(); run(6); double b = level(); std::printf("e-bow: %.1f dB over six seconds\n", b - a); check(b > a - 6, "the bow holds");
    bare(); setp(kebow, 0); block(128, {E::noteOn(0, 57, 90)}); run(1); E prs; prs.size = 3; prs.data[0] = 0xA0; prs.data[1] = 57; prs.data[2] = 127; prs.sampleOffset = 0; block(128, {prs}); run(1); a = level(); run(4); b = level(); std::printf("  by pressing one key: %.1f dB over four seconds\n", b - a); check(b > a - 6.5, "pressure bows");
    // the felt, the mute, the tacks, the paper
    for (int id : {kfelt, kmute, ktack, kbuzz}) { bare(); block(128, {E::noteOn(0, 48, 90)}); auto x = capture(8192); run(.3); double l0 = level(.1); bare(); setp(id, 100); block(128, {E::noteOn(0, 48, 90)}); auto y = capture(8192); run(.3); double l1 = level(.1);
        std::printf("%-10s at 100: %+.1f dB at the start, %+.1f half a second later, weight %.0f to %.0f Hz\n", plugin->param(id).name.c_str(), 20 * std::log10(rms(y, 0, 8192) / rms(x, 0, 8192)), l1 - l0, centroid(x), centroid(y)); }
}
static void parts() {
    // every sound parameter changes the sound: each at its two ends in a setting where it can be heard
    std::vector<std::string> dead;
    auto play = [&](int id, float v) {
        fresh(0); rate = 44100;
        setp(kcmix, 40); setp(kemix, 40); setp(krmix, 40); setp(kreson, 70); setp(khuman, 0); setp(kebow, 20); setp(kwow, 30); setp(klofi, 40); setp(kreeds, 60); setp(ktabs, 60); setp(kpickup, 50); setp(ktdepth, 40); setp(kpmix, 40); setp(kdrive, 20); setp(ktapy, .4f); setp(ktapx, .3f);
        if (id == kroot) setp(ktemper, 2);
        if (id == kpnoise) setp(ksustain, 0);
        if (id == krpedal) setp(ksustain, 100);
        if (id == ksplit) { setp(krzone, 1); setp(kszone, 2); }
        if (id == khum || id == kspot || id == kclose || id == kcoil) setp(kpickup, 100);
        if (id == kreson || id == koring || id == kowide || id == kotone) { setp(ksustain, 100); setp(kreson, 100); setp(krmix, 0); setp(kemix, 0); }
        const bool low = id == kbite || id == kclang || id == kbuzz || id == klength;
        if (id != ksost) setp(id, v);
        std::vector<double> all;
        E bend; bend.size = 3; bend.data[0] = 0xE0; bend.data[1] = 0; bend.data[2] = 90; bend.sampleOffset = 0;
        run(0.1); setp(ktapx, 0.32f); if (id == ktapforce || id == ktaplen) run(.1);
        if (low) block(128, {bend, E::cc(0, 1, 90), E::noteOn(0, 29, 120)}); else block(128, {bend, E::cc(0, 1, 90), E::noteOn(0, 41, 60), E::noteOn(0, 65, 120), E::noteOn(0, 69, 90), E::noteOn(0, 88, 80), E::cc(0, 66, 0)});
        { E pr; pr.size = 2; pr.data[0] = 0xD0; pr.data[1] = 100; pr.sampleOffset = 0; block(128, {pr}); }
        auto a = capture(128 * 150); all.insert(all.end(), a.begin(), a.end());
        if (id == ksost) setp(id, v);
        if (id == kpnoise) setp(ksustain, 100);
        if (id == kreson) for (auto& q : plugin->engine().str) if (q.on) Piano::hush(q, .05f, float(rate));
        if (id == ksost) run(.02);
        block(128, {E::noteOff(0, 41), E::noteOff(0, 65), E::noteOff(0, 69), E::noteOff(0, 88)});
        auto b = capture(128 * 200); all.insert(all.end(), b.begin(), b.end());
        if (id == ktaplen) { b = capture(128 * 900); all.insert(all.end(), b.begin(), b.end()); }
        return all;
    };
    for (int j = 1; j < kSound; j++) {
        if (j % shards != shard) continue;
        const auto& d = plugin->param(j);
        float lo = d.min, hi = d.max; std::string name = d.name;
        auto a = play(j, lo), b = play(j, hi);
        double df = 0, s = 0;
        for (size_t i = 0; i < a.size(); i++) { df += (a[i] - b[i]) * (a[i] - b[i]); s += a[i] * a[i] + b[i] * b[i]; }
        if (df < 1e-5 * s) dead.push_back(name);
    }
    for (auto& n : dead) std::printf("dead knob: %s\n", n.c_str());
    check(dead.empty(), "every knob does something");
    std::printf("parts: every sound knob changes the sound (share %d of %d)\n", shard + 1, shards);
}
static void worstBlock(int detail) {                                 // the block in which ten hammers fly: the one an MPC could miss
    double top = 0, ons = 1e9;
    for (int turn = 0; turn < 6; turn++) {
        fresh(0); setp(kdetail, float(detail)); setp(ksustain, 100); run(.2);
        const E ev[10] = {E::noteOn(0, 31, 110), E::noteOn(0, 38, 110), E::noteOn(0, 43, 110), E::noteOn(0, 47, 110), E::noteOn(0, 50, 110), E::noteOn(0, 55, 110), E::noteOn(0, 59, 110), E::noteOn(0, 62, 110), E::noteOn(0, 67, 110), E::noteOn(0, 71, 110)};
        spent = 0; mpc::ProcessContext c; c.outputs = out; c.numOutputs = 2; c.numFrames = 128; c.midi = ev; c.numMidiEvents = 10; c.sampleRate = rate;
        auto start = Clock::now(); plugin->process(c); double one = std::chrono::duration<double>(Clock::now() - start).count(); ons = std::min(ons, one);
        double t = 1e9; for (int b = 0; b < 3; b++) { spent = 0; block(128); t = b ? std::max(t, spent) : spent; } top = turn ? std::min(top, t) : t;
    }
    std::printf("speed: ten keys in one block of 128, Detail %s: that block %.1f %% of its time, the next three at most %.1f %%\n", plugin->param(kdetail).choices[size_t(detail)].c_str(), 100 * ons / (128 / rate), 100 * top / (128 / rate));
}
static void speed() {
    auto time = [&](const char* what, double s = 4) { spent = 0; rendered = 0; int most = 0; double top = 0; for (int i = 0; i < int(s * 20); i++) { double was = spent; run(0.05); top = std::max(top, (spent - was) / .05); most = std::max(most, plugin->engine().used); }
        std::printf("speed: %s: %.2f %% of one core of this PC, worst 50 ms %.2f %%, up to %d x 4 partials\n", what, 100 * spent / (rendered / rate), 100 * top, most); };
    fresh(0); run(3); time("nothing played");
    block(128, {E::noteOn(0, 36, 100), E::noteOn(0, 55, 100), E::noteOn(0, 60, 100), E::noteOn(0, 64, 100), E::noteOn(0, 67, 100)});
    time("first program, five keys");
    for (int detail = 0; detail < 3; detail++) {
        fresh(0); setp(kdetail, float(detail)); setp(ksustain, 100); run(.2);
        for (int n : {31, 38, 43, 47, 50, 55, 59, 62, 67, 71}) block(16, {E::noteOn(0, n, 110)});
        char t[80]; std::snprintf(t, sizeof t, "ten keys and the pedal, Detail %s", plugin->param(kdetail).choices[size_t(detail)].c_str()); time(t, 3);
    }
    for (int d = 0; d < 3; d++) worstBlock(d);
    fresh(0); for (int k : {kcmix, kemix, kpmix, ktdepth, kdrive, klofi, kwow, kdust, ksqueeze, kreson, kreeds, ktabs, kpickup, ktack}) setp(k, 60); setp(kdetail, 2); setp(ksustain, 100);
    spent = 0; rendered = 0; int most = 0; double top = 0;
    for (int c = 0; c < 30; c++) { double was = spent; for (int k = 0; k < 10; k++) block(16, {E::noteOn(0, 24 + (c * 7 + k * 5) % 72, 115)}); run(.1); top = std::max(top, (spent - was) / .1); most = std::max(most, plugin->engine().used); }
    std::printf("speed: worst case, a hundred keys a second into the pedal, Detail Full, every effect: %.2f %% of one core, worst 100 ms %.2f %%, up to %d x 4 partials\n", 100 * spent / (rendered / rate), 100 * top, most);
}
// Fast runs and big chords into the pedal, over every program: how loud is the loudest thing the budget has to take away?
static void cutoff() {
    float worst = 1e-9f; int most = 0; std::string who;
    const int programs = Roadcasez().numPrograms();
    for (int pr = 0; pr < programs; pr++) {
        if (pr % shards != shard) continue;
        fresh(pr); setp(ksustain, 100);
        Piano& h = plugin->engine(); float peak = 1e-6f;
        for (int b = 0; b < 344 * 5; b++) {
            const int k = 33 + (b / 40 * 7) % 48;
            if (b % 40 == 0) block(128, {E::noteOff(0, k), E::noteOn(0, k, 100)}); else block(128);
            for (auto& s : h.str) if (s.on) peak = std::max(peak, s.level);
            most = std::max(most, h.sounding);
        }
        const float q = std::sqrt(h.loudestDrop) / peak; if (q > worst) { worst = q; who = plugin->programName(pr); }
    }
    std::printf("cut-off: one program in %d, up to %d string sets, loudest partials dropped %.0f dB under the loudest string (%s)\n", shards, most, 20 * std::log10(worst), who.c_str());
    check(worst < .02f, "nothing is cut off while it can be heard");
}
// The first note after a load against the same note later: does it come in at its full level, or fade in? `soon`: it arrives in the
// very first block, before a silent one could settle anything. Peak of the first 12 ms and level of the first 3 ms, in dB.
template <class F> static void firstNote(const char* name, int note, F setup) {
    for (bool soon : {false, true}) {
        double peak[2] = {}, sum[2] = {};
        fresh(0); setup();
        if (!soon) run(0.5);
        for (int k = 0; k < 2; k++) {
            block(128, {E::noteOn(0, note, 100)});
            for (int b = 0; b < 4; b++) {
                for (int i = 0; i < 128; i++) { peak[k] = std::max(peak[k], double(std::fabs(L[i]))); if (b == 0) sum[k] += double(L[i]) * L[i]; }
                block(128);
            }
            block(128, {E::noteOff(0, note)}); run(4);
        }
        const double p = 20 * std::log10(peak[0] / peak[1]), e = 10 * std::log10((sum[0] + 1e-20) / (sum[1] + 1e-20));
        std::printf("first note, %-22s %s: peak %+5.1f dB, first 3 ms %+5.1f dB against the second\n", name, soon ? "at once    " : "after 0.5 s", p, e);
        if (!std::getenv("MEASURE")) check(std::fabs(p) < 1.5, "the first note does not fade in");
    }
}
static void firstNotes() {
    firstNote("as it comes", 45, [] { setp(krmix, 0); setp(khuman, 0); });
    firstNote("higher key", 72, [] { setp(krmix, 0); setp(khuman, 0); });
    firstNote("Drive, Lo-Fi", 45, [] { setp(krmix, 0); setp(khuman, 0); setp(kdrive, 80); setp(klofi, 60); setp(kwow, 0); setp(kdust, 0); });
    firstNote("coil", 45, [] { setp(krmix, 0); setp(khuman, 0); setp(kpickup, 100); });
    firstNote("reeds", 55, [] { setp(krmix, 0); setp(kgrand, 0); setp(kreeds, 100); setp(krpop, 0); });
}
int main(int argc, char** argv) {
    bool save = false; std::vector<std::string> want;
    for (int i = 1; i < argc; i++) if (!std::strcmp(argv[i], "--wav")) save = true; else {
        std::string a = argv[i]; const size_t at = a.find('@');
        if (at != std::string::npos) { std::sscanf(a.c_str() + at, "@%d/%d", &shard, &shards); a.resize(at); }
        want.push_back(a);
    }
    auto on = [&](const char* n) { return want.empty() || std::find(want.begin(), want.end(), n) != want.end(); };
    plugin = new Roadcasez();
    if (on("strings")) { tuning(); partials(); decays(); }
    if (on("tone")) tone();
    if (on("touch")) { dynamics(); noises(); firstNotes(); }
    if (on("harps")) harps();
    if (on("reeds")) reedRow();
    if (on("tabs")) tabRow();
    if (on("pedals")) pedals();
    if (on("hands")) hands();
    if (on("parts")) parts();
    if (on("bank")) bank(save);
    if (on("stress")) stress();
    if (on("cutoff")) cutoff();
    if (on("speed")) speed();
    std::printf("probe: all checks passed\n");
    return 0;
}
