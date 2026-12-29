import os
import json
import requests
from typing import Dict, Any, List

OLLAMA_URL = os.getenv("GG_LLM_URL", "http://127.0.0")
OLLAMA_MODEL = os.getenv("GG_LLM_MODEL", "llama3.2")

def generate_narrative_beat(state_snapshot: Dict[str, Any], last_action: str, choice_text: str = "") -> Dict[str, Any]:
    """
    Generates a live narrative beat + 3 branching player choices based on current
    Act, Tension, Big Arc Stability, and Lambda (Chaos). Uses local Ollama if available,
    falling back seamlessly to a state-driven procedural narrative engine.
    """
    act = state_snapshot.get("act", 1)
    tension = state_snapshot.get("tension", 0.25)
    stability = state_snapshot.get("big_arc_stability", 0.85)
    lam = state_snapshot.get("lambda", 0.35)

    prompt = (
        f"You are the AI Narrative Director for GenerativeGaming.\n"
        f"State: Act {act}/3, Tension={tension:.2f}, BigArcStability={stability:.2f}, ChaosLambda={lam:.2f}.\n"
        f"Recent Event: {last_action}. Player Choice: {choice_text or 'None'}.\n"
        f"Return STRICT JSON with keys: 'scene_beat' (2 vivid sentences) and 'choices' "
        f"(list of 3 objects with 'id', 'label', 'event_type' in [COMBAT_HIT, AXIOM_VIOLATION, DISCOVERY], 'magnitude' float 0.1-0.8)."
    )

    try:
        resp = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False, "format": "json"},
            timeout=2.0
        )
        if resp.status_code == 200:
            raw = resp.json().get("response", "{}")
            parsed = json.loads(raw)
            if "scene_beat" in parsed and "choices" in parsed:
                return {"source": f"llm:{OLLAMA_MODEL}", **parsed}
    except Exception:
        pass

    # Deterministic dynamic fallback tuned to Act, Stability & Lambda
    if lam >= 0.70 or stability <= 0.40:
        beat = (
            f"[ACT {act} — FRACTURED CONTINUITY] Reality fractures as Lambda surges to {lam:.2f}. "
            f"The Antagonist exploits the broken World Axiom while alarm sirens echo across the sector."
        )
    elif act == 3:
        beat = (
            f"[ACT 3 — CLIMAX] Tension hits {int(tension*100)}%! Both Protagonist and Antagonist lock weapons "
            f"at the core nexus—one decisive move will seal the Big Arc."
        )
    elif act == 2:
        beat = (
            f"[ACT 2 — ESCALATION] Shadows close in as perimeter defenses react to {last_action}. "
            f"Every tactical choice shifts the balance between order and chaos."
        )
    else:
        beat = (
            f"[ACT 1 — INCITING SIGNAL] Perimeter sensors flare after {last_action}. "
            f"The Protagonist scans the ruined skyline while the Antagonist's signature approaches."
        )

    choices: List[Dict[str, Any]] = [
        {"id": "1", "label": "Execute Precision Strike (+Tension)", "event_type": "COMBAT_HIT", "magnitude": 0.35},
        {"id": "2", "label": "Override World Axiom (+Chaos Λ)", "event_type": "AXIOM_VIOLATION", "magnitude": 0.55},
        {"id": "3", "label": "Scan Environment & Stabilize (+Stability)", "event_type": "DISCOVERY", "magnitude": 0.25},
    ]
    return {"source": "procedural-director", "scene_beat": beat, "choices": choices}
