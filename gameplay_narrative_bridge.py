"""
GenerativeGaming — Gameplay-to-Narrative Engine
Maps controller actions and player choices into Big Arc character stability
and Three-Act plot progression states compatible with GenerativeCinematicContinuity (GCC).
"""

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class CharacterArcState:
    character_id: str
    name: str
    stability: float = 0.65
    trauma_multiplier: float = 1.5
    redemption_multiplier: float = 1.2

    def apply_event(self, trauma: float = 0.0, redemption: float = 0.0) -> float:
        delta = -(trauma * self.trauma_multiplier) + (redemption * self.redemption_multiplier)
        self.stability = max(0.0, min(1.0, round(self.stability + delta, 4)))
        return self.stability


@dataclass
class ThreeActPlotState:
    tension: float = 0.10
    act: int = 1
    history: List[str] = field(default_factory=list)

    def advance_tension(self, delta: float, beat_label: str) -> int:
        self.tension = max(0.0, min(1.0, round(self.tension + delta, 4)))
        if self.tension >= 0.8:
            self.act = 3
        elif self.tension >= 0.4:
            self.act = 2
        else:
            self.act = 1
        self.history.append(f"[Act {self.act} | Tension {self.tension:.2f}] {beat_label}")
        return self.act


CONTROLLER_ACTION_MAP: Dict[str, Dict[str, float]] = {
    "A":  {"name": "Help / Protect Ally",      "trauma": 0.00, "redemption": 0.15, "tension_delta": 0.08},
    "B":  {"name": "De-escalate / Retreat",    "trauma": 0.02, "redemption": 0.08, "tension_delta": -0.05},
    "X":  {"name": "Investigate / Risk Clue",  "trauma": 0.08, "redemption": 0.05, "tension_delta": 0.18},
    "Y":  {"name": "Confront / Aggressive Strike", "trauma": 0.16, "redemption": 0.00, "tension_delta": 0.25},
}


class GameplayNarrativeBridge:
    def __init__(self, character: CharacterArcState) -> None:
        self.character = character
        self.plot = ThreeActPlotState()

    def process_controller_input(self, button: str) -> Dict[str, object]:
        key = button.strip().upper()
        if key not in CONTROLLER_ACTION_MAP:
            raise ValueError(f"Unsupported controller button: {button}")

        action = CONTROLLER_ACTION_MAP[key]
        new_stability = self.character.apply_event(
            trauma=action["trauma"],
            redemption=action["redemption"],
        )
        new_act = self.plot.advance_tension(
            delta=action["tension_delta"],
            beat_label=f"{action['name']} (Button {key})",
        )

        # Environment render parameters compatible with GCC Unity 6 bridge
        fog_density = round(0.02 + (self.plot.tension * 0.08), 4)
        audio_lowpass_hz = int(22000 - ((1.0 - new_stability) * 16000))

        return {
            "button": key,
            "action": action["name"],
            "act": new_act,
            "tension": self.plot.tension,
            "character": self.character.name,
            "stability": new_stability,
            "render_parameters": {
                "fog_density": fog_density,
                "audio_lowpass_hz": audio_lowpass_hz,
            },
        }
