from onboarding import how_to_dictate


def test_toggle_is_press_twice():
    text = how_to_dictate("toggle", "ctrl+alt+d")
    assert "Aperte CTRL+ALT+D" in text
    assert "Segure" not in text


def test_hold_is_press_and_release():
    text = how_to_dictate("hold", "ctrl+shift+f9")
    assert "Segure CTRL+SHIFT+F9" in text
    assert "solte" in text
