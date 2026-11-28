from src.notefinder import rank_notes


def test_caps_hits_at_three():
    assert rank_notes({"n": "x x x x x"}, "x") == [("n", 3.0)]


def test_name_kicker():
    assert rank_notes({"cat": "cat"}, "cat") == [("cat", 3.5)]
