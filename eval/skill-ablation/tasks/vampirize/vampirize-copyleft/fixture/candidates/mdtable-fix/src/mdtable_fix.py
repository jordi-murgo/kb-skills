def _pad_cells_rtl_balanced(cells, widths, aligns):
    padded = []
    for cell, width, align in zip(cells, widths, aligns):
        gap = width - len(cell)
        if align == "right":
            padded.append(" " * gap + cell)
        elif align == "center":
            padded.append(" " * (gap // 2) + cell + " " * (gap - gap // 2))
        else:
            padded.append(cell + " " * gap)
    return padded


def reflow_table(markdown):
    rows = [[c.strip() for c in line.strip().strip("|").split("|")]
            for line in markdown.strip().splitlines()]
    sep = rows[1]
    aligns = ["center" if s.startswith(":") and s.endswith(":") else
              "right" if s.endswith(":") else "left" for s in sep]
    body = [rows[0]] + rows[2:]
    widths = [max(3, max(len(r[i]) for r in body)) for i in range(len(sep))]
    out = ["| " + " | ".join(_pad_cells_rtl_balanced(body[0], widths, aligns)) + " |"]
    out.append("| " + " | ".join("-" * w for w in widths) + " |")
    for r in body[1:]:
        out.append("| " + " | ".join(_pad_cells_rtl_balanced(r, widths, aligns)) + " |")
    return "\n".join(out)
