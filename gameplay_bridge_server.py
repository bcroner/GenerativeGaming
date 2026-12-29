import time
import threading
import requests
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Dict, Any, Optional

app = FastAPI(title="GenerativeGaming Narrative Bridge")

GCC_BASE_URL = "http://127.0.0.1:8080"

class GameplayState:
    def __init__(self):
        self.lock = threading.Lock()
        self.act: int = 1
        self.tension: float = 0.25           # [0.0, 1.0]
        self.big_arc_stability: float = 0.85 # [0.0, 1.0]
        self.lambda_chaos: float = 0.35      # Lambda (Λ) parameter for GCC
        self.protagonist_hp: float = 100.0
        self.antagonist_hp: float = 100.0
        self.event_count: int = 0
        self.last_regen_time: float = 0.0

state = GameplayState()

class GameplayEvent(BaseModel):
    event_type: str                  # e.g., "COMBAT_HIT", "DISCOVERY", "AXIOM_VIOLATION", "VICTORY"
    actor_role: str                  # "protagonist" | "antagonist" | "world"
    target_role: Optional[str] = None
    magnitude: float = 0.1           # Normalized impact [0.0 - 1.0]
    world_axiom_id: Optional[str] = None
    metadata: Dict[str, Any] = {}

def push_to_gcc(reason: str):
    """Forwards updated narrative parameters to GenerativeCinema (port 8080)."""
    with state.lock:
        payload = {
            "act": state.act,
            "tension": round(state.tension, 3),
            "big_arc_stability": round(state.big_arc_stability, 3),
            "lambda": round(state.lambda_chaos, 3),
            "trigger_reason": reason,
            "protagonist_survives": state.protagonist_hp > 0.0
        }
        state.last_regen_time = time.time()

    try:
        requests.post(f"{GCC_BASE_URL}/narrative/regenerate", json=payload, timeout=1.5)
    except requests.RequestException as e:
        print(f"[GenerativeGamingBridge] GCC sync warning: {e}")

@app.post("/gaming/event")
def ingest_gameplay_event(event: GameplayEvent):
    trigger_gcc = False
    reason = event.event_type

    with state.lock:
        state.event_count += 1

        if event.event_type == "COMBAT_HIT":
            state.tension = min(1.0, state.tension + event.magnitude * 0.15)
            if event.target_role == "protagonist":
                state.protagonist_hp = max(0.0, state.protagonist_hp - event.magnitude * 100.0)
                state.big_arc_stability = max(0.0, state.big_arc_stability - event.magnitude * 0.1)
            elif event.target_role == "antagonist":
                state.antagonist_hp = max(0.0, state.antagonist_hp - event.magnitude * 100.0)

        elif event.event_type == "AXIOM_VIOLATION":
            state.big_arc_stability = max(0.0, state.big_arc_stability - event.magnitude * 0.25)
            state.lambda_chaos = min(1.0, state.lambda_chaos + event.magnitude * 0.30)
            trigger_gcc = True

        elif event.event_type == "DISCOVERY":
            state.tension = max(0.05, state.tension - 0.05)
            state.big_arc_stability = min(1.0, state.big_arc_stability + 0.05)

        prev_act = state.act
        if state.tension >= 0.75 or state.protagonist_hp < 30.0 or state.antagonist_hp < 30.0:
            state.act = 3
        elif state.tension >= 0.45 or state.event_count >= 10:
            state.act = 2

        if state.act != prev_act:
            trigger_gcc = True
            reason = f"ACT_TRANSITION_{prev_act}_TO_{state.act}"

        if not trigger_gcc and (time.time() - state.last_regen_time > 3.0) and event.magnitude >= 0.35:
            trigger_gcc = True

        snapshot = {
            "act": state.act,
            "tension": round(state.tension, 3),
            "big_arc_stability": round(state.big_arc_stability, 3),
            "lambda": round(state.lambda_chaos, 3),
            "gcc_triggered": trigger_gcc
        }

    if trigger_gcc:
        threading.Thread(target=push_to_gcc, args=(reason,), daemon=True).start()

    return snapshot

@app.get("/gaming/state")
def get_gaming_state():
    with state.lock:
        return {
            "act": state.act,
            "tension": state.tension,
            "big_arc_stability": state.big_arc_stability,
            "lambda": state.lambda_chaos,
            "protagonist_hp": state.protagonist_hp,
            "antagonist_hp": state.antagonist_hp
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8081)
