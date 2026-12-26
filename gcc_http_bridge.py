"""
GenerativeGaming — Local HTTP JSON Bridge (localhost:8001 -> localhost:8080)
Streams live controller-driven render_parameters to Unity 6 (GccNetworkBridge.cs)
and forwards story telemetry (act, tension, stability) to GenerativeCinema (:8080/story).
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import threading
import urllib.request
from typing import Optional
from gameplay_narrative_bridge import CharacterArcState, GameplayNarrativeBridge

class NarrativeBridgeServer:
    def __init__(
        self,
        bridge: GameplayNarrativeBridge,
        host: str = "127.0.0.1",
        port: int = 8001,
        cinema_story_url: str = "http://127.0.0",
    ) -> None:
        self.bridge = bridge
        self.host = host
        self.port = port
        self.cinema_story_url = cinema_story_url
        self._lock = threading.Lock()
        self._latest_state = self.bridge.process_controller_input("B")
        self._httpd: Optional[HTTPServer] = None

    def get_state(self) -> dict:
        with self._lock:
            return dict(self._latest_state)

    def _forward_to_cinema(self, state: dict) -> None:
        if not self.cinema_story_url:
            return
        payload = json.dumps({
            "button": state["button"],
            "act": state["act"],
            "tension": state["tension"],
            "stability": state["stability"],
        }).encode("utf-8")
        req = urllib.request.Request(
            self.cinema_story_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=0.5):
                pass
        except Exception:
            # GenerativeCinema server is optional; ignore if offline
            pass

    def push_button(self, button: str) -> dict:
        with self._lock:
            self._latest_state = self.bridge.process_controller_input(button)
            snapshot = dict(self._latest_state)
        threading.Thread(target=self._forward_to_cinema, args=(snapshot,), daemon=True).start()
        return snapshot

    def start(self, background: bool = False) -> None:
        parent = self

        class Handler(BaseHTTPRequestHandler):
            def _send_json(self, code: int, payload: dict) -> None:
                body = json.dumps(payload).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self) -> None:
                if self.path in ("/", "/blueprint", "/state"):
                    self._send_json(200, parent.get_state())
                else:
                    self._send_json(404, {"error": "Not found"})

            def do_POST(self) -> None:
                if self.path == "/input":
                    length = int(self.headers.get("Content-Length", "0"))
                    raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
                    try:
                        data = json.loads(raw)
                        btn = str(data.get("button", "A"))
                        updated = parent.push_button(btn)
                        self._send_json(200, updated)
                    except Exception as exc:
                        self._send_json(400, {"error": str(exc)})
                else:
                    self._send_json(404, {"error": "Not found"})

            def log_message(self, format: str, *args) -> None:
                return

        self._httpd = HTTPServer((self.host, self.port), Handler)
        if background:
            t = threading.Thread(target=self._httpd.serve_forever, daemon=True)
            t.start()
        else:
            print(f"[BRIDGE] Streaming GenerativeGaming at http://{self.host}:{self.port}/blueprint -> {self.cinema_story_url}")
            self._httpd.serve_forever()

    def stop(self) -> None:
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()

def run_self_test() -> None:
    # Spin up a mock GenerativeCinema /story receiver to verify live forwarding
    received_stories = []

    class MockCinemaHandler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            received_stories.append(json.loads(raw))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')

        def log_message(self, format: str, *args) -> None:
            return

    mock_cinema = HTTPServer(("127.0.0.1", 0), MockCinemaHandler)
    mock_port = mock_cinema.server_address[1]
    threading.Thread(target=mock_cinema.serve_forever, daemon=True).start()

    hero = CharacterArcState(character_id="miller_01", name="Officer Miller", stability=0.65)
    server = NarrativeBridgeServer(
        GameplayNarrativeBridge(hero),
        port=8001,
        cinema_story_url=f"http://127.0.0.1:{mock_port}/story",
    )
    server.start(background=True)

    req = urllib.request.Request(
        "http://127.0.0",
        data=json.dumps({"button": "Y"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        after = json.loads(resp.read().decode("utf-8"))
        assert after["button"] == "Y"

    # Give background forwarder thread a brief moment to deliver POST /story
    import time
    for _ in range(20):
        if received_stories:
            break
        time.sleep(0.02)

    assert len(received_stories) == 1
    assert received_stories[0]["button"] == "Y"
    assert received_stories[0]["act"] == after["act"]

    server.stop()
    mock_cinema.shutdown()
    mock_cinema.server_close()
    print("[PASS] gcc_http_bridge: localhost:8001 -> GenerativeCinema /story forwarding verified.")

if __name__ == "__main__":
    import sys
    if "--self-test" in sys.argv:
        run_self_test()
    else:
        hero = CharacterArcState(character_id="miller_01", name="Officer Miller", stability=0.65)
        NarrativeBridgeServer(GameplayNarrativeBridge(hero)).start(background=False)
