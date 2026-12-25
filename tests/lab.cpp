// Roadcasez lab: renders single notes and phrases to raw floats for tools/lab.py.   build/lab out.f32 seconds "id=value,..." "note:vel:on:off,..."
#define GC_PLUGIN_ENTRY(X)
#include "../src/Roadcasez.cpp"
#include <cstdio>
#include <cstdlib>
#include <string>
int main(int argc, char** argv) {
    if (argc < 5) return 1;
    using E = mpc::MidiEvent;
    Roadcasez p; p.prepare(44100, 128); p.setProgram(0);
    std::string s = argv[3];
    for (size_t a = 0; a < s.size();) { size_t e = s.find(',', a); if (e == std::string::npos) e = s.size(); const std::string t = s.substr(a, e - a); const size_t q = t.find('='); bool ok = false; for (int i = 0; i < Count; i++) if (p.param(i).id == t.substr(0, q)) { p.set(i, float(std::atof(t.c_str() + q + 1))); ok = true; } if (!ok) { std::fprintf(stderr, "no %s\n", t.c_str()); return 2; } a = e + 1; }
    struct N { int note, vel; double on, off; }; std::vector<N> notes; s = argv[4];
    for (size_t a = 0; a < s.size();) { size_t e = s.find(',', a); if (e == std::string::npos) e = s.size(); N n{}; std::sscanf(s.substr(a, e - a).c_str(), "%d:%d:%lf:%lf", &n.note, &n.vel, &n.on, &n.off); notes.push_back(n); a = e + 1; }
    FILE* f = std::fopen(argv[1], "wb"); float L[64], R[64], *out[] = {L, R};
    p.reset();
    for (long at = 0; at < long(std::atof(argv[2]) * 44100); at += 64) {
        std::vector<E> ev; for (auto& n : notes) { if (long(n.off * 44100) / 64 == at / 64) ev.push_back(E::noteOff(0, n.note)); if (long(n.on * 44100) / 64 == at / 64) ev.push_back(E::noteOn(0, n.note, n.vel)); }
        mpc::ProcessContext c; c.outputs = out; c.numOutputs = 2; c.numFrames = 64; c.midi = ev.data(); c.numMidiEvents = int(ev.size()); c.sampleRate = 44100;
        p.process(c); for (int i = 0; i < 64; i++) { std::fwrite(L + i, 4, 1, f); std::fwrite(R + i, 4, 1, f); }
    }
    std::fclose(f); return 0;
}
