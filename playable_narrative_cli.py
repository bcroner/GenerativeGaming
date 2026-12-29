#!/usr/bin/env python3
import sys
import requests

BRIDGE_URL = "http://127.0.0.1:8081"

def main():
    print("=== GenerativeGaming Interactive LLM Narrative Prototype ===")
    print("Connected to Bridge:", BRIDGE_URL)
    try:
        beat = requests.get(f"{BRIDGE_URL}/gaming/beat", timeout=2.0).json()
    except Exception as e:
        print(f"Error: Bridge server not reachable at {BRIDGE_URL} ({e}). Start ./launch_full_stack.sh first.")
        sys.exit(1)

    while True:
        print("\n------------------------------------------------------------")
        print(f"[{beat.get('source', 'director').upper()}] {beat['scene_beat']}")
        choices = beat.get("choices", [])
        for c in choices:
            print(f"  [{c['id']}] {c['label']}")
        print("  [q] Quit")

        sel = input("\nSelect choice > ").strip().lower()
        if sel == "q":
            break

        chosen = next((c for c in choices if str(c["id"]) == sel), choices[0])
        resp = requests.post(
            f"{BRIDGE_URL}/gaming/choice",
            json={
                "choice_label": chosen["label"],
                "event_type": chosen["event_type"],
                "actor_role": "protagonist",
                "magnitude": chosen["magnitude"],
            },
            timeout=3.0
        ).json()
        print(f"-> Act {resp['act']} | Tension: {int(resp['tension']*100)}% | Stability: {int(resp['big_arc_stability']*100)}% | Λ: {resp['lambda']:.2f}")
        beat = resp

if __name__ == "__main__":
    main()
