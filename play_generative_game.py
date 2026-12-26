"""
GenerativeGaming — Playable Interactive CLI Prototype
Use controller buttons (A, B, X, Y) or keyboard shortcuts to drive a Three-Act story.
"""

import sys
from gameplay_narrative_bridge import CharacterArcState, GameplayNarrativeBridge, CONTROLLER_ACTION_MAP


def run_demo_session() -> None:
    hero = CharacterArcState(character_id="miller_01", name="Officer Miller", stability=0.65)
    bridge = GameplayNarrativeBridge(hero)

    for btn in ["X", "Y", "A", "Y", "A"]:
        state = bridge.process_controller_input(btn)
        print(
            f"Input [{state['button']}] {state['action']} -> "
            f"Act {state['act']} | Tension: {state['tension']:.2f} | "
            f"{state['character']} Stability: {state['stability']:.2f}"
        )

    assert bridge.plot.act == 3
    print("[PASS] GenerativeGaming CLI demo completed full Three-Act progression.")


def run_interactive() -> None:
    hero = CharacterArcState(character_id="miller_01", name="Officer Miller", stability=0.65)
    bridge = GameplayNarrativeBridge(hero)

    print("=== GenerativeGaming Interactive Story Prototype ===")
    for btn, meta in CONTROLLER_ACTION_MAP.items():
        print(f"  [{btn}] {meta['name']}")
    print("  [Q] Quit\n")

    while True:
        choice = input(f"[Act {bridge.plot.act} | Stability {hero.stability:.2f} | Tension {bridge.plot.tension:.2f}] Press A/B/X/Y or Q: ").strip().upper()
        if choice == "Q":
            break
        if choice not in CONTROLLER_ACTION_MAP:
            print("Invalid input. Choose A, B, X, Y, or Q.")
            continue
        state = bridge.process_controller_input(choice)
        print(f" -> {state['action']} | Act {state['act']} | Stability: {state['stability']:.2f} | Fog: {state['render_parameters']['fog_density']}\n")


if __name__ == "__main__":
    if "--demo" in sys.argv:
        run_demo_session()
    else:
        run_interactive()
