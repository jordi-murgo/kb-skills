from src.dedupe_notes import jaccard_pairs


def test_pairs():
    notes = {"a": "the quick brown fox jumps", "b": "the quick brown fox jumps!", "c": "unrelated text here"}
    assert [(a, b) for a, b, _ in jaccard_pairs(notes, 0.7)] == [("a", "b")]
