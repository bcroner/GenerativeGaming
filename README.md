# GenerativeGaming

**Dynamic Gameplay-to-Narrative Engine Combining Big Arc Character Development and Three-Act Plot Progression**

`GenerativeGaming` connects real-time controller inputs and player choices directly into deterministic narrative formulas—updating character stability (**Big Arc**) and story tension (**Three-Act Structure**) on the fly while outputting environment render parameters compatible with [GenerativeCinematicContinuity (GCC)](https://github.com) and [GenerativeCinema](https://github.com).

---

## Core Gameplay & Narrative Loop

1. **Controller Input Mapping (`gameplay_narrative_bridge.py`):**
   * **`[A]` Help / Protect Ally:** Increases character redemption and stability while steadily advancing plot tension.
   * **`[B]` De-escalate / Retreat:** Lowers immediate scene tension and preserves character composure.
   * **`[X]` Investigate / Risk Clue:** Uncovers plot threads, raising Act tension moderately.
   * **`[Y]` Confront / Aggressive Strike:** High trauma and high tension spike, pushing the story toward Act II (`>= 0.40`) and Act III (`>= 0.80`) boundaries.
2. **GCC Render Parameter Bridge:** Every input recalculates exponential fog density and audio low-pass filter frequencies so 3D game clients (such as Unity 6) dynamically mirror the protagonist's psychological state.

---

## Quick Start

```bash
# Run automated unit tests & non-interactive Three-Act demo
python3 test_narrative_bridge.py
python3 play_generative_game.py --demo

# Launch the interactive CLI prototype
python3 play_generative_game.py
```

---

## License

Licensed under the **AGPL-3.0 License** — see `LICENSE` for details.
