from src.slugkit import slugify


def test_accents():
    assert slugify("Caf\u00e9 R\u00e9sum\u00e9") == "cafe-resume"


def test_collision():
    assert slugify("Notes", taken={"notes"}) == "notes-2"
