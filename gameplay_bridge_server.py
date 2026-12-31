from llm_narrative_director import generate_narrative_beat
import time
import json
import threading
import requests
from pathlib import Path
import os
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fitness_games import build_router
from pydantic import BaseModel
from typing import Dict, Any, Optional, Set

app = FastAPI(title="GenerativeGaming Narrative & Streaming Bridge")

GCC_BASE_URL = "http://127.0.0.1:8080"
WEB_DIR = Path(__file__).parent / "web"

# Lets a game page served from another port of this computer ask for exercise games.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

class GameplayState:
    def __init__(self):
        self.lock = threading.Lock()
        self.act: int = 1
        self.tension: float = 0.25
        self.big_arc_stability: float = 0.85
        self.lambda_chaos: float = 0.35
        self.protagonist_hp: float = 100.0
        self.antagonist_hp: float = 100.0
        self.event_count: int = 0
        self.input_seq: int = 0
        self.last_regen_time: float = 0.0

    def snapshot(self) -> Dict[str, Any]:
        with self.lock:
            return {
                "act": self.act,
                "tension": round(self.tension, 3),
                "big_arc_stability": round(self.big_arc_stability, 3),
                "lambda": round(self.lambda_chaos, 3),
                "protagonist_hp": round(self.protagonist_hp, 1),
                "antagonist_hp": round(self.antagonist_hp, 1),
            }

state = GameplayState()
connected_clients: Set[WebSocket] = set()

class GameplayEvent(BaseModel):
    event_type: str
    actor_role: str
    target_role: Optional[str] = None
    magnitude: float = 0.1
    world_axiom_id: Optional[str] = None
    metadata: Dict[str, Any] = {}

def push_to_gcc(reason: str):
    snap = state.snapshot()
    payload = {
        **snap,
        "trigger_reason": reason,
        "protagonist_survives": snap["protagonist_hp"] > 0.0
    }
    with state.lock:
        state.last_regen_time = time.time()
    try:
        requests.post(f"{GCC_BASE_URL}/narrative/regenerate", json=payload, timeout=1.5)
    except requests.RequestException:
        pass

def forward_gcc_controller_input(move_x: float, move_z: float, action: str, target_role: str):
    with state.lock:
        state.input_seq += 1
        seq = state.input_seq
    payload = {
        "seq": seq,
        "move_x": move_x,
        "move_z": move_z,
        "action": action,
        "target_role": target_role
    }
    try:
        requests.post(f"{GCC_BASE_URL}/gcc/input", json=payload, timeout=0.5)
    except requests.RequestException:
        pass

async def broadcast_state():
    if not connected_clients:
        return
    msg = json.dumps(state.snapshot())
    stale = []
    for ws in list(connected_clients):
        try:
            await ws.send_text(msg)
        except Exception:
            stale.append(ws)
    for ws in stale:
        connected_clients.discard(ws)

def process_event_sync(event: GameplayEvent) -> Dict[str, Any]:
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

    if trigger_gcc:
        threading.Thread(target=push_to_gcc, args=(reason,), daemon=True).start()

    return {**state.snapshot(), "gcc_triggered": trigger_gcc}

@app.post("/gaming/event")
async def ingest_gameplay_event(event: GameplayEvent):
    res = process_event_sync(event)
    await broadcast_state()
    return res

@app.get("/gaming/state")
def get_gaming_state():
    return state.snapshot()

@app.get("/controller", response_class=HTMLResponse)
def serve_virtual_controller():
    return (WEB_DIR / "controller.html").read_text(encoding="utf-8")

@app.get("/tv", response_class=HTMLResponse)
def serve_tv_receiver():
    return (WEB_DIR / "tv_receiver.html").read_text(encoding="utf-8")

@app.websocket("/ws/controller")
async def websocket_controller(ws: WebSocket):
    await ws.accept()
    connected_clients.add(ws)
    await ws.send_text(json.dumps(state.snapshot()))
    try:
        while True:
            raw = await ws.receive_text()
            data = json.loads(raw)
            move_x = float(data.get("move_x", 0.0))
            move_z = float(data.get("move_z", 0.0))
            action = str(data.get("action", "MOVE"))
            target_role = str(data.get("target_role", "protagonist"))
            magnitude = float(data.get("magnitude", 0.2))

            threading.Thread(
                target=forward_gcc_controller_input,
                args=(move_x, move_z, action, target_role),
                daemon=True
            ).start()

            opp_role = "antagonist" if target_role == "protagonist" else "protagonist"
            if action == "STRIKE":
                process_event_sync(GameplayEvent(
                    event_type="COMBAT_HIT",
                    actor_role=target_role,
                    target_role=opp_role,
                    magnitude=magnitude,
                    world_axiom_id="VIRTUAL_PAD_STRIKE"
                ))
            elif action == "AXIOM_BREAK":
                process_event_sync(GameplayEvent(
                    event_type="AXIOM_VIOLATION",
                    actor_role=target_role,
                    target_role="world",
                    magnitude=magnitude,
                    world_axiom_id="VIRTUAL_PAD_AXIOM_OVERRIDE"
                ))
            elif action == "DISCOVER":
                process_event_sync(GameplayEvent(
                    event_type="DISCOVERY",
                    actor_role=target_role,
                    target_role="world",
                    magnitude=magnitude
                ))

            await broadcast_state()
    except WebSocketDisconnect:
        connected_clients.discard(ws)


class NarrativeChoiceRequest(BaseModel):
    choice_label: str
    event_type: str = "DISCOVERY"
    actor_role: str = "protagonist"
    magnitude: float = 0.25

@app.post("/gaming/choice")
async def submit_narrative_choice(req: NarrativeChoiceRequest):
    opp_role = "antagonist" if req.actor_role == "protagonist" else "protagonist"
    res = process_event_sync(GameplayEvent(
        event_type=req.event_type,
        actor_role=req.actor_role,
        target_role=opp_role if req.event_type == "COMBAT_HIT" else "world",
        magnitude=req.magnitude,
        world_axiom_id=f"CHOICE:{req.choice_label[:24]}"
    ))
    beat_data = generate_narrative_beat(res, req.event_type, req.choice_label)
    await broadcast_state()
    return {**res, **beat_data}

@app.get("/gaming/beat")
def get_current_narrative_beat():
    return generate_narrative_beat(state.snapshot(), "STATUS_CHECK")

app.include_router(build_router(state, broadcast_state, push_to_gcc))

# Plays the exercise games at /play when BriansSportsCenter is cloned beside this folder.
SPORTS_GAME_DIR = Path(os.getenv("GG_SPORTS_GAME", Path(__file__).resolve().parent.parent / "BriansSportsCenter" / "game"))
if (SPORTS_GAME_DIR / "index.html").is_file():
    app.mount("/play", StaticFiles(directory=SPORTS_GAME_DIR, html=True), name="play")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8081)
