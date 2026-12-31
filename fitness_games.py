"""Automatically made exercise games for GenerativeGaming.

One request gives one new game: a course that has never existed before, a mission, timed effort
segments and story beats. Biking makes a road, rowing makes a waterway, walking or jogging makes
a track or a trail. The player is BriansSportsCenter's Solmara game, but the reply is plain JSON,
so any client can play it.

The same seed always gives the same game. Set GG_LLM_URL (an Ollama /api/generate address) to have
a local language model write the title, goal and story. The course and the efforts never come from
the model, so a strange answer can't make an impossible course or an unsafe effort.
"""

import json
import math
import os
import random
import re
import threading
from collections import OrderedDict
from typing import Any, Callable, Dict, List, Literal, Optional

import requests
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

Sport = Literal["bike", "row", "walk", "jog"]
FOOT = ("walk", "jog")
MAX_GAMES = 200

# Where each sport can go. Looks are Solmara's scenery palettes.
PLACES: Dict[str, List[Dict[str, Any]]] = {
    "bike": [
        {"look": "solmara", "names": ["Ember Coast", "Palm Ridge", "Lantern Bay"], "relief": 70, "gravel": 0.3},
        {"look": "canyon", "names": ["Copper Mesa", "Redwall Rim", "Dry Fork"], "relief": 85, "gravel": 0.6},
        {"look": "coast", "names": ["Gull Head", "Slate Cove", "Harbour Down"], "relief": 60, "gravel": 0.2},
        {"look": "arctic", "names": ["Frostfell", "Midnight Pass", "Whitewater Saddle"], "relief": 75, "gravel": 0.3},
    ],
    "row": [
        {"look": "canyon", "names": ["Copper Creek", "Echo Narrows"], "current": 0.35},
        {"look": "mangrove", "names": ["Heron Estuary", "Tanglewater"], "current": 0.0},
        {"look": "reef", "names": ["Coral Lagoon", "Turtle Shallows"], "current": 0.0},
        {"look": "arctic", "names": ["Glass Fjord", "Berg Alley"], "current": 0.0},
        {"look": "antarctic", "names": ["Penguin Shelf", "Southern Lead"], "current": 0.0},
        {"look": "coast", "names": ["Stack Rocks", "Lighthouse Sound"], "current": 0.0},
    ],
    "walk": [
        {"look": "solmara", "names": ["Lantern Track", "Palm Garden"], "relief": 14},
        {"look": "coast", "names": ["Clifftop Path", "Meadow Mile"], "relief": 18},
        {"look": "canyon", "names": ["Mesa Trail", "Juniper Walk"], "relief": 20},
    ],
}
PLACES["jog"] = PLACES["walk"]

MISSIONS = [
    {"id": "lights", "thing": "lantern", "color": "#ffc93c", "title": "Lanterns of {place}",
     "goal": "Gather {n} lanterns before dusk reaches {place}.",
     "beats": ["The lamps along {place} have scattered. Bring them home.",
               "A warm glow ahead: you are on the right path.",
               "Half the lanterns are lit. {guide} waves you on.",
               "The far side of {place} is still dark. Steady effort now.",
               "The last lamps are close. Finish calmly and let them shine."]},
    {"id": "seeds", "thing": "seed", "color": "#8fe36b", "title": "The seed carrier of {place}",
     "goal": "Collect {n} seeds to replant {place}.",
     "beats": ["{guide} hands you an empty satchel. {place} needs its trees back.",
               "New shoots are already showing where you passed.",
               "The satchel is half full.",
               "Wind is rising over {place}. Keep your rhythm.",
               "One last stretch, then the planting begins."]},
    {"id": "signals", "thing": "signal", "color": "#7fd4ff", "title": "Signals from {place}",
     "goal": "Catch {n} signals to find out who is calling from {place}.",
     "beats": ["A faint call comes over {place}. Follow it.",
               "{guide}: the signal is stronger this way.",
               "You have half the message. It sounds friendly.",
               "Static. Hold your effort and it will clear.",
               "Message complete. Bring it in gently."]},
    {"id": "outrun", "thing": "beacon", "color": "#ff9a5a", "title": "Ahead of the storm at {place}", "chase": "The storm",
     "goal": "Light {n} beacons and stay ahead of the storm.",
     "beats": ["Clouds are building behind {place}. You have a head start.",
               "{guide}: every beacon shows someone the way out.",
               "The storm is matching your pace. Hold your target to pull away.",
               "Lightning, far behind. The valley ahead is clear.",
               "You are through the pass. Ease off, the storm is turning."]},
]
GUIDES = ["Koa", "Mira", "Tavi", "Suri", "Old Benno", "Ranger Ilse"]


class GameRequest(BaseModel):
    sport: Sport
    minutes: int = Field(20, ge=5, le=90)
    seed: Optional[int] = Field(None, ge=0, le=2**31 - 1)
    # How the last game of this sport went: 1.0 means the targets were met exactly.
    last_effort: Optional[float] = Field(None, ge=0, le=3)


class Telemetry(BaseModel):
    game_id: str = Field(max_length=40)
    seconds: float = Field(ge=0, le=6 * 3600)
    effort: float = Field(0, ge=0, le=5)      # share of the player's own one-hour power or top speed
    target: float = Field(0, ge=0, le=2)
    collected: int = Field(0, ge=0, le=100000)


def _level(last: Optional[float]) -> float:
    """Next game slightly easier or harder than the last, never by more than 8%."""
    return 1.0 if last is None else max(0.92, min(1.08, 1 + (last - 1) * 0.4))


def make_segments(sport: str, minutes: int, rng: random.Random, level: float = 1.0) -> List[Dict[str, Any]]:
    """Warm-up, a changing middle, cool-down. effort is a share of one-hour power, or of top speed on foot."""
    total = minutes * 60
    warm = max(90, int(total * 0.15))
    cool = max(90, int(total * 0.12))
    left = total - warm - cool
    if sport in FOOT:
        easy, steady, brisk, top = (0.55, 0.68, 0.8, 0.85) if sport == "walk" else (0.55, 0.72, 0.85, 0.92)
    else:
        easy, steady, brisk, top = 0.55, 0.75, 0.9, 1.1
    out = [{"seconds": warm, "effort": round(easy * 0.9, 2), "label": "Warm up"}]
    hard = False
    while left > 0:
        if hard:
            s, e, name = rng.choice([60, 90, 120]), rng.uniform(easy, steady * 0.92), "Recover"
        else:
            s = rng.choice([60, 90, 120, 180, 240])
            e = rng.uniform(steady, top if s <= 90 else brisk)
            name = "Push" if e > brisk else "Steady"
        if left - s < 45:
            s = left
            e = min(e, brisk)
            name = "Steady" if name == "Push" else name
        out.append({"seconds": s, "effort": round(min(e * level, top), 2), "label": name})
        left -= s
        hard = not hard
    out.append({"seconds": cool, "effort": round(easy * 0.8, 2), "label": "Cool down"})
    return out


def _loop(rng: random.Random, n: int, radius: float, wave: float, jitter: float) -> List[List[float]]:
    """A closed loop that never crosses itself, because its radius changes gently around one centre."""
    k, phase = rng.choice([2, 3, 4]), rng.uniform(0, math.tau)
    pts = []
    for i in range(n):
        a = i / n * math.tau
        r = radius * (1 + wave * math.sin(k * a + phase) + rng.uniform(-jitter, jitter))
        pts.append([round(math.cos(a) * r, 1), round(math.sin(a) * r, 1)])
    return pts


def _oval() -> List[List[float]]:
    """A 400 m running track: two straights and two half circles."""
    r, half, pts = 36.5, 42.2, []
    for z in (-half, -half / 2, 0, half / 2):
        pts.append([r, z])
    for i in range(8):
        a = i / 8 * math.pi
        pts.append([math.cos(a) * r, half + math.sin(a) * r])
    for z in (half, half / 2, 0, -half / 2):
        pts.append([-r, z])
    for i in range(8):
        a = math.pi + i / 8 * math.pi
        pts.append([math.cos(a) * r, -half + math.sin(a) * r])
    return [[round(x, 1), round(z, 1)] for x, z in pts]


def make_course(sport: str, minutes: int, rng: random.Random) -> Dict[str, Any]:
    place = rng.choice(PLACES[sport])
    name = rng.choice(place["names"])
    course: Dict[str, Any] = {"name": name, "look": place["look"]}
    if sport == "row":
        course.update(on="water", note="A new waterway, made for this session", current=place["current"],
                      pts=_loop(rng, rng.randint(12, 17), rng.uniform(560, 680), 0.12, 0.05))
        return course
    terrain = {"seed": rng.randint(1, 9999), "relief": place["relief"] * rng.uniform(0.7, 1.1)}
    if sport in FOOT:
        track = rng.random() < 0.3
        if track:
            terrain["relief"] = 5
        course.update(on="road", foot=True, track=track, gravel=not track, terrain=terrain,
                      note="A 400 m track" if track else "A new trail, made for this session",
                      pts=_oval() if track else _loop(rng, rng.randint(9, 12), rng.uniform(190, 330), 0.14, 0.06))
    else:
        radius = max(420, min(820, minutes * 22 + rng.uniform(150, 260)))
        course.update(on="road", gravel=rng.random() < place["gravel"], terrain=terrain,
                      note="A new road, made for this session",
                      pts=_loop(rng, rng.randint(11, 15), radius, 0.13, 0.06))
    return course


def _clean(text: Any, limit: int) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[<>&\x00-\x1f]", " ", str(text))).strip()[:limit]


def _ask_model(game: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Title, goal and story from a local model. Anything malformed is ignored."""
    url = os.getenv("GG_LLM_URL")
    if not url:
        return None
    prompt = (
        "You write short, kind stories for an exercise game. Never urge anyone to go beyond their limits.\n"
        f"Sport: {game['sport']}. Place: {game['course']['name']} ({game['course']['look']}). "
        f"The player gathers {game['pickups']['goal']} {game['pickups']['thing']}s"
        f"{' while a storm follows' if game['chase'] else ''}.\n"
        "Return STRICT JSON: {\"title\": up to 6 words, \"goal\": one sentence, \"beats\": 5 strings of one sentence each}."
    )
    try:
        r = requests.post(url, json={"model": os.getenv("GG_LLM_MODEL", "llama3.2"), "prompt": prompt,
                                     "stream": False, "format": "json"}, timeout=8)
        r.raise_for_status()
        d = json.loads(r.json()["response"])
        title, goal, beats = _clean(d["title"], 60), _clean(d["goal"], 160), d["beats"]
        if not isinstance(beats, list) or len(beats) != 5:
            return None
        beats = [_clean(b, 180) for b in beats]
        return {"title": title, "goal": goal, "beats": beats} if title and goal and all(beats) else None
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return None


def make_game(req: GameRequest, use_model: bool = True) -> Dict[str, Any]:
    seed = req.seed if req.seed is not None else random.SystemRandom().randrange(2**31)
    rng = random.Random(f"{req.sport}:{req.minutes}:{seed}")
    course = make_course(req.sport, req.minutes, rng)
    segments = make_segments(req.sport, req.minutes, rng, _level(req.last_effort))
    # Nobody is chased on a treadmill: rushing on a moving belt is how people fall.
    mission = rng.choice([m for m in MISSIONS if not (req.sport in FOOT and m.get("chase"))])
    spacing = {"bike": 90, "row": 45, "walk": 18, "jog": 30}[req.sport]
    speed = {"bike": 7.0, "row": 3.4, "walk": 1.3, "jog": 2.2}[req.sport]
    goal = max(5, round(req.minutes * 60 * speed / spacing * 0.8 / 5) * 5)
    words = {"place": course["name"], "n": goal, "guide": rng.choice(GUIDES)}
    game = {
        "version": 1,
        "id": f"{req.sport}-{req.minutes}-{seed}",
        "seed": seed,
        "sport": req.sport,
        "minutes": req.minutes,
        "title": mission["title"].format(**words),
        "goal": mission["goal"].format(**words),
        "course": course,
        "segments": segments,
        "pickups": {"thing": mission["thing"], "color": mission["color"], "goal": goal, "spacing": spacing,
                    "seed": rng.randint(1, 99999)},
        "chase": {"name": mission["chase"], "lead": 30} if mission.get("chase") else None,
        "beats": [{"at": at, "text": t.format(**words)} for at, t in zip((0, 0.2, 0.45, 0.7, 0.88), mission["beats"])],
        "written_by": "GenerativeGaming",
    }
    told = _ask_model(game) if use_model else None
    if told:
        game["title"], game["goal"] = told["title"], told["goal"]
        for beat, text in zip(game["beats"], told["beats"]):
            beat["text"] = text
        game["written_by"] = "local language model"
    return game


def build_router(state: Any, broadcast: Callable, push_to_gcc: Callable[[str], None]) -> APIRouter:
    """The /fitness routes. Progress also drives the shared act, tension and stability, so the TV page follows along."""
    router = APIRouter(prefix="/fitness")
    games: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
    lock = threading.Lock()

    @router.post("/game")
    def new_game(req: GameRequest):
        game = make_game(req)
        with lock:
            games[game["id"]] = game
            while len(games) > MAX_GAMES:
                games.popitem(last=False)
        with state.lock:
            state.act, state.tension, state.big_arc_stability = 1, 0.25, 0.85
            state.event_count = 0
            state.protagonist_hp = state.antagonist_hp = 100.0
        return game

    @router.get("/game/{game_id}")
    def get_game(game_id: str):
        with lock:
            game = games.get(game_id)
        if not game:
            raise HTTPException(404, "No such game. Ask for a new one.")
        return game

    @router.post("/telemetry")
    async def telemetry(t: Telemetry):
        with lock:
            game = games.get(t.game_id)
        if not game:
            raise HTTPException(404, "No such game. Ask for a new one.")
        done = min(1.0, t.seconds / (game["minutes"] * 60))
        ratio = t.effort / t.target if t.target else 1.0
        act = 1 if done < 0.25 else 2 if done < 0.7 else 3
        with state.lock:
            before, state.act = state.act, act
            state.tension += (max(0.05, min(1.0, 0.2 + 0.6 * t.effort)) - state.tension) * 0.3
            state.big_arc_stability += (max(0.0, 1 - abs(1 - ratio)) - state.big_arc_stability) * 0.2
        if act != before:
            threading.Thread(target=push_to_gcc, args=(f"FITNESS_ACT_{act}",), daemon=True).start()
        await broadcast()
        return {**state.snapshot(), "progress": round(done, 3)}

    return router


if __name__ == "__main__":     # python fitness_games.py bike 20 [seed]
    import sys
    a = sys.argv[1:]
    print(json.dumps(make_game(GameRequest(sport=a[0] if a else "bike", minutes=int(a[1]) if len(a) > 1 else 20,
                                           seed=int(a[2]) if len(a) > 2 else None)), indent=1))
