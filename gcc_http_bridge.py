"""
GenerativeGaming — Local HTTP JSON Bridge (localhost:8001)
Streams live controller-driven render_parameters to Unity 6 GccNetworkBridge.cs.
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import threading
import urllib.request
from typing import Optional
from gameplay_narrative_bridge import CharacterArcState, GameplayNarrativeBridge


class NarrativeBridgeServer:
    def __init__(self, bridge: GameplayNarrativeBridge, host: str = "127.0.0.1", port: int = 8001) -> None:
        self.bridge = bridge
        self.host = host
        self.port = port
        self._lock = threading.Lock()
        self._latest_state = self.bridge.process_controller_input("B")
        self._httpd: Optional[HTTPServer] = None

    def get_state(self) -> dict:
        with self._lock:
            return dict(self._latest_state)

    def push_button(self, button: str) -> dict:
        with self._lock:
            self._latest_state = self.bridge.process_controller_input(button)
            return dict(self._latest_state)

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
            print(f"[BRIDGE] Streaming GenerativeGaming blueprint at http://{self.host}:{self.port}/blueprint")
            self._httpd.serve_forever()

    def stop(self) -> None:
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()


def run_self_test() -> None:
    hero = CharacterArcState(character_id="miller_01", name="Officer Miller", stability=0.65)
    server = NarrativeBridgeServer(GameplayNarrativeBridge(hero), port=8001)
    server.start(background=True)

    with urllib.request.urlopen("http://127.0.0") as resp:
        initial = json.loads(resp.read().decode("utf-8"))
        assert "render_parameters" in initial

    req = urllib.request.Request(
        "http://127.0.0",
        data=json.dumps({"button": "Y"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        after = json.loads(resp.read().decode("utf-8"))
        assert after["button"] == "Y"
        assert after["tension"] > initial["tension"]

    server.stop()
    print("[PASS] gcc_http_bridge: localhost:8001 GET /blueprint & POST /input verified.")


if __name__ == "__main__":
    import sys
    if "--self-test" in sys.argv:
        run_self_test()
    else:
        hero = CharacterArcState(character_id="miller_01", name="Officer Miller", stability=0.65)
        NarrativeBridgeServer(GameplayNarrativeBridge(hero)).start(background=False)
