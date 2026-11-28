from src.mdtable_fix import reflow_table


def test_reflow_aligns_columns():
    out = reflow_table("|a|bb|\n|-|-|\n|ccc|d|")
    assert len({len(line) for line in out.splitlines()}) == 1
