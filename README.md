# GenerativeGaming

**Dynamic Gameplay-to-Narrative Engine Combining Big Arc Character Development and Three-Act Plot Progression**

`GenerativeGaming` connects real-time controller and keyboard inputs directly into deterministic narrative formulas—updating character stability (**Big Arc**) and story tension (**Three-Act Structure**) on the fly while streaming live environment render parameters over HTTP (`localhost:8001`) to Unity 6 and [GenerativeCinematicContinuity (GCC)](https://github.com).

---

## Repository Architecture

* **`gameplay_narrative_bridge.py`:** Core state engine mapping controller inputs (`A`, `B`, `X`, `Y`) into character stability (`Trauma` vs. `Redemption` multipliers) and Three-Act tension thresholds (`Act I < 0.40`, `Act II >= 0.40`, `Act III >= 0.80`).
* **`gamepad_controller.py`:** Polls USB/Bluetooth gamepads via `pygame`/SDL2 when installed, with automatic keyboard fallback (`A`/`B`/`X`/`Y`).
* **`gcc_http_bridge.py`:** Zero-dependency local REST server (`http://127.0.0`) exposing live narrative telemetry and `render_parameters` (`fog_density`, `audio_lowpass_hz`).
* **`play_generative_game.py`:** Unified CLI runner combining live controller polling with the `localhost:8001` Unity bridge.
* **`unity_client/GccNetworkBridge.cs`:** Drop-in Unity 6 `MonoBehaviour` polling `http://127.0.0` to modulate scene fog and audio low-pass filters in real time.

---

## Quick Start

```bash
# 1. Run automated unit tests & HTTP bridge verification
python3 test_narrative_bridge.py
python3 play_generative_game.py --demo

# 2. Launch live interactive gamepad / keyboard session + localhost:8001 bridge
python3 play_generative_game.py
```

### Unity 6 Integration

1. Copy `unity_client/GccNetworkBridge.cs` into your Unity 6 project's `Assets/Scripts/` folder.
2. Attach `GccNetworkBridge` to a persistent scene GameObject (optionally assigning an `AudioLowPassFilter`).
3. Start `python3 play_generative_game.py` and press **Play** in Unity 6 to drive scene atmosphere from your controller inputs.

---

## License

Licensed under the **AGPL-3.0 License** — see `LICENSE` for details.
