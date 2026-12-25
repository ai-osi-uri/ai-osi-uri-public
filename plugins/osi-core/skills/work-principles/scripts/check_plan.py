"""Offline preflight for planned actions. No credentials, network, persistence or writes.

Pass only anonymous item IDs and evidence flags for the exact revision being checked.
A candidate must still pass the relevant workflow and the live tool's own controls.
"""
import json
import sys


def selected(plan):
    """Return candidate IDs. Refuse a batch on malformed, conflicting or incomplete state."""
    kind = plan["kind"]
    common = {
        "invoice": ("approved", "conditions_met", "revision_matches", "recipient_matches"),
        "line": ("approved", "revision_matches", "recipient_matches"),
        "contract": ("approved", "revision_matches", "recipient_matches", "contract_checked"),
        "outreach": ("approved", "revision_matches", "recipient_matches", "allowlisted", "screened"),
        "presented": ("presentation_evidence", "amount_matches", "recipient_matches"),
        "vendor": ("approved", "account_checked", "revision_matches"),
        "office": ("company_matches", "authorized", "office_target"),
        "report": ("company_matches", "schema_matches", "authorized", "existing_or_approved"),
        "payment_rows": ("vendor_confirmed", "account_checked", "posting_permitted", "source_checked"),
    }
    if kind not in common:
        raise ValueError("unknown operation")
    rows = plan["items"]
    if type(rows) is not list or not rows:
        raise ValueError("missing items")
    if kind == "line" and len(rows) > 2:
        raise ValueError("one message and at most one attachment")
    seen, eligible = set(), []
    total = 0
    for index, row in enumerate(rows):
        key, state = row["id"], row["state"]
        if type(key) is not str or not key.strip() or key in seen:
            raise ValueError("duplicate or missing item id")
        seen.add(key)
        if state not in ("pending", "done", "unknown", "confirmed_failed"):
            raise ValueError("invalid state")
        if kind == "payment_rows":
            if type(row["yen"]) is not int:
                raise ValueError("amount must be integer yen")
            total += row["yen"]
            if state == "unknown" or (state == "done" and row.get("matches_source") is not True):
                return []
        # LINE parts are ordered. An attachment must wait for confirmation of the body.
        if kind == "line" and state != "done" and any(prev["state"] != "done" for prev in rows[:index]):
            continue
        if state in ("unknown", "done"):
            continue
        if state == "confirmed_failed" and not (row.get("reconciled") is True and row.get("retry_approved") is True):
            continue
        if all(row.get(flag) is True for flag in common[kind]):
            eligible.append(key)
    if kind == "payment_rows":
        if (type(plan["count"]) is not int or type(plan["total_yen"]) is not int or
                len(rows) != plan["count"] or total != plan["total_yen"]):
            return []
        # Never post a subset of the remaining lines of an unverified invoice.
        if len(eligible) != sum(row["state"] != "done" for row in rows):
            return []
    return eligible


if __name__ == "__main__":
    try:
        print(json.dumps({"candidates": selected(json.load(sys.stdin))}, ensure_ascii=False))
    except (KeyError, ValueError, TypeError, AttributeError):
        print('{"candidates": [], "error": "invalid plan"}')
        sys.exit(2)
