from app.schema import make_lap_id, make_session_id, slugify


def test_slugify_handles_spaces_and_punctuation():
    assert slugify("São Paulo Grand Prix!") == "s-o-paulo-grand-prix"
    assert slugify("  Italian   Grand Prix ") == "italian-grand-prix"


def test_session_id_is_deterministic():
    a = make_session_id(2024, "Italian Grand Prix", "Qualifying")
    b = make_session_id(2024, "Italian Grand Prix", "Qualifying")
    assert a == b == "2024-italian-grand-prix-qualifying"


def test_session_id_differs_by_session_type():
    assert make_session_id(2024, "Monaco Grand Prix", "Race") != make_session_id(
        2024, "Monaco Grand Prix", "Qualifying"
    )


def test_lap_id_normalises_driver_code_and_lap_number():
    assert make_lap_id("2024-x-race", "lec", 19) == "2024-x-race:LEC:19"
    assert make_lap_id("2024-x-race", "LEC", 19.0) == "2024-x-race:LEC:19"