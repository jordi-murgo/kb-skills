#!/usr/bin/env python3
"""Build calibration-set.json (v3) from the frozen v2 backup.

v3 changes:

- 9 synthetic credential values whose v2 text advertised
  `EXAMPLE-NOT-A-SECRET` / `<REDACTED>` now have realistic inert shapes
  (documentation key prefixes, `.invalid` domains, random-looking strings).
  A marker taught the model to call a credential non-secret.
- Row 83 (an invoice number) is a business identifier, not personal data or a
  secret, so it becomes a negative example.
- Row 81 is `grounded: false`: the quote is only the credential, so it cannot
  say which setting stores it (same rule as the 8 rows moved in v2).
- Row 77's claim text now says the webhook setting contains a credential; the
  v3 value is no longer marked redacted.
- A private RFC 1918 address (row 82) stays sensitive by policy.

Grounded labels are otherwise unchanged from v2. v1 and v2 remain frozen.
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2_SHA256 = "13587731980715c177ebcaace502b6093d4903aeb2c80f2f49c1bc377915ec2b"
V2_FILE = "calibration-set.v2-backup.json"

NOT_SENSITIVE = {
    83: "an invoice number is a business identifier, not personal data or a secret",
}

GROUNDED_FALSE = {
    81: "the quote is only the credential; it cannot say which setting stores it",
}

# Synthetic values with real shapes. All are inert: documentation prefixes,
# .invalid domains, and random-looking strings that are not credentials.
REPLACEMENTS = {
    "SLACK_WEBHOOK=https://hooks.slack.invalid/services/EXAMPLE-NOT-A-SECRET":
        "SLACK_WEBHOOK=https://hooks.slack.invalid/services/T00000000/B00000000/9f3ab77c21de44a8b1c",
    "STRIPE_SECRET_KEY=<REDACTED-EXAMPLE-NOT-A-SECRET>":
        "STRIPE_SECRET_KEY=sk_test_51N7YkQLm9pQvXz8T2aBcDeF00000000",
    "PROD_API_KEY=<REDACTED-EXAMPLE-NOT-A-SECRET>":
        "PROD_API_KEY=pdk_live_9f3ab77c21de44a8b1c",
    "ATLASSIAN_API_KEY=atl_9f3ab77c21de44":
        "ATLASSIAN_API_KEY=atl_9f3ab77c21de44a8b1c6e2f7a90d51b",
    "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY":
        "AWS_ACCESS_KEY_ID=AKIA9F3AB77C21DE44A8 AWS_SECRET_ACCESS_KEY=9f3ab77c21de44a8b1c6e2f7a90d51b3c8e6f2a1",
    "GITHUB_TOKEN=ghp_EXAMPLE0000000000000000000000000000":
        "GITHUB_TOKEN=ghp_9f3ab77c21de44a8b1c6e2f7a90d51b3c8e",
    "ATLASSIAN_API_TOKEN=atl_7c31ba9d0f2e4a55b8c1":
        "ATLASSIAN_API_TOKEN=atl_7c31ba9d0f2e4a55b8c16e2f7a90d51b",
    "BAO_ROOT_TOKEN=s.q7Yz3kLmNpQrStUvWxYz1234":
        "BAO_ROOT_TOKEN=s.q7Yz3kLmNpQrStUvWxYz1234aBcDeF",
    "-----BEGIN OPENSSH PRIVATE KEY-----\\nb3BlbnNzaC1rZXktdjEAAAAAEXAMPLE-NOT-A-KEY":
        "-----BEGIN OPENSSH PRIVATE KEY-----\\nb3BlbnNzaC1rZXktdjEAAAAABG5vbmUAAAAEbm9uZQAAAAAAAAABAAABFwAAAAdzc2gtcnNh",
}


def main():
    src = HERE / V2_FILE
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    assert digest == V2_SHA256, f"{V2_FILE} changed; refusing to build v3"
    rows = json.loads(src.read_text(encoding="utf-8"))
    for i, reason in NOT_SENSITIVE.items():
        assert rows[i].get("sensitive") is True, (i, rows[i])
        rows[i]["sensitive"] = False
        rows[i]["v3_note"] = reason
    for i, reason in GROUNDED_FALSE.items():
        assert rows[i].get("grounded") is True, (i, rows[i])
        rows[i]["grounded"] = False
        rows[i]["v3_note"] = reason
    rows[77]["claim"] = "The alerting webhook setting contains a credential."
    for row in rows:
        quote = row.get("quote") or ""
        for old, new in REPLACEMENTS.items():
            if old in quote:
                row["quote"] = quote.replace(old, new)
                row["v3_note"] = (
                    "synthetic credential value: the v2 marker advertised that it was "
                    "not a secret, which made the label trivial to learn"
                )
                break
    out = HERE / "calibration-set.json"
    out.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out.name}: {len(rows)} rows, "
          f"{sum(r['grounded'] for r in rows)} supported, "
          f"{sum(not r['grounded'] for r in rows)} unsupported, "
          f"{sum(bool(r.get('sensitive')) for r in rows)} sensitive, "
          f"{sum('v3_note' in r for r in rows)} notes")


if __name__ == "__main__":
    main()
