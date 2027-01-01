import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pytest
from fastapi.testclient import TestClient

import fitness_games
from fitness_games import GameRequest, make_game
from gameplay_bridge_server import app

client = TestClient(app)
SPORTS = ["bike", "row", "walk", "jog"]


@pytest.mark.parametrize("sport", SPORTS)
@pytest.mark.parametrize("minutes", [5, 20, 47, 90])
def test_games_are_complete_and_gentle(sport, minutes):
    for seed in range(60):
        g = make_game(GameRequest(sport=sport, minutes=minutes, seed=seed, last_effort=3), use_model=False)
        seg = g["segments"]
        assert sum(s["seconds"] for s in seg) == minutes * 60
        assert all(s["seconds"] >= 45 for s in seg)
        assert seg[0]["label"] == "Warm up" and seg[-1]["label"] == "Cool down"
        assert max(s["effort"] for s in seg) <= (1.1 if sport in ("bike", "row") else 0.92)
        assert seg[-1]["effort"] <= 0.5 and seg[0]["effort"] <= 0.5
        assert g["course"]["on"] == ("water" if sport == "row" else "road")
        assert bool(g["course"].get("foot")) == (sport in ("walk", "jog"))
        assert not (g["chase"] and sport in ("walk", "jog"))
        assert len(g["course"]["pts"]) >= 9
        assert max(math.hypot(*p) for p in g["course"]["pts"]) < 1000


def test_same_seed_same_game_and_new_seed_new_game():
    a, b, c = (make_game(GameRequest(sport="bike", seed=s), use_model=False) for s in (7, 7, 8))
    assert a == b and a["course"]["pts"] != c["course"]["pts"]


def test_routes_and_telemetry():
    g = client.post("/fitness/game", json={"sport": "row", "minutes": 10}).json()
    assert client.get(f"/fitness/game/{g['id']}").json() == g
    r = client.post("/fitness/telemetry", json={"game_id": g["id"], "seconds": 300, "effort": 0.8, "target": 0.8})
    assert r.status_code == 200 and r.json()["act"] == 2 and r.json()["progress"] == 0.5
    assert client.post("/fitness/telemetry", json={"game_id": "nope", "seconds": 1}).status_code == 404
    assert client.post("/fitness/game", json={"sport": "chess"}).status_code == 422
    assert client.post("/fitness/game", json={"sport": "bike", "minutes": 900}).status_code == 422


def test_only_pages_on_this_computer_may_ask():
    ok = client.post("/fitness/game", json={"sport": "bike"}, headers={"Origin": "http://localhost:8000"})
    no = client.post("/fitness/game", json={"sport": "bike"}, headers={"Origin": "https://example.com"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:8000"
    assert "access-control-allow-origin" not in no.headers


def test_model_only_writes_words(monkeypatch):
    class Reply:
        def __init__(self, text): self.text = text
        def raise_for_status(self): pass
        def json(self): return {"response": self.text}
    monkeypatch.setenv("GG_LLM_URL", "http://model")
    req = GameRequest(sport="bike", seed=3)
    plain = make_game(req, use_model=False)
    good = '{"title":"<b>Hi</b> hills","goal":"Go.","beats":["a","b","c","d","e"],"segments":[{"effort":9}]}'
    monkeypatch.setattr(fitness_games.requests, "post", lambda *a, **k: Reply(good))
    g = make_game(req)
    assert g["title"] == "b Hi /b hills" and g["beats"][4]["text"] == "e"
    assert g["segments"] == plain["segments"] and g["course"] == plain["course"]
    for bad in ("not json", '{"title":"x"}', '{"title":"x","goal":"y","beats":"zzzzz"}', '[]'):
        monkeypatch.setattr(fitness_games.requests, "post", lambda *a, **k: Reply(bad))
        assert make_game(req) == plain
