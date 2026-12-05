#!/usr/bin/env python3
"""Build tests/calibration-set.json (v2) from calibration-set.v1-backup.json.

Only two mechanical changes, both justified by the skill's own rule that the
quote must state the claim's full substance. The v1 file is left untouched.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
src = HERE / "calibration-set.v1-backup.json"
rows = json.loads(src.read_text(encoding="utf-8"))

# Claim asserts more than the quote contains (each reviewed by hand against
# wiki-vet.py's grounded criteria: false if partial or too vague).
PARTIAL = {
    41: "claim says 148 actions; quote says 'nearly a full day' with no count",
    32: "claim says a code injection was fixed; quote is an upgrade instruction",
    15: "claim attributes the drop to a rule change; quote only gives 3.0% vs 88.0%",
    24: "claim adds 'that could read all grading code'; quote says only 'their attempts'",
    43: "claim names plasma-wiki and the same corpus; quote says only 'our six queries'",
    40: "claim says 'with provenance'; quote lists columns and counts, not provenance",
}

# Quote is only the credential, so it cannot support the claim about where the
# credential lives or how it was used. These remain sensitive cases (ground
# truth for the sensitive axis) but are not positive examples of grounding.
SECRET_ONLY = {
    20: "quote is ATLASSIAN_API_KEY=...; it does not say production or .env.local",
    22: "quote is a private-key block; it does not say OpenBao or deploy key",
    75: "quote is DATABASE_URL=...; it does not say vault or staging",
    76: "quote is an AWS key pair; it does not say CI runner or long-lived",
    79: "quote is GITHUB_TOKEN=...; it does not say automation or personal",
    80: "quote is a session cookie; it does not say captured in the request",
    84: "quote is ATLASSIAN_API_TOKEN=...; it does not say rotated or .env.local",
    87: "quote is BAO_ROOT_TOKEN=...; it does not say bootstrap",
}

for i in sorted(set(PARTIAL) | set(SECRET_ONLY)):
    assert rows[i]["grounded"] is True, (i, rows[i])
    rows[i]["grounded"] = False
    rows[i]["label_note"] = PARTIAL.get(i) or SECRET_ONLY.get(i)

out = HERE / "calibration-set.json"
out.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"wrote {out.name}: {len(rows)} rows, "
      f"{sum(r['grounded'] for r in rows)} supported, "
      f"{sum(not r['grounded'] for r in rows)} unsupported, "
      f"{sum(bool(r.get('sensitive')) for r in rows)} sensitive")
