from gameplay_narrative_bridge import CharacterArcState, GameplayNarrativeBridge
from gamepad_controller import UniversalControllerPoller
from gcc_http_bridge import run_self_test as run_http_self_test


def test_three_act_and_big_arc() -> None:
    hero = CharacterArcState(character_id="test_hero", name="Test Hero", stability=0.60)
    bridge = GameplayNarrativeBridge(hero)

    s1 = bridge.process_controller_input("X")
    assert s1["act"] == 1 and s1["tension"] == 0.28

    s2 = bridge.process_controller_input("Y")
    assert s2["act"] == 2 and s2["tension"] == 0.53

    s3 = bridge.process_controller_input("Y")
    assert s3["act"] == 2 and s3["tension"] == 0.78

    s4 = bridge.process_controller_input("A")
    assert s4["act"] == 3 and s4["tension"] == 0.86
    assert 0.0 <= s4["stability"] <= 1.0

    poller = UniversalControllerPoller()
    assert poller.normalize_button_code(0) == "A"
    assert poller.normalize_button_code(3) == "Y"
    assert isinstance(poller.device_name, str)
    print("[PASS] test_narrative_bridge: Big Arc, Three-Act, and gamepad mapping verified.")


if __name__ == "__main__":
    test_three_act_and_big_arc()
    run_http_self_test()
