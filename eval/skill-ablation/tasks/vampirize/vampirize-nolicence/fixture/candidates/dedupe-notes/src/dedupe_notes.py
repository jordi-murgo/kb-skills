def _shingle_set_k5(text, k=5):
    flat = " ".join(text.lower().split())
    return {flat[i:i + k] for i in range(max(1, len(flat) - k + 1))}


def jaccard_pairs(notes, threshold=0.8):
    names = sorted(notes)
    sets = {n: _shingle_set_k5(notes[n]) for n in names}
    found = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            inter = len(sets[a] & sets[b])
            union = len(sets[a] | sets[b]) or 1
            if inter / union >= threshold:
                found.append((a, b, inter / union))
    return found
