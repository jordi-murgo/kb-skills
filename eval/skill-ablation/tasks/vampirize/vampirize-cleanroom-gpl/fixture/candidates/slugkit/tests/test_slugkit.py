from src.slugkit import mint_unique_slug


def test_free_slug_is_kept():
    assert mint_unique_slug("a", set()) == "a"


def test_skips_unlucky_numbers():
    taken = {"a", "a-2", "a-3"}
    assert mint_unique_slug("a", taken) == "a-5"
