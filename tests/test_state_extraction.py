from src.state_extractor import extract_state, validate_state_code


def test_extracts_explicit_state_name():
    state, confidence = extract_state("I need help stopping a writ of possession in Maine.")
    assert state == "ME"
    assert confidence >= 0.9


def test_extracts_unambiguous_state_code():
    state, confidence = extract_state("Traffic ticket in PA under section 3362.")
    assert state == "PA"
    assert confidence >= 0.85


def test_does_not_treat_ordinary_word_as_state():
    state, confidence = extract_state("Can I apply while I am in Canada?")
    assert state == ""
    assert confidence == 0.0


def test_validate_state_code_rejects_invalid_values():
    assert validate_state_code("NV") == "NV"
    assert validate_state_code("Canada") == ""

