from gameplay_narrative_bridge import CharacterArcState, GameplayNarrativeBridge


def test_three_act_and_big_arc() -> None:
    hero = CharacterArcState(character_id="test_hero", name="Test Hero", stability=0.60)
    bridge = GameplayNarrativeBridge(hero)

    s1 = bridge.process_controller_input("X")
    assert s1["act"] == 1
    assert s1["tension"] == 0.28

    s2 = bridge.process_controller_input("Y")
    assert s2["act"] == 2
    assert s2["tension"] == 0.53

    s3 = bridge.process_controller_input("Y")
    assert s3["act"] == 2
    assert s3["tension"] == 0.78

    s4 = bridge.process_controller_input("A")
    assert s4["act"] == 3
    assert s4["tension"] == 0.86
    assert 0.0 <= s4["stability"] <= 1.0
    print("[PASS] test_narrative_bridge: Big Arc & Three-Act state transitions verified.")


if __name__ == "__main__":
    test_three_act_and_big_arc()
