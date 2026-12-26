#include "BriansEngineNarrativeBridge.hpp"
#include <cassert>
#include <cmath>
#include <iostream>

int main() {
    using namespace brians_engine::narrative;
    NarrativeBridgeClient client;
    const char* sample = R"({"button":"Y","act":3,"tension":0.86,"stability":0.41,"render_parameters":{"fog_density":0.0888,"audio_lowpass_hz":12560}})";
    assert(client.ingest_json(sample));
    auto st = client.snapshot();
    assert(st.act == 3 && st.audio_lowpass_hz == 12560 && client.updates() == 1);
    std::cout << "[PASS] BriansEngineNarrativeBridge verified.\n";
    return 0;
}
