import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pytest
from fastapi.testclient import TestClient
from gameplay_bridge_server import app, state

@pytest.fixture(autouse=True)
def reset_gameplay_state():
    with state.lock:
        state.act = 1
        state.tension = 0.25
        state.big_arc_stability = 0.85
        state.lambda_chaos = 0.35
        state.protagonist_hp = 100.0
        state.antagonist_hp = 100.0
        state.event_count = 0
        state.input_seq = 0
        state.last_regen_time = 0.0

client = TestClient(app)

def test_initial_state_and_web_routes():
    res = client.get("/gaming/state")
    assert res.status_code == 200
    data = res.json()
    assert data["act"] == 1
    assert data["tension"] == 0.25
    assert data["big_arc_stability"] == 0.85

    ctrl = client.get("/controller")
    assert ctrl.status_code == 200
    assert "GenerativeGaming Virtual Controller" in ctrl.text

    tv = client.get("/tv")
    assert tv.status_code == 200
    assert "GenerativeGaming Live TV Stream" in tv.text

def test_combat_and_act_progression():
    # Strike 1: raises tension from 0.25 -> 0.25 + (0.9 * 0.15) = 0.385
    r1 = client.post("/gaming/event", json={
        "event_type": "COMBAT_HIT",
        "actor_role": "protagonist",
        "target_role": "antagonist",
        "magnitude": 0.90,
        "world_axiom_id": "COMBO_FINISHER"
    })
    assert r1.status_code == 200
    assert r1.json()["antagonist_hp"] == 10.0
    # Antagonist HP < 30.0 triggers Act 3 climax threshold
    assert r1.json()["act"] == 3
    assert r1.json()["gcc_triggered"] is True

def test_axiom_violation_spikes_lambda():
    r = client.post("/gaming/event", json={
        "event_type": "AXIOM_VIOLATION",
        "actor_role": "antagonist",
        "target_role": "world",
        "magnitude": 0.80,
        "world_axiom_id": "EARLY_DECAPITATION"
    })
    assert r.status_code == 200
    data = r.json()
    assert data["lambda"] > 0.35
    assert data["big_arc_stability"] < 0.85
    assert data["gcc_triggered"] is True

def test_websocket_virtual_controller():
    with client.websocket_connect("/ws/controller") as ws:
        # Initial state broadcast upon connection
        init_msg = ws.receive_json()
        assert init_msg["act"] == 1

        # Analog thumbstick movement
        ws.send_json({
            "move_x": 0.75,
            "move_z": -0.5,
            "action": "MOVE",
            "target_role": "protagonist",
            "magnitude": 0.1
        })
        move_ack = ws.receive_json()
        assert move_ack["act"] == 1

        # 3-Hit Finisher strike over WebSocket
        ws.send_json({
            "move_x": 0.0,
            "move_z": 0.0,
            "action": "STRIKE",
            "target_role": "protagonist",
            "magnitude": 0.90
        })
        strike_ack = ws.receive_json()
        assert strike_ack["antagonist_hp"] == 10.0
        assert strike_ack["act"] == 3


def test_narrative_choice_and_beat():
    r = client.post("/gaming/choice", json={
        "choice_label": "Override World Axiom",
        "event_type": "AXIOM_VIOLATION",
        "actor_role": "protagonist",
        "magnitude": 0.55
    })
    assert r.status_code == 200
    data = r.json()
    assert "scene_beat" in data
    assert len(data["choices"]) == 3
