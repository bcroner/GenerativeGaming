"""
GenerativeGaming — Unified Live Gamepad + HTTP JSON Bridge Runner
Reads USB/Bluetooth gamepad (or keyboard fallback) inputs, advances the Big Arc
and Three-Act narrative state, and streams updates live to http://127.0.0.
"""

import json
import sys
import time
import urllib.request
from gameplay_narrative_bridge import CharacterArcState, GameplayNarrativeBridge, CONTROLLER_ACTION_MAP
from gamepad_controller import UniversalControllerPoller
from gcc_http_bridge import NarrativeBridgeServer


def run_demo_session() -> None:
    hero = CharacterArcState(character_id="miller_01", name="Officer Miller", stability=0.65)
    server = NarrativeBridgeServer(GameplayNarrativeBridge(hero), port=8001)
    server.start(background=True)

    for btn in ["X", "Y", "A", "Y", "A"]:
        state = server.push_button(btn)
        print(
            f"Input [{state['button']}] {state['action']} -> "
            f"Act {state['act']} | Tension: {state['tension']:.2f} | "
            f"{state['character']} Stability: {state['stability']:.2f}"
        )

    with urllib.request.urlopen("http://127.0.0") as resp:
        live = json.loads(resp.read().decode("utf-8"))
        assert live["act"] == 3

    server.stop()
    print("[PASS] GenerativeGaming unified gamepad + localhost:8001 bridge demo verified.")


def run_interactive() -> None:
    hero = CharacterArcState(character_id="miller_01", name="Officer Miller", stability=0.65)
    server = NarrativeBridgeServer(GameplayNarrativeBridge(hero), port=8001)
    server.start(background=True)
    poller = UniversalControllerPoller()

    print("=== GenerativeGaming Live Interactive Session ===")
    print(f"Input Device : {poller.device_name}")
    print("Unity Bridge : http://127.0.0")
    for btn, meta in CONTROLLER_ACTION_MAP.items():
        print(f"  [{btn}] {meta['name']}")
    print("  [Q] Quit\n")

    try:
        while True:
            action = poller.poll_next_action()
            if action == "QUIT":
                break
            if action is None:
                if poller.has_hardware_gamepad:
                    time.sleep(0.02)
                continue

            state = server.push_button(action)
            print(
                f" -> [{state['button']}] {state['action']} | "
                f"Act {state['act']} | Stability: {state['stability']:.2f} | "
                f"Tension: {state['tension']:.2f} | Fog: {state['render_parameters']['fog_density']}"
            )
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()
        print("\nSession closed.")


if __name__ == "__main__":
    if "--demo" in sys.argv:
        run_demo_session()
    else:
        run_interactive()
