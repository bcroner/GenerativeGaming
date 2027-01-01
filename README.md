# GenerativeGaming

**GenerativeGaming** is an open-source, real-time **AI-driven gameplay & interactive narrative bridge** designed to connect live 3D gameplay loops (**`BriansGameEngine`**), dynamic cinematic generation (**`GenerativeCinema` / GCC**), mobile WebSocket virtual controllers, and low-latency living-room TV streaming receivers (**Fire TV / vSeeBox / BriansSoftwareTVOS**).

---

## System Architecture

```mermaid
flowchart TB
    subgraph Client["📱 Mobile & Living-Room Clients (LAN)"]
        Phone["Phone Touch Gamepad<br/>GET /controller + WS /ws/controller"]
        TV["Smart TV / Fire TV / vSeeBox<br/>GET /tv (Low-Latency HLS + Live HUD)"]
    end

    subgraph GG["🎮 GenerativeGaming Bridge (FastAPI — Port 8081)"]
        WSHub["WebSocket Controller & Telemetry Hub<br/>(/ws/controller)"]
        EventAPI["Gameplay Event Ingestion<br/>(POST /gaming/event & GET /gaming/state)"]
        ArcEval["Three-Act Tension & Big Arc Stability Evaluator<br/>(Act I–III, Tension, Stability, Lambda Λ)"]
    end

    subgraph BGE["🖥️ BriansGameEngine (C++20 / EnTT ECS)"]
        BridgeCpp["GenerativeGamingBridge.hpp<br/>(Lock-Free Async Event Queue)"]
        NpcECS["CinemaNpcEcsSystem.hpp<br/>(Combat Hits, SuppressiveFire, Axiom Checks)"]
        ImGuiPanel["GenerativeGamingPanel.hpp<br/>(Live Telemetry & LAN URLs)"]
    end

    subgraph GCC["🎬 GenerativeCinema / GCC (Port 8080)"]
        CinemaAPI["cinema_server.py<br/>(POST /narrative/regenerate & POST /gcc/input)"]
        Permuter["Big Arch Permuter & World Axioms<br/>(288 Permutations + OCEAN NPC Drivers)"]
        HLS["RollingHlsBroadcaster<br/>(/hls/stream.m3u8)"]
    end

    Phone -- "D-Pad, STRIKE, AXIOM, SCAN" --> WSHub
    WSHub -- "Live Act / Tension / Λ Broadcast" --> Phone
    WSHub -- "Live HUD Telemetry" --> TV
    WSHub --> EventAPI
    WSHub -- "POST /gcc/input" --> CinemaAPI

    NpcECS -- "EmitEvent()" --> BridgeCpp
    BridgeCpp -- "POST /gaming/event" --> EventAPI
    EventAPI --> ArcEval
    EventAPI -- "GET /gaming/state" --> ImGuiPanel

    ArcEval -- "POST /narrative/regenerate" --> CinemaAPI
    CinemaAPI --> Permuter
    Permuter --> HLS
    HLS -- "Live Video Stream" --> TV
```

---

## Key Features

- **Real-Time Narrative State Engine (`gameplay_bridge_server.py`):** Evaluates live combat hits, world discoveries, and **World Axiom** violations to compute **Three-Act Progression (`Act 1 -> 2 -> 3`)**, **Tension**, **Big Arc Stability**, and **Lambda (Λ) Chaos**.
- **Zero-Frame-Drop C++20 Engine Bridge (`BriansGameEngine`):** Asynchronous worker-thread HTTP emitter (`GenerativeGamingBridge.hpp`) hooked directly into `CinemaNpcEcsSystem.hpp` (`ExecuteLethalStrike`, throttled `SuppressiveFire`, `EARLY_DECAPITATION`, and `/gcc/input` remote strikes) alongside a dockable Dear ImGui telemetry panel (`GenerativeGamingPanel.hpp`).
- **Zero-Install Mobile Virtual Gamepad (`/controller`):** Responsive multi-touch D-Pad and action buttons (`STRIKE`, `AXIOM`, `SCAN`, `ROLE`) communicating over bidirectional WebSockets (`/ws/controller`) with haptic feedback and live HUD updates.
- **Low-Latency Living-Room TV Receiver (`/tv`):** Browser-based `hls.js` live stream player tuned for low-latency playback (`:8080/hls/stream.m3u8`) overlaid with real-time WebSocket narrative telemetry.
- **One-Command Full-Stack Orchestration (`launch_full_stack.sh`):** Boots `GenerativeCinema` (`:8080`), `GenerativeGaming` (`:8081`), and `BriansGameEditor` together with automatic port cleanup.

---

## Project Structure

```text
GenerativeGaming/
├── gameplay_bridge_server.py      # FastAPI + WebSockets bridge server (Port 8081)
├── gameplay_narrative_bridge.py   # Core narrative mapping & CLI prototype hooks
├── launch_full_stack.sh           # Full-stack launcher (GCC :8080 + GG :8081 + BGE)
├── web/
│   ├── controller.html            # Touch-optimized WebSocket virtual gamepad
│   └── tv_receiver.html           # Low-latency HLS video + live narrative HUD
└── README.md
```

---

## Quick Start (macOS / Linux)

### 1. Setup Virtual Environment & Dependencies
```bash
git clone https://github.com
cd GenerativeGaming
python3 -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn requests pydantic websockets
```

### 2. Launch the Full Stack (`GCC` + `GenerativeGaming` + `BriansGameEngine`)
Ensure [`bcroner/GenerativeCinema`](https://github.com) and [`bcroner/BriansGameEngine`](https://github.com) are cloned alongside `GenerativeGaming`, then run:
```bash
./launch_full_stack.sh
```

### 3. Connect Mobile Controller & TV Receiver on Wi-Fi
Once running, open the LAN URLs displayed in `BriansGameEditor`'s **GenerativeGaming Telemetry** panel (or check your Mac's local IP via `ipconfig getifaddr en0`):
- **Phone Virtual Gamepad:** `http://<YOUR_LAN_IP>:8081/controller`
- **Living-Room TV Stream:** `http://<YOUR_LAN_IP>:8081/tv`

---

## HTTP & WebSocket API Reference (`Port 8081`)

| Endpoint | Method / Protocol | Description |
| :--- | :--- | :--- |
| `/gaming/event` | `POST` (JSON) | Ingests gameplay events (`COMBAT_HIT`, `AXIOM_VIOLATION`, `DISCOVERY`) and triggers GCC regeneration on narrative thresholds. |
| `/gaming/state` | `GET` (JSON) | Returns current `act`, `tension`, `big_arc_stability`, `lambda`, `protagonist_hp`, and `antagonist_hp`. |
| `/controller` | `GET` (HTML) | Serves the mobile touch virtual gamepad web interface. |
| `/tv` | `GET` (HTML) | Serves the low-latency HLS TV receiver with real-time HUD overlay. |
| `/ws/controller` | `WebSocket` | Bidirectional stream for low-latency controller input forwarding (`/gcc/input`) and live telemetry broadcast. |

---

## Exercise Games (`fitness_games.py`)

One request makes a new game: a course that has not existed before, a mission, timed effort segments and story beats. Biking makes a road, rowing makes a waterway, and walking or jogging makes a track or trail.

[`bcroner/BriansSportsCenter`](https://github.com/bcroner/BriansSportsCenter)'s `game/` folder plays them with a Bluetooth trainer, rower or treadmill. Clone it beside this repo, or set `GG_SPORTS_GAME` to its `game` folder. Then start the server and open `http://localhost:8081/play/` in Chrome or Edge **on the same computer** (Bluetooth does not work from another device over plain HTTP).

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/fitness/game` | `POST` | `{"sport": "bike" \| "row" \| "walk" \| "jog", "minutes": 5-90}`, with optional `seed` (the same seed gives the same game) and `last_effort` (makes the next one up to 8% easier or harder) |
| `/fitness/game/{id}` | `GET` | A game made earlier in this run |
| `/fitness/telemetry` | `POST` | Progress during play. Moves the shared act, tension and stability, so `/tv` follows the workout and act changes reach GenerativeCinema |

- **Story by a language model (optional):** set `GG_LLM_URL` to an Ollama address such as `http://127.0.0.1:11434/api/generate`. The model only writes words. Courses and efforts never come from it.
- **Effort limits:** every game warms up and cools down, efforts stay at or below 110% of one-hour power (92% of the player's own top speed on foot), and nobody is chased on a treadmill.
- **Print a game:** `python fitness_games.py bike 20`

---

## Ecosystem Repositories

- **3D Engine & Editor IDE:** [`bcroner/BriansGameEngine`](https://github.com)
- **Generative Cinematic Continuity (GCC):** [`bcroner/GenerativeCinema`](https://github.com)

## License

Licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)** unless otherwise noted.
