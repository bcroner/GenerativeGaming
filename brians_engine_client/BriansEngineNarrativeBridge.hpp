#pragma once
// Drop-in C++20 header-only bridge for bcroner/BriansGameEngine
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <string>
#include <string_view>
#include <thread>

namespace brians_engine::narrative {

struct NarrativeFrameState {
    int   act              = 1;
    float tension          = 0.10f;
    float stability        = 0.65f;
    float fog_density      = 0.02f;
    int   audio_lowpass_hz = 22000;
};

class NarrativeBridgeClient {
public:
    explicit NarrativeBridgeClient(std::string blueprint_url = "http://127.0.0")
        : url_(std::move(blueprint_url)) {}

    ~NarrativeBridgeClient() { stop(); }

    void start_async(int poll_interval_ms = 250) {
        if (running_.exchange(true)) return;
        worker_ = std::thread([this, poll_interval_ms]() {
            while (running_.load(std::memory_order_relaxed)) {
                poll_once();
                std::this_thread::sleep_for(std::chrono::milliseconds(poll_interval_ms));
            }
        });
    }

    void stop() {
        if (!running_.exchange(false)) return;
        if (worker_.joinable()) worker_.join();
    }

    bool ingest_json(std::string_view json) {
        if (json.find("\"act\"") == std::string_view::npos) return false;
        NarrativeFrameState next = snapshot();
        next.act              = parse_int(json, "\"act\"", next.act);
        next.tension          = parse_float(json, "\"tension\"", next.tension);
        next.stability        = parse_float(json, "\"stability\"", next.stability);
        next.fog_density      = parse_float(json, "\"fog_density\"", next.fog_density);
        next.audio_lowpass_hz = parse_int(json, "\"audio_lowpass_hz\"", next.audio_lowpass_hz);

        std::lock_guard<std::mutex> lock(mtx_);
        state_ = next;
        update_count_.fetch_add(1, std::memory_order_relaxed);
        return true;
    }

    bool poll_once() {
        std::string cmd = "curl -fsS --max-time 1 \"" + url_ + "\" 2>/dev/null";
        FILE* pipe = popen(cmd.c_str(), "r");
        if (!pipe) return false;
        std::string out;
        char buf[512];
        while (std::fgets(buf, sizeof(buf), pipe) != nullptr) out += buf;
        if (pclose(pipe) != 0 || out.empty()) return false;
        return ingest_json(out);
    }

    [[nodiscard]] NarrativeFrameState snapshot() const {
        std::lock_guard<std::mutex> lock(mtx_);
        return state_;
    }

    [[nodiscard]] uint64_t updates() const noexcept {
        return update_count_.load(std::memory_order_relaxed);
    }

private:
    static int parse_int(std::string_view j, std::string_view k, int fallback) {
        size_t p = j.find(k);
        if (p == std::string_view::npos) return fallback;
        p = j.find(':', p + k.size());
        return (p == std::string_view::npos) ? fallback : std::atoi(std::string(j.substr(p + 1)).c_str());
    }

    static float parse_float(std::string_view j, std::string_view k, float fallback) {
        size_t p = j.find(k);
        if (p == std::string_view::npos) return fallback;
        p = j.find(':', p + k.size());
        return (p == std::string_view::npos) ? fallback : std::strtof(std::string(j.substr(p + 1)).c_str(), nullptr);
    }

    std::string           url_;
    mutable std::mutex    mtx_;
    NarrativeFrameState   state_{};
    std::atomic<bool>     running_{false};
    std::atomic<uint64_t> update_count_{0};
    std::thread           worker_;
};

} // namespace brians_engine::narrative
